"""Task graph SWE role-turn wiring (task_048)."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import pytest

from cascade.agent.types import RoleResult
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from cascade.board.store import read_doc, write_doc
from cascade.task.graph import (
    clear_task_graph_sessions,
    invoke_tool,
    invoke_role_turn,
    seed_task_role_models,
    set_task_run_role_fn,
)
from cascade.watchdog.model_resolve import resolve_backend
from cascade.task.wiring import clear_task_wiring_state, install_task_wiring
from cascade.task.registry import register_task_tool
from cascade.task.worktree import clear_task_runs, create_task_worktree, get_task_run
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task
from cascade.watchdog.events import read_events
from cascade.watchdog.hooks import clear_hooks
from tests.support import TEST_MODEL_ID, approve_board_feature
from tests.support import add_doc, commit_board, make_repo


@pytest.fixture(autouse=True)
def _isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_hooks()
    now = time.time()
    inventory = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="cursor",
                display_name="Cursor",
                models=tuple(
                    DiscoveredModel(id=model, display_name=model)
                    for model in ("proj-epic", "proj-feature", "proj-task", TEST_MODEL_ID)
                ),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 300, 300),
    )
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.agent.execution_preflight.refresh_provider_inventory", lambda: inventory
    )
    from cascade.workspace.kickoff import kickoff_turn

    monkeypatch.setattr(
        "cascade.workspace.kickoff.kickoff_turn",
        lambda reason: kickoff_turn(reason) if reason.kind == "human_message" else None,
    )
    clear_task_runs()
    clear_task_graph_sessions()
    clear_task_wiring_state()
    yield
    clear_task_runs()
    clear_task_graph_sessions()
    clear_task_wiring_state()
    clear_hooks()


def _board_plain(tmp_path: Path, *, models: bool = True) -> tuple[Path, str]:
    root = make_repo(tmp_path, git=False, models=models)
    task_id = "task_048"
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    add_doc(
        root,
        id=task_id,
        title="Graph wiring",
        tier="task",
        status="active",
        parent="feat_001",
    )
    install_task_wiring(root)
    return root, task_id


def _board_with_worktree(tmp_path: Path) -> tuple[Path, str]:
    root = make_repo(tmp_path, models=True)
    (root / "README.md").write_text("init\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
    task_id = "task_048"
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
    )
    add_doc(
        root,
        id=task_id,
        title="Graph wiring",
        tier="task",
        parent="feat_001",
    )
    install_task_wiring(root)
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_task(task_id, "human", root=root).ok
    if get_task_run(task_id) is None:
        create_task_worktree(
            task_id,
            root=root,
            parent_rev=read_doc(task_id, root=root).meta.parent_rev,
            skills=[],
            base_ref="feat/feat_001",
        )
    task = read_doc(task_id, root=root)
    if task.meta.status == "blocked":
        task.meta.status = "active"
        write_doc(task, root=root)
    return root, task_id


def test_missing_model_id_skips_run_role(tmp_path: Path) -> None:
    root, task_id = _board_plain(tmp_path, models=False)
    called = False

    async def fake(_turn: object) -> RoleResult:
        nonlocal called
        called = True
        return RoleResult(text="nope", status="finished")

    set_task_run_role_fn(fake)
    state = invoke_role_turn(
        task_id,
        {"role": "human", "content": "implement"},
        root=root,
        feature_id="feat_001",
    )
    assert called is False
    assert not [m for m in state["messages"] if m.get("role") == "task_swe"]
    assert any(m.get("role") == "human" for m in state["messages"])


def test_seeded_swe_model_and_source_reach_run_role(tmp_path: Path) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    meta = read_doc(task_id, root=root).meta
    swe = resolve_backend("swe", meta, root=root)
    seed_task_role_models(task_id, swe=swe, root=root, feature_id="feat_001")

    captured: dict[str, str] = {}

    async def fake(turn: object) -> RoleResult:
        from cascade.agent.types import RoleTurn

        assert isinstance(turn, RoleTurn)
        captured["model_id"] = turn.model_id
        captured["prompt"] = turn.prompt
        return RoleResult(text="adapter-reply", status="finished")

    set_task_run_role_fn(fake)
    state = invoke_role_turn(
        task_id,
        {"role": "human", "content": "implement"},
        root=root,
        feature_id="feat_001",
    )
    swe_msg = next(m for m in state["messages"] if m.get("role") == "task_swe")
    assert swe_msg["content"] == "adapter-reply"
    assert captured["model_id"] == "proj-task"
    assert "source: project-tier" in captured["prompt"]


def test_adapter_text_becomes_swe_message(tmp_path: Path) -> None:
    root, task_id = _board_with_worktree(tmp_path)

    async def fake(_turn: object) -> RoleResult:
        return RoleResult(text="adapter-reply", status="finished")

    set_task_run_role_fn(fake)
    state = invoke_role_turn(
        task_id,
        {"role": "human", "content": "implement"},
        root=root,
        feature_id="feat_001",
        model_id=TEST_MODEL_ID,
    )
    swe = next(m for m in state["messages"] if m.get("role") == "task_swe")
    assert swe["content"] == "adapter-reply"


def test_automation_returns_missing_commit_to_feature(tmp_path: Path) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a", encoding="utf-8") as handle:
        handle.write("\n[automation]\nenabled = true\n")

    async def fake(_turn: object) -> RoleResult:
        return RoleResult(text="done", status="finished")

    set_task_run_role_fn(fake)
    invoke_role_turn(
        task_id,
        {"role": "human", "content": "implement"},
        root=root,
        feature_id="feat_001",
        model_id=TEST_MODEL_ID,
    )

    assert read_doc(task_id, root=root).meta.status == "active"
    events, _ = read_events("feat_001", 0, root=root)
    failures = [event for event in events if event.type == "TaskReviewRequested"]
    assert failures[-1].payload["failure"] == "no_task_changes"


def test_finished_provider_does_not_merge_task_already_blocked_by_red_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a", encoding="utf-8") as handle:
        handle.write("\n[automation]\nenabled = true\n")
    run = get_task_run(task_id)
    assert run is not None
    from cascade.task.failure import fail_task

    fail_task(task_id, "tests_red", root=root)
    run.state = "awaiting_merge"

    queued: list[str] = []
    monkeypatch.setattr("cascade.task_rollup.queue_task_merge", lambda task_id, **_kw: queued.append(task_id))
    monkeypatch.setattr("cascade.task.swe_turn.has_deliverable_commit", lambda _run: True)

    from cascade.task.graph import _auto_merge_finished_task

    _auto_merge_finished_task(task_id, root)
    assert queued == []


def test_red_then_green_tests_allow_finished_provider_to_queue_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a", encoding="utf-8") as handle:
        handle.write("\n[automation]\nenabled = true\n")
    from cascade.task.wiring import on_tests_finished

    on_tests_finished(task_id, {"exit_code": 1}, root=root)
    assert read_doc(task_id, root=root).meta.status == "active"
    from cascade.task.graph import _auto_merge_finished_task
    monkeypatch.setattr("cascade.task.swe_turn.has_deliverable_commit", lambda _run: True)
    _auto_merge_finished_task(task_id, root)
    retry_events, _ = read_events(task_id, 0, root=root)
    assert retry_events[-1].type == "TaskValidationRetryRequested"
    assert retry_events[-1].payload["validation_failure"] == 1

    run = get_task_run(task_id)
    assert run is not None
    (run.worktree / "delivery.txt").write_text("implemented\n", encoding="utf-8")
    subprocess.run(["git", "add", "delivery.txt"], cwd=run.worktree, check=True)
    subprocess.run(["git", "commit", "-m", "deliver task"], cwd=run.worktree, check=True, capture_output=True)

    def rev_parse(ref: str) -> str:
        return subprocess.run(
            ["git", "rev-parse", ref], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()

    evidence = {
        "task_id": task_id,
        "deliverable_sha": rev_parse(run.branch),
        "feature_base_sha": rev_parse("feat/feat_001"),
    }
    from cascade.task_rollup import queue_task_merge, queued_delivery_evidence

    queued: list[str] = []

    def capture_queue(value: str, **kwargs: object) -> None:
        queued.append(value)
        queue_task_merge(value, **kwargs)

    monkeypatch.setattr("cascade.task_rollup.queue_task_merge", capture_queue)
    on_tests_finished(task_id, {"exit_code": 0, "final_validation": evidence}, root=root)
    assert queued_delivery_evidence(task_id, root=root) == evidence

    # An MCP subprocess records the test result durably; the supervisor's
    # process-local TaskRun has not seen its state change.
    run.state = "coding"

    monkeypatch.setattr("cascade.task_rollup.retry_pending_task_merges", lambda _root: [])
    _auto_merge_finished_task(task_id, root)
    assert queued and set(queued) == {task_id}


def test_final_red_tests_retry_twice_then_request_feature_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a", encoding="utf-8") as handle:
        handle.write("\n[automation]\nenabled = true\n")
    from cascade.task.wiring import on_tests_finished

    queued: list[str] = []
    monkeypatch.setattr("cascade.task_rollup.queue_task_merge", lambda value, **_kw: queued.append(value))
    monkeypatch.setattr("cascade.task.swe_turn.has_deliverable_commit", lambda _run: True)
    from cascade.task.graph import _auto_merge_finished_task

    from cascade.task.wiring import begin_validation_turn

    for failure in range(1, 4):
        begin_validation_turn(task_id)
        on_tests_finished(task_id, {"exit_code": 1}, root=root)
        _auto_merge_finished_task(task_id, root)
        if failure < 3:
            assert read_doc(task_id, root=root).meta.status == "active"
    assert queued == []
    assert read_doc(task_id, root=root).meta.status == "active"
    events, _ = read_events("feat_001", 0, root=root)
    assert [event for event in events if event.type == "TaskReviewRequested"][-1].payload["failure"] == "tests_red"
    retry_events, _ = read_events(task_id, 0, root=root)
    corrective = [event for event in retry_events if event.type == "TaskValidationRetryRequested"]
    assert [event.payload["validation_failure"] for event in corrective] == [1, 2]


def test_recoverable_tool_error_does_not_block_task(tmp_path: Path) -> None:
    root, task_id = _board_with_worktree(tmp_path)
    _before, offset = read_events("feat_001", 0, root=root)

    def missing_file(**_kwargs: object) -> None:
        raise FileNotFoundError("agent probed the wrong path")

    register_task_tool("probe", missing_file)
    with pytest.raises(FileNotFoundError, match="wrong path"):
        invoke_tool(task_id, "probe", {}, root=root, feature_id="feat_001")

    assert read_doc(task_id, root=root).meta.status == "active"
    events, _ = read_events("feat_001", offset, root=root)
    assert not [event for event in events if event.type == "TaskFailed"]


def test_invoke_tool_attributes_command_and_wrapper_persistence(tmp_path: Path) -> None:
    from cascade.task.execution import execution_view, mark_running

    root, task_id = _board_with_worktree(tmp_path)
    mark_running(task_id, root=root)

    def probe(**_kwargs: object) -> str:
        time.sleep(0.001)
        return "ok"

    register_task_tool("probe", probe)
    assert invoke_tool(task_id, "probe", {}, root=root, feature_id="feat_001") == "ok"
    rows = execution_view(task_id, root=root)["stage_observations"]
    command = [row for row in rows if row["stage"] == "tool_command"][-1]
    wrapper = [row for row in rows if row["stage"] == "wrapper_persistence"][-1]
    assert command["quality"] == wrapper["quality"] == "measured"
    assert command["elapsed_seconds"] >= 0.001
    assert wrapper["elapsed_seconds"] >= 0
    assert command["attempt_id"] == wrapper["attempt_id"]
    assert command["overlap_group"] == wrapper["overlap_group"] == "tool_invocation"


def test_invoke_tool_still_delivers_when_journey_observations_are_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task.execution import execution_view, mark_running

    monkeypatch.setenv("CASCADE_TASK_JOURNEY_OBSERVATIONS", "disabled")
    root, task_id = _board_with_worktree(tmp_path)
    attempt = mark_running(task_id, root=root)
    calls = 0

    def probe(**_kwargs: object) -> str:
        nonlocal calls
        calls += 1
        return "delivered"

    register_task_tool("probe", probe)
    assert invoke_tool(task_id, "probe", {}, root=root, feature_id="feat_001") == "delivered"
    assert calls == 1
    view = execution_view(task_id, root=root)
    assert view["attempt_id"] == attempt["attempt_id"]
    assert view["phase"] == "running"
    assert "stage_observations" not in view


def test_forbidden_doc_path_surfaces_failure_not_adapter_text(tmp_path: Path) -> None:
    from tests.agent import test_swe_turn as swe_turn_tests

    swe_turn_tests.test_forbidden_doc_path_fails_closed_without_commit(tmp_path, "feat_001")


def test_validation_retry_preserves_durable_missing_final_validation(tmp_path, monkeypatch):
    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a") as handle:
        handle.write("\n[automation]\nenabled = true\n")
    from cascade.task.wiring import on_tests_finished, begin_validation_turn
    from cascade.task.graph import _auto_merge_finished_task
    from cascade.task.execution import mark_running
    mark_running(task_id, root=root)
    on_tests_finished(task_id, {"exit_code": 0}, root=root)
    # The parent supervisor does not share the MCP process's Python memory.
    begin_validation_turn(task_id)
    monkeypatch.setattr("cascade.task.swe_turn.has_deliverable_commit", lambda run: True)
    _auto_merge_finished_task(task_id, root)
    events, _ = read_events(task_id, 0, root=root)
    retry = events[-1]
    assert retry.type == "TaskValidationRetryRequested"
    assert retry.payload["reason"] == "final_validation_required"
    assert "clean committed tree" in retry.payload["instruction"]


def test_late_team_message_preserves_review_and_next_turn_context(tmp_path: Path) -> None:
    from cascade.feature.task_review import review_task
    from cascade.task.execution import execution_view
    from cascade.task.failure import fail_task

    root, task_id = _board_with_worktree(tmp_path)
    with (root / "cascade.toml").open("a") as handle:
        handle.write("\n[automation]\nenabled = true\n")
    fail_task(task_id, "Unclear outcome", root=root)
    pending = execution_view(task_id, root=root)["task_review"]
    prompts = []

    async def fake(turn):
        prompts.append(turn.prompt)
        return RoleResult(text="done", status="finished")

    set_task_run_role_fn(fake)
    def deliver(event):
        invoke_role_turn(task_id, {"role": "event", "content": event},
                         root=root, feature_id="feat_001", model_id=TEST_MODEL_ID)

    deliver("TeamMessage pending clarification")
    assert not prompts
    assert execution_view(task_id, root=root)["phase"] == "reviewing"
    review_task(task_id, pending["review_id"], "request_changes", "Show the previous result.",
                feature_id="feat_001", root=root)
    deliver("TaskChangesRequested Show the previous result.")
    assert len(prompts) == 1 and "pending clarification" in prompts[0]
