"""Supervisor readiness projection (feat_012_001 / task_012_001_001)."""

from __future__ import annotations

from pathlib import Path
import json
import socket

import pytest

from cascade.workspace.supervisor_readiness import (
    observe_startup_phase,
    project_supervisor_health,
    read_supervisor_health_projection,
    record_loop_success,
    reset_supervisor_readiness_for_tests,
    snapshot_readiness_evidence,
    supervisor_health_http_payload,
)
from cascade.workspace.supervisor_status import utc_now_iso


@pytest.fixture(autouse=True)
def _clear_readiness_evidence() -> None:
    reset_supervisor_readiness_for_tests()
    yield
    reset_supervisor_readiness_for_tests()


def test_projection_separates_http_liveness_from_automation_readiness() -> None:
    now = utc_now_iso()
    status = {
        "state": "serving",
        "worker_pid": 99,
        "restart_count": 0,
        "last_error": None,
        "next_action": None,
        "trunk_lock_warning": None,
        "since": now,
        "updated_at": now,
    }
    evidence = snapshot_readiness_evidence()
    payload = project_supervisor_health(status, evidence, http_serving=True)
    assert payload is not None
    assert payload["http"]["live"] is True
    assert payload["automation"]["ready"] is False
    assert payload["state"] == "serving"
    assert "watchdog:no_success_yet" in payload["automation"]["degraded_reasons"]


def test_automation_becomes_ready_when_loops_and_phase_are_satisfied() -> None:
    observe_startup_phase("ready")
    record_loop_success("watchdog", at="2026-01-01T00:00:01+00:00")
    record_loop_success("reconciliation", at="2026-01-01T00:00:02+00:00")
    evidence = snapshot_readiness_evidence()
    payload = project_supervisor_health(None, evidence, http_serving=True)
    assert payload is not None
    assert payload["http"]["live"] is True
    assert payload["automation"]["ready"] is True
    assert payload["automation"]["degraded_reasons"] == []
    assert payload["loops"]["watchdog"]["last_success_at"] is not None


def test_supervisor_degraded_state_surfaces_actionable_reason() -> None:
    now = utc_now_iso()
    status = {
        "state": "degraded",
        "worker_pid": None,
        "restart_count": 5,
        "last_error": {"message": "worker unavailable"},
        "next_action": "Fix worker startup",
        "trunk_lock_warning": None,
        "since": now,
        "updated_at": now,
    }
    payload = project_supervisor_health(
        status,
        snapshot_readiness_evidence(),
        http_serving=True,
    )
    assert payload is not None
    assert payload["automation"]["ready"] is False
    assert "supervisor:degraded" in payload["automation"]["degraded_reasons"]


def test_read_projection_is_side_effect_free_on_board(tmp_path: Path) -> None:
    from tests.support import add_doc, make_repo

    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    before = sorted(p.name for p in (root / "docs").rglob("*.md"))
    _ = read_supervisor_health_projection(root, http_serving=False)
    after = sorted(p.name for p in (root / "docs").rglob("*.md"))
    assert before == after


def test_http_projection_bounds_and_hides_private_runtime_evidence(
    tmp_path: Path,
) -> None:
    from cascade.workspace.supervisor_readiness import record_loop_error

    record_loop_error(
        "watchdog",
        code="bounded_failure",
        message="diagnostic-" + "z" * 1000,
    )
    transition = tmp_path / ".cascade" / "supervisor_transition.json"
    transition.parent.mkdir(parents=True)
    transition.write_text('{"version":99,"secret":"do-not-expose"}', encoding="utf-8")
    now = utc_now_iso()
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        status={
            "state": "serving",
            "worker_pid": 22,
            "restart_count": 0,
            "last_error": {"stderr_tail": "x" * 9000},
            "next_action": None,
            "trunk_lock_warning": "/private/product/.git/index.lock",
            "since": now,
            "updated_at": now,
            "runtime_identity": {
                "worker_pid": 21,
                "process_start_id": "stale-process",
                "capability_generation": "generation",
                "installed_source_root": "/private/site-packages",
                "authority_manifest_id": "secret-authority",
            },
            "protocol_offer": {
                "version": 1,
                "startup_versions": [1],
                "source_generation": "launcher-generation",
                "protocol_generation": "protocol-generation",
                "import_root": "/private/import-root",
            },
        },
    )

    serialized = json.dumps(payload)
    assert "/private/" not in serialized
    assert "secret-authority" not in serialized
    assert "do-not-expose" not in serialized
    assert "stderr_tail" not in serialized
    assert "z" * 300 not in serialized
    assert payload["trunk_lock_warning"] == "present"
    assert payload["operator_upgrade"]["state"] == "unavailable"
    assert payload["operator_upgrade"]["reason"] == "transition_corrupt"
    assert payload["operator_upgrade"]["current"]["worker"] is None
    assert payload["admission"]["deployment_verified"] is False
    assert len(json.dumps(payload, separators=(",", ":")).encode("utf-8")) <= 16 * 1024


def _verified_serving_status() -> dict[str, object]:
    now = utc_now_iso()
    return {
        "state": "serving",
        "worker_pid": 22,
        "restart_count": 0,
        "last_error": None,
        "next_action": None,
        "trunk_lock_warning": None,
        "since": now,
        "updated_at": now,
        "runtime_identity": {
            "worker_pid": 22,
            "process_start_id": "linux:boot-1:22:1",
            "host_process_start_id": "linux:boot-1:22:1",
            "host_verified_at": now,
            "capability_generation": "capability-1",
            "verified": True,
        },
    }


@pytest.mark.parametrize(
    ("journal_bytes", "active_observation", "expected_reason"),
    [
        pytest.param(b"{", False, "transition_corrupt", id="malformed"),
        pytest.param(
            b'{"version":99}', False, "transition_corrupt", id="unsupported-schema"
        ),
        pytest.param(None, True, "transition_missing", id="missing-active-transition"),
    ],
)
def test_invalid_active_transition_downgrades_verification_without_mutating_evidence(
    tmp_path: Path,
    journal_bytes: bytes | None,
    active_observation: bool,
    expected_reason: str,
) -> None:
    from cascade.workspace.degraded_responder import serve_one_degraded_request
    from cascade.workspace.supervisor_transition import transition_path

    path = transition_path(tmp_path)
    if journal_bytes is not None:
        path.parent.mkdir(parents=True)
        path.write_bytes(journal_bytes)
    status = _verified_serving_status()
    if active_observation:
        status["upgrade_process_observation"] = {"version": 1}
    before_files = sorted(
        candidate.relative_to(tmp_path)
        for candidate in tmp_path.rglob("*")
        if candidate.is_file()
    )
    before_journal = path.read_bytes() if path.exists() else None

    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        status=status,  # type: ignore[arg-type]
        admission={
            "transport_ready": True,
            "host_observed": True,
            "deployment_verified": True,
            "work_admitted": True,
        },
    )

    assert payload["operator_upgrade"]["state"] == "unavailable"
    assert payload["operator_upgrade"]["reason"] == expected_reason
    assert (
        payload["operator_upgrade"]["safe_next_step"]
        == "inspect_transition_evidence"
    )
    assert payload["admission"]["deployment_verified"] is False
    assert payload["runtime_identity"]["deployment_verified"] is False
    assert payload["runtime_identity"]["verified"] is False

    client, server = socket.socketpair()
    try:
        client.sendall(b"GET /api/health HTTP/1.1\r\nHost: localhost\r\n\r\n")
        serve_one_degraded_request(server, workspace_root=tmp_path, status=status)  # type: ignore[arg-type]
        response = client.recv(64 * 1024)
    finally:
        client.close()
        server.close()
    head, body = response.split(b"\r\n\r\n", 1)
    assert head.startswith(b"HTTP/1.1 503 Service Unavailable")
    degraded = json.loads(body)
    assert degraded["operator_upgrade"]["state"] == "unavailable"
    assert degraded["operator_upgrade"]["reason"] == expected_reason
    assert (
        degraded["operator_upgrade"]["safe_next_step"]
        == "inspect_transition_evidence"
    )
    assert degraded["admission"]["deployment_verified"] is False
    assert degraded["runtime_identity"]["deployment_verified"] is False
    assert (path.read_bytes() if path.exists() else None) == before_journal
    assert sorted(
        candidate.relative_to(tmp_path)
        for candidate in tmp_path.rglob("*")
        if candidate.is_file()
    ) == before_files


def test_no_transition_preserves_independently_verified_local_start(tmp_path: Path) -> None:
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        status=_verified_serving_status(),  # type: ignore[arg-type]
        admission={
            "transport_ready": True,
            "host_observed": True,
            "deployment_verified": True,
            "work_admitted": True,
        },
    )

    assert payload["operator_upgrade"]["reason"] == "no_transition"
    assert payload["admission"]["deployment_verified"] is True
    assert payload["runtime_identity"]["deployment_verified"] is True


def test_status_read_rejects_oversize_and_excessive_nesting(tmp_path: Path) -> None:
    from cascade.workspace.supervisor_status import read_supervisor_status, status_path

    path = status_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"{" + b" " * (64 * 1024) + b"}")
    assert read_supervisor_status(tmp_path) is None
    nested: object = "leaf"
    for _ in range(9):
        nested = {"child": nested}
    path.write_text(json.dumps(nested), encoding="utf-8")
    assert read_supervisor_status(tmp_path) is None


def test_active_transition_does_not_promote_saved_stage_without_fresh_pair_tuple(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.workspace.supervisor_transition as transitions

    monkeypatch.setattr(
        transitions,
        "read_supervisor_transition_projection",
        lambda _root: {
            "version": 1,
            "sequence": 7,
            "request_id": "upgrade-7",
            "current_identity": None,
            "candidate_identity": "a" * 64,
            "candidate_launcher_identity": "a" * 64,
            "candidate_worker_identity": "a" * 64,
            "candidate_capability_generation": "capability-7",
            "candidate_digest": "a" * 64,
            "stage": "verified",
            "compatibility": {"decision": "worker_only"},
            "remaining_activation_starts": 1,
            "outage_state": "admission_closed",
            "safe_next_step": "none",
        },
    )
    now = utc_now_iso()
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        status={
            "state": "serving",
            "worker_pid": None,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
        },
    )
    upgrade = payload["operator_upgrade"]
    assert upgrade["sequence"] == 7
    assert upgrade["stage"] == "verified"
    assert upgrade["candidate"] == {"launcher": None, "worker": None}
    assert upgrade["state"] == "unavailable"
    assert upgrade["reason"] in {
        "process_identity_incomplete",
        "process_observation_unavailable",
    }


def test_fresh_generation_bound_pair_observation_projects_available(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.workspace.supervisor_transition as transitions

    digest = "a" * 64
    worker_digest = "b" * 64
    challenge = "c" * 32
    incarnation = "d" * 32
    launcher_start = "linux:boot-1:101:11"
    worker_start = "linux:boot-1:202:22"
    projection = {
        "version": 1,
        "sequence": 6,
        "request_id": "upgrade-6",
        "candidate_identity": digest,
        "candidate_digest": digest,
        "stage": "admission_acknowledged",
        "compatibility": {"decision": "worker_only"},
        "remaining_activation_starts": 2,
        "outage_state": None,
        "safe_next_step": "none",
    }
    record = {
        **projection,
        "writer_fence": {
            "generation": 4,
            "launcher_incarnation": incarnation,
            "exec_challenge": challenge,
        },
    }
    monkeypatch.setattr(
        transitions, "read_supervisor_transition_projection", lambda _root: projection
    )
    monkeypatch.setattr(transitions, "read_supervisor_transition", lambda _root: record)
    now = utc_now_iso()
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        admission={
            "transport_ready": True,
            "host_observed": True,
            "deployment_verified": True,
            "work_admitted": True,
            "prerequisite_code": None,
        },
        status={
            "state": "serving",
            "worker_pid": 202,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
            "launcher_pid": 101,
            "launcher_process_start_id": launcher_start,
            "protocol_offer": {
                "source_generation": digest,
                "protocol_generation": "protocol-1",
            },
            "runtime_identity": {
                "worker_pid": 202,
                "process_start_id": worker_start,
                "host_boot_id": "boot-1",
                "installed_source_sha256": worker_digest,
                "capability_generation": "capability-1",
            },
            "upgrade_process_observation": {
                "version": 1,
                "observed_at": now,
                "request_id": "upgrade-6",
                "candidate_digest": digest,
                "sequence": 6,
                "writer_generation": 4,
                "launcher_incarnation": incarnation,
                "exec_challenge": challenge,
                "live_fact_digest": "e" * 64,
                "launcher": {
                    "pid": 101,
                    "boot_id": "boot-1",
                    "process_start_id": launcher_start,
                    "source_digest": digest,
                    "protocol_generation": "protocol-1",
                },
                "worker": {
                    "pid": 202,
                    "boot_id": "boot-1",
                    "process_start_id": worker_start,
                    "source_digest": worker_digest,
                    "capability_generation": "capability-1",
                },
            },
        },
    )
    upgrade = payload["operator_upgrade"]
    assert upgrade["state"] == "available"
    assert upgrade["reason"] is None
    assert upgrade["stage"] == "admission_acknowledged"
    assert upgrade["candidate"] == upgrade["current"]
    assert upgrade["current"]["launcher"]["exec_generation"] == challenge
    assert upgrade["current"]["worker"]["work_admitted"] is True


def test_stale_process_observation_is_unavailable(tmp_path: Path) -> None:
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        status={
            "state": "serving",
            "worker_pid": 42,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": "2020-01-01T00:00:00+00:00",
            "updated_at": "2020-01-01T00:00:00+00:00",
        },
    )
    upgrade = payload["operator_upgrade"]
    assert upgrade["state"] == "unavailable"
    assert upgrade["observed_at"] is None
    assert upgrade["current"] == {"launcher": None, "worker": None}


def test_stale_pair_observation_downgrades_saved_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.workspace.supervisor_transition as transitions

    digest = "a" * 64
    worker_digest = "b" * 64
    now = utc_now_iso()
    projection = {
        "version": 1,
        "sequence": 6,
        "request_id": "upgrade-6",
        "candidate_digest": digest,
        "stage": "admission_acknowledged",
        "compatibility": {"decision": "worker_only"},
        "remaining_activation_starts": 2,
        "outage_state": None,
        "safe_next_step": "none",
    }
    record = {
        **projection,
        "writer_fence": {
            "generation": 4,
            "launcher_incarnation": "d" * 32,
            "exec_challenge": "c" * 32,
        },
    }
    monkeypatch.setattr(
        transitions, "read_supervisor_transition_projection", lambda _root: projection
    )
    monkeypatch.setattr(transitions, "read_supervisor_transition", lambda _root: record)
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        admission={
            "transport_ready": True,
            "host_observed": True,
            "deployment_verified": True,
            "work_admitted": True,
        },
        status={
            "state": "serving",
            "worker_pid": 202,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
            "launcher_pid": 101,
            "launcher_process_start_id": "linux:boot-1:101:11",
            "protocol_offer": {
                "source_generation": digest,
                "protocol_generation": "protocol-1",
            },
            "runtime_identity": {
                "worker_pid": 202,
                "process_start_id": "linux:boot-1:202:22",
                "host_process_start_id": "linux:boot-1:202:22",
                "host_verified_at": now,
                "host_boot_id": "boot-1",
                "installed_source_sha256": worker_digest,
                "capability_generation": "capability-1",
                "verified": True,
            },
            "upgrade_process_observation": {
                "version": 1,
                "observed_at": "2020-01-01T00:00:00+00:00",
                "request_id": "upgrade-6",
                "candidate_digest": digest,
                "sequence": 6,
                "writer_generation": 4,
                "launcher_incarnation": "d" * 32,
                "exec_challenge": "c" * 32,
                "live_fact_digest": "e" * 64,
                "launcher": {},
                "worker": {},
            },
        },
    )

    upgrade = payload["operator_upgrade"]
    assert upgrade["reason"] == "process_observation_stale"
    assert upgrade["current"]["worker"]["work_admitted"] is True
    assert upgrade["current"]["worker"]["deployment_verified"] is False
    assert payload["admission"]["work_admitted"] is True
    assert payload["admission"]["deployment_verified"] is False
    assert payload["runtime_identity"]["deployment_verified"] is False
    assert payload["runtime_identity"]["verified"] is False


def test_degraded_health_does_not_trust_saved_verified_receipt(tmp_path: Path) -> None:
    now = utc_now_iso()
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        error="degraded",
        status={
            "state": "degraded",
            "worker_pid": 42,
            "restart_count": 1,
            "last_error": None,
            "next_action": "inspect worker",
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
            "runtime_identity": {
                "worker_pid": 42,
                "process_start_id": "old-start",
                "host_process_start_id": "old-start",
                "host_verified_at": now,
                "verified": True,
            },
        },
    )

    assert payload["admission"] == {
        "transport_ready": False,
        "host_observed": False,
        "deployment_verified": False,
        "work_admitted": False,
        "prerequisite_code": "work_admission_unavailable",
    }


def test_changed_transition_generation_rejects_observed_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.workspace.supervisor_transition as transitions

    digest = "a" * 64
    projection = {
        "version": 1,
        "sequence": 6,
        "request_id": "upgrade-old",
        "candidate_digest": digest,
        "stage": "admission_acknowledged",
        "compatibility": {"decision": "worker_only"},
        "remaining_activation_starts": 2,
        "outage_state": None,
        "safe_next_step": "none",
    }
    monkeypatch.setattr(
        transitions, "read_supervisor_transition_projection", lambda _root: projection
    )
    monkeypatch.setattr(
        transitions,
        "read_supervisor_transition",
        lambda _root: {
            **projection,
            "sequence": 7,
            "request_id": "upgrade-new",
            "writer_fence": {
                "generation": 4,
                "launcher_incarnation": "d" * 32,
                "exec_challenge": "c" * 32,
            },
        },
    )
    now = utc_now_iso()
    payload = supervisor_health_http_payload(
        tmp_path,
        http_serving=True,
        admission={
            "transport_ready": True,
            "host_observed": True,
            "deployment_verified": True,
            "work_admitted": True,
        },
        status={
            "state": "serving",
            "worker_pid": 202,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
            "upgrade_process_observation": {
                "version": 1,
                "observed_at": now,
                "request_id": "upgrade-new",
                "candidate_digest": digest,
                "sequence": 7,
                "writer_generation": 4,
                "launcher_incarnation": "d" * 32,
                "exec_challenge": "c" * 32,
                "live_fact_digest": "e" * 64,
                "launcher": {},
                "worker": {},
            },
        },
    )

    assert payload["operator_upgrade"]["state"] == "unavailable"
    assert payload["operator_upgrade"]["reason"] == "transition_generation_changed"
    assert payload["operator_upgrade"]["safe_next_step"] == "refresh_health"


def test_recovery_failure_surfaces_in_projection() -> None:
    from cascade.workspace.supervisor_readiness import (
        record_recovery_enqueued,
        record_recovery_failure,
    )

    record_recovery_enqueued("feat_001")
    record_recovery_failure(
        "feat_001",
        code="background_error",
        message="boom",
        at="2026-01-01T00:00:00+00:00",
    )
    payload = project_supervisor_health(
        None, snapshot_readiness_evidence(), http_serving=True
    )
    assert payload is not None
    assert payload["recovery"]["failures"][0]["work_id"] == "feat_001"
    assert (
        "recovery:feat_001:background_error"
        in payload["automation"]["degraded_reasons"]
    )


def test_recovery_in_flight_does_not_block_automation_ready_alone() -> None:
    from cascade.workspace.supervisor_readiness import (
        note_recovery_turn_finished,
        note_recovery_turn_started,
        record_recovery_enqueued,
    )

    record_recovery_enqueued("feat_001")
    note_recovery_turn_started("feat_001")
    observe_startup_phase("ready")
    record_loop_success("watchdog", at="2026-01-01T00:00:01+00:00")
    record_loop_success("reconciliation", at="2026-01-01T00:00:02+00:00")
    payload = project_supervisor_health(
        None, snapshot_readiness_evidence(), http_serving=True
    )
    assert payload is not None
    assert payload["recovery"]["in_flight"] == 1
    assert payload["automation"]["ready"] is True
    note_recovery_turn_finished("feat_001")
