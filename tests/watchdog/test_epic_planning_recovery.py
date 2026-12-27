"""The periodic owner inquiry brings an unapproved Epic to human approval."""
from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cascade import approvals
from cascade.agent import adapter
from cascade.agent.providers import ProviderStatus
from cascade.agent.types import RoleResult
from cascade.approvals import approve_epic_plan, epic_plan_approved
from cascade.board.store import read_doc, write_doc
from cascade.epic import checkpoint
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.epic.graph import clear_epic_graph_session, ensure_epic_graph
from cascade.epic.plan_readiness import compute_epic_plan_readiness
from cascade.epic.planning_signoffs import canonical_plan_revision, sidecar_path, sign_off_epic_plan
from cascade.task.action_recovery import load_action, recovery_actions
from cascade.task.incident_budget import read_incident_budget
from cascade.task.operator_decisions import decision_generation
from cascade.watchdog import team_delivery
from cascade.watchdog.dispatch import dispatch_feature
from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, append_event, read_events
from cascade.watchdog.types import Event
from cascade.war_room.team_checks import team_delivery_views
from cascade.workspace import (
    ArchitectureBaseline, ArchitectureReviewStore, ArchitectureReviewUnit,
    PinnedArchitectureArtifact, PinnedDocumentRef, ProjectContext,
    create_architecture_artifact_ref, resolve_design_ownership,
)
from cascade.workspace import kickoff, operator_decisions
from cascade.workspace.c4_diff import C4SemanticDiff
from cascade.workspace.integration_worktree import create_integration_worktree
from cascade.workspace.kickoff import (
    _commit_classified_queue_batch, _graph_lock, _run_queue_delivery, _staged_messages_from_queue_events,
)
from tests.agent.test_provider_recovery_contract import _Credential
from tests.support import (
    accepted_activation_selection, add_doc, commit_board, configure_planning_selection,
    declare_no_dependencies, make_repo,
)
from tests.workspace.test_closeout_workspace import _git

EPIC = "epic_001"
CHILD = "feat_001"
ROLES = ("epic_manager", "epic_architect")


@pytest.fixture
def epic(tmp_path, monkeypatch):
    root = make_repo(tmp_path, role_skills=True)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\ndocs/_war_room/chat/*.jsonl\n")
    (root / "cascade.toml").write_text(
        '[architecture]\nrequire_planning_evidence = true\n'
        '[providers]\ndefault = "codex"\n'
    )
    selection = accepted_activation_selection(monkeypatch, root)
    monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", approvals.get_provider_inventory)
    doc = add_doc(root, id=EPIC, title="Active Epic", tier="epic", status="active", children=[CHILD])
    child = add_doc(root, id=CHILD, title="Child Feature", tier="feature", parent=EPIC)
    configure_planning_selection(doc, root=root, selection=selection)
    configure_planning_selection(child, root=root, selection=selection)
    (root / "DESIGN.md").write_text("# Established design\n")
    commit_board(root)
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    head = _git(root, "rev-parse", "HEAD")
    entry = create_integration_worktree("epic", EPIC, branch=f"epic/{EPIC}", base_ref=head, trunk=root)
    declare_no_dependencies(EPIC, root=root)
    revision = canonical_plan_revision(EPIC, root=root)
    path = doc.meta.path.relative_to(root)
    design = PinnedArchitectureArtifact(
        create_architecture_artifact_ref(project, ".", owning_work=EPIC),
        hashlib.sha256((root / "DESIGN.md").read_bytes()).hexdigest(),
    )
    unit = ArchitectureReviewUnit(
        owner_work_id=EPIC, authorized_owner="epic-team",
        target_repository_key=project.target_repository_key,
        code_directory=Path("."), design_owner_directory=Path("."),
        code_repository_key=project.target.repository_key, integration_lineage="product:main",
        documentation_repository_key=project.target_repository_key,
        documentation_repository_role="target", documentation_destination_path=Path("."),
        proposed_ancestor_context=None, accepted_baseline=ArchitectureBaseline.empty(),
        baseline_pointer_id=None, baseline_generation=None, rollout_version=1, status="staged",
        plan=PinnedDocumentRef(project.target.repository_key, "target", path, revision,
                               hashlib.sha256((entry.path / path).read_bytes()).hexdigest()),
        design=design, proposed_model=None, requirement_citations=(), decision_citations=(),
        view_citations=(), affected_work_ids=(EPIC,), architecture_impact="no_diagram_change",
        impact_reason="The planned scope leaves the model intact.",
        design_no_change_reason="The plan uses the documented design.",
    )
    store = ArchitectureReviewStore(project)
    store.save(unit)
    store.save_diff(unit.review_unit_id, C4SemanticDiff(
        "unchanged", None, None, "fixture/no-diagram-change", (), (), (), (), "Unchanged scope",
    ))
    architect = sign_off_epic_plan(EPIC, "epic_architect", revision, root=root, actor="epic_architect")
    append_event(EPIC, Event(type="EpicActivated", ts=datetime.now(timezone.utc), dest=EPIC,
                            payload={"epic_id": EPIC}), root=root)
    _, end = read_events(EPIC, 0, root=root)
    graph = ensure_epic_graph(EPIC, root=root)
    graph.update_state(checkpoint.thread_config(EPIC), {
        "epic_id": EPIC, "last_queue_offset": end,
        "model_ids": {role: selection.models[role] for role in ROLES},
        "provider_ids": dict.fromkeys(ROLES, selection.provider),
        "reasoning_ids": {role: selection.reasoning[role] for role in ROLES},
        "flex_modes": dict.fromkeys(ROLES, False),
        "messages": [{"role": "epic_architect", "content": "Architecture review recorded."}],
    }, as_node="architect")
    monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: _Credential())
    return root, entry.path, architect, unit, revision, end


def _restart(root):
    clear_epic_graph_session(EPIC, root=root)
    key = str(checkpoint.checkpoint_path(EPIC, root=root).resolve())
    checkpoint._savers.pop(key)
    checkpoint._connections.pop(key).close()


@pytest.mark.parametrize("result", ["signed", "no_receipt", "changed"])
def test_manager_inquiry_converges_and_postchecks(epic, monkeypatch, result):
    root, checkout, architect, unit, revision, end = epic
    due = datetime.now(timezone.utc) - timedelta(minutes=20)
    when = due - timedelta(seconds=team_delivery.LIFECYCLE_INACTIVITY_SECONDS)
    def clock():
        return when

    def observe():
        return team_delivery.reconcile_owner_delivery(root, EPIC, clock=clock)

    assert team_delivery.reconcile_team_delivery(root, clock=clock)[0]["reason"] == "planning_inactivity_threshold_pending"
    when = due - timedelta(seconds=1)
    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    progress = team_delivery._saved(root, EPIC)
    assert progress["cadence_seconds"] == 900
    assert progress["lifecycle"]["inactivity_seconds"] == 1800
    assert progress["lifecycle"]["age_seconds"] == 1799
    assert progress["lifecycle"]["accountable_role"] == "epic_manager"
    assert not recovery_actions(root=root)
    when = due
    assert team_delivery.reconcile_owner_delivery(root, EPIC, clock=clock, admit=False)["outcome"] == "actionable_failure"
    assert not recovery_actions(root=root)

    # Stop the writer after the queue append has committed, before the routing
    # marker. Both observers then see and join the same persisted inquiry.
    from cascade.task import action_recovery
    enqueue = action_recovery._enqueue_recovery_request_if_missing

    def interrupt(*args, **kwargs):
        enqueue(*args, **kwargs)
        raise RuntimeError("stopped after queue append")

    with monkeypatch.context() as interrupted:
        interrupted.setattr(action_recovery, "_enqueue_recovery_request_if_missing", interrupt)
        with pytest.raises(RuntimeError, match="stopped after queue append"):
            observe()
    _restart(root)
    with ThreadPoolExecutor(max_workers=2) as pool:
        observations = list(pool.map(lambda _: observe(), range(2)))
    assert all(row["outcome"] == "actionable_failure" for row in observations)
    events, recovery_end = read_events(EPIC, end, root=root)
    event, = events
    action, = recovery_actions(root=root)
    action_id = action["action_id"]
    assert event.payload["action_id"] == action_id
    request = action["recovery"]["evidence"]["team_check_request"]
    assert request["obligation"] == "epic_plan_role_sign_off"
    assert request["obligation_evidence"]["role"] == "epic_manager"
    assert request["obligation_evidence"]["architecture_unit"] == unit.review_unit_id
    assert request["obligation_evidence"]["plan_revision"] == revision
    assert request["obligation_evidence"]["sign_offs"] == {"epic_architect": architect["evidence_snapshot_id"]}
    assert "epic/epic_001" in request["allowed_scope"]
    assert not read_incident_budget(action_id, root=root)["operations"]
    assert dispatch_feature(CHILD, "boss", root=root).ok is False
    assert not read_doc(CHILD, root=root).meta.approved_at
    assert not read_events(CHILD, 0, root=root)[0]

    calls = []

    async def transport(turn, **kwargs):
        calls.append(turn.role)
        assert turn.incident_turn.incident_id == action_id
        assert turn.cwd == checkout
        if result == "signed":
            sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)
        return RoleResult(text="Finished reviewing the Epic.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    if result == "changed":
        doc = read_doc(EPIC, root=checkout)
        doc.body += "\nUpdated scope.\n"
        write_doc(doc, root=checkout)
        assert canonical_plan_revision(EPIC, root=root) != revision
    if result == "signed":
        # A second interruption after checkpoint staging can outlive the
        # observation freshness window. Reopen it and recheck actual evidence.
        with _graph_lock(EPIC):
            staged = team_delivery.filter_team_delivery_events(EPIC, events, root=root)
            assert staged == events
            _commit_classified_queue_batch(
                EPIC, "epic", _staged_messages_from_queue_events(staged, root),
                current_offset=end, new_offset=recovery_end, root=root, feature_id=None,
            )
        _restart(root)
    _run_queue_delivery(EPIC, "epic", root, None, retry_staged=True)
    when = datetime.now(timezone.utc)
    observed = observe()
    checked = load_action(action_id, root=root)["check_restoration"]
    assert read_events(EPIC, end, root=root)[1] == recovery_end
    assert not epic_plan_approved(EPIC, root=root)
    assert not read_events(CHILD, 0, root=root)[0]
    if result == "changed":
        assert not calls
        assert observed["outcome"] == "passive_wait"
        assert not checked["verified"]
        assert not read_incident_budget(action_id, root=root)["operations"]
    else:
        assert calls == ["epic_manager"]
        assert len(read_incident_budget(action_id, root=root)["operations"]) == 1
        if result == "signed":
            assert observed["reason"] == "human_plan_approval_pending"
            assert checked["verified"] and not checked["delivery_verified"]
            readiness = compute_epic_plan_readiness(EPIC, root=root)
            assert readiness.can_approve_plan and readiness.plan_revision == revision
            manager = readiness.sign_offs["epic_manager"]
            assert manager["plan_revision"] == revision
            assert manager["architecture_review_unit_id"] == unit.review_unit_id
            assert checked["evidence_snapshot_id"] == manager["evidence_snapshot_id"]
            assert manager["evidence_snapshot_id"] != architect["evidence_snapshot_id"]
            view, = team_delivery_views(root)["team_checks"]
            assert view["periodic_check"]["restoration"]["state"] == "restored"
            assert view["periodic_check"]["lifecycle"]["last_action_result"] == "verified"
            assert dispatch_feature(CHILD, "boss", root=root).ok is False
            assert approve_epic_plan(EPIC, root=root)["ok"]
            assert epic_plan_approved(EPIC, root=root)
            assert read_doc(CHILD, root=root).meta.approved_at
        else:
            assert observed["reason"] == "original_incident_budget_exhausted"
            assert not checked["verified"]
            assert observe()["reason"] == "original_incident_budget_exhausted"
            assert read_events(EPIC, end, root=root)[1] == recovery_end
            assert calls == ["epic_manager"]


@pytest.mark.parametrize("change", [
    None, "plan", "approval_with_plan_change", "architecture", "dependencies", "missing_receipt",
    "missing_checkpoint", "invalid_cursor",
])
def test_manager_receipt_postchecks_after_human_approval(epic, monkeypatch, change):
    root, checkout, architect, unit, revision, end = epic
    when = datetime.now(timezone.utc) - timedelta(minutes=35)

    def observe():
        rows = team_delivery.reconcile_team_delivery(root, clock=lambda: when)
        return next(row for row in rows if row["owner_id"] == EPIC)

    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    when += timedelta(minutes=30)
    assert observe()["outcome"] == "actionable_failure"
    action, = recovery_actions(root=root)
    action_id = action["action_id"]
    original = action["recovery"]["evidence"]["team_check_request"]
    original_budget = read_incident_budget(action_id, root=root)
    assert not original_budget["operations"]
    calls = []

    async def transport(turn, **kwargs):
        assert turn.cwd == checkout
        assert turn.role == "epic_manager"
        assert turn.incident_turn.incident_id == action_id
        calls.append(turn.incident_turn.operation_id)
        assert sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)["newly_signed"]
        return RoleResult(text="Reviewed the Epic plan.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    _run_queue_delivery(EPIC, "epic", root, None, retry_staged=True)
    events, consumed = read_events(EPIC, end, root=root)
    assert [event.type for event in events] == ["BranchActionRecoveryRequested"]
    assert kickoff._queue_offset(EPIC, "epic", root=root, feature_id=None) == consumed
    assert not load_action(action_id, root=root).get("check_restoration", {}).get("verified")
    assert not dispatch_feature(CHILD, "boss", root=root).ok
    readiness = compute_epic_plan_readiness(EPIC, root=root)
    assert readiness.can_approve_plan
    manager = readiness.sign_offs["epic_manager"]
    assert manager["plan_revision"] == revision
    assert manager["architecture_review_unit_id"] == unit.review_unit_id

    with monkeypatch.context() as approval:
        if change == "approval_with_plan_change":
            def write_changed_approval(doc, *, root):
                if doc.meta.id == EPIC:
                    doc.body += "\nUpdated scope during approval.\n"
                return write_doc(doc, root=root)

            approval.setattr(approvals, "write_doc", write_changed_approval)
        assert approve_epic_plan(EPIC, root=root)["ok"]
    approval_rev = canonical_plan_revision(EPIC, root=root)
    assert approval_rev != revision
    assert epic_plan_approved(EPIC, root=root)
    assert compute_epic_plan_readiness(EPIC, root=root) is None
    assert [event.type for event in read_events(EPIC, consumed, root=root)[0]] == ["EpicPlanApproved"]

    if change == "plan":
        doc = read_doc(EPIC, root=checkout)
        doc.body += "\nUpdated scope after approval.\n"
        write_doc(doc, root=checkout)
    elif change == "architecture":
        (checkout / "DESIGN.md").write_text("# Changed design\n")
        _git(checkout, "commit", "-am", "Change reviewed architecture")
    elif change == "dependencies":
        from cascade.epic.dependency_manifests import (
            DependencyEntry, DependencyManifestDraft, read_dependency_manifest, write_dependency_manifest,
        )

        manifest = read_dependency_manifest(EPIC, root=root)
        target = manifest.target_environment
        entry = DependencyEntry("dep_new", "1", "local", "sha256:" + "a" * 64,
                                target, "workspace", "verify", "none", "verify new dependency")
        write_dependency_manifest(
            EPIC, DependencyManifestDraft(target, None, False, (entry,)),
            root=root, expected_revision=manifest.revision,
        )
    elif change == "missing_receipt":
        path = sidecar_path(EPIC, root=root)
        path.unlink()
        _git(checkout, "commit", "-am", "Remove unavailable role receipts")
    elif change == "invalid_cursor":
        graph = ensure_epic_graph(EPIC, root=root)
        graph.update_state(checkpoint.thread_config(EPIC), {
            "last_queue_offset": str(consumed),
        }, as_node="manager")

    _restart(root)
    if change == "missing_checkpoint":
        checkpoint.checkpoint_path(EPIC, root=root).unlink()
    when = datetime.now(timezone.utc)
    head = _git(checkout, "rev-parse", "HEAD")
    queue = read_events(EPIC, end, root=root)
    budget = read_incident_budget(action_id, root=root)
    for key in ("incident_id", "original_admitted_at", "bindings"):
        assert budget[key] == original_budget[key]
    assert list(budget["operations"]) == calls
    assert len(calls) == budget["charged"]["paid_turns"] == 1
    observe()
    result = load_action(action_id, root=root)
    receipt = result["check_restoration"]
    assert receipt["original_generation"] == original["dedup_key"]
    assert not receipt["delivery_verified"]
    if change is None:
        assert result["recovery_state"] == "completed"
        assert receipt["verified"] and receipt["reason"] == "exact_epic_role_receipt_proven"
        assert receipt["sign_offs"] == {
            "epic_manager": manager["evidence_snapshot_id"],
            "epic_architect": architect["evidence_snapshot_id"],
        }
    else:
        assert not receipt["verified"]
        assert result["recovery_state"] != "completed"
        if change in {"missing_checkpoint", "invalid_cursor"}:
            assert receipt["reason"] == "original_obligation_evidence_unavailable"

    when += timedelta(minutes=15)
    observe()
    assert recovery_actions(root=root) == [result]
    assert read_incident_budget(action_id, root=root) == budget
    assert read_events(EPIC, end, root=root) == queue
    assert _git(checkout, "rev-parse", "HEAD") == head
    assert len(calls) == 1


def test_waits_and_local_activity_defer_planning_admission(epic):
    root, checkout, _, _, _, end = epic
    when = datetime.now(timezone.utc) - timedelta(hours=1)

    def observe():
        return team_delivery.reconcile_owner_delivery(root, EPIC, clock=lambda: when)

    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    when -= timedelta(seconds=1)
    assert observe()["reason"] == "observation_clock_rollback"
    when += timedelta(minutes=30)
    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    when += timedelta(seconds=1)
    _git(checkout, "commit", "--allow-empty", "-m", "Local owner checkpoint")
    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    assert team_delivery._saved(root, EPIC)["lifecycle"]["last_progress_source"] == "owner_commit"
    with _graph_lock(EPIC), ThreadPoolExecutor(max_workers=1) as pool:
        assert pool.submit(observe).result(timeout=10)["reason"] == "live_owner"
    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    path = checkout / "local-note"
    path.write_text("local work")
    when += timedelta(minutes=30)
    assert observe()["reason"] == "dirty_owned_checkout_unproved_provenance"
    assert team_delivery._saved(root, EPIC)["lifecycle"]["last_progress_source"] == "owned_checkout_changes"
    path.unlink()
    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    append_event(EPIC, Event(type="TeamMessage", ts=when, dest=EPIC, payload={"body": "New input"}), root=root)
    assert observe()["reason"] == "resume_durable_queue"
    assert read_events(EPIC, end, root=root)[0]
    _restart(root)
    checkpoint.checkpoint_path(EPIC, root=root).rename(root / "offline.db")
    assert observe()["reason"] == "checkpoint_unavailable"
    checkout.rename(checkout.with_name("unavailable-owner"))
    assert observe()["reason"] == "registered_owner_unavailable"
    assert not recovery_actions(root=root)


@pytest.mark.parametrize("clock_state", ["current", "before_admission", "before_high_water"])
def test_operator_answer_rejoins_canonical_planning_action(epic, monkeypatch, clock_state):
    root, checkout, _, _, revision, end = epic
    admitted_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    high_water = admitted_at + timedelta(minutes=2)
    when = admitted_at - timedelta(seconds=team_delivery.LIFECYCLE_INACTIVITY_SECONDS)

    def clock():
        return when

    def observe():
        return team_delivery.reconcile_owner_delivery(root, EPIC, clock=clock)

    assert observe()["reason"] == "planning_inactivity_threshold_pending"
    when = admitted_at
    admitted = observe()
    assert admitted["outcome"] == "actionable_failure"
    action, = recovery_actions(root=root)
    action_id = action["action_id"]
    original_budget = read_incident_budget(action_id, root=root)
    published = operator_decisions.publish_operator_request(
        action_id, owner_id=EPIC, role="epic_manager", generation=decision_generation(action),
        presentation={
            "objective": "Review the current plan scope",
            "affected_ids": [EPIC, CHILD],
            "evidence_ref": admitted["evidence_ref"],
            "decision": "Proceed with the displayed scope?",
            "choices": [{"id": "keep", "label": "Keep scope", "consequence": "Review for sign-off"}],
            "text_limit": 0,
        },
        root=root,
    )
    assert published["status"] == "waiting"
    request = published["request"]
    when = high_water
    assert observe()["reason"] == "operator_decision_pending"
    assert team_delivery._saved(root, EPIC)["lifecycle"]["clock_high_water"] == high_water.isoformat()
    when = {
        "current": high_water,
        "before_admission": admitted_at - timedelta(seconds=1),
        "before_high_water": high_water - timedelta(seconds=1),
    }[clock_state]
    monkeypatch.setattr(team_delivery, "_utcnow", clock)
    calls = []

    async def transport(turn, **kwargs):
        assert turn.cwd == checkout
        assert turn.role == "epic_manager"
        assert turn.incident_turn.incident_id == action_id
        calls.append(turn.incident_turn.operation_id)
        sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)
        return RoleResult(text="Reviewed the operator's decision.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)

    def submit():
        return operator_decisions.submit_operator_answer(
            action_id, request["request_id"], root=root, generation=request["generation"],
            evidence_ref=request["evidence_ref"], answer={"choice_id": "keep"},
            authenticated_human=AuthenticatedHuman("local:operator"),
        )

    assert submit()["status"] == "queued"
    assert kickoff.wait_for_background_kickoffs()
    saved, = operator_decisions.read_operator_decisions(root=root, owner_id=EPIC)
    assert saved["saved"] and saved["queued"]
    assert saved["answer"] == {"choice_id": "keep", "principal": "local:operator"}
    events, cursor = read_events(EPIC, end, root=root)
    assert [event.type for event in events] == ["BranchActionRecoveryRequested", OPERATOR_ANSWER_EVENT]
    assert events[-1].payload["dispatch_id"] == saved["dispatch_id"]
    assert kickoff._queue_offset(EPIC, "epic", root=root, feature_id=None) == cursor
    assert not load_action(action_id, root=root)["check_restoration"]["verified"]
    messages = ensure_epic_graph(EPIC, root=root).get_state(checkpoint.thread_config(EPIC)).values["messages"]
    manager = next(message["content"] for message in reversed(messages) if message["role"] == "epic_manager")

    assert submit() == saved
    assert kickoff.wait_for_background_kickoffs()
    assert read_events(EPIC, end, root=root) == (events, cursor)
    budget = read_incident_budget(action_id, root=root)
    if clock_state == "current":
        assert calls == [saved["dispatch_id"]], manager
        assert list(budget["operations"]) == calls
        for key in ("incident_id", "original_admitted_at", "bindings"):
            assert budget[key] == original_budget[key]
        assert saved["outcome"] == "provider_settled"
        assert observe()["reason"] == "human_plan_approval_pending"
        assert load_action(action_id, root=root)["check_restoration"]["verified"]
        assert not epic_plan_approved(EPIC, root=root)
    else:
        assert not calls
        assert budget == original_budget
        assert saved["outcome"] == "awaiting_independent_verification"
        assert "operator_answer_evidence_changed" in manager


def test_planning_cadence_is_independent_of_review_polling(tmp_path, monkeypatch):
    from cascade import automation

    root = make_repo(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled = true\npoll_seconds = 3600\n")
    automation.reset_automation_memory()
    tick = 0
    passes = []
    monkeypatch.setattr(automation.time, "monotonic", lambda: tick)
    monkeypatch.setattr(team_delivery, "reconcile_team_delivery",
                        lambda _root, *, planning_only: passes.append(planning_only))
    monkeypatch.setattr("cascade.review.poll_feature_reviews", lambda _root: None)
    monkeypatch.setattr("cascade.review_health.reconcile_open_review_health", lambda _root: None)
    monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts", lambda **_: None)

    automation.poll_reviews(root)
    assert passes == [True, False]
    tick = 899
    automation.poll_reviews(root)
    assert passes == [True, False]
    tick = 900
    automation.poll_reviews(root)
    assert passes == [True, False, True]


@pytest.mark.parametrize("mode", ["normal", "restart", "unchanged"])
def test_architect_hands_new_receipt_back_to_manager_without_idle_delay(epic, monkeypatch, mode):
    root, checkout, _, _, revision, end = epic
    with (root / "cascade.toml").open("a") as config:
        config.write("\n[automation]\nenabled = true\n")
    if mode != "unchanged":
        sidecar_path(EPIC, root=root).unlink()
        _git(checkout, "commit", "-am", "Begin planning without role receipts")
    from cascade.epic.planning_signoffs import PlanSignOffError
    store = ArchitectureReviewStore(ProjectContext.colocated(root))
    store.set_acceptance_hold((EPIC,), "pending-review")
    calls = []

    async def transport(turn, **kwargs):
        calls.append(turn.role)
        if len(calls) == 1:
            with pytest.raises(PlanSignOffError, match="architecture_publication_pending"):
                sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)
        else:
            if turn.role == "epic_architect":
                store.clear_matching_acceptance_hold((EPIC,), "pending-review")
            receipt = sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)
            assert receipt["newly_signed"] == (mode != "unchanged")
        return RoleResult(text="Reviewed current evidence.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    append_event(EPIC, Event(type="FeatureMinted", ts=datetime.now(timezone.utc), dest=EPIC,
                             payload={"feature_id": CHILD}), root=root)
    _run_queue_delivery(EPIC, "epic", root, None, retry_staged=True)
    assert calls == list(ROLES)
    assert store.acceptance_hold(EPIC) is None
    if mode == "restart":
        kickoff.clear_kickoff_delivery_state()
        _restart(root)
        team_delivery.reconcile_team_delivery(root, planning_only=True)
    else:
        from cascade.watchdog.loop import _event_tick
        _event_tick(root)
        assert kickoff.wait_for_background_kickoffs()
    if mode == "unchanged":
        assert not recovery_actions(root=root)
        assert team_delivery.reconcile_owner_delivery(root, EPIC)["reason"] == "planning_inactivity_threshold_pending"
        return
    action, = recovery_actions(root=root)
    assert action["recovery"]["evidence"]["obligation_evidence"]["role"] == "epic_manager"
    team_delivery.reconcile_owner_delivery(root, EPIC)
    _run_queue_delivery(EPIC, "epic", root, None, retry_staged=True)
    kickoff.deliver_planning_handoffs(root)
    _run_queue_delivery(EPIC, "epic", root, None, retry_staged=True)
    assert calls == [*ROLES, "epic_manager"]
    assert [ev.type for ev in read_events(EPIC, end, root=root)[0]] == [
        "FeatureMinted", "BranchActionRecoveryRequested",
    ]
    assert load_action(action["action_id"], root=root)["check_restoration"]["verified"]
    assert compute_epic_plan_readiness(EPIC, root=root).can_approve_plan
    assert not epic_plan_approved(EPIC, root=root)
    assert not read_events(CHILD, 0, root=root)[0]
