"""Feature graph role-turn wiring (task_048)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from cascade.agent.types import RoleResult
from cascade.board.store import read_doc, write_doc
from cascade.board.types import WorkDoc
from cascade.feature.graph import clear_feature_graph_sessions, ingest_human, seed_feature_role_models
from cascade.watchdog.model_resolve import resolve_backend
from tests.support import TEST_MODEL_ID, install_fake_planning_turns
from tests.support import add_doc, make_repo


@pytest.fixture(autouse=True)
def _isolation() -> None:
    clear_feature_graph_sessions()
    yield
    clear_feature_graph_sessions()


def test_missing_model_id_does_not_call_planning_turn(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_repo(tmp_path, role_skills=True)
    called = False

    async def boom(*_args, **_kwargs) -> RoleResult:
        nonlocal called
        called = True
        return RoleResult(text="nope", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", boom)
    state = ingest_human(
        "feat_001",
        {"role": "human", "content": "Hello"},
        root=root,
    )
    assert called is False
    assert not [m for m in state["messages"] if m.get("role") == "feature_lead"]
    assert any(m.get("role") == "human" for m in state["messages"])


@pytest.fixture
def fake_planning_turns(monkeypatch: pytest.MonkeyPatch) -> None:
    install_fake_planning_turns(monkeypatch)


def test_adapter_text_becomes_role_message(
    tmp_path: Path,
    fake_planning_turns: None,
) -> None:
    root = make_repo(tmp_path, models=True, role_skills=True)
    state = ingest_human(
        "feat_001",
        {"role": "human", "content": "Scope"},
        root=root,
        model_id=TEST_MODEL_ID,
    )
    lead = next(m for m in state["messages"] if m.get("role") == "feature_lead")
    assert lead["content"].startswith("feature_lead:")
    assert "Scope" in lead["content"]
    authored = [
        message
        for message in state["messages"]
        if message.get("role") in {"feature_lead", "feature_architect"}
    ]
    assert len({message["id"] for message in authored}) == 2


def test_per_role_model_ids_and_source_in_prompt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_repo(tmp_path, models=True, role_skills=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    doc = add_doc(
        root,
        id="feat_001",
        title="Split models",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    write_doc(
        WorkDoc(
            meta=replace(doc.meta, models={"feature_lead": "lead-doc-role"}),
            body=doc.body,
            sha=doc.sha,
        ),
        root=root,
    )
    meta = read_doc("feat_001", root=root).meta
    lead = resolve_backend("feature_lead", meta, root=root)
    architect = resolve_backend("feature_architect", meta, root=root)
    seed_feature_role_models(
        "feat_001",
        lead=lead,
        architect=architect,
        root=root,
    )

    calls: list[tuple[str, str, str]] = []

    async def fake(role: str, model_id: str, prompt: str, **_kwargs: object) -> RoleResult:
        calls.append((role, model_id, prompt))
        return RoleResult(text=f"{role}:ok", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", fake)
    ingest_human("feat_001", {"role": "human", "content": "Scope"}, root=root)

    assert len(calls) == 2
    assert calls[0][1] == "lead-doc-role"
    assert calls[1][1] == "proj-feature"
    assert "source: document-role" in calls[0][2]
    assert "source: project-tier" in calls[1][2]


def test_run_error_surfaces_without_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_repo(tmp_path, models=True, role_skills=True)

    async def run_failed(*_args, **_kwargs) -> RoleResult:
        return RoleResult(text="feature agent error", status="error")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", run_failed)
    state = ingest_human(
        "feat_001",
        {"role": "human", "content": "Go"},
        root=root,
        model_id=TEST_MODEL_ID,
    )
    lead = next(m for m in state["messages"] if m.get("role") == "feature_lead")
    assert "turn failed" in lead["content"]
    assert "feature agent error" in lead["content"]


def test_planning_prompt_includes_role_skills_and_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_repo(tmp_path, models=True, role_skills=True)
    guide = root / "skills/roles/feature_planning/SKILL.md"
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text("SHARED_TASK_GUIDANCE")
    calls: list[str] = []

    async def fake(role: str, model_id: str, prompt: str, **_kwargs: object) -> RoleResult:
        calls.append(prompt)
        return RoleResult(text=f"{role}:ok", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", fake)
    ingest_human(
        "feat_001",
        {"role": "human", "content": "Scope"},
        root=root,
        model_id=TEST_MODEL_ID,
    )

    assert len(calls) == 2
    lead_prompt = calls[0]
    architect_prompt = calls[1]
    assert "FIXTURE_FRUGAL_PHILOSOPHY" in lead_prompt
    assert "FIXTURE_PM_SCOPE_GUARD" in lead_prompt
    assert "skills/roles/product_manager/SKILL.md" in lead_prompt
    assert "Role skill paths:" in lead_prompt
    assert "FIXTURE_FRUGAL_PHILOSOPHY" in architect_prompt
    assert "FIXTURE_PM_SCOPE_GUARD" not in architect_prompt
    assert all("SHARED_TASK_GUIDANCE" in prompt for prompt in calls)
    assert all("No renewed approval is needed" in prompt for prompt in calls)
    assert "review_task" not in lead_prompt and "review_task" in architect_prompt
    assert "design.reference.owning_work" in architect_prompt
    assert "pinned C4 contract" in architect_prompt


def test_missing_role_skill_playbook_does_not_call_planning_turn(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = make_repo(tmp_path, models=True)
    called = False

    async def boom(*_args, **_kwargs) -> RoleResult:
        nonlocal called
        called = True
        return RoleResult(text="nope", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", boom)
    state = ingest_human(
        "feat_001",
        {"role": "human", "content": "Hello"},
        root=root,
        model_id=TEST_MODEL_ID,
    )
    assert called is False
    lead = next(m for m in state["messages"] if m.get("role") == "feature_lead")
    assert "role skill playbook error" in lead["content"]


def test_technical_decision_tool_belongs_to_architect(tmp_path):
    from cascade.agent.mcp_wrappers import _planning_tool_names
    from cascade.agent.planning_sandbox import PlanningSandbox

    sandbox = PlanningSandbox(tmp_path, tmp_path, "feature", "feat_001", "feature_lead")
    assert "review_task" not in _planning_tool_names(sandbox)
    assert "review_task" in _planning_tool_names(replace(sandbox, role="feature_architect"))


def test_queue_routes_technical_reviews_and_one_final_integration(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    from cascade.board.store import list_board, move_doc
    from cascade.boss.rollup import _rollup_gates_pass
    from cascade.feature.task_review import request_task_review, review_task
    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event
    from cascade.workspace.kickoff import kickoff_graph_queue_event

    root = make_repo(tmp_path, models=True, role_skills=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    feature = "feat_001"
    meta = add_doc(root, id=feature, title="Feature", tier="feature",
                   status="active", parent="epic_001").meta
    seed_feature_role_models(
        feature, root=root,
        lead=resolve_backend("feature_lead", meta, root=root),
        architect=resolve_backend("feature_architect", meta, root=root),
    )
    tasks = ["task_001", "task_002"]
    for task in tasks:
        add_doc(root, id=task, title=task, tier="task", status="active", parent=feature)
    calls = []

    async def reviewer(role, model_id, prompt, **kwargs):
        calls.append(role)
        if role == "feature_architect":
            assert "Reuse current test evidence" in prompt
            review_task(tasks[0], kwargs["review_id"], "request_changes",
                        "Address the failure", feature_id=feature, root=root)
        else:
            assert kwargs["integration_feature_id"] == feature
            assert "final integration review" in prompt
            assert not ready()
        return RoleResult(text="Reviewed", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", reviewer)
    with (root / "cascade.toml").open("a") as config:
        config.write("\n[automation]\nenabled = true\n")

    def ready():
        return _rollup_gates_pass(feature, "## Closeout\n\nDone.\n", list_board(root), root)

    def emit(kind, task, *, note=False):
        append_event(feature, Event(type=kind, ts=datetime.now(timezone.utc),
                                    dest=feature, payload={"task_id": task}), root=root)
        if note:
            append_event(feature, Event(type="TeamMessage", ts=datetime.now(timezone.utc),
                                        dest=feature, payload={"message": "FYI"}), root=root)
        assert not ready()
        assert kickoff_graph_queue_event(feature, root=root)
        assert not kickoff_graph_queue_event(feature, root=root)

    emit("TasksMinted", tasks[0])
    emit("TaskActivated", tasks[0])
    assert calls == []
    assert request_task_review(tasks[0], failure="tests_red", root=root)
    assert kickoff_graph_queue_event(feature, root=root)
    assert calls == ["feature_architect"]
    # Simulate successful delivery after the requested correction.
    move_doc(tasks[0], "completed", root=root)
    emit("TaskMerged", tasks[0])
    assert calls == ["feature_architect"]
    move_doc(tasks[1], "completed", root=root)
    emit("TaskMerged", tasks[1], note=True)
    assert calls == ["feature_architect", "feature_lead"]
    assert ready()

    from cascade.workspace.kickoff import deliver_planning_handoffs
    releases = []
    monkeypatch.setattr("cascade.boss.orders.dispatch_feature_tasks",
                        lambda owner, root: releases.append(("dispatch", owner)))
    monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts",
                        lambda root, review_ids: releases.append(("completion", review_ids)))
    with monkeypatch.context() as busy:
        busy.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda owner: True)
        deliver_planning_handoffs(root)
        assert not releases
    deliver_planning_handoffs(root)
    deliver_planning_handoffs(root)
    assert releases == [("dispatch", feature), ("completion", {feature})]

    # Even with a settled checkpoint, an admitted Lead can still add work.
    from cascade.workspace.kickoff import kickoff_turn
    from cascade.workspace.types import KickoffReason

    def final_turn(reason, repo):
        assert not ready()
        return True

    monkeypatch.setattr("cascade.workspace.kickoff._kickoff_turn", final_turn)
    kickoff_turn(KickoffReason("queue_event", feature, "watchdog", root))
    assert ready()


def test_repair_handoff_waits_for_child_before_architect_turn(tmp_path, monkeypatch):
    import json
    from cascade.feature import graph

    action = {"action_id": "repair", "generation": 1, "authority_event_id": "event",
              "classification": {"lane": "substantial_task"}, "reserved_task_id": "task_001"}
    monkeypatch.setattr(graph, "_repo_for_state", lambda _: tmp_path)
    monkeypatch.setattr("cascade.feature.repair.current_feature_repair_record", lambda *a, **kw: action)
    event = {"action_id": "repair", "generation": 1, "event_id": "event"}
    state = {"feature_id": "feat_001", "messages": [
        {"role": "event", "content": "FeatureRepairAuthorized " + json.dumps(event)},
        {"role": "feature_lead", "content": "Assigned."},
    ]}
    assert graph._after_feature_lead(state) == "feature_architect"
    action["child_persisted"] = True
    assert graph._after_feature_lead(state) == "end"


@pytest.mark.parametrize("tool_recovers", [True, False])
def test_idle_review_retries_once_across_restart(tmp_path, monkeypatch, tool_recovers):
    """A finished Architect turn without a tool receipt must not strand delivery."""
    from cascade.agent.mcp_wrappers import build_planning_mcp_servers
    from cascade.agent.planning_sandbox import PlanningSandbox
    from cascade.feature.task_review import request_task_review
    from cascade.task.execution import execution_view
    from cascade.watchdog.events import read_events
    from cascade.workspace import kickoff
    from tests.agent.test_mcp_project_context import _call_server, _request

    root = make_repo(tmp_path, models=True, role_skills=True)
    with (root / "cascade.toml").open("a") as config:
        config.write("\n[automation]\nenabled = true\n")
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    feature, task = "feat_001", "task_001"
    meta = add_doc(root, id=feature, title="Feature", tier="feature",
                   status="active", parent="epic_001").meta
    add_doc(root, id=task, title=task, tier="task", status="active", parent=feature)
    seed_feature_role_models(
        feature, root=root,
        lead=resolve_backend("feature_lead", meta, root=root),
        architect=resolve_backend("feature_architect", meta, root=root),
    )
    calls = []

    async def reviewer(role, model_id, prompt, **kwargs):
        assert role == "feature_architect"
        calls.append(kwargs["review_id"])
        if len(calls) == 2 and tool_recovers:
            server = build_planning_mcp_servers(PlanningSandbox(
                tmp_path, root, "feature", feature, role=role, workspace_dir=root,
            ))["cascade"]
            result, = _call_server(server, [_request("review_task", {
                "task_id": task, "review_id": calls[0], "decision": "request_changes",
                "feedback": "Bind the displayed plan to its revision",
            }, 1)])
            assert result["decision"] == "request_changes"
        return RoleResult(text="Review finished", status="finished")

    monkeypatch.setattr("cascade.agent.planning_turn.run_feature_planning_turn", reviewer)
    assert request_task_review(task, failure="tests_red", root=root)
    kickoff.deliver_queue_kickoffs(root)
    assert len(calls) == 1
    clear_feature_graph_sessions()
    with monkeypatch.context() as patch:
        patch.setattr(kickoff, "graph_turn_owner_is_live", lambda _: True)
        kickoff.deliver_queue_kickoffs(root)
        assert len(calls) == 1
    kickoff.deliver_queue_kickoffs(root)
    assert calls == [calls[0]] * 2
    clear_feature_graph_sessions()
    for _ in range(2):
        kickoff.deliver_queue_kickoffs(root)
    assert len(calls) == 2
    review = execution_view(task, root=root)["task_review"]
    assert review["round"] == 0
    changes = [e for e in read_events(task, 0, root=root)[0] if e.type == "TaskChangesRequested"]
    if tool_recovers:
        assert review["decision"] == "request_changes"
        assert len(changes) == 1
    else:
        assert review["decision"] == "pending" and review["needs_attention"]
        assert not changes


def test_repair_stays_actionable_with_a_followup_note_or_resume(tmp_path):
    from datetime import datetime, timezone
    from cascade.feature.graph import feature_turn_events
    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event

    root = make_repo(tmp_path)
    feature = "feat_001"
    now = datetime.now(timezone.utc)
    grant = Event("FeatureRepairAuthorized", now, {"action_id": "repair"}, feature)
    note = Event("TeamMessage", now, {"body": "Preserve both changes"}, feature)
    resume = Event("BranchActionRecoveryRequested", now,
                   {"action_kind": "feature_repair", "action_id": "repair"}, feature)
    append_event(feature, grant, root=root)
    for trigger in (grant, resume):
        messages = feature_turn_events(feature, [trigger, note], root=root)
        assert note in messages
        assert messages[-1] == grant
