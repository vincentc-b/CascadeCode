"""Launcher/worker protocol negotiation and bounded wire parsing."""

from __future__ import annotations

import os
import threading
from pathlib import Path

import pytest

from cascade.workspace import launcher as launcher_module
from cascade.workspace.launcher_protocol import (
    MAX_ENVELOPE_BYTES,
    ProtocolPrerequisite,
    assess_protocol_compatibility,
    build_protocol_offer,
    decode_envelope,
    encode_envelope,
    make_descriptor_envelope,
    make_readiness_envelope,
    parse_descriptor_envelope,
)
from cascade.workspace.worker import parse_launcher_handshake


class _RunningWorker:
    returncode = None

    def poll(self) -> None:
        return None


class _ExitedWorker:
    returncode = 2

    def poll(self) -> int:
        return 2


def test_positive_offer_intersection_allows_worker_only_without_authority() -> None:
    launcher = build_protocol_offer()
    candidate = dict(build_protocol_offer())
    candidate["source_generation"] = "candidate-source"

    decision = assess_protocol_compatibility(launcher, candidate)

    assert decision["decision"] == "worker_only"
    assert decision["prerequisite_code"] is None
    assert decision["deployment_verified"] is False
    assert decision["work_admitted"] is False


def test_unknown_legacy_offer_and_protocol_change_require_full_restart() -> None:
    candidate = build_protocol_offer()
    legacy = assess_protocol_compatibility(None, candidate)
    incompatible = dict(candidate)
    incompatible["protocol_generation"] = "new-protocol"

    assert legacy["decision"] == "full_launcher_required"
    assert legacy["prerequisite_code"] == "legacy_launcher_restart_required"
    changed = assess_protocol_compatibility(candidate, incompatible)
    assert changed["decision"] == "full_launcher_required"
    assert changed["prerequisite_code"] == "protocol_change_requires_launcher_restart"


def test_deterministic_refusal_envelope_survives_worker_exit() -> None:
    launcher_offer = build_protocol_offer()
    candidate = dict(launcher_offer)
    candidate["protocol_generation"] = "new-protocol"
    decision = assess_protocol_compatibility(launcher_offer, candidate)
    body = make_readiness_envelope(
        runtime_identity=None,
        candidate_offer=candidate,
        compatibility=decision,
    )
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, b"ready " + body + b"\n")
        receipt = launcher_module._wait_readiness(
            read_fd, proc=_ExitedWorker(), stop_requested=lambda: False
        )
        assert receipt.compatibility["decision"] == "full_launcher_required"
    finally:
        os.close(read_fd)
        os.close(write_fd)


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (b'{"version":1,"version":1}', "malformed_envelope"),
        (b"\xff", "invalid_utf8"),
        (b"NaN", "malformed_envelope"),
        (b"[" * 20 + b"0" + b"]" * 20, "malformed_envelope"),
        (b"x" * (MAX_ENVELOPE_BYTES + 1), "envelope_oversized"),
    ],
)
def test_bounded_decoder_returns_sanitized_typed_prerequisites(
    raw: bytes, code: str
) -> None:
    with pytest.raises(ProtocolPrerequisite) as raised:
        decode_envelope(raw)
    assert raised.value.code == code
    assert "secret-token" not in raised.value.safe_message


def test_descriptor_rejects_unknown_critical_field() -> None:
    offer = build_protocol_offer()
    raw = encode_envelope(
        {
            "version": 1,
            "kind": "launcher_descriptor",
            "descriptors": {"listen": 1, "readiness": 2, "lock": 3},
            "lock_token": "secret-token",
            "workspace_root": "/tmp/workspace",
            "authority_manifest_id": None,
            "launcher_offer": offer,
            "future_authority": True,
        }
    )
    with pytest.raises(ProtocolPrerequisite) as raised:
        parse_descriptor_envelope(raw)
    assert raised.value.code == "unknown_critical_field"
    assert "secret-token" not in str(raised.value)


def test_worker_validates_versioned_inherited_descriptors(tmp_path: Path) -> None:
    listen_r, listen_w = os.pipe()
    readiness_r, readiness_w = os.pipe()
    lock_r, lock_w = os.pipe()
    try:
        raw = make_descriptor_envelope(
            listen_fd=listen_r,
            readiness_fd=readiness_w,
            lock_fd=lock_r,
            lock_token="lock-token",
            workspace_root=tmp_path,
            authority_manifest_id=None,
            launcher_offer=build_protocol_offer(),
        )
        handshake = parse_launcher_handshake(
            {"CASCADE_SUPERVISOR_DESCRIPTOR": raw.decode("utf-8")}
        )
        assert handshake.listen_fd == listen_r
        assert handshake.workspace_root == str(tmp_path.resolve())
        assert handshake.launcher_offer is not None
    finally:
        for fd in (listen_r, listen_w, readiness_r, readiness_w, lock_r, lock_w):
            os.close(fd)


def test_readiness_slow_partial_input_obeys_absolute_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    read_fd, write_fd = os.pipe()
    monkeypatch.setattr(launcher_module, "READINESS_TIMEOUT_S", 0.01)
    try:
        os.write(write_fd, b"ready {")
        with pytest.raises(ProtocolPrerequisite) as raised:
            launcher_module._wait_readiness(
                read_fd, proc=_RunningWorker(), stop_requested=lambda: False
            )
        assert raised.value.code == "startup_deadline_exceeded"
    finally:
        os.close(read_fd)
        os.close(write_fd)


def test_readiness_rejects_trailing_envelopes() -> None:
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, b"ready\nsecond\n")
        with pytest.raises(ProtocolPrerequisite) as raised:
            launcher_module._wait_readiness(
                read_fd, proc=_RunningWorker(), stop_requested=lambda: False
            )
        assert raised.value.code == "malformed_envelope"
    finally:
        os.close(read_fd)
        os.close(write_fd)


def test_readiness_rejects_oversized_input_without_echoing_it() -> None:
    read_fd, write_fd = os.pipe()
    writer = threading.Thread(
        target=os.write,
        args=(write_fd, b"x" * (MAX_ENVELOPE_BYTES + 1)),
        daemon=True,
    )
    try:
        writer.start()
        with pytest.raises(ProtocolPrerequisite) as raised:
            launcher_module._wait_readiness(
                read_fd, proc=_RunningWorker(), stop_requested=lambda: False
            )
        assert raised.value.code == "envelope_oversized"
        assert "xxxx" not in str(raised.value)
    finally:
        os.close(read_fd)
        os.close(write_fd)
        writer.join(timeout=1)
