"""A validated handoff must not invalidate its own Feature base."""

import subprocess

import pytest

from cascade.board.store import read_doc, write_doc
from cascade.task import invoke_tool
from cascade.task.action_recovery import load_action
from cascade.task.execution import execution_view, mark_queued
from cascade.task.wiring import clear_task_wiring_state, load_task_tools
from cascade.task.worktree import attach_active_task_run, clear_task_runs
from cascade.task_rollup import (
    delivery_evidence_is_current,
    pending_task_merges,
    queued_delivery_evidence,
    retry_pending_task_merges,
)
from cascade.watchdog.blockage import propagate_direct_report_blockage
from cascade.watchdog.events import read_events
from cascade.workspace.integration_worktree import create_integration_worktree
from tests.support import add_doc, make_repo


def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture(autouse=True)
def _isolate_runs():
    clear_task_runs()
    clear_task_wiring_state()
    yield
    clear_task_runs()
    clear_task_wiring_state()


def _delivery(tmp_path, *, gate="none", green=True):
    root = make_repo(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\ndocs/_war_room/\n__pycache__/\n.pytest_cache/\n")
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active", children=["feat_001"])
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="active",
            parent="epic_001", children=["task_001", "task_002"])
    add_doc(root, id="task_001", title="Deliverable", tier="task", status="active", parent="feat_001")
    # Keep the parent open so its remaining gates can be checked after the
    # normal Task merge and completion reconciliation.
    add_doc(root, id="task_002", title="Independent sibling", tier="task", status="backlog", parent="feat_001")
    _git(root, "add", ".gitignore", "cascade.toml")
    _git(root, "commit", "-m", "Configure isolated validation workspace")
    feature = create_integration_worktree("feature", "feat_001", branch="feat/feat_001", base_ref="HEAD", trunk=root)
    task = create_integration_worktree("task", "task_001", branch="task/task_001", base_ref=feature.branch, trunk=root)
    if gate == "manual":
        doc = read_doc("feat_001", root=feature.path)
        doc.meta.status = "blocked"
        write_doc(doc, root=feature.path)
    if gate != "clean":
        propagated = propagate_direct_report_blockage(
            read_doc("feat_001", root=root), read_doc("task_001", root=root),
            "Previous Task delivery failed", root=root, incident_id="task_001:delivery:1",
        )
        assert propagated.ok
    if gate == "sibling":
        assert propagate_direct_report_blockage(
            read_doc("feat_001", root=root), read_doc("task_002", root=root),
            "Independent sibling decision", root=root, incident_id="task_002:delivery:1",
        ).ok
    if gate == "comment":
        from cascade.comments.store import comment
        comment("feat_001", "scope", "Human review required", blocking=True,
                blocks=["task_001"], author="human", root=root)
    run = attach_active_task_run("task_001", root=root)
    assert run is not None
    (task.path / "implementation.py").write_text("value = 42\n")
    (task.path / "test_delivery.py").write_text(
        "from implementation import value\ndef test_delivery():\n    assert value == " + ("42" if green else "43") + "\n"
    )
    _git(task.path, "add", "implementation.py", "test_delivery.py")
    _git(task.path, "commit", "-m", "Implement scoped Task\n\nCascade-Task: task_001")
    mark_queued("task_001", root=root)
    load_task_tools()
    return root, feature, task


def _accept_delivery(root):
    from cascade.feature.task_review import review_task

    assert retry_pending_task_merges(root) == []
    review = execution_view("task_001", root=root)["task_review"]
    assert review["decision"] == "pending"
    review_task("task_001", review["review_id"], "accept", feature_id="feat_001", root=root)


def test_feature_feedback_amends_one_commit_before_acceptance(tmp_path):
    from cascade.feature.task_review import review_task

    root, feature, task = _delivery(tmp_path, gate="clean")
    scope = {"root": root, "feature_id": "feat_001"}
    validation = {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]}
    initial = invoke_tool("task_001", "swe_run_tests", validation, **scope)["final_validation"]
    assert retry_pending_task_merges(root) == []
    pending = execution_view("task_001", root=root)["task_review"]
    review_task("task_001", pending["review_id"], "request_changes", "Annotate value", **scope)
    assert not pending_task_merges(root)
    assert not (feature.path / "implementation.py").exists()
    (task.path / "implementation.py").write_text("value: int = 42\n")
    revised = invoke_tool("task_001", "swe_commit", {"message": "Annotate value"}, **scope)
    assert revised != initial["deliverable_sha"]
    assert _git(task.path, "rev-parse", "HEAD^") == initial["feature_base_sha"]
    validated = invoke_tool("task_001", "swe_run_tests", validation, **scope)["final_validation"]
    assert validated["deliverable_sha"] == revised
    _accept_delivery(root)
    assert retry_pending_task_merges(root) == ["task_001"]
    assert (feature.path / "implementation.py").read_text() == "value: int = 42\n"


@pytest.mark.parametrize("gate", ["none", "sibling", "manual", "comment"])
def test_blocked_parent_does_not_change_validated_head_during_handoff(tmp_path, gate):
    root, feature, task = _delivery(tmp_path, gate=gate)
    feature_head = _git(feature.path, "rev-parse", "HEAD")
    result = invoke_tool("task_001", "swe_run_tests",
                         {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
                         root=root, feature_id="feat_001")
    assert result["exit_code"] == 0
    evidence = result["final_validation"]
    assert queued_delivery_evidence("task_001", root=root) == evidence
    assert evidence["feature_base_sha"] == feature_head
    assert _git(feature.path, "rev-parse", "HEAD") == feature_head
    assert delivery_evidence_is_current("task_001", evidence, root=root)
    assert read_doc("feat_001", root=root).meta.monitoring_blockers

    # The real finished-turn path replays the evidence before normal merge.
    from cascade.task.graph import _auto_merge_finished_task
    _auto_merge_finished_task("task_001", root)
    _accept_delivery(root)
    retry_pending_task_merges(root)
    events, _ = read_events("feat_001", 0, root=root)
    merged = [event for event in events if event.type == "TaskMerged"]
    parent = read_doc("feat_001", root=root)
    if gate in {"manual", "comment"}:
        assert not merged
        assert read_doc("task_001", root=root).meta.status == "active"
        assert parent.meta.status == "blocked"
        assert any(b.child_id == "task_001" for b in parent.meta.monitoring_blockers)
        assert _git(feature.path, "rev-parse", "HEAD") == feature_head
    else:
        assert len(merged) == 1
        assert read_doc("task_001", root=root).meta.status == "completed"
        assert load_action("task_001:queued_merge", root=root)["recovery_state"] == "completed"
        assert (feature.path / "implementation.py").read_text() == "value = 42\n"
        assert [b.child_id for b in parent.meta.monitoring_blockers] == (["task_002"] if gate == "sibling" else [])
        assert parent.meta.status == ("blocked" if gate == "sibling" else "active")
        final_head = _git(feature.path, "rev-parse", "HEAD")
        assert retry_pending_task_merges(root) == []
        assert _git(feature.path, "rev-parse", "HEAD") == final_head
    execution = execution_view("task_001", root=root)
    assert execution.get("validation_failures", 0) == 0
    assert execution.get("last_error") != "final_validation_required"
    task_events, _ = read_events("task_001", 0, root=root)
    assert not any(event.type == "TaskValidationRetryRequested" for event in task_events)


def test_red_validation_preserves_derived_blocker_and_parent_head(tmp_path):
    root, feature, _ = _delivery(tmp_path, green=False)
    before = _git(feature.path, "rev-parse", "HEAD")
    blockers = read_doc("feat_001", root=root).meta.monitoring_blockers
    result = invoke_tool("task_001", "swe_run_tests",
                         {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
                         root=root, feature_id="feat_001")
    assert result["exit_code"] != 0
    assert _git(feature.path, "rev-parse", "HEAD") == before
    assert read_doc("feat_001", root=root).meta.monitoring_blockers == blockers
    assert queued_delivery_evidence("task_001", root=root) is None


def test_moved_feature_head_queues_same_task_for_green_revalidation(tmp_path):
    root, feature, task = _delivery(tmp_path)
    first = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
        root=root, feature_id="feat_001",
    )["final_validation"]

    from cascade.feature.task_review import review_task

    assert retry_pending_task_merges(root) == []
    pending = execution_view("task_001", root=root)["task_review"]
    (feature.path / "feature_note.py").write_text("NOTE = 'repair target moved'\n")
    _git(feature.path, "add", "feature_note.py")
    _git(feature.path, "commit", "-m", "advance repair target")
    with pytest.raises(ValueError, match="revalidation"):
        review_task("task_001", pending["review_id"], "accept", feature_id="feat_001", root=root)

    assert retry_pending_task_merges(root) == []
    assert pending_task_merges(root) == set()
    action = load_action("task_001:queued_merge", root=root)
    assert action["metadata"]["final_validation"] == first
    task_events, _ = read_events("task_001", 0, root=root)
    retries = [
        event for event in task_events
        if event.type == "TaskValidationRetryRequested"
        and event.payload.get("reason") == "delivery_heads_moved"
    ]
    assert len(retries) == 1
    assert retries[0].payload["stale_validation"] == first
    assert execution_view("task_001", root=root)["phase"] == "queued"
    assert _git(task.path, "status", "--porcelain", "--untracked-files=no") == ""

    red = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "missing_revalidation_test.py"]},
        root=root, feature_id="feat_001",
    )
    assert red["exit_code"] != 0
    assert pending_task_merges(root) == set()
    assert load_action("task_001:queued_merge", root=root)["metadata"]["final_validation"] == first

    second = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
        root=root, feature_id="feat_001",
    )["final_validation"]
    assert second["feature_base_sha"] != first["feature_base_sha"]
    assert queued_delivery_evidence("task_001", root=root) == second
    assert pending_task_merges(root) == {"task_001"}


def test_moved_head_revalidation_replays_interrupted_execution_queue(tmp_path, monkeypatch):
    root, feature, _ = _delivery(tmp_path)
    first = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
        root=root, feature_id="feat_001",
    )["final_validation"]
    (feature.path / "feature_note.py").write_text("NOTE = 'target moved'\n")
    _git(feature.path, "add", "feature_note.py")
    _git(feature.path, "commit", "-m", "advance delivery target")

    def interrupt_after_request(*_args, **_kwargs):
        raise OSError("interrupted before execution queue marker")

    with monkeypatch.context() as interrupted:
        interrupted.setattr(
            "cascade.task.execution.mark_stall_recovery_queued",
            interrupt_after_request,
        )
        with pytest.raises(OSError, match="execution queue marker"):
            retry_pending_task_merges(root)

    events, _ = read_events("task_001", 0, root=root)
    assert sum(
        event.type == "TaskValidationRetryRequested"
        and event.payload.get("reason") == "delivery_heads_moved"
        for event in events
    ) == 1
    assert execution_view("task_001", root=root)["phase"] == "awaiting_merge"
    assert pending_task_merges(root) == {"task_001"}
    action = load_action("task_001:queued_merge", root=root)
    assert action["attempt_count"] == 0
    assert action["metadata"]["final_validation"] == first

    # Use a fresh interpreter for the ordinary sweep: the durable retry event
    # must repair the missing execution projection before consuming scheduling.
    replay = subprocess.run(
        [
            "python3", "-c",
            (
                "from pathlib import Path; import sys; "
                "from cascade.task_rollup import retry_pending_task_merges; "
                "print(retry_pending_task_merges(Path(sys.argv[1])))"
            ),
            str(root),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert replay.stdout.strip().endswith("[]")
    assert execution_view("task_001", root=root)["phase"] == "queued"
    assert pending_task_merges(root) == set()
    events, _ = read_events("task_001", 0, root=root)
    assert sum(
        event.type == "TaskValidationRetryRequested"
        and event.payload.get("reason") == "delivery_heads_moved"
        for event in events
    ) == 1
    assert load_action("task_001:queued_merge", root=root)["attempt_count"] == 0

    replacement = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
        root=root, feature_id="feat_001",
    )["final_validation"]
    assert replacement != first
    _accept_delivery(root)
    assert retry_pending_task_merges(root) == ["task_001"]
    assert retry_pending_task_merges(root) == []
    assert load_action("task_001:queued_merge", root=root)["attempt_count"] == 1
    feature_events, _ = read_events("feat_001", 0, root=root)
    assert sum(event.type == "TaskMerged" for event in feature_events) == 1


@pytest.mark.parametrize("staged", [False, True])
def test_dirty_feature_wait_preserves_exact_delivery_and_does_not_spend_attempt(tmp_path, staged):
    root, feature, task = _delivery(tmp_path)
    result = invoke_tool("task_001", "swe_run_tests",
                         {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
                         root=root, feature_id="feat_001")
    evidence = result["final_validation"]
    local = feature.path / "implementation.py"
    local.write_text("competing = 99\n")
    if staged:
        _git(feature.path, "add", "implementation.py")
    assert retry_pending_task_merges(root) == []
    assert retry_pending_task_merges(root) == []
    action = load_action("task_001:queued_merge", root=root)
    assert action["attempt_count"] == 0
    assert pending_task_merges(root) == {"task_001"}
    assert local.read_text() == "competing = 99\n"
    assert queued_delivery_evidence("task_001", root=root) == evidence
    from cascade.feature.recovery import recover_task, recovery_status
    status = recovery_status("task_001", feature_id="feat_001", root=root)
    assert status["delivery_wait"] == "feature_checkout_dirty"
    assert "Preserve and reconcile" in status["next_safe_step"]
    response = recover_task("task_001", feature_id="feat_001", root=root)
    assert response["reason"] == "feature_checkout_dirty"
    assert response["decision"] == "wait_for_feature_checkout"
    _git(feature.path, "stash", "push", "--include-untracked", "-m", "preserve competing work")
    _accept_delivery(root)
    assert retry_pending_task_merges(root) == ["task_001"]
    assert local.read_text() == "value = 42\n"
    assert list((feature.path / "docs/tasks/3_completed").glob("task_001_*.md"))
    assert load_action("task_001:queued_merge", root=root)["attempt_count"] == 1


def test_legacy_terminal_dirty_target_rearmed_only_after_clean_exact_pair(tmp_path):
    from cascade.task.action_recovery import ActionResult, resume_action

    root, feature, _ = _delivery(tmp_path)
    evidence = invoke_tool("task_001", "swe_run_tests",
                           {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
                           root=root, feature_id="feat_001")["final_validation"]
    local = feature.path / "implementation.py"
    local.write_text("competing = 99\n")
    resume_action("task_001:queued_merge", root=root, execute=lambda _: ActionResult(
        "failed", "terminal_blocker", {"reason": "local_changes",
            "source_sha": evidence["deliverable_sha"], "target_sha": evidence["feature_base_sha"]}))
    assert retry_pending_task_merges(root) == []
    assert not pending_task_merges(root)
    assert load_action("task_001:queued_merge", root=root)["recovery_state"] == "blocked"
    _git(feature.path, "stash", "push", "--include-untracked", "-m", "preserve competing work")
    _accept_delivery(root)
    assert retry_pending_task_merges(root) == ["task_001"]
    action = load_action("task_001:queued_merge", root=root)
    assert action["recovery_state"] == "completed"
    assert action["attempt_count"] == 2
    assert action["clean_target_rechecks"][0]["validation"] == evidence


def test_rewritten_delivery_rejoins_original_validation(tmp_path):
    from cascade.task.wiring import enqueue_validated_delivery

    root, _, task = _delivery(tmp_path)
    receipt = invoke_tool(
        "task_001", "swe_run_tests",
        {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
        root=root, feature_id="feat_001",
    )["final_validation"]
    _git(task.path, "commit", "--amend", "-m", "Clarify delivery")
    assert _git(task.path, "rev-parse", "HEAD") != receipt["deliverable_sha"]
    assert delivery_evidence_is_current("task_001", receipt, root=root)

    assert enqueue_validated_delivery("task_001", root=root)
    assert queued_delivery_evidence("task_001", root=root) == receipt
    _git(task.path, "commit", "--amend", "-m", "Reassign\n\nCascade-Task: task_002")
    assert not delivery_evidence_is_current("task_001", receipt, root=root)
    (task.path / "implementation.py").write_text("value = 7\n")
    _git(task.path, "commit", "--amend", "-am", "Changed delivery")
    assert not delivery_evidence_is_current("task_001", receipt, root=root)


def test_architect_can_finish_converging_work_on_same_task_once(tmp_path):
    from cascade.agent.mcp_wrappers import build_planning_custom_tools, ToolEffectCollector
    from cascade.agent.planning_sandbox import PlanningSandbox

    root, feature, task = _delivery(tmp_path, gate="clean")
    with (root / "cascade.toml").open("a") as config:
        config.write("task_review_rounds = 1\n")
    reviewer = build_planning_custom_tools(PlanningSandbox(
        tmp_path, root, "feature", "feat_001", role="feature_architect",
        workspace_dir=feature.path,
    ), ToolEffectCollector())["review_task"]

    def deliver(source):
        scope = {"root": root, "feature_id": "feat_001"}
        (task.path / "implementation.py").write_text(source)
        invoke_tool("task_001", "swe_commit", {"message": "Correct calculation"}, **scope)
        invoke_tool("task_001", "swe_run_tests", {}, **scope)
        assert not retry_pending_task_merges(root)
        return execution_view("task_001", root=root)["task_review"]["review_id"]

    def decide(review_id, decision, feedback=""):
        return reviewer.execute(dict(task_id="task_001", review_id=review_id,
                                     decision=decision, feedback=feedback), None)

    initial = deliver("value = 42.0\n")
    with pytest.raises(ValueError):
        decide(initial, "focused_revision", "Compute the total from the input values")
    decide(initial, "request_changes", "Compute the total from the input values")
    revised = deliver("value = sum([40.0, 2])\n")
    for _ in range(2):
        decide(revised, "focused_revision", "Total now correct. Preserve integral output.")
    changes, _ = read_events("task_001", 0, root=root)
    assert sum(e.type == "TaskChangesRequested" for e in changes) == 2
    assert not pending_task_merges(root)
    assert not (feature.path / "implementation.py").exists()
    final = deliver("value = sum([40, 2])\n")
    with pytest.raises(ValueError):
        decide(final, "focused_revision", "Try again")
    final_commit = _git(task.path, "rev-parse", "HEAD")
    decide(final, "accept")
    assert retry_pending_task_merges(root) == ["task_001"]
    _git(feature.path, "merge-base", "--is-ancestor", final_commit, "HEAD")


def _validated_review(root):
    result = invoke_tool("task_001", "swe_run_tests",
                         {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
                         root=root, feature_id="feat_001")
    assert result["final_validation"]
    assert retry_pending_task_merges(root) == []
    return execution_view("task_001", root=root)["task_review"]


def test_wait_for_sibling_requires_integration_and_fresh_review(tmp_path):
    from cascade.board.store import move_doc
    from cascade.boss.merge import deliver_task_handoff
    from cascade.feature.task_review import nudge_idle_reviews, pending_task_reviews, request_task_review, review_task

    root, feature, task = _delivery(tmp_path, gate="clean")
    scope = {"root": root, "feature_id": "feat_001"}
    first = _validated_review(root)
    args = ("task_001", first["review_id"], "wait_for_correction", "Repeat both browser checks.")
    for invalid in (None, "task_001", "feat_001", "task_099"):
        with pytest.raises(ValueError):
            review_task(*args, correction_task_id=invalid, **scope)
    result = review_task(*args, correction_task_id="task_002", **scope)
    assert review_task(*args, correction_task_id="task_002", **scope) == result
    assert request_task_review("task_001", root=root, evidence=first["evidence"])
    assert not pending_task_reviews(**scope)
    assert not nudge_idle_reviews(**scope, active_tasks={"task_001"})

    _git(feature.path, "commit", "--allow-empty", "-m", "unrelated sibling")
    assert retry_pending_task_merges(root) == []
    move_doc("task_002", "completed", root=feature.path)
    handoff = dict(task_id="task_002", branch="task/task_002", target_branch=feature.branch)
    # A completed card with a merge receipt outside the Feature history cannot release the wait.
    deliver_task_handoff(dict(handoff, merge_sha=first["evidence"]["deliverable_sha"]), root=root, queued=False)
    assert retry_pending_task_merges(root) == []
    assert pending_task_merges(root) == {"task_001"}
    assert execution_view("task_001", root=root)["task_review"] == result
    assert _git(task.path, "rev-parse", "HEAD") == first["evidence"]["deliverable_sha"]
    assert not read_events("task_001", 0, root=root)[0]

    landed = _git(feature.path, "rev-parse", "HEAD")
    deliver_task_handoff(dict(handoff, merge_sha=landed), root=root, queued=False)
    for _ in range(2):
        assert retry_pending_task_merges(root) == []
    assert not pending_task_merges(root)
    retries = read_events("task_001", 0, root=root)[0]
    assert [e.type for e in retries] == ["TaskValidationRetryRequested"]
    instruction = retries[0].payload["instruction"]
    assert "Repeat both browser checks." in instruction
    assert f"Feature revision {landed}" in instruction
    assert retries[0].payload["replacement_pair"]["feature_base_sha"] == landed
    assert execution_view("task_001", root=root)["phase"] == "queued"
    second = _validated_review(root)
    assert second["review_id"] != first["review_id"]
    assert second["round"] == first["round"] == 0
    assert second["evidence"]["feature_base_sha"] == landed
    with pytest.raises(ValueError, match="stale"):
        review_task("task_001", first["review_id"], "accept", **scope)
    review_task("task_001", second["review_id"], "accept", **scope)
    assert retry_pending_task_merges(root) == ["task_001"]


def test_correction_cannot_depend_on_waiting_task(tmp_path):
    from cascade.feature.task_review import review_task

    root, feature, _ = _delivery(tmp_path, gate="clean")
    sibling = read_doc("task_002", root=feature.path)
    sibling.meta.depends_on = ["task_001"]
    write_doc(sibling, root=feature.path)
    first = _validated_review(root)
    with pytest.raises(ValueError, match="depend on the waiting Task"):
        review_task("task_001", first["review_id"], "wait_for_correction", "Check correction.",
                    correction_task_id="task_002", root=root, feature_id="feat_001")
    assert execution_view("task_001", root=root)["task_review"] == first


def test_same_pair_after_feedback_pauses_review_without_spending_another_round(tmp_path):
    from cascade.feature.task_review import nudge_idle_reviews, review_task

    root, _, _ = _delivery(tmp_path, gate="clean")
    scope = {"root": root, "feature_id": "feat_001"}
    first = _validated_review(root)
    review_task("task_001", first["review_id"], "request_changes", "Correct the report", **scope)
    held = _validated_review(root)
    assert held["needs_attention"] and held["unchanged_after_feedback"]
    assert held["feedback"] == "Correct the report"
    assert held["round"] == 1
    assert not nudge_idle_reviews(**scope, active_tasks={"task_001"})
    assert retry_pending_task_merges(root) == []
    requests = [e for e in read_events("feat_001", 0, root=root)[0] if e.type == "TaskReviewRequested"]
    assert len(requests) == 1
    assert execution_view("task_001", root=root)["task_review"] == held
    review_task("task_001", held["review_id"], "wait_for_correction", "Repeat checks",
                correction_task_id="task_002", **scope)
    assert execution_view("task_001", root=root)["revision_count"] == 1


def test_wait_follows_replacement_then_flags_missing_correction(tmp_path):
    from cascade.agent.mcp_wrappers import build_planning_custom_tools, ToolEffectCollector
    from cascade.agent.planning_sandbox import PlanningSandbox
    from cascade.feature.recovery import recovery_status
    from cascade.feature.task_review import _replace_task, pending_task_reviews
    from cascade.task_rollup import queue_task_merge

    root, feature, task = _delivery(tmp_path, gate="clean")
    queue_task_merge("task_001", root=root, delivery_evidence={
        "task_id": "task_001", "deliverable_sha": _git(task.path, "rev-parse", "HEAD"),
        "feature_base_sha": _git(feature.path, "rev-parse", "HEAD"),
    })
    assert retry_pending_task_merges(root) == []
    first, = pending_task_reviews("feat_001", root=root)
    reviewer = build_planning_custom_tools(PlanningSandbox(
        tmp_path, root, "feature", "feat_001", role="feature_architect",
        workspace_dir=feature.path,
    ), ToolEffectCollector())["review_task"]
    reviewer.execute(dict(task_id="task_001", review_id=first["review_id"],
                          decision="wait_for_correction", correction_task_id="task_002",
                          feedback="Check after merge"), None)
    sibling = read_doc("task_002", root=feature.path)
    successor = _replace_task(sibling, "Correct the implementation", root=root)
    assert retry_pending_task_merges(root) == []
    review = execution_view("task_001", root=root)["task_review"]
    status = recovery_status("task_001", feature_id="feat_001", root=root)
    assert status["reason"] == "wait_for_correction" and status["action"] == "none"
    assert successor in status["next_safe_step"]
    assert review["correction_task_id"] == successor
    assert review["decision"] == "wait_for_correction"
    assert not pending_task_reviews("feat_001", root=root)

    # Loss of a named correction cannot strand the verifier in a silent wait.
    read_doc(successor, root=feature.path).meta.path.unlink()
    assert retry_pending_task_merges(root) == []
    attention, = pending_task_reviews("feat_001", root=root)
    assert attention["correction_unavailable"] and attention["needs_attention"]
    assert attention["review_id"] != first["review_id"]
    assert not read_events("task_001", 0, root=root)[0]


def test_failed_attempt_cannot_wait_on_another_task(tmp_path):
    from cascade.feature.task_review import pending_task_reviews, request_task_review, review_task

    root, _, _ = _delivery(tmp_path, gate="clean")
    assert request_task_review("task_001", root=root, failure="tests_red")
    first, = pending_task_reviews("feat_001", root=root)
    with pytest.raises(ValueError, match="validated delivery"):
        review_task("task_001", first["review_id"], "wait_for_correction", "Check after merge",
                    correction_task_id="task_002", root=root, feature_id="feat_001")
    assert pending_task_reviews("feat_001", root=root) == [first]
