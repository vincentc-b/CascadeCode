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

    from cascade.cli import main
    from cascade.task.operator_decisions import read_operator_decisions

    (target / "cascade.toml").write_text(f'tracking_repository = "{tracking}"\n')
    commit_board(target)
    product_head = head_sha(target)
    request, = [row["request"] for row in read_operator_decisions(root=tracking, owner_id=parent.meta.id)]
    main(["cancel", child.meta.id, "--root", str(target), "--reason", REASON,
          "--supersession-id", result["request_id"]])
    main([
        "cancel-disposition", "continue_reduced_scope", "--root", str(target),
        "--action-id", request["action_id"], "--request-id", request["request_id"],
        "--generation", request["generation"], "--evidence-ref", request["evidence_ref"],
    ])
    feedback, = read_doc_in_worktree(parent.meta.id, tracking).meta.cancellation_feedback
    assert feedback.disposition == "continue_reduced_scope"
    assert head_sha(target) == product_head
    assert not (target / ".cascade" / "executions.json").exists()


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


@pytest.mark.parametrize("tier", ["epic", "feature"])
def test_terminal_checkpoint_resume_from_cli_writes_only_registered_parent(tmp_path, monkeypatch, tier):
    from cascade import cancellation_feedback
    from cascade.cli import main
    from cascade.workspace.integration_worktree import merged_board_readonly

    root, owner, parent, child = _scenario(tmp_path, tier)
    parent_id, child_id = parent.meta.id, child.meta.id
    retained = read_doc_in_worktree(parent_id, root).meta.path
    retained_bytes, retained_head = retained.read_bytes(), head_sha(root)
    real_record = cancellation_feedback.record_parent_cancellation_feedback
    def interrupt_feedback(*args, **kwargs):
        raise OSError("lost after cleanup")

    monkeypatch.setattr(cancellation_feedback, "record_parent_cancellation_feedback", interrupt_feedback)
    result = admit_child_supersession(
        child_id, parent.sha, REASON, parent_id=parent_id, parent_tier=tier,
        root=root, authenticated_human=OPERATOR,
    )
    assert result["prerequisite"] == "lost after cleanup"
    terminal = read_doc_in_worktree(child_id, owner)
    assert terminal.meta.cancellation_request_id == result["request_id"]
    assert cancellation_feedback.cancellation_dispatch_gated(
        parent.meta, board=merged_board_readonly(root), root=root,
    )
    monkeypatch.setattr(cancellation_feedback, "record_parent_cancellation_feedback", real_record)

    def unexpected_teardown(*args, **kwargs):
        pytest.fail("terminal feedback repair repeated teardown")

    monkeypatch.setattr(cancellation, "_teardown_owned_artifacts", unexpected_teardown)
    arguments = ["cancel", child_id, "--root", str(root), "--reason", REASON,
                 "--supersession-id", result["request_id"]]
    main(arguments)
    repaired = read_doc_in_worktree(parent_id, owner)
    main(arguments)
    assert repaired.sha == read_doc_in_worktree(parent_id, owner).sha
    feedback, = repaired.meta.cancellation_feedback
    assert (feedback.cancelled_at, feedback.request_id, feedback.plan_revision) == (
        terminal.meta.cancelled_at, result["request_id"], parent.sha,
    )
    assert terminal.sha == read_doc_in_worktree(child_id, owner).sha
    assert (retained.read_bytes(), head_sha(root)) == (retained_bytes, retained_head)


@pytest.mark.parametrize("divergent", [False, True])
def test_retained_copy_reconciliation_keeps_git_and_path_provenance(tmp_path, divergent):
    from dataclasses import replace

    from cascade.board.paths import column_dir

    root, owner, parent, child = _scenario(tmp_path, "epic")
    child_id, parent_id = child.meta.id, parent.meta.id
    result = admit_child_supersession(
        child_id, parent.sha, REASON, parent_id=parent_id, parent_tier="epic",
        root=root, authenticated_human=OPERATOR,
    )
    canonical = read_doc_in_worktree(parent_id, owner)
    feedback = canonical.meta.cancellation_feedback.pop()
    save_doc(canonical, root=owner, previous_path=canonical.meta.path)
    retained_child = read_doc_in_worktree(child_id, owner)
    retained_child.meta.path = (
        root / column_dir("feature", "completed") / retained_child.meta.path.name
    )
    save_doc(retained_child, root=root, previous_path=retained_child.meta.path)
    retained_parent = read_doc_in_worktree(parent_id, root)
    retained_parent.meta.cancellation_feedback.append(replace(
        feedback,
        reason="different scope" if divergent else feedback.reason,
        cleanup_step=None, request_id=None, plan_revision=None,
    ))
    revision = save_doc(retained_parent, root=root, previous_path=retained_parent.meta.path)
    original_bytes = retained_parent.meta.path.read_bytes()
    resumed = cancellation.cancel_work_item(
        child_id, REASON, root=root, supersession_id=result["request_id"],
    )
    assert head_sha(root) == revision
    assert retained_parent.meta.path.read_bytes() == original_bytes
    recovered = read_doc_in_worktree(parent_id, owner).meta.cancellation_feedback
    if divergent:
        assert resumed.feedback["status"] == "feedback_conflict"
        assert not recovered
    else:
        assert resumed.feedback["status"] == "recorded"
        assert recovered == [replace(
            feedback, source_revision=revision, source_path=str(retained_parent.meta.path),
        )]


@pytest.mark.parametrize("tier", ["epic", "feature"])
def test_disposition_refuses_detached_registered_owner(tmp_path, tier):
    from tests.test_cancellation_feedback import answer_cancellation

    root, owner, parent, child = _scenario(tmp_path, tier)
    result = admit_child_supersession(
        child.meta.id, parent.sha, REASON, parent_id=parent.meta.id, parent_tier=tier,
        root=root, authenticated_human=OPERATOR,
    )
    assert result["feedback"]["status"] == "recorded"
    recorded = head_sha(owner)
    _run(["switch", "--detach"], owner)
    answer = answer_cancellation(root, parent.meta.id, child.meta.id, "continue_reduced_scope")
    assert answer == {"status": "stale_evidence"}
    assert head_sha(owner) == recorded
    _run(["switch", integration_branch(tier, parent.meta.id)], owner)
    applied = answer_cancellation(root, parent.meta.id, child.meta.id, "continue_reduced_scope")
    assert applied["outcome"] == "disposition_applied"


def test_replace_replan_admits_only_the_bound_task_until_exact_delivery(tmp_path):
    from datetime import datetime, timezone

    from cascade.board.store import move_doc
    from cascade.cancellation_feedback import cancellation_dispatch_gated, project_cancellation_feedback
    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event
    from cascade.workspace.integration_worktree import merged_board_readonly
    from tests.test_cancellation_feedback import choose

    root, owner, parent, child = _scenario(tmp_path, "feature")
    replacement = add_doc(owner, id="task_002", title="Replacement", tier="task", parent=parent.meta.id)
    other = add_doc(owner, id="task_003", title="Other", tier="task", parent=parent.meta.id)
    result = admit_child_supersession(
        child.meta.id, parent.sha, REASON, parent_id=parent.meta.id, parent_tier="feature",
        root=root, authenticated_human=OPERATOR, replacement_id=replacement.meta.id,
        replacement_revision=read_doc_in_worktree(replacement.meta.id, owner).sha,
    )
    assert result["feedback"]["status"] == "recorded"
    choose(root, parent.meta.id, child.meta.id, "replace_replan")

    def held(dispatch_id=None):
        board = merged_board_readonly(root)
        return cancellation_dispatch_gated(
            board.by_id[parent.meta.id], root=root, board=board, dispatch_id=dispatch_id,
        )

    assert held() and held(other.meta.id)
    assert not held(replacement.meta.id)
    move_doc(replacement.meta.id, "completed", root=owner)
    assert held()
    merge_sha = head_sha(owner)
    append_event(parent.meta.id, Event(
        type="TaskMerged", ts=datetime.now(timezone.utc), dest=parent.meta.id,
        payload={"task_id": replacement.meta.id, "merge_sha": merge_sha,
                 "target_branch": integration_branch("feature", parent.meta.id)},
    ), root=root)
    assert not held()
    assert not held(other.meta.id)
    child_meta = read_doc_in_worktree(child.meta.id, owner).meta
    assert project_cancellation_feedback(child_meta, root=root)["accepted_replacement"] == replacement.meta.id
    cancellation.cancel_work_item(
        child.meta.id, REASON, root=root, supersession_id=result["request_id"],
    )
    feedback, = read_doc_in_worktree(parent.meta.id, owner).meta.cancellation_feedback
    assert feedback.accepted_delivery == merge_sha


@pytest.mark.parametrize("tier", ["epic", "feature"])
def test_cancel_parent_resumes_and_retains_original_child_evidence(tmp_path, monkeypatch, tier):
    from cascade.workspace.integration_worktree import CancellationTeardownResult
    from tests.test_cancellation_feedback import answer_cancellation

    root, owner, parent, child = _scenario(tmp_path, tier)
    retired = admit_child_supersession(
        child.meta.id, parent.sha, REASON, parent_id=parent.meta.id, parent_tier=tier,
        root=root, authenticated_human=OPERATOR,
    )
    assert retired["feedback"]["status"] == "recorded"
    real_teardown = cancellation._teardown_owned_artifacts

    def pause_parent(doc, *args, **kwargs):
        assert doc.meta.id == parent.meta.id
        return CancellationTeardownResult(False, "remove_worktree", "interrupted after staging")

    monkeypatch.setattr(cancellation, "_teardown_owned_artifacts", pause_parent)
    pending = answer_cancellation(root, parent.meta.id, child.meta.id, "cancel_parent")
    assert pending["outcome"] == "parent_cancellation_pending"
    assert owner.exists()
    monkeypatch.setattr(cancellation, "_teardown_owned_artifacts", real_teardown)
    for _ in range(2):
        applied = answer_cancellation(root, parent.meta.id, child.meta.id, "cancel_parent")
        assert applied["outcome"] == "disposition_applied", applied
    assert not owner.exists()
    stored = read_doc_in_worktree(parent.meta.id, root)
    assert stored.meta.status == "cancelled"
    assert stored.meta.cancellation_source_revision
    assert stored.meta.cancellation_feedback[0].request_id == retired["request_id"]
    assert read_doc_in_worktree(child.meta.id, root).meta.status == "cancelled"

def test_admitted_task_resumes_partial_teardown_only_at_its_original_ref(tmp_path, monkeypatch):
    import subprocess

    from cascade.workspace import integration_worktree as worktrees

    root, owner, parent, child = _scenario(tmp_path, "feature")
    child_id = child.meta.id
    checkout = _checkout(root, "task", child_id)
    branch = integration_branch("task", child_id)
    base = head_sha(checkout)
    options = dict(
        parent_id=parent.meta.id, parent_tier="feature", root=root, authenticated_human=OPERATOR,
    )
    real_git = worktrees._git

    def fail_delete(checkout, *args, **kwargs):
        if args == ("branch", "-D", branch):
            return subprocess.CompletedProcess(args, 1, "", "interrupted branch deletion")
        return real_git(checkout, *args, **kwargs)

    monkeypatch.setattr(worktrees, "_git", fail_delete)
    first = admit_child_supersession(child_id, parent.sha, REASON, **options)
    assert first["cleanup"] == "pending"
    assert not checkout.exists()
    assert first["feedback"]["cleanup_step"] == "delete_branch"
    monkeypatch.setattr(worktrees, "_git", real_git)
    ref = f"refs/heads/{branch}"
    moved = head_sha(owner)
    _run(["update-ref", ref, moved, base], root)
    held = admit_child_supersession(child_id, parent.sha, REASON, **options)
    assert held["cleanup"] == "pending"
    assert "reconcile the registered child checkout" in held["prerequisite"]
    assert _run(["rev-parse", ref], root).stdout.strip() == moved
    _run(["update-ref", ref, base, moved], root)
    resumed = admit_child_supersession(child_id, parent.sha, REASON, **options)
    assert resumed["cleanup"] == "complete", resumed
    assert resumed["feedback"]["status"] == "recorded"
