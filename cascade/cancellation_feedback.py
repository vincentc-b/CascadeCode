"""Canonical feedback and operator disposition for a cancelled direct child."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from cascade.board.context import get_project_context, resolve_root
from cascade.board.errors import BoardError, SchemaError
from cascade.board.gitutil import _run, has_git, read_blob
from cascade.board.paths import column_dir, column_for_status
from cascade.board.parse import parse_text
from cascade.board.store import list_board, read_doc_in_worktree, save_doc
from cascade.board.supersession import (
    SupersessionAdmission,
    read_canonical_lifecycle_doc,
    read_supersession_admission,
    require_supersession_replacement,
    supersession_admission_exists,
)
from cascade.board.types import BoardIndex, CancellationDisposition, CancellationFeedback, WorkDoc, WorkMeta
from cascade.board.work_ids import tier_of_work_id
from cascade.task.lifecycle_lock import lifecycle_root, task_lifecycle_lock
from cascade.workspace.integration_worktree import (
    automated_product_checkout, integration_branch, integration_worktree_path,
    load_registry_readonly, locate_trunk,
)

CANCELLATION_DISPOSITIONS: tuple[CancellationDisposition, ...] = (
    "continue_reduced_scope",
    "replace_replan",
    "cancel_parent",
)
CANCELLATION_DECISION = "cancellation_disposition"
_PARENT_TIERS = {"task": "feature", "feature": "epic"}
_CHOICES = {
    "continue_reduced_scope": ("Continue with reduced scope", "Retire this child obligation."),
    "replace_replan": ("Replace and replan", "Keep general dispatch and closeout held until replacement acceptance."),
    "cancel_parent": ("Cancel the parent", "Resume the parent's own cancellation and retain the closeout hold."),
}


class CancellationFeedbackError(BoardError):
    """A typed hold at the feedback or disposition boundary."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def _matches(parent: WorkMeta, child_id: str) -> CancellationFeedback | None:
    matches = [item for item in parent.cancellation_feedback if item.child_id == child_id]
    if len(matches) > 1:
        raise CancellationFeedbackError("feedback_conflict", "duplicate cancellation feedback")
    return matches[0] if matches else None


def _cleanup_identity(child: WorkMeta) -> tuple:
    return (
        child.id, child.tier, child.parent, child.cancellation_reason,
        child.cancelled_at, child.cancellation_step, child.cancellation_request_id,
    )


def _feedback_identity(feedback: CancellationFeedback) -> tuple:
    return (
        feedback.child_id, feedback.child_tier, feedback.parent_id, feedback.reason,
        feedback.cancelled_at, feedback.cleanup_step, feedback.request_id,
    )


def _product_root(root: Path) -> Path:
    project = get_project_context()
    return locate_trunk(project.target.root if project else root)


def _publication_ref(admission: SupersessionAdmission) -> str:
    return f"refs/cascade/cancellation-publication/{admission.child_id}/{admission.request_id}"


def _retained_publication_tip(
    admission: SupersessionAdmission, parent: WorkDoc, child: WorkDoc, owner: Path,
) -> str | None:
    revision = _run(
        ["rev-parse", "--verify", "--quiet", _publication_ref(admission)], owner, check=False,
    ).stdout.strip()
    if not revision or _run(
        ["merge-base", "--is-ancestor", admission.parent_revision, revision], owner, check=False,
    ).returncode:
        return None
    original_parent = read_doc_in_worktree(parent.meta.id, owner, rev=revision)
    original_child = read_doc_in_worktree(child.meta.id, owner, rev=revision)
    previous = _matches(original_parent.meta, child.meta.id)
    current = _matches(parent.meta, child.meta.id)
    if (
        original_child.meta.status == "cancelled"
        and original_child.meta.cancellation_error is None
        and _cleanup_identity(original_child.meta) == _cleanup_identity(child.meta)
        and previous is not None and current is not None
        and replace(previous, accepted_delivery=current.accepted_delivery) == current
    ):
        return revision
    return None


def retain_publication_cancellations(parent: WorkDoc, owner: Path, revision: str, *, root: Path) -> None:
    """Keep exact cancellation provenance before Feature publication folds commits."""
    for feedback in parent.meta.cancellation_feedback:
        if not feedback.request_id:
            continue
        admission = read_supersession_admission(feedback.child_id, root=root)
        if admission is None or admission.request_id != feedback.request_id:
            raise CancellationFeedbackError("feedback_evidence_unproved", "missing publication admission")
        child = read_doc_in_worktree(feedback.child_id, owner)
        if _retained_publication_tip(admission, parent, child, owner) is not None:
            continue
        if _run(
            ["merge-base", "--is-ancestor", admission.parent_revision, revision], owner, check=False,
        ).returncode:
            raise CancellationFeedbackError("feedback_evidence_unproved", "publication lost the admitted plan")
        _run(["update-ref", _publication_ref(admission), revision, ""], owner)


def _admitted_plan_is_retained(
    admission: SupersessionAdmission, parent: WorkDoc, child: WorkDoc, owner: Path,
) -> bool:
    if not _run(
        ["merge-base", "--is-ancestor", admission.parent_revision, "HEAD"],
        owner, check=False,
    ).returncode:
        return True
    if _retained_publication_tip(admission, parent, child, owner) is not None:
        return True
    source = parent.meta.cancellation_source_revision
    if (
        parent.meta.status not in {"cancelling", "cancelled"}
        or not source or not re.fullmatch(r"[0-9a-f]{40,64}", source)
    ):
        return False
    retained = f"refs/cascade/cancellation/{parent.meta.id}/{source}"
    actual = _run(["rev-parse", "--verify", "--quiet", retained], owner, check=False).stdout.strip()
    if actual != source or _run(
        ["merge-base", "--is-ancestor", admission.parent_revision, source],
        owner, check=False,
    ).returncode:
        return False
    original_parent = read_doc_in_worktree(parent.meta.id, owner, rev=source)
    original_child = read_doc_in_worktree(child.meta.id, owner, rev=source)
    return (
        original_parent.body == parent.body
        and original_parent.meta.cancellation_feedback == parent.meta.cancellation_feedback
        and original_parent.meta.cancelled_at == parent.meta.cancelled_at
        and original_parent.meta.cancellation_reason == parent.meta.cancellation_reason
        and original_child.meta.status == "cancelled"
        and _cleanup_identity(original_child.meta) == _cleanup_identity(child.meta)
    )


def _canonical_evidence(
    parent_id: str | None, child_id: str, root: Path, *, readonly: bool = False,
) -> tuple[Path, WorkDoc, WorkDoc, SupersessionAdmission | None]:
    try:
        if parent_id is None:
            raise SchemaError("cancelled child has no direct parent")
        tier = tier_of_work_id(child_id)
        parent_tier = _PARENT_TIERS[tier]
        owner, parent = read_canonical_lifecycle_doc(parent_id, root, tier=parent_tier, readonly=readonly)
        child_owner, child = read_canonical_lifecycle_doc(
            child_id, root, tier=tier, parent=parent_id, readonly=readonly,
        )
        if (
            child.meta.parent != parent_id or child_owner != owner
            or child.meta.status != "cancelled" or child.meta.cancellation_step != "complete"
            or child.meta.cancellation_error is not None or not child.meta.cancellation_reason
            or child.meta.cancelled_at is None
        ):
            raise SchemaError("prove the direct child and completed cleanup in the surviving owner")
        product = _product_root(root)
        if has_git(product) and (
            any(entry.work_id == child_id for entry in load_registry_readonly(product, strict=True))
            or integration_worktree_path(tier, child_id, trunk=product).exists()
            or _run(
                ["rev-parse", "--verify", "--quiet", f"refs/heads/{integration_branch(tier, child_id)}"],
                product, check=False,
            ).returncode != 1
        ):
            raise SchemaError("child cleanup has an outstanding checkout, registration or ref")
        admission = read_supersession_admission(child_id, root=root)
        if admission is not None:
            if (
                (admission.parent_id, admission.parent_tier, admission.child_tier, admission.reason)
                != (parent_id, parent_tier, tier, child.meta.cancellation_reason)
                or child.meta.cancellation_request_id != admission.request_id
                or not _admitted_plan_is_retained(admission, parent, child, owner)
            ):
                raise SchemaError("canonical cleanup does not match the admitted plan and request")
        elif child.meta.cancellation_request_id is not None:
            raise SchemaError("the child checkpoint requires a matching supersession admission")
        return owner, parent, child, admission
    except (BoardError, OSError, ValueError, KeyError) as exc:
        raise CancellationFeedbackError("feedback_evidence_unproved", str(exc)) from exc


def _matching_feedback(feedback: CancellationFeedback, expected: CancellationFeedback) -> CancellationFeedback:
    # Legacy records can attest reason and time. Cleanup and admission must be
    # proven separately from committed child evidence before filling omissions.
    fields = ("cleanup_step", "request_id", "plan_revision", "replacement_id", "replacement_revision")
    for field in fields:
        if getattr(feedback, field) not in {None, getattr(expected, field)}:
            raise CancellationFeedbackError("feedback_conflict", f"feedback has conflicting {field}")
    joined = replace(feedback, **{field: getattr(expected, field) for field in fields})
    if _feedback_identity(joined) != _feedback_identity(expected):
        raise CancellationFeedbackError("feedback_conflict", "feedback differs from canonical cleanup")
    return joined


def _retained_feedback(
    owner: Path, root: Path, child: WorkDoc, expected: CancellationFeedback,
) -> CancellationFeedback | None:
    if not has_git(root):
        return None
    from cascade.board.context import resolve_tracking_root

    roots = {
        lifecycle_root(root),
        *(resolve_tracking_root(entry.path) for entry in load_registry_readonly(_product_root(root), strict=True)),
    }
    candidates = []
    for checkout in sorted(roots - {owner}):
        board = list_board(checkout)
        meta = board.by_id.get(expected.parent_id)
        if meta is None:
            continue
        feedback = _matches(meta, child.meta.id)
        if feedback is None:
            continue
        source = meta.path
        if not source.is_relative_to(checkout) or source.resolve() != source:
            raise CancellationFeedbackError("feedback_copy_unproved", "retained feedback path is unproved")
        target = board.by_id.get(child.meta.id)
        if (
            target is None or target.status != "cancelled" or target.cancellation_error is not None
            or _cleanup_identity(target) != _cleanup_identity(child.meta)
        ):
            raise CancellationFeedbackError("feedback_copy_unproved", "retained copy lacks matching cleanup")
        for path in (source, target.path):
            if path.resolve() != path or _run(
                ["--no-optional-locks", "status", "--porcelain", "--", str(path)], checkout,
            ).stdout:
                raise CancellationFeedbackError("feedback_copy_unproved", "retained evidence is uncommitted")
        revision = _run(["rev-parse", "HEAD"], checkout).stdout.strip()
        pinned = parse_text(read_blob(checkout, revision, source.relative_to(checkout).as_posix()), source)
        pinned_child = parse_text(
            read_blob(checkout, revision, target.path.relative_to(checkout).as_posix()), target.path,
        )
        if (
            _matches(pinned.meta, child.meta.id) != feedback
            or pinned_child.meta.status != "cancelled" or pinned_child.meta.cancellation_error is not None
            or _cleanup_identity(pinned_child.meta) != _cleanup_identity(child.meta)
        ):
            raise CancellationFeedbackError("feedback_copy_unproved", "retained feedback differs from Git")
        candidates.append(replace(
            _matching_feedback(feedback, expected),
            source_revision=revision,
            source_path=str(source),
        ))
    if len(candidates) > 1:
        raise CancellationFeedbackError("feedback_copy_ambiguous", "multiple retained copies claim feedback")
    return candidates[0] if candidates else None


def _check_retained_feedback(current: CancellationFeedback, retained: CancellationFeedback | None) -> None:
    if retained is None:
        return
    comparable = replace(
        retained, source_revision=current.source_revision, source_path=current.source_path,
        accepted_delivery=current.accepted_delivery if retained.accepted_delivery is None else retained.accepted_delivery,
    )
    if current == comparable:
        return
    if current.decision_ref and replace(
        current, disposition=None, resolved_at=None, decision_ref=None,
    ) == comparable:
        return
    raise CancellationFeedbackError("feedback_conflict", "retained feedback diverges")


def _write_feedback(
    parent: WorkDoc, previous: CancellationFeedback | None, feedback: CancellationFeedback,
    *, owner: Path, root: Path,
) -> None:
    live, current, child, _ = _canonical_evidence(parent.meta.id, feedback.child_id, root)
    if (
        live != owner or current.sha != parent.sha or current.meta.path != parent.meta.path
        or _cleanup_identity(child.meta) != _feedback_identity(feedback)
        or _matches(current.meta, feedback.child_id) != previous
        or current.meta.status in {"cancelling", "cancelled", "completed"}
        or (automated_product_checkout(live) and current.meta.status != "backlog")
    ):
        raise CancellationFeedbackError("feedback_owner_changed", "reconcile the registered surviving parent")
    if previous is None:
        parent.meta.cancellation_feedback.append(feedback)
    else:
        index = parent.meta.cancellation_feedback.index(previous)
        parent.meta.cancellation_feedback[index] = feedback
    save_doc(parent, previous_path=parent.meta.path, root=owner)


def record_parent_cancellation_feedback(child: WorkDoc, *, root: Path) -> CancellationFeedback | None:
    """Join canonical cleanup to one parent entry and publish its operator decision."""
    if child.meta.tier == "epic":
        return None
    with task_lifecycle_lock(root=root):
        try:
            owner, parent, current, admission = _canonical_evidence(child.meta.parent, child.meta.id, root)
            if (
                child.meta.status != "cancelled" or child.meta.cancellation_error is not None
                or _cleanup_identity(child.meta) != _cleanup_identity(current.meta)
            ):
                raise CancellationFeedbackError("feedback_conflict", "caller holds stale child cleanup")
            expected = CancellationFeedback(
                child_id=current.meta.id, child_tier=current.meta.tier, parent_id=parent.meta.id,
                reason=current.meta.cancellation_reason, cancelled_at=current.meta.cancelled_at,
                cleanup_step=current.meta.cancellation_step,
                request_id=current.meta.cancellation_request_id,
                plan_revision=admission.parent_revision if admission else None,
                replacement_id=admission.replacement_id if admission else None,
                replacement_revision=admission.replacement_revision if admission else None,
            )
            existing = _matches(parent.meta, current.meta.id)
            retained = _retained_feedback(owner, root, current, expected)
            if existing is not None:
                feedback = _matching_feedback(existing, expected)
                _check_retained_feedback(feedback, retained)
                if retained is not None and feedback.disposition is None and not feedback.source_revision:
                    feedback = replace(
                        feedback, source_revision=retained.source_revision, source_path=retained.source_path,
                    )
            else:
                feedback = retained or expected
            if feedback.disposition == "replace_replan" and feedback.replacement_id:
                _, replacement = read_canonical_lifecycle_doc(
                    feedback.replacement_id, root, tier=current.meta.tier, parent=parent.meta.id,
                )
                if accepted := _accepted_replacement(root, owner, parent, current, admission, replacement):
                    if feedback.accepted_delivery not in {None, accepted}:
                        raise CancellationFeedbackError("feedback_conflict", "accepted replacement evidence changed")
                    feedback = replace(feedback, accepted_delivery=accepted)
            if feedback != existing:
                _write_feedback(parent, existing, feedback, owner=owner, root=root)
            if feedback.disposition is None:
                if parent.meta.status in {"cancelling", "cancelled", "completed"}:
                    raise CancellationFeedbackError(
                        "feedback_owner_retired", "the surviving parent cannot accept an operator decision",
                    )
                _publish_disposition(owner, parent, feedback, root)
            return feedback
        except CancellationFeedbackError:
            raise
        except (BoardError, OSError, ValueError, TypeError) as exc:
            raise CancellationFeedbackError("feedback_evidence_unproved", str(exc)) from exc


def _disposition_binding(owner: Path, parent: WorkDoc, feedback: CancellationFeedback) -> dict:
    return {
        "parent": parent.meta.id, "child": feedback.child_id, "owner_path": str(owner),
        "plan": _digest(parent.body), "cleanup": _digest(_feedback_identity(feedback)),
        "plan_revision": feedback.plan_revision, "source_revision": feedback.source_revision,
        "source_path": feedback.source_path,
        "replacement_id": feedback.replacement_id,
        "replacement_revision": feedback.replacement_revision,
    }


def _publish_disposition(owner: Path, parent: WorkDoc, feedback: CancellationFeedback, root: Path) -> None:
    from cascade.task.action_recovery import create_or_load_action
    from cascade.task.operator_decisions import decision_generation, record_operator_request

    binding = _disposition_binding(owner, parent, feedback)
    evidence_ref = "cancellation:" + _digest(binding)
    action = create_or_load_action(
        evidence_ref, CANCELLATION_DECISION, root=root, attempt_bound=1,
        recovery_state="awaiting_owner_decision",
        owning_team={"kind": parent.meta.tier + "_team", "work_id": parent.meta.id},
        evidence=binding,
    )
    result = record_operator_request(
        evidence_ref, owner_id=parent.meta.id, root=root,
        role="epic_manager" if parent.meta.tier == "epic" else "feature_lead",
        generation=decision_generation(action),
        presentation={
            "objective": "Resolve the cancelled direct child obligation.",
            "affected_ids": [parent.meta.id, feedback.child_id],
            "evidence_ref": evidence_ref,
            "decision": "Choose the parent disposition for the displayed cleanup.",
            "choices": [
                {"id": key, "label": label, "consequence": consequence}
                for key, (label, consequence) in _CHOICES.items()
            ],
            "text_limit": 0,
            "cancellation_evidence": cancellation_feedback_view(feedback, owner=owner),
        },
    )
    if not result.get("request"):
        raise CancellationFeedbackError("feedback_decision_unavailable", "retry publication of the matching operator decision")


def verify_cancellation_decision(
    request: dict, *, root: Path, readonly: bool = False,
) -> None:
    """Fence a displayed decision against current canonical evidence before answer."""
    parent_id, child_id = request["affected_ids"]
    owner, parent, child, admission = _canonical_evidence(parent_id, child_id, root, readonly=readonly)
    feedback = _matches(parent.meta, child.meta.id)
    if (
        feedback is None or _feedback_identity(feedback) != _cleanup_identity(child.meta)
        or feedback.plan_revision != (admission.parent_revision if admission else None)
        or feedback.replacement_id != (admission.replacement_id if admission else None)
        or feedback.replacement_revision != (admission.replacement_revision if admission else None)
        or (feedback.disposition is None and (
            parent.meta.status in {"cancelling", "cancelled", "completed"}
            or request["evidence_ref"] != "cancellation:" + _digest(_disposition_binding(owner, parent, feedback))
        ))
        or request["action_id"] != request["evidence_ref"]
        or not _request_matches_feedback(request, feedback)
        or (feedback.disposition is not None and feedback.decision_ref != request["request_id"])
    ):
        raise CancellationFeedbackError("feedback_decision_stale", "displayed cancellation evidence changed")
    _check_retained_feedback(feedback, _retained_feedback(owner, root, child, feedback))


def choose_cancellation_disposition(
    parent_id: str,
    child_id: str,
    disposition: CancellationDisposition,
    *,
    action_id: str,
    request_id: str,
    root: Path | None = None,
) -> CancellationFeedback:
    """Apply the exact saved operator answer to the current surviving owner."""
    from cascade.task.action_recovery import load_action
    from cascade.task.operator_decisions import current_request

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        action = load_action(action_id, root=repo) or {}
        row = action.get("operator_requests", {}).get(request_id)
        if (
            action.get("action_kind") != CANCELLATION_DECISION or not row
            or not current_request(action, row)
            or (row.get("answer") or {}).get("choice_id") != disposition
            or not row["answer"].get("principal")
            or row["request"]["affected_ids"] != [parent_id, child_id]
            or disposition not in CANCELLATION_DISPOSITIONS
        ):
            raise CancellationFeedbackError("feedback_decision_required", "provide the exact authenticated answer")
        verify_cancellation_decision(row["request"], root=repo)
        owner, parent, _, _ = _canonical_evidence(parent_id, child_id, repo)
        feedback = _matches(parent.meta, child_id)
        if feedback.disposition is None:
            selected = replace(
                feedback, disposition=disposition, decision_ref=request_id,
                resolved_at=datetime.fromisoformat(row["answered_at"]),
            )
            parent.body = _record_disposition_decision(parent, child_id=child_id, disposition=disposition)
            _write_feedback(parent, feedback, selected, owner=owner, root=repo)
        elif feedback.disposition != disposition:
            raise CancellationFeedbackError("feedback_conflict", "cancellation feedback is already resolved")
        else:
            selected = feedback
        if disposition == "cancel_parent":
            from cascade.cancellation import cancel_work_item

            result = cancel_work_item(
                parent_id, f"user chose cancel parent after cancellation of {child_id}", root=repo,
            )
            if not result.complete or (result.feedback and result.feedback["status"] != "recorded"):
                raise CancellationFeedbackError(
                    "parent_cancellation_pending", "resume the parent's canonical cancellation",
                )
        return selected


def cancellation_feedback_view(feedback: CancellationFeedback, *, owner: Path | None = None) -> dict:
    return {
        "status": "recorded",
        "owner": feedback.parent_id,
        "owner_path": str(owner) if owner is not None else None,
        "child_id": feedback.child_id,
        "reason": feedback.reason,
        "cancelled_at": feedback.cancelled_at.isoformat(),
        "cleanup_step": feedback.cleanup_step,
        "request_id": feedback.request_id,
        "plan_revision": feedback.plan_revision,
        "disposition": feedback.disposition,
        "replacement_id": feedback.replacement_id,
        "replacement_revision": feedback.replacement_revision,
        "accepted_delivery": feedback.accepted_delivery,
        "prerequisite": {
            None: "operator_disposition_required",
            "replace_replan": "accepted_replacement_required",
            "cancel_parent": "parent_cancellation_verification_required",
        }.get(feedback.disposition),
    }


def pending_cancellation_feedback(meta: WorkMeta) -> list[CancellationFeedback]:
    return [item for item in meta.cancellation_feedback if item.disposition is None]


def review_replacement(child: WorkMeta, parent: WorkMeta | None = None) -> str | None:
    """A Feature changed implementers while retaining the original obligation."""
    request = child.cancellation_request_id or ""
    if child.tier == "task" and child.status == "cancelled" and request.startswith("task-review:"):
        successor = request.removeprefix("task-review:")
        if not successor or successor == child.id or child.cancellation_step != "complete":
            return None
        if parent and (child.parent != parent.id or successor not in parent.children):
            return None
        return successor
    return None


def cancellation_dispatch_gated(
    meta: WorkMeta, *, board: BoardIndex | None = None, root: Path | None = None,
    dispatch_id: str | None = None,
) -> bool:
    """Hold on missing feedback and permit only an exact scoped replacement."""
    if board is None or root is None:
        return any(item.disposition != "continue_reduced_scope" for item in meta.cancellation_feedback)
    children = {
        item.id for item in board.by_id.values()
        if item.parent == meta.id and (
            item.status in {"cancelling", "cancelled"}
            or supersession_admission_exists(item.id, root=root)
        )
    } | {item.child_id for item in meta.cancellation_feedback} | {
        child_id for child_id in meta.children
        if supersession_admission_exists(child_id, root=root)
    }
    for child_id in children:
        child_meta = board.by_id.get(child_id)
        if child_meta and review_replacement(child_meta, meta):
            continue
        try:
            owner, parent, child, admission = _canonical_evidence(meta.id, child_id, root, readonly=True)
            feedback = _resolved_feedback(owner, parent, child, admission, root)
            if feedback is None:
                return True
            if feedback.disposition == "replace_replan":
                if admission is None or not admission.replacement_id:
                    return True
                replacement = _replacement_for_disposition(owner, parent, child, admission, root)
                if dispatch_id == admission.replacement_id and replacement.meta.status in {
                    "backlog", "ready_to_plan", "active", "blocked"
                }:
                    if replacement.meta.status in {"backlog", "ready_to_plan"}:
                        pinned = read_doc_in_worktree(
                            replacement.meta.id, owner, rev=admission.replacement_revision,
                        )
                        if (
                            pinned.body != replacement.body
                            or pinned.meta.depends_on != replacement.meta.depends_on
                            or pinned.meta.parent != parent.meta.id
                        ):
                            return True
                    continue
                accepted = _accepted_replacement(root, owner, parent, child, admission, replacement)
                if not accepted or feedback.accepted_delivery not in {None, accepted}:
                    return True
        except (BoardError, OSError, ValueError):
            return True
    return False


def _resolved_feedback(
    owner: Path, parent: WorkDoc, child: WorkDoc,
    admission: SupersessionAdmission | None, root: Path,
) -> CancellationFeedback | None:
    feedback = _matches(parent.meta, child.meta.id)
    if (
        feedback is None or _feedback_identity(feedback) != _cleanup_identity(child.meta)
        or feedback.plan_revision != (admission.parent_revision if admission else None)
        or feedback.replacement_id != (admission.replacement_id if admission else None)
        or feedback.replacement_revision != (admission.replacement_revision if admission else None)
        or feedback.disposition not in {"continue_reduced_scope", "replace_replan"}
        or not _saved_disposition_matches(
            root, feedback, owner=Path(admission.owner_root) if admission else owner,
        )
    ):
        return None
    _check_retained_feedback(feedback, _retained_feedback(owner, root, child, feedback))
    return feedback


def _replacement_for_disposition(
    owner: Path, parent: WorkDoc, child: WorkDoc, admission: SupersessionAdmission, root: Path,
) -> WorkDoc:
    retained = _retained_publication_tip(admission, parent, child, owner)
    if not admission.replacement_id or not admission.replacement_revision or _run(
        ["merge-base", "--is-ancestor", admission.replacement_revision, retained or "HEAD"],
        owner, check=False,
    ).returncode:
        raise CancellationFeedbackError("replacement_unproved", "replacement plan is not retained")
    _, replacement = read_canonical_lifecycle_doc(
        admission.replacement_id, root, tier=child.meta.tier, parent=parent.meta.id, readonly=True,
    )
    return replacement


def cancellation_satisfies_closeout(
    child: WorkMeta, parent: WorkMeta, *, root: Path, evidence_root: Path | None = None,
) -> bool:
    """Prove one representation against committed cleanup and the saved decision."""
    if review_replacement(child, parent):
        # Every replacement is also a required child, checked independently
        # by both rollup and publication (including chains of replacements).
        return True
    try:
        owner, canonical_parent, canonical_child, admission = _canonical_evidence(
            parent.id, child.id, root, readonly=True,
        )
        feedback = _resolved_feedback(owner, canonical_parent, canonical_child, admission, root)
        if feedback is None or parent.status in {"cancelling", "cancelled"}:
            return False
        expected_root = evidence_root or owner
        if (
            parent.tier != canonical_parent.meta.tier
            or parent.parent != canonical_parent.meta.parent
            or parent.path.parent != expected_root / column_dir(parent.tier, column_for_status(parent.status))
            or parent.path.name != canonical_parent.meta.path.name
            or child.path != expected_root / canonical_child.meta.path.relative_to(owner)
            or child.status != "cancelled"
            or child.cancellation_error is not None
            or _cleanup_identity(child) != _cleanup_identity(canonical_child.meta)
            or _matches(parent, child.id) != feedback
        ):
            return False
        if feedback.disposition == "continue_reduced_scope":
            return True
        if admission is None or not admission.replacement_id:
            return False
        replacement = _replacement_for_disposition(owner, canonical_parent, canonical_child, admission, root)
        accepted = _accepted_replacement(root, owner, canonical_parent, canonical_child, admission, replacement)
        return accepted is not None and feedback.accepted_delivery in {None, accepted}
    except (BoardError, OSError, ValueError, KeyError):
        return False


def _saved_disposition_matches(
    root: Path, feedback: CancellationFeedback, *, owner: Path | None = None,
) -> bool:
    from cascade.task.operator_decisions import read_operator_decisions

    if feedback.decision_ref is None or feedback.resolved_at is None:
        return False
    rows = read_operator_decisions(
        root=root, owner_id=feedback.parent_id, request_id=feedback.decision_ref,
    )
    if len(rows) != 1:
        return False
    row = rows[0]
    answer, request = row.get("answer") or {}, row["request"]
    return (
        row.get("saved")
        and row.get("current")
        and answer.get("principal")
        and answer.get("choice_id") == feedback.disposition
        and request.get("affected_ids") == [feedback.parent_id, feedback.child_id]
        and row.get("cancellation_provenance") == (feedback.source_revision, feedback.source_path)
        and row.get("answered_at") is not None
        and datetime.fromisoformat(row["answered_at"]) == feedback.resolved_at
        and (owner is None or request.get("cancellation_evidence", {}).get("owner_path") == str(owner))
        and _request_matches_feedback(request, feedback)
    )


def _request_matches_feedback(request: dict, feedback: CancellationFeedback) -> bool:
    evidence = request.get("cancellation_evidence") or {}
    fields = (
        "owner", "child_id", "reason", "cancelled_at", "cleanup_step",
        "request_id", "plan_revision", "replacement_id", "replacement_revision",
    )
    current = cancellation_feedback_view(feedback)
    return all(evidence.get(field) == current[field] for field in fields)


def _accepted_replacement(
    root: Path, owner: Path, parent: WorkDoc, child: WorkDoc,
    admission: SupersessionAdmission, replacement: WorkDoc,
) -> str | None:
    if replacement.meta.status != "completed":
        return None
    if admission.accepted_delivery:
        revision = admission.accepted_delivery
    elif child.meta.tier == "feature":
        from cascade.review import feature_review_view

        review = feature_review_view(replacement.meta.id, root=root) or {}
        delivery = review.get("post_merge_delivery") or {}
        revision = (delivery.get("accepted_merge") or {}).get("merge_sha")
    else:
        from cascade.watchdog.events import read_events

        accepted = {
            event.payload.get("merge_sha")
            for event in read_events(parent.meta.id, 0, root=root)[0]
            if event.type == "TaskMerged" and event.payload.get("task_id") == replacement.meta.id
        }
        revision = next(iter(accepted)) if len(accepted) == 1 else None
    if not revision:
        return None
    retained = _retained_publication_tip(admission, parent, child, owner)
    if retained:
        previous = read_doc_in_worktree(replacement.meta.id, owner, rev=retained)
        if (
            previous.meta.status != "completed" or previous.meta.parent != replacement.meta.parent
            or previous.meta.depends_on != replacement.meta.depends_on or previous.body != replacement.body
        ):
            return None
    require_supersession_replacement(
        root, parent, child, replacement.meta.id, replacement.sha, revision, readonly=True,
        retained_parent_revision=retained,
    )
    return revision


def project_cancellation_feedback(meta: WorkMeta, *, root: Path) -> dict:
    """Read current cleanup and parent evidence without repair or decision publication."""
    view = {
        "owner": meta.parent, "child_id": meta.id, "reason": meta.cancellation_reason,
        "request_id": meta.cancellation_request_id, "cleanup_step": meta.cancellation_step,
        "cancelled_at": meta.cancelled_at.isoformat() if meta.cancelled_at else None,
        "status": "cleanup_pending", "prerequisite": meta.cancellation_error or "complete_cleanup",
    }
    if meta.status != "cancelled":
        return view
    if replacement := review_replacement(meta):
        return view | {"status": "replaced", "replacement_id": replacement, "prerequisite": None}
    if meta.tier == "epic":
        return view | {"status": "complete", "prerequisite": None}
    try:
        owner, parent, child, admission = _canonical_evidence(meta.parent, meta.id, root, readonly=True)
        feedback = _matches(parent.meta, meta.id)
        if feedback is None:
            return view | {
                "status": "feedback_missing", "owner_path": str(owner),
                "prerequisite": "record_canonical_parent_feedback",
            }
        if _cleanup_identity(child.meta) != _feedback_identity(feedback):
            raise CancellationFeedbackError("feedback_conflict", "canonical cleanup and feedback differ")
        result = cancellation_feedback_view(feedback, owner=owner)
        if feedback.disposition and not _saved_disposition_matches(root, feedback):
            return result | {
                "status": "feedback_decision_unproved",
                "prerequisite": "reconcile_authenticated_disposition",
            }
        if feedback.disposition == "replace_replan" and admission and admission.replacement_id:
            _, replacement = read_canonical_lifecycle_doc(
                admission.replacement_id, root, tier=child.meta.tier,
                parent=parent.meta.id, readonly=True,
            )
            if accepted := _accepted_replacement(root, owner, parent, child, admission, replacement):
                result.update(accepted_replacement=replacement.meta.id, accepted_delivery=accepted, prerequisite=None)
        return result
    except (BoardError, OSError, ValueError) as exc:
        return view | {
            "status": getattr(exc, "code", "feedback_evidence_unproved"),
            "prerequisite": "reconcile_canonical_cancellation_evidence",
        }


def _record_disposition_decision(
    parent: WorkDoc,
    *,
    child_id: str,
    disposition: CancellationDisposition,
) -> str:
    """Append a replay-safe human decision to the owning plan."""

    from cascade.board.decision_log import (
        append_to_decision_log,
        find_matching_decision_id,
    )

    labels = {
        "continue_reduced_scope": "continue with reduced scope",
        "replace_replan": "replace the cancelled child and replan",
        "cancel_parent": "cancel the parent",
    }
    section = f"Disposition for cancelled child {child_id}"
    choice = labels[disposition]
    if find_matching_decision_id(parent.body, section=section, choice=choice) is not None:
        return parent.body
    _, body = append_to_decision_log(
        parent.body,
        section=section,
        choice=choice,
        rationale=(
            "User disposition recorded after reviewing the child's "
            "cancellation feedback."
        ),
        honors=(
            "Parent dispatch remains gated until a user choice permits "
            "continuation"
        ),
        author="human",
        author_labels={"human": "Human"},
        missing_section_message=f"{parent.meta.tier} body missing ## Decision log section",
    )
    return body
