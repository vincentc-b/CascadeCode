"""Direct-child admission and real Git lifecycle/dispatch integration."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Event

import pytest

from cascade import cancellation
from cascade.agent.mcp_wrappers import ToolEffectCollector, dispatch_planning_tool
from cascade.board.gitutil import _run, head_sha
from cascade.board.store import read_doc_in_worktree, save_doc
from cascade.board.supersession import (
    admit_child_supersession,
    read_supersession_admission,
    supersession_evidence_ref,
)
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.task.action_recovery import create_or_load_action
from cascade.task.operator_decisions import decision_generation, record_operator_answer
from cascade.watchdog.dispatch import dispatch_feature, dispatch_task
from cascade.workspace.integration_worktree import (
    IntegrationWorktree,
    integration_branch,
    integration_worktree_path,
    load_registry,
    save_registry,
)
from cascade.workspace.operator_decisions import publish_operator_request
from tests.support import add_doc, commit_board, make_repo

REASON = "The operator redirected this scope"
OPERATOR = AuthenticatedHuman("operator")


def _checkout(root, tier, work_id):
    branch = integration_branch(tier, work_id)
    path = integration_worktree_path(tier, work_id, trunk=root)
    base = head_sha(root)
    _run(["worktree", "add", "-b", branch, str(path), base], root)
    save_registry(
        root,
        [*load_registry(root), IntegrationWorktree(tier, work_id, branch, path, base)],
    )
    return path


def _scenario(tmp_path, tier):
    root = make_repo(tmp_path)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    if tier == "feature":
        add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    commit_board(root)
    parent_id = "epic_001" if tier == "epic" else "feat_001"
    child_id = "feat_001" if tier == "epic" else "task_001"
    child_tier = "feature" if tier == "epic" else "task"
    owner = _checkout(root, tier, parent_id)
    parent = read_doc_in_worktree(parent_id, owner)
    previous = parent.meta.path
    parent.meta.path = previous.parent.parent / "2_active" / previous.name
    parent.meta.status = "active"
    save_doc(parent, root=owner, previous_path=previous)
    child = add_doc(
        owner, id=child_id, title="Child", tier=child_tier, parent=parent_id
    )
    if tier == "epic":
        child.meta.approved_at = datetime.now(timezone.utc)
        save_doc(child, root=owner, previous_path=child.meta.path)
    return root, owner, parent, child


@pytest.mark.parametrize(
    "tier,dispatch", [("epic", dispatch_feature), ("feature", dispatch_task)]
)
def test_admission_fences_direct_dispatch_during_interruption_and_replays(
    tmp_path,
    monkeypatch,
    tier,
    dispatch,
):
    root, owner, parent, child = _scenario(tmp_path, tier)
    parent_id, child_id = parent.meta.id, child.meta.id
    options = dict(
        parent_id=parent_id, parent_tier=tier, root=root, authenticated_human=OPERATOR
    )
    held, release, dispatch_entered = Event(), Event(), Event()
    original = cancellation.cancel_work_item

    def interrupted(*args, **kwargs):
        held.set()
        assert release.wait(10)
        raise OSError("interrupted after admission")

    def attempt_dispatch():
        dispatch_entered.set()
        return dispatch(child_id, "boss", root=root, expected_parent=parent_id)

    monkeypatch.setattr(cancellation, "cancel_work_item", interrupted)
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(
            admit_child_supersession, child_id, parent.sha, REASON, **options
        )
        try:
            assert held.wait(10)
            assert read_doc_in_worktree(child_id, owner).meta.status == "backlog"
            generation = read_supersession_admission(child_id, root=root)
            second = pool.submit(attempt_dispatch)
            assert dispatch_entered.wait(5)
            assert not second.done()
        finally:
            release.set()
        assert first.result().get("prerequisite") == "interrupted after admission"
        assert second.result().reason == "child_supersession_admitted"
    assert generation is not None
    assert generation.owner_root == str(owner)
    assert generation.parent_revision == parent.sha

    monkeypatch.setattr(cancellation, "cancel_work_item", original)
    assert dispatch(child_id, "human", root=root).detail == generation.request_id
    conflict = admit_child_supersession(
        child_id, parent.sha, "different reason", **options
    )
    assert conflict["status"] == "refused"
    assert conflict["dispatch_fenced"]
    assert "conflicting" in conflict["prerequisite"]

    replay = admit_child_supersession(child_id, parent.sha, REASON, **options)
    assert (replay["status"], replay["cleanup"]) == ("replayed", "complete")
    assert (
        admit_child_supersession(child_id, parent.sha, REASON, **options)["cleanup"]
        == "complete"
    )
    stored = read_doc_in_worktree(child_id, owner)
    assert stored.meta.status == "cancelled"
    assert stored.meta.approved_at == child.meta.approved_at
    assert stored.meta.depends_on == child.meta.depends_on
    assert stored.meta.parent == parent_id
    assert stored.body == child.body
    assert read_doc_in_worktree(parent_id, root).meta.status == "backlog"


def test_team_tool_requires_an_exact_authenticated_decision(tmp_path):
    root, owner, parent, child = _scenario(tmp_path, "epic")
    action_id = "scope-change"
    action = create_or_load_action(
        action_id,
        "supersession",
        root=root,
        attempt_bound=1,
        owning_team={"kind": "epic_team", "work_id": parent.meta.id},
        evidence={"affected_work_id": child.meta.id},
    )
    generation = decision_generation(action)
    evidence_ref = supersession_evidence_ref(
        parent.meta.id, child.meta.id, parent.sha, REASON
    )
    published = publish_operator_request(
        action_id,
        owner_id=parent.meta.id,
        role="epic_manager",
        root=root,
        generation=generation,
        presentation={
            "objective": REASON,
            "affected_ids": [parent.meta.id, child.meta.id],
            "evidence_ref": evidence_ref,
            "decision": "Retire this Feature?",
            "choices": [
                {"id": "accept_supersession", "label": "Retire", "consequence": REASON}
            ],
            "text_limit": 0,
        },
    )
    request = published["request"]
    args = dict(
        child_id=child.meta.id,
        parent_revision=parent.sha,
        reason=REASON,
        action_id=action_id,
        decision_ref=request["request_id"],
    )

    def invoke(**overrides):
        return dispatch_planning_tool(
            "epic",
            "supersede_feature",
            {**args, **overrides},
            scope_id=parent.meta.id,
            repo_root=root,
            collector=ToolEffectCollector(),
            role="epic_manager",
        )

    with pytest.raises(PermissionError):
        invoke(authenticated_human={"subject": "operator"})
    assert invoke()["status"] == "refused"
    assert record_operator_answer(
        action_id,
        request["request_id"],
        generation=generation,
        evidence_ref=evidence_ref,
        answer={"choice_id": "accept_supersession"},
        authenticated_human=OPERATOR,
        root=root,
    )["saved"]
    assert invoke(reason="unreviewed reason")["status"] == "refused"
    assert invoke()["cleanup"] == "complete"
    admission = read_supersession_admission(child.meta.id, root=root)
    assert admission.authority == "accept_supersession:operator"


def test_stale_and_dirty_work_remains_unmodified(tmp_path):
    root, owner, parent, child = _scenario(tmp_path, "feature")
    options = dict(
        parent_id=parent.meta.id,
        parent_tier="feature",
        root=root,
        authenticated_human=OPERATOR,
    )
    assert (
        "revision changed"
        in admit_child_supersession(child.meta.id, "b" * 40, REASON, **options)[
            "prerequisite"
        ]
    )
    task_checkout = _checkout(root, "task", child.meta.id)
    dirty = task_checkout / "work.txt"
    dirty.write_text("preserve me")
    refused = admit_child_supersession(child.meta.id, parent.sha, REASON, **options)
    assert "dirty child checkout" in refused["prerequisite"]
    assert not refused["dispatch_fenced"]
    assert dirty.read_text() == "preserve me"
    assert read_doc_in_worktree(child.meta.id, owner).meta.status == "backlog"
    dirty.unlink()
    assert (
        admit_child_supersession(child.meta.id, parent.sha, REASON, **options)[
            "cleanup"
        ]
        == "complete"
    )
    assert not task_checkout.exists()


@pytest.mark.parametrize(
    "tier,dispatch", [("epic", dispatch_feature), ("feature", dispatch_task)]
)
def test_split_roots_share_admission_and_leave_product_untouched(
    tmp_path, tier, dispatch
):
    from cascade.board.context import set_project_context
    from cascade.workspace.types import ProjectContext

    target = make_repo(tmp_path / "product")
    (target / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    commit_board(target)
    tracking, _, parent, child = _scenario(tmp_path / "tracking", tier)
    # Split projects store the plans in tracking rather than the integration checkout.
    _run(["merge", "--ff-only", integration_branch(tier, parent.meta.id)], tracking)
    product_head = head_sha(target)
    set_project_context(ProjectContext.split(target, tracking))
    try:
        result = admit_child_supersession(
            child.meta.id,
            parent.sha,
            REASON,
            parent_id=parent.meta.id,
            parent_tier=tier,
            root=target,
            authenticated_human=OPERATOR,
        )
        assert result["cleanup"] == "complete", result
        assert result["owner_root"] == str(tracking)
        assert read_doc_in_worktree(child.meta.id, tracking).meta.status == "cancelled"
        assert (
            dispatch(child.meta.id, "boss", root=target).reason
            == "child_supersession_admitted"
        )
        assert head_sha(target) == product_head
        assert (
            read_supersession_admission(child.meta.id, root=tracking).request_id
            == result["request_id"]
        )
        assert not (target / ".cascade" / "supersession-admissions").exists()
    finally:
        set_project_context(None)


@pytest.mark.parametrize("tier", ["epic", "feature"])
def test_execution_history_and_active_child_require_separate_authority(tmp_path, tier):
    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event as QueueEvent

    root, owner, parent, child = _scenario(tmp_path, tier)
    options = dict(
        parent_id=parent.meta.id,
        parent_tier=tier,
        root=root,
        authenticated_human=OPERATOR,
    )
    kind = "FeatureReadyToPlan" if tier == "epic" else "TaskDispatched"
    append_event(
        child.meta.id,
        QueueEvent(kind, datetime.now(timezone.utc), {}, child.meta.id),
        root=root,
    )
    result = admit_child_supersession(child.meta.id, parent.sha, REASON, **options)
    assert "dispatch or execution history" in result["prerequisite"]
    assert not result["dispatch_fenced"]

    previous = child.meta.path
    child.meta.status = "active"
    child.meta.path = previous.parent.parent / "2_active" / previous.name
    save_doc(child, root=owner, previous_path=previous)
    result = admit_child_supersession(child.meta.id, parent.sha, REASON, **options)
    assert "active-work authority" in result["prerequisite"]
    assert not result["dispatch_fenced"]
    assert read_doc_in_worktree(child.meta.id, owner).meta.status == "active"
