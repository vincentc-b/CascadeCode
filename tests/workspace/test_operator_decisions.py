"""Durable operator delivery uses real action, queue, checkpoint and budget stores."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from cascade.agent import adapter
from cascade.agent.errors import ProviderBudgetRefusedError
from cascade.agent.mcp_wrappers import ToolEffectCollector, dispatch_planning_tool
from cascade.agent.providers import ProviderStatus
from cascade.agent.types import RoleResult
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.task.action_recovery import (
    create_or_load_action,
    load_action,
    update_recovery_record,
)
from cascade.task.incident_budget import bind_incident_budget, read_incident_budget
from cascade.task.operator_decisions import decision_generation, read_operator_decisions
from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, append_event, read_events
from cascade.watchdog.types import Event
from cascade.workspace import kickoff, operator_decisions
from cascade.workspace.integration_worktree import (
    create_integration_worktree,
    integration_branch,
)
from tests.agent.test_provider_recovery_contract import _Credential
from tests.support import add_doc, commit_board, make_repo
from tests.workspace.test_closeout_workspace import _git

ACTION = "original-operator-action"
PRESENTATION = {
    "objective": "Choose the plan boundary",
    "affected_ids": ["epic_001"],
    "decision": "Choose the scope of subsequent work",
    "evidence_ref": "plan-diff:ab1234",
    "choices": [
        {
            "id": "keep",
            "label": "Keep scope",
            "consequence": "Keep the current milestone",
        },
        {
            "id": "revise",
            "label": "Revise scope",
            "consequence": "Review the revised milestone",
        },
    ],
    "text_limit": 64,
    "recommendation": {
        "choice_id": "keep",
        "rationale": "The current milestone fits the original objective",
    },
}


def _scenario(tmp_path, tier="epic"):
    root = make_repo(tmp_path, role_skills=True)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    add_doc(root, id="epic_001", title="Owner", tier="epic", status="active")
    if tier == "feature":
        add_doc(
            root,
            id="feat_001",
            title="Feature",
            tier="feature",
            status="active",
            parent="epic_001",
        )
        owner, role = "feat_001", "feature_lead"
    else:
        owner, role = "epic_001", "epic_manager"
    commit_board(root)
    entry = create_integration_worktree(
        tier,
        owner,
        branch=integration_branch(tier, owner),
        base_ref="HEAD",
        trunk=root,
    )
    action = create_or_load_action(
        ACTION,
        "operator_fixture",
        root=root,
        attempt_bound=1,
        owning_team={"kind": f"{tier}_team", "work_id": owner},
        evidence={
            "affected_work_id": owner,
            "display_material": PRESENTATION["evidence_ref"],
        },
    )
    generation = decision_generation(action)
    bind_incident_budget(ACTION, ACTION, generation, {}, root=root)
    return root, entry, owner, role, generation


def _publish(root, owner, role, generation, presentation=PRESENTATION):
    return operator_decisions.publish_operator_request(
        ACTION,
        owner_id=owner,
        role=role,
        generation=generation,
        presentation=presentation,
        root=root,
    )


def _submit(
    root,
    request,
    answer=None,
    *,
    human=AuthenticatedHuman("local:operator"),
    **overrides,
):
    return operator_decisions.submit_operator_answer(
        ACTION,
        request["request_id"],
        root=root,
        authenticated_human=human,
        **{
            "generation": request["generation"],
            "evidence_ref": request["evidence_ref"],
            "answer": {"choice_id": "keep"} if answer is None else answer,
            **overrides,
        },
    )


@pytest.mark.parametrize(
    ("boundary", "tier"), [("before_append", "epic"), ("after_append", "feature")]
)
def test_restart_joins_one_saved_answer_and_one_metered_owner_turn(
    tmp_path, monkeypatch, boundary, tier
):
    root, entry, owner, role, generation = _scenario(tmp_path, tier)
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import clear_epic_graph_sessions as restart_graph
        from cascade.epic.graph import ensure_epic_graph as ensure_graph
    else:
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import clear_feature_graph_sessions as restart_graph
        from cascade.feature.graph import ensure_feature_graph as ensure_graph

    roles = (role, f"{tier}_architect")
    ensure_graph(owner, root=root).update_state(
        thread_config(owner),
        {
            f"{tier}_id": owner,
            "messages": [],
            "last_queue_offset": 0,
            "model_ids": dict.fromkeys(roles, "scripted"),
            "provider_ids": dict.fromkeys(roles, "codex"),
        },
    )
    args = {"action_id": ACTION, "generation": generation, "presentation": PRESENTATION}
    published = dispatch_planning_tool(
        tier,
        "publish_operator_request",
        args,
        role=role,
        scope_id=owner,
        repo_root=root,
        collector=ToolEffectCollector(),
    )
    assert published["status"] == "waiting"
    assert published == _publish(root, owner, role, generation)
    request = published["request"]
    assert read_operator_decisions(root=root, owner_id=owner) == [published]
    assert read_events(owner, 0, root=root) == ([], 0)
    assert _submit(root, request, human=None)["status"] == "unauthorized"
    assert (
        _submit(root, request, evidence_ref="plan-diff:changed")["status"]
        == "stale_evidence"
    )
    assert (
        _submit(root, request, {"choice_id": "unknown"})["status"] == "invalid_answer"
    )

    calls = []

    async def transport(turn, **kwargs):
        calls.append((turn.role, turn.incident_turn, turn.prompt))
        return RoleResult(text="Owner received the decision", status="finished")

    monkeypatch.setattr(
        adapter,
        "probe_provider",
        lambda provider: ProviderStatus(provider, True, True, "env"),
    )
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: _Credential())
    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    monkeypatch.setattr(
        "cascade.agent.execution_preflight.recheck_provider_capability",
        lambda *args, **kwargs: SimpleNamespace(supported=True),
    )
    # The open request must leave unrelated queue work eligible.
    append_event(
        owner,
        Event(
            type="DecisionRecorded",
            ts=datetime.now(timezone.utc),
            payload={"section": "Decision log", "entry": "dec_independent"},
            dest=owner,
        ),
        root=root,
    )
    kickoff.deliver_queue_kickoffs(root)
    assert {call[0] for call in calls} == set(roles)
    assert all(call[1] is None for call in calls)
    calls.clear()
    _, ordinary_cursor = read_events(owner, 0, root=root)
    before_budget = read_incident_budget(ACTION, root=root)

    class Interrupted(RuntimeError):
        pass

    def stop(*args, **kwargs):
        raise Interrupted(boundary)

    seam = (
        "append_event"
        if boundary == "before_append"
        else "record_operator_queue_receipt"
    )
    with monkeypatch.context() as fault:
        fault.setattr(operator_decisions, seam, stop)
        with pytest.raises(Interrupted):
            _submit(root, request)
    (saved,) = read_operator_decisions(root=root, owner_id=owner)
    assert saved["status"] == "saved"
    assert read_incident_budget(ACTION, root=root) == before_budget
    assert len(read_events(owner, ordinary_cursor, root=root)[0]) == (
        boundary == "after_append"
    )
    assert not calls

    restart_graph()
    kickoff.resume_inflight_graphs(root)
    assert kickoff.wait_for_background_kickoffs()
    (queued,) = read_operator_decisions(root=root, owner_id=owner)
    assert queued["status"] == "queued"
    assert queued["dispatch_id"] == saved["dispatch_id"]
    assert queued["answer"] == saved["answer"]
    events, cursor = read_events(owner, ordinary_cursor, root=root)
    (event,) = events
    assert (
        event.type == OPERATOR_ANSWER_EVENT
        and event.payload["dispatch_id"] == saved["dispatch_id"]
    )
    assert [call[0] for call in calls] == [role], (
        ensure_graph(owner, root=root)
        .get_state(thread_config(owner))
        .values.get("messages")
    )
    assert '"choice_id": "keep"' in calls[0][2]
    assert queued["outcome"] == "provider_settled"
    assert not (load_action(ACTION, root=root).get("check_restoration") or {}).get(
        "verified"
    )

    replay = _submit(root, request)
    assert replay == queued
    restart_graph()
    kickoff.resume_inflight_graphs(root)
    assert kickoff.wait_for_background_kickoffs()
    assert read_events(owner, ordinary_cursor, root=root) == (events, cursor)
    assert len(calls) == 1
    after_budget = read_incident_budget(ACTION, root=root)
    for field in ("incident_id", "original_admitted_at", "bindings"):
        assert after_budget[field] == before_budget[field]
    assert list(after_budget["operations"]) == [saved["dispatch_id"]]


def test_conflict_history_and_owner_fences(tmp_path):
    root, entry, owner, role, generation = _scenario(tmp_path)
    assert (
        _publish(root, owner, "feature_lead", generation)["status"]
        == "unavailable_owner"
    )
    add_doc(root, id="epic_002", title="Other", tier="epic", status="active")
    commit_board(root)
    create_integration_worktree(
        "epic", "epic_002", branch="epic/epic_002", base_ref="HEAD", trunk=root
    )
    assert _publish(root, "epic_002", role, generation)["status"] == "unauthorized"
    request = _publish(root, owner, role, generation)["request"]
    assert (
        _publish(
            root, owner, role, generation, dict(PRESENTATION, objective="Changed")
        )["status"]
        == "conflicting_request"
    )
    with pytest.raises(PermissionError):
        dispatch_planning_tool(
            "epic",
            "publish_operator_request",
            {"action_id": ACTION, "owner_id": owner},
            role=role,
            scope_id="epic_002",
            repo_root=root,
            collector=ToolEffectCollector(),
        )
    # Detached ownership keeps the authenticated answer saved while preventing queue authority.
    _git(entry.path, "switch", "--detach")
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(
            pool.map(
                lambda choice: _submit(root, request, choice),
                [
                    {"choice_id": "keep"},
                    {"text": "Use the revised milestone"},
                ],
            )
        )
    assert {r["status"] for r in replies} == {"unavailable_owner", "conflicting_answer"}
    assert read_events(owner, 0, root=root) == ([], 0)
    (first,) = read_operator_decisions(root=root, owner_id=owner)
    assert first["saved"] and not first["queued"]

    changed = update_recovery_record(
        ACTION, root=root, evidence={"display_material": "plan-diff:new"}
    )
    assert decision_generation(changed) != generation
    _git(entry.path, "switch", entry.branch)
    kickoff.resume_inflight_graphs(root)
    assert read_events(owner, 0, root=root) == ([], 0)
    answer = {k: v for k, v in first["answer"].items() if k != "principal"}
    assert _submit(root, request, answer)["status"] == "stale_evidence"
    fresh = _publish(
        root,
        owner,
        role,
        decision_generation(changed),
        dict(PRESENTATION, evidence_ref="plan-diff:new"),
    )
    assert (
        fresh["status"] == "waiting"
        and fresh["request"]["request_id"] != request["request_id"]
    )
    assert (
        _submit(root, fresh["request"], {"text": "é" * 33})["status"]
        == "invalid_answer"
    )
    current, history = read_operator_decisions(root=root, owner_id=owner)
    assert (
        current == fresh
        and history["answer"] == first["answer"]
        and not history["current"]
    )
    with pytest.raises(ProviderBudgetRefusedError):
        operator_decisions.operator_answer_turn(owner, "{}", role, root=root)
