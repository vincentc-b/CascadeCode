"""Unified cancellation command for epics, features, and tasks."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from cascade.board.context import get_project_context, resolve_root
from cascade.board.errors import BoardError, SchemaError
from cascade.board.gitutil import has_git
from cascade.board.paths import column_dir
from cascade.board.store import list_board, save_doc
from cascade.board.types import WorkDoc, WorkId
from cascade.workspace.integration_worktree import locate_trunk


class CancellationError(BoardError):
    """A stable, user-facing cancellation validation or transition error."""

    code: str

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


class CancellationReasonRequired(CancellationError):
    def __init__(self) -> None:
        super().__init__("reason_required", "cancellation reason must not be blank")


class CancellationTransitionRejected(CancellationError):
    def __init__(self, work_id: WorkId, status: str) -> None:
        super().__init__("transition_rejected", f"cannot cancel {work_id} from status {status}")


@dataclass(frozen=True)
class CancellationResult:
    work_id: WorkId
    tier: str
    reason: str
    cancelled_at: datetime
    changed: bool
    complete: bool = True
    cleanup_step: str = "complete"
    cleanup_error: str | None = None
    feedback: dict | None = None


CancellationEffect = Callable[[CancellationResult, Path], None]


def cancel_work_item(
    work_id: WorkId,
    reason: str,
    *,
    root: Path | None = None,
    effect: CancellationEffect | None = None,
    discard_uncommitted: bool = False,
    supersession_id: str | None = None,
) -> CancellationResult:
    """Cancel under the same lifecycle lock used for direct-child admission."""
    from cascade.board.supersession import (
        read_canonical_lifecycle_doc,
        read_supersession_admission,
        require_unstarted_child,
    )
    from cascade.board.work_ids import tier_of_work_id
    from cascade.cancellation_feedback import (
        CancellationFeedbackError,
        project_cancellation_feedback,
        record_parent_cancellation_feedback,
    )
    from cascade.task.lifecycle_lock import task_lifecycle_lock
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    normalized_reason = reason.strip() if isinstance(reason, str) else ""
    if not normalized_reason:
        raise CancellationReasonRequired()

    project = get_project_context()
    requested = resolve_root(root)
    if project and locate_trunk(requested) not in {project.target.root, project.tracking.root}:
        raise CancellationError("cancellation_owner_unproved", "use the configured product or tracking checkout")
    repo = locate_trunk(project.target.root if project else requested)
    with task_lifecycle_lock(root=repo):
        try:
            tier = tier_of_work_id(work_id)
            admission = (
                read_supersession_admission(work_id, root=repo)
                if tier in {"feature", "task"} else None
            )
        except (OSError, ValueError, SchemaError) as exc:
            raise CancellationError("supersession_evidence_unavailable", str(exc)) from exc

        if admission is not None or supersession_id is not None:
            if (
                admission is None or admission.request_id != supersession_id
                or admission.reason != normalized_reason or discard_uncommitted
            ):
                raise CancellationError(
                    "supersession_admitted",
                    "resume cancellation through the exact admitted supersession",
                )
        try:
            owner, doc = read_canonical_lifecycle_doc(
                work_id, repo, tier=tier, parent=admission.parent_id if admission else None,
                cancellation_resume=True,
            )
        except (BoardError, OSError) as exc:
            raise CancellationError("cancellation_owner_unproved", str(exc)) from exc

        meta = doc.meta
        if admission and meta.status != "cancelled" and str(owner) != admission.owner_root:
            raise CancellationError("supersession_owner_changed", "reconcile the admitted child owner")
        if meta.status in {"cancelling", "cancelled"} and (
            meta.cancellation_request_id != supersession_id
            or (admission and meta.cancellation_reason != admission.reason)
        ):
            raise CancellationError("cancellation_identity_changed", "child checkpoint differs from admission")
        if meta.status == "cancelled":
            changed = False
        else:
            if meta.status not in {"backlog", "ready_to_plan", "active", "blocked", "cancelling"}:
                raise CancellationTransitionRejected(work_id, meta.status)
            if graph_turn_owner_is_live(work_id):
                raise CancellationError("cancellation_owner_live", "wait for the live owner before cancellation")
            if admission:
                if meta.status != "cancelling":
                    _, parent = read_canonical_lifecycle_doc(admission.parent_id, repo, tier=admission.parent_tier)
                    if doc.sha != admission.child_revision or parent.sha != admission.parent_revision:
                        raise CancellationError("supersession_revision_changed", "admitted documents changed")
                require_unstarted_child(doc, owner, repo)
            doc, result = _cancel_owned_doc(
                doc, repo, owner, normalized_reason, supersession_id, discard_uncommitted,
            )
            if not result.complete:
                return replace(result, feedback={
                    "status": "cleanup_pending", "owner": meta.parent,
                    "reason": result.reason, "request_id": supersession_id,
                    "cleanup_step": result.cleanup_step, "prerequisite": result.cleanup_error,
                })
            changed = result.changed

        result = _existing_result(doc, changed=changed)
        try:
            feedback = record_parent_cancellation_feedback(doc, root=repo)
        except CancellationFeedbackError as exc:
            return replace(result, feedback={
                "status": exc.code,
                "owner": doc.meta.parent,
                "reason": result.reason,
                "request_id": supersession_id,
                "cleanup_step": result.cleanup_step,
                "prerequisite": str(exc),
            })
        if feedback is not None:
            result = replace(result, feedback=project_cancellation_feedback(doc.meta, root=repo))
    if effect is not None and result.changed:
        effect(result, repo)
    return result


def _cancel_owned_doc(
    doc: WorkDoc, repo: Path, owner: Path, reason: str,
    request_id: str | None, discard_uncommitted: bool,
) -> tuple[WorkDoc, CancellationResult]:
    from cascade.board.supersession import read_canonical_lifecycle_doc

    meta = doc.meta
    retrying = meta.status == "cancelling"
    if retrying:
        if meta.cancellation_reason is None or meta.cancelled_at is None:
            raise CancellationError("invalid_cancelling_record", "child is missing cancellation metadata")
    else:
        meta.status = "cancelling"
        meta.cancellation_reason = reason
        meta.cancelled_at = datetime.now(timezone.utc)
        meta.cancellation_request_id = request_id
    identity = (meta.parent, meta.cancellation_reason, meta.cancelled_at, request_id)
    previous_path = meta.path
    meta.cancellation_step = "owned_artifact_teardown"
    meta.cancellation_error = None
    if meta.path.parent.name == "1_backlog":
        meta.path = owner / column_dir(meta.tier, "active") / previous_path.name
    save_doc(doc, previous_path=previous_path, root=owner)
    _stage_cancellation_record(doc, repo, owner)

    teardown = _teardown_owned_artifacts(doc, repo, discard_uncommitted=discard_uncommitted)
    owner, doc = read_canonical_lifecycle_doc(
        meta.id, repo, tier=meta.tier, parent=meta.parent, cancellation_resume=True,
    )
    meta = doc.meta
    if (meta.parent, meta.cancellation_reason, meta.cancelled_at, meta.cancellation_request_id) != identity:
        raise CancellationError("cancellation_identity_changed", "surviving child checkpoint differs")
    previous_path = meta.path
    meta.cancellation_step = teardown.step
    if teardown.complete:
        meta.status = "cancelled"
        meta.path = owner / column_dir(meta.tier, "completed") / previous_path.name
    else:
        meta.cancellation_error = teardown.detail or "cleanup did not complete"
    save_doc(doc, previous_path=previous_path, root=owner)
    return doc, CancellationResult(
        work_id=meta.id,
        tier=meta.tier,
        reason=meta.cancellation_reason,
        cancelled_at=meta.cancelled_at,
        changed=not retrying,
        complete=teardown.complete,
        cleanup_step=teardown.step,
        cleanup_error=meta.cancellation_error,
    )


def _stage_cancellation_record(doc: WorkDoc, repo: Path, owner_root: Path) -> None:
    """Persist lifecycle state outside an integration checkout before deleting it."""

    if not has_git(repo):
        return
    from cascade.board.supersession import read_canonical_lifecycle_doc
    from cascade.workspace.integration_worktree import get_integration_worktree

    trunk = locate_trunk(repo)
    owned = get_integration_worktree(trunk, doc.meta.tier, doc.meta.id)
    if owned is None or owned.path.resolve() != owner_root.resolve():
        return
    if doc.meta.tier == "epic" or doc.meta.parent is None:
        target = trunk
    else:
        parent_kind = "epic" if doc.meta.tier == "feature" else "feature"
        target, _ = read_canonical_lifecycle_doc(doc.meta.parent, repo, tier=parent_kind)

    # Refuse to remove a parent while any descendant still has a registered
    # checkout. Preserve descendants from the owned document tree on transfer.
    from cascade.board.gitutil import _run, head_sha
    from cascade.board.paths import column_for_status
    from cascade.board.store import read_doc_in_worktree
    from cascade.workspace.integration_worktree import load_registry_readonly

    source_board = list_board(owner_root)
    target_board = list_board(target)
    members = {doc.meta.id}
    descendants = []
    for tier in ("feature", "task"):
        for candidate in source_board.by_id.values():
            if candidate.tier == tier and candidate.parent in members:
                descendants.append(candidate)
                members.add(candidate.id)
    if any(entry.work_id in members - {doc.meta.id} for entry in load_registry_readonly(trunk)):
        raise CancellationError(
            "cancellation_descendants_pending",
            "reconcile registered descendant checkouts before removing the parent checkout",
        )

    source_revision = head_sha(owner_root)
    transfers = []
    for source in [doc, *(read_doc_in_worktree(meta.id, owner_root) for meta in descendants)]:
        if source is not doc and _run(
            ["--no-optional-locks", "status", "--porcelain", "--", str(source.meta.path)],
            owner_root,
        ).stdout:
            raise CancellationError("cancellation_staging_conflict", "descendant document is dirty")
        staged = deepcopy(source)
        meta = staged.meta
        if source is doc:
            meta.cancellation_source_revision = source_revision
        existing = target_board.by_id.get(meta.id)
        previous = existing.path if existing is not None else None
        filename = previous.name if previous is not None else meta.path.name
        column = column_for_status(meta.status)
        meta.path = target / column_dir(meta.tier, column) / filename
        staged.sha = None
        if previous is not None:
            if _run(["--no-optional-locks", "status", "--porcelain", "--", str(previous)], target).stdout:
                raise CancellationError("cancellation_staging_conflict", "surviving document is dirty")
            original = read_doc_in_worktree(meta.id, target)
            if original.meta == meta and original.body == source.body:
                continue
            if existing.status == meta.status and existing.cancellation_step == meta.cancellation_step:
                comparable = deepcopy(meta)
                comparable.updated = existing.updated
                if original.meta == comparable and original.body == source.body:
                    continue
            if source is not doc or (
                existing.status not in {"backlog", "ready_to_plan", "active", "blocked"}
                and not (
                    existing.status == "cancelling"
                    and existing.cancellation_reason == meta.cancellation_reason
                    and existing.cancelled_at == meta.cancelled_at
                    and existing.cancellation_request_id == meta.cancellation_request_id
                    and original.body == source.body
                )
            ):
                raise CancellationError("cancellation_staging_conflict", "surviving checkout has conflicting history")
        transfers.append((staged, previous or meta.path))
    # Retain the exact original branch tip before removing the named checkout.
    # This is provenance for the transferred documents and grants no delivery credit.
    _run(["update-ref", f"refs/cascade/cancellation/{doc.meta.id}/{source_revision}", source_revision], trunk)
    for staged, previous in transfers:
        save_doc(staged, previous_path=previous, root=target)


def _teardown_owned_artifacts(
    doc: WorkDoc, repo: Path, *, discard_uncommitted: bool = False
):
    if not has_git(repo):
        from cascade.workspace.integration_worktree import CancellationTeardownResult

        return CancellationTeardownResult(True, "complete")
    from cascade.workspace.integration_worktree import cancel_integration_worktree

    return cancel_integration_worktree(
        doc.meta.tier,
        doc.meta.id,
        trunk=repo,
        discard_uncommitted=discard_uncommitted,
    )


def _existing_result(doc: WorkDoc, *, changed: bool) -> CancellationResult:
    if doc.meta.cancellation_reason is None or doc.meta.cancelled_at is None:
        raise CancellationError(
            "invalid_cancelled_record",
            f"cancelled work item {doc.meta.id} is missing cancellation metadata",
        )
    return CancellationResult(
        work_id=doc.meta.id,
        tier=doc.meta.tier,
        reason=doc.meta.cancellation_reason,
        cancelled_at=doc.meta.cancelled_at,
        changed=changed,
    )


__all__ = [
    "CancellationError",
    "CancellationReasonRequired",
    "CancellationResult",
    "CancellationTransitionRejected",
    "cancel_work_item",
]
