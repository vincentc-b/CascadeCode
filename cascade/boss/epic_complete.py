"""Epic completion gates, human confirm, and war_room close prompt (task_042).

War Room prompt (``docs/_queue/war_room.jsonl``, event type ``Toast``):

- ``payload["kind"]``: ``"epic_ready_to_close"``
- ``payload["epic_id"]`` and ``payload["id"]``: the epic work id (stable for task_044)
- ``payload["message"]`` / ``payload["body"]``: short human-readable text

Idempotency (``surface_epic_close_prompt``): while an epic is ready to close, at most
one Toast is appended per ``(resolved repo root, epic_id)`` per process. A module-local
set records surfaces; repeat calls are no-ops. Use ``reset_epic_close_prompt_surfaces()``
in tests to clear that set.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from cascade.board.context import resolve_root
from cascade.board.errors import BoardError, GitError, NotFound
from cascade.board.store import move_doc, read_doc
from cascade.board.types import WorkId, WorkMeta
from cascade.comments.store import read_comments
from cascade.review import (
    EpicCloseBlocker,
    EpicCloseStage,
    EpicReviewSnapshot,
    ForgeReviewState,
    epic_review_snapshot,
    persist_epic_review_snapshot,
    refresh_epic_review_snapshot,
    validate_review_url,
)
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.lock import process_lock
from cascade.watchdog.types import Event, Principal

_TOAST_KIND = "epic_ready_to_close"
_LOG = logging.getLogger(__name__)
_surfaced_prompts: set[tuple[str, str]] = set()


@dataclass(frozen=True)
class EpicCompleteResult:
    ok: bool
    reason: str | None = None
    blocker_ids: tuple[WorkId, ...] = ()
    conflict_paths: tuple[str, ...] = ()
    review_url: str | None = None
    close_stage: EpicCloseStage | None = None
    source_branch: str | None = None
    target_branch: str | None = None
    forge_state: ForgeReviewState = "unknown"
    blocker: EpicCloseBlocker | None = None

    def __post_init__(self) -> None:
        if self.review_url is not None:
            validate_review_url(self.review_url)
        if self.close_stage == "blocked" and self.blocker is None:
            raise ValueError(
                "blocked epic close result requires actionable blocker details"
            )


def reset_epic_close_prompt_surfaces() -> None:
    """Clear in-process ``surface_epic_close_prompt`` deduplication (tests only)."""

    _surfaced_prompts.clear()


def epic_ready_to_close(epic_id: WorkId, *, root: Path | None = None) -> bool:
    """True when every child feature is delivered or explicitly removed from scope."""

    repo = resolve_root(root)
    from cascade.workspace.integration_worktree import locate_trunk, merged_board_readonly

    try:
        board = merged_board_readonly(locate_trunk(repo))
    except BoardError:
        return False
    return _epic_ready_to_close(epic_id, repo=repo, board=board)


def _epic_ready_to_close(epic_id: WorkId, *, repo: Path, board) -> bool:
    return _epic_close_blocker(epic_id, repo=repo, board=board) is None


def _epic_close_blocker(
    epic_id: WorkId, *, repo: Path, board
) -> EpicCompleteResult | None:
    """Return all child prerequisites before evaluating Epic publication.

    Keep the public boolean readiness check for existing callers, but retain the
    specific gate for the human close endpoint.  A generic ``not_ready`` left
    operators unable to distinguish unfinished work from a comment thread that
    merely needed resolving.
    """

    if epic_id not in board.by_id:
        return EpicCompleteResult(ok=False, reason="not_ready")
    epic_meta = board.by_id[epic_id]
    if epic_meta.tier != "epic":
        return EpicCompleteResult(ok=False, reason="wrong_tier")
    from cascade.review import (
        _load, _proven_acceptance, feature_delivery_satisfies_integration, feature_delivery_views,
        stacked_release_current,
    )
    from cascade.workspace.integration_worktree import locate_trunk

    repair_blocker = _unverified_child_repair_blocker(epic_id, repo=repo, board=board)
    incomplete = _incomplete_child_feature_ids(epic_id, board, repo=repo)
    if incomplete is None:
        return EpicCompleteResult(ok=False, reason="no_child_features")
    incomplete |= _incomplete_epic_review_children(epic_id, board, repo=repo)
    trunk = locate_trunk(repo)
    registered = _load(trunk)
    reviewed = {
        fid for fid in _child_feature_ids(epic_id, board)
        if fid in registered and fid in board.by_id
        and board.by_id[fid].status == "completed"
        and (registered[fid].get("url") or registered[fid].get("accepted_merge_sha"))
    }
    awaiting = {fid for fid in reviewed if not registered[fid].get("closed")}
    if reviewed:
        views = feature_delivery_views(reviewed, root=repo, board_snapshot=board)
        incomplete.update(
            fid for fid in reviewed
            if not feature_delivery_satisfies_integration(views[fid])
            or not _proven_acceptance(registered[fid], trunk)
            or (registered[fid].get("stacked_acceptance")
                and not stacked_release_current(registered[fid], epic_id, trunk))
        )
    if repair_blocker:
        return replace(
            repair_blocker,
            blocker_ids=tuple(sorted(incomplete | set(repair_blocker.blocker_ids))),
        )
    if incomplete:
        return EpicCompleteResult(
            ok=False,
            reason="pending_feature_review" if incomplete <= awaiting else "child_features_incomplete",
            blocker_ids=tuple(sorted(incomplete)),
        )
    from cascade.cancellation_feedback import cancellation_dispatch_gated
    from cascade.review import epic_has_pending_feature_review

    if cancellation_dispatch_gated(epic_meta, board=board, root=repo):
        return EpicCompleteResult(ok=False, reason="parent_cancellation_pending")

    if epic_has_pending_feature_review(epic_id, root=repo):
        return EpicCompleteResult(ok=False, reason="pending_feature_review")
    open_comments = _open_human_comment_ids(epic_id, repo)
    if open_comments:
        return EpicCompleteResult(
            ok=False,
            reason="open_human_comments",
            blocker_ids=tuple(open_comments),
        )
    return None


def _unverified_child_repair_blocker(epic_id: WorkId, *, repo: Path, board) -> EpicCompleteResult | None:
    """A terminal board document is not independent proof of a repair."""
    from cascade.feature.repair import latest_feature_repair_records

    child_ids = _child_feature_ids(epic_id, board)
    records = latest_feature_repair_records(child_ids, root=repo)
    from cascade.review import review_record_for_feature

    pending = []
    for feature_id in sorted(records):
        action = records[feature_id]
        child = board.by_id.get(feature_id)
        if (
            action.get("repair_route") != "open_review"
            or action.get("phase") in {"refused", "blocked", "superseded", "superseded_unexecuted"}
            or child is None or child.status == "cancelled"
        ):
            continue
        receipt = action.get("verification_postcheck")
        review = review_record_for_feature(feature_id, root=repo)
        if (
            action.get("phase") != "verified" or not isinstance(receipt, dict)
            or receipt.get("verified") is not True
            or receipt.get("repair_action_id") != action.get("action_id")
            or receipt.get("repair_generation") != action.get("generation")
            or not review or review.get("acceptance_wait")
            or review.get("publication_action_id") != action.get("action_id")
            or review.get("current_generation") != action.get("generation")
            or review.get("accepted_source_head") != receipt.get("source_head")
            or review.get("accepted_merge_sha") != receipt.get("accepted_merge_sha")
            or review.get("url") != action.get("review_url")
            or review.get("target_branch") != action.get("target_ref")
        ):
            pending.append(feature_id)
    if pending:
        return EpicCompleteResult(ok=False, reason="child_repair_verification_pending", blocker_ids=tuple(pending))
    return None


def surface_epic_close_prompt(epic_id: WorkId, *, root: Path | None = None) -> None:
    """Append a war_room Toast when the epic is ready; idempotent per process (see module doc)."""

    repo = resolve_root(root)
    if not epic_ready_to_close(epic_id, root=repo):
        return
    key = (str(repo.resolve()), epic_id)
    message = f"Epic {epic_id} is ready to close"
    with process_lock:
        if key in _surfaced_prompts:
            return
        append_event(
            "war_room",
            Event(
                type="Toast",
                ts=datetime.now(timezone.utc),
                payload={
                    "kind": _TOAST_KIND,
                    "id": epic_id,
                    "epic_id": epic_id,
                    "message": message,
                    "body": message,
                },
                dest="war_room",
            ),
            root=repo,
        )
        _surfaced_prompts.add(key)


def epic_completed_recorded(epic_id: WorkId, *, root: Path) -> bool:
    """True when ``EpicCompleted`` for ``epic_id`` is already on ``war_room``."""

    events, _ = read_events("war_room", 0, root=root)
    return any(
        event.type == "EpicCompleted" and event.payload.get("epic_id") == epic_id
        for event in events
    )


def try_complete_epic(epic_id: WorkId, *, root: Path | None = None) -> bool:
    """Reconcile the registered Epic merge or check readiness to publish its review."""

    return try_complete_epic_result(epic_id, root=root).ok


def try_complete_epic_result(
    epic_id: WorkId, *, root: Path | None = None,
    observed_review: tuple[dict[str, object], dict[str, object]] | None = None,
) -> EpicCompleteResult:
    """Reconcile one Epic while retaining its durable publication result."""

    # Automatic recovery and a concurrent human Close share the same
    # check/create boundary. The durable review/event stores provide
    # idempotency after this in-process serialization point.
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    from cascade.workspace.integration_worktree import locate_trunk

    trunk = locate_trunk(resolve_root(root))
    with task_lifecycle_lock(root=trunk):
        result = _finish_epic_completion_result(epic_id, root=root, observed_review=observed_review)
        if result.ok:
            cleanup_closed_epics(trunk, {epic_id})
        return result


def cleanup_closed_epics(trunk: Path, epic_ids: set[str]) -> None:
    """Branch maintenance cannot block delivery or reverse an Epic completion."""
    from cascade.workspace.epic_cleanup import retire_epic_branches

    try:
        retire_epic_branches(trunk, epic_ids)
    except Exception:
        _LOG.warning("Local branch cleanup deferred for %s", sorted(epic_ids), exc_info=True)


def confirm_epic_complete(
    epic_id: WorkId, by: Principal, *, root: Path | None = None
) -> bool:
    """Human-only: move the epic to completed and emit ``EpicCompleted`` on ``war_room``."""

    return confirm_epic_complete_result(epic_id, by, root=root).ok


def confirm_epic_complete_result(
    epic_id: WorkId, by: Principal, *, root: Path | None = None
) -> EpicCompleteResult:
    """Complete an epic and retain the refusal reason for API callers."""

    if by != "human":
        return EpicCompleteResult(ok=False, reason="unauthorized")
    from cascade.board.store import _atomic_write_text
    from cascade.task.lifecycle_lock import task_lifecycle_lock
    from cascade.workspace.integration_worktree import locate_trunk, refresh_merged_board

    repo = resolve_root(root)
    trunk = locate_trunk(repo)
    with task_lifecycle_lock(root=trunk):
        review = epic_review_snapshot(epic_id, root=trunk)
        if review and review.review_url:
            return _finish_epic_completion_result(epic_id, root=repo)
        try:
            board = refresh_merged_board(trunk)
        except BoardError:
            return EpicCompleteResult(ok=False, reason="child_board_unavailable")
        parent = board.by_id.get(epic_id)
        if parent is None or parent.tier != "epic" or parent.status != "active":
            return _finish_epic_completion_result(epic_id, root=repo)
        children = _child_feature_ids(epic_id, board)
        if not children:
            return EpicCompleteResult(ok=False, reason="no_child_features")
        intent = _close_request_path(trunk, epic_id)
        scope = _close_request_scope(parent, children)
        try:
            if not intent.exists() or intent.read_text(encoding="utf-8") != scope:
                _atomic_write_text(intent, scope)
        except (OSError, UnicodeError):
            return EpicCompleteResult(ok=False, reason="close_request_unavailable")
    from cascade.review import reconcile_feature_review_completions

    reconcile_feature_review_completions(trunk, feature_ids=children)
    return try_complete_epic_result(epic_id, root=repo)


def resume_requested_closeout(epic_id: WorkId, *, root: Path) -> None:
    """The ordinary sweep and accepted health path join the same publication fence."""
    from cascade.workspace.integration_worktree import locate_trunk

    trunk = locate_trunk(root)
    if _close_request_path(trunk, epic_id).is_file():
        try_complete_epic_result(epic_id, root=trunk)


def _close_request_path(trunk: Path, epic_id: WorkId) -> Path:
    return trunk / ".cascade" / "close_requests" / f"{epic_id}.json"


def _close_request_scope(parent: WorkMeta, children: set[WorkId]) -> str:
    import json

    return json.dumps({
        "epic": parent.id, "approved_at": str(parent.approved_at),
        "children": sorted(children), "by": "human",
    }, sort_keys=True)


def _finish_epic_completion(epic_id: WorkId, *, root: Path | None = None) -> bool:
    """Boolean compatibility wrapper for automatic lifecycle reconciliation."""

    return _finish_epic_completion_result(epic_id, root=root).ok


def _finish_epic_completion_result(
    epic_id: WorkId, *, root: Path | None = None,
    observed_review: tuple[dict[str, object], dict[str, object]] | None = None,
) -> EpicCompleteResult:
    repo = resolve_root(root)
    from cascade.workspace.integration_worktree import get_integration_worktree, locate_trunk, refresh_merged_board

    # Publication already checked the child inventory and staged the plan.
    # A registered implementation review owns the remaining transition.
    trunk = locate_trunk(repo)
    persisted = epic_review_snapshot(epic_id, root=trunk)
    if observed_review or (persisted and persisted.review_url):
        return _complete_registered_epic(epic_id, trunk, observed_review)

    try:
        board = refresh_merged_board(trunk)
    except BoardError:
        return EpicCompleteResult(ok=False, reason="child_board_unavailable")
    if epic_id not in board.by_id:
        return EpicCompleteResult(ok=False, reason="not_ready")
    epic_meta = board.by_id[epic_id]
    if epic_meta.tier != "epic":
        return EpicCompleteResult(ok=False, reason="wrong_tier")
    intent = _close_request_path(trunk, epic_id)
    if intent.exists() and epic_meta.status == "active":
        children = _child_feature_ids(epic_id, board)
        try:
            scope = intent.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return EpicCompleteResult(ok=False, reason="close_request_unavailable")
        if scope != _close_request_scope(epic_meta, children):
            return EpicCompleteResult(ok=False, reason="close_request_scope_changed")
    repair_blocker = _unverified_child_repair_blocker(epic_id, repo=repo, board=board)
    if repair_blocker is not None:
        return _epic_close_blocker(epic_id, repo=repo, board=board) or repair_blocker
    if epic_meta.status == "completed" and epic_meta.path.parent.name == "3_completed":
        if _completed_on_operator_trunk(epic_id, repo):
            if _retired_child_ids(epic_meta, board) and not epic_completed_recorded(epic_id, root=repo):
                blocker = _epic_close_blocker(epic_id, repo=repo, board=board)
                if blocker is not None:
                    return blocker
            retirement = _retire_epic_worktree(epic_id, repo)
            if retirement:
                return retirement
            _emit_epic_completed(epic_id, repo)
            return EpicCompleteResult(ok=True, close_stage="completed")
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.workspace.architecture_review import ArchitectureProposalError

    try:
        require_lifecycle_review_gate(epic_id, "closeout", root=repo)
    except ArchitectureProposalError as exc:
        return EpicCompleteResult(ok=False, reason=str(exc))
    blocker = _epic_close_blocker(epic_id, repo=repo, board=board)
    if blocker is not None:
        return blocker
    try:
        epic_doc = read_doc(epic_id, root=repo)
    except NotFound:
        return EpicCompleteResult(ok=False, reason="not_found")
    from cascade.boss.merge import promote_epic_to_trunk
    from cascade.review import ensure_epic_review

    if persisted and not (persisted.blocker and persisted.blocker.code.startswith("trunk_preflight_")):
        return _epic_review_result(persisted)
    from cascade.workspace.closeout import CloseoutHistoryError

    try:
        review = ensure_epic_review(epic_id, root=repo)
    except CloseoutHistoryError as exc:
        return EpicCompleteResult(
            ok=False, reason="review_failed", close_stage="blocked",
            blocker=EpicCloseBlocker("physical_board_unavailable", str(exc), True),
        )
    except GitError:
        _LOG.exception("could not open epic review for %s", epic_id)
        return EpicCompleteResult(
            ok=False, reason="review_failed", close_stage="blocked",
            blocker=EpicCloseBlocker(
                code="review_publication_failed",
                message="Retry after restoring forge access or resolving the publication error.",
                retryable=True,
            ),
        )
    if review is not None:
        return _complete_registered_epic(epic_id, trunk)
    if persisted is not None:
        return _epic_review_result(persisted)

    # Offline/manual promotion must carry the live terminal document when
    # activation retained the operator brief instead of creating a pointer.
    from cascade.workspace.integration_worktree import automated_product_checkout
    if automated_product_checkout(trunk) and epic_doc.meta.status != "completed":
        move_doc(epic_id, "completed", root=repo)
    promote_result = promote_epic_to_trunk(epic_id, root=repo)
    if not promote_result.ok:
        if promote_result.reason == "branch_missing" and _skip_epic_promote(
            epic_doc, repo=repo
        ):
            pass
        else:
            return EpicCompleteResult(
                ok=False,
                reason=promote_result.reason or "promote_failed",
                conflict_paths=promote_result.conflict_paths,
            )
    terminal_commit = move_doc(epic_id, "completed", root=repo)
    from cascade.board.context import resolve_tracking_root

    if (terminal_commit and promote_result.target_branch and resolve_tracking_root(trunk) == trunk
            and get_integration_worktree(trunk, "epic", epic_id)):
        # Offline activation may have left a pointer at the active path.
        # First promote the live plan over that pointer, then carry the
        # owner's terminal commit into trunk before proving retirement.
        from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

        terminal = merge_exact_lifecycle_candidate(
            trunk, trunk, terminal_commit, promote_result.target_branch,
            owner_work_id=epic_id, owner_tier="epic", owner_must_match_checkout=False,
        )
        if not terminal.ok:
            return EpicCompleteResult(ok=False, reason=terminal.reason or "promote_failed",
                                      conflict_paths=terminal.conflict_paths)
    _complete_epic_trunk_pointer(epic_id, trunk=trunk)
    retirement = _retire_epic_worktree(epic_id, repo)
    if retirement is not None:
        return retirement
    _emit_epic_completed(epic_id, repo)
    return EpicCompleteResult(ok=True, close_stage="completed")


def _epic_review_result(snapshot: EpicReviewSnapshot) -> EpicCompleteResult:
    """Return the canonical persisted review state from a repeated Close."""

    return EpicCompleteResult(
        ok=False,
        reason="pending_epic_review"
        if snapshot.stage != "blocked"
        else "review_failed",
        review_url=snapshot.review_url,
        close_stage=snapshot.stage,
        source_branch=snapshot.source_branch,
        target_branch=snapshot.target_branch,
        forge_state=snapshot.forge_state,
        blocker=snapshot.blocker,
    )


def _complete_registered_epic(
    epic_id: WorkId, trunk: Path,
    observed_review: tuple[dict[str, object], dict[str, object]] | None = None,
) -> EpicCompleteResult:
    """Consume one forge observation, then deliver the durable completion once."""
    review = refresh_epic_review_snapshot(epic_id, root=trunk, observed_review=observed_review)
    if review is None:
        return EpicCompleteResult(ok=False, reason="review_failed")
    if not review.verified_closure:
        return _epic_review_result(review)
    from cascade.review_health import _reconcile_completed_review
    from cascade.task.action_recovery import ActionRecoveryUnavailable

    _emit_epic_completed(epic_id, trunk)
    try:
        _reconcile_completed_review(epic_id, trunk)
    except ActionRecoveryUnavailable:
        _LOG.warning("Recovery ledger unavailable for merged %s", epic_id, exc_info=True)
    try:
        _finish_epic_retirement(epic_id, trunk, review)
    except Exception:
        # No failure in optional checkout maintenance can reverse a merge.
        _LOG.warning("Local checkout maintenance deferred for %s", epic_id, exc_info=True)
    return EpicCompleteResult(
        ok=True, close_stage="completed", forge_state="merged", review_url=review.review_url,
        source_branch=review.source_branch, target_branch=review.target_branch,
    )


def _sync_receipt(sync) -> dict[str, object]:
    return {
        "ok": sync.ok,
        "target": sync.target,
        "local_sha": sync.local_sha,
        "remote_sha": sync.remote_sha,
        "sync_result": sync.sync_result,
        "board_fingerprint": sync.board_fingerprint,
        "reason": sync.reason,
        "owner": sync.owner,
        "prerequisite": sync.prerequisite,
        "recovery_ref": getattr(sync, "recovery_ref", None),
        "inspection": sync.inspection.receipt() if getattr(sync, "inspection", None) else None,
    }


def _completed_on_operator_trunk(epic_id: WorkId, repo: Path) -> bool:
    """Retire the integration worktree only after local trunk owns completion."""

    from cascade.board.store import list_board
    from cascade.workspace.integration_worktree import is_trunk_pointer, locate_trunk

    meta = list_board(locate_trunk(repo)).by_id.get(epic_id)
    return bool(
        meta is not None
        and meta.status == "completed"
        and meta.path.parent.name == "3_completed"
        and not is_trunk_pointer(meta)
    )


def _emit_epic_completed(epic_id: WorkId, repo: Path) -> None:
    if epic_completed_recorded(epic_id, root=repo):
        return
    append_event(
        "war_room",
        Event(
            type="EpicCompleted",
            ts=datetime.now(timezone.utc),
            payload={"epic_id": epic_id},
            dest="war_room",
        ),
        root=repo,
    )


def _finish_epic_retirement(epic_id: WorkId, trunk: Path, review: EpicReviewSnapshot) -> None:
    """Retry local maintenance only while there is a checkout to retire."""
    from cascade.workspace.branch_synchronization import synchronize_operator_trunk
    from cascade.workspace.integration_worktree import get_integration_worktree

    if not get_integration_worktree(trunk, "epic", epic_id):
        return
    if not review.accepted_merge_sha:
        _LOG.warning("Keeping checkout for %s without a merge SHA", epic_id)
        return
    # Target may have advanced since merge. The sync routine verifies that
    # today's target contains the merge and permits only a safe fast-forward.
    sync = synchronize_operator_trunk(
        root=trunk, target=review.target_branch, accepted_sha=review.accepted_merge_sha,
    )
    updated = replace(
        review, sync_receipt=_sync_receipt(sync), board_fingerprint=sync.board_fingerprint,
    )
    if not persist_epic_review_snapshot(epic_id, updated, root=trunk, expected=review) or not sync.ok:
        return
    pending = _retire_epic_worktree(epic_id, trunk)
    if pending and pending.blocker:
        receipt = dict(updated.sync_receipt, retirement_pending=True, reason=pending.blocker.message,
                       prerequisite=pending.blocker.prerequisite)
        persist_epic_review_snapshot(epic_id, replace(updated, sync_receipt=receipt), root=trunk, expected=updated)


def _retire_epic_worktree(epic_id: WorkId, repo: Path) -> EpicCompleteResult | None:
    """Report the outstanding cleanup to the caller until physical retirement succeeds."""

    from cascade.workspace.integration_worktree import (
        locate_trunk,
        prove_terminal_retirement,
        retire_integration_worktree,
    )

    trunk = locate_trunk(repo)
    proof = prove_terminal_retirement("epic", epic_id, trunk=trunk)
    if not proof.ok:
        _LOG.warning(
            "could not retire completed epic worktree %s: %s; %s",
            epic_id,
            proof.reason,
            proof.next_action,
        )
        message = proof.reason or "Epic retirement evidence is incomplete"
        prerequisite = proof.next_action or "Recheck the terminal descendants."
    else:
        try:
            if retire_integration_worktree("epic", epic_id, merged_into="HEAD", trunk=trunk):
                return None
        except Exception:
            _LOG.exception("could not retire completed epic worktree %s", epic_id)
        message = "The Epic checkout or its discussion handoff still needs retirement."
        prerequisite = "Check the Epic worktree and retry closure."
    return EpicCompleteResult(
        ok=False, reason="retirement_pending", close_stage="blocked",
        blocker=EpicCloseBlocker("retirement_pending", message, True, "operator", prerequisite),
    )


def on_feature_completed(feature_id: WorkId, *, root: Path | None = None) -> None:
    """After a feature lands in completed, prompt to close the parent epic when all features are done."""

    repo = resolve_root(root)
    try:
        feature = read_doc(feature_id, root=repo)
    except NotFound:
        return
    if feature.meta.tier != "feature":
        return
    epic_id = feature.meta.parent
    if not epic_id:
        return
    from cascade.workspace.integration_worktree import locate_trunk, merged_board

    board = merged_board(locate_trunk(repo))
    parent = board.by_id.get(epic_id)
    if parent is None or parent.tier != "epic":
        return
    surface_epic_close_prompt(epic_id, root=repo)


def _skip_epic_promote(epic_doc, *, repo: Path) -> bool:
    """True when there is no ``epic/{id}`` integration branch to merge (trunk-only epic)."""

    if epic_doc.meta.integration_branch is not None:
        return False
    from cascade.workspace.integration_worktree import load_registry, locate_trunk

    trunk = locate_trunk(repo)
    for entry in load_registry(trunk):
        if entry.kind == "epic" and entry.work_id == epic_doc.meta.id:
            return False
    return True


def _child_feature_ids(epic_id: WorkId, board) -> set[WorkId]:
    epic = board.by_id[epic_id]
    ids = set(epic.children) | {row.child_id for row in epic.cancellation_feedback}
    for meta in board.by_id.values():
        if meta.tier == "feature" and meta.parent == epic_id:
            ids.add(meta.id)
    return ids


def _retired_child_ids(parent: WorkMeta, board) -> set[WorkId]:
    return {row.child_id for row in parent.cancellation_feedback} | {
        meta.id for meta in board.by_id.values()
        if meta.parent == parent.id and meta.status in {"cancelling", "cancelled"}
    }


def _incomplete_epic_review_children(
    epic_id: WorkId, board, *, repo: Path,
    checkout: Path | None = None, revision: str | None = None,
    tracking_revision: str | None = None,
) -> set[WorkId]:
    """Independently prove the child obligations in the exact review tree."""
    from cascade.board.context import resolve_tracking_root
    from cascade.board.gitutil import head_sha
    from cascade.workspace.closeout import read_closeout_board
    from cascade.workspace.integration_worktree import (
        load_registry_readonly, locate_trunk, resolve_mutation_owner,
    )

    parent = board.by_id[epic_id]
    ids = _child_feature_ids(epic_id, board)
    try:
        trunk = locate_trunk(repo)
        tracking = resolve_tracking_root(trunk)
        if tracking != trunk:
            # A product commit does not name the tracking tree. A published
            # review supplies its independent tracking revision.
            if checkout is not None and tracking_revision is None:
                return _retired_child_ids(parent, board)
            checkout, revision = tracking, tracking_revision
        elif checkout is None:
            registered = any(
                entry.work_id == epic_id and entry.kind == "epic"
                for entry in load_registry_readonly(trunk, strict=True)
            )
            if not registered and (
                parent.integration_branch or parent.path.is_relative_to(trunk / ".cascade")
            ):
                return ids
            if not registered and not parent.cancellation_feedback:
                return set()
            checkout = resolve_mutation_owner(epic_id, trunk=repo, tier="epic", readonly=True)
        pinned = revision or head_sha(checkout)
        if pinned is None:
            from cascade.board.gitutil import has_git

            return ids if has_git(checkout) else set()
        physical = read_closeout_board(checkout, pinned, ids | {epic_id})
        copied_parent = physical.by_id.get(epic_id)
        if copied_parent is None or copied_parent.tier != "epic":
            return ids
        extra = set(copied_parent.children) - ids
        extra.update(row.child_id for row in copied_parent.cancellation_feedback if row.child_id not in ids)
        incomplete = extra | {
            child_id for child_id in ids
            if (child := physical.by_id.get(child_id)) is None
            or (projected := board.by_id.get(child_id)) is None
            or child.status != projected.status
            or not _child_feature_satisfies_closeout(child, copied_parent, repo=repo, evidence_root=checkout)
        }
        return ids if revision is None and head_sha(checkout) != pinned else incomplete
    except (BoardError, OSError, ValueError, KeyError):
        return ids


def _child_feature_satisfies_closeout(
    child: WorkMeta, parent: WorkMeta, *, repo: Path, evidence_root: Path | None = None,
) -> bool:
    """Accept a delivered Feature or an independently reconciled retirement."""
    from cascade.cancellation_feedback import cancellation_satisfies_closeout

    return (
        child.tier == "feature"
        and child.parent == parent.id
        and child.path.parent.name == "3_completed"
        and (
            child.status == "completed"
            or cancellation_satisfies_closeout(child, parent, root=repo, evidence_root=evidence_root)
        )
    )


def _incomplete_child_feature_ids(
    epic_id: WorkId, board, *, repo: Path, landed_root: Path | None = None,
) -> set[WorkId] | None:
    """Return incomplete/missing children, or ``None`` when no features exist."""

    parent = board.by_id[epic_id]
    feature_ids = _child_feature_ids(epic_id, board)
    # An activated brief with no minted features is not delivered work.  In
    # particular, do not let the universal "all children completed" check pass
    # vacuously: startup recovery must only close epics that have actual child
    # completion state to reconcile.
    if not feature_ids:
        return None
    incomplete: set[WorkId] = set()
    for feature_id in feature_ids:
        meta = board.by_id.get(feature_id)
        if meta is None or meta.tier != "feature":
            incomplete.add(feature_id)
            continue
        pinned_replica = (
            landed_root if landed_root is not None
            and parent.path.is_relative_to(landed_root / "docs")
            and meta.path.is_relative_to(landed_root / "docs") else None
        )
        if not _child_feature_satisfies_closeout(meta, parent, repo=repo, evidence_root=pinned_replica):
            incomplete.add(feature_id)
    return incomplete


def _complete_epic_trunk_pointer(epic_id: WorkId, *, trunk: Path) -> None:
    """Move the product-trunk stub for an activated epic into ``3_completed``."""

    from datetime import date

    from cascade.board.gitutil import commit_paths, has_git
    from cascade.board.parse import parse_doc, render_doc
    from cascade.board.paths import column_dir, status_for_column
    from cascade.board.store import list_board
    from cascade.workspace.integration_worktree import automated_product_checkout, is_trunk_pointer

    from cascade.board.context import resolve_tracking_root

    if automated_product_checkout(trunk) or resolve_tracking_root(trunk) != trunk.resolve():
        return
    board = list_board(trunk)
    meta = board.by_id.get(epic_id)
    if meta is None or not is_trunk_pointer(meta):
        return
    if meta.path.parent.name == "3_completed":
        return
    doc = parse_doc(meta.path)
    old_path = meta.path.resolve()
    new_path = (trunk / column_dir("epic", "completed") / old_path.name).resolve()
    doc.meta.status = status_for_column("completed")
    doc.meta.path = new_path
    doc.meta.updated = date.today()
    doc.meta.integration_branch = None
    doc.meta.integration_worktree = None
    new_path.parent.mkdir(parents=True, exist_ok=True)
    new_path.write_text(render_doc(doc), encoding="utf-8")
    if new_path != old_path and old_path.exists():
        old_path.unlink()
    if has_git(trunk):
        paths = [new_path] if new_path == old_path else [old_path, new_path]
        commit_paths(trunk, paths, f"docs: {epic_id} trunk pointer completed")


def _open_human_comment_ids(epic_id: WorkId, repo: Path) -> list[WorkId]:
    ids: list[WorkId] = []
    for row in read_comments(epic_id, root=repo):
        if row.state == "open" and row.author == "human":
            ids.append(row.id)
    return ids
