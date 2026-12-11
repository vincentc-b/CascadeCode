"""Scripted receipt generations with real Git, queue, checkpoints and budget."""
import asyncio
import subprocess
from datetime import datetime, timezone

import pytest

from cascade.agent import adapter
from cascade.agent.errors import ProviderBudgetRefusedError
from cascade.agent.graph_turn import _mandatory_repair_turn
from cascade.agent.providers import ProviderStatus
from cascade.agent.types import RoleResult, RoleTurn
from cascade.board.store import read_doc, write_doc
from cascade.task.action_recovery import load_action, recovery_actions
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.team_delivery import reconcile_owner_delivery, filter_team_delivery_events
from cascade.watchdog.types import Event
from cascade.workspace.architecture_review import ArchitectureProposalError
from cascade.workspace.integration_worktree import create_integration_worktree, integration_branch
from cascade.workspace.kickoff import _commit_classified_queue_batch
from tests.support import add_doc, commit_board, make_repo
from tests.agent.test_provider_recovery_contract import _Credential


@pytest.fixture(params=["feature", "epic"])
def delivery(tmp_path, monkeypatch, request):
    tier = request.param
    root = make_repo(tmp_path)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    owner, child = ("feat_001", "task_001") if tier == "feature" else ("epic_001", "feat_001")
    if tier == "feature":
        add_doc(root, id="epic_001", title="parent", tier="epic", status="active", children=[owner])
    add_doc(root, id=owner, title="owner", tier=tier, status="active", children=[child],
            parent="epic_001" if tier == "feature" else None)
    doc = read_doc(owner, root=root)
    setattr(doc.meta, "approved_at" if tier == "feature" else "plan_approved_at", datetime.now(timezone.utc))
    write_doc(doc, root=root)
    add_doc(root, id=child, title="child", tier="task" if tier == "feature" else "feature",
            status="completed", parent=owner)
    if tier == "feature":
        from cascade.feature.readiness_evidence import write_approval_evidence
        write_approval_evidence(read_doc(owner, root=root).meta, root=root)
    commit_board(root)
    branch = integration_branch(tier, owner)
    entry = create_integration_worktree(tier, owner, branch=branch, base_ref="main", trunk=root)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=entry.path, text=True).strip()
    event = Event(type="TaskMerged" if tier == "feature" else "FeatureCompleted",
                  ts=datetime.now(timezone.utc), dest=owner,
                  payload={"task_id": child, "merge_sha": head, "target_branch": branch}
                  if tier == "feature" else {"feature_id": child})
    append_event(owner, event, root=root)
    _, end = read_events(owner, 0, root=root)
    def consume(offset):
        _commit_classified_queue_batch(owner, tier, [], current_offset=0, new_offset=offset,
                                       root=root, feature_id=None)
    consume(end)
    state = {"receipt": False}
    def gate(*args, **kwargs):
        if not state["receipt"]:
            raise ArchitectureProposalError("missing_reconciliation", "scripted receipt missing")
    monkeypatch.setattr("cascade.lifecycle_review_gate.require_lifecycle_review_gate", gate)
    monkeypatch.setattr("cascade.workspace.reconciliation.validate_reconciliation_closeout", gate)
    monkeypatch.setattr("cascade.review.feature_delivery_view", lambda *a, **k: {"phase": "verified_integrated"})
    monkeypatch.setattr("cascade.boss.epic_complete._epic_close_blocker", lambda *a, **k: None)
    return root, owner, tier, entry, state, consume


def test_admission_restart_and_independent_receipt(delivery, monkeypatch):
    root, owner, tier, entry, state, consume = delivery
    from cascade.task import action_recovery
    append = action_recovery._enqueue_recovery_request_if_missing
    def interrupt(*a, **kw):
        append(*a, **kw)
        raise OSError("interrupted after append")
    monkeypatch.setattr(action_recovery, "_enqueue_recovery_request_if_missing", interrupt)
    with pytest.raises(OSError):
        reconcile_owner_delivery(root, owner)
    monkeypatch.setattr(action_recovery, "_enqueue_recovery_request_if_missing", append)
    common = reconcile_owner_delivery(root, owner)
    assert common["outcome"] == "actionable_failure", common
    for _ in range(2):
        assert reconcile_owner_delivery(root, owner)["material_generation"] == common["material_generation"]
    actions = [a for a in recovery_actions(root=root) if a["action_kind"] == "team_delivery_check"]
    assert len(actions) == 1
    key = actions[0]["action_id"]
    events, end = read_events(owner, 0, root=root)
    recovery = [e for e in events if e.type == "BranchActionRecoveryRequested"]
    assert len(recovery) == 1
    assert filter_team_delivery_events(owner, recovery, root=root) == recovery
    consume(end)
    role = "epic_manager" if tier == "epic" else "feature_lead"
    import json
    latest = {"kind": "event", "text": recovery[0].type + " " + json.dumps(recovery[0].payload)}
    calls = []
    async def transport(turn, **kw):
        calls.append(turn.incident_turn.operation_id)
        return RoleResult(text="reported finished", status="finished")
    monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: _Credential())
    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    def invoke():
        turn, _ = _mandatory_repair_turn(owner, latest, role, root=root)
        return asyncio.run(adapter.run_role(RoleTurn(role=role, provider="codex", model_id="scripted",
                                                     prompt="scope", cwd=entry.path, incident_turn=turn)))
    assert invoke().status == "finished"
    with pytest.raises(ProviderBudgetRefusedError):
        invoke()
    assert len(calls) == 1
    reconcile_owner_delivery(root, owner)
    assert not load_action(key, root=root)["check_restoration"]["verified"]
    from cascade.task.incident_budget import read_incident_budget
    assert read_incident_budget(key, root=root)["status"] == "exhausted"
    state["receipt"] = True
    reconcile_owner_delivery(root, owner)
    assert load_action(key, root=root)["check_restoration"]["verified"]
    assert not load_action(key, root=root)["check_restoration"]["delivery_verified"]


def test_wait_and_changed_owner_refuse_provider(delivery, monkeypatch):
    root, owner, tier, entry, state, consume = delivery
    monkeypatch.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda _: True)
    assert reconcile_owner_delivery(root, owner)["reason"] == "live_owner"
    assert not recovery_actions(root=root)
    monkeypatch.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda _: False)
    (entry.path / "operator.txt").write_text("preserve")
    assert reconcile_owner_delivery(root, owner)["reason"] == "dirty_owned_checkout_unproved_provenance"
    assert not recovery_actions(root=root)
    (entry.path / "operator.txt").unlink()
    common = reconcile_owner_delivery(root, owner)
    assert common["outcome"] == "actionable_failure", common
    events, _ = read_events(owner, 0, root=root)
    recovery = [e for e in events if e.type == "BranchActionRecoveryRequested"]
    subprocess.run(["git", "commit", "--allow-empty", "-m", "changed generation"], cwd=entry.path, check=True)
    assert filter_team_delivery_events(owner, recovery, root=root) == []
    assert len([a for a in recovery_actions(root=root) if a["action_kind"] == "team_delivery_check"]) == 1


def test_pending_queue_and_missing_prerequisite_are_passive(delivery, monkeypatch):
    root, owner, tier, entry, state, consume = delivery
    append_event(owner, Event(type="TeamMessage", ts=datetime.now(timezone.utc),
                             dest=owner, payload={"body": "ordinary queued input"}), root=root)
    assert reconcile_owner_delivery(root, owner)["reason"] == "resume_durable_queue"
    assert not recovery_actions(root=root)
    _, end = read_events(owner, 0, root=root)
    consume(end)
    monkeypatch.setattr("cascade.agent.execution_preflight.provider_blocker",
                        lambda *a, **k: {"active": True})
    assert reconcile_owner_delivery(root, owner)["reason"] == "owner_or_provider_prerequisite"
    assert not recovery_actions(root=root)


def test_team_delivery_code_links_resolve():
    import ast
    from pathlib import Path
    from cascade.workspace.c4_source import validate_c4_workspace

    root = Path(__file__).resolve().parents[2]
    workspace = next((root / "architecture").glob("target-*"))
    contract = validate_c4_workspace(workspace)
    model = (workspace / "model.dsl").read_text()
    views = (workspace / "views.dsl").read_text()
    for name, symbol, filename, component in (
        ("code_watchdog_team_delivery", "reconcile_team_delivery", "cascade/watchdog/team_delivery.py", "watchdog"),
        ("code_watchdog_team_postcheck", "record_team_delivery_restoration", "cascade/watchdog/incident_postcheck.py", "watchdog"),
        ("code_workspace_team_filter", "filter_team_delivery_events", "cascade/watchdog/team_delivery.py", "workspace"),
        ("code_workspace_reconciliation_receipt", "validate_reconciliation_closeout", "cascade/workspace/reconciliation.py", "workspace"),
    ):
        assert name in {e.dsl_identifier for e in contract.elements}
        declaration = model.split(f"{name} = element ", 1)[1].split("\n}", 1)[0]
        assert f'"cascade.sourcePath" "{filename}"' in declaration
        assert f'"cascade.sourceSymbol" "{symbol}"' in declaration
        assert f'"cascade.parent" "element.component.{component}"' in declaration
        source = ast.parse((root / filename).read_text())
        assert any(isinstance(node, ast.FunctionDef) and node.name == symbol for node in source.body)
        view = views.split(f'custom "cascade-{component}-code" {{', 1)[1].split("\n}", 1)[0]
        assert f"include {name}" in view
