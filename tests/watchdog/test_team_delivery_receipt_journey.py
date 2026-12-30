"""Both delivery owners use the actual architecture gate, queue and budget."""
from __future__ import annotations

import asyncio
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event as ThreadEvent
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cascade.agent import adapter
from cascade.agent.errors import ProviderBudgetRefusedError
from cascade.agent.graph_turn import _mandatory_repair_turn
from cascade.agent.providers import ProviderStatus
from cascade.agent.types import RoleResult, RoleTurn
from cascade.board.store import read_doc, write_doc
from cascade.lifecycle_review_gate import require_lifecycle_review_gate
from cascade.task.action_recovery import load_action, recovery_actions
from cascade.task.incident_budget import read_incident_budget
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.team_delivery import reconcile_owner_delivery, filter_team_delivery_events
from cascade.watchdog.types import Event
from cascade.workspace import (
    ArchitectureBaseline, ArchitectureProposalError, ArchitectureReviewStore,
    ArchitectureReviewUnit, PinnedArchitectureArtifact, PinnedDocumentRef,
    ProjectContext, create_architecture_artifact_ref, record_reconciliation_receipt,
    resolve_design_ownership,
)
from cascade.workspace.integration_worktree import create_integration_worktree, integration_branch
from cascade.workspace.kickoff import _commit_classified_queue_batch, _graph_lock
from tests.agent.test_provider_recovery_contract import _Credential
from tests.support import add_doc, commit_board, make_repo
from tests.war_room.test_team_delivery_ui import AUTH, _row, server_for
from tests.war_room.test_open_reviews_api import _post_json
from tests.workspace.test_closeout_workspace import _git
from tests.workspace.test_reconciliation_receipts import _receipt


@pytest.mark.parametrize("tier", ["epic", "feature"])
def test_real_receipt_gates_metered_owner_and_independent_postcheck(tmp_path, monkeypatch, tier):
    root = make_repo(tmp_path)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    owner, child = ("epic_001", "feat_001") if tier == "epic" else ("feat_001", "task_001")
    if tier == "feature":
        add_doc(root, id="epic_001", title="Parent", tier="epic", status="active", children=[owner])
    add_doc(root, id=owner, title="Owner", tier=tier, status="active", children=[child],
            parent="epic_001" if tier == "feature" else None)
    doc = read_doc(owner, root=root)
    setattr(doc.meta, "approved_at" if tier == "feature" else "plan_approved_at", datetime.now(timezone.utc))
    write_doc(doc, root=root)
    add_doc(root, id=child, title="Child", tier="feature" if tier == "epic" else "task",
            status="completed", parent=owner)
    if tier == "feature":
        from cascade.feature.readiness_evidence import write_approval_evidence
        write_approval_evidence(read_doc(owner, root=root).meta, root=root)
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    (root / "DESIGN.md").write_text("# Existing design\n")
    commit_board(root)
    head = _git(root, "rev-parse", "HEAD")
    branch = integration_branch(tier, owner)
    entry = create_integration_worktree(tier, owner, branch=branch, base_ref=head, trunk=root)
    if tier == "epic":
        # The offline child delivery projection independently proves ancestry
        # and the exact FeatureCompleted event; no scripted acceptance gate.
        _git(root, "branch", "feat/feat_001", head)
    monkeypatch.setattr("cascade.review.review_enabled", lambda _: False)

    path = doc.meta.path.relative_to(root)
    design = PinnedArchitectureArtifact(
        create_architecture_artifact_ref(project, ".", owning_work=owner),
        hashlib.sha256((root / "DESIGN.md").read_bytes()).hexdigest(),
    )
    lineage = "product:main" if tier == "epic" else "epic:epic_001"
    unit = ArchitectureReviewUnit(
        owner_work_id=owner, authorized_owner=f"{tier}-team",
        target_repository_key=project.target_repository_key,
        code_directory=Path("."), design_owner_directory=Path("."),
        code_repository_key=project.target.repository_key, integration_lineage=lineage,
        documentation_repository_key=project.target_repository_key,
        documentation_repository_role="target", documentation_destination_path=Path("."),
        proposed_ancestor_context=None, accepted_baseline=ArchitectureBaseline.empty(),
        baseline_pointer_id=None, baseline_generation=None, rollout_version=1, status="staged",
        plan=PinnedDocumentRef(project.target.repository_key, "target", path, head,
                               hashlib.sha256((root / path).read_bytes()).hexdigest()),
        design=design, proposed_model=None, requirement_citations=(), decision_citations=(),
        view_citations=(), affected_work_ids=(owner,), architecture_impact="no_diagram_change",
        impact_reason="The completed child did not change the existing design.",
    )
    store = ArchitectureReviewStore(project)
    store.save(unit)
    store.record_review(unit.review_unit_id, reviewer="architecture-owner",
                        decision="reviewed", reviewed_at=datetime.now(timezone.utc).isoformat())
    store.approve_review_unit(unit.review_unit_id)
    accepted = store.accept(unit.review_unit_id, integration_revision=head, expected_generation=None)
    store.enable_gate_rollout(1)
    store.bind_gate_policy(owner, 1)
    if tier == "feature":
        assert require_lifecycle_review_gate(owner, "closeout", root=root).gate_name == "feature_review"
        assert not recovery_actions(root=root)
        return
    with pytest.raises(ArchitectureProposalError, match="missing_reconciliation"):
        require_lifecycle_review_gate(owner, "closeout", root=root)

    append_event(owner, Event(type="FeatureCompleted" if tier == "epic" else "TaskMerged",
        ts=datetime.now(timezone.utc), dest=owner,
        payload={"feature_id": child} if tier == "epic" else
                {"task_id": child, "merge_sha": head, "target_branch": branch}), root=root)
    _, end = read_events(owner, 0, root=root)
    def consume(previous, offset):
        _commit_classified_queue_batch(owner, tier, [], current_offset=previous,
                                       new_offset=offset, root=root, feature_id=None)
    consume(0, 0)
    assert reconcile_owner_delivery(root, owner)["reason"] == "resume_durable_queue"
    assert not recovery_actions(root=root)
    consume(0, end)
    entered, release = ThreadEvent(), ThreadEvent()

    def hold_live_owner():
        with _graph_lock(owner):
            entered.set()
            assert release.wait(10)

    with ThreadPoolExecutor(max_workers=1) as pool:
        live = pool.submit(hold_live_owner)
        try:
            assert entered.wait(10)
            assert reconcile_owner_delivery(root, owner)["reason"] == "live_owner"
            assert not recovery_actions(root=root)
        finally:
            release.set()
        live.result()
    common = reconcile_owner_delivery(root, owner)
    assert common["outcome"] == "actionable_failure", common
    action, = recovery_actions(root=root)
    key = action["action_id"]
    events, recovery_end = read_events(owner, end, root=root)
    event, = events
    assert event.type == "BranchActionRecoveryRequested"
    for _ in range(2):
        assert reconcile_owner_delivery(root, owner)["material_generation"] == common["material_generation"]
        assert read_events(owner, end, root=root)[1] == recovery_end
    assert not read_incident_budget(key, root=root)["operations"]

    calls = []
    async def transport(turn, **kwargs):
        calls.append(turn.incident_turn.operation_id)
        return RoleResult(text="reported complete, awaiting independent proof", status="finished")
    monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: _Credential())
    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    role = "epic_manager" if tier == "epic" else "feature_lead"
    latest = {"kind": "event", "text": event.type + " " + json.dumps(event.payload)}

    with server_for(root) as url:
        row = _row(url, owner)["periodic_check"]
        assert row["classification"] == "owner_failure"
        token = row["recheck_token"]
        assert _row(url, owner)["periodic_check"]["recheck_token"] == token
        result = _post_json(url + "/api/open-reviews/recheck",
                            {"work_id": owner, "recheck_token": token}, token=AUTH)
        assert result[1]["outcome"] == "actionable_failure"
        assert not calls
        assert filter_team_delivery_events(owner, events, root=root) == events
        consume(end, recovery_end)
        def run():
            turn, request = _mandatory_repair_turn(owner, latest, role, root=root)
            assert request["dedup_key"] == common["material_generation"]
            assert request["obligation"] == "closeout_reconciliation_receipt"
            assert branch in request["allowed_scope"]
            assert request["obligation_evidence"]["owner_id"] == owner
            assert request["obligation_evidence"]["head"] == head
            assert request["obligation_evidence"]["handoffs"][0][:3] == [child, 0, end]
            return asyncio.run(adapter.run_role(RoleTurn(role=role, provider="codex",
                model_id="scripted", prompt=json.dumps(request), cwd=entry.path, incident_turn=turn)))
        assert run().status == "finished"
        with pytest.raises(ProviderBudgetRefusedError):
            run()
        assert len(calls) == 1
        reconcile_owner_delivery(root, owner)
        assert not load_action(key, root=root)["check_restoration"]["verified"]
        assert read_incident_budget(key, root=root)["status"] == "exhausted"
        # The owner's report does not count. Persist the independently verified
        # exact implementation and accepted design tuple through the real API.
        receipt = _receipt(project, owner, tier, lineage, head, design,
                           pointer=accepted.pointer_id, generation=accepted.generation)
        record_reconciliation_receipt(project, receipt)
        assert require_lifecycle_review_gate(owner, "closeout", root=root).rollout_version == 1
        reconcile_owner_delivery(root, owner)
        assert load_action(key, root=root)["check_restoration"]["verified"]
        check = _row(url, owner)["periodic_check"]
        assert check["outcome"] == "healthy" and check["restoration"]["state"] == "restored"
        assert not check["restoration"]["delivery_verified"]
        assert len(calls) == 1
