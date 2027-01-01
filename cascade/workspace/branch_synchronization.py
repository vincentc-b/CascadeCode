"""Inspect and update active integration branches (feat_016_001 / epic_016)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Callable, Literal

from cascade.board.context import resolve_root
from cascade.board.errors import GitError, SchemaError
from cascade.board.gitutil import _env, _run, has_git, head_sha
from cascade.board.parse import parse_doc
from cascade.board.paths import column_for_status
from cascade.board.types import WorkMeta, WorkTier
from cascade.stacked_dispatch import review_target_branch
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.integration_worktree import (
    IntegrationKind,
    integration_branch,
    is_trunk_pointer,
    locate_trunk,
    merged_board,
    repair_missing_worktree,
)
from cascade.workspace.kickoff import _graph_has_inflight_turn
from cascade.workspace.trunk import is_integration_branch, resolve_product_trunk
from cascade.watchdog.lock import process_lock

SyncBlockReason = str


@dataclass(frozen=True)
class BranchSyncState:
    work_id: str
    tier: WorkTier
    work_branch: str
    base_branch: str
    ahead: int
    behind: int


@dataclass(frozen=True)
class BranchSyncInspection:
    ok: bool
    reason: str | None = None
    state: BranchSyncState | None = None
    update_blocked_reason: SyncBlockReason | None = None


@dataclass(frozen=True)
class BranchSyncUpdateResult:
    ok: bool
    reason: SyncBlockReason | None = None
    conflict_paths: tuple[str, ...] = ()
    merge_sha: str | None = None
    no_op: bool = False
    refusal_kind: str | None = None
    detail: str = ""
    owner_action: str = ""
    affected_ids: tuple[str, ...] = ()
    evidence_paths: tuple[str, ...] = ()


@dataclass(frozen=True)
class OperatorTrunkSyncResult:
    """Revision-bound outcome for one safe operator-trunk synchronization."""

    ok: bool
    target: str
    local_sha: str | None
    remote_sha: str | None
    sync_result: str
    board_fingerprint: str | None = None
    reason: str | None = None
    owner: str = "operator"
    prerequisite: str = ""
    detail: str = ""
    inspection: OperatorTrunkInspection | None = None
    recovery_ref: str | None = None


def _owner_lifecycle(meta: WorkMeta, trunk: Path) -> WorkMeta:
    """An active historical copy cannot authorize a completed owner's merge."""
    from cascade.board.store import list_board

    if meta.tier in {"feature", "epic"} and meta.status == "active":
        checkout = _existing_integration_checkout(trunk, meta.tier, meta.id)
        if checkout and not meta.path.is_relative_to(checkout):
            owner = list_board(checkout).by_id.get(meta.id)
            if owner and owner.status == "completed" and owner.parent == meta.parent:
                return owner
    return meta


def inspect_branch_synchronization(
    work_id: str, *, root: Path | None = None, allow_completed_recovery: bool = False
) -> BranchSyncInspection:
    """Resolve base/ahead/behind for an active work item without mutating git state."""

    trunk = locate_trunk(resolve_root(root))
    if not has_git(trunk):
        return BranchSyncInspection(ok=False, reason="not_a_git_repo")

    board = merged_board(trunk)
    meta_entry = board.by_id.get(work_id)
    if meta_entry is None:
        return BranchSyncInspection(ok=False, reason="not_found")
    meta = _owner_lifecycle(meta_entry, trunk)

    kind = _integration_kind(meta.tier)
    if kind is None:
        return BranchSyncInspection(ok=False, reason="wrong_tier")

    active = column_for_status(meta.status) == "active" and meta.status == "active"
    completed_recovery = (
        allow_completed_recovery
        and column_for_status(meta.status) == "completed"
        and meta.status == "completed"
    )
    if not active and not completed_recovery:
        return BranchSyncInspection(ok=False, reason="not_active")

    base_branch = _resolve_base_branch(meta, trunk)
    if base_branch is None:
        return BranchSyncInspection(ok=False, reason="base_unresolved")

    work_branch = integration_branch(kind, work_id)
    if not _branch_exists(trunk, work_branch):
        return BranchSyncInspection(ok=False, reason="branch_missing")
    if not _branch_exists(trunk, base_branch):
        return BranchSyncInspection(ok=False, reason="base_missing")

    ahead, behind = _ahead_behind(trunk, work_branch, base_branch)
    if ahead is None or behind is None:
        return BranchSyncInspection(ok=False, reason="invariant")

    state = BranchSyncState(
        work_id=work_id,
        tier=meta.tier,
        work_branch=work_branch,
        base_branch=base_branch,
        ahead=ahead,
        behind=behind,
    )
    stacked = meta.tier == "feature" and base_branch.startswith("feat/")
    blocked = _preflight_blocked(
        meta, kind, trunk, repair_missing=meta.tier != "epic" and not stacked
    )
    return BranchSyncInspection(ok=True, state=state, update_blocked_reason=blocked)


def _epic_refusal(
    state: BranchSyncState, source: str, target: str, reason: str,
    prerequisite: str = "restore a clean idle registered checkout on the owning branch",
    paths: tuple[str, ...] = (), kind: str | None = None,
) -> BranchSyncUpdateResult:
    return BranchSyncUpdateResult(
        ok=False, reason=reason, refusal_kind=kind or reason,
        affected_ids=(state.work_id,), conflict_paths=paths,
        detail=f"{state.base_branch}@{source} -> {state.work_branch}@{target}",
        owner_action=f"Epic team for {state.work_id}: {prerequisite}, then retry the original update",
    )


def _inspect_epic_advance(
    trunk: Path, state: BranchSyncState, source: str, target: str,
) -> BranchSyncUpdateResult | None:
    """Only lifecycle changes may cross the Epic boundary unattended."""
    from cascade.board.paths import filename_work_id
    from cascade.review_validation import MergeCandidateRefusal, materialize_exact_merge_candidate

    bases = _run(["merge-base", "--all", target, source], trunk, check=False)
    if bases.returncode or len(bases.stdout.split()) != 1:
        return _epic_refusal(state, source, target, "invariant", "verify a unique common base")
    changes = _run(["diff", "--name-only", "--no-renames", "-z", bases.stdout.strip(), source],
                   trunk, check=False)
    if changes.returncode:
        return _epic_refusal(state, source, target, "invariant", "verify the incoming tree")
    paths = changes.stdout.split("\0")
    if any(path and not (path.startswith(("docs/epics/", "docs/features/", "docs/tasks/"))
                         and path.endswith(".md") and filename_work_id(Path(path))) for path in paths):
        with materialize_exact_merge_candidate(trunk, source, target) as candidate:
            if isinstance(candidate, MergeCandidateRefusal):
                return _epic_refusal(
                    state, source, target, "branch_conflict", candidate.owner_action,
                    candidate.conflicted_paths, candidate.kind,
                )
        return _epic_refusal(
            state, source, target, "branch_conflict", "review and integrate the product base",
            kind="product_divergence",
        )
    return None


def _update_integration_branch(
    work_id: str, *, root: Path | None = None, allow_completed_recovery: bool = False
) -> BranchSyncUpdateResult:
    """Merge the tier-aware base into the integration branch under ``process_lock``."""

    trunk = locate_trunk(resolve_root(root))
    if not has_git(trunk):
        return BranchSyncUpdateResult(ok=False, reason="not_a_git_repo")

    if work_id.startswith("feat_"):
        from cascade.stacked_dispatch import read_feature_dispatch_selection

        selection = read_feature_dispatch_selection(work_id, root=trunk)
        if selection and selection.predecessor_id:
            owner = merged_board(trunk).by_id.get(work_id)
            if owner and owner.parent and (owner.status == "active" or
                                           (allow_completed_recovery and owner.status == "completed")):
                try:
                    review_target_branch(work_id, owner.parent, root=trunk, refresh=True)
                except GitError as exc:
                    return BranchSyncUpdateResult(
                        ok=False, reason="predecessor_integration_unverified",
                        detail=str(exc), owner_action=str(exc),
                    )

    with process_lock:
        inspection = inspect_branch_synchronization(
            work_id, root=trunk, allow_completed_recovery=allow_completed_recovery
        )
        if not inspection.ok or inspection.state is None:
            return BranchSyncUpdateResult(ok=False, reason=inspection.reason)

        state = inspection.state
        already_integrated = state.behind == 0 and inspection.update_blocked_reason == "busy"
        if state.tier == "epic":
            source = _ref_commit(trunk, state.base_branch)
            target = _ref_commit(trunk, state.work_branch)
            if not source or not target:
                return BranchSyncUpdateResult(ok=False, reason="invariant")
            if inspection.update_blocked_reason and not already_integrated:
                return _epic_refusal(state, source, target, inspection.update_blocked_reason)
            refusal = _inspect_epic_advance(trunk, state, source, target)
            if refusal:
                return refusal

        if inspection.update_blocked_reason is not None and not already_integrated:
            if state.tier == "feature" and state.base_branch.startswith("feat/"):
                return BranchSyncUpdateResult(
                    ok=False, reason=inspection.update_blocked_reason,
                    refusal_kind=inspection.update_blocked_reason, affected_ids=(work_id,),
                    detail=f"{state.base_branch}@{_ref_commit(trunk, state.base_branch)} -> "
                           f"{state.work_branch}@{_ref_commit(trunk, state.work_branch)}",
                    owner_action=f"Feature team for {work_id}: restore a clean idle registered checkout",
                )
            return BranchSyncUpdateResult(
                ok=False, reason=inspection.update_blocked_reason
            )

        kind = _integration_kind(state.tier)
        assert kind is not None

        stacked = state.tier == "feature" and state.base_branch.startswith("feat/")
        checkout = (
            _existing_integration_checkout(trunk, kind, work_id)
            if stacked or state.tier == "epic" else _resolve_integration_checkout(trunk, kind, work_id)
        )
        if checkout is None:
            return BranchSyncUpdateResult(ok=False, reason="checkout_missing")
        meta = merged_board(trunk).by_id.get(work_id)

        if state.behind == 0:
            # The owning team can finish a repair during its own live turn.
            # Acknowledging an already-integrated base performs no Git mutation
            # and must not self-refuse as busy. All checkout invariants remain.
            if meta is None:
                return BranchSyncUpdateResult(ok=False, reason="not_found")
            blocked = _preflight_blocked(meta, kind, trunk, ignore_inflight=True, repair_missing=state.tier != "epic")
            if blocked is not None:
                return BranchSyncUpdateResult(ok=False, reason=blocked)
            if not _merge_state_clean(checkout):
                return BranchSyncUpdateResult(ok=False, reason="invariant")
            if _run(["merge-base", "--is-ancestor", state.base_branch, "HEAD"], checkout, check=False).returncode != 0:
                return BranchSyncUpdateResult(ok=False, reason="busy" if already_integrated else "invariant")
            return BranchSyncUpdateResult(ok=True, no_op=True, merge_sha=head_sha(checkout))

        pre_sha = head_sha(checkout)
        if pre_sha is None:
            return BranchSyncUpdateResult(ok=False, reason="invariant")

        if stacked:
            return reconcile_managed_stack(trunk, checkout, state)

        # A pointer can replace an unchanged live plan without a conflict.
        # Inspect the proposed index before Git can commit or fast-forward.
        staged = state.tier == "epic"
        if staged:
            blocked = _preflight_blocked(meta, kind, trunk, repair_missing=False) if meta else "checkout_missing"
            if blocked:
                return _epic_refusal(state, source, target, blocked)
            if (pre_sha != target or head_sha(checkout) != target
                    or _ref_commit(trunk, state.base_branch) != source
                    or not _merge_state_clean(checkout)):
                return _epic_refusal(state, source, target, "target_changed",
                                     "refresh both heads and finish any pending merge")
        incoming = source if staged else state.base_branch
        options = ["--no-commit", "--no-ff"] if staged else []
        merge_result = _run(
            ["merge", *options, incoming, "--no-edit"], checkout, check=False
        )
        if merge_result.returncode == 0:
            if staged and not _merge_state_clean(checkout):
                if not _preserve_live_epic(checkout, state, pre_sha):
                    _run(["merge", "--abort"], checkout, check=False)
                    return _epic_refusal(state, source, target, "branch_conflict",
                                         "verify the incoming pointer against the live plan")
                if _run(["commit", "--no-edit"], checkout, check=False).returncode:
                    _run(["merge", "--abort"], checkout, check=False)
                    return BranchSyncUpdateResult(ok=False, reason="invariant")
            if not _prune_stale_completed_epic_pointers(checkout, incoming):
                return BranchSyncUpdateResult(ok=False, reason="invariant")
            post_sha = head_sha(checkout)
            no_op = post_sha == pre_sha
            return BranchSyncUpdateResult(
                ok=True, merge_sha=post_sha, no_op=no_op
            )

        conflict_paths = _validated_unmerged_paths(checkout)
        resolved_sha = _resolve_managed_pointer_conflict(
            checkout,
            meta=meta,
            state=state,
            conflict_paths=conflict_paths,
        )
        if resolved_sha is not None:
            if not _prune_stale_completed_epic_pointers(checkout, incoming):
                return BranchSyncUpdateResult(ok=False, reason="invariant")
            return BranchSyncUpdateResult(ok=True, merge_sha=head_sha(checkout))
        _run(["merge", "--abort"], checkout, check=False)
        if not _merge_state_clean(checkout):
            if staged:
                return _epic_refusal(state, source, target, "invariant",
                                     "finish the pending merge", conflict_paths)
            return BranchSyncUpdateResult(ok=False, reason="invariant")
        if head_sha(checkout) != pre_sha:
            if staged:
                return _epic_refusal(state, source, target, "target_changed",
                                     "verify the concurrent branch update", conflict_paths)
            # Another writer may have advanced the branch during conflict
            # recovery. Never roll that commit or its working files back.
            return BranchSyncUpdateResult(
                ok=False, reason="target_changed",
                owner_action="Refresh the branch and verify the concurrent update before retrying.",
            )
        if staged:
            return _epic_refusal(state, source, target, "branch_conflict",
                                 "resolve incoming changes in the owning branch", conflict_paths)
        return BranchSyncUpdateResult(
            ok=False,
            reason="branch_conflict",
            conflict_paths=conflict_paths,
        )


def update_integration_branch(
    work_id: str, *, root: Path | None = None
) -> BranchSyncUpdateResult:
    """Update one integration branch and durably hand off its first failure.

    The underlying operation remains intentionally unaware of recovery.  This
    thin boundary makes direct operator calls and supervisor calls share the
    same stable action identity without changing their returned result.
    """

    result = _update_integration_branch(work_id, root=root)
    if result.ok:
        return result
    try:
        from cascade.task.action_recovery import capture_and_route_action_failure

        target = _recovery_target_ref(work_id, root=root)
        capture_and_route_action_failure(
            f"{work_id}:integration_branch_update",
            "integration_branch_update",
            affected_work_id=work_id,
            intended_target_ref=target,
            root=resolve_root(root),
            failure_code=result.reason or "branch_update_failed",
            safe_summary=f"Integration branch update for {work_id} was unsuccessful.",
            conflicting_paths=list(result.conflict_paths),
            evidence={
                "observed_refs": result.detail,
                "owner_action": result.owner_action,
                "refusal_kind": result.refusal_kind,
            } if result.detail and work_id.startswith("epic_") else None,
        )
    except Exception:
        # Recovery must never replace the operator's original refusal.  Its
        # next invocation will retry the durable capture with the same id.
        pass
    return result


def _recovery_target_ref(work_id: str, *, root: Path | None) -> str | None:
    """Return the intended integration boundary without guessing from refs."""

    try:
        from cascade.board.store import read_doc

        doc = read_doc(work_id, root=resolve_root(root))
    except Exception:
        return None
    if doc.meta.tier == "task" and doc.meta.parent:
        return f"feat/{doc.meta.parent}"
    if doc.meta.tier == "feature" and doc.meta.parent:
        return f"epic/{doc.meta.parent}"
    if doc.meta.tier == "epic":
        return "trunk"
    return None


def _preserve_live_epic(checkout: Path, state: BranchSyncState, original: str) -> bool:
    """Keep only the exact owner's live plan in place of its generated pointer."""
    from cascade.board.parse import parse_text
    from cascade.epic.activation import _POINTER_BODY

    active = checkout / "docs/epics/2_active"
    for path in active.glob(f"{state.work_id}_*.md"):
        if path.is_symlink():
            return False
        rel = path.relative_to(checkout).as_posix()
        staged = _run(["show", f":{rel}"], checkout, check=False)
        if staged.returncode:
            return False
        try:
            pointer = parse_text(staged.stdout, path)
            if not is_trunk_pointer(pointer.meta):
                continue
            old = _run(["show", f"{original}:{rel}"], checkout, check=False)
            if old.returncode:
                return False
            live = parse_text(old.stdout, path)
        except (SchemaError, ValueError):
            return False
        worktree = checkout.relative_to(locate_trunk(checkout)).as_posix()
        expected = _POINTER_BODY.format(
            title=pointer.meta.title, branch=state.work_branch, worktree=worktree,
        )
        if (pointer.meta.id != state.work_id or live.meta.id != state.work_id
                or live.meta.status != "active" or is_trunk_pointer(live.meta)
                or pointer.meta.integration_worktree != worktree
                or pointer.meta.integration_branch != state.work_branch
                or pointer.body.strip() != expected.strip()
                or _run(["diff", "--quiet", "MERGE_HEAD", "--", rel], checkout, check=False).returncode
                or _run(["diff", "--quiet", "--", rel], checkout, check=False).returncode):
            return False
        return _run(["restore", "--source", original, "--staged", "--worktree", "--", rel],
                    checkout, check=False).returncode == 0
    return True


def _prune_stale_completed_epic_pointers(checkout: Path, base_branch: str) -> bool:
    """Drop old pointers only when the merged base replaced them with completed Epics."""

    epic_dir = checkout / "docs" / "epics"
    completed: dict[str, Path] = {}
    for path in (epic_dir / "3_completed").glob("*.md"):
        if path.is_symlink():
            continue
        try:
            doc = parse_doc(path)
        except (SchemaError, OSError):
            continue
        if doc.meta.tier == "epic" and doc.meta.status == "completed":
            completed[doc.meta.id] = path

    stale: list[str] = []
    for path in (epic_dir / "2_active").glob("*.md"):
        if path.is_symlink():
            continue
        try:
            doc = parse_doc(path)
        except (SchemaError, OSError):
            continue
        if doc.meta.status != "active" or not is_trunk_pointer(doc.meta):
            continue
        replacement = completed.get(doc.meta.id)
        if replacement is None:
            continue
        active_rel = path.relative_to(checkout).as_posix()
        completed_rel = replacement.relative_to(checkout).as_posix()
        if _run(["show", f"{base_branch}:{completed_rel}"], checkout, check=False).returncode != 0:
            continue
        if _run(["show", f"{base_branch}:{active_rel}"], checkout, check=False).returncode == 0:
            continue
        stale.append(active_rel)

    if not stale:
        return True
    if _run(["rm", "--", *stale], checkout, check=False).returncode != 0:
        return False
    commit = _run(
        ["-c", "commit.gpgsign=false", "commit", "-m", "docs: remove stale completed epic pointers"],
        checkout,
        check=False,
    )
    return commit.returncode == 0


def _resolve_managed_pointer_conflict(
    checkout: Path,
    *,
    meta: WorkMeta | None,
    state: BranchSyncState,
    conflict_paths: tuple[str, ...],
) -> str | None:
    """Keep the live integration spec when its managed base pointer conflicts.

    Activation writes the authoritative document to the new integration branch
    and then writes a pointer at the same active path on its base branch. A later
    base update sees those independently-added files as a conflict even though
    their ownership is unambiguous. Resolve only that single, recognizable
    pointer conflict; all content conflicts remain aborted for explicit review.
    """

    if meta is None or len(conflict_paths) != 1:
        return None
    try:
        live_rel = meta.path.resolve().relative_to(checkout.resolve()).as_posix()
    except ValueError:
        return None
    if conflict_paths != (live_rel,):
        return None

    incoming = "MERGE_HEAD" if state.tier == "epic" else state.base_branch
    pointer = _run(
        ["show", f"{incoming}:{live_rel}"], checkout, check=False
    )
    live = _run(["show", f":2:{live_rel}"], checkout, check=False)
    if pointer.returncode != 0 or live.returncode != 0:
        return None

    pointer_markers = (
        f"id: {state.work_id}",
        f"integration_branch: {state.work_branch}",
        f"Live {state.tier} spec is on branch `{state.work_branch}`",
    )
    if not all(marker in pointer.stdout for marker in pointer_markers):
        return None
    if f"id: {state.work_id}" not in live.stdout:
        return None
    if "integration_worktree:" in live.stdout:
        return None

    if state.tier == "epic":
        from cascade.board.parse import parse_text
        from cascade.epic.activation import _POINTER_BODY

        try:
            candidate = parse_text(pointer.stdout, checkout / live_rel)
        except (SchemaError, ValueError):
            return None
        worktree = checkout.relative_to(locate_trunk(checkout)).as_posix()
        if (candidate.meta.id != state.work_id or candidate.meta.integration_worktree != worktree
                or candidate.meta.integration_branch != state.work_branch
                or candidate.body.strip() != _POINTER_BODY.format(
                    title=candidate.meta.title, branch=state.work_branch, worktree=worktree,
                ).strip()):
            return None
    if _run(["checkout", "--ours", "--", live_rel], checkout, check=False).returncode != 0:
        return None
    if _run(["add", "--", live_rel], checkout, check=False).returncode != 0:
        return None
    if _validated_unmerged_paths(checkout):
        return None
    commit = _run(
        ["-c", "commit.gpgsign=false", "commit", "--no-edit"],
        checkout,
        check=False,
    )
    if commit.returncode != 0 or not _merge_state_clean(checkout):
        return None
    return head_sha(checkout)


def preflight_integration_sync(
    work_id: str, *, root: Path | None = None
) -> BranchSyncUpdateResult:
    """Read-only merge/update preflight for lifecycle callers (no merge attempted)."""

    inspection = inspect_branch_synchronization(work_id, root=root)
    if not inspection.ok:
        return BranchSyncUpdateResult(ok=False, reason=inspection.reason)
    if inspection.update_blocked_reason is not None:
        return BranchSyncUpdateResult(ok=False, reason=inspection.update_blocked_reason)
    return BranchSyncUpdateResult(ok=True)


def preflight_lifecycle_merge_target(
    work_id: str, *, source_work_id: str | None = None, root: Path | None = None
) -> BranchSyncUpdateResult:
    """Preflight the integration checkout that will receive a lifecycle merge."""

    trunk = locate_trunk(resolve_root(root))
    if not has_git(trunk):
        return BranchSyncUpdateResult(ok=False, reason="not_a_git_repo")

    board = merged_board(trunk)
    meta = board.by_id.get(work_id)
    if meta is None:
        return BranchSyncUpdateResult(ok=False, reason="not_found")
    kind = _integration_kind(meta.tier)
    if kind is None:
        return BranchSyncUpdateResult(ok=False, reason="wrong_tier")
    meta = _owner_lifecycle(meta, trunk)
    # Derived monitoring blockage must not prevent the child integration
    # which resolves it. Manual blockage and unrelated lifecycle gates remain.
    derived = meta.status == "blocked" and any(b.blocked_supervisor for b in meta.monitoring_blockers)
    # A Feature can enter the completed column when its PR is opened. An
    # explicitly minted repair Task may finish before that PR is merged. Admit
    # only that owned, active child while the Feature has no terminal rollup.
    completed_feature_repair = False
    if (
        meta.tier == "feature"
        and meta.status == "completed"
        and meta.path.parent.name == "3_completed"
        and source_work_id in meta.children
    ):
        source = board.by_id.get(source_work_id)
        if (
            source is not None
            and source.tier == "task"
            and source.parent == work_id
            and source.status == "active"
            and source.path.parent.name == "2_active"
            and meta.parent
        ):
            from cascade.boss.rollup import feature_completed_recorded

            completed_feature_repair = not feature_completed_recorded(
                work_id, meta.parent, root=trunk
            )
    if not completed_feature_repair and (
        column_for_status(meta.status) != "active"
        or (meta.status != "active" and not derived)
    ):
        return BranchSyncUpdateResult(ok=False, reason="not_active")

    work_branch = integration_branch(kind, work_id)
    if not _branch_exists(trunk, work_branch):
        return BranchSyncUpdateResult(ok=False, reason="branch_missing")

    # This gate is intentionally read-only. Missing checkout repair is a
    # separate owner-authorized recovery action; recreating it here would
    # mutate the registry/worktree before the exact candidate is proved.
    blocked = _preflight_blocked(meta, kind, trunk, repair_missing=False)
    if blocked is not None:
        return BranchSyncUpdateResult(ok=False, reason=blocked)
    return BranchSyncUpdateResult(ok=True)


def preflight_epic_trunk_promotion(
    epic_id: str, *, root: Path | None = None
) -> BranchSyncUpdateResult:
    """Preflight merging ``epic/{id}`` into the operator product-trunk checkout."""

    trunk = locate_trunk(resolve_root(root))
    if not has_git(trunk):
        return BranchSyncUpdateResult(ok=False, reason="not_a_git_repo")

    blocked = _operator_trunk_cleanliness(trunk)
    if blocked is not None:
        return BranchSyncUpdateResult(ok=False, reason=blocked)

    board = merged_board(trunk)
    meta = board.by_id.get(epic_id)
    if meta is not None:
        if meta.tier != "epic":
            return BranchSyncUpdateResult(ok=False, reason="wrong_tier")
        if column_for_status(meta.status) != "active" or meta.status != "active":
            return BranchSyncUpdateResult(ok=False, reason="not_active")
        if _graph_has_inflight_turn(
            epic_id, "epic", root=trunk, feature_id=None
        ):
            return BranchSyncUpdateResult(ok=False, reason="busy")

    current = _current_branch(trunk)
    if current is None:
        return BranchSyncUpdateResult(ok=False, reason="wrong_branch")
    if is_integration_branch(current):
        return BranchSyncUpdateResult(ok=False, reason="wrong_branch")
    try:
        product = resolve_product_trunk(trunk)
    except WorkspaceError:
        return BranchSyncUpdateResult(ok=False, reason="ambiguous_trunk")
    if current != product:
        return BranchSyncUpdateResult(ok=False, reason="wrong_branch")

    return BranchSyncUpdateResult(ok=True)


@dataclass(frozen=True)
class OperatorTrunkInspection:
    """Bounded observation; never authority to discard or publish local work."""

    target: str
    remote: str
    current_branch: str | None
    local_sha: str | None
    remote_sha: str | None
    ahead: int | None
    behind: int | None
    paths: tuple[tuple[str, str], ...]
    omitted_paths: int
    operations: tuple[str, ...]
    ownership: Literal["none", "unknown"]
    generation: str
    reason: str | None
    prerequisite: str
    accepted_sha: str | None = None
    expected_remote_sha: str | None = None
    owner: str = "operator"

    @property
    def ok(self) -> bool:
        return self.reason is None

    def receipt(self) -> dict[str, object]:
        return {**asdict(self), "paths": [list(row) for row in self.paths], "operations": list(self.operations), "ok": self.ok}


def inspect_operator_trunk(
    *, root: Path | None = None, target: str | None = None,
    remote: str | None = None, expected_remote_sha: str | None = None,
    accepted_sha: str | None = None,
) -> OperatorTrunkInspection:
    """Inspect fresh configured trunk without changing branch, index or files.

    Automated writers now use their registered owners, not product trunk.
    The legacy architecture baseline receipt proves a *read* into runtime
    storage, not authorship of any trunk change. No extant writer receipt
    authorizes integrating an otherwise unknown local commit.
    """
    from cascade.watchdog.config import ConfigError, read_automation_config
    from cascade.workspace.closeout import _fetch_target

    trunk = locate_trunk(resolve_root(root))
    deadline = time.monotonic() + 20
    local = remote_sha = current = None
    ahead = behind = None
    rows: list[tuple[str, str]] = []
    operations: list[str] = []
    material = hashlib.sha256()
    reason = None
    configured = target or ""
    selected_remote = remote or ""

    def git(*args: str) -> str:
        result = subprocess.run(["git", "--no-optional-locks", *args], cwd=trunk,
                                env=_env(trunk), capture_output=True, text=True, errors="surrogateescape",
                                timeout=max(0.01, deadline - time.monotonic()))
        if result.returncode or len(result.stdout) > 1024 * 1024:
            raise GitError("trunk inspection evidence unavailable or oversized")
        return result.stdout

    try:
        configured = resolve_product_trunk(trunk)
        selected_remote = remote or read_automation_config(trunk).remote
        if not selected_remote or selected_remote.startswith("-") or any(c.isspace() for c in selected_remote):
            raise GitError("invalid configured remote name")
        current = git("branch", "--show-current").strip() or None
        local = git("rev-parse", "HEAD").strip()
        if target is not None and target != configured:
            reason = "wrong_target"
        else:
            material.update(os.fsencode(git("remote", "get-url", selected_remote)))
            remote_sha = _fetch_target(trunk, selected_remote, configured)
            ahead, behind = map(int, git("rev-list", "--left-right", "--count",
                                          f"{local}...{remote_sha}").split())
            for operation in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD",
                              "REBASE_HEAD", "rebase-merge", "rebase-apply",
                              "sequencer", "BISECT_START"):
                path = Path(git("rev-parse", "--git-path", operation).strip())
                if (trunk / path).exists():
                    operations.append(operation)
            status = git("status", "--porcelain=v1", "-z", "--no-renames",
                         "--untracked-files=all")
            material.update(os.fsencode(status))
            # Include staged object identity and working bytes, not just XY
            # status (two edits to the same path are different generations).
            remaining = 8 * 1024 * 1024
            for entry in filter(None, status.split("\0")):
                if time.monotonic() >= deadline:
                    raise GitError("working evidence inspection timed out")
                code, path = entry[:2], entry[3:]
                rows.append((code, path))
                if "U" in code or code in {"AA", "DD"}:
                    operations.append("unmerged")
                if code[0] not in {" ", "?"}:
                    material.update(os.fsencode(git("ls-files", "--stage", "-z", "--", path)))
                file = trunk / path
                if file.is_symlink():
                    material.update(os.fsencode(os.readlink(file)))
                elif file.is_file():
                    with file.open("rb") as stream:
                        data = stream.read(remaining + 1)
                    if len(data) > remaining:
                        raise GitError("working evidence exceeds inspection budget")
                    remaining -= len(data)
                    material.update(hashlib.sha256(data).digest())
                elif file.exists():
                    raise GitError("working evidence is not a regular file")
            if ahead:
                changed = git("log", "--format=", "--name-only", "-z", "--no-renames",
                              f"{remote_sha}..{local}")
                rows.extend(("commit", path) for path in changed.split("\0") if path)
            if expected_remote_sha is not None and remote_sha != expected_remote_sha:
                reason = "target_changed"
            elif current != configured:
                reason = "wrong_branch"
            elif operations:
                reason = "conflict"
            elif accepted_sha is not None:
                # An acceptance reference is evidence only if its exact commit
                # is reachable from the freshly fetched target. Never resolve
                # a mutable ref or allow a missing object to pass as accepted.
                try:
                    if (
                        len(accepted_sha) not in {40, 64}
                        or any(c not in "0123456789abcdef" for c in accepted_sha)
                        or git("rev-parse", "--verify", f"{accepted_sha}^{{commit}}").strip() != accepted_sha
                    ):
                        raise GitError("accepted reference is not an exact commit")
                    git("merge-base", "--is-ancestor", accepted_sha, remote_sha)
                except GitError:
                    reason = "accepted_merge_unavailable"
            if reason is None and status:
                reason = "dirty_checkout"
            elif reason is None and ahead:
                reason = "diverged"
            if git("rev-parse", "HEAD").strip() != local or (
                git("branch", "--show-current").strip() or None
            ) != current:
                reason = "checkout_changed"
    except (ConfigError, GitError, WorkspaceError, OSError, ValueError, subprocess.SubprocessError):
        reason = reason or "inspection_unavailable"

    rows = sorted(set(rows), key=lambda row: (row[1], row[0]))
    operations = sorted(set(operations))
    material.update(json.dumps([configured, selected_remote, current, local,
                                remote_sha, ahead, behind, rows, operations,
                                reason, accepted_sha], ensure_ascii=True).encode())
    action = {
        "dirty_checkout": "retain the listed staged, unstaged and untracked work in an operator-owned checkout or reviewed branch",
        "diverged": "integrate the preserved local commits through a reviewed branch so trunk can fast-forward",
        "wrong_branch": "preserve the current checkout and return to the configured trunk",
        "conflict": "finish or explicitly reconcile the in-progress Git operation without discarding work",
        "wrong_target": "restore the configured review target or explicitly reconcile its route",
        "target_changed": "refresh remote acceptance and physical board evidence",
        "accepted_merge_unavailable": "re-prove the exact accepted merge on the configured remote target",
        "inspection_unavailable": "restore bounded Git and remote evidence",
    }.get(reason, "refresh the preserved checkout and remote proof")
    prerequisite = (
        f"Preserve local {local or 'unknown'} and remote {remote_sha or 'unknown'}; "
        f"{action} on configured {configured or 'trunk'} and retry"
        if reason else ""
    )
    return OperatorTrunkInspection(
        configured, selected_remote, current, local, remote_sha, ahead, behind,
        tuple((code, path[:512]) for code, path in rows[:20]), max(0, len(rows) - 20), tuple(operations),
        "unknown" if reason else "none", material.hexdigest(), reason,
        prerequisite, accepted_sha, expected_remote_sha,
    )


def synchronize_operator_trunk(
    *, root: Path | None = None, target: str | None = None,
    remote: str | None = None, expected_remote_sha: str | None = None,
    accepted_sha: str | None = None, checkout_owner_id: str | None = None,
) -> OperatorTrunkSyncResult:
    """Prove a clean, exact target after any separately authorized local application."""
    from cascade.workspace.closeout import create_verified_trunk_workspace
    from cascade.workspace.operator_checkout_application import operator_trunk_writer
    from cascade.workspace.operator_checkout_decision import VERIFIED_CLOSEOUT, reconcile_checkout_decision

    trunk = locate_trunk(resolve_root(root))
    with process_lock:
        initial = inspect_operator_trunk(root=trunk, target=target, remote=remote,
                                         expected_remote_sha=expected_remote_sha,
                                         accepted_sha=accepted_sha)

        application = None

        def refused(observation, reason=None, fingerprint=None):
            prerequisite = observation.prerequisite
            if application is not None:
                prerequisite = application.prerequisite or (
                    f"{prerequisite} Local recovery {application.recovery_ref} is retained. "
                    "Use independent review authority for any recovered correction."
                ).strip()
            if not prerequisite and reason == "fast_forward_failed":
                prerequisite = (
                    f"Preserve local {observation.local_sha} and remote {observation.remote_sha}; "
                    "reconcile any ignored files overlapping incoming tracked paths or Git checkout "
                    "errors before retrying the exact fast-forward"
                )
            return OperatorTrunkSyncResult(
                False, observation.target, observation.local_sha,
                observation.remote_sha, "refused", board_fingerprint=fingerprint,
                reason=reason or observation.reason,
                prerequisite=prerequisite or
                "Preserve both heads and re-prove the current checkout and board before retrying",
                detail=prerequisite, inspection=observation,
                recovery_ref=application.recovery_ref if application else None,
            )

        may_reconcile = (
            checkout_owner_id is not None and accepted_sha is not None
            and expected_remote_sha is not None
            and initial.reason in {None, "dirty_checkout", "diverged"}
        )
        if not initial.ok and not may_reconcile:
            return refused(initial)
        try:
            workspace = create_verified_trunk_workspace(
                trunk, target=initial.target, remote=initial.remote)
        except (GitError, OSError, subprocess.SubprocessError):
            return refused(initial, "board_proof_unavailable")
        with workspace:
            if workspace.revision != initial.remote_sha:
                return refused(initial, "target_changed")
            try:
                fingerprint = workspace.verify_history()
            except (GitError, OSError, subprocess.SubprocessError):
                return refused(initial, "target_changed")
            if may_reconcile:
                application = reconcile_checkout_decision(
                    root=trunk, owner_id=checkout_owner_id, gate=VERIFIED_CLOSEOUT, inspection=initial,
                )
                if application is not None:
                    initial = inspect_operator_trunk(
                        root=trunk, target=initial.target, remote=remote,
                        expected_remote_sha=workspace.revision, accepted_sha=accepted_sha,
                    )
                    if application.status != "applied":
                        return refused(initial, "checkout_recovery_wait", fingerprint)
            fenced = inspect_operator_trunk(
                root=trunk, target=initial.target, remote=remote,
                expected_remote_sha=initial.remote_sha, accepted_sha=accepted_sha,
            )
            if fenced.generation != initial.generation or not fenced.ok:
                return refused(fenced, fenced.reason or "checkout_changed", fingerprint)
            if initial.local_sha != initial.remote_sha:
                # Git normally overwrites ignored untracked files when a merge
                # would track them, and merge.autostash may be enabled locally.
                # Neither is permitted at this operator preservation boundary.
                try:
                    with operator_trunk_writer(trunk):
                        latest = inspect_operator_trunk(
                            root=trunk, target=initial.target, remote=remote,
                            expected_remote_sha=initial.remote_sha, accepted_sha=accepted_sha,
                        )
                        if latest.generation != fenced.generation or not latest.ok:
                            return refused(latest, latest.reason or "checkout_changed", fingerprint)
                        _run(
                            ["merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", initial.remote_sha],
                            trunk, check=False,
                        )
                except (GitError, OSError, subprocess.SubprocessError):
                    return refused(fenced, "checkout_writer_unavailable", fingerprint)
            final = inspect_operator_trunk(
                root=trunk, target=initial.target, remote=remote,
                expected_remote_sha=initial.remote_sha, accepted_sha=accepted_sha,
            )
            if not final.ok or final.local_sha != initial.remote_sha:
                return refused(final, final.reason or "fast_forward_failed", fingerprint)
            try:
                if workspace.verify_history() != fingerprint:
                    return refused(final, "board_proof_changed", fingerprint)
            except (GitError, OSError, subprocess.SubprocessError):
                return refused(final, "board_proof_stale", fingerprint)
            latest = inspect_operator_trunk(
                root=trunk, target=initial.target, remote=remote,
                expected_remote_sha=initial.remote_sha, accepted_sha=accepted_sha,
            )
            if latest.generation != final.generation or not latest.ok:
                return refused(latest, latest.reason or "checkout_changed", fingerprint)
            return OperatorTrunkSyncResult(
                True, final.target, final.local_sha, final.remote_sha,
                "current" if initial.local_sha == initial.remote_sha else "fast_forwarded",
                board_fingerprint=fingerprint, inspection=final,
                recovery_ref=application.recovery_ref if application else None,
            )


def merge_lifecycle_source(
    checkout_work_id: str,
    source_branch: str,
    *,
    source_work_id: str | None = None,
    root: Path | None = None,
    candidate_guard: Callable[[Path, str, str], BranchSyncUpdateResult | None] | None = None,
) -> BranchSyncUpdateResult:
    """Merge ``source_branch`` into the integration checkout for ``checkout_work_id``."""

    trunk = locate_trunk(resolve_root(root))
    if not has_git(trunk):
        return BranchSyncUpdateResult(ok=False, reason="not_a_git_repo")

    with process_lock:
        preflight = preflight_lifecycle_merge_target(
            checkout_work_id, source_work_id=source_work_id, root=trunk
        )
        if not preflight.ok:
            return preflight

        if source_work_id is not None:
            board = merged_board(trunk)
            source_meta = board.by_id.get(source_work_id)
            if source_meta is not None:
                feature_id = (
                    source_meta.parent if source_meta.tier == "task" else None
                )
                if _graph_has_inflight_turn(
                    source_work_id,
                    source_meta.tier,
                    root=trunk,
                    feature_id=feature_id,
                ):
                    return BranchSyncUpdateResult(ok=False, reason="busy")
                if source_meta.tier == "task":
                    from cascade.task.worktree import task_worktree_has_changes
                    if task_worktree_has_changes(source_work_id, root=trunk):
                        return BranchSyncUpdateResult(ok=False, reason="source_dirty")

        board = merged_board(trunk)
        meta = board.by_id.get(checkout_work_id)
        if meta is None:
            return BranchSyncUpdateResult(ok=False, reason="not_found")
        kind = _integration_kind(meta.tier)
        if kind is None:
            return BranchSyncUpdateResult(ok=False, reason="wrong_tier")

        checkout = _existing_integration_checkout(trunk, kind, checkout_work_id)
        if checkout is None:
            return BranchSyncUpdateResult(ok=False, reason="checkout_missing")

        if not _branch_exists(trunk, source_branch):
            return BranchSyncUpdateResult(ok=False, reason="branch_missing")

        return merge_exact_lifecycle_candidate(
            trunk,
            checkout,
            source_branch,
            integration_branch(kind, checkout_work_id),
            owner_work_id=checkout_work_id,
            owner_tier=meta.tier,
            owner_parent=meta.parent,
            candidate_guard=candidate_guard,
        )


def reconcile_managed_stack(
    trunk: Path, checkout: Path, state: BranchSyncState,
) -> BranchSyncUpdateResult:
    """Under process_lock, admit only lifecycle advances of the selected stack."""
    from cascade.board.paths import filename_work_id
    from cascade.board.store import scan_physical_board
    from cascade.review import review_record_for_feature
    from cascade.stacked_dispatch import (
        _covering_predecessor, direct_feature_predecessors, feature_dependency_ready,
        read_feature_dispatch_selection,
    )
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    owner = state.work_id
    source, target = state.base_branch, state.work_branch
    source_sha = _ref_commit(trunk, source)
    target_sha = head_sha(checkout)

    heads: dict[str, str] = {}

    def refuse(reason: str, action: str) -> BranchSyncUpdateResult:
        return BranchSyncUpdateResult(
            ok=False, reason=reason, refusal_kind=reason, affected_ids=(owner,),
            detail=f"{owner}: {source}@{source_sha} -> {target}@{target_sha} dependencies={heads}",
            owner_action=f"Feature team for {owner}: {action}",
        )

    with task_lifecycle_lock(root=trunk):
        selection = read_feature_dispatch_selection(owner, root=trunk)
        board = merged_board(trunk)
        meta = board.by_id.get(owner)
        if not meta or not meta.parent or not selection or not selection.predecessor_id:
            return refuse("missing_authority", "restore the registered stack selection")
        pred = selection.predecessor_id
        epic = integration_branch("epic", meta.parent)
        epic_sha = _ref_commit(trunk, epic)
        if (not source_sha or not target_sha or not epic_sha or selection.base_branch != source
                or source != integration_branch("feature", pred)
                or pred not in direct_feature_predecessors(meta, board)):
            return refuse("missing_authority", "verify the selected dependency and Epic heads")

        def reviews():
            return {key: review_record_for_feature(key, root=trunk)
                    for key in [owner, *direct_feature_predecessors(meta, board)]}

        records = reviews()
        if records[pred] and records[pred].get("closed"):
            return refuse("stale_review", "refresh the open predecessor review")
        dependent = records[owner]
        if dependent is not None and (
            dependent.get("source_branch") != target or dependent.get("target_branch") != source
            or not dependent.get("url") or dependent.get("closed")
        ):
            return refuse("stale_review", "verify the original dependent review and target")
        branches = {}
        for dep in direct_feature_predecessors(meta, board):
            record = records[dep]
            branch = integration_branch("feature", dep)
            if not record or not record.get("url") or record.get("source_branch") != branch:
                return refuse("missing_authority", f"verify original review for {dep}")
            if not record.get("closed"):
                branches[dep] = branch
        covering = _covering_predecessor(
            branches, epic_branch=epic, require_epic=len(branches) < len(records) - 1,
            root=trunk, observed=heads, reviews=records,
        )
        if heads.get(source) != source_sha:
            return refuse("heads_changed", "refresh the selected predecessor head")
        if covering != pred:
            return refuse("uncovered_dependency", "verify one covering predecessor for all declared dependencies")
        bases = _run(["merge-base", "--all", source_sha, target_sha], trunk, check=False)
        if bases.returncode or len(bases.stdout.split()) != 1:
            return refuse("ambiguous_base", "establish one common stack base")
        base = bases.stdout.strip()
        changes = _run(["diff", "--name-only", "--no-renames", "-z", base, source_sha],
                       trunk, check=False)
        paths = changes.stdout.rstrip("\0").split("\0") if changes.stdout else []
        if changes.returncode or any(
            not path.startswith(("docs/epics/", "docs/features/", "docs/tasks/"))
            or not path.endswith(".md") or not filename_work_id(Path(path)) for path in paths
        ):
            return refuse("product_divergence", "integrate product changes through review")

        def guard(candidate: Path, proven_source: str, proven_target: str) -> BranchSyncUpdateResult | None:
            if (source_sha, target_sha) != (proven_source, proven_target) or _ref_commit(trunk, epic) != epic_sha:
                return refuse("heads_changed", "refresh the stack and repeat proof")
            live = merged_board(trunk).by_id.get(owner)
            if not live or live.parent != meta.parent or live.depends_on != meta.depends_on:
                return refuse("dependency_changed", "refresh the declared stack before retrying")
            if read_feature_dispatch_selection(owner, root=trunk) != selection or reviews() != records:
                return refuse("stale_review", "refresh selection and original review identities")
            for work_id in (owner, *branches):
                entry = board.by_id.get(work_id)
                if not entry or _existing_integration_checkout(trunk, "feature", work_id) is None:
                    return refuse("missing_authority", f"restore the registered checkout for {work_id}")
                blocked = _preflight_blocked(entry, "feature", trunk, repair_missing=False)
                if blocked:
                    return refuse(blocked, f"obtain a clean idle checkout for {work_id}")
            try:
                physical = scan_physical_board(candidate)
            except SchemaError as exc:
                return refuse("invalid_board", str(exc))
            current = physical.by_id.get(owner)
            if (not current or current.parent != meta.parent or current.status != meta.status
                    or current.depends_on != meta.depends_on
                    or not feature_dependency_ready(current, physical, root=trunk)
                    or not feature_dependency_ready(meta, merged_board(trunk), root=trunk)):
                return refuse("dependency_changed", "verify the canonical owner and all dependencies")
            for dep in meta.depends_on:
                if dep not in physical.by_id:
                    return refuse("dependency_missing", f"restore {dep} on the candidate board")
            if (_ref_commit(trunk, epic) != epic_sha
                    or any(_ref_commit(trunk, branch) != sha for branch, sha in heads.items())):
                return refuse("heads_changed", "refresh all dependency heads and repeat proof")
            return None

        result = merge_exact_lifecycle_candidate(
            trunk, checkout, source, target, owner_work_id=owner, owner_tier="feature",
            owner_parent=meta.parent, candidate_guard=guard,
        )
        if result.ok:
            return result
        evidence = refuse(result.reason or "invariant", "resolve the refusal and repeat stack proof")
        return replace(
            result, refusal_kind=result.refusal_kind or result.reason,
            detail=f"{evidence.detail} {result.detail}".strip(),
            owner_action=result.owner_action or evidence.owner_action,
            affected_ids=result.affected_ids or (owner,),
        )


def merge_exact_lifecycle_candidate(
    repository: Path,
    checkout: Path,
    source_ref: str,
    target_ref: str,
    *,
    prefer_source_paths: tuple[str, ...] = (),
    owner_work_id: str | None = None,
    owner_tier: str | None = None,
    owner_parent: str | None = None,
    owner_must_match_checkout: bool = True,
    candidate_guard: Callable[[Path, str, str], BranchSyncUpdateResult | None] | None = None,
) -> BranchSyncUpdateResult:
    """Prove and merge one exact lifecycle pair without mutating on refusal."""

    from cascade.review_validation import (
        ExactMergeCandidate,
        MergeCandidateRefusal,
        TerminalHistoryRefusal,
        materialize_exact_merge_candidate,
        prove_accepted_terminal_history,
    )

    source_sha = _ref_commit(repository, source_ref)
    target_sha = head_sha(checkout)
    if source_sha is None:
        return BranchSyncUpdateResult(ok=False, reason="branch_missing")
    if target_sha is None:
        return BranchSyncUpdateResult(ok=False, reason="invariant")
    if _ref_commit(repository, target_ref) != target_sha:
        return BranchSyncUpdateResult(
            ok=False,
            reason="target_changed",
            refusal_kind="target_changed",
            detail=f"target {target_ref} does not name checkout head {target_sha}",
            owner_action="refresh the target and prove a new exact candidate",
        )

    history_repository = repository
    history_revision = target_sha
    history_candidate_root: Path | None = None
    history_owner_root = repository
    bound_owner: Path | None = None
    if owner_work_id is not None:
        owner_binding = _bind_lifecycle_mutation_owner(
            repository,
            checkout,
            owner_work_id,
            owner_tier,
            owner_parent,
            must_match_checkout=owner_must_match_checkout,
        )
        if isinstance(owner_binding, BranchSyncUpdateResult):
            return owner_binding
        bound_owner, split_owner = owner_binding
        history_owner_root = bound_owner
        if split_owner:
            owner_revision = head_sha(bound_owner)
            if owner_revision is None or _worktree_cleanliness(bound_owner) is not None:
                return _owner_evidence_refusal(
                    owner_work_id,
                    "the canonical tracking owner is not a clean pinned checkout",
                    "restore or commit the canonical tracking owner, then prove a new candidate",
                )
            history_repository = bound_owner
            history_revision = owner_revision
            history_candidate_root = bound_owner

    with materialize_exact_merge_candidate(
        repository,
        source_sha,
        target_sha,
        prefer_source_paths=prefer_source_paths,
    ) as materialized:
        if isinstance(materialized, MergeCandidateRefusal):
            return BranchSyncUpdateResult(
                ok=False,
                reason=(
                    "branch_conflict"
                    if materialized.kind == "conflict"
                    else f"candidate_{materialized.kind}"
                ),
                conflict_paths=materialized.conflicted_paths,
                refusal_kind=materialized.kind,
                detail=materialized.message,
                owner_action=materialized.owner_action,
            )
        assert isinstance(materialized, ExactMergeCandidate)
        if history_candidate_root is not None:
            product_history = prove_accepted_terminal_history(
                repository,
                materialized,
                target_sha,
                candidate_board_root=materialized.checkout,
                owner_root=history_owner_root,
                target_ref=target_ref,
            )
            if isinstance(product_history, TerminalHistoryRefusal):
                return BranchSyncUpdateResult(
                    ok=False,
                    reason=f"board_history_{product_history.kind}",
                    refusal_kind=product_history.kind,
                    detail=product_history.reason,
                    owner_action=product_history.owner_action,
                    affected_ids=product_history.affected_ids,
                    evidence_paths=product_history.paths,
                )
        history = prove_accepted_terminal_history(
            history_repository,
            materialized,
            history_revision,
            accepted_repository=history_repository,
            candidate_board_root=history_candidate_root,
            owner_root=history_owner_root,
            target_ref=target_ref if history_repository == repository else None,
        )
        if isinstance(history, TerminalHistoryRefusal):
            return BranchSyncUpdateResult(
                ok=False,
                reason=f"board_history_{history.kind}",
                refusal_kind=history.kind,
                detail=history.reason,
                owner_action=history.owner_action,
                affected_ids=history.affected_ids,
                evidence_paths=history.paths,
            )

        if owner_work_id is not None:
            refreshed = _bind_lifecycle_mutation_owner(
                repository,
                checkout,
                owner_work_id,
                owner_tier,
                owner_parent,
                must_match_checkout=owner_must_match_checkout,
            )
            if isinstance(refreshed, BranchSyncUpdateResult):
                return refreshed
            refreshed_owner, refreshed_split = refreshed
            if refreshed_owner != bound_owner:
                return _owner_evidence_refusal(
                    owner_work_id,
                    "the canonical mutation owner changed after candidate proof",
                    "refresh the owner and prove a new exact candidate",
                )
            if refreshed_split and (
                head_sha(refreshed_owner) != history_revision
                or _worktree_cleanliness(refreshed_owner) is not None
            ):
                return _owner_evidence_refusal(
                    owner_work_id,
                    "the canonical tracking owner changed after candidate proof",
                    "refresh the tracking owner and prove a new exact candidate",
                )

        if candidate_guard is not None:
            refusal = candidate_guard(materialized.checkout, materialized.source_sha, materialized.target_sha)
            if refusal is not None:
                return refusal

        # Fence both moving refs after the fresh scan/proof.  Merge the proven
        # source object, not a ref that could move between this check and Git.
        if _ref_commit(repository, source_ref) != materialized.source_sha:
            return BranchSyncUpdateResult(
                ok=False,
                reason="source_changed",
                refusal_kind="source_changed",
                detail=f"source {source_ref} moved after candidate proof",
                owner_action="refresh both heads and prove a new exact candidate",
            )
        if (
            head_sha(checkout) != materialized.target_sha
            or _ref_commit(repository, target_ref) != materialized.target_sha
        ):
            return BranchSyncUpdateResult(
                ok=False,
                reason="target_changed",
                refusal_kind="target_changed",
                detail=f"target {target_ref} moved after candidate proof",
                owner_action="refresh the target and prove a new exact candidate",
            )

        merge = _run(
            ["merge", "--no-commit", "--no-ff", materialized.source_sha],
            checkout,
            check=False,
        )
        if merge.returncode != 0:
            conflict_paths = _validated_unmerged_paths(checkout)
            safe_preference = bool(prefer_source_paths) and all(
                path
                and not Path(path).is_absolute()
                and ".." not in Path(path).parts
                for path in prefer_source_paths
            )
            if safe_preference and set(conflict_paths) == set(prefer_source_paths):
                resolved = _run(
                    ["checkout", materialized.source_sha, "--", *prefer_source_paths],
                    checkout,
                    check=False,
                )
                conflict_paths = _validated_unmerged_paths(checkout)
                if resolved.returncode == 0 and not conflict_paths:
                    merge = resolved
            if merge.returncode != 0:
                _run(["merge", "--abort"], checkout, check=False)
                return BranchSyncUpdateResult(
                    ok=False,
                    reason="branch_conflict" if conflict_paths else "invariant",
                    conflict_paths=conflict_paths,
                )

        merge_head = _run(["rev-parse", "-q", "MERGE_HEAD"], checkout, check=False)
        if merge_head.returncode != 0:
            return BranchSyncUpdateResult(
                ok=True, merge_sha=head_sha(checkout), no_op=True
            )
        observed_tree = _run(["write-tree"], checkout, check=False)
        if (
            observed_tree.returncode != 0
            or observed_tree.stdout.strip() != materialized.result_tree
        ):
            _run(["merge", "--abort"], checkout, check=False)
            return BranchSyncUpdateResult(
                ok=False,
                reason="candidate_result_changed",
                refusal_kind="target_changed",
                detail="the real merge tree did not match the proven candidate tree",
                owner_action="refresh both heads and prove a new exact candidate",
            )
        committed = _run(
            ["-c", "commit.gpgsign=false", "commit", "--no-edit"],
            checkout,
            check=False,
        )
        if committed.returncode != 0:
            _run(["merge", "--abort"], checkout, check=False)
            return BranchSyncUpdateResult(ok=False, reason="invariant")
        return BranchSyncUpdateResult(ok=True, merge_sha=head_sha(checkout))


def same_delivery_commit(repo: Path, original: str, current: str) -> bool:
    """Prove a metadata rewrite without admitting a different integration history."""
    import re

    def signature(sha: str) -> tuple[list[str], str] | None:
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):
            return None
        result = _run(
            ["--no-replace-objects", "show", "-s",
             "--format=%H %T %P%n%(trailers:key=Cascade-Task,valueonly)", sha],
            repo, check=False,
        )
        header, _, owners = result.stdout.partition("\n")
        fields = header.split()
        if result.returncode or len(fields) not in (3, 4) or fields[0] != sha:
            return None
        return fields[1:], owners.strip()

    saved = signature(original)
    return saved is not None and saved == signature(current)


def _ref_commit(repo: Path, ref: str) -> str | None:
    result = _run(["rev-parse", "--verify", f"{ref}^{{commit}}"], repo, check=False)
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def _integration_kind(tier: WorkTier) -> IntegrationKind | None:
    if tier == "epic":
        return "epic"
    if tier == "feature":
        return "feature"
    if tier == "task":
        return "task"
    return None


def _resolve_base_branch(meta: WorkMeta, trunk: Path) -> str | None:
    if meta.tier == "epic":
        try:
            return resolve_product_trunk(trunk)
        except WorkspaceError:
            return None
    if meta.tier == "feature":
        epic_id = meta.parent or ""
        if not epic_id:
            return None
        return review_target_branch(meta.id, epic_id, root=trunk)
    if meta.tier == "task":
        parent = meta.parent
        if not parent:
            return None
        return integration_branch("feature", parent)
    return None


def _resolve_integration_checkout(
    trunk: Path, kind: IntegrationKind, work_id: str
) -> Path | None:
    entry = repair_missing_worktree(kind, work_id, trunk=trunk)
    if entry is None or not entry.path.is_dir():
        return None
    return entry.path


def _existing_integration_checkout(
    trunk: Path, kind: IntegrationKind, work_id: str
) -> Path | None:
    """Return the registered checkout without repairing or publishing state."""

    from cascade.workspace.integration_worktree import get_integration_worktree

    entry = get_integration_worktree(trunk, kind, work_id)
    if entry is None or not entry.path.is_dir():
        return None
    if kind == "epic":
        from cascade.workspace.integration_worktree import integration_worktree_path

        expected = integration_worktree_path(kind, work_id, trunk=trunk)
        if (entry.path != expected or entry.path.is_symlink()
                or entry.branch != integration_branch(kind, work_id)
                or not (entry.path / ".git").is_file()
                or entry.path.resolve() != expected):
            return None
        common = _run(["rev-parse", "--path-format=absolute", "--git-common-dir"],
                      entry.path, check=False)
        if common.returncode or Path(common.stdout.strip()).resolve() != (trunk / ".git").resolve():
            return None
    return entry.path


def _owner_evidence_refusal(
    work_id: str, detail: str, owner_action: str
) -> BranchSyncUpdateResult:
    return BranchSyncUpdateResult(
        ok=False,
        reason="board_history_evidence_unavailable",
        refusal_kind="evidence_unavailable",
        detail=f"{work_id}: {detail}",
        owner_action=owner_action,
        affected_ids=(work_id,),
    )


def _bind_lifecycle_mutation_owner(
    repository: Path,
    checkout: Path,
    work_id: str,
    tier: str | None,
    parent: str | None,
    *,
    must_match_checkout: bool,
) -> tuple[Path, bool] | BranchSyncUpdateResult:
    """Bind the exact registered product/tracking owner without repairing it."""

    from cascade.board.context import get_project_context
    from cascade.workspace.errors import MutationOwnerError
    from cascade.workspace.integration_worktree import resolve_mutation_owner

    try:
        owner = resolve_mutation_owner(
            work_id, trunk=repository, tier=tier, parent=parent
        ).resolve()
    except MutationOwnerError as exc:
        return _owner_evidence_refusal(work_id, exc.reason, exc.action)

    project = get_project_context()
    split_owner = bool(
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
    )
    if split_owner:
        target = locate_trunk(project.target.root).resolve()
        tracking = locate_trunk(project.tracking.root).resolve()
        if repository.resolve() != target or not (
            owner == tracking or owner.is_relative_to(tracking / ".cascade")
        ):
            return _owner_evidence_refusal(
                work_id,
                "the registered product/tracking roots do not match this merge boundary",
                "retry from the registered product root after repairing tracking ownership",
            )
    elif must_match_checkout and owner != checkout.resolve():
        return _owner_evidence_refusal(
            work_id,
            f"registered owner {owner} is not merge checkout {checkout.resolve()}",
            "restore the exact registered checkout before proving a new candidate",
        )
    return owner, split_owner


def _preflight_blocked(
    meta: WorkMeta,
    kind: IntegrationKind,
    trunk: Path,
    *,
    ignore_inflight: bool = False,
    repair_missing: bool = True,
) -> SyncBlockReason | None:
    feature_id = meta.parent if meta.tier == "task" else None
    if not ignore_inflight and _graph_has_inflight_turn(
        meta.id, meta.tier, root=trunk, feature_id=feature_id
    ):
        return "busy"

    checkout = (
        _resolve_integration_checkout(trunk, kind, meta.id)
        if repair_missing
        else _existing_integration_checkout(trunk, kind, meta.id)
    )
    if checkout is None:
        return "checkout_missing"

    expected = integration_branch(kind, meta.id)
    current = _current_branch(checkout)
    if current != expected:
        return "wrong_branch"

    return _worktree_cleanliness(checkout)


def _worktree_cleanliness(repo: Path) -> SyncBlockReason | None:
    if _run(["diff", "--cached", "--quiet", "HEAD"], repo, check=False).returncode != 0:
        return "dirty_index"
    if _run(["diff", "--quiet", "HEAD"], repo, check=False).returncode != 0:
        return "local_changes"
    untracked = _run(
        ["ls-files", "--others", "--exclude-standard"], repo, check=False
    )
    untracked_source = [
        path
        for path in untracked.stdout.splitlines()
        if path and not _managed_runtime_path(path)
    ]
    if untracked.returncode != 0 or untracked_source:
        return "local_changes"
    return None


def _managed_runtime_path(rel: str) -> bool:
    return rel.startswith(
        (".cascade/", "docs/_queue/", "docs/_comments/", "docs/_war_room/")
    )


def _operator_trunk_ignored(rel: str) -> bool:
    return _managed_runtime_path(rel)


def _operator_trunk_cleanliness(repo: Path) -> SyncBlockReason | None:
    """Product-trunk cleanliness for epic promotion (ignore linked worktree mounts)."""

    if _run(["diff", "--cached", "--quiet", "HEAD"], repo, check=False).returncode != 0:
        return "dirty_index"
    diff = _run(["diff", "--name-only", "HEAD"], repo, check=False)
    if diff.returncode != 0:
        return "local_changes"
    operator_changes = [
        path
        for path in diff.stdout.splitlines()
        if path and not _operator_trunk_ignored(path)
    ]
    if operator_changes:
        return "local_changes"
    untracked = _run(
        ["ls-files", "--others", "--exclude-standard"], repo, check=False
    )
    if untracked.returncode != 0:
        return "local_changes"
    operator_untracked = [
        path
        for path in untracked.stdout.splitlines()
        if path and not _operator_trunk_ignored(path)
    ]
    if operator_untracked:
        return "local_changes"
    return None


def _ahead_behind(
    repo: Path, work_branch: str, base_branch: str
) -> tuple[int | None, int | None]:
    result = _run(
        [
            "rev-list",
            "--left-right",
            "--count",
            f"{work_branch}...{base_branch}",
        ],
        repo,
        check=False,
    )
    if result.returncode != 0:
        return None, None
    parts = result.stdout.strip().split()
    if len(parts) != 2:
        return None, None
    try:
        ahead = int(parts[0])
        behind = int(parts[1])
    except ValueError:
        return None, None
    return ahead, behind


def _current_branch(repo: Path) -> str | None:
    result = _run(["rev-parse", "--abbrev-ref", "HEAD"], repo, check=False)
    if result.returncode != 0:
        return None
    name = result.stdout.strip()
    if not name or name == "HEAD":
        return None
    return name


def _branch_exists(repo: Path, branch: str) -> bool:
    result = _run(["show-ref", "--verify", f"refs/heads/{branch}"], repo, check=False)
    return result.returncode == 0


def validated_unmerged_paths(repo: Path) -> tuple[str, ...]:
    """Repository-relative unmerged paths during an in-progress merge (validated)."""

    return _validated_unmerged_paths(repo)


def _validated_unmerged_paths(repo: Path) -> tuple[str, ...]:
    conflicts = _run(
        ["diff", "--name-only", "--diff-filter=U", "-z"], repo, check=False
    )
    if conflicts.returncode != 0:
        return ()
    raw = [path for path in conflicts.stdout.split("\0") if path]
    repo_root = repo.resolve()
    validated: list[str] = []
    for rel in raw:
        if not rel or rel.startswith("/") or ".." in Path(rel).parts:
            continue
        resolved = (repo_root / rel).resolve()
        try:
            resolved.relative_to(repo_root)
        except ValueError:
            continue
        validated.append(Path(rel).as_posix())
    return tuple(validated)


def _merge_state_clean(repo: Path) -> bool:
    merge_head = _run(["rev-parse", "-q", "MERGE_HEAD"], repo, check=False)
    return merge_head.returncode != 0


def stack_objects_current(root: Path, source: str, merge: str, observed: str, branch: str) -> bool:
    """Check exact commits without installing a deleted branch or trusting replace refs."""
    if not all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (source, merge, observed)):
        return False

    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", "--no-replace-objects", *args], cwd=root, text=True,
            stderr=subprocess.DEVNULL, timeout=20,
        ).strip()

    try:
        remote = "origin" in git("remote").splitlines()
        ref = f"refs/heads/{branch}"
        if remote:
            advertised = git("ls-remote", "--heads", "origin", ref)
            if advertised != f"{observed}\t{ref}" and (advertised or not branch.startswith("feat/")):
                return False
        for sha in (source, merge, observed):
            try:
                kind = git("cat-file", "-t", sha)
            except subprocess.CalledProcessError:
                if not remote:
                    return False
                git("fetch", "--no-tags", "--no-write-fetch-head", "origin", sha)
                kind = git("cat-file", "-t", sha)
            if kind != "commit":
                return False
        git("merge-base", "--is-ancestor", source, merge)
        git("merge-base", "--is-ancestor", merge, observed)
        return not remote or git("ls-remote", "--heads", "origin", ref) == advertised
    except (OSError, subprocess.SubprocessError):
        return False
