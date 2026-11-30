"""Real local control exchange with the lock-owning launcher endpoint."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import cast

import pytest

from cascade.workspace.launcher_protocol import ProtocolPrerequisite
from cascade.workspace.supervisor_transition import TransitionRecord
from cascade.workspace.transition_control import (
    MAX_CONTROL_BYTES,
    LauncherTransitionServer,
    submit_launcher_transition,
)


def _exchange(server: LauncherTransitionServer, request: dict[str, object]):
    result = []
    def poll_until_received() -> None:
        while not result:
            received = server.poll()
            if received is not None:
                result.append(received)
                return
            time.sleep(0.01)

    thread = threading.Thread(target=poll_until_received)
    thread.start()
    submit_launcher_transition(server.workspace_root, request)
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert result and result[0] is not None
    return result[0]


def _refused_exchange(
    server: LauncherTransitionServer, request: dict[str, object]
) -> ProtocolPrerequisite:
    handled = threading.Event()

    def poll_until_handled() -> None:
        while not handled.is_set():
            if server.poll() is None:
                time.sleep(0.01)
            else:
                raise AssertionError("refused request was delivered")

    thread = threading.Thread(target=poll_until_handled)
    thread.start()
    try:
        with pytest.raises(ProtocolPrerequisite) as raised:
            submit_launcher_transition(server.workspace_root, request)
        return raised.value
    finally:
        handled.set()
        thread.join(timeout=5)
        assert not thread.is_alive()


def test_running_launcher_receives_exact_activation_request(tmp_path: Path) -> None:
    server = LauncherTransitionServer(tmp_path)
    candidate = {
        "request_id": "control-1",
        "workspace_root": str(tmp_path.resolve()),
        "candidate_digest": "d" * 64,
    }
    authority = {"manifest_id": "authority-1"}
    authority_path = tmp_path / "authority.json"
    authority_path.write_text('{"manifest_id":"authority-1"}', encoding="utf-8")
    try:
        request = _exchange(server, {
            "version": 1,
            "action": "activate",
            "prepared_candidate": candidate,
            "authority": authority,
            "authority_reference": str(authority_path),
        })
    finally:
        server.close()
    assert request.prepared_candidate == candidate
    assert request.authority == authority
    assert request.authority_reference == authority_path.resolve()
    assert request.resume is False


def test_running_launcher_reconstructs_explicit_resume_from_journal(
    tmp_path: Path, monkeypatch,
) -> None:
    authority = tmp_path / "authority.json"
    authority.write_text('{"manifest_id":"authority-2"}', encoding="utf-8")
    candidate = cast(dict, {
        "request_id": "control-2", "workspace_root": str(tmp_path.resolve())
    })
    monkeypatch.setattr(
        "cascade.workspace.transition_control.read_supervisor_transition",
        lambda _root: cast(TransitionRecord, {
            "request_id": "control-2",
            "stage": "prepared",
            "candidate": candidate,
            "authority_reference": str(authority),
        }),
    )
    server = LauncherTransitionServer(tmp_path)
    try:
        request = _exchange(server, {
            "version": 1, "action": "resume", "request_id": "control-2"
        })
    finally:
        server.close()
    assert request.prepared_candidate == candidate
    assert request.authority == {"manifest_id": "authority-2"}
    assert request.authority_reference == authority.resolve()
    assert request.resume is True


def test_running_launcher_resume_refuses_missing_retained_authority(
    tmp_path: Path, monkeypatch,
) -> None:
    candidate = cast(dict, {
        "request_id": "control-missing-authority",
        "workspace_root": str(tmp_path.resolve()),
    })
    monkeypatch.setattr(
        "cascade.workspace.transition_control.read_supervisor_transition",
        lambda _root: cast(TransitionRecord, {
            "request_id": "control-missing-authority",
            "stage": "prepared",
            "candidate": candidate,
            "authority_reference": str(tmp_path / "missing-authority.json"),
        }),
    )
    server = LauncherTransitionServer(tmp_path)
    try:
        refusal = _refused_exchange(server, {
            "version": 1,
            "action": "resume",
            "request_id": "control-missing-authority",
        })
    finally:
        server.close()
    assert refusal.code == "deployment_authority_required"
    assert refusal.safe_message == "current signed activation authority is required"


@pytest.mark.parametrize("authority_kind", ["oversized", "symlink"])
def test_running_launcher_resume_refuses_unsafe_retained_authority(
    tmp_path: Path, monkeypatch, authority_kind: str,
) -> None:
    authority = tmp_path / "authority.json"
    if authority_kind == "oversized":
        authority.write_bytes(b" " * (MAX_CONTROL_BYTES + 1))
    else:
        target = tmp_path / "authority-target.json"
        target.write_text('{"manifest_id":"authority-2"}', encoding="utf-8")
        authority.symlink_to(target)
    candidate = cast(dict, {
        "request_id": "control-unsafe-authority",
        "workspace_root": str(tmp_path.resolve()),
    })
    monkeypatch.setattr(
        "cascade.workspace.transition_control.read_supervisor_transition",
        lambda _root: cast(TransitionRecord, {
            "request_id": "control-unsafe-authority",
            "stage": "prepared",
            "candidate": candidate,
            "authority_reference": str(authority),
        }),
    )
    server = LauncherTransitionServer(tmp_path)
    try:
        refusal = _refused_exchange(server, {
            "version": 1,
            "action": "resume",
            "request_id": "control-unsafe-authority",
        })
    finally:
        server.close()
    assert refusal.code == "deployment_authority_required"
    assert refusal.safe_message == "current signed activation authority is required"


def test_running_launcher_requires_retained_authority_for_explicit_recovery(
    tmp_path: Path, monkeypatch,
) -> None:
    recipe = tmp_path / "working.json"
    recipe.write_text('{"version":1}', encoding="utf-8")
    authority = tmp_path / "authority.json"
    authority.write_text('{"manifest_id":"recovery-authority"}', encoding="utf-8")
    record = cast(TransitionRecord, {
        "request_id": "failed-1",
        "last_working_recipe": {
            "reference": str(recipe),
            "content_digest": "d" * 64,
            "authority_reference": str(authority),
        },
    })
    monkeypatch.setattr(
        "cascade.workspace.transition_control.read_supervisor_transition", lambda _root: record
    )
    prepared = cast(dict, {
        "request_id": "recovery-placeholder", "workspace_root": str(tmp_path.resolve())
    })
    monkeypatch.setattr(
        "cascade.workspace.transition_control.prepare_candidate",
        lambda *args, **kwargs: {**prepared, "request_id": kwargs["request_id"]},
    )
    server = LauncherTransitionServer(tmp_path)
    try:
        request = _exchange(server, {
            "version": 1, "action": "recover", "request_id": "failed-1"
        })
    finally:
        server.close()
    assert request.recovery_from_request_id == "failed-1"
    assert request.authority == {"manifest_id": "recovery-authority"}


@pytest.mark.parametrize("action", ["resume", "recover"])
def test_running_launcher_returns_typed_bounded_refusal_for_missing_request(
    tmp_path: Path, action: str,
) -> None:
    server = LauncherTransitionServer(tmp_path)
    try:
        refusal = _refused_exchange(server, {
            "version": 1, "action": action, "request_id": "missing-request"
        })
    finally:
        server.close()
    assert refusal.code == "request_identity_conflict"
    assert refusal.safe_message == "persisted transition request is unavailable"


def test_running_launcher_returns_missing_rollback_authority_without_receipt(
    tmp_path: Path, monkeypatch,
) -> None:
    monkeypatch.setattr(
        "cascade.workspace.transition_control.read_supervisor_transition",
        lambda _root: cast(TransitionRecord, {
            "request_id": "failed-without-recipe", "last_working_recipe": None
        }),
    )
    server = LauncherTransitionServer(tmp_path)
    try:
        refusal = _refused_exchange(server, {
            "version": 1,
            "action": "recover",
            "request_id": "failed-without-recipe",
        })
    finally:
        server.close()
    assert refusal.code == "rollback_authority_required"
    assert refusal.safe_message == "no verified working recipe is retained"
