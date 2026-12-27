from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import time

from cascade.task.execution import (
    execution_view,
    execution_views,
    execution_lease_is_live,
    heartbeat,
    journey_observations_enabled,
    mark_queued,
    mark_awaiting_merge,
    mark_merge_blocked,
    mark_running,
    mark_terminal,
    mark_validation_retry,
    record_dispatch_observation,
    record_stage_observation,
    record_tool_observations,
    stage_activity,
)
from cascade.war_room.serialize import board_view_from_index
from cascade.workspace.c4_render import C4RenderArtifact
from cascade.workspace.c4_scheduler import C4RenderScheduler
from cascade.workspace.integration_worktree import merged_board
from tests.support import add_doc, make_repo


def test_execution_health_is_persisted_and_exposed_on_task_board(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001", status="active")
    add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001", status="active")
    started = datetime(2026, 1, 1, tzinfo=timezone.utc)

    queued = mark_queued("task_001", root=root, now=started)
    assert queued["attempt"] == 1
    assert execution_view("task_001", root=root, now=started)["health"] == "queued"
    assert execution_view(
        "task_001", root=root, now=started + timedelta(minutes=3)
    )["health"] == "stale"

    mark_running("task_001", root=root, now=started)
    assert execution_view("task_001", root=root, now=started + timedelta(seconds=30))["health"] == "healthy"
    assert execution_view("task_001", root=root, now=started + timedelta(minutes=3))["health"] == "stale"

    heartbeat("task_001", root=root, now=started + timedelta(minutes=3))
    assert execution_view("task_001", root=root, now=started + timedelta(minutes=3))["health"] == "healthy"

    payload = board_view_from_index(merged_board(root), root=root)
    item = payload["tasks"]["2_active"][0]
    assert item["execution"]["phase"] == "running"
    assert item["execution"]["health"] == "stale"  # the fixture timestamp is intentionally old

    recovery = item["recovery"]
    assert recovery["phase"] == "running"
    assert recovery["reason"] == "in_progress"
    assert recovery["attempt_count"] == 1
    assert isinstance(recovery["owner"], int)
    assert recovery["affected"] == {"branch": "task/task_001"}
    assert recovery["next_safe_step"] == "Wait for the original execution path to report progress."
    assert recovery["terminal_blocker"] == {"retryable": False}
    assert recovery["action"] == "none"

    mark_terminal("task_001", "failed", root=root, error="tests_red", now=started)
    failed = execution_view("task_001", root=root, now=started)
    assert failed["phase"] == "terminal"
    assert failed["health"] == "failed"
    assert failed["last_error"] == "tests_red"


def test_revising_undispatched_task_preserves_backlog_execution_health(tmp_path: Path) -> None:
    from cascade.feature.recovery import revise_task

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001", status="active")
    task = add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001")

    assert revise_task(
        "task_001",
        task.body + "\nRefined implementation scope.\n",
        feature_id="feat_001",
        root=root,
    )
    item = board_view_from_index(merged_board(root), root=root)["tasks"]["1_backlog"][0]
    view = execution_view("task_001", root=root)
    assert item["status"] == "backlog"
    assert item["execution"]["health"] == view["health"] == "idle"
    assert item["execution"]["attempt_history"] == []
    assert view["health"] == "idle"
    assert view["heartbeat_age_seconds"] is None
    assert "phase" not in view
    assert len(view["contract_revisions"]) == 1

    queued_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    mark_queued("task_001", root=root, now=queued_at)
    assert execution_view("task_001", root=root, now=queued_at)["health"] == "queued"
    stale = execution_view("task_001", root=root, now=queued_at + timedelta(minutes=3))
    assert stale["health"] == "stale"
    assert stale["contract_revisions"] == view["contract_revisions"]


def test_execution_views_reads_sidecar_once(tmp_path: Path, monkeypatch) -> None:
    root = make_repo(tmp_path, git=False)
    mark_queued("task_001", root=root)
    mark_queued("task_002", root=root)

    import cascade.task.execution as execution

    calls = 0
    real_read = execution._read

    def counting_read(repo: Path):
        nonlocal calls
        calls += 1
        return real_read(repo)

    monkeypatch.setattr(execution, "_read", counting_read)
    views = execution_views({"task_001", "task_002"}, root=root)

    assert calls == 1
    assert views["task_001"]["health"] == "queued"
    assert views["task_002"]["health"] == "queued"


def test_merge_states_remain_actionable_after_heartbeat_expires(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001", status="active")
    add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001", status="active")
    started = datetime(2026, 1, 1, tzinfo=timezone.utc)
    mark_queued("task_001", root=root, now=started)
    mark_running("task_001", root=root, now=started)
    mark_awaiting_merge("task_001", root=root, now=started)
    awaiting = execution_view("task_001", root=root, now=started + timedelta(hours=1))
    assert awaiting["health"] == "awaiting_merge"
    assert awaiting["owner_pid"] is None

    kwargs = dict(
        root=root, reason="branch_conflict", conflict_paths=("cascade/workspace/worker.py",),
        source_sha="source1", target_sha="target1", now=started,
    )
    assert mark_merge_blocked("task_001", **kwargs)
    assert not mark_merge_blocked("task_001", **kwargs)
    blocked = execution_view("task_001", root=root, now=started + timedelta(hours=1))
    assert blocked["health"] == "merge_blocked"
    assert blocked["merge_blocker"]["conflict_paths"] == ["cascade/workspace/worker.py"]
    item = board_view_from_index(merged_board(root), root=root)["tasks"]["2_active"][0]
    assert item["execution"]["merge_blocker"] == blocked["merge_blocker"]

    mark_terminal("task_001", "succeeded", root=root)
    assert "merge_blocker" not in execution_view("task_001", root=root)


def test_new_queue_attempt_increments_and_clears_terminal_error(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    mark_queued("task_001", root=root)
    mark_terminal("task_001", "failed", root=root, error="boom")
    second = mark_queued("task_001", root=root)
    assert second["attempt"] == 2
    assert second["phase"] == "queued"
    assert second["last_error"] is None


def test_validation_failure_count_is_durable_and_reset_by_new_dispatch(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    mark_queued("task_001", root=root)
    assert mark_validation_retry("task_001", "tests_not_run", root=root) == 1
    assert mark_validation_retry("task_001", "tests_red", root=root) == 2
    assert execution_view("task_001", root=root)["validation_failures"] == 2

    next_dispatch = mark_queued("task_001", root=root)
    assert next_dispatch["attempt"] == 2
    assert next_dispatch["validation_failures"] == 0


def test_running_lease_requires_fresh_heartbeat(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    started = datetime.now(timezone.utc)
    mark_queued("task_001", root=root, now=started)
    record = mark_running("task_001", root=root, now=started)
    assert record["owner_pid"] is not None
    assert execution_lease_is_live("task_001", root=root, now=started + timedelta(seconds=30))
    assert not execution_lease_is_live("task_001", root=root, now=started + timedelta(minutes=3))


def test_fresh_lease_fences_restart_even_when_owner_pid_is_dead(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    started = datetime.now(timezone.utc)
    mark_queued("task_001", root=root, now=started)
    mark_running("task_001", root=root, now=started)
    path = root / ".cascade" / "executions.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["executions"]["task_001"]["owner_pid"] = 999_999_999
    payload["executions"]["task_001"]["owner_start_token"] = "dead-owner"
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert execution_lease_is_live("task_001", root=root, now=started + timedelta(seconds=30))
    assert not execution_lease_is_live("task_001", root=root, now=started + timedelta(minutes=3))


def test_validation_activity_is_attempt_scoped_and_cleared_on_failure(tmp_path):
    from cascade.task.execution import validation_activity

    root = make_repo(tmp_path, git=False)
    mark_running("task_001", root=root)
    try:
        with validation_activity("task_001", root=root):
            assert execution_view("task_001", root=root)["validation_started_at"]
            raise OSError("check interrupted")
    except OSError:
        pass
    after = execution_view("task_001", root=root)
    assert "validation_started_at" not in after
    assert after["last_validation_seconds"] >= 0
    with validation_activity("task_001", root=root):
        mark_terminal("task_001", "failed", root=root)
        mark_queued("task_001", root=root)
    assert "last_validation_seconds" not in execution_view("task_001", root=root)


def test_attempt_timing_survives_retry_and_rejects_late_session(tmp_path):
    import time
    from cascade.task.execution import validation_activity
    from cascade.workspace.in_flight_turn_watchdog import swe_task_turn_context

    root = make_repo(tmp_path, git=False)
    queued = mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    with swe_task_turn_context("task_001", root=root, provider="fake", model_id="scripted"):
        with validation_activity("task_001", root=root, preflight_started=time.monotonic() - 1):
            pass
    mark_validation_retry("task_001", "tests_red", root=root)
    row = execution_view("task_001", root=root)
    assert row["provider_configuration_fingerprint_source"] == "swe_turn_configuration_v1"
    assert len(row["provider_configuration_fingerprint"]) == 64
    assert row["first_queued_at"] == queued["queued_at"]
    assert row["session_count"] == row["validation_count"] == 1
    assert row["session_seconds"] >= row["validation_seconds"]
    assert row["validation_preflight_seconds"] >= 1
    mark_running("task_001", root=root)
    with swe_task_turn_context("task_001", root=root, provider="fake", model_id="repair"):
        mark_terminal("task_001", "failed", root=root)
        mark_queued("task_001", root=root)
    next_run = execution_view("task_001", root=root)
    assert "session_seconds" not in next_run
    assert next_run["attempt_history"][-1]["session_count"] == 1
    assert next_run["attempt_history"][-1]["provider_configuration_fingerprint_source"] == (
        "mixed_swe_turn_configurations"
    )


def test_stage_observations_are_bounded_attributed_and_attempt_fenced(tmp_path):
    root = make_repo(tmp_path, git=False)
    record_dispatch_observation("task_001", root=root, elapsed_seconds=0.01, eligible=True)
    first = mark_queued("task_001", root=root)
    assert first["stage_observations"][0]["stage"] == "eligibility"
    assert first["stage_observations"][0]["attempt_id"] == first["attempt_id"]
    for index in range(70):
        assert record_stage_observation(
            "task_001", "tool_command", root=root,
            source="cascade.task.execution.record_stage_observation",
            quality="measured", overlap_group="session",
            elapsed_seconds=index / 1000, expected_attempt=first["attempt"],
            expected_attempt_id=first["attempt_id"],
        )
    assert len(execution_view("task_001", root=root)["stage_observations"]) == 64
    mark_terminal("task_001", "failed", root=root)
    second = mark_queued("task_001", root=root)
    assert not record_stage_observation(
        "task_001", "provider_outside_tools", root=root,
        source="cascade.agent.provider_metering.settle_provider_stage",
        quality="measured", overlap_group="session", elapsed_seconds=1,
        expected_attempt=first["attempt"], expected_attempt_id=first["attempt_id"],
    )
    assert second["attempt_id"] != first["attempt_id"]
    assert len(execution_view("task_001", root=root).get("stage_observations", [])) <= 1


def test_disabled_journey_observations_preserve_lifecycle_failure_and_restart(
    tmp_path: Path, monkeypatch,
) -> None:
    from cascade.agent.provider_metering import begin_provider_stage
    from cascade.task.execution import validation_activity
    from cascade.workspace.in_flight_turn_watchdog import swe_task_turn_context

    root = make_repo(tmp_path, git=False)
    assert journey_observations_enabled({})
    assert journey_observations_enabled({"CASCADE_TASK_JOURNEY_OBSERVATIONS": "enabled"})
    assert not journey_observations_enabled(
        {"CASCADE_TASK_JOURNEY_OBSERVATIONS": "disabled"}
    )
    monkeypatch.setenv("CASCADE_TASK_JOURNEY_OBSERVATIONS", "disabled")

    record_dispatch_observation(
        "task_001", root=root, elapsed_seconds=0.01, eligible=True
    )
    first = mark_queued("task_001", root=root)
    running = mark_running("task_001", root=root)
    assert running["attempt_id"] == first["attempt_id"]
    with swe_task_turn_context(
        "task_001", root=root, provider="fake", model_id="scripted"
    ):
        assert begin_provider_stage() is None
    assert not record_stage_observation(
        "task_001", "session", root=root,
        source="cascade.task.execution.record_stage_observation",
        quality="measured", overlap_group="swe_session", elapsed_seconds=0.01,
        expected_attempt=first["attempt"], expected_attempt_id=first["attempt_id"],
    )
    assert not record_tool_observations(
        "task_001", root=root, expected_attempt=first["attempt"],
        expected_attempt_id=first["attempt_id"], tool_elapsed_seconds=0.01,
        persistence_elapsed_seconds=0.001,
    )
    with validation_activity("task_001", root=root):
        pass
    try:
        with stage_activity(
            "task_001", "git", root=root,
            source="cascade.task.git_tools.swe_commit", overlap_group="tool_command",
        ):
            raise OSError("delivery failure")
    except OSError:
        pass
    mark_awaiting_merge("task_001", root=root)
    mark_terminal("task_001", "failed", root=root, error="delivery_failure")
    failed = execution_view("task_001", root=root)
    assert failed["phase"] == "terminal"
    assert failed["validation_count"] == 1
    assert "stage_observations" not in failed
    assert "stage_aggregates" not in failed
    assert "dispatch_observations" not in failed

    second = mark_queued("task_001", root=root)
    assert second["attempt"] == first["attempt"] + 1
    assert second["attempt_id"] != first["attempt_id"]
    assert second["attempt_history"][-1]["last_error"] == "delivery_failure"

    monkeypatch.setenv("CASCADE_TASK_JOURNEY_OBSERVATIONS", "enabled")
    assert not record_stage_observation(
        "task_001", "session", root=root,
        source="cascade.task.execution.record_stage_observation",
        quality="measured", overlap_group="swe_session", elapsed_seconds=0.01,
        expected_attempt=first["attempt"], expected_attempt_id=first["attempt_id"],
    )
    assert record_stage_observation(
        "task_001", "session", root=root,
        source="cascade.task.execution.record_stage_observation",
        quality="measured", overlap_group="swe_session", elapsed_seconds=0.01,
        expected_attempt=second["attempt"], expected_attempt_id=second["attempt_id"],
    )


def test_long_tool_journey_retains_core_stage_anchors_and_counts_through_restart(tmp_path):
    root = make_repo(tmp_path, git=False)
    record_dispatch_observation("task_001", root=root, elapsed_seconds=0.01, eligible=True)
    attempt = mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    for stage, source in (
        ("session", "cascade.task.execution.record_stage_observation"),
        ("provider_turn", "cascade.agent.provider_metering.settle_provider_stage"),
    ):
        assert record_stage_observation(
            "task_001", stage, root=root, source=source,
            quality="measured", overlap_group="swe_session", elapsed_seconds=0.01,
            expected_attempt=attempt["attempt"],
            expected_attempt_id=attempt["attempt_id"],
        )
    for _ in range(40):
        assert record_tool_observations(
            "task_001", root=root, expected_attempt=attempt["attempt"],
            expected_attempt_id=attempt["attempt_id"], tool_elapsed_seconds=0.01,
            persistence_elapsed_seconds=0.001,
        )

    terminal = mark_terminal("task_001", "succeeded", root=root)
    stages = {row["stage"] for row in terminal["stage_observations"]}
    assert {
        "eligibility", "queue_recovery", "session", "provider_turn",
        "tool_command", "wrapper_persistence",
    } <= stages
    assert len(terminal["stage_observations"]) == 64
    assert terminal["stage_aggregates"]["tool_command"]["observation_count"] == 40
    assert terminal["stage_aggregates"]["wrapper_persistence"]["observation_count"] == 40
    assert terminal["stage_aggregates"]["tool_command"]["overlap_groups"] == [
        "tool_invocation"
    ]

    restarted = mark_queued("task_001", root=root)
    prior = restarted["attempt_history"][-1]
    assert prior["attempt_id"] == attempt["attempt_id"]
    assert {row["stage"] for row in prior["stage_observations"]} >= stages
    assert prior["stage_aggregates"]["tool_command"]["observation_count"] == 40


def test_stage_activity_records_interrupted_interval_and_unknown_sessionless_stage(tmp_path):
    root = make_repo(tmp_path, git=False)
    current = mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    try:
        with stage_activity(
            "task_001", "git", root=root,
            source="cascade.task.git_tools.swe_commit", overlap_group="local_io",
        ):
            raise OSError("interrupted")
    except OSError:
        pass
    assert record_stage_observation(
        "task_001", "session", root=root,
        source="cascade.task.execution.record_stage_observation",
        quality="unknown", overlap_group="session", elapsed_seconds=None,
        expected_attempt=current["attempt"], expected_attempt_id=current["attempt_id"],
        reason="sessionless_recovery",
    )
    rows = execution_view("task_001", root=root)["stage_observations"]
    assert rows[-2]["stage"] == "git" and rows[-2]["quality"] == "measured"
    assert rows[-2]["reason"] == "interrupted"
    assert rows[-1]["elapsed_seconds"] is None
    assert "OSError" not in json.dumps(rows)


def test_review_and_no_render_begin_only_at_awaiting_merge(tmp_path):
    root = make_repo(tmp_path, git=False)
    mark_queued("task_001", root=root)
    running = mark_running("task_001", root=root)
    assert not {
        row["stage"] for row in running["stage_observations"]
    } & {"review_merge_wait", "render"}

    mark_awaiting_merge("task_001", root=root)
    rows = execution_view("task_001", root=root)["stage_observations"]
    review = [row for row in rows if row["stage"] == "review_merge_wait"]
    render = [row for row in rows if row["stage"] == "render"]
    assert review[-1]["quality"] == "unknown"
    assert review[-1]["reason"] == "awaiting_review_or_merge"
    assert render[-1]["quality"] == "unknown"
    assert render[-1]["reason"] == "task_did_not_request_render"

    mark_awaiting_merge("task_001", root=root)
    repeated = execution_view("task_001", root=root)["stage_observations"]
    assert len([row for row in repeated if row["stage"] == "review_merge_wait"]) == 1
    assert len([row for row in repeated if row["stage"] == "render"]) == 1


def test_awaiting_merge_correlates_render_receipt_and_distinguishes_missing_timing(tmp_path):
    root = make_repo(tmp_path, git=False)
    mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    created = time.time()
    ledger = root / ".cascade" / "c4-render-operations.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps({
        "version": 1,
        "operations": {
            "complete": {
                "owner": "task_001", "associations": [], "status": "ready",
                "created_at": created, "updated_at": created + 11.25,
                "attempts": 1,
            }
        },
    }), encoding="utf-8")

    mark_awaiting_merge("task_001", root=root)
    render = [
        row for row in execution_view("task_001", root=root)["stage_observations"]
        if row["stage"] == "render"
    ][-1]
    assert render["quality"] == "estimated"
    assert render["elapsed_seconds"] == 11.25
    assert render["reason"] == "render_ready_scheduler_turnaround"
    assert render["source"] == "cascade.workspace.c4_scheduler.C4RenderScheduler._finish"
    assert render["fingerprint"] == "complete"

    attempt = mark_queued("task_002", root=root)
    mark_running("task_002", root=root)
    for _ in range(40):
        assert record_tool_observations(
            "task_002", root=root, expected_attempt=attempt["attempt"],
            expected_attempt_id=attempt["attempt_id"], tool_elapsed_seconds=0.01,
            persistence_elapsed_seconds=0.001,
        )
    ledger.write_text(json.dumps({
        "version": 1,
        "operations": {
            "queued-render": {
                "operation_id": "queued-render",
                "owner": "task_002", "associations": [], "status": "pending",
                "created_at": time.time(), "updated_at": time.time(), "attempts": 0,
            }
        },
    }), encoding="utf-8")
    mark_awaiting_merge("task_002", root=root)
    pending = [
        row for row in execution_view("task_002", root=root)["stage_observations"]
        if row["stage"] == "render"
    ][-1]
    assert pending["quality"] == "unknown"
    assert pending["reason"] == "render_pending_scheduler_turnaround"
    assert pending["fingerprint"] == "queued-render"

    # Scheduler completion updates the recorded attempt without requiring a
    # second handoff call, even after bounded detail has evicted tool rows.
    scheduler = C4RenderScheduler(root, start_worker=False)
    completed = json.loads(ledger.read_text(encoding="utf-8"))
    operation = completed["operations"]["queued-render"]
    operation.update(
        status="running", attempts=1,
        lease={"worker_id": scheduler._worker_id},
    )
    ledger.write_text(json.dumps(completed), encoding="utf-8")
    scheduler._finish(
        "queued-render",
        C4RenderArtifact(status="ready", closure_digest="fixture"),
    )
    scheduler.close()
    restarted = execution_view("task_002", root=root)
    renders = [
        row for row in restarted["stage_observations"] if row["stage"] == "render"
    ]
    assert len(renders) == 1
    assert renders[0]["quality"] == "estimated"
    assert renders[0]["reason"] == "render_ready_scheduler_turnaround"
    assert restarted["stage_aggregates"]["render"] == {
        "observation_count": 1,
        "quality_counts": {"estimated": 1},
        "overlap_groups": ["render"],
    }
    assert restarted["stage_aggregates"]["tool_command"]["observation_count"] == 40
    assert restarted["stage_aggregates"]["wrapper_persistence"]["observation_count"] == 40

    # Startup reconciliation is idempotent and preserves summaries that can no
    # longer be reconstructed from the 64 retained detail rows.
    C4RenderScheduler(root, start_worker=False).close()
    after_restart = execution_view("task_002", root=root)
    assert after_restart["stage_aggregates"] == restarted["stage_aggregates"]


def test_terminal_render_recovery_updates_original_attempt_after_redispatch(tmp_path):
    root = make_repo(tmp_path, git=False)
    first = mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    created = time.time()
    ledger = root / ".cascade" / "c4-render-operations.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps({
        "version": 1,
        "operations": {
            "terminal-render": {
                "operation_id": "terminal-render", "owner": "task_001",
                "associations": [], "status": "pending", "created_at": created,
                "updated_at": created, "attempts": 0,
            }
        },
    }), encoding="utf-8")
    mark_awaiting_merge("task_001", root=root)
    mark_terminal("task_001", "succeeded", root=root)

    # Model a crash after the scheduler's terminal ledger write but before its
    # execution-ledger callback, then redispatch before scheduler restart.
    completed = json.loads(ledger.read_text(encoding="utf-8"))
    completed["operations"]["terminal-render"].update(
        status="ready", updated_at=created + 3.0, attempts=1,
        task_reconciliation_pending=True,
    )
    ledger.write_text(json.dumps(completed), encoding="utf-8")
    replacement = mark_queued("task_001", root=root)
    assert replacement["attempt_id"] != first["attempt_id"]

    C4RenderScheduler(root, start_worker=False).close()
    recovered = execution_view("task_001", root=root)
    assert not [
        row for row in recovered.get("stage_observations", [])
        if row["stage"] == "render"
    ]
    prior = recovered["attempt_history"][-1]
    render = [row for row in prior["stage_observations"] if row["stage"] == "render"]
    assert len(render) == 1
    assert render[0]["attempt_id"] == first["attempt_id"]
    assert render[0]["quality"] == "estimated"
    assert render[0]["elapsed_seconds"] == 3.0
    assert prior["stage_aggregates"]["render"]["quality_counts"] == {"estimated": 1}


def test_provider_stage_path_is_sessionless_and_rejects_late_completion(tmp_path):
    from cascade.agent.provider_metering import begin_provider_stage, settle_provider_stage
    from cascade.workspace.in_flight_turn_watchdog import (
        record_completed_tool_call,
        swe_task_turn_context,
    )

    root = make_repo(tmp_path, git=False)
    assert begin_provider_stage() is None
    first = mark_queued("task_001", root=root)
    mark_running("task_001", root=root)
    with swe_task_turn_context("task_001", root=root, provider="fake", model_id="scripted"):
        completed = begin_provider_stage()
        assert completed is not None
        settle_provider_stage(completed)
        record_completed_tool_call("task_001", root=root)
        attributed = execution_view("task_001", root=root)["stage_observations"]
        provider = [row for row in attributed if row["stage"] == "provider_turn"][-1]
        tool = [row for row in attributed if row["stage"] == "tool_command"][-1]
        assert provider["quality"] == "measured"
        assert tool["quality"] == "unknown"
        assert tool["reason"] == "provider_reported_completion_without_timing"

        observation = begin_provider_stage()
        assert observation is not None
        mark_terminal("task_001", "failed", root=root)
        second = mark_queued("task_001", root=root)
        settle_provider_stage(observation)

    assert second["attempt_id"] != first["attempt_id"]
    assert not [
        row for row in execution_view("task_001", root=root).get("stage_observations", [])
        if row["stage"] == "provider_turn"
    ]
