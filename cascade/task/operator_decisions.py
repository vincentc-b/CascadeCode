"""Operator request rows stored on the existing canonical action."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal, TypedDict

from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.task.action_recovery import (
    _actions,
    _iso,
    _path,
    _read_payload,
    _write_payload,
)
from cascade.task.lifecycle_lock import task_lifecycle_lock

OperatorStatus = Literal[
    "waiting",
    "saved",
    "queued",
    "stale_evidence",
    "conflicting_request",
    "conflicting_answer",
    "unavailable_owner",
    "unauthorized",
    "invalid_request",
    "invalid_answer",
    "unavailable",
]


class OperatorDecisionResult(TypedDict, total=False):
    status: OperatorStatus
    request: dict[str, Any]
    answer: dict[str, Any]
    answered_at: str
    cancellation_provenance: tuple[str | None, str | None]
    saved: bool
    queued: bool
    current: bool
    outcome: str
    checkout_outcome: dict[str, str]
    dispatch_id: str
    provider_outcome: Literal["success", "error", "interrupted", "unknown"]


def bounded_text(value: object, limit: int) -> bool:
    if not isinstance(value, str) or len(value) > limit or not value.strip():
        return False
    try:
        return len(value.encode("utf-8")) <= limit and "\x00" not in value
    except UnicodeError:
        return False


def _identifier(value: object) -> bool:
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-zA-Z0-9_.:-]{1,128}", value) is not None
    )


def _presentation(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    required = {
        "objective",
        "affected_ids",
        "evidence_ref",
        "decision",
        "choices",
        "text_limit",
    }
    if not required <= value.keys() or value.keys() - required - {"recommendation", "checkout_evidence", "cancellation_evidence"}:
        return False
    if not all(bounded_text(value[key], 1024) for key in ("objective", "decision")):
        return False
    # A safe reference is an opaque artifact identity. Consumers resolve it
    # through their existing evidence readers, never as an arbitrary URL/path.
    if not isinstance(value["evidence_ref"], str) or not re.fullmatch(
        r"[a-zA-Z0-9_.:-]{1,512}", value["evidence_ref"]
    ):
        return False
    ids, choices, limit = value["affected_ids"], value["choices"], value["text_limit"]
    if (
        not isinstance(ids, list)
        or not 1 <= len(ids) <= 20
        or not all(_identifier(i) for i in ids)
    ):
        return False
    if (
        not isinstance(choices, list)
        or len(choices) > 8
        or type(limit) is not int
        or not 0 <= limit <= 2048
    ):
        return False
    if not choices and not limit:
        return False
    for choice in choices:
        if (
            not isinstance(choice, dict)
            or set(choice) != {"id", "label", "consequence"}
            or not _identifier(choice["id"])
            or not bounded_text(choice["label"], 160)
            or not bounded_text(choice["consequence"], 512)
        ):
            return False
    choice_ids = {choice["id"] for choice in choices}
    if len(choice_ids) != len(choices):
        return False
    if "checkout_evidence" in value:
        checkout = value["checkout_evidence"]
        if (not isinstance(checkout, dict)
                or set(checkout) != {"classified_rehearsal", "checkout_generation", "gate_identity", "target", "safe_diff"}
                or not all(isinstance(checkout[k], str) and re.fullmatch(r"[0-9a-f]{40,64}", checkout[k])
                           for k in ("classified_rehearsal", "checkout_generation", "gate_identity", "target"))
                or not re.fullmatch(r"checkout:(epic_review_preflight|epic_verified_closeout):[0-9a-f]{64}:[0-9a-f]{64}",
                                    value["evidence_ref"])
                or not isinstance(checkout["safe_diff"], list) or len(checkout["safe_diff"]) > 17
                or not all(bounded_text(line, 256) for line in checkout["safe_diff"])):
            return False
    if "cancellation_evidence" in value:
        evidence = value["cancellation_evidence"]
        if (
            not isinstance(evidence, dict)
            or set(evidence) != {
                "status", "owner", "owner_path", "child_id", "reason", "cancelled_at",
                "cleanup_step", "request_id", "plan_revision", "disposition", "prerequisite",
                "replacement_id", "replacement_revision", "accepted_delivery",
            }
            or not re.fullmatch(r"cancellation:[0-9a-f]{64}", value["evidence_ref"])
            or not all(
                item is None or bounded_text(item, 4096)
                for item in evidence.values()
            )
        ):
            return False
    recommendation = value.get("recommendation")
    return recommendation is None or (
        isinstance(recommendation, dict)
        and set(recommendation) == {"choice_id", "rationale"}
        and isinstance(recommendation["choice_id"], str)
        and recommendation["choice_id"] in choice_ids
        and bounded_text(recommendation["rationale"], 512)
    )


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def decision_generation(action: dict) -> str | None:
    return (action.get("incident") or {}).get("authoritative_generation")


def decision_owner(action: dict) -> str | None:
    return ((action.get("recovery") or {}).get("owning_team") or {}).get("work_id")


def original_budget_id(action: dict) -> str:
    return action.get("incident_budget_id") or action["action_id"]


def current_request(action: dict, row: dict) -> bool:
    request = row["request"]
    return (
        not row.get("checkout_stale")
        and decision_generation(action) == request["generation"]
        and row["generation_index"] == len(action.get("incident_history") or [])
        and decision_owner(action) == request["owner_id"]
        and action.get("recovery_state") not in {"blocked", "completed"}
    )


def has_current_operator_request(action: dict) -> bool:
    return any(
        current_request(action, row)
        for row in action.get("operator_requests", {}).values()
    )


def operator_operation_is_current(
    actions: dict,
    budget: dict,
    operation_id: str,
    role: object,
) -> bool:
    """Fence generation and role again in the transaction that charges a turn."""
    for binding in budget["bindings"]:
        action = actions[binding["action_id"]]
        for row in action.get("operator_requests", {}).values():
            if (
                row.get("dispatch_id") == operation_id
                and row.get("queued_at")
                and row["request"]["role"] == role
                and current_request(action, row)
                and row["request"]["generation"] in binding["generations"]
            ):
                return True
    return False


def operator_decision_view(
    payload: dict, action: dict, row: dict
) -> OperatorDecisionResult:
    saved = row.get("answer")
    queued = row.get("queued_at") is not None
    current = current_request(action, row)
    result = OperatorDecisionResult(
        status=(
            "stale_evidence"
            if not current
            else "queued"
            if queued
            else "saved"
            if saved
            else "waiting"
        ),
        current=current,
        request=row["request"],
        saved=bool(saved),
        queued=queued,
        outcome="awaiting_independent_verification"
        if queued
        else "waiting_for_delivery"
        if saved
        else "waiting_for_answer",
    )
    if "checkout_evidence" in row["request"]:
        intent = (action.get("checkout_applications") or {}).get(row["request"]["request_id"]) or {}
        state = intent.get("state")
        verified = state == "applied" and intent.get("gate_verified") is True
        closeout = row["request"]["evidence_ref"].startswith("checkout:epic_verified_closeout:")
        local = ("applied" if state == "applied" else "fresh_decision_required" if not current
                 else "left_in_place" if row.get("checkout_replayed") and saved
                 and saved.get("choice_id") == "leave_checkout_in_place"
                 else "waiting" if state in {"intent", "waiting"} else "unchanged")
        result["checkout_outcome"] = {
            "local_result": local,
            "review_prerequisite": ("preflight_passed" if verified and not closeout
                                    else "accepted_review_verified" if verified else "waiting"),
            "boss_verification": "verified" if verified and closeout else "pending" if closeout else "not_applicable",
        }
        if saved:
            result.update(answer=saved, dispatch_id=row["dispatch_id"])
            if queued:
                result["status"] = "queued"
        return result
    if saved:
        result.update(answer=saved, dispatch_id=row["dispatch_id"])
        if action.get("action_kind") == "cancellation_disposition":
            if isinstance(row.get("answered_at"), str):
                result["answered_at"] = row["answered_at"]
            binding = (action.get("recovery") or {}).get("evidence") or {}
            result["cancellation_provenance"] = (binding.get("source_revision"), binding.get("source_path"))
            result["outcome"] = (
                "disposition_applied" if row.get("applied_at") else "cancellation_application_pending"
            )
            return result
        budget = (payload.get("incident_budgets") or {}).get(
            original_budget_id(action)
        ) or {}
        receipt = (budget.get("operations") or {}).get(row["dispatch_id"])
        if receipt:
            if receipt.get("state") == "settled":
                result["outcome"] = "provider_settled"
                outcome = (receipt.get("observation") or {}).get("outcome")
                if outcome in ("success", "error", "interrupted", "unknown"):
                    result["provider_outcome"] = outcome
            else:
                result["outcome"] = "provider_reserved"
        elif queued and budget.get("status") != "active":
            result["outcome"] = "waiting_for_original_budget"
    return result


def _save(root, payload, actions, action, rows) -> None:
    action["operator_requests"] = rows
    actions[action["action_id"]] = action
    payload["actions"] = actions
    _write_payload(root, payload)


def record_operator_request(
    action_id: str,
    *,
    owner_id: str,
    role: str,
    generation: str,
    presentation: dict,
    root: Path,
) -> OperatorDecisionResult:
    """Persist one immutable presentation for the original action generation."""
    if (
        not bounded_text(action_id, 512)
        or action_id.strip() != action_id
        or not _identifier(generation)
        or not _presentation(presentation)
    ):
        return {"status": "invalid_request"}
    # Detach mutable caller inputs before comparing or writing them.
    presentation = json.loads(json.dumps(presentation))
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions.get(action_id)
        if not action or decision_owner(action) != owner_id:
            return {"status": "unauthorized"}
        expected_role = ((action.get("recovery") or {}).get("evidence") or {}).get(
            "team_check_request"
        ) or {}
        expected_role = (expected_role.get("obligation_evidence") or {}).get("role")
        if expected_role and role != expected_role:
            return {"status": "unauthorized"}
        generation_index = len(action.get("incident_history") or [])
        request_id = "operator-request:" + _digest(
            [action_id, generation, generation_index]
        )
        request = dict(
            presentation,
            request_id=request_id,
            action_id=action_id,
            owner_id=owner_id,
            role=role,
            generation=generation,
        )
        rows = action.get("operator_requests", {})
        row = rows.get(request_id)
        if row:
            if row["request"] != request:
                return {"status": "conflicting_request"}
            return operator_decision_view(payload, action, row)
        row = {
            "request": request,
            "generation_index": generation_index,
            "created_at": _iso(None),
        }
        if not current_request(action, row):
            return {"status": "stale_evidence"}
        rows[request_id] = row
        _save(root, payload, actions, action, rows)
        return operator_decision_view(payload, action, row)


def record_operator_answer(
    action_id: str,
    request_id: str,
    *,
    generation: str,
    evidence_ref: str,
    answer: object,
    authenticated_human: AuthenticatedHuman | None,
    root: Path,
    verify_checkout: Callable[[dict], bool] | None = None,
    verify_cancellation: Callable[[dict], bool] | None = None,
) -> OperatorDecisionResult:
    """Compare the displayed binding and persist one authenticated answer."""
    if not isinstance(authenticated_human, AuthenticatedHuman) or not bounded_text(
        authenticated_human.subject, 256
    ):
        return {"status": "unauthorized"}
    if not bounded_text(action_id, 512) or not _identifier(request_id):
        return {"status": "invalid_request"}
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions.get(action_id) or {}
        rows = action.get("operator_requests", {})
        row = rows.get(request_id)
        if not row:
            return {"status": "stale_evidence"}
        request = row["request"]
        if (generation, evidence_ref) != (
            request["generation"],
            request["evidence_ref"],
        ):
            return {"status": "stale_evidence"}
        if not isinstance(answer, dict) or len(answer) != 1:
            return {"status": "invalid_answer"}
        if "choice_id" in answer:
            valid = any(c["id"] == answer["choice_id"] for c in request["choices"])
        else:
            valid = bounded_text(answer.get("text"), request["text_limit"])
        if not valid:
            return {"status": "invalid_answer"}
        saved = dict(answer, principal=authenticated_human.subject)
        if row.get("answer"):
            if row["answer"] != saved:
                return {"status": "conflicting_answer"}
            return operator_decision_view(payload, action, row)
        if not current_request(action, row):
            return {"status": "stale_evidence"}
        if "checkout_evidence" in request and (verify_checkout is None or not verify_checkout(request)):
            row["checkout_stale"] = True
            _save(root, payload, actions, action, rows)
            return {"status": "stale_evidence"}
        if action.get("action_kind") == "cancellation_disposition" and (
            verify_cancellation is None or not verify_cancellation(request)
        ):
            return {"status": "stale_evidence"}
        row.update(
            answer=saved,
            answered_at=_iso(None),
            dispatch_id="operator-answer:" + _digest(request_id),
        )
        _save(root, payload, actions, action, rows)
        return operator_decision_view(payload, action, row)


def record_operator_application(action_id: str, request_id: str, *, root: Path) -> None:
    """Acknowledge a deterministic answer applied without scheduling a provider turn."""
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions[action_id]
        rows = action["operator_requests"]
        row = rows[request_id]
        if not row.get("applied_at"):
            row["applied_at"] = _iso(None)
            _save(root, payload, actions, action, rows)


def record_operator_queue_receipt(
    action_id: str, request_id: str, dispatch_id: str, *, root: Path
) -> None:
    """Retain queue acknowledgement without modifying action or recovery outcome."""
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions[action_id]
        rows = action["operator_requests"]
        row = rows[request_id]
        if row.get("dispatch_id") == dispatch_id and not row.get("queued_at"):
            row["queued_at"] = _iso(None)
            _save(root, payload, actions, action, rows)


def read_operator_decisions(
    *,
    root: Path,
    owner_id: str,
    action_id: str | None = None,
    request_id: str | None = None,
) -> list[OperatorDecisionResult]:
    """Read at most 20 bounded rows from one atomic snapshot, with no writes."""
    try:
        fd = os.open(_path(root), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return []
            data = stream.read(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            return []
        payload = json.loads(data)
        if not isinstance(payload, dict):
            return []
    except (OSError, ValueError, RecursionError):
        return []
    candidates = _actions(payload)
    if action_id is not None:
        candidates = {action_id: candidates.get(action_id, {})}
    latest = []
    for action in candidates.values():
        for row in action.get("operator_requests", {}).values():
            request = row["request"]
            if request["owner_id"] != owner_id or (
                request_id is not None and request["request_id"] != request_id
            ):
                continue
            latest.append((row["created_at"], request["request_id"], action, row))
    return [
        operator_decision_view(payload, action, row)
        for _, _, action, row in sorted(latest, reverse=True)[:20]
    ]
