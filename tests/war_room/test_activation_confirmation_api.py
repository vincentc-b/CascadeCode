"""Confirmation-to-activation boundary and refusal side-effect fence."""

from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request
from http import HTTPStatus
from unittest.mock import Mock

import pytest

from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    ActivationSelection,
)
from cascade.board.types import MODEL_PREFERENCE_ROLES
from cascade.war_room.server import serve
from cascade.watchdog.types import DispatchResult
from tests.support import add_doc, make_repo


def _post(url: str, payload: dict[str, object]) -> tuple[int, dict[str, object]]:
    request = urllib.request.Request(
        url,
        method="POST",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        response = urllib.request.urlopen(request)
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())
    with response:
        return response.status, json.loads(response.read())


@pytest.fixture
def activation_server(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setattr("cascade.war_room.server.get_provider_inventory", Mock())
    try:
        yield f"http://127.0.0.1:{port}", root
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _payload() -> dict[str, object]:
    return {
        "work_id": "epic_001",
        "document_revision": "sha256:document",
        "inventory_identity": "sha256:inventory",
        "configuration_identity": "sha256:configuration",
        "selection_fingerprint": "",
        "provider": "codex",
        "models": {role: "model" for role in MODEL_PREFERENCE_ROLES},
        "reasoning": {role: "high" for role in MODEL_PREFERENCE_ROLES},
        "flex_mode": False,
    }


def _selection() -> ActivationSelection:
    return ActivationSelection(
        provider="codex",
        models={role: "model" for role in MODEL_PREFERENCE_ROLES},
        reasoning={role: "high" for role in MODEL_PREFERENCE_ROLES},
        flex_mode=False,
        inventory_identity="sha256:inventory",
        configuration_identity="sha256:configuration",
    )


def test_complete_confirmation_revalidates_then_calls_existing_transaction_once(
    activation_server, monkeypatch
) -> None:
    base, root = activation_server
    readiness = Mock(return_value=_selection())
    transaction = Mock(return_value=DispatchResult(ok=True, reason=None, event=None))
    monkeypatch.setattr(
        "cascade.war_room.server.resolve_activation_selection", readiness
    )
    monkeypatch.setattr("cascade.war_room.server.activate_epic", transaction)

    status, response = _post(base + "/api/activate_epic", _payload())

    assert status == HTTPStatus.OK
    assert response["ok"] is True
    assert response["selection"] == {
        "provider": "codex",
        "models": {role: "model" for role in MODEL_PREFERENCE_ROLES},
        "reasoning": {role: "high" for role in MODEL_PREFERENCE_ROLES},
        "flex_mode": False,
        "inventory_identity": "sha256:inventory",
        "configuration_identity": "sha256:configuration",
        "selection_fingerprint": "",
    }
    readiness.assert_called_once()
    transaction.assert_called_once_with(
        "epic_001",
        "human",
        root=root,
        accepted_selection=_selection(),
        expected_document_revision="sha256:document",
    )


@pytest.mark.parametrize(
    "mutation",
    [
        lambda payload: payload.pop("document_revision"),
        lambda payload: payload["models"].pop("swe"),
        lambda payload: payload["reasoning"].update({"extra": "high"}),
        lambda payload: payload.update(flex_mode="false"),
    ],
)
def test_malformed_confirmation_refuses_before_readiness_or_transaction(
    activation_server, monkeypatch, mutation
) -> None:
    base, _root = activation_server
    readiness = Mock()
    transaction = Mock()
    monkeypatch.setattr(
        "cascade.war_room.server.resolve_activation_selection", readiness
    )
    monkeypatch.setattr("cascade.war_room.server.activate_epic", transaction)
    payload = _payload()
    mutation(payload)

    status, response = _post(base + "/api/activate_epic", payload)

    assert status == HTTPStatus.CONFLICT
    assert response["refusal"]["code"] == "malformed_selection"
    readiness.assert_not_called()
    transaction.assert_not_called()


@pytest.mark.parametrize(
    "code",
    [
        "stale_document_revision",
        "stale_inventory_identity",
        "stale_configuration_identity",
        "provider_unavailable",
        "legacy_provider_replacement_required",
        "missing_mapping",
        "selection_not_admitted",
    ],
)
def test_typed_readiness_refusal_never_reaches_activation_transaction(
    activation_server, monkeypatch, code
) -> None:
    base, _root = activation_server
    transaction = Mock()
    monkeypatch.setattr(
        "cascade.war_room.server.resolve_activation_selection",
        Mock(side_effect=ActivationReadinessError(code, "Safe refusal")),
    )
    monkeypatch.setattr("cascade.war_room.server.activate_epic", transaction)

    status, response = _post(base + "/api/activate_epic", _payload())

    assert status == HTTPStatus.CONFLICT
    assert response == {
        "ok": False,
        "refusal": {"code": code, "message": "Safe refusal", "roles": []},
    }
    transaction.assert_not_called()
