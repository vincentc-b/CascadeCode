"""Supervisor readiness projection (feat_012_001 / task_012_001_001)."""

from __future__ import annotations

from pathlib import Path
import json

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
