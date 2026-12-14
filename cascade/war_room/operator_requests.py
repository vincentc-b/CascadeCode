"""Passive decision presentation and the explicit human answer route."""

from __future__ import annotations

import re
from collections import defaultdict
from http import HTTPStatus
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, urlsplit

from cascade.task.action_recovery import _path
from cascade.task.operator_decisions import (
    _presentation,
    bounded_text,
    operator_decision_view,
)
from cascade.war_room.review_routes import _authenticated_human
from cascade.war_room.team_checks import (
    OPERATOR_LEDGER_LIMIT,
    _bounded_json,
    operator_request_verification,
)
from cascade.workspace.operator_decisions import (
    read_operator_decisions,
    submit_operator_answer,
)

if TYPE_CHECKING:
    from cascade.war_room.server import WarRoomRequestHandler


REQUEST_PATH = "/api/operator-decision"
ANSWER_PATH = "/api/operator-decision/answer"
_OWNER = re.compile(r"(?:epic|feat)_[A-Za-z0-9_-]{1,120}")
_REQUEST = re.compile(r"operator-request:[0-9a-f]{64}")


def _outcome(result: dict) -> dict:
    return {
        key: result[key]
        for key in ("status", "current", "saved", "queued", "outcome", "provider_outcome", "checkout_outcome")
        if key in result
    }


def operator_request_summaries(payload: dict, work_ids: set[str]) -> dict:
    """Index compact links once, including affected work outside the owner's lane."""
    summaries = defaultdict(list)
    checks = {}
    actions = payload.get("actions")
    if not isinstance(actions, dict):
        return {}
    for action in actions.values():
        if not isinstance(action, dict):
            continue
        rows = action.get("operator_requests")
        if not isinstance(rows, dict):
            continue
        for row in rows.values():
            try:
                request = row["request"]
                owner = request["owner_id"]
                action_id = request["action_id"]
                request_id = request["request_id"]
                if (not _OWNER.fullmatch(owner) or not _REQUEST.fullmatch(request_id)
                        or not bounded_text(action_id, 512) or action_id != action["action_id"]):
                    continue
                affected = set(request["affected_ids"][:20]) | {owner}
                affected &= work_ids
                if not affected:
                    continue
                result = operator_decision_view(payload, action, row)
                if not result["current"] and not result["saved"]:
                    continue
                summary = _outcome(result) | {
                    "owner_id": owner, "action_id": action_id, "request_id": request_id,
                    "verification": operator_request_verification(payload, result, checks),
                }
                created = row["created_at"]
                if not bounded_text(created, 64):
                    continue
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
            for work_id in affected:
                summaries[work_id].append((result["current"], created, request_id, summary))
    return {
        work_id: [row[-1] for row in sorted(rows, key=lambda row: row[:3], reverse=True)[:20]]
        for work_id, rows in summaries.items()
    }


def register_operator_request_routes(handler_cls: type[WarRoomRequestHandler]) -> None:
    handler_cls.register_get_route(REQUEST_PATH, handle_get_operator_request)
    handler_cls.register_post_route(ANSWER_PATH, handle_post_operator_answer)


def handle_get_operator_request(handler: WarRoomRequestHandler) -> None:
    """Read the exact durable row even when it is historical or the owner is idle."""
    try:
        fields = parse_qs(urlsplit(handler.path).query, max_num_fields=3)
    except ValueError:
        fields = {}
    if (set(fields) != {"owner_id", "action_id", "request_id"}
            or any(len(values) != 1 for values in fields.values())):
        handler._json_response(HTTPStatus.BAD_REQUEST, {"status": "invalid_request"})
        return
    owner_id, action_id, request_id = (
        fields[key][0] for key in ("owner_id", "action_id", "request_id")
    )
    if (not _OWNER.fullmatch(owner_id) or not _REQUEST.fullmatch(request_id)
            or not bounded_text(action_id, 512)):
        handler._json_response(HTTPStatus.BAD_REQUEST, {"status": "invalid_request"})
        return
    try:
        rows = read_operator_decisions(
            root=handler.server.root, owner_id=owner_id, action_id=action_id,
            request_id=request_id,
        )
    except (AttributeError, KeyError, TypeError, ValueError):
        rows = []
    if not rows:
        handler._json_response(HTTPStatus.NOT_FOUND, {"status": "unavailable"})
        return
    result = rows[0]
    request = result["request"]
    identity = {
        "owner_id": owner_id, "action_id": action_id, "request_id": request_id,
        "role": request.get("role"), "generation": request.get("generation"),
    }
    presentation = {key: value for key, value in request.items() if key not in identity}
    if (not _presentation(presentation)
            or not bounded_text(identity["generation"], 128)
            or not bounded_text(identity["role"], 64)
            or any(request.get(key) != value for key, value in identity.items())):
        handler._json_response(HTTPStatus.NOT_FOUND, {"status": "unavailable"})
        return
    if "cancellation_evidence" in presentation and result["current"]:
        from cascade.board.errors import BoardError
        from cascade.cancellation_feedback import verify_cancellation_decision

        try:
            verify_cancellation_decision(request, root=handler.server.root, readonly=True)
        except (BoardError, OSError, ValueError, KeyError, TypeError):
            result.update(status="stale_evidence", current=False)
    verification = "not_observed"
    if result["queued"]:
        payload = {} if result.get("checkout_outcome") else _bounded_json(
            _path(handler.server.root), limit=OPERATOR_LEDGER_LIMIT,
        )
        verification = operator_request_verification(payload, result, {})
    handler._json_response(HTTPStatus.OK, _outcome(result) | {
        "request": presentation | identity, "verification": verification,
    })


def handle_post_operator_answer(handler: WarRoomRequestHandler, body: dict) -> None:
    """Authenticate this submission and pass the displayed binding to Workspace."""
    human = _authenticated_human(handler, action="answer submission")
    if human is None:
        return
    fields = {"action_id": 512, "request_id": 81, "generation": 128, "evidence_ref": 512}
    if (set(body) != fields.keys() | {"answer"}
            or not all(bounded_text(body[key], limit) for key, limit in fields.items())
            or not _REQUEST.fullmatch(body["request_id"])):
        handler._json_response(HTTPStatus.BAD_REQUEST, {"status": "invalid_request"})
        return
    try:
        result = submit_operator_answer(
            **body, authenticated_human=human, root=handler.server.root,
        )
    except OSError:
        result = {"status": "unavailable"}
    status = result["status"]
    code = {
        "unauthorized": HTTPStatus.UNAUTHORIZED,
        "invalid_request": HTTPStatus.BAD_REQUEST,
        "invalid_answer": HTTPStatus.UNPROCESSABLE_ENTITY,
        "stale_evidence": HTTPStatus.CONFLICT,
        "conflicting_answer": HTTPStatus.CONFLICT,
        "unavailable": HTTPStatus.SERVICE_UNAVAILABLE,
    }.get(status, HTTPStatus.OK)
    handler._json_response(code, _outcome(result))
