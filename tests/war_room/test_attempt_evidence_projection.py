from __future__ import annotations

import json
import socket
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest

from cascade.board.store import list_board
from cascade.task.execution import mark_queued, record_dispatch_observation
from cascade.war_room.serialize import (
    attempt_evidence_detail,
    board_view_from_index,
    project_attempt_evidence,
    task_cohort_projection,
)
from cascade.war_room.server import serve
from tests.support import add_doc, make_repo


def _stamp(offset: int) -> str:
    return (datetime(2026, 12, 27, tzinfo=timezone.utc) + timedelta(seconds=offset)).isoformat()


def _attempt(
    number: int,
    seconds: int | None,
    *,
    outcome: str | None = "succeeded",
    comparable: bool = True,
    stage_quality: str = "measured",
) -> dict[str, object]:
    return {
        "attempt": number,
        "attempt_id": f"attempt-{number}",
        "phase": "terminal" if outcome else "running",
        "outcome": outcome,
        "queued_at": _stamp(number * 100),
        "finished_at": _stamp(number * 100 + seconds) if seconds is not None else None,
        "heartbeat_at": _stamp(number * 100 + (seconds or 1)),
        "comparable": comparable,
        "comparison_fingerprint": "candidate-config",
        "comparison_fingerprint_source": "matched_scenario_v1",
        "stage_observations": [
            {
                "stage": "validation",
                "source": "cascade.task.git_tools.swe_run_tests",
                "quality": stage_quality,
                "overlap_group": "task_elapsed",
                "elapsed_seconds": seconds / 2 if seconds is not None else None,
                "reason": "checks_complete" if seconds is not None else "missing_endpoint",
                "owner": "swe",
                "next_action": "merge" if seconds is not None else "rerun_checks",
                "attempt": number,
                "attempt_id": f"attempt-{number}",
            }
        ],
    }


def test_cohort_statistics_exclude_partial_and_incomparable_but_retain_evidence() -> None:
    executions = {
        "task_001": {
            **_attempt(5, 30),
            "attempt_history": [
                _attempt(1, 10),
                _attempt(2, 20, stage_quality="estimated"),
                _attempt(3, None),
                _attempt(4, 40, comparable=False),
            ],
        },
        "task_002": _attempt(1, 15, outcome=None),
    }

    cohort = task_cohort_projection(["task_001", "task_002"], executions)

    assert cohort["sample_size"] == 3
    assert cohort["missing_data_count"] == 1
    assert cohort["incomplete_count"] == 1
    assert cohort["incomparable_count"] == 1
    assert cohort["median_seconds"] == 20
    assert cohort["p95_seconds"] == 30
    assert cohort["variance_seconds_squared"] == pytest.approx(66.666667)
    assert {row["exclusion_reason"] for row in cohort["attempts"]} >= {
        "missing_elapsed_time",
        "incomplete_or_unsuccessful",
        "incomparable_configuration",
    }
    stage = cohort["stages"]["validation"]
    assert stage["qualities"] == ["estimated", "measured"]
    assert stage["overlap_groups"] == ["task_elapsed"]
    assert stage["overlap_warning"] is False


def test_cohort_requires_explicit_matching_configuration_fingerprints() -> None:
    matching = _attempt(1, 10)
    mixed = _attempt(2, 20)
    mixed["comparison_fingerprint"] = "other-config"
    unknown = _attempt(3, 30)
    unknown.pop("comparison_fingerprint")
    implicit = _attempt(4, 40)
    implicit.pop("comparable")

    cohort = task_cohort_projection(
        ["task_001", "task_002", "task_003", "task_004"],
        {
            "task_001": matching,
            "task_002": mixed,
            "task_003": unknown,
            "task_004": implicit,
        },
    )

    assert cohort["comparison_fingerprint"] == "other-config"
    assert cohort["sample_size"] == 1
    assert cohort["incomparable_count"] == 1
    assert cohort["unknown_configuration_count"] == 2
    assert [row["exclusion_reason"] for row in cohort["attempts"]].count(
        "unknown_configuration"
    ) == 2


def test_equal_provider_settings_do_not_match_different_workloads() -> None:
    short_clean = _attempt(1, 10)
    cold_c4 = _attempt(1, 90)
    for attempt in (short_clean, cold_c4):
        attempt.pop("comparison_fingerprint")
        attempt.pop("comparison_fingerprint_source")
        attempt.pop("comparable")
        attempt["provider_configuration_fingerprint"] = "same-swe-settings"

    cohort = task_cohort_projection(
        ["task_short_clean", "task_cold_c4"],
        {"task_short_clean": short_clean, "task_cold_c4": cold_c4},
    )

    assert cohort["sample_size"] == 0
    assert cohort["unknown_configuration_count"] == 2
    assert cohort["comparison_fingerprint"] is None
    assert cohort["provider_configuration_groups"] == [
        {"fingerprint": "same-swe-settings", "attempt_count": 2}
    ]


def test_stage_statistics_weight_attempts_once_and_report_truncated_detail() -> None:
    repeated = _attempt(1, 10)
    repeated["stage_observations"] = [
        {
            "stage": "validation",
            "quality": "measured",
            "overlap_group": "task_elapsed",
            "elapsed_seconds": value,
        }
        for value in (1, 2, 99)
    ]
    repeated["stage_aggregates"] = {
        "validation": {"observation_count": 8}
    }
    single = _attempt(2, 20)
    single["stage_observations"][0]["elapsed_seconds"] = 10

    stage = task_cohort_projection(
        ["task_001", "task_002"], {"task_001": repeated, "task_002": single}
    )["stages"]["validation"]

    assert stage["measure"] == "per_attempt_observation_median"
    assert stage["sample_size"] == stage["attempt_sample_size"] == 2
    assert stage["median_seconds"] == 6
    assert stage["retained_observation_count"] == 4
    assert stage["observed_observation_count"] == 9
    assert stage["truncated_attempt_count"] == 1


def test_stage_labels_include_truncated_aggregate_metadata() -> None:
    truncated = _attempt(1, 10)
    truncated["stage_aggregates"] = {
        "validation": {
            "observation_count": 4,
            "quality_counts": {"estimated": 3, "measured": 1},
            "overlap_groups": ["task_elapsed", "render"],
        }
    }

    stage = task_cohort_projection(
        ["task_001"], {"task_001": truncated}
    )["stages"]["validation"]

    assert stage["qualities"] == ["estimated", "measured"]
    assert stage["overlap_groups"] == ["render", "task_elapsed"]
    assert stage["observed_observation_count"] == 4
    assert stage["truncated_attempt_count"] == 1


def test_sessionless_refusal_is_projected_then_retained_across_queue_restart(tmp_path) -> None:
    root = make_repo(tmp_path, git=False)
    record_dispatch_observation(
        "task_001", root=root, elapsed_seconds=0.02,
        eligible=False, reason="architecture_proposal_stale",
    )

    from cascade.task.execution import execution_view

    refused = project_attempt_evidence(execution_view("task_001", root=root))
    assert refused is not None
    assert refused["dispatch_observations"][-1] == {
        "stage": "eligibility",
        "source": "cascade.watchdog.dispatch.dispatch_task",
        "quality": "measured",
        "overlap_group": "dispatch",
        "elapsed_seconds": 0.02,
        "reason": "architecture_proposal_stale",
        "owner": "watchdog",
        "next_action": "resolve_dispatch_refusal",
        "eligible": False,
        "observed_at": refused["dispatch_observations"][-1]["observed_at"],
    }
    first = mark_queued("task_001", root=root)
    second = mark_queued("task_001", root=root)
    restarted = project_attempt_evidence(second)
    assert restarted is not None
    assert restarted["dispatch_observations"][-1]["reason"] == "architecture_proposal_stale"
    assert restarted["attempt_history"][-1]["dispatch_observations"][-1]["eligible"] is False
    assert first["stage_observations"][0]["attempt_id"] == first["attempt_id"]


def test_board_projection_uses_one_ledger_read_and_bounds_large_retried_rows(
    tmp_path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    add_doc(
        root, id="feat_001", title="Feature", tier="feature",
        parent="epic_001", status="completed",
    )
    records = {}
    for index in range(60):
        task_id = f"task_{index + 1:03d}"
        add_doc(
            root, id=task_id, title=task_id, tier="task",
            parent="feat_001", status="completed",
        )
        current = _attempt(17, 20 + index)
        current["attempt_history"] = [_attempt(number, 10 + number) for number in range(1, 17)]
        current["stage_observations"] = [
            {
                "stage": "tool_command" if number % 2 else "validation",
                "source": "cascade.task.execution.record_stage_observation",
                "quality": "measured",
                "overlap_group": "task_elapsed",
                "elapsed_seconds": number / 10,
                "attempt": 17,
                "attempt_id": "attempt-17",
            }
            for number in range(64)
        ]
        records[task_id] = current
    state = root / ".cascade"
    state.mkdir(exist_ok=True)
    (state / "executions.json").write_text(
        json.dumps({"version": 2, "executions": records}), encoding="utf-8"
    )

    from cascade.task import execution

    original_read = execution._read
    reads = 0

    def counted_read(path):
        nonlocal reads
        reads += 1
        return original_read(path)

    monkeypatch.setattr(execution, "_read", counted_read)
    full = board_view_from_index(list_board(root), root=root)
    assert reads == 1
    rows = full["tasks"]["3_completed"]
    assert len(rows) == 60
    assert all(len(row["execution"]["attempt_history"]) == 4 for row in rows)
    assert all(len(row["execution"]["stage_observations"]) == 24 for row in rows)
    assert full["task_cohorts"]["feat_001"]["candidate_count"] == 20
    assert full["task_cohorts"]["feat_001"]["truncated"] is True
    assert len(json.dumps(full).encode()) < 750_000

    reads = 0
    focused = board_view_from_index(
        list_board(root), root=root, focused=True,
        epic_id="epic_001", feature_id="feat_001",
    )
    assert reads == 1
    assert focused["task_cohorts"].keys() == {"feat_001"}


def test_attempt_detail_reports_available_missing_stale_and_error(tmp_path, monkeypatch) -> None:
    root = make_repo(tmp_path, git=False)
    state = root / ".cascade"
    state.mkdir(exist_ok=True)
    record = {**_attempt(2, 20), "attempt_history": [_attempt(1, 10)]}
    (state / "executions.json").write_text(
        json.dumps({"version": 2, "executions": {"task_001": record}}), encoding="utf-8"
    )

    available = attempt_evidence_detail(
        "task_001", 1, "attempt-1", root=root
    )
    assert available["state"] == "available"
    assert available["evidence"]["stage_observations"][0]["owner"] == "swe"
    assert available["evidence"]["stage_observations"][0]["next_action"] == "merge"
    assert attempt_evidence_detail(
        "task_001", 1, "wrong-id", root=root
    )["state"] == "stale"
    assert attempt_evidence_detail(
        "task_001", 99, "attempt-99", root=root
    )["state"] == "missing"

    from cascade.task import execution

    monkeypatch.setattr(
        execution, "_read",
        lambda _root: (_ for _ in ()).throw(execution.ExecutionStoreUnavailable("private")),
    )
    error = attempt_evidence_detail("task_001", 1, "attempt-1", root=root)
    assert error == {
        "state": "error", "task_id": "task_001", "attempt": 1,
        "attempt_id": "attempt-1", "error": "execution_evidence_unavailable",
    }


def test_attempt_detail_http_contract_is_read_only(tmp_path) -> None:
    root = make_repo(tmp_path, git=False)
    state = root / ".cascade"
    state.mkdir(exist_ok=True)
    record = _attempt(1, 10)
    ledger = state / "executions.json"
    ledger.write_text(
        json.dumps({"version": 2, "executions": {"task_001": record}}), encoding="utf-8"
    )
    before = ledger.read_bytes()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        query = urllib.parse.urlencode(
            {"task_id": "task_001", "attempt": 1, "attempt_id": "attempt-1"}
        )
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/task-attempt-evidence?{query}"
        ) as response:
            payload = json.load(response)
        assert payload["state"] == "available"
        assert ledger.read_bytes() == before
        assert not (state / "c4-render-operations.json").exists()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_projected_attempt_keeps_stage_attribution_and_drops_process_fields() -> None:
    record = _attempt(1, 10)
    record.update(owner_pid=1234, owner_start_token="secret-ish")
    projection = project_attempt_evidence(record)
    assert projection is not None
    assert "owner_pid" not in projection and "owner_start_token" not in projection
    assert projection["stage_observations"][0]["reason"] == "checks_complete"
