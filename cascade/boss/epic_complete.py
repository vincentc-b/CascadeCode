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
from cascade.tracking import MergeRequest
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
    """Complete the epic when every persisted child feature is terminal; idempotent."""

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

    with task_lifecycle_lock(root=locate_trunk(resolve_root(root))):
        return _finish_epic_completion_result(epic_id, root=root, observed_review=observed_review)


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

    try:
        board = refresh_merged_board(locate_trunk(repo))
    except BoardError:
        return EpicCompleteResult(ok=False, reason="child_board_unavailable")
    if epic_id not in board.by_id:
        return EpicCompleteResult(ok=False, reason="not_ready")
    epic_meta = board.by_id[epic_id]
    if epic_meta.tier != "epic":
        return EpicCompleteResult(ok=False, reason="wrong_tier")
    receipt = epic_review_snapshot(epic_id, root=repo)
    if receipt and receipt.stage == "completed" and receipt.verified_closure and receipt.landed_source_sha:
        return _finish_epic_retirement(epic_id, repo, receipt)
    observation = {}
    if observed_review:
        from cascade.review import _load
        expected, live = observed_review
        if _load(locate_trunk(repo)).get(epic_id) != expected:
            return EpicCompleteResult(ok=False, reason="pending_epic_review")
        observation.update(live)
    intent = _close_request_path(locate_trunk(repo), epic_id)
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
            review_state = epic_review_snapshot(epic_id, root=repo)
            # The independently verified receipt is durable before retirement.
            # A retry after checkout removal must not require that checkout again.
            if review_state is not None and (
                not review_state.verified_closure
                or review_state.stage != "completed"
                or get_integration_worktree(locate_trunk(repo), "epic", epic_id) is not None
            ):
                review_state = refresh_epic_review_snapshot(epic_id, root=repo, observation=observation)
                if (
                    review_state is None
                    or review_state.stage == "blocked"
                    or review_state.forge_state != "merged"
                ):
                    return (
                        _epic_review_result(review_state)
                        if review_state is not None
                        else EpicCompleteResult(ok=False, reason="review_failed")
                    )
                from cascade.review import epic_review_forge

                forge = epic_review_forge(repo)
                review = MergeRequest(
                    url=review_state.review_url or "",
                    number=None,
                    forge=forge or "github",
                    source_branch=review_state.source_branch or "",
                    target_branch=review_state.target_branch or "",
                    draft=False,
                )
                if (
                    forge is None
                    or _merged_epic_review_landed(epic_id, review, repo, observation) is None
                ):
                    latest = epic_review_snapshot(epic_id, root=repo)
                    return (
                        _epic_review_result(latest)
                        if latest is not None and latest.stage == "blocked"
                        else EpicCompleteResult(ok=False, reason="verification_pending")
                    )
                review_state = epic_review_snapshot(epic_id, root=repo)
                if review_state is None or not review_state.verified_closure:
                    return EpicCompleteResult(ok=False, reason="verification_pending")
            if review_state is None and _retired_child_ids(epic_meta, board) and not epic_completed_recorded(epic_id, root=repo):
                blocker = _epic_close_blocker(epic_id, repo=repo, board=board)
                if blocker is not None:
                    return blocker
            return _finish_epic_retirement(epic_id, repo, review_state)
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

    persisted = refresh_epic_review_snapshot(epic_id, root=repo, observation=observation)
    review = None
    if persisted is not None and persisted.review_url is not None:
        if persisted.stage == "blocked" or persisted.forge_state != "merged":
            return _epic_review_result(persisted)
        from cascade.review import epic_review_forge

        forge = epic_review_forge(repo)
        if forge is None:
            # refresh would already have persisted a blocker in this case.
            return _epic_review_result(persisted)
        review = MergeRequest(
            url=persisted.review_url or "",
            number=None,
            forge=forge,
            source_branch=persisted.source_branch or "",
            target_branch=persisted.target_branch or "",
            draft=False,
        )
    else:
        if persisted is not None and not (persisted.blocker and persisted.blocker.code.startswith("trunk_preflight_")):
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
                ok=False,
                reason="review_failed",
                close_stage="blocked",
                blocker=EpicCloseBlocker(
                    code="review_publication_failed",
                    message="Retry after restoring forge access or resolving the publication error.",
                    retryable=True,
                ),
            )

    if review is None and persisted is not None:
        return _epic_review_result(persisted)

    # Publication stages the terminal document before review. After verifying
    # the landed merge, retire the reviewed checkout without rewriting it.
    if review is not None:
        remote_doc = _merged_epic_review_landed(epic_id, review, repo, observation)
        if remote_doc is None:
            latest = epic_review_snapshot(epic_id, root=repo)
            if latest is not None and latest.stage == "blocked":
                return _epic_review_result(latest)
            return EpicCompleteResult(
                ok=False,
                reason="pending_epic_review",
                review_url=review.url,
                close_stage="implementation_review_pending",
                source_branch=review.source_branch,
                target_branch=review.target_branch,
                forge_state="open",
            )
        if remote_doc.meta.status == "completed":
            verified = epic_review_snapshot(epic_id, root=repo)
            if verified is None or not verified.verified_closure:
                return EpicCompleteResult(ok=False, reason="verification_pending")
            return _finish_epic_retirement(epic_id, repo, verified)
        return EpicCompleteResult(
            ok=False,
            reason="pending_epic_review",
            review_url=review.url,
            close_stage="implementation_review_pending",
            source_branch=review.source_branch,
            target_branch=review.target_branch,
            forge_state="open",
        )

    # Offline/manual promotion must carry the live terminal document when
    # activation retained the operator brief instead of creating a pointer.
    from cascade.workspace.integration_worktree import automated_product_checkout
    if automated_product_checkout(locate_trunk(repo)) and epic_doc.meta.status != "completed":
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
    trunk = locate_trunk(repo)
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


def _epic_resolution_publication_matches(epic_id, review, source_revision, repo):
    """For a resolved Epic review, require its settled exact publication receipt."""

    from cascade.task.action_recovery import recovery_actions
    from cascade.resolution_actions import resolution_action
    from cascade.review_validation import (
        ExactValidationMaterial, exact_material_fingerprint, match_review_validation_receipt,
    )

    relevant = []
    for action in recovery_actions(root=repo):
        if action.get("action_kind") != "review_rebase":
            continue
        owner = (action.get("recovery") or {}).get("owning_team")
        if owner != {"kind": "epic_team", "work_id": epic_id}:
            continue
        admitted = resolution_action(action["action_id"], root=repo) or {}
        request = admitted.get("request") or {}
        if not request.get("review_url"):
            return False
        if request.get("review_url") == review.url:
            relevant.append((action, request))
    if not relevant:
        return True
    for action, request in relevant:
        if (
            action.get("recovery_state") != "completed"
            or request.get("source_ref") != review.source_branch
            or request.get("target_ref") != review.target_branch
        ):
            continue
        generations = action.get("review_publication_generations") or []
        generation = (generations[-1].get("identity") or {}) if generations else {}
        if generation.get("source_head") != source_revision:
            continue
        identity = generation.get("exact_validation_material")
        fingerprint = generation.get("exact_validation_fingerprint")
        if (
            not isinstance(identity, dict) or not isinstance(fingerprint, str)
            or exact_material_fingerprint(identity) != fingerprint
        ):
            continue
        route = identity.get("review") or {}
        candidate = identity.get("candidate") or {}
        if (
            route.get("review_url") != review.url
            or route.get("source_ref") != review.source_branch
            or route.get("target_ref") != review.target_branch
            or candidate.get("source_sha") != source_revision
            or candidate.get("target_sha") != request.get("observed_target_head")
        ):
            continue
        state, receipt = match_review_validation_receipt(
            action["action_id"], ExactValidationMaterial(identity, fingerprint), root=repo
        )
        if state == "matching_green" and receipt is not None:
            return True
    return False


def _merged_epic_review_landed(epic_id: WorkId, review, repo: Path, observation: dict | None = None):
    """Verify the remote delivery, or independently prove a local checkout operation."""

    import subprocess

    from cascade.board.context import resolve_tracking_root
    from cascade.board.store import read_doc_in_worktree
    from cascade.review import (
        _epic_merge_observation, epic_post_merge_ci_evidence_complete, merge_request_snapshot,
    )
    from cascade.workspace.branch_synchronization import synchronize_operator_trunk, inspect_operator_trunk
    from cascade.workspace.closeout import create_pinned_trunk_workspace
    from cascade.workspace.integration_worktree import (
        get_integration_worktree,
        locate_trunk,
    )
    from cascade.workspace.trunk import resolve_product_trunk

    trunk = locate_trunk(repo)
    target = resolve_product_trunk(trunk)
    if review.source_branch != f"epic/{epic_id}" or review.target_branch != target:
        return None
    observed_review = epic_review_snapshot(epic_id, root=repo)
    if (
        observed_review is None
        or observed_review.review_url != review.url
        or observed_review.source_branch != review.source_branch
        or observed_review.target_branch != review.target_branch
    ):
        return None
    from cascade.watchdog.config import ConfigError, read_automation_config

    try:
        remote = read_automation_config(trunk).remote
        # Verify once below against the actual merge's first parent.
        workspace = create_pinned_trunk_workspace(trunk, target=target, remote=remote)
    except (ConfigError, GitError):
        return None
    with workspace:
        checkout = workspace.path
        try:
            # Forge policy belongs to the operator project. The detached
            # history checkout can omit its local cascade.toml.
            snapshot = observation or merge_request_snapshot(trunk, review)
            if snapshot.get("state") != "merged":
                return None
        except GitError:
            _persist_epic_verification_blocker(
                epic_id,
                repo,
                "forge_evidence_unavailable",
                "Retry the exact forge observation.",
                expected=observed_review,
            )
            return None
        merge_sha = snapshot.get("merge_sha")
        accepted = snapshot.get("accepted_merge_identity")
        post_merge = snapshot.get("post_merge_ci")
        if (
            not isinstance(merge_sha, str)
            or len(merge_sha) != 40
            or not isinstance(accepted, dict)
            or accepted.get("available") is not True
            or accepted.get("merge_sha") != merge_sha
            or accepted.get("review_url") != review.url
            or accepted.get("source_branch") != review.source_branch
            or accepted.get("target_branch") != review.target_branch
            or accepted.get("source_revision") != snapshot.get("source_revision")
            or (observation is None and not epic_post_merge_ci_evidence_complete(observed_review))
            or accepted.get("observed_target_head") != workspace.revision
            or observed_review.observation_identity is None
            or observed_review.accepted_merge_sha != merge_sha
            or observed_review.observed_target_sha != workspace.revision
            or observed_review.post_merge_ci != (post_merge or {})
            or _epic_merge_observation(observed_review, snapshot).get("observation_identity")
            != observed_review.observation_identity
            or snapshot.get("url") != observed_review.review_url
            or snapshot.get("source_branch") != observed_review.source_branch
            or snapshot.get("target_branch") != observed_review.target_branch
        ):
            if observation is not None:
                _persist_epic_verification_blocker(
                    epic_id, repo, "accepted_merge_unverified",
                    "Refresh the original review to verify its merge and remote target.",
                    snapshot=snapshot, expected=observed_review,
                )
                return None
            post_state = (
                str(post_merge.get("state") or "unknown")
                if isinstance(post_merge, dict)
                else "unknown"
            )
            reason = (
                str(post_merge.get("reason") or post_merge.get("state") or "unknown")
                if isinstance(post_merge, dict)
                else "unavailable"
            )
            _persist_epic_verification_blocker(
                epic_id,
                repo,
                "post_merge_ci_red"
                if post_state == "red"
                else "post_merge_ci_not_green",
                (
                    "Authorize a supported corrective scope on the current target."
                    if post_state == "red"
                    else "Checks passed, but the merge, target or check policy could not be verified. Refresh the review."
                    if post_state == "green"
                    else f"Waiting for required checks on the merged commit ({reason.replace('_', ' ')})."
                ),
                snapshot=snapshot,
                owner=f"epic:{epic_id}",
                prerequisite=(
                    "authorize_supported_corrective_scope_on_current_target"
                    if post_state == "red"
                    else "retry_exact_merge_ci_observation"
                ),
                expected=observed_review,
            )
            return None
        landed = subprocess.run(
            ["git", "merge-base", "--is-ancestor", merge_sha, workspace.revision],
            cwd=checkout,
            capture_output=True,
            text=True,
        )
        if landed.returncode != 0:
            return None
        accepted_parent = subprocess.run(
            ["git", "rev-parse", "--verify", f"{merge_sha}^1"],
            cwd=checkout,
            capture_output=True,
            text=True,
        )
        if accepted_parent.returncode != 0:
            return None
        source_revision = snapshot.get("source_revision")
        if not isinstance(source_revision, str) or len(source_revision) != 40:
            return None
        if not _epic_resolution_publication_matches(epic_id, review, source_revision, repo):
            return None
        from cascade.workspace.integration_worktree import merged_board_readonly

        def retired_children_current(*, synchronized: bool = False) -> bool:
            from cascade.board.store import list_board

            try:
                # After sync the merged projection can pair a parent on main
                # with a cancelled child still visible in the Epic checkout.
                # Verify the landed records together in their physical board.
                board = list_board(trunk) if synchronized else merged_board_readonly(trunk)
            except BoardError:
                return False
            parent = board.by_id.get(epic_id)
            if parent is None:
                return False
            if _retired_child_ids(parent, board) and _incomplete_child_feature_ids(
                epic_id, board, repo=repo, landed_root=trunk if synchronized else None,
            ) != set():
                return False
            for reviewed in (source_revision, merge_sha):
                if _incomplete_epic_review_children(
                    epic_id, board, repo=repo, checkout=checkout, revision=reviewed,
                    tracking_revision=observed_review.tracking_revision, retirements_only=True,
                ):
                    return False
            return True

        if not retired_children_current(synchronized=_completed_on_operator_trunk(epic_id, repo)):
            _persist_epic_verification_blocker(
                epic_id, repo, "child_closeout_evidence_unproved",
                "Reconcile cancelled child cleanup and disposition in the board and reviewed commits.",
                snapshot=snapshot, expected=observed_review,
            )
            return None
        try:
            board_fingerprint = workspace.verify_history(
                source_revision=source_revision,
                accepted_revision=accepted_parent.stdout.strip(),
            )
        except GitError:
            _persist_epic_verification_blocker(
                epic_id,
                repo,
                "physical_board_unavailable",
                "Repair and re-prove the current remote physical board.",
                snapshot=snapshot,
                owner="operator",
                prerequisite="repair_and_reprove_current_physical_board",
                expected=observed_review,
            )
            return None
        if observation is not None:
            # Delivery is the merged implementation review. A subsequent push
            # check and operator checkout maintenance have separate lifetimes.
            tracking = resolve_tracking_root(trunk)
            split = tracking != trunk and observed_review.tracking_revision is not None
            owner = tracking if split else checkout
            try:
                source = read_doc_in_worktree(
                    epic_id, owner, rev=observed_review.tracking_revision if split else source_revision,
                )
                landed = read_doc_in_worktree(epic_id, owner, rev="HEAD")
            except (NotFound, ValueError):
                return None
            if (source.meta.status != "completed" or landed.meta.status != "completed"
                    or landed.meta.path.parent.name != "3_completed"
                    or (landed.meta.title, landed.meta.children, landed.body)
                    != (source.meta.title, source.meta.children, source.body)):
                if landed.meta.status == "completed":
                    _persist_epic_verification_blocker(
                        epic_id, repo, "epic_document_mismatch",
                        "The landed Epic differs from the reviewed document.",
                        snapshot=snapshot, board_fingerprint=board_fingerprint, expected=observed_review,
                    )
                return None
            completed = replace(
                observed_review, stage="completed", landed_source_sha=source_revision,
                board_fingerprint=board_fingerprint, verified_closure=True, sync_receipt={},
            )
            if not persist_epic_review_snapshot(epic_id, completed, root=repo, expected=observed_review):
                return None
            return landed
        sync = synchronize_operator_trunk(root=trunk, target=target,
                                          expected_remote_sha=workspace.revision, accepted_sha=merge_sha,
                                          checkout_owner_id=epic_id)
        if (
            not sync.ok
            or sync.remote_sha != workspace.revision
            or not sync.board_fingerprint
        ):
            _persist_epic_verification_blocker(
                epic_id,
                repo,
                f"trunk_sync_{sync.reason or 'unavailable'}",
                sync.prerequisite or "Reconcile the operator trunk and retry.",
                snapshot=snapshot,
                board_fingerprint=board_fingerprint,
                sync=sync,
                owner=sync.owner,
                prerequisite=sync.prerequisite,
                expected=observed_review,
            )
            return None
        try:
            workspace.refresh_target()
        except GitError:
            _persist_epic_verification_blocker(
                epic_id,
                repo,
                "target_moved",
                "Observe and verify the new target generation.",
                snapshot=snapshot,
                owner="operator",
                prerequisite="observe_and_verify_new_target_generation",
                expected=observed_review,
            )
            return None
        entry = get_integration_worktree(trunk, "epic", epic_id)
        tracking = resolve_tracking_root(trunk)
        try:
            if tracking != trunk and observed_review.tracking_revision is not None:
                source_root = tracking
                source_doc = read_doc_in_worktree(epic_id, tracking, rev=observed_review.tracking_revision)
                remote_doc = read_doc_in_worktree(epic_id, tracking, rev="HEAD")
            else:
                # Read the exact reviewed commit even if the owning checkout
                # moved or retirement already removed it.
                source_root = checkout
                if entry is not None:
                    status = subprocess.run(
                        ["git", "status", "--porcelain", "--untracked-files=all"],
                        cwd=entry.path, capture_output=True, text=True,
                    )
                    if status.returncode or status.stdout.strip():
                        return None
                source_doc = read_doc_in_worktree(epic_id, checkout, rev=source_revision)
                remote_doc = read_doc_in_worktree(epic_id, checkout)
            source_path = source_doc.meta.path.relative_to(source_root).as_posix()
        except (NotFound, ValueError):
            return None
        try:
            current_board = workspace.verify_history(
                source_revision=source_revision, accepted_revision=accepted_parent.stdout.strip(),
            )
        except GitError:
            current_board = None
        changed = None
        if current_board != board_fingerprint:
            changed = "The completed board could not be verified again. Refresh the Epic and check its history."
        elif not _current_accepted_epic_review(observed_review, review, trunk):
            changed = "The merged review, target or required checks could not be confirmed again. Refresh the review."
        elif not retired_children_current(synchronized=True):
            changed = "Child delivery could not be verified after sync. Check the completed Features and Tasks."
        if changed:
            _persist_epic_verification_blocker(
                epic_id, repo, "acceptance_evidence_changed", changed,
                snapshot=snapshot, board_fingerprint=board_fingerprint, sync=sync,
                owner="operator", prerequisite="refresh_current_epic_acceptance",
                expected=observed_review,
            )
            return None
        final = inspect_operator_trunk(root=trunk, target=target, expected_remote_sha=workspace.revision, accepted_sha=merge_sha)
        if not final.ok or final.local_sha != workspace.revision or sync.inspection is None or final.generation != sync.inspection.generation:
            _persist_epic_verification_blocker(
                epic_id, repo, "trunk_sync_changed",
                final.prerequisite or "Preserve both heads and re-prove the checkout.",
                snapshot=snapshot, board_fingerprint=board_fingerprint,
                sync=replace(sync, ok=False, local_sha=final.local_sha, remote_sha=final.remote_sha,
                             sync_result="refused", inspection=final, reason=final.reason or "checkout_changed",
                             prerequisite=final.prerequisite or "recheck_current_trunk"),
                owner=final.owner, prerequisite=final.prerequisite or "recheck_current_trunk",
                expected=observed_review,
            )
            return None
        if remote_doc.meta.status == "completed":
            accepted = (
                remote_doc.meta.path.parent.name == "3_completed"
                and remote_doc.meta.title == source_doc.meta.title
                and remote_doc.meta.children == source_doc.meta.children
                and remote_doc.body == source_doc.body
            )
            if not accepted:
                _persist_epic_verification_blocker(
                    epic_id, repo, "epic_document_mismatch",
                    "The landed Epic document differs from the reviewed source; inspect the accepted merge.",
                    snapshot=snapshot, board_fingerprint=board_fingerprint,
                    sync=sync, owner="operator",
                    prerequisite="reconcile_landed_epic_document",
                    expected=observed_review,
                )
                return None
            if not _persist_verified_epic_closure(
                epic_id,
                repo,
                snapshot,
                board_fingerprint,
                sync,
                expected=observed_review,
            ):
                return None
            return remote_doc
        if (
            remote_doc.meta.status != "active"
            or remote_doc.meta.path.parent.name != "2_active"
        ):
            return None
        # An ancestry relation alone is insufficient: a merge can resolve the
        # activation pointer by keeping the trunk stub instead of the live spec.
        source_blob = subprocess.run(
            ["git", "rev-parse", f"{source_revision}:{source_path}"],
            cwd=checkout,
            capture_output=True,
            text=True,
        )
        target_blob = subprocess.run(
            ["git", "rev-parse", f"{workspace.revision}:{source_path}"],
            cwd=checkout,
            capture_output=True,
            text=True,
        )
        accepted = (
            source_blob.returncode == 0
            and target_blob.returncode == 0
            and source_blob.stdout.strip() == target_blob.stdout.strip()
        )
        if not accepted:
            return None
        if not _persist_verified_epic_closure(
            epic_id,
            repo,
            snapshot,
            board_fingerprint,
            sync,
            expected=observed_review,
        ):
            return None
        return remote_doc


def _current_accepted_epic_review(
    expected: EpicReviewSnapshot, review: MergeRequest, trunk: Path,
) -> bool:
    """Observe the same accepted merge and exact CI again after local effects."""
    from cascade.review import (
        _epic_merge_observation, epic_post_merge_ci_evidence_complete, merge_request_snapshot,
    )

    if not expected.observation_identity or not epic_post_merge_ci_evidence_complete(expected):
        return False
    try:
        current = merge_request_snapshot(trunk, review)
        return (
            current.get("state") == "merged"
            and current.get("merge_sha") == expected.accepted_merge_sha
            and current.get("post_merge_ci") == expected.post_merge_ci
            and current.get("url") == expected.review_url
            and current.get("source_branch") == expected.source_branch
            and current.get("target_branch") == expected.target_branch
            and _epic_merge_observation(expected, current).get("observation_identity")
            == expected.observation_identity
        )
    except (GitError, NotFound, OSError, ValueError):
        return False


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


def _persist_epic_verification_blocker(
    epic_id: WorkId,
    repo: Path,
    code: str,
    message: str,
    *,
    snapshot: dict[str, object] | None = None,
    board_fingerprint: str | None = None,
    sync=None,
    owner: str | None = None,
    prerequisite: str | None = None,
    expected: EpicReviewSnapshot | None = None,
) -> bool:
    """Persist independent failed dimensions without inventing closure."""

    current = epic_review_snapshot(epic_id, root=repo)
    if current is None:
        return False
    # A failed recheck cannot replace the accepted delivery under its old identity.
    if current.observation_identity and current.accepted_merge_sha:
        snapshot = None
    accepted = snapshot.get("accepted_merge_identity") if snapshot else None
    accepted = accepted if isinstance(accepted, dict) else {}
    post_merge = snapshot.get("post_merge_ci") if snapshot else None
    post_merge = (
        dict(post_merge)
        if isinstance(post_merge, dict)
        else dict(current.post_merge_ci)
    )
    return persist_epic_review_snapshot(
        epic_id,
        EpicReviewSnapshot(
            stage="blocked",
            review_url=current.review_url,
            source_branch=current.source_branch,
            target_branch=current.target_branch,
            forge_state="merged"
            if snapshot and snapshot.get("state") == "merged"
            else current.forge_state,
            blocker=EpicCloseBlocker(
                code=code,
                message=message,
                retryable=True,
                owner=owner,
                prerequisite=prerequisite,
            ),
            generation=current.generation,
            observation_identity=current.observation_identity,
            tracking_revision=current.tracking_revision,
            accepted_merge_sha=(
                str(accepted.get("merge_sha"))
                if accepted.get("merge_sha")
                else current.accepted_merge_sha
            ),
            observed_target_sha=(
                str(accepted.get("observed_target_head"))
                if accepted.get("observed_target_head")
                else current.observed_target_sha
            ),
            post_merge_ci=post_merge,
            board_fingerprint=board_fingerprint or current.board_fingerprint,
            sync_receipt=_sync_receipt(sync)
            if sync is not None
            else dict(current.sync_receipt),
        ),
        root=repo,
        expected=expected,
    )


def _persist_verified_epic_closure(
    epic_id: WorkId,
    repo: Path,
    snapshot: dict[str, object],
    board_fingerprint: str,
    sync,
    *,
    expected: EpicReviewSnapshot,
) -> bool:
    current = epic_review_snapshot(epic_id, root=repo)
    accepted = snapshot.get("accepted_merge_identity")
    post_merge = snapshot.get("post_merge_ci")
    if (
        current is None
        or not isinstance(accepted, dict)
        or not isinstance(post_merge, dict)
    ):
        return False
    persisted = persist_epic_review_snapshot(
        epic_id,
        EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url=current.review_url,
            source_branch=current.source_branch,
            target_branch=current.target_branch,
            forge_state="merged",
            generation=current.generation,
            observation_identity=current.observation_identity,
            tracking_revision=current.tracking_revision,
            accepted_merge_sha=str(accepted["merge_sha"]),
            observed_target_sha=str(accepted["observed_target_head"]),
            post_merge_ci=dict(post_merge),
            board_fingerprint=board_fingerprint,
            sync_receipt=_sync_receipt(sync),
            verified_closure=True,
        ),
        root=repo,
        expected=expected,
    )
    if persisted:
        from cascade.workspace.integration_worktree import locate_trunk
        from cascade.workspace.operator_checkout_decision import VERIFIED_CLOSEOUT, record_checkout_gate

        record_checkout_gate(locate_trunk(repo), epic_id, VERIFIED_CLOSEOUT,
                             getattr(sync, "recovery_ref", None), sync.remote_sha)
    return persisted


def _completed_epic_snapshot(current: EpicReviewSnapshot) -> EpicReviewSnapshot:
    """Advance only the already verified generation to terminal closeout."""

    return replace(current, stage="completed", forge_state="merged", blocker=None)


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


def _epic_finalization_blocker(
    epic_id: WorkId, repo: Path, review: EpicReviewSnapshot,
) -> EpicCompleteResult | None:
    """Recheck the same sync and physical board receipt without moving trunk."""

    from cascade.workspace.branch_synchronization import (
        OperatorTrunkSyncResult,
        inspect_operator_trunk,
    )
    from cascade.workspace.closeout import create_pinned_trunk_workspace
    from cascade.workspace.integration_worktree import locate_trunk
    from cascade.review import epic_review_forge

    trunk = locate_trunk(repo)
    receipt = review.sync_receipt
    previous = receipt.get("inspection")
    expected_generation = previous.get("generation") if isinstance(previous, dict) else None

    def observe():
        return inspect_operator_trunk(
            root=trunk, target=review.target_branch,
            expected_remote_sha=review.observed_target_sha,
            accepted_sha=review.accepted_merge_sha,
        )

    inspection = observe()
    reason = inspection.reason
    if reason is None and (
        inspection.local_sha != review.observed_target_sha
        or inspection.generation != expected_generation
    ):
        reason = "checkout_changed"
    if reason is None:
        try:
            with create_pinned_trunk_workspace(
                trunk, target=inspection.target, remote=inspection.remote,
            ) as workspace:
                if (
                    workspace.revision != review.observed_target_sha
                    or workspace.verify_history() != receipt.get("board_fingerprint")
                ):
                    reason = "board_proof_changed"
                elif not (forge := epic_review_forge(trunk)) or not _current_accepted_epic_review(
                    review, MergeRequest(
                        url=review.review_url or "", number=None, forge=forge,
                        source_branch=review.source_branch or "",
                        target_branch=review.target_branch or "", draft=False,
                    ), trunk,
                ):
                    reason = "acceptance_evidence_changed"
        except (GitError, OSError):
            reason = "board_proof_unavailable"
        latest = observe()
        if latest.generation != inspection.generation or not latest.ok:
            reason = latest.reason or "checkout_changed"
        inspection = latest
    if reason is None:
        return None
    prerequisite = inspection.prerequisite or (
        f"Preserve local {inspection.local_sha} and remote {inspection.remote_sha}; "
        "re-prove the current trunk and physical board before Epic finalization."
    )
    sync = OperatorTrunkSyncResult(
        False, inspection.target, inspection.local_sha, inspection.remote_sha,
        "refused", reason=reason, prerequisite=prerequisite, inspection=inspection,
    )
    _persist_epic_verification_blocker(
        epic_id, repo, f"trunk_finalization_{reason}", prerequisite,
        sync=sync, owner=inspection.owner, prerequisite=prerequisite, expected=review,
    )
    return EpicCompleteResult(
        ok=False, reason="verification_pending", close_stage="blocked",
        blocker=EpicCloseBlocker(
            f"trunk_finalization_{reason}", prerequisite, True,
            inspection.owner, prerequisite,
        ),
    )


def _finish_epic_retirement(
    epic_id: WorkId, repo: Path, review: EpicReviewSnapshot | None,
) -> EpicCompleteResult:
    if review and review.stage == "completed" and review.landed_source_sha and review.verified_closure:
        from cascade.workspace.branch_synchronization import synchronize_operator_trunk
        from cascade.workspace.integration_worktree import get_integration_worktree, locate_trunk

        _emit_epic_completed(epic_id, repo)
        # Preserve local edits. A safe fast-forward and checkout cleanup are
        # best effort and can be retried without reopening the delivery.
        trunk = locate_trunk(repo)
        if get_integration_worktree(trunk, "epic", epic_id):
            try:
                sync = synchronize_operator_trunk(
                    root=trunk, target=review.target_branch, expected_remote_sha=review.observed_target_sha,
                    accepted_sha=review.accepted_merge_sha,
                )
                updated = persist_epic_review_snapshot(
                    epic_id, replace(review, sync_receipt=_sync_receipt(sync)), root=repo, expected=review,
                )
                if updated and sync.ok:
                    _retire_epic_worktree(epic_id, repo)
            except (BoardError, OSError):
                _LOG.warning("Local checkout maintenance deferred for %s", epic_id, exc_info=True)
        return EpicCompleteResult(ok=True, close_stage="completed", forge_state="merged")
    retirement = _retire_epic_worktree(epic_id, repo)
    if retirement is not None:
        return retirement
    if review is not None:
        review = epic_review_snapshot(epic_id, root=repo)
        if review is None or not review.verified_closure:
            return EpicCompleteResult(ok=False, reason="verification_pending")
    if review is not None and review.stage != "completed":
        blocker = _epic_finalization_blocker(epic_id, repo, review)
        if blocker is not None:
            return blocker
        if not persist_epic_review_snapshot(
            epic_id, _completed_epic_snapshot(review), root=repo, expected=review,
        ):
            return EpicCompleteResult(ok=False, reason="verification_pending")
    _emit_epic_completed(epic_id, repo)
    return EpicCompleteResult(ok=True, close_stage="completed",
                              forge_state="merged" if review is not None else "unknown")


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
    tracking_revision: str | None = None, retirements_only: bool = False,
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
        if retirements_only:
            ids = {
                child_id for child_id in ids
                if board.by_id[child_id].status in {"cancelling", "cancelled"}
                or (child_id in physical.by_id and physical.by_id[child_id].status in {"cancelling", "cancelled"})
            } | {row.child_id for row in parent.cancellation_feedback}
            if copied_parent is not None:
                ids.update(row.child_id for row in copied_parent.cancellation_feedback)
            if not ids:
                return set()
        if copied_parent is None or copied_parent.tier != "epic":
            return ids
        extra = set() if retirements_only else set(copied_parent.children) - ids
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
