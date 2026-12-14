"""Publish, read and deliver a scoped operator decision using the owner queue."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from cascade.agent.errors import ProviderBudgetRefusedError
from cascade.agent.types import IncidentProviderTurn
from cascade.board.context import get_project_context
from cascade.board.errors import BoardError
from cascade.board.store import list_board
from cascade.board.work_ids import tier_of_work_id
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.task.action_recovery import (
    ActionRecoveryUnavailable,
    load_action,
    recovery_actions,
)
from cascade.task.incident_budget import read_incident_budget
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.task.operator_decisions import (
    OperatorDecisionResult,
    OperatorStatus,
    current_request,
    decision_owner,
    original_budget_id,
    read_operator_decisions as read_operator_decisions,
    record_operator_answer,
    record_operator_application,
    record_operator_queue_receipt,
    record_operator_request,
)
from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, append_event, read_events
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import (
    load_registry_readonly,
    locate_trunk,
    resolve_mutation_owner,
)

_ROLES = {
    "epic": {"epic_manager", "epic_architect"},
    "feature": {"feature_lead", "feature_architect"},
}


def _queue_root(root: Path) -> Path:
    project = get_project_context()
    return locate_trunk(project.target.root if project else root).resolve()


def _registered_owner(root: Path, work_id: str, role: str) -> bool:
    try:
        tier = tier_of_work_id(work_id)
        if role not in _ROLES.get(tier, set()):
            return False
        entries = [
            entry
            for entry in load_registry_readonly(root)
            if entry.kind == tier and entry.work_id == work_id
        ]
        if len(entries) != 1:
            return False
        # Workspace proves the registered path, live branch and document lineage.
        owner = resolve_mutation_owner(work_id, trunk=root, tier=tier)
        meta = list_board(owner).by_id[work_id]
        return (
            meta.status in {"active", "blocked", "completed"} and not meta.cancelled_at
        )
    except (BoardError, KeyError, OSError, ValueError):
        return False


def publish_operator_request(
    action_id: str,
    *,
    generation: str,
    presentation: dict,
    owner_id: str,
    role: str,
    root: Path,
) -> OperatorDecisionResult:
    """Publish through the authenticated planning dispatcher or trusted owner service."""
    repo = _queue_root(root)
    try:
        with task_lifecycle_lock(root=repo):
            if not _registered_owner(repo, owner_id, role):
                return {"status": "unavailable_owner"}
            return record_operator_request(
                action_id,
                owner_id=owner_id,
                role=role,
                generation=generation,
                presentation=presentation,
                root=repo,
            )
    except ActionRecoveryUnavailable:
        return {"status": "unavailable"}


def submit_operator_answer(
    action_id: str,
    request_id: str,
    *,
    generation: str,
    evidence_ref: str,
    answer: object,
    authenticated_human: AuthenticatedHuman | None,
    root: Path,
) -> OperatorDecisionResult:
    """Persist the authenticated answer, then reconcile and schedule its event."""
    repo = _queue_root(root)
    from .operator_checkout_decision import (
        _UNAVAILABLE, refresh_refused_checkout_request, verify_checkout_decision,
    )

    refused_request = None

    def verify_checkout(request: dict) -> bool:
        nonlocal refused_request
        try:
            verify_checkout_decision(repo, request)
        except _UNAVAILABLE:
            refused_request = request
            return False
        return True

    try:
        if action_id.startswith("cancellation:"):
            return _submit_cancellation_answer(
                repo, action_id, request_id, generation, evidence_ref, answer, authenticated_human,
            )
        result = record_operator_answer(
            action_id,
            request_id,
            generation=generation,
            evidence_ref=evidence_ref,
            answer=answer,
            authenticated_human=authenticated_human,
            root=repo,
            verify_checkout=verify_checkout,
        )
        if refused_request is not None:
            try:
                refresh_refused_checkout_request(repo, refused_request)
            except _UNAVAILABLE:
                # The refusal is durable. The original gate can refresh later.
                pass
        if result.get("saved") and result.get("current"):
            try:
                status = _reconcile_operator_answer(repo, action_id, request_id)
            except OSError:
                status = "unavailable"
            result.update(status=status, queued=status == "queued" or result["queued"])
            if status == "stale_evidence":
                result["current"] = False
            if status == "queued" and result["outcome"] == "waiting_for_delivery":
                result["outcome"] = "awaiting_independent_verification"
        return result
    except ActionRecoveryUnavailable:
        return {"status": "unavailable"}


def _submit_cancellation_answer(
    repo: Path, action_id: str, request_id: str, generation: str,
    evidence_ref: str, answer: object, authenticated_human: AuthenticatedHuman | None,
) -> OperatorDecisionResult:
    from cascade.cancellation_feedback import CancellationFeedbackError, verify_cancellation_decision

    def verify(request: dict) -> bool:
        try:
            verify_cancellation_decision(request, root=repo)
        except CancellationFeedbackError:
            return False
        return True

    with task_lifecycle_lock(root=repo):
        result = record_operator_answer(
            action_id, request_id, generation=generation, evidence_ref=evidence_ref,
            answer=answer, authenticated_human=authenticated_human, root=repo,
            verify_cancellation=verify,
        )
        if result.get("saved") and result.get("current"):
            result.update(outcome=_apply_cancellation_answer(repo, action_id, request_id))
        return result


def _apply_cancellation_answer(repo: Path, action_id: str, request_id: str) -> str:
    from cascade.cancellation_feedback import CANCELLATION_DECISION, choose_cancellation_disposition

    with task_lifecycle_lock(root=repo):
        action = load_action(action_id, root=repo) or {}
        row = action.get("operator_requests", {}).get(request_id)
        if action.get("action_kind") != CANCELLATION_DECISION or not row or not row.get("answer"):
            return "feedback_decision_stale"
        parent_id, child_id = row["request"]["affected_ids"]
        try:
            choose_cancellation_disposition(
                parent_id, child_id, row["answer"]["choice_id"],
                action_id=action_id, request_id=request_id, root=repo,
            )
        except BoardError as exc:
            return getattr(exc, "code", "cancellation_application_pending")
        record_operator_application(action_id, request_id, root=repo)
        return "disposition_applied"


def _event_payload(row: dict) -> dict:
    request = row["request"]
    return {
        key: request[key]
        for key in ("action_id", "request_id", "generation", "owner_id")
    } | {
        "dispatch_id": row["dispatch_id"],
    }


def _reconcile_operator_answer(
    repo: Path,
    action_id: str,
    request_id: str,
    *,
    schedule: bool = True,
) -> OperatorStatus:
    from cascade.workspace.kickoff import deferred_kickoffs, kickoff_graph_queue_event

    with task_lifecycle_lock(root=repo):
        action = load_action(action_id, root=repo) or {}
        row = action.get("operator_requests", {}).get(request_id)
        if not row or not row.get("answer") or not current_request(action, row):
            return "stale_evidence"
        request = row["request"]
        owner_id = request["owner_id"]
        if row.get("checkout_replayed"):
            return "queued"
        if not _registered_owner(repo, owner_id, request["role"]):
            return "unavailable_owner"
        if not row.get("queued_at"):
            expected = _event_payload(row)
            events, offset = read_events(owner_id, 0, root=repo)
            existing = [
                event.payload
                for event in events
                if event.type == OPERATOR_ANSWER_EVENT
                and event.payload.get("dispatch_id") == row["dispatch_id"]
            ]
            if existing and any(payload != expected for payload in existing):
                return "unavailable"
            if not existing:
                from cascade.watchdog.queue_cursor import queue_byte_size

                if queue_byte_size(owner_id, root=repo) != offset:
                    return "unavailable"
                append_event(
                    owner_id,
                    Event(
                        type=OPERATOR_ANSWER_EVENT,
                        dest=owner_id,
                        payload=expected,
                        ts=datetime.fromisoformat(row["answered_at"]),
                    ),
                    root=repo,
                )
            record_operator_queue_receipt(
                action_id, request_id, row["dispatch_id"], root=repo
            )
    if schedule:
        with deferred_kickoffs():
            kickoff_graph_queue_event(owner_id, root=repo)
    return "queued"


def replay_operator_answers(*, root: Path) -> None:
    """Reconcile saved answers lacking queue acknowledgement on startup."""
    try:
        actions = recovery_actions(root=root)
    except ActionRecoveryUnavailable:
        return
    from cascade.cancellation_feedback import CANCELLATION_DECISION

    for action in actions:
        for request_id, row in action.get("operator_requests", {}).items():
            if (
                row.get("answer")
                and not row.get("queued_at")
                and not row.get("applied_at")
                and current_request(action, row)
            ):
                try:
                    if action["action_kind"] == CANCELLATION_DECISION:
                        _apply_cancellation_answer(root, action["action_id"], request_id)
                    else:
                        _reconcile_operator_answer(
                            root, action["action_id"], request_id, schedule=False
                        )
                except (OSError, ActionRecoveryUnavailable):
                    # The next delivery sweep or identical submission can rejoin.
                    continue


def _authorized_row(work_id, payload, *, root, require_receipt=True):
    action_id, request_id = payload.get("action_id"), payload.get("request_id")
    if (
        not isinstance(action_id, str)
        or not action_id
        or action_id.strip() != action_id
        or not isinstance(request_id, str)
    ):
        return None, None
    action = load_action(action_id, root=root) or {}
    row = action.get("operator_requests", {}).get(request_id)
    if (
        not row
        or not row.get("answer")
        or (require_receipt and not row.get("queued_at"))
        or decision_owner(action) != work_id
        or not current_request(action, row)
        or _event_payload(row) != payload
    ):
        return None, None
    return action, row


def operator_answer_event_ready(work_id: str, event: Event, *, root: Path) -> bool:
    """Allow only an exact saved and acknowledged owner event into a turn."""
    try:
        with task_lifecycle_lock(root=root):
            _, row = _authorized_row(
                work_id, event.payload, root=root, require_receipt=False
            )
            if (
                not row
                or event.dest != work_id
                or not _registered_owner(root, work_id, row["request"]["role"])
            ):
                return False
            record_operator_queue_receipt(
                event.payload["action_id"],
                event.payload["request_id"],
                row["dispatch_id"],
                root=root,
            )
            return True
    except ActionRecoveryUnavailable:
        return False


def operator_answer_turn(work_id: str, event_body: str, role: str, *, root: Path):
    """Recheck exact action and role, then use its pre-existing incident budget."""
    try:
        payload = json.loads(event_body)
        if not isinstance(payload, dict):
            raise ValueError("operator answer payload must be an object")
        with task_lifecycle_lock(root=root):
            action, row = _authorized_row(work_id, payload, root=root)
            if (
                not row
                or role != row["request"]["role"]
                or not _registered_owner(root, work_id, role)
            ):
                raise ProviderBudgetRefusedError(
                    "owner_decision", "operator_answer_authority_changed"
                )
            if action.get("action_kind") == "team_delivery_check":
                from cascade.watchdog.team_delivery import (
                    operator_team_evidence_current,
                )

                if not operator_team_evidence_current(root, work_id, action):
                    raise ProviderBudgetRefusedError(
                        "owner_decision", "operator_answer_evidence_changed"
                    )
            budget_id = original_budget_id(action)
            budget = read_incident_budget(budget_id, root=root)
            if not budget or budget["status"] != "active":
                raise ProviderBudgetRefusedError(
                    "owner_decision", "operator_answer_budget_unavailable"
                )
            claim = action.get("claim_id") or (
                f"team-delivery:{action['action_id']}"
                if action.get("action_kind") == "team_delivery_check"
                else f"operator-answer:{action['action_id']}"
            )
            return IncidentProviderTurn(budget_id, claim, row["dispatch_id"], root), {
                "request": row["request"],
                "answer": row["answer"],
            }
    except (ValueError, ActionRecoveryUnavailable) as exc:
        raise ProviderBudgetRefusedError(
            "owner_decision", "operator_answer_authority_unavailable"
        ) from exc
