"""Human-path local merges on stacked integration branches (no push, no Boss tools).

Merge targets: task → feat/{parent}, feature → epic/{parent}, epic → product trunk.
Git merge/checkout runs in integration worktrees; operator ``--root`` stays on the trunk.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cascade.board.context import resolve_root
from cascade.board.errors import NotFound
from cascade.board.gitutil import _run, has_git, head_sha
from cascade.board.paths import column_for_status
from cascade.board.store import list_board, move_doc, read_doc
from cascade.watchdog.events import append_event
from cascade.watchdog.types import Event


@dataclass(frozen=True)
class MergeResult:
    ok: bool
    reason: str | None = None
    merge_sha: str | None = None
    branch: str | None = None
    target_branch: str | None = None
    conflict_paths: tuple[str, ...] = ()
    refusal_kind: str | None = None
    detail: str = ""
    owner_action: str = ""
    affected_ids: tuple[str, ...] = ()
    evidence_paths: tuple[str, ...] = ()


def _architecture_gate_refusal(work_id: str, boundary: str, root: Path) -> str | None:
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.workspace.architecture_review import ArchitectureProposalError

    try:
        require_lifecycle_review_gate(work_id, boundary, root=root)  # type: ignore[arg-type]
    except ArchitectureProposalError as exc:
        return str(exc)
    return None


def _merge_result_from_sync(
    sync,
    *,
    branch: str,
    target_branch: str | None = None,
) -> MergeResult:
    reason = sync.reason
    if reason == "checkout_missing":
        reason = "merge_target_missing"
    return MergeResult(
        ok=sync.ok,
        reason=reason,
        merge_sha=sync.merge_sha,
        branch=branch,
        target_branch=target_branch,
        conflict_paths=sync.conflict_paths,
        refusal_kind=sync.refusal_kind,
        detail=sync.detail,
        owner_action=sync.owner_action,
        affected_ids=sync.affected_ids,
        evidence_paths=sync.evidence_paths,
    )


def merge_task_branch(task_id: str, *, root: Path | None = None) -> MergeResult:
    """Serialize the hold recheck with Task integration and completion."""

    trunk = resolve_root(root)
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=trunk):
        return _merge_task_branch(task_id, root=trunk)


def _merge_task_branch(task_id: str, *, root: Path) -> MergeResult:
    """Merge ``task/{task_id}`` into ``feat/{feature_id}`` and complete the task."""

    trunk = resolve_root(root)
    branch = f"task/{task_id}"

    try:
        task = read_doc(task_id, root=trunk)
    except NotFound:
        return MergeResult(ok=False, reason="task_not_found", branch=branch)

    if task.meta.tier != "task":
        return MergeResult(ok=False, reason="wrong_tier", branch=branch)

    if column_for_status(task.meta.status) != "active":
        return MergeResult(ok=False, reason="wrong_column", branch=branch)
    if task.meta.status != "active":
        return MergeResult(ok=False, reason="not_mergeable", branch=branch)

    feature_id = task.meta.parent
    if not feature_id:
        return MergeResult(ok=False, reason="missing_parent", branch=branch)
    from cascade.board.context import get_project_context

    project = get_project_context()
    if (
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
    ):
        from cascade.workspace.integration_worktree import merged_board

        feature = merged_board(trunk).by_id.get(feature_id)
        if (
            feature is None
            or feature.tier != "feature"
            or feature.status != "active"
            or feature.path.parent.name != "2_active"
        ):
            return MergeResult(ok=False, reason="not_active", branch=branch)
    from cascade.comments.gate import refusal_if_blocked

    if blocked := refusal_if_blocked(task_id, root=trunk):
        return MergeResult(ok=False, reason=blocked, branch=branch)
    if refusal := _architecture_gate_refusal(task_id, "merge", trunk):
        return MergeResult(ok=False, reason=refusal, branch=branch)

    if not has_git(trunk):
        return MergeResult(ok=False, reason="not_a_git_repo", branch=branch)

    aligned, align_reason = _operator_on_product_trunk(trunk)
    if not aligned:
        return MergeResult(ok=False, reason=align_reason or "wrong_branch", branch=branch)

    target_branch = f"feat/{feature_id}"
    from cascade.workspace.branch_synchronization import merge_lifecycle_source
    from cascade.workspace.integration_worktree import get_integration_worktree

    registered = get_integration_worktree(trunk, "feature", feature_id)
    merge_root = (
        registered.path
        if registered is not None and registered.path.is_dir()
        else None
    )
    pre_merge_sha = head_sha(merge_root) if merge_root is not None else None
    worktree_clean = _worktree_clean(merge_root) if merge_root is not None else False

    from cascade.watchdog.config import read_automation_config
    from cascade.workspace.branch_synchronization import BranchSyncUpdateResult

    def check_acceptance(_checkout: Path, source: str, target: str) -> BranchSyncUpdateResult | None:
        from cascade.task.execution import execution_view
        from cascade.task_rollup import matches_validated_pair, pending_task_merges, queued_delivery_evidence

        evidence = queued_delivery_evidence(task_id, root=trunk)
        review = (execution_view(task_id, root=trunk) or {}).get("task_review") or {}
        if (not evidence or task_id not in pending_task_merges(trunk)
                or review.get("decision") != "accept" or review.get("feature_id") != feature_id
                or review.get("evidence") != evidence):
            return BranchSyncUpdateResult(ok=False, reason="task_review_required")
        if not matches_validated_pair(task_id, evidence, source, target, root=trunk):
            return BranchSyncUpdateResult(ok=False, reason="delivery_heads_moved")
        return None

    automated = read_automation_config(trunk).enabled
    sync = merge_lifecycle_source(
        feature_id,
        branch,
        source_work_id=task_id,
        root=trunk,
        candidate_guard=check_acceptance if automated else None,
    )
    if not sync.ok:
        return _merge_result_from_sync(
            sync, branch=branch, target_branch=target_branch
        )

    if merge_root is None:
        merge_root = _feature_merge_checkout(trunk, feature_id)

    merge_sha = sync.merge_sha
    created_merge_commit = (
        pre_merge_sha is not None
        and merge_sha is not None
        and merge_sha != pre_merge_sha
    )

    handoff = dict(task_id=task_id, branch=branch, merge_sha=merge_sha, target_branch=target_branch)
    try:
        if automated:
            from cascade.task.action_recovery import set_pending_task_handoff

            set_pending_task_handoff(task_id, handoff, root=trunk)
        move_doc(task_id, "completed", root=merge_root)
        _sync_task_completed_on_trunk(trunk, task_id, merge_root)
        if _remove_superseded_feature_copy(merge_root, feature_id, trunk):
            merge_sha = head_sha(merge_root)
    except Exception:
        # Roll back only the exact merge commit created from the previously
        # clean checkout.  If any later lifecycle write advanced or dirtied the
        # owner, preserve it for recovery instead of resetting another change.
        if (
            worktree_clean
            and created_merge_commit
            and head_sha(merge_root) == merge_sha
            and _worktree_clean(merge_root)
        ):
            _run(["reset", "--merge", pre_merge_sha], merge_root, check=False)
        return MergeResult(
            ok=False,
            reason="post_merge_failed",
            branch=branch,
            target_branch=target_branch,
        )

    deliver_task_handoff(handoff, root=trunk, queued=automated)
    try:
        message = f"Task {task_id} merged into {target_branch}."
        append_event(
            "war_room",
            Event(
                type="Toast",
                ts=datetime.now(timezone.utc),
                payload={
                    "kind": "task_merged",
                    "id": task_id,
                    "message": message,
                    "body": message,
                },
                dest="war_room",
            ),
            root=trunk,
        )
    except Exception:
        pass

    from cascade.task.worktree import get_task_run

    run = get_task_run(task_id)
    if run is not None:
        run.state = "merged"
    from cascade.task.execution import mark_terminal

    mark_terminal(task_id, "succeeded", root=trunk)
    from cascade.task.failure import schedule_task_teardown

    schedule_task_teardown(task_id)

    return MergeResult(
        ok=True,
        merge_sha=merge_sha,
        branch=branch,
        target_branch=target_branch,
    )


def deliver_task_handoff(handoff: dict, *, root: Path, queued: bool = True) -> None:
    """Replay the notification alone, including after a lost append acknowledgement."""
    import logging

    from cascade.task.action_recovery import load_action, set_pending_task_handoff
    from cascade.task.lifecycle_lock import task_lifecycle_lock
    from cascade.watchdog.events import read_events

    task_id = handoff["task_id"]
    feature_id = handoff["target_branch"].removeprefix("feat/")
    with task_lifecycle_lock(root=root):
        try:
            if queued:
                action = load_action(f"{task_id}:queued_merge", root=root)
                if not action or action.get("pending_task_handoff") != handoff:
                    return
            events, _ = read_events(feature_id, 0, root=root)
            if not any(e.type == "TaskMerged" and e.payload == handoff for e in events):
                append_event(feature_id, Event(
                    type="TaskMerged", ts=datetime.now(timezone.utc), payload=handoff, dest=feature_id,
                ), root=root)
            if queued:
                set_pending_task_handoff(task_id, None, root=root)
        except Exception:
            logging.getLogger(__name__).exception("Unable to deliver TaskMerged for %s", task_id)


def _remove_superseded_feature_copy(
    merge_root: Path | None, feature_id: str, trunk: Path
) -> bool:
    """Drop the completed parent copy carried by a late Task snapshot.

    A repair reactivates the Feature by moving its document.  A Task cut from
    the completed generation can otherwise reintroduce the old path when its
    validated branch is finally merged, leaving two documents with one ID.
    The durable repair receipt names both exact paths, so no unrelated parent
    document is eligible for this cleanup.
    """

    if merge_root is None:
        return False
    from cascade.feature.repair import current_feature_repair_record

    repair = current_feature_repair_record(feature_id, root=trunk)
    if repair is None:
        return False
    prior = repair.get("prior_document_path")
    active = repair.get("intended_active_path")
    if not isinstance(prior, str) or not isinstance(active, str):
        return False
    prior_path = merge_root / prior
    active_path = merge_root / active
    if not prior_path.is_file():
        return False
    if not active_path.is_file():
        introduction_commit = repair.get("introduction_commit")
        if not isinstance(introduction_commit, str) or not introduction_commit:
            return False
        restored = _run(
            ["checkout", introduction_commit, "--", active], merge_root, check=False
        )
        if restored.returncode != 0 or not active_path.is_file():
            return False
    removed = _run(["rm", "--", prior], merge_root, check=False)
    if removed.returncode != 0:
        return False
    committed = _run(
        [
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            f"docs: retain active repair for {feature_id}",
            "--",
            prior,
            active,
        ],
        merge_root,
        check=False,
    )
    return committed.returncode == 0


def merge_feature_branch(feature_id: str, *, root: Path | None = None) -> MergeResult:
    """Serialize the hold recheck with Feature integration."""

    trunk = resolve_root(root)
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=trunk):
        return _merge_feature_branch(feature_id, root=trunk)


def _merge_feature_branch(feature_id: str, *, root: Path) -> MergeResult:
    """Merge ``feat/{feature_id}`` into ``epic/{epic_id}`` when branches exist."""

    trunk = resolve_root(root)
    source_branch = f"feat/{feature_id}"

    if not has_git(trunk):
        return MergeResult(ok=True, branch=source_branch)

    try:
        feature = read_doc(feature_id, root=trunk)
    except NotFound:
        return MergeResult(ok=False, reason="feature_not_found", branch=source_branch)

    if feature.meta.tier != "feature":
        return MergeResult(ok=False, reason="wrong_tier", branch=source_branch)
    from cascade.comments.gate import refusal_if_blocked

    if blocked := refusal_if_blocked(feature_id, root=trunk):
        return MergeResult(ok=False, reason=blocked, branch=source_branch)
    if refusal := _architecture_gate_refusal(feature_id, "merge", trunk):
        return MergeResult(ok=False, reason=refusal, branch=source_branch)

    epic_id = feature.meta.parent
    if not epic_id:
        return MergeResult(ok=False, reason="missing_parent", branch=source_branch)

    target_branch = f"epic/{epic_id}"

    aligned, align_reason = _operator_on_product_trunk(trunk)
    if not aligned:
        return MergeResult(
            ok=False,
            reason=align_reason or "wrong_branch",
            branch=source_branch,
            target_branch=target_branch,
        )

    from cascade.workspace.branch_synchronization import merge_lifecycle_source

    sync = merge_lifecycle_source(
        epic_id,
        source_branch,
        source_work_id=feature_id,
        root=trunk,
    )
    if not sync.ok:
        return _merge_result_from_sync(
            sync, branch=source_branch, target_branch=target_branch
        )

    return MergeResult(
        ok=True,
        merge_sha=sync.merge_sha,
        branch=source_branch,
        target_branch=target_branch,
    )


def promote_epic_to_trunk(epic_id: str, *, root: Path | None = None) -> MergeResult:
    """Merge ``epic/{epic_id}`` into the product trunk checkout (human promote)."""

    trunk = resolve_root(root)
    source_branch = f"epic/{epic_id}"

    if refusal := _architecture_gate_refusal(epic_id, "merge", trunk):
        return MergeResult(ok=False, reason=refusal, branch=source_branch)

    if not has_git(trunk):
        return MergeResult(ok=True, branch=source_branch)

    if not _branch_exists(trunk, source_branch):
        return MergeResult(ok=False, reason="branch_missing", branch=source_branch)

    try:
        product_trunk = _mainline_branch(trunk)
    except Exception:
        product_trunk = None
    if product_trunk is None:
        return MergeResult(ok=False, reason="ambiguous_trunk", branch=source_branch)

    target_branch = product_trunk

    from cascade.watchdog.lock import process_lock
    from cascade.workspace.branch_synchronization import preflight_epic_trunk_promotion

    with process_lock:
        preflight = preflight_epic_trunk_promotion(epic_id, root=trunk)
        if not preflight.ok:
            return MergeResult(
                ok=False,
                reason=preflight.reason,
                branch=source_branch,
                target_branch=target_branch,
            )

        from cascade.workspace.branch_synchronization import (
            merge_exact_lifecycle_candidate,
        )

        preferred = _expected_epic_pointer_resolution_path(
            trunk, source_branch, epic_id
        )
        from cascade.workspace.integration_worktree import merged_board

        epic_meta = merged_board(trunk).by_id.get(epic_id)
        guarded_owner = epic_meta is not None and epic_meta.tier == "epic"
        sync = merge_exact_lifecycle_candidate(
            trunk,
            trunk,
            source_branch,
            target_branch,
            prefer_source_paths=(preferred,) if preferred is not None else (),
            owner_work_id=epic_id if guarded_owner else None,
            owner_tier="epic" if guarded_owner else None,
            owner_parent=epic_meta.parent if guarded_owner else None,
            owner_must_match_checkout=False,
        )
        if not sync.ok:
            return _merge_result_from_sync(
                sync, branch=source_branch, target_branch=target_branch
            )
        merge_sha = sync.merge_sha

    return MergeResult(
        ok=True,
        merge_sha=merge_sha,
        branch=source_branch,
        target_branch=target_branch,
    )


def _mainline_branch(repo: Path) -> str | None:
    """Product trunk for merges (``resolve_product_trunk``; None when ambiguous)."""

    from cascade.workspace.errors import WorkspaceError
    from cascade.workspace.trunk import resolve_product_trunk

    try:
        return resolve_product_trunk(repo)
    except WorkspaceError:
        return None


def _operator_on_product_trunk(trunk: Path) -> tuple[bool, str | None]:
    from cascade.workspace.errors import WorkspaceError
    from cascade.workspace.trunk import is_integration_branch, resolve_product_trunk

    current = _current_branch(trunk)
    if current is None:
        return False, "wrong_branch"
    if is_integration_branch(current):
        return False, "wrong_branch"
    try:
        product = resolve_product_trunk(trunk)
    except WorkspaceError:
        return False, "ambiguous_trunk"
    if current != product:
        return False, "wrong_branch"
    return True, None


def _feature_merge_checkout(trunk: Path, feature_id: str) -> Path | None:
    from cascade.workspace.integration_worktree import (
        get_integration_worktree,
        integration_branch,
    )

    feat_branch = integration_branch("feature", feature_id)
    if not _branch_exists(trunk, feat_branch):
        return None
    entry = get_integration_worktree(trunk, "feature", feature_id)
    return entry.path if entry is not None and entry.path.is_dir() else None


def _epic_merge_checkout(trunk: Path, epic_id: str) -> Path | None:
    from cascade.workspace.integration_worktree import (
        get_integration_worktree,
        integration_branch,
        repair_missing_worktree,
    )

    epic_branch = integration_branch("epic", epic_id)
    if not _branch_exists(trunk, epic_branch):
        return None
    repaired = repair_missing_worktree("epic", epic_id, trunk=trunk)
    if repaired is not None:
        return repaired.path
    entry = get_integration_worktree(trunk, "epic", epic_id)
    return entry.path if entry is not None else None


def _current_branch(repo: Path) -> str | None:
    result = _run(["rev-parse", "--abbrev-ref", "HEAD"], repo, check=False)
    if result.returncode != 0:
        return None
    name = result.stdout.strip()
    if not name or name == "HEAD":
        return None
    return name


def _worktree_clean(repo: Path) -> bool:
    """True when no staged or unstaged tracked changes (untracked files ignored)."""

    result = _run(["diff-index", "--quiet", "HEAD"], repo, check=False)
    return result.returncode == 0


def _merge_branch(repo: Path, branch: str) -> str | None:
    if _run(["merge", branch, "--no-edit"], repo, check=False).returncode != 0:
        _run(["merge", "--abort"], repo, check=False)
        return None
    sha = head_sha(repo)
    if sha is None:
        result = _run(["rev-parse", "HEAD"], repo, check=False)
        if result.returncode != 0:
            _run(["merge", "--abort"], repo, check=False)
            return None
        sha = result.stdout.strip() or None
    return sha


def _merge_epic_branch(
    repo: Path, branch: str, epic_id: str
) -> tuple[str | None, tuple[str, ...]]:
    """Merge an epic, resolving only its activation-created pointer conflict.

    Activation independently adds the live epic document on ``epic/{id}`` and a
    pointer document at the same path on product trunk.  Git consequently sees
    an add/add conflict during promotion.  The incoming live document is the
    authoritative version, but only when it is the sole conflict and the two
    index stages have the exact pointer/live shapes expected here.
    """

    try:
        from cascade.board.parse import parse_doc

        pointer_meta = list_board(repo).by_id[epic_id]
        pointer = parse_doc(pointer_meta.path)
        pointer_path = pointer_meta.path.resolve().relative_to(repo.resolve()).as_posix()
    except (KeyError, ValueError):
        pointer = None
        pointer_path = None

    if _run(["merge", branch, "--no-edit"], repo, check=False).returncode == 0:
        return head_sha(repo), ()

    from cascade.workspace.branch_synchronization import validated_unmerged_paths

    conflict_paths = validated_unmerged_paths(repo)

    if not _is_expected_epic_pointer_conflict(
        repo,
        branch=branch,
        epic_id=epic_id,
        pointer=pointer,
        pointer_path=pointer_path,
    ):
        _run(["merge", "--abort"], repo, check=False)
        return None, conflict_paths

    assert pointer_path is not None
    if _run(["checkout", "--theirs", "--", pointer_path], repo, check=False).returncode != 0:
        _run(["merge", "--abort"], repo, check=False)
        return None, conflict_paths
    if _run(["add", "--", pointer_path], repo, check=False).returncode != 0:
        _run(["merge", "--abort"], repo, check=False)
        return None, conflict_paths
    if _run(
        ["-c", "commit.gpgsign=false", "commit", "--no-edit"], repo, check=False
    ).returncode != 0:
        _run(["merge", "--abort"], repo, check=False)
        return None, conflict_paths
    return head_sha(repo), ()


def _expected_epic_pointer_resolution_path(
    repo: Path, branch: str, epic_id: str
) -> str | None:
    """Return the sole managed pointer path eligible for source preference."""

    try:
        from cascade.board.parse import parse_doc, parse_text
        from cascade.workspace.integration_worktree import is_trunk_pointer

        pointer_meta = list_board(repo).by_id[epic_id]
        pointer = parse_doc(pointer_meta.path)
        path = pointer_meta.path.resolve().relative_to(repo.resolve()).as_posix()
        source = _run(["show", f"{branch}:{path}"], repo, check=False)
        live = parse_text(source.stdout, repo / path) if source.returncode == 0 else None
    except Exception:
        return None
    if (
        path.startswith("docs/epics/2_active/")
        and pointer.meta.tier == "epic"
        and pointer.meta.id == epic_id
        and pointer.meta.integration_branch == branch
        and is_trunk_pointer(pointer.meta)
        and live is not None
        and live.meta.tier == "epic"
        and live.meta.id == epic_id
        and not is_trunk_pointer(live.meta)
    ):
        return path
    return None


def _is_expected_epic_pointer_conflict(
    repo: Path,
    *,
    branch: str,
    epic_id: str,
    pointer,
    pointer_path: str | None,
) -> bool:
    if pointer is None or pointer_path is None:
        return False
    if pointer.meta.tier != "epic" or pointer.meta.integration_branch != branch:
        return False
    expected_prefix = "docs/epics/2_active/"
    if not pointer_path.startswith(expected_prefix):
        return False

    conflicts = _run(
        ["diff", "--name-only", "--diff-filter=U", "-z"], repo, check=False
    )
    if conflicts.returncode != 0:
        return False
    paths = [path for path in conflicts.stdout.split("\0") if path]
    if paths != [pointer_path]:
        return False

    from cascade.board.parse import parse_text
    from cascade.workspace.integration_worktree import is_trunk_pointer

    ours = _run(["show", f":2:{pointer_path}"], repo, check=False)
    theirs = _run(["show", f":3:{pointer_path}"], repo, check=False)
    if ours.returncode != 0 or theirs.returncode != 0:
        return False
    try:
        ours_doc = parse_text(ours.stdout, repo / pointer_path)
        theirs_doc = parse_text(theirs.stdout, repo / pointer_path)
    except Exception:
        return False
    return (
        ours_doc.meta.id == epic_id
        and is_trunk_pointer(ours_doc.meta)
        and ours_doc.meta.integration_branch == branch
        and theirs_doc.meta.id == epic_id
        and theirs_doc.meta.tier == "epic"
        and not is_trunk_pointer(theirs_doc.meta)
    )


def _branch_exists(repo: Path, branch: str) -> bool:
    result = _run(["show-ref", "--verify", f"refs/heads/{branch}"], repo, check=False)
    return result.returncode == 0


def _index_clean(repo: Path) -> bool:
    """True when promotion cannot sweep pre-existing staged changes into its merge."""

    return _run(["diff", "--cached", "--quiet", "HEAD"], repo, check=False).returncode == 0


def _sync_task_completed_on_trunk(trunk: Path, task_id: str, merge_root: Path) -> None:
    """When a task spec exists on both trunk and the feature worktree, complete both."""

    if merge_root.resolve() == trunk.resolve():
        return
    from cascade.board.store import scan_physical_board

    # The merge path can run inside a request-local board snapshot that still
    # describes the pre-merge lifecycle. Inspect the physical trunk copy here;
    # an owner-worktree completion must not make a stale cached overlay look as
    # though the tracking copy already moved.
    trunk_board = scan_physical_board(trunk)
    meta = trunk_board.by_id.get(task_id)
    if meta is None or meta.tier != "task":
        return
    if column_for_status(meta.status) == "completed":
        return
    move_doc(task_id, "completed", root=trunk, _physical_root=True)
