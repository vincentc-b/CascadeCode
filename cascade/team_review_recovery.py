"""Owner-checked publication of a review conflict resolved in a team worktree."""

from __future__ import annotations

import subprocess
import tomllib
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Mapping

from cascade.resolution_actions import resolution_action
from cascade.review_rebase import (
    ReviewRebaseExecution,
    check_and_publish_review_rebase,
    prepare_review_rebase_turn,
)
from cascade.board.errors import BoardError
from cascade.task.action_recovery import (
    ActionFailure,
    create_or_load_action,
    load_action,
    record_owner_decision,
    record_action_checkpoint,
    record_owner_resolution,
    resume_action,
    admit_review_publication_generation,
)
from cascade.team_branch_recovery import retry_team_integration_branch_update
from cascade.task.incident_budget import (
    POLICY_ID,
    POLICY_VERSION,
    bind_incident_budget,
    read_incident_budget,
)
from cascade.review_validation import (
    review_validation_environment,
    reserve_review_validation,
    settle_interrupted_review_validation,
    settle_unused_review_validation,
)
from cascade.workspace.integration_worktree import locate_trunk

TeamKind = Literal["epic_team", "feature_team"]


def _git(worktree: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args], cwd=worktree, capture_output=True, text=True, encoding="utf-8"
        )
    except (OSError, UnicodeError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _is_ancestor(worktree: Path, ancestor: str, descendant: str) -> bool:
    return (
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, descendant],
            cwd=worktree,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).returncode
        == 0
    )


def _dirty_paths(worktree: Path) -> tuple[str, ...]:
    status = _git(worktree, "status", "--porcelain", "--untracked-files=all") or ""
    paths: list[str] = []
    for line in status.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].split(" -> ")[-1]
        if not path.startswith(".cascade/"):
            paths.append(path)
    return tuple(paths)


def _authorization(
    action_id: str, *, team_kind: TeamKind, team_id: str, trunk: Path
) -> tuple[Path, str, str, tuple[str, str]]:
    admitted = resolution_action(action_id, root=trunk)
    if not isinstance(admitted, Mapping) or admitted.get("status") != "mutation_ready":
        raise PermissionError("review resolution is not mutation-ready")
    handoff, request = admitted.get("handoff"), admitted.get("request")
    if not isinstance(handoff, Mapping) or not isinstance(request, Mapping):
        raise PermissionError("review resolution metadata is unavailable")
    expected_team = f"{'epic' if team_kind == 'epic_team' else 'feature'}:{team_id}"
    if handoff.get("accountable_team") != expected_team:
        raise PermissionError("review resolution belongs to a different team")
    worktree_raw = handoff.get("worktree")
    refs, shas = handoff.get("authorized_refs"), handoff.get("observed_shas")
    if (
        not isinstance(worktree_raw, str)
        or not isinstance(refs, list)
        or len(refs) != 2
        or not isinstance(shas, list)
        or len(shas) != 2
        or not all(isinstance(item, str) and item for item in [*refs, *shas])
    ):
        raise PermissionError("review resolution authorization is invalid")
    from cascade.review_rebase import _repair_heads, _review_records

    worktree = Path(worktree_raw).resolve()
    heads = shas[0], shas[1]
    if team_kind == "epic_team":
        heads = _repair_heads(request, _review_records(trunk).get(team_id, {}), worktree, heads)
    return worktree, refs[0], refs[1], heads


def _current_owner_authority(action_id: str, *, team_kind: TeamKind, team_id: str, trunk: Path):
    """Refresh the original admission against the canonical registered owner."""
    from cascade.board import list_board
    from cascade.workspace.errors import MutationOwnerError, WorkspaceError
    from cascade.workspace.integration_worktree import get_integration_worktree, resolve_mutation_owner
    from cascade.resolution_actions import normalize_operator_request, registered_review_id, resolve_review_context
    from cascade.review_rebase import _review_records

    worktree, source, target, heads = _authorization(
        action_id, team_kind=team_kind, team_id=team_id, trunk=trunk
    )
    kind = team_kind.removesuffix("_team")
    if kind == "epic":
        from cascade.workspace.trunk import resolve_product_trunk

        try:
            current_target = resolve_product_trunk(trunk)
        except WorkspaceError as exc:
            raise PermissionError("configured trunk unavailable") from exc
        if current_target != target:
            raise PermissionError("configured trunk changed")
    entry = get_integration_worktree(trunk, kind, team_id)
    action = resolution_action(action_id, root=trunk)
    request = action["request"]
    context = resolve_review_context(normalize_operator_request(request), root=trunk).context
    record = _review_records(trunk).get(team_id, {})
    if record.get("forge"):
        from cascade.task.action_recovery import recovery_actions

        if any(
            writer.get("action_id") != action_id
            and writer.get("action_kind") == "review_rebase"
            and writer.get("recovery_state") != "completed"
            and (writer.get("recovery") or {}).get("owning_team") == {"kind": team_kind, "work_id": team_id}
            for writer in recovery_actions(root=trunk)
        ):
            raise PermissionError("another action owns review publication")
    if (
        entry is None or entry.path.resolve() != worktree or entry.branch != source
        or context is None or context.review_owner_id != team_id
        or context.worktree is None or context.worktree.resolve() != worktree
        or record.get("url", record.get("review_url")) != request.get("review_url")
        or registered_review_id(record, str(request.get("review_url"))) != str(request.get("review_id"))
        or (record.get("source_branch"), record.get("target_branch")) != (source, target)
        or not all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in heads)
        or (record.get("source_head"), record.get("target_head")) != heads
        or any(record.get(flag) is False for flag in (
            "resolution_permitted", "permissions_available", "can_resolve",
            "credentials_available", "credential_available", "push_credentials_available",
        ))
        or _git(worktree, "rev-parse", "--show-toplevel") != str(worktree)
        or _git(worktree, "branch", "--show-current") != source
    ):
        raise PermissionError("original review or registered checkout changed")
    try:
        owner_root = resolve_mutation_owner(team_id, trunk=trunk, tier=kind)
    except MutationOwnerError as exc:
        raise PermissionError(str(exc)) from exc
    owner = list_board(owner_root).by_id.get(team_id)
    staged_epic = False
    if owner is not None and kind == "epic" and owner.status == "completed":
        from cascade.review import epic_close_document_staged
        staged_epic = (
            record.get("stage") == "implementation_review_pending"
            and not record.get("closed") and not record.get("verified_closure")
            and (record.get("forge_state") or record.get("state") or "open") in {"open", "opened"}
            and epic_close_document_staged(owner, root=trunk)
        )
    if (
        owner is None or (owner.status not in {"active", "blocked"} and not staged_epic)
        or owner.cancelled_at is not None
        or not (owner.approved_at if kind == "feature" else owner.plan_approved_at)
    ):
        raise PermissionError("owner lifecycle or approval no longer permits resolution")
    if kind == "epic" and _git(
        worktree, "diff", "--name-only", heads[0], "HEAD", "--",
        owner.path.relative_to(worktree).as_posix(),
    ) != "":
        raise PermissionError("the approved Epic document changed on the repair candidate")
    return worktree, source, target, heads


def _merge_checkpoint(action):
    return next((row for row in reversed(action.get("checkpoints", []))
                 if row.get("checkpoint_id", "").split(":")[0] == "owned-merge"), None)


def _verified_merge(action_id, worktree, source, target, head, checkpoint):
    """Verify the saved local resolution before using it as the next merge base."""
    from cascade.review_rebase import preview_owned_merge, ReviewRebaseTurn, WorktreeSnapshot

    if checkpoint:
        if checkpoint.get("refs") != {"source": source, "target": target}:
            return False
        shas = checkpoint["shas"]
        parents = shas["source"], shas["target"]
    else:
        # A team can resolve with Git directly. Only recognize an actual
        # two-parent merge of the assigned branches with no unrelated edits.
        parents = tuple((_git(worktree, "show", "-s", "--format=%P", head) or "").split())
        if len(parents) != 2:
            return False
    if not all(_is_ancestor(worktree, sha, head) for sha in parents):
        return False
    turn = ReviewRebaseTurn(
        action_id, "", worktree, "origin", source, target, *parents,
        WorktreeSnapshot(head, source, (), parents), parents,
    )
    paths = preview_owned_merge(turn, resolved_head=head)
    return paths is not None and (not checkpoint or set(paths) == set(checkpoint["affected_paths"]))


def _refresh_team_target(action_id, team_id, trunk, worktree, source, target, heads):
    """Let the team refresh its review directly between supervisor observations."""
    from cascade.review import record_feature_review_evidence, review_record_for_feature
    from cascade.review_health import _fetch_review_heads

    request = (resolution_action(action_id, root=trunk) or {}).get("request") or {}
    if (request.get("source") != "epic_031_recovery"
            or source != f"epic/{team_id}"):
        return
    record = review_record_for_feature(team_id, root=trunk) or {}
    if (record.get("closed") or record.get("url") != request.get("review_url")
            or record.get("source_head") != heads[0]
            or (record.get("source_branch"), record.get("target_branch")) != (source, target)):
        return
    fetched = _fetch_review_heads(worktree, source, target)
    if (not fetched or fetched[0] != heads[0] or fetched == heads
            or not _is_ancestor(worktree, heads[1], fetched[1])):
        return
    snapshot = _fresh_review_snapshot(record, root=trunk)
    if _matches_review_pair(snapshot, record, *fetched):
        record_feature_review_evidence(team_id, snapshot, root=trunk, expected_review=record)


def resolve_owned_review_conflict(
    action_id: str, *, team_kind: TeamKind, team_id: str, root: Path,
    authorized_paths: list[str],
    mechanical: bool = False,
) -> dict[str, object]:
    """Continue the owned merge, leaving semantic edits to the registered owner.

    A restart never resets, aborts or repeats an in-progress merge.
    """
    from cascade.review_rebase import inspect_owned_merge, _normalized_authorized_paths, _remote_head, ReviewRebaseTurn, WorktreeSnapshot
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    trunk = locate_trunk(root)

    def wait(reason: str) -> dict[str, object]:
        return {"action_id": action_id, "recovery_state": "awaiting_owner_decision", "reason": reason}

    with task_lifecycle_lock(root=trunk):
        if mechanical:
            from cascade.workspace.kickoff import graph_turn_owner_is_live

            if graph_turn_owner_is_live(team_id):
                return wait("repair_writer_active")
        if team_kind == "feature_team":
            from cascade.feature.repair import current_feature_repair_record, start_bounded_review_resolution

            repair = current_feature_repair_record(team_id, root=trunk)
            if repair and repair.get("repair_route") == "open_review":
                if repair.get("action_id") != action_id:
                    return wait("repair_writer_active")
                try:
                    state = start_bounded_review_resolution(repair, authorized_paths, root=trunk)
                except (BoardError, OSError, ValueError, subprocess.SubprocessError):
                    return wait("owner_authority_changed")
                if state == "local_resolution_ready":
                    return {"action_id": action_id, "recovery_state": state}
                return wait(state)
        try:
            worktree, source, target, heads = _current_owner_authority(
                action_id, team_kind=team_kind, team_id=team_id, trunk=trunk
            )
        except (PermissionError, ValueError, RuntimeError, BoardError):
            return wait("owner_authority_changed")
        authorized = frozenset() if mechanical or authorized_paths == [] else _normalized_authorized_paths(authorized_paths)
        if authorized is None:
            return wait("authorized_paths_invalid")
        from cascade.feature.repair import current_feature_repair_record
        if team_kind == "feature_team":
            repair = current_feature_repair_record(team_id, root=trunk)
            if repair is not None and repair.get("action_id") != action_id:
                return wait("repair_writer_active")
        existing = load_action(action_id, root=trunk)
        if existing is not None:
            if existing.get("action_kind") != "review_rebase" or existing.get("recovery", {}).get("owning_team") != {"kind": team_kind, "work_id": team_id}:
                return wait("owner_authority_changed")
            if existing.get("recovery_state") in {"running", "completed"}:
                return wait("writer_unavailable")
        if _git(worktree, "status", "--porcelain", "--untracked-files=all") != "" or _git(worktree, "rev-parse", "--verify", "MERGE_HEAD"):
            return wait("preserve_unresolved_or_dirty_work")
        head = _git(worktree, "rev-parse", "HEAD")
        if (not mechanical and team_kind == "epic_team"
                and _remote_head(worktree, "origin", target) != heads[1]):
            _refresh_team_target(action_id, team_id, trunk, worktree, source, target, heads)
            try:
                worktree, source, target, heads = _current_owner_authority(
                    action_id, team_kind=team_kind, team_id=team_id, trunk=trunk,
                )
            except (PermissionError, ValueError, RuntimeError, BoardError):
                return wait("owner_authority_changed")
        if tuple(_remote_head(worktree, "origin", ref) for ref in (source, target)) != heads:
            return wait("remote_heads_changed")
        checkpoint = _merge_checkpoint(existing or {})
        request = (resolution_action(action_id, root=trunk) or {}).get("request") or {}
        if head and all(_is_ancestor(worktree, sha, head) for sha in heads):
            if mechanical and not checkpoint and not request.get("check_generation"):
                return wait("exact_mechanical_merge_required")
            if local_review_resolution_ready(action_id, team_kind=team_kind, team_id=team_id, root=trunk):
                return {"action_id": action_id, "recovery_state": "local_resolution_ready"}
            return wait("local_resolution_not_ready")
        # A CI correction may be a series of ordinary commits. Preserve the
        # registered source and every local commit when integrating the base.
        if head != heads[0] and not checkpoint and request.get("check_generation"):
            if team_kind != "epic_team" or not head or not _is_ancestor(worktree, heads[0], head):
                return wait("source_head_changed")
        elif head != heads[0]:
            # Integrate the next target on top of proven local work. A
            # team's direct Git merge has no tool checkpoint.
            if not checkpoint and (
                team_kind != "epic_team" or _git(worktree, "rev-parse", "HEAD^1") != heads[0]
            ):
                return wait("source_head_changed")
            prior_target = checkpoint["shas"]["target"] if checkpoint else _git(worktree, "rev-parse", "HEAD^2")
            if not (head and prior_target and _is_ancestor(worktree, heads[0], head)
                    and _is_ancestor(worktree, prior_target, heads[1])
                    and _verified_merge(action_id, worktree, source, target, head, checkpoint)):
                return wait("source_head_changed")
        turn = ReviewRebaseTurn(
            action_id, "", worktree, "origin", source, target, head, heads[1],
            WorktreeSnapshot(head, source, (), heads), heads,
        )
        material = inspect_owned_merge(turn)
        if material is None:
            return wait("merge_preview_unavailable")
        conflicts = tuple(material["conflict_paths"])
        if len(material["merge_bases"]) != 1:
            return wait("ambiguous_merge_base")
        if not set(conflicts).issubset(authorized):
            return {**wait("conflict_path_not_authorized"), "conflict_paths": list(conflicts)}
        preflight = prepare_review_rebase_turn(action_id, root=trunk)
        if preflight.turn is None:
            return wait(preflight.blocker.code)
        try:
            _current_owner_authority(action_id, team_kind=team_kind, team_id=team_id, trunk=trunk)
        except (PermissionError, ValueError, RuntimeError, BoardError):
            return wait("owner_authority_changed")
        if (_git(worktree, "status", "--porcelain", "--untracked-files=all") != ""
                or _git(worktree, "rev-parse", "HEAD") != head
                or preflight.turn.observed_target_sha != heads[1]):
            return wait("source_checkout_changed")
        create_or_load_action(
            action_id, "review_rebase", root=trunk, attempt_bound=3,
            owning_team={"kind": team_kind, "work_id": team_id},
            evidence={"affected_work_id": team_id, "source_ref": source, "target_ref": target},
        )
        record_action_checkpoint(
            action_id, f"owned-merge:{heads[1]}", root=trunk,
            refs={"source": source, "target": target},
            shas={"source": head, "target": heads[1]},
            affected_paths=conflicts,
            resume_instructions="Resolve the pinned conflicts and update related documentation and C4 as needed. Retain both parents and commit the merge.",
        )
        if tuple(_remote_head(worktree, "origin", ref) for ref in (source, target)) != heads:
            return wait("remote_heads_changed")
        result = subprocess.run(
            ["git", "merge", "--no-ff", "--no-edit", heads[1]],
            cwd=worktree, capture_output=True, text=True,
        )
        if result.returncode:
            return wait("semantic_conflict_requires_decision" if conflicts else "merge_failed")
        if not local_review_resolution_ready(action_id, team_kind=team_kind, team_id=team_id, root=trunk):
            return wait("local_resolution_not_ready")
        return {"action_id": action_id, "recovery_state": "local_resolution_ready"}


def local_review_resolution_ready(
    action_id: str, *, team_kind: TeamKind, team_id: str, root: Path
) -> bool:
    """Return true only when the clean owned branch contains both observed heads."""

    trunk = locate_trunk(root)
    worktree, source_ref, target_ref, heads = _authorization(
        action_id, team_kind=team_kind, team_id=team_id, trunk=trunk
    )
    existing = load_action(action_id, root=trunk) or {}
    checkpoint = _merge_checkpoint(existing)
    admitted = resolution_action(action_id, root=trunk) or {}
    request = admitted.get("request") or {}
    if request.get("check_generation"):
        try:
            _current_owner_authority(action_id, team_kind=team_kind, team_id=team_id, trunk=trunk)
        except PermissionError:
            return False
        from cascade.review import review_record_for_feature
        from cascade.review_health import epic_repair_current

        record = review_record_for_feature(team_id, root=trunk) or {}
        obligation = (existing.get("recovery") or {}).get("evidence", {}).get("check_request") or {}
        if not epic_repair_current(record, obligation):
            return False
        if _git(worktree, "rev-parse", "HEAD") == heads[0]:
            return False
    if checkpoint is not None:
        if checkpoint["shas"].get("target") != heads[1]:
            return False
        try:
            _current_owner_authority(action_id, team_kind=team_kind, team_id=team_id, trunk=trunk)
        except PermissionError:
            return False
        from cascade.review_rebase import _remote_head
        if tuple(_remote_head(worktree, "origin", ref) for ref in (source_ref, target_ref)) != heads:
            return False
    if _git(worktree, "rev-parse", "--abbrev-ref", "HEAD") != source_ref:
        return False
    if _git(worktree, "status", "--porcelain", "--untracked-files=all") is None or _dirty_paths(worktree):
        return False
    local_head = _git(worktree, "rev-parse", "--verify", "HEAD^{commit}")
    if checkpoint is not None and _git(worktree, "status", "--porcelain", "--untracked-files=all") != "":
        return False
    if checkpoint and local_head and not _verified_merge(
        action_id, worktree, source_ref, target_ref, local_head, checkpoint,
    ):
        return False
    return bool(
        local_head
        and _is_ancestor(worktree, heads[0], local_head)
        and _is_ancestor(worktree, heads[1], local_head)
    )


def _fresh_review_snapshot(record: Mapping[str, object], *, root: Path) -> dict[str, object]:
    from cascade.review import _record_to_mr
    from cascade.review_health import merge_request_snapshot

    try:
        return merge_request_snapshot(root, _record_to_mr(record))
    except (BoardError, OSError, KeyError, ValueError):
        return {}


def _matches_review_pair(snapshot, record, source_head, target_head) -> bool:
    return (
        snapshot.get("state") in {"open", "opened"}
        and not snapshot.get("observation_prerequisite")
        and all(snapshot.get(key) == record.get(key) for key in ("url", "source_branch", "target_branch"))
        and (snapshot.get("source_revision"), snapshot.get("target_revision")) == (source_head, target_head)
    )


def reconcile_review_publication(
    action_id: str, *, team_kind: TeamKind, team_id: str, root: Path,
    snapshot: Mapping[str, object] | None = None,
) -> dict[str, object] | None:
    """Complete an interrupted push from its green receipt and the original review."""
    from cascade.review_rebase import _remote_head, _review_records
    from cascade.review_validation import ExactValidationMaterial, exact_review_identity, match_review_validation_receipt
    from cascade.task.action_recovery import record_observed_review_publication
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=root):
        action = load_action(action_id, root=root) or {}
        if (action.get("action_kind") != "review_rebase"
            or (action.get("recovery") or {}).get("owning_team") != {"kind": team_kind, "work_id": team_id}):
            return None
        checkpoint = action.get("checkpoint") or {}
        if not str(checkpoint.get("checkpoint_id", "")).startswith("source-publication:"):
            return None
        try:
            worktree, source, target, heads = _authorization(action_id, team_kind=team_kind, team_id=team_id, trunk=root)
        except PermissionError:
            return None
        generations = action.get("review_publication_generations") or []
        generation = (generations[-1].get("identity") or {}) if generations else {}
        candidate = generation.get("source_head")
        identity = generation.get("exact_validation_material")
        fingerprint = generation.get("exact_validation_fingerprint")
        request = (resolution_action(action_id, root=root) or {}).get("request") or {}
        route = exact_review_identity(action_id, str(request.get("review_id") or ""), source, target, *heads, request)
        if (not isinstance(candidate, str) or candidate == heads[0]
            or checkpoint.get("refs") != {"source": source, "target": target}
            or checkpoint.get("shas") != {"source": heads[0], "target": heads[1], "candidate": candidate}
            or not isinstance(identity, dict) or not isinstance(fingerprint, str)
            or identity.get("review") != route or route is None
            or (identity.get("candidate") or {}).get("source_sha") != candidate
            or (identity.get("candidate") or {}).get("target_sha") != heads[1]):
            return None
        state, receipt = match_review_validation_receipt(action_id, ExactValidationMaterial(identity, fingerprint), root=root)
        if state != "matching_green" or receipt is None or receipt.get("operation_id") != checkpoint.get("test_summary"):
            return None
        record = _review_records(root).get(team_id, {})
        if (record.get("closed") or record.get("url") != request.get("review_url")
            or (record.get("source_branch"), record.get("target_branch")) != (source, target)
            or (record.get("source_head"), record.get("target_head")) != heads
            or (record.get("current_generation") or 0) != generation.get("review_generation")):
            return None
        # Unversioned legacy admissions did not record a forge adapter. Modern
        # records require both the review observation and Git's advertised refs.
        current_target = heads[1]
        if record.get("forge"):
            observed = snapshot if snapshot is not None else _fresh_review_snapshot(record, root=root)
            current_target = observed.get("target_revision")
            if not current_target or not _matches_review_pair(observed, record, candidate, current_target):
                return None
            if current_target != heads[1]:
                # Discover the source write even if the target moved afterwards.
                # Its green receipt still applies only to the old pair.
                from cascade.review_health import _fetch_review_heads

                if (team_kind != "epic_team"
                        or _fetch_review_heads(worktree, source, target) != (candidate, current_target)
                        or not _is_ancestor(worktree, heads[1], current_target)):
                    return None
        if tuple(_remote_head(worktree, "origin", ref) for ref in (source, target)) != (candidate, current_target):
            return None
        operation_id = str(receipt["operation_id"])
        if not record_observed_review_publication(action_id, operation_id, candidate, root=root):
            return None
        return {"action_id": action_id, "recovery_state": "completed",
                "reason": "remote_publication_observed", "published_head": candidate,
                "operation_id": operation_id, "attempt_count": action.get("attempt_count")}


def publish_team_review_resolution(
    action_id: str, *, team_kind: TeamKind, team_id: str, root: Path
) -> dict[str, object]:
    """Retry one target race in the same turn. Further advances resume on poll."""
    from cascade.review_rebase import _remote_head

    trunk = locate_trunk(root)
    result = _publish_candidate(action_id, team_kind=team_kind, team_id=team_id, root=trunk)
    if team_kind != "epic_team" or result.get("reason") not in {
        "target_remote_changed", "remote_heads_changed", "review_observation_changed",
        "owner_authority_changed", "authorization_changed",
    }:
        return result
    action = load_action(action_id, root=trunk) or {}
    generations = action.get("review_publication_generations") or []
    if not generations or action.get("recovery_state") != "awaiting_owner_decision":
        return result
    prior = generations[-1]["identity"]["observed_heads"]
    try:
        worktree, source, target, _ = _current_owner_authority(
            action_id, team_kind=team_kind, team_id=team_id, trunk=trunk,
        )
    except (PermissionError, ValueError, RuntimeError, BoardError):
        return result
    if (_remote_head(worktree, "origin", source) != prior[0]
            or _remote_head(worktree, "origin", target) in (None, prior[1])):
        return result
    return _publish_candidate(action_id, team_kind=team_kind, team_id=team_id, root=trunk)


def _publish_candidate(
    action_id: str, *, team_kind: TeamKind, team_id: str, root: Path
) -> dict[str, object]:
    """Validate and lease-publish one immutable candidate on the owned branch."""
    trunk = locate_trunk(root)
    existing = load_action(action_id, root=trunk)
    if existing is not None and existing.get("action_kind") == "review_health":
        from cascade.review_health import retry_review_health

        return retry_review_health(
            action_id, team_kind=team_kind, team_id=team_id, root=trunk
        )
    if team_kind == "feature_team":
        from cascade.feature.repair import current_feature_repair_record
        from cascade.review import ensure_feature_review, review_enabled
        from cascade.board.errors import GitError

        repair = current_feature_repair_record(team_id, root=trunk)
        if repair and repair.get("repair_route") == "open_review" and (
            existing is None or existing.get("recovery_state") != "completed"
        ):
            if repair.get("action_id") != action_id:
                raise PermissionError("a different durable repair owns this Feature review")
            if not review_enabled(trunk):
                return {"action_id": action_id, "recovery_state": "awaiting_owner_decision",
                        "reason": "publication_capability_unavailable"}
            try:
                ensure_feature_review(team_id, root=trunk)
            except (GitError, OSError, ValueError) as exc:
                prefix = "scoped repair prerequisite: "
                reason = str(exc).removeprefix(prefix) if str(exc).startswith(prefix) else "scoped_repair_publication_unavailable"
                return {"action_id": action_id, "recovery_state": "awaiting_owner_decision", "reason": reason}
            current = current_feature_repair_record(team_id, root=trunk) or {}
            if current.get("action_id") == action_id and current.get("publication_receipt"):
                return {"action_id": action_id, "recovery_state": "completed",
                        "published_head": current["publication_receipt"]["identity"]["candidate"]["source_sha"]}
            return {"action_id": action_id, "recovery_state": "awaiting_owner_decision",
                    "reason": current.get("next_action") or "scoped_repair_publication_pending"}
    if existing is not None and existing.get("recovery_state") == "completed":
        recovery = existing.get("recovery")
        owner = recovery.get("owning_team") if isinstance(recovery, Mapping) else None
        if existing.get("action_kind") != "review_rebase" or owner != {
            "kind": team_kind, "work_id": team_id
        }:
            raise PermissionError("durable review recovery belongs to a different team or action kind")
        return {
            "action_id": action_id,
            "recovery_state": "completed",
            "attempt_count": existing.get("attempt_count"),
            "replayed": True,
        }
    worktree, source_ref, target_ref, heads = _authorization(
        action_id, team_kind=team_kind, team_id=team_id, trunk=trunk
    )
    if existing and existing.get("action_kind") == "review_rebase":
        reconciled = reconcile_review_publication(action_id, team_kind=team_kind, team_id=team_id, root=trunk)
        if reconciled is not None:
            return reconciled
        if existing.get("recovery_state") == "running":
            from cascade.task.action_recovery import reconcile_abandoned_review_publications

            reconcile_abandoned_review_publications(root=trunk)
            existing = load_action(action_id, root=trunk) or existing
            if existing.get("recovery_state") == "running":
                return {"action_id": action_id, "recovery_state": "running", "reason": "publication_writer_active"}
    from cascade.review_rebase import _review_records

    record = _review_records(trunk).get(team_id, {})
    for reason, flags in (
        ("publication_write_denied", ("resolution_permitted", "permissions_available", "can_resolve")),
        ("push_credentials_unavailable", ("credentials_available", "credential_available", "push_credentials_available")),
    ):
        if any(record.get(flag) is False for flag in flags):
            return {"action_id": action_id, "recovery_state": "awaiting_owner_decision", "reason": reason}
    from cascade.review_rebase import _remote_head

    request = (resolution_action(action_id, root=trunk) or {}).get("request") or {}
    if (team_kind == "epic_team" and request.get("source") == "epic_031_recovery"
            and (heads[1] != request.get("observed_target_head")
                 or _remote_head(worktree, "origin", target_ref) != heads[1])):
        # Let the owner continue between polls without automatically choosing
        # any new semantic resolution.
        continuation = resolve_owned_review_conflict(
            action_id, team_kind=team_kind, team_id=team_id, root=trunk, authorized_paths=[],
        )
        if continuation["recovery_state"] != "local_resolution_ready":
            return continuation
        worktree, source_ref, target_ref, heads = _authorization(
            action_id, team_kind=team_kind, team_id=team_id, trunk=trunk,
        )
    elif not local_review_resolution_ready(
        action_id, team_kind=team_kind, team_id=team_id, root=trunk
    ):
        return {"action_id": action_id, "recovery_state": "awaiting_owner_decision",
                "reason": "local_resolution_not_ready"}

    action = load_action(action_id, root=trunk)
    if action is None:
        action = create_or_load_action(
            action_id,
            "review_rebase",
            root=trunk,
            attempt_bound=3,
            owning_team={"kind": team_kind, "work_id": team_id},
            evidence={
                "affected_work_id": team_id,
                "source_ref": source_ref,
                "target_ref": target_ref,
                "observed_source_head": heads[0],
                "observed_target_head": heads[1],
            },
        )
    else:
        recovery = action.get("recovery")
        owner = recovery.get("owning_team") if isinstance(recovery, Mapping) else None
        if owner != {"kind": team_kind, "work_id": team_id}:
            raise PermissionError("durable review recovery belongs to a different team")

    existing_budget = read_incident_budget(action_id, root=trunk)
    next_eligible = (
        existing_budget.get("next_eligible_at")
        if isinstance(existing_budget, Mapping)
        else None
    )
    if isinstance(next_eligible, str):
        try:
            backoff_until = datetime.fromisoformat(next_eligible).astimezone(
                timezone.utc
            )
        except ValueError:
            backoff_until = None
        if backoff_until is not None and datetime.now(timezone.utc) < backoff_until:
            return {
                "action_id": action_id,
                "recovery_state": action.get("recovery_state"),
                "attempt_count": action.get("attempt_count"),
                "reason": "validation_budget_transient_backoff",
                "incident_id": action_id,
                "claim_id": f"review-publication:{action_id}",
            }

    # A clean local merge is not a new owner decision on every health poll.
    # Bind retries to the actual resolution and the operator-owned check policy.
    from cascade.review_rebase import validation_command
    from cascade.review_validation import (
        ReviewValidationAdmissionError,
        approved_review_validation_profile,
        exact_review_identity,
        inspect_exact_validation_material,
        match_review_validation_receipt,
        preflight_review_validation,
    )

    validation_profile = None
    try:
        from cascade.validation_command import review_validation_command

        local_head_for_profile = _git(
            worktree, "rev-parse", "--verify", "HEAD^{commit}"
        )
        modified_for_profile = tuple(
            path
            for path in (
                _git(
                    worktree,
                    "diff",
                    "--name-only",
                    f"{heads[1]}..{local_head_for_profile}",
                )
                or ""
            ).splitlines()
            if path
        )
        approved_command = validation_command(trunk)
        validation_profile = approved_review_validation_profile(
            trunk,
            command=review_validation_command(
                trunk,
                worktree,
                modified_for_profile,
                configured_command=approved_command,
            ),
        )
        preflight_review_validation(validation_profile, cwd=worktree)
    except (ReviewValidationAdmissionError, ValueError) as exc:
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": "validation_profile_infeasible",
            "detail": str(exc),
            "validation_profile": (
                validation_profile.profile_id
                if validation_profile is not None
                else None
            ),
        }

    publication_preflight = prepare_review_rebase_turn(action_id, root=trunk)
    if publication_preflight.turn is None:
        blocker = publication_preflight.blocker
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": blocker.code if blocker is not None else "preflight_failed",
            "detail": blocker.message
            if blocker is not None
            else "review preflight failed",
        }
    admitted_turn = publication_preflight.turn
    local_head = _git(worktree, "rev-parse", "--verify", "HEAD^{commit}")
    durable_review = resolution_action(action_id, root=trunk)
    request = (
        durable_review.get("request") if isinstance(durable_review, Mapping) else None
    )
    if not isinstance(request, Mapping) or not isinstance(local_head, str):
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": "review_identity_unavailable",
        }
    review_fields = exact_review_identity(
        action_id,
        admitted_turn.review_id,
        source_ref,
        target_ref,
        admitted_turn.observed_source_sha,
        admitted_turn.observed_target_sha,
        request,
    )
    if review_fields is None:
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": "review_identity_unavailable",
        }
    inspection = inspect_exact_validation_material(
        worktree,
        local_head,
        admitted_turn.observed_target_sha,
        profile=validation_profile,
        review_identity=review_fields,
    )
    if inspection.material is None:
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": inspection.reason or "candidate_identity_unavailable",
            "detail": inspection.owner_action,
        }
    validation_material = inspection.material

    review_record = _review_records(trunk).get(team_id, {})
    review_generation = review_record.get("current_generation") or 0
    review_policy = review_record.get("required_check_policy")

    generation = {
        "source_head": local_head,
        "review_generation": review_generation,
        "source_tree": _git(worktree, "rev-parse", "HEAD^{tree}"),
        "observed_heads": [
            admitted_turn.observed_source_sha,
            admitted_turn.observed_target_sha,
        ],
        "validation_command": list(validation_profile.command),
        "validation_timeout_seconds": validation_profile.timeout_seconds,
        "validation_profile": {
            "id": validation_profile.profile_id,
            "coverage_class": validation_profile.coverage_class,
            "policy_owner": validation_profile.policy_owner,
            "approval_version": validation_profile.approval_version,
            "attempt_budget": validation_profile.attempt_budget,
        },
        "budget_policy": {"id": POLICY_ID, "version": POLICY_VERSION},
        "environment_revision": review_validation_environment(),
        "exact_validation_material": validation_material.identity,
        "exact_validation_fingerprint": validation_material.fingerprint,
    }
    config_path = trunk / "cascade.toml"
    config = tomllib.loads(config_path.read_text()) if config_path.exists() else {}
    policy = config.get("validation", {})
    action, admitted_generation = admit_review_publication_generation(
        action_id,
        generation,
        root=trunk,
        allow_legacy_policy_upgrade=(
            "review_command" in policy or "review_timeout_seconds" in policy
        ),
    )
    if not admitted_generation:
        return {
            "action_id": action_id,
            "recovery_state": action.get("recovery_state"),
            "attempt_count": action.get("attempt_count"),
            "reason": None
            if action.get("recovery_state") == "completed"
            else "publication_generation_unchanged_or_blocked",
        }

    # Bind material evidence before claiming an action attempt.  This makes a
    # first validator distinguishable from unknown legacy consumption and lets
    # the cumulative gate refuse a repeated request without spawning anything.
    action = load_action(action_id, root=trunk) or action
    incident = action.get("incident") if isinstance(action, Mapping) else None
    incident_generation = (
        incident.get("authoritative_generation")
        if isinstance(incident, Mapping)
        else None
    )
    if not isinstance(incident_generation, str):
        return {
            "action_id": action_id,
            "recovery_state": "awaiting_owner_decision",
            "reason": "canonical_incident_generation_missing",
        }
    budget = bind_incident_budget(
        action_id,
        action_id,
        incident_generation,
        {"policy_version": POLICY_VERSION},
        root=trunk,
    )

    generation_fingerprint = hashlib.sha256(
        json.dumps(generation, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    validator_operations = [
        operation_id
        for operation_id in (budget.get("operations") or {})
        if str(operation_id).startswith(f"review-validator:{action_id}:")
    ]
    operation_id = (
        f"review-validator:{action_id}:{generation_fingerprint}:"
        f"{len(validator_operations) + 1}"
    )
    claim_id = f"review-publication:{action_id}"
    from cascade.review_validation import reconcile_interrupted_review_validation

    reconcile_interrupted_review_validation(action_id, claim_id, root=trunk)
    receipt_state, reusable_receipt = match_review_validation_receipt(
        action_id, validation_material, root=trunk
    )
    validation_operation = None
    if receipt_state == "same_material_fenced":
        return {
            "action_id": action_id,
            "recovery_state": action.get("recovery_state"),
            "attempt_count": action.get("attempt_count"),
            "reason": "validation_budget_deterministic_material_unchanged",
            "incident_id": action_id,
            "claim_id": claim_id,
            "operation_id": reusable_receipt.get("operation_id")
            if reusable_receipt
            else None,
        }
    if receipt_state == "unavailable":
        return {
            "action_id": action_id,
            "recovery_state": action.get("recovery_state"),
            "attempt_count": action.get("attempt_count"),
            "reason": "validation_receipt_unavailable",
            "incident_id": action_id,
            "claim_id": claim_id,
            "operation_id": reusable_receipt.get("operation_id")
            if reusable_receipt
            else None,
        }
    if receipt_state == "matching_green" and reusable_receipt is not None:
        operation_id = str(reusable_receipt["operation_id"])
    else:
        budget_decision, validation_operation = reserve_review_validation(
            action_id,
            claim_id,
            operation_id,
            root=trunk,
            timeout=float(generation["validation_timeout_seconds"]),
            environment_revision=dict(generation["environment_revision"]),
            profile=validation_profile,
            material=validation_material,
            parent_operation_id=next((
                op_id for op_id, op in (budget.get("operations") or {}).items()
                if op_id.startswith(f"mandatory-repair:{action_id}:")
                and op.get("state") == "reserved" and op.get("claim_id") == claim_id
            ), None),
        )
        reusable_receipt = None
    if receipt_state != "matching_green" and validation_operation is None:
        return {
            "action_id": action_id,
            "recovery_state": action.get("recovery_state"),
            "attempt_count": action.get("attempt_count"),
            "reason": f"validation_budget_{budget_decision.reason}",
            "incident_id": action_id,
            "claim_id": claim_id,
            "operation_id": operation_id,
        }

    if action.get("recovery_state") == "awaiting_owner_decision":
        decisions = [
            item
            for item in action.get("owner_decisions", [])
            if isinstance(item, Mapping) and item.get("state") != "resolved"
        ]
        if not decisions:
            fingerprint = hashlib.sha256(
                json.dumps(generation, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            decision_id = f"review-resolution:{action_id}:generation:{fingerprint}"
            action = record_owner_decision(
                action_id,
                decision_id,
                root=trunk,
                owner=team_kind,
                metadata={"team_id": team_id, "publication_generation": generation},
            )
            decisions = [
                item
                for item in action.get("owner_decisions", [])
                if isinstance(item, Mapping) and item.get("state") != "resolved"
            ]
        for decision in decisions:
            decision_id = decision.get("decision_id")
            if decision.get("owner") != team_kind or not isinstance(decision_id, str):
                if validation_operation is not None:
                    settle_unused_review_validation(validation_operation)
                raise PermissionError(
                    "review recovery has an unresolved decision for another team"
                )
            action = record_owner_resolution(
                action_id,
                decision_id,
                f"resolved-in-owned-worktree:{action_id}",
                root=trunk,
                metadata={"team_id": team_id, "publication_generation": generation},
            )

    def publication_authority_current() -> bool:
        current = load_action(action_id, root=trunk) or {}
        generations = current.get("review_publication_generations") or []
        if (current.get("recovery_state") != "running" or not generations
            or generations[-1].get("identity") != generation
            or (current.get("recovery") or {}).get("owning_team") != {"kind": team_kind, "work_id": team_id}):
            return False
        # Historical unversioned admissions carry their own exact handoff.
        # Registered production reviews also recheck the canonical owner lifecycle.
        try:
            if (not review_record.get("forge") and not request.get("check_generation")
                and not _merge_checkpoint(current)):
                return _authorization(action_id, team_kind=team_kind, team_id=team_id, trunk=trunk) == (
                    worktree, source_ref, target_ref, heads,
                )
            if _current_owner_authority(
                action_id, team_kind=team_kind, team_id=team_id, trunk=trunk
            ) != (worktree, source_ref, target_ref, heads):
                return False
            fresh = _review_records(trunk).get(team_id, {})
            return ((fresh.get("current_generation") or 0) == review_generation
                    and fresh.get("required_check_policy") == review_policy
                    and local_review_resolution_ready(action_id, team_kind=team_kind, team_id=team_id, root=trunk))
        except (PermissionError, ValueError, RuntimeError, BoardError, OSError):
            return False

    def checkpoint_publication() -> None:
        fresh = _review_records(trunk).get(team_id, {})
        if fresh.get("forge"):
            snapshot = _fresh_review_snapshot(fresh, root=trunk)
            if not _matches_review_pair(snapshot, fresh, *heads):
                target_now = snapshot.get("target_revision")
                moved = target_now and _matches_review_pair(snapshot, fresh, heads[0], target_now)
                raise ActionFailure("owner_decision", "The original forge review changed or is unavailable.",
                                    metadata={"reason": "target_remote_changed" if moved else "review_observation_changed"})
            from cascade.review_health import review_check_obligations
            policy = snapshot.get("required_check_policy") or {}
            if review_check_obligations(policy) != review_check_obligations(review_policy):
                raise ActionFailure("owner_decision", "The review's check obligations changed.",
                                    metadata={"reason": "review_acceptance_changed"})
            if request.get("check_generation"):
                obligation = (load_action(action_id, root=trunk)["recovery"]["evidence"]
                              .get("check_request") or {})
                from cascade.review_health import epic_repair_current

                if not epic_repair_current(snapshot, obligation):
                    raise ActionFailure("owner_decision", "The recorded mandatory failure changed.",
                                        metadata={"reason": "review_acceptance_changed"})
        from cascade.review_rebase import _remote_head
        if (not publication_authority_current()
            or _git(worktree, "rev-parse", "HEAD") != generation["source_head"]
            or tuple(_remote_head(worktree, "origin", ref) for ref in (source_ref, target_ref)) != heads):
            raise ActionFailure("owner_decision", "Publication authority or the original heads changed.",
                                metadata={"reason": "owner_authority_changed"})
        record_action_checkpoint(
            action_id, f"source-publication:{operation_id}", root=trunk,
            refs={"source": source_ref, "target": target_ref},
            shas={"source": heads[0], "target": heads[1], "candidate": generation["source_head"]},
            test_summary=operation_id,
            resume_instructions="Confirm the exact candidate on the original forge review before retrying.",
        )

    validation_consumed = False
    validation_started = False

    def execute(_context: object) -> dict[str, object]:
        nonlocal validation_consumed, validation_started
        preflight = prepare_review_rebase_turn(action_id, root=trunk)
        if preflight.turn is None:
            blocker = preflight.blocker
            raise ActionFailure(
                "owner_decision",
                blocker.message if blocker is not None else "review preflight failed",
                metadata={
                    "reason": blocker.code
                    if blocker is not None
                    else "preflight_failed",
                    "publication_generation": generation,
                },
            )
        turn = preflight.turn
        local_head = _git(worktree, "rev-parse", "--verify", "HEAD^{commit}")
        if (
            not local_review_resolution_ready(action_id, team_kind=team_kind, team_id=team_id, root=trunk)
            or not local_head
            or local_head != generation["source_head"]
            or not all(_is_ancestor(worktree, head, local_head) for head in heads)
        ):
            raise ActionFailure(
                "owner_decision",
                "The owned branch no longer contains both admitted review heads.",
                metadata={
                    "reason": "local_resolution_not_ready",
                    "publication_generation": generation,
                },
            )
        modified = tuple(
            path
            for path in (
                _git(worktree, "diff", "--name-only", f"{heads[1]}..{local_head}") or ""
            ).splitlines()
            if path
        )
        validation_started = reusable_receipt is None
        publication = check_and_publish_review_rebase(
            turn,
            ReviewRebaseExecution(True, local_head, modified),
            validation_operation=validation_operation,
            validation_material=validation_material,
            reusable_receipt=reusable_receipt,
            authority_current=publication_authority_current,
            before_push=checkpoint_publication,
        )
        current_budget = read_incident_budget(action_id, root=trunk) or {}
        receipt = (current_budget.get("operations") or {}).get(operation_id) or {}
        validation_consumed = (
            reusable_receipt is not None or receipt.get("state") == "settled"
        )
        if not publication.published:
            blocker = publication.blocker
            raise ActionFailure(
                "owner_decision",
                blocker.message if blocker is not None else "review publication failed",
                metadata={
                    "reason": blocker.code
                    if blocker is not None
                    else "publication_failed",
                    "publication_generation": generation,
                    "checks": [
                        {
                            "command": list(check.command),
                            "returncode": check.returncode,
                            "stdout": check.stdout[-8192:],
                            "stderr": check.stderr[-8192:],
                        }
                        for check in publication.checks
                    ],
                },
            )
        if team_kind == "feature_team" and validation_material is not None:
            from cascade.review import record_exact_candidate_proof

            if not record_exact_candidate_proof(
                team_id,
                action_id,
                operation_id,
                validation_material,
                root=trunk,
            ):
                raise ActionFailure(
                    "owner_decision",
                    "The exact candidate proof could not be bound to the current review.",
                    metadata={
                        "reason": "review_candidate_proof_changed",
                        "publication_generation": generation,
                    },
                )
        return {
            "metadata": {
                "published_head": publication.source_head,
                "review_id": turn.review_id,
                "source_ref": source_ref,
                "publication_generation": generation,
                "checks": [
                    {
                        "command": list(check.command),
                        "returncode": check.returncode,
                        "stdout": check.stdout[-8192:],
                        "stderr": check.stderr[-8192:],
                    }
                    for check in publication.checks
                ],
            }
        }

    try:
        completed = resume_action(action_id, root=trunk, execute=execute)
    finally:
        if not validation_consumed:
            current_budget = read_incident_budget(action_id, root=trunk) or {}
            receipt = (current_budget.get("operations") or {}).get(operation_id) or {}
            if validation_operation is not None and receipt.get("state") == "reserved":
                if validation_started:
                    settle_interrupted_review_validation(validation_operation)
                else:
                    settle_unused_review_validation(validation_operation)
    result = {
        "action_id": action_id,
        "recovery_state": completed.get("recovery_state"),
        "attempt_count": completed.get("attempt_count"),
        "failure_classification": completed.get("failure_classification"),
        "incident_id": action_id,
        "claim_id": claim_id,
        "operation_id": operation_id,
    }
    if completed.get("recovery_state") not in {"completed", "running"}:
        from cascade.task.action_recovery import capture_and_route_action_failure

        latest = (completed.get("attempts") or [{}])[-1]
        details = latest.get("completion_metadata") or {}
        result["reason"] = details.get("reason") or "review_publication_failed"
        capture_and_route_action_failure(
            action_id,
            "review_rebase",
            affected_work_id=team_id,
            intended_target_ref=target_ref,
            root=trunk,
            failure_code=str(result["reason"]),
            safe_summary=(
                f"Review publication failed: {result['reason']}. Correct the owned branch or validation, "
                f"then call publish_review_resolution with action_id {action_id}."
            ),
            owning_team={"kind": team_kind, "work_id": team_id},
            evidence={"source_ref": source_ref, "target_ref": target_ref},
        )
    # A failed Update Branch action and the later review-health action can
    # describe the same conflict episode. Once the reviewed source contains
    # the target and is published, reconcile that older durable warning too.
    integration_action_id = f"{team_id}:integration_branch_update"
    integration_action = load_action(integration_action_id, root=trunk)
    if (
        completed.get("recovery_state") == "completed"
        and integration_action is not None
        and integration_action.get("recovery_state") != "completed"
    ):
        result["integration_recovery"] = retry_team_integration_branch_update(
            integration_action_id,
            team_kind=team_kind,
            team_id=team_id,
            root=trunk,
        )
    return result
