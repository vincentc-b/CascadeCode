"""End-to-end lifecycle scenario: approval through feature and epic rollup (task_010)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
import json
import subprocess
import urllib.request

import pytest

from cascade.automation import advance_work, reconcile_approval_dispatch, reset_automation_memory
from cascade.board.store import read_doc
from cascade.task.execution import execution_view
from cascade.task.io_tools import swe_write
from cascade.task.git_tools import swe_commit, swe_run_tests
from cascade.task.wiring import on_tests_finished
from cascade.task_rollup import delivery_evidence_is_current, pending_task_merges, queued_delivery_evidence
from cascade.boss.rollup import try_complete_feature
from cascade.boss.epic_complete import reset_epic_close_prompt_surfaces
from cascade.completion_reconcile import reconcile_completion_with_prompts
from cascade import review
from cascade.review import feature_review_pending
from cascade.task.worktree import get_task_run
from cascade.tracking import MergeRequest
from cascade.watchdog import dispatch_feature, dispatch_task, read_events
from cascade.feature.mint import mint_task
from cascade.workspace.integration_worktree import integration_worktree_path
from tests.test_epic_review_state import _green_post_merge_ci
from tests.lifecycle.scenario import (
    epic_ready_to_close_toast_count,
    feature_completed_count,
    follow_feature_blocked_in_backlog,
    gate_feature_active,
    install_scenario_review_recording,
    ready_to_plan_event_count,
    task_dispatched_count,
    write_scenario_open_review,
)


def _git(root, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def _assert_rollup_blocked(scenario, feature_id: str, blocker: str) -> None:
    root, ids = scenario.root, scenario.ids
    delivery = review.feature_delivery_view(feature_id, root=root)
    assert delivery["phase"] == "merge_verification_pending"
    assert delivery["blocker"] == blocker
    assert not review.feature_delivery_satisfies_integration(delivery)
    assert reconcile_completion_with_prompts(root=root) == {"features": [], "epics": []}
    assert feature_completed_count(ids.epic, feature_id, root=root) == 0
    if feature_id == ids.feature_gate:
        assert dispatch_feature(ids.feature_follow, "human", root=root).reason == "feature_awaiting_merge"
        assert reconcile_approval_dispatch(root) == {"features": [], "tasks": []}
        assert follow_feature_blocked_in_backlog(scenario)
        assert ready_to_plan_event_count(ids.feature_follow, root=root) == 0
        assert task_dispatched_count(ids.task_follow, root=root) == 0


def _close_feature_review_and_rollup(scenario, feature_id: str, forge) -> dict[str, list[str]]:
    root, ids = scenario.root, scenario.ids
    # Preserve the original closed-only fixture as a negative contract.
    write_scenario_open_review(scenario, feature_id, closed=True)
    assert review.feature_delivery_view(feature_id, root=root)["evidence_status"] == "legacy_unverified"
    _assert_rollup_blocked(scenario, feature_id, "accepted_current_generation_missing")

    source_branch = f"feat/{feature_id}"
    target_branch = f"epic/{ids.epic}"
    source = _git(root, "rev-parse", source_branch)
    target = _git(root, "rev-parse", target_branch)
    # Model forge-side merge in a detached checkout, leaving the intended
    # local target untouched until the accepted merge is synchronized.
    forge_checkout = root.parent / f"forge-{feature_id}"
    _git(root, "worktree", "add", "--detach", str(forge_checkout), target)
    try:
        # Board documents move between columns and have similar templates.
        # Disable rename heuristics so newly added follow-up plans stay distinct.
        _git(forge_checkout, "merge", "-s", "recursive", "-Xno-renames", "--no-ff",
             "-m", "Accept feature", source)
        merge = _git(forge_checkout, "rev-parse", "HEAD")
    finally:
        _git(root, "worktree", "remove", "--force", str(forge_checkout))

    projection = {
        "url": f"https://github.example/o/r/pull/{feature_id}/1",
        "number": "1",
        "forge": "github",
        "source_branch": source_branch,
        "target_branch": target_branch,
        "source_head": source,
        "target_head": target,
        "draft": False,
        "closed": False,
    }
    stale = review._store_review_generation(root, feature_id, projection, generation=1, action_id=None)
    projection = {**projection, "url": f"https://github.example/o/r/pull/{feature_id}/2", "number": "2"}
    current = review._store_review_generation(root, feature_id, projection, generation=2, action_id=None)
    snapshot = {
        "state": "merged",
        "url": current["url"],
        "source_branch": source_branch,
        "target_branch": target_branch,
        "source_revision": source,
        "target_revision": merge,
        "merge_sha": merge,
        # Feature merges have no separate integration-branch CI run.
    }
    # A delayed callback and a current callback with mismatched identity
    # must both leave the current generation unaccepted.
    assert not review._accept_current_review_generation(
        feature_id, stale, {**snapshot, "url": stale["url"]}, root=root
    )
    assert not review._accept_current_review_generation(
        feature_id, current, {**snapshot, "source_revision": target}, root=root
    )
    assert review.review_record_for_feature(feature_id, root=root) == current
    assert not review.feature_delivery_satisfies_integration(
        review.feature_delivery_view(feature_id, root=root)
    )
    assert not try_complete_feature(feature_id, root=root, review_merged=True)
    if feature_id == ids.feature_gate:
        assert dispatch_feature(ids.feature_follow, "boss", root=root).reason == "feature_awaiting_merge"
    assert feature_completed_count(ids.epic, feature_id, root=root) == 0

    # Every subsequent observation must see the same accepted generation.
    forge[current["url"]] = snapshot
    assert review.record_feature_review_evidence(feature_id, snapshot, root=root)
    current = review.review_record_for_feature(feature_id, root=root)
    assert review._accept_current_review_generation(feature_id, current, snapshot, root=root)
    accepted = review.review_record_for_feature(feature_id, root=root)
    assert accepted["current_generation"] == 2
    assert accepted["generations"]["2"]["reconciliation_status"] == "accepted"
    assert accepted["accepted_merge_identity"]["review_generation"] == 2
    assert accepted["accepted_source_head"] == source
    assert accepted["accepted_target_head"] == target
    assert accepted["accepted_merge_sha"] == merge
    assert accepted.get("terminal_disposition") is None
    assert _git(root, "rev-parse", target_branch) == target
    for attempt in range(2):
        reset_automation_memory()
        blocker = "accepted_merge_evidence_pending" if attempt else "intended_target_not_verified"
        _assert_rollup_blocked(scenario, feature_id, blocker)
        waiting = review.review_record_for_feature(feature_id, root=root)
        assert waiting["acceptance_wait"] == "verify_epic_integration"
        assert waiting["accepted_merge_identity"] == accepted["accepted_merge_identity"]
        if attempt:
            assert waiting == accepted
        accepted = waiting
        assert _git(root, "rev-parse", target_branch) == target

    epic_checkout = integration_worktree_path("epic", ids.epic, trunk=root)
    _git(epic_checkout, "merge", "--ff-only", merge)
    _git(root, "merge-base", "--is-ancestor", merge, target_branch)
    _git(root, "merge-base", "--is-ancestor", source, target_branch)
    # Synchronizing Git alone cannot clear the durable wait. Re-observe before release.
    assert review.review_record_for_feature(feature_id, root=root)["acceptance_wait"] == "verify_epic_integration"
    assert feature_completed_count(ids.epic, feature_id, root=root) == 0
    result = reconcile_completion_with_prompts(root=root)
    assert review.feature_delivery_view(feature_id, root=root)["phase"] == "verified_integrated"
    return result



def _install_epic_review_observation(monkeypatch, scenario) -> dict[str, dict]:
    """Accept the actual published Epic through a disposable local forge remote."""
    root, ids = scenario.root, scenario.ids
    mr = MergeRequest(
        "https://github.example/o/r/pull/90", "90", "github",
        f"epic/{ids.epic}", "main", False,
    )
    live = {"state": "open", "merge_sha": None}
    ensure_epic_review = review.ensure_epic_review

    forge = {mr.url: live}

    def snapshot(_root, observed, **_kwargs):
        return forge.get(observed.url, {"state": "open"})

    def create_review(*_args, **_kwargs):
        reviewer = root.parent / "epic-reviewer"
        _git(root.parent, "clone", "-b", "main", str(remote), str(reviewer))
        _git(reviewer, "config", "user.name", "Scenario Reviewer")
        _git(reviewer, "config", "user.email", "reviewer@example.test")
        source = _git(reviewer, "rev-parse", f"origin/{mr.source_branch}")
        _git(reviewer, "merge", "--no-ff", "-m", "Accept Epic", source)
        merge = _git(reviewer, "rev-parse", "HEAD")
        _git(reviewer, "push", "origin", "main")
        live.update(
            state="merged", url=mr.url, source_branch=mr.source_branch,
            target_branch=mr.target_branch, source_revision=source, merge_sha=merge,
            accepted_merge_identity=dict(
                available=True, review_url=mr.url, source_branch=mr.source_branch,
                target_branch=mr.target_branch, source_revision=source,
                merge_sha=merge, observed_target_head=merge,
            ),
            post_merge_ci=_green_post_merge_ci(merge, merge),
        )
        return mr

    remote = root.parent / "epic-forge.git"

    def publish_and_observe(epic_id, *, root):
        # Only create the remote once the ordinary Epic readiness gate permits
        # publication. Its trunk begins at the operator's actual seed commit.
        _git(root.parent, "init", "--bare", "-b", "main", str(remote))
        _git(root, "remote", "add", "origin", str(remote))
        _git(root, "push", "origin", "main")
        published = ensure_epic_review(epic_id, root=root)
        assert published == mr
        observed = review.refresh_epic_review_snapshot(epic_id, root=root)
        assert observed.accepted_merge_sha == live["merge_sha"]
        return published

    monkeypatch.setattr(review, "detect_forge", lambda *_args, **_kwargs: "github")
    monkeypatch.setattr("cascade.tracking.detect_forge", lambda *_args, **_kwargs: "github")
    monkeypatch.setattr(review, "find_merge_request", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(review, "create_merge_request", create_review)
    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "ensure_epic_review", publish_and_observe)

    return forge


def _scripted_swe(scenario, task_id: str, *, rel: str, replay: bool = False, recovery=None, regression=False, war_room=None, work=(), before_accept=None) -> None:
    """Replace only the SWE decisions. Use real commits, validation and queued delivery."""
    root = scenario.root
    run = get_task_run(task_id)
    assert run is not None

    def write(path: str, content: str) -> None:
        swe_write(path, content, task_id=task_id, task_run=run, root=root)

    if regression:
        feature = scenario.ids.feature_gate
        target = integration_worktree_path("feature", feature, trunk=root)
        sibling = scenario.ids.task_gate
        peer_run = get_task_run(sibling)
        assert peer_run is not None
        swe_write(
            "test_sibling.py",
            "from pathlib import Path\n\n"
            "def test_compatibility():\n"
            "    assert not Path('gate.txt').exists() or Path('compat.txt').exists()\n",
            task_id=sibling, task_run=peer_run, root=root,
        )
        peer_head = swe_commit("Require compatible gate output", task_id=sibling, task_run=peer_run, root=root)
        peer_result = swe_run_tests(task_id=sibling, task_run=peer_run, root=root)
        assert peer_result["exit_code"] == 0, peer_result
        on_tests_finished(sibling, peer_result, root=root)
        assert queued_delivery_evidence(sibling, root=root) == peer_result["final_validation"]
        validated_peer = peer_result["final_validation"]["deliverable_sha"]
        assert validated_peer == _git(peer_run.worktree, "rev-parse", "HEAD")
        assert pending_task_merges(root) == {sibling}
        from cascade.feature.task_review import review_task
        from cascade.task_rollup import retry_pending_task_merges

        assert retry_pending_task_merges(root) == []
        peer_review = execution_view(sibling, root=root)["task_review"]
        review_task(sibling, peer_review["review_id"], "accept", feature_id=feature, root=root)
    write(
        f"test_{task_id}.py",
        "from pathlib import Path\n\n"
        f"def test_delivery():\n    assert Path('{rel}').read_text().strip() == '{task_id}'\n",
    )

    def validate():
        # The sibling introduces an indirect constraint on gate.txt. Include
        # its check once the sibling has landed on the Feature branch.
        cmd = None
        if regression and (run.worktree / "test_sibling.py").exists():
            cmd = ["pytest", "-q", f"test_{task_id}.py", "test_sibling.py"]
        result = swe_run_tests(task_id=task_id, task_run=run, root=root, cmd=cmd)
        on_tests_finished(task_id, result, root=root)
        return result

    write(rel, "unfinished\n")
    swe_commit("Add a failing delivery check", task_id=task_id, task_run=run, root=root)
    red = validate()
    assert red["exit_code"] == 1 and "test_delivery" in red["output"], red
    assert task_id not in pending_task_merges(root)
    assert queued_delivery_evidence(task_id, root=root) is None

    write(rel, task_id + "\n")
    head = swe_commit("Implement the tiny delivery", task_id=task_id, task_run=run, root=root)
    if recovery:
        recovery(run, None)
    green = validate()
    assert green["exit_code"] == 0, green
    assert green["final_validation"]["deliverable_sha"] == head
    assert queued_delivery_evidence(task_id, root=root) == green["final_validation"]
    assert task_id in pending_task_merges(root)
    if recovery:
        recovery(run, green["final_validation"])
        head = swe_commit("Include the correction", task_id=task_id, task_run=run, root=root)
        replacement = validate()
        assert replacement["exit_code"] == 0, replacement
        assert replacement["final_validation"]["deliverable_sha"] == head
        assert head != green["final_validation"]["deliverable_sha"]
        assert queued_delivery_evidence(task_id, root=root) == replacement["final_validation"]
    if regression:
        assert pending_task_merges(root) == {sibling, task_id}
        assert delivery_evidence_is_current(sibling, peer_result["final_validation"], root=root)
        advance_work(root)
        assert read_doc(sibling, root=root).meta.status == "completed"
        assert execution_view(sibling, root=root)["outcome"] == "succeeded"
        assert _git(target, "show", "HEAD:test_sibling.py") == _git(root, "show", f"{validated_peer}:test_sibling.py")
        assert _git(root, "show", f"{peer_head}:test_sibling.py") == _git(root, "show", f"{validated_peer}:test_sibling.py")
        base = _git(target, "rev-parse", "HEAD")
        assert green["final_validation"]["feature_base_sha"] != base
        counts = [spy.call_count for spy in work]
        for _ in range(2):
            reset_automation_memory()
            advance_work(root)
            assert _git(target, "rev-parse", "HEAD") == base
            assert task_id not in pending_task_merges(root)
            assert not review.review_record_for_feature(feature, root=root)
            events, _ = read_events(task_id, 0, root=root)
            requests = [event.payload for event in events if event.type == "TaskValidationRetryRequested"]
            assert len(requests) == 1
            request = requests[0]
            assert request["reason"] == "delivery_heads_moved"
            assert request["stale_validation"] == green["final_validation"]
            assert request["replacement_pair"]["feature_base_sha"] == base
            assert request["replacement_pair"]["deliverable_sha"] == _git(run.worktree, "rev-parse", "HEAD")
            assert "swe_run_tests" in request["instruction"]
            assert execution_view(task_id, root=root)["phase"] == "queued"
            with urllib.request.urlopen(f"{war_room.base_url}/api/board", timeout=30) as response:
                rows = json.load(response)["tasks"]["2_active"]
            row = next(item for item in rows if item["id"] == task_id)
            assert row["delivery_review"]["owner"] == request["task_id"] == task_id
            assert row["delivery_review"]["validation"] == request["stale_validation"]
            assert row["recovery"]["reason"] == "in_progress"
            assert row["recovery"]["next_safe_step"] == "Wait for the original execution path to report progress."
            assert row["delivery_review"]["action"]["attempt_count"] == 0
            assert [spy.call_count for spy in work] == counts
            assert row["execution"]["phase"] == "queued"
            assert not row["delivery_review"]["queued"]
            assert task_dispatched_count(task_id, root=root) == 1
        failed = validate()
        assert failed["exit_code"] == 1 and "test_compatibility" in failed["output"], failed
        assert failed["final_validation"] == request["replacement_pair"]
        assert not (run.worktree / "compat.txt").exists()
        assert (run.worktree / "gate.txt").read_text().strip() == task_id
        assert task_id not in pending_task_merges(root)
        assert _git(target, "rev-parse", "HEAD") == base
        write("compat.txt", "compatible\n")
        corrected = swe_commit("Support sibling contract", task_id=task_id, task_run=run, root=root)
        receipt = validate()["final_validation"]
        assert receipt["deliverable_sha"] == corrected
        assert receipt["feature_base_sha"] == base
        assert queued_delivery_evidence(task_id, root=root) == receipt
        reset_automation_memory()
        assert pending_task_merges(root) == {task_id}
    if replay:
        checkout = run.worktree
        parent = _git(checkout, "rev-parse", "HEAD^")
        # Replay the tested patch onto its original base in a disposable peer.
        peer = root.parent / "rewrite"
        _git(root, "worktree", "add", "--detach", str(peer), parent)
        try:
            _git(peer, "cherry-pick", "-x", head)
            _git(peer, "rebase", "--force-rebase", "--exec",
                 "git commit --amend -C HEAD --trailer 'Replay: verified'", parent)
            rewritten = _git(peer, "rev-parse", "HEAD")
        finally:
            _git(root, "worktree", "remove", str(peer))
        assert rewritten != head
        assert _git(root, "rev-parse", rewritten + "^{tree}") == _git(root, "rev-parse", head + "^{tree}")
        _git(checkout, "reset", "--hard", parent)
        _git(checkout, "merge", "--no-ff", "-m", "Different parents", rewritten)
        assert _git(checkout, "rev-parse", "HEAD^{tree}") == _git(root, "rev-parse", head + "^{tree}")
        assert not delivery_evidence_is_current(task_id, green["final_validation"], root=root)
        _git(checkout, "reset", "--hard", parent)
        _git(checkout, "pull", "--ff-only", str(root), rewritten)
        reset_automation_memory()
        assert queued_delivery_evidence(task_id, root=root) == green["final_validation"]
        assert pending_task_merges(root) == {task_id}
    if regression or recovery:
        merge_calls = work[1].call_count
    from cascade.feature.task_review import review_task
    from cascade.task_rollup import retry_pending_task_merges

    assert retry_pending_task_merges(root) == []
    execution = execution_view(task_id, root=root)
    assert execution["phase"] == "reviewing"
    if before_accept:
        before_accept()
    review_task(task_id, execution["task_review"]["review_id"], "accept",
                feature_id=read_doc(task_id, root=root).meta.parent, root=root)
    advance_work(root)
    if regression or recovery:
        assert work[1].call_count == merge_calls + 1
    assert task_id not in pending_task_merges(root)
    assert read_doc(task_id, root=root).meta.status == "completed"
    assert execution_view(task_id, root=root)["outcome"] == "succeeded"


@pytest.mark.parametrize("mode", ["control", "restart-after-edit", "integration-regression"])
def test_lifecycle_approval_to_rollup_system_scenario(
    lifecycle_scenario,
    lifecycle_war_room,
    mode,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    late_edit = mode == "restart-after-edit"
    scenario = lifecycle_scenario
    ids = scenario.ids
    root = scenario.root
    install_scenario_review_recording(monkeypatch, scenario)
    forge = _install_epic_review_observation(monkeypatch, scenario)
    # Both scripted Tasks only need pytest core. All pushes stay on disk.
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    reset_epic_close_prompt_surfaces()

    # Seeded approvals: gate feature is active; dependency-gated follow stays undispatched.
    assert gate_feature_active(scenario)
    assert follow_feature_blocked_in_backlog(scenario)
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 0
    assert task_dispatched_count(ids.task_gate, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 0
    assert get_task_run(ids.task_gate) is not None

    with urllib.request.urlopen(f"{lifecycle_war_room.base_url}/api/board", timeout=30) as resp:
        board_payload = json.loads(resp.read().decode())
    active_feature_ids = {
        row["id"] for row in board_payload["features"].get("2_active", [])
    }
    backlog_feature_ids = {
        row["id"] for row in board_payload["features"].get("1_backlog", [])
    }
    assert ids.feature_gate in active_feature_ids
    assert ids.feature_follow in backlog_feature_ids

    from cascade import task_rollup
    from cascade.task import execution
    from cascade.workspace import kickoff
    from cascade.workspace.c4_render import C4ArtifactRenderer

    work = []
    for module, name in (
        (execution, "validation_activity"),
        (task_rollup, "_resume_queued_merge"),
        (kickoff, "kickoff_turn"),
    ):
        spy = Mock(wraps=getattr(module, name))
        monkeypatch.setattr(module, name, spy)
        work.append(spy)

    # Preserve method binding while observing real renderer submissions.
    submit = C4ArtifactRenderer.submit
    renders = Mock()

    def observe_submit(renderer, *args, **kwargs):
        renders()
        return submit(renderer, *args, **kwargs)

    monkeypatch.setattr(C4ArtifactRenderer, "submit", observe_submit)
    work.append(renders)

    # Check both a committed but untested head and edits outside a green receipt.
    def check_validation_gate(run, evidence):
        task = ids.task_gate
        branch = f"feat/{ids.feature_gate}"
        base = _git(root, "rev-parse", branch)
        if evidence:
            (run.worktree / "correction.txt").write_text("reviewed correction\n")
            assert not delivery_evidence_is_current(task, evidence, root=root)
        counts = [spy.call_count for spy in work]
        for _ in range(2):
            reset_automation_memory()
            advance_work(root)
            assert _git(root, "rev-parse", branch) == base
            assert task not in pending_task_merges(root)
            assert task_dispatched_count(task, root=root) == 1
            assert not review.review_record_for_feature(ids.feature_gate, root=root)
            with urllib.request.urlopen(f"{lifecycle_war_room.base_url}/api/board", timeout=30) as response:
                rows = json.load(response)["tasks"]["2_active"]
            row = next(item for item in rows if item["id"] == task)
            assert row["execution"]["phase"] == execution_view(task, root=root)["phase"]
            assert row["delivery_review"]["owner"] == task
            assert not row["delivery_review"]["queued"]
            assert [spy.call_count for spy in work] == counts
            if evidence:
                assert row["execution"]["phase"] == "queued"
                events, _ = read_events(task, 0, root=root)
                retries = [event.payload for event in events if event.type == "TaskValidationRetryRequested"]
                assert len(retries) == 1
                assert retries[0]["task_id"] == row["delivery_review"]["owner"] == task
                assert row["recovery"]["reason"] == "in_progress"
                assert row["recovery"]["next_safe_step"] == "Wait for the original execution path to report progress."
                assert row["delivery_review"]["action"]["attempt_count"] == 0
                assert retries[0]["reason"] == "uncommitted_delivery"
                assert "rerun supervised tests" in retries[0]["instruction"]
                assert row["recovery"]["action"] == "none"
                assert row["recovery"]["attempt_count"] == 1
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(reconcile_approval_dispatch, [root, root])) == [
                {"features": [], "tasks": []}
            ] * 2
        assert task_dispatched_count(ids.task_follow, root=root) == 0

    gate_task = ids.task_gate
    if mode == "integration-regression":
        gate_task = mint_task("Implement gate output", feature_id=ids.feature_gate, root=root)
        result = dispatch_task(gate_task, "human", root=root)
        assert result.ok, result.reason
    _scripted_swe(
        scenario, gate_task, rel="gate.txt", replay=mode == "control",
        regression=mode == "integration-regression", war_room=lifecycle_war_room, work=work,
        recovery=check_validation_gate if late_edit else None,
    )
    if mode == "integration-regression":
        assert _git(root, "show", f"feat/{ids.feature_gate}:compat.txt") == "compatible"
    if late_edit:
        assert _git(root, "show", f"feat/{ids.feature_gate}:correction.txt") == "reviewed correction"
    reconcile_completion_with_prompts(root=root)
    gate = read_doc(ids.feature_gate, root=root)
    assert gate.meta.status == "completed"
    assert gate.meta.path.parent.name == "3_completed"
    assert feature_review_pending(ids.feature_gate, root=root)
    assert feature_completed_count(ids.epic, ids.feature_gate, root=root) == 0
    assert follow_feature_blocked_in_backlog(scenario)
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 0

    original_review = review.review_record_for_feature(ids.feature_gate, root=root)
    reset_automation_memory()
    reconcile_completion_with_prompts(root=root)
    assert review.review_record_for_feature(ids.feature_gate, root=root) == original_review
    assert task_dispatched_count(ids.task_gate, root=root) == 1
    gate_rollup = _close_feature_review_and_rollup(scenario, ids.feature_gate, forge)
    assert gate_rollup["features"] == [ids.feature_gate]
    assert feature_completed_count(ids.epic, ids.feature_gate, root=root) == 1

    released = reconcile_approval_dispatch(root)
    assert ids.feature_follow in released["features"]
    assert ids.task_follow in released["tasks"]
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 1

    reset_automation_memory()
    assert reconcile_approval_dispatch(root) == {"features": [], "tasks": []}
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 1

    # Follow feature: same task-then-review ordering and merge-gated rollup.
    _scripted_swe(scenario, ids.task_follow, rel="follow.txt")
    reconcile_completion_with_prompts(root=root)
    assert feature_review_pending(ids.feature_follow, root=root)
    assert feature_completed_count(ids.epic, ids.feature_follow, root=root) == 0

    follow_rollup = _close_feature_review_and_rollup(scenario, ids.feature_follow, forge)
    assert follow_rollup["features"] == [ids.feature_follow]
    assert follow_rollup["epics"] == [ids.epic]
    assert feature_completed_count(ids.epic, ids.feature_follow, root=root) == 1
    epic = read_doc(ids.epic, root=root)
    assert epic.meta.status == "completed"
    assert epic.meta.path.parent.name == "3_completed"
    assert epic_ready_to_close_toast_count(ids.epic, root=root) == 0

    assert _git(root, "rev-parse", "main") == _git(root, "rev-parse", "origin/main")
    with urllib.request.urlopen(f"{lifecycle_war_room.base_url}/api/board", timeout=30) as response:
        final = json.load(response)
    completed_tasks = {ids.task_gate, ids.task_follow}
    if mode == "integration-regression":
        completed_tasks.add(gate_task)
    for tier, expected in (
        ("epics", {ids.epic}),
        ("features", {ids.feature_gate, ids.feature_follow}),
        ("tasks", completed_tasks),
    ):
        assert {row["id"] for row in final[tier]["3_completed"]} == expected
        assert not final[tier]["2_active"]
    for name, task in (("gate", ids.task_gate), ("follow", ids.task_follow)):
        assert _git(root, "show", f"main:{name}.txt") == (gate_task if name == "gate" else task)

    # Simulated restart: reconciliation stays idempotent.
    reset_automation_memory()
    assert advance_work(root) == {"features": [], "tasks": []}
    assert reconcile_completion_with_prompts(root=root) == {"features": [], "epics": []}
    assert feature_completed_count(ids.epic, ids.feature_gate, root=root) == 1
    assert feature_completed_count(ids.epic, ids.feature_follow, root=root) == 1
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 1
    assert epic_ready_to_close_toast_count(ids.epic, root=root) == 0

    assert task_dispatched_count(ids.task_gate, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 1
    events, _ = read_events("war_room", 0, root=root)
    assert sum(
        event.type == "EpicCompleted" and event.payload.get("epic_id") == ids.epic
        for event in events
    ) == 1


def test_unpublished_stack_rechecks_accepted_merge_before_retarget(lifecycle_scenario, monkeypatch):
    import pytest
    from cascade.board.errors import GitError
    from cascade.stacked_dispatch import (
        FeatureDispatchSelection, persist_feature_dispatch_selection,
        read_feature_dispatch_selection, review_target_branch,
    )

    scenario = lifecycle_scenario
    root, ids = scenario.root, scenario.ids
    install_scenario_review_recording(monkeypatch, scenario)
    forge = _install_epic_review_observation(monkeypatch, scenario)
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    _scripted_swe(scenario, ids.task_gate, rel="gate.txt")
    reconcile_completion_with_prompts(root=root)
    _close_feature_review_and_rollup(scenario, ids.feature_gate, forge)
    record = review._update_record(root, ids.feature_gate, {"closed": False})
    selection = FeatureDispatchSelection(ids.feature_follow, f"feat/{ids.feature_gate}", ids.feature_gate)
    persist_feature_dispatch_selection(selection, root=root)
    accepted = forge[record["url"]]
    for invalid in ({"state": "closed"}, {"state": "open"}, {"target_branch": "main"},
                    {"merge_sha": "1" * 40}, {"target_revision": None}):
        forge[record["url"]] = {**accepted, **invalid}
        with pytest.raises(GitError):
            review_target_branch(ids.feature_follow, ids.epic, root=root, refresh=True)
        assert read_feature_dispatch_selection(ids.feature_follow, root=root) == selection
    forge[record["url"]] = accepted
    assert review_target_branch(ids.feature_follow, ids.epic, root=root) == selection.base_branch
    read = review._read_merge_observation
    calls = 0

    def advance_target(trunk, predecessor):
        nonlocal calls
        calls += 1
        observation = read(trunk, predecessor)
        if calls == 2:
            return {**observation, "target_revision": "e" * 40}
        return observation

    monkeypatch.setattr(review, "_read_merge_observation", advance_target)
    with pytest.raises(GitError, match="evidence changed"):
        review_target_branch(ids.feature_follow, ids.epic, root=root, refresh=True)
    assert read_feature_dispatch_selection(ids.feature_follow, root=root) == selection
    monkeypatch.setattr(review, "_read_merge_observation", read)
    for _ in range(2):
        assert review_target_branch(ids.feature_follow, ids.epic, root=root, refresh=True) == f"epic/{ids.epic}"
    assert review.review_record_for_feature(ids.feature_gate, root=root) == record

    # Simulate a registry still at the original open generation when the
    # forge merges a descendant and removes the predecessor branch.
    persist_feature_dispatch_selection(selection, root=root)
    source = accepted["source_revision"]
    original = _git(root, "rev-parse", source + "^")
    stale = {k: record[k] for k in ("url", "number", "forge", "source_branch", "target_branch")}
    stale.update(source_head=original, closed=False, current_generation=0)
    saved = review.review_record_for_feature
    monkeypatch.setattr(review, "review_record_for_feature",
                        lambda fid, *, root: stale if fid == ids.feature_gate else saved(fid, root=root))
    identity = {"available": True, "review_url": record["url"],
                "source_branch": record["source_branch"], "target_branch": record["target_branch"],
                "source_revision": source, "merge_sha": accepted["merge_sha"],
                "observed_target_head": accepted["target_revision"]}
    forge[record["url"]] = {**accepted, "accepted_merge_identity": identity,
                             "post_merge_ci": {"state": "pending"}}
    assert review_target_branch(ids.feature_follow, ids.epic, root=root, refresh=True) == f"epic/{ids.epic}"
    assert saved(ids.feature_gate, root=root) == record


@pytest.mark.parametrize("inherited_notes", [False, True])
def test_stacked_publication_retry_preserves_dispatch(lifecycle_scenario, monkeypatch, inherited_notes):
    """Run both scripted deliveries with an unavailable predecessor review at publication."""
    from cascade.war_room.room_settings import write_stacked_pr_enabled
    from cascade.watchdog.loop import _authorized, _tick_scan_active

    scenario = lifecycle_scenario
    root, ids = scenario.root, scenario.ids
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    remote = root.parent / "stack.git"
    _git(root, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    monkeypatch.setattr(review, "find_merge_request", lambda *a, **kw: None)
    created = []
    available = True

    def create(_root, *, source_branch, target_branch, **kwargs):
        number = str(len(created) + 1)
        mr = MergeRequest(f"https://example.test/pull/{number}", number, "github",
                          source_branch, target_branch, False)
        created.append(mr)
        return mr

    def observe(_root, mr, **kwargs):
        return {
            "state": "open" if available else "unknown", "url": mr.url,
            "source_branch": mr.source_branch, "target_branch": mr.target_branch,
            "source_revision": _git(remote, "rev-parse", mr.source_branch),
            "target_revision": _git(remote, "rev-parse", mr.target_branch),
        }

    monkeypatch.setattr(review, "create_merge_request", create)
    monkeypatch.setattr(review, "merge_request_snapshot", observe)
    # A stack can inherit the dependent plan before its own checkout exists.
    predecessor = integration_worktree_path("feature", ids.feature_gate, trunk=root)
    # Architecture planning after approval must not require a second click.
    from cascade.board.store import write_doc
    from cascade.feature.readiness_evidence import approval_evidence

    dependent = read_doc(ids.feature_follow, root=root)
    plan = dependent.meta.path
    accepted = approval_evidence(dependent.meta, root=root)
    assert accepted[0] == "current"
    dependent.body += "\n\n## Diagram impact inventory and design review\n\nVerify the stack view.\n"
    write_doc(dependent, root=plan.parents[3])
    assert approval_evidence(dependent.meta, root=root) == accepted
    inherited = predecessor / "docs/features/1_backlog" / plan.name
    inherited.parent.mkdir(parents=True, exist_ok=True)
    inherited.write_bytes(plan.read_bytes())
    _git(predecessor, "add", str(inherited))
    _git(predecessor, "commit", "-m", "Carry the planned dependent")
    _scripted_swe(scenario, ids.task_gate, rel="gate.txt")
    reconcile_completion_with_prompts(root=root)
    assert len(created) == 1
    gate = created[0].source_branch
    advertised = _git(remote, "rev-parse", gate)
    assert _git(root, "rev-parse", gate) != advertised
    if inherited_notes:
        # The owner edited the completed plan and a design after its PR opened,
        # before the dependent was dispatched from the local checkout.
        card = next((predecessor / "docs/features/3_completed").glob(f"{ids.feature_gate}_*.md"))
        card.write_text(card.read_text() + "\nPrivate closeout notes.\n")
        (predecessor / "DESIGN.md").write_text("Unpublished design notes.\n")
        _git(predecessor, "add", "DESIGN.md")
        _git(predecessor, "commit", "-am", "Finish predecessor documentation")
        local = _git(predecessor, "rev-parse", "HEAD")
    write_stacked_pr_enabled(ids.epic, True, root=root)
    reconcile_approval_dispatch(root)
    assert task_dispatched_count(ids.task_follow, root=root) == 1
    # Dispatch relocates the Epic-owned plan without editing its predecessor.
    assert inherited.exists()
    assert _git(remote, "show", f"{advertised}:docs/features/1_backlog/{plan.name}")
    available = False
    # Force the rewritten introduction outside the dispatch skew without sleeping.
    from datetime import datetime, timedelta, timezone

    future = datetime.now(timezone.utc) + timedelta(minutes=5)
    monkeypatch.setenv("GIT_COMMITTER_DATE", future.isoformat())
    _scripted_swe(scenario, ids.task_follow, rel="follow.txt")
    reconcile_completion_with_prompts(root=root)
    follow = f"feat/{ids.feature_follow}"
    original = _git(root, "rev-parse", follow)
    prefix = f"refs/cascade/publication-dispatch/{ids.feature_follow}"
    assert not _git(root, "for-each-ref", prefix)
    meta = read_doc(ids.feature_follow, root=root).meta
    dispatch_time = next(
        event.ts for event in read_events(ids.feature_follow, 0, root=root)[0]
        if event.type == "FeatureReadyToPlan"
    )
    for elapsed in (timedelta(0), timedelta(minutes=10)):
        with monkeypatch.context() as clock:
            class ScanClock(datetime):
                @classmethod
                def now(cls, tz=None):
                    return (dispatch_time + elapsed).astimezone(tz)

            clock.setattr("cascade.watchdog.loop.datetime", ScanClock)
            assert _authorized(root, meta)
    assert _git(root, "rev-parse", follow) == original
    assert len(created) == 1
    reset_automation_memory()
    _tick_scan_active(root)
    assert read_doc(ids.feature_follow, root=root).meta.status == "active"
    # The lead adds closeout evidence after preparation while the review
    # is still unavailable. A restart must retain the original dispatch.
    owner = integration_worktree_path("feature", ids.feature_follow, trunk=root)
    from cascade.feature.mint import mint_task
    from cascade.feature.publication import prepare_feature_publication, adopt_feature_publication
    from cascade.feature.publication_status import publication_failure, retry_deferred
    from cascade.war_room.serialize import board_view_from_index
    from cascade.workspace.integration_worktree import merged_board

    failure = publication_failure(root, ids.feature_follow)
    assert "predecessor PR" in failure["reason"]
    assert retry_deferred(root, ids.feature_follow)
    view = board_view_from_index(merged_board(root), root=root)
    row = next(r for r in view["features"]["2_active"] if r["id"] == ids.feature_follow)
    assert row["publication_failure"] == failure
    reconcile_completion_with_prompts(root=root)
    assert publication_failure(root, ids.feature_follow) == failure
    errors = [event for event in read_events(ids.feature_follow, 0, root=root)[0]
              if event.type == "FeaturePublicationFailed"]
    assert len(errors) == 1

    if inherited_notes:
        from cascade.feature.publication import publication_original_tip
        from cascade.feature.publication_status import publish_for_team
        from tests.support import add_doc, approve_board_feature

        monkeypatch.delenv("GIT_COMMITTER_DATE")
        epic = integration_worktree_path("epic", ids.epic, trunk=root)
        sibling = "feat_092"
        add_doc(epic, id=sibling, title="Next sibling", tier="feature",
                parent=ids.epic, depends_on=[ids.feature_gate])
        approve_board_feature(root, sibling)
        # The independent sibling can start before this PR is published.
        assert ready_to_plan_event_count(sibling, root=root) == 1
        assert _git(owner, "rev-parse", "HEAD") == original
        assert "Private closeout notes" in (owner / card.relative_to(predecessor)).read_text()
        assert not _git(remote, "branch", "--list", follow)
        available = True
        assert publish_for_team(ids.feature_follow, root, owner)
        assert publication_failure(root, ids.feature_follow) is None
        assert len(created) == 2 and created[-1].target_branch == gate
        assert _git(remote, "rev-parse", gate) == advertised
        assert _git(predecessor, "rev-parse", "HEAD") == local
        assert _git(remote, "rev-list", "--count", f"{advertised}..{follow}") == "1"
        assert _git(remote, "show", f"{follow}:follow.txt") == ids.task_follow
        assert not _git(remote, "diff", "--name-only", advertised, follow, "--",
                        "DESIGN.md", str(card.relative_to(predecessor)))
        assert not _git(owner, "status", "--porcelain")
        tip = _git(remote, "rev-parse", follow)
        assert _git(owner, "rev-parse", "HEAD") == tip
        assert publication_original_tip(ids.feature_follow, root=owner)
        assert prepare_feature_publication(ids.feature_follow, root=root).tip_sha == tip
        assert _authorized(root, read_doc(ids.feature_follow, root=root).meta)
        reconcile_completion_with_prompts(root=root)
        assert len(created) == 2 and task_dispatched_count(ids.task_follow, root=root) == 1
        assert _git(owner, "rev-parse", "HEAD^") == tip
        assert read_doc(ids.feature_follow, root=owner).meta.status == "completed"
        # Publication restored the gate's *active* plan on the dependent.
        # Restarting must never demote the actual gate or occupy the Epic slot.
        inherited_gate = owner / "docs/features/2_active" / card.name
        assert inherited_gate.is_file()
        for _ in range(2):
            reset_automation_memory()
            _tick_scan_active(root)
            assert merged_board(root).by_id[ids.feature_gate].path == card
            reconcile_approval_dispatch(root)
            assert ready_to_plan_event_count(sibling, root=root) == 1
            assert _git(predecessor, "rev-parse", "HEAD") == local
            assert inherited_gate.is_file()
        return

    # Reproduce an old supervisor that rewrote the first delivery before the
    # failed push. The lead can still request and accept a subsequent Task.
    prior = prepare_feature_publication(ids.feature_follow, root=root)
    adopt_feature_publication(owner, ids.feature_follow, prior)
    assert not retry_deferred(root, ids.feature_follow)
    extra = mint_task("Follow-up verification", depends_on=[ids.task_follow],
                      feature_id=ids.feature_follow, root=root)
    reconcile_approval_dispatch(root)
    assert task_dispatched_count(extra, root=root) == 1
    _scripted_swe(scenario, extra, rel="extra.txt")
    assert _git(root, "rev-parse", prefix + "/normalized") == prior.tip_sha
    active = meta.path
    active.write_text(active.read_text() + "\nIndependent verification pending.\n")
    _git(owner, "commit", "-am", "Record the outstanding verification")
    reset_automation_memory()
    _tick_scan_active(root)
    assert read_doc(ids.feature_follow, root=root).meta.status == "active"
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 1
    # The predecessor updates documentation outside the shared history.
    (predecessor / "other.txt").write_text("unreviewed change")
    _git(predecessor, "add", "other.txt")
    _git(predecessor, "commit", "-m", "Unrelated local edit")
    card = next((predecessor / "docs/features/3_completed").glob(f"{ids.feature_gate}_*.md"))
    card.write_text(card.read_text() + "\nOwner-only closeout notes.\n")
    _git(predecessor, "commit", "-am", "Finish local closeout")
    # Benign local movement still requires a current, open predecessor.
    available = False
    reconcile_completion_with_prompts(root=root)
    assert len(created) == 1
    assert not _git(remote, "branch", "--list", follow)
    available = True
    from cascade.completion_reconcile import reconcile_completion

    # A directed retry is immediate even during automatic backoff.
    reconcile_completion(root=root, owner_id=ids.feature_follow)
    reconcile_completion_with_prompts(root=root)
    assert len(created) == 2
    assert "other.txt" not in _git(remote, "ls-tree", "--name-only", follow).splitlines()
    assert publication_failure(root, ids.feature_follow) is None
    assert _git(remote, "show", f"{follow}:extra.txt") == extra
    assert _git(remote, "log", "--format=%B", f"{prior.base_sha}..{follow}").count("Cascade-Task:") == 2
    assert task_dispatched_count(extra, root=root) == 1
    assert created[1].target_branch == gate
    assert _git(remote, "rev-parse", gate) == advertised
    assert "Independent verification pending." in _git(
        remote, "show", f"{follow}:{active.relative_to(owner)}",
    )
    assert "Owner-only" not in _git(remote, "show", f"{follow}:{card.relative_to(predecessor)}")
    assert review.review_record_for_feature(ids.feature_follow, root=root)["target_head"] == advertised
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 1


def test_feature_returns_feedback_then_replaces_rejected_task(lifecycle_scenario, monkeypatch):
    from cascade.boss.view import compute_boss_view
    from cascade.feature.mint import mint_task
    from cascade.feature.task_review import review_task
    from cascade.task.failure import fail_task
    from cascade.workspace.kickoff import kickoff_graph_queue_event
    from cascade.feature.graph import _first_feature_role, ensure_feature_graph
    from cascade.feature.checkpoint import thread_config
    from cascade.task.graph import ensure_task_graph
    from cascade.task.checkpoint import thread_config as task_config

    root, ids = lifecycle_scenario.root, lifecycle_scenario.ids
    task, feature = ids.task_gate, ids.feature_gate
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    install_scenario_review_recording(monkeypatch, lifecycle_scenario)
    get_task_run(task).state = "coding"  # the fixture suppresses provider boot
    config = root / "cascade.toml"
    config.write_text(config.read_text().replace("[automation]", "[automation]\ntask_review_rounds = 1"))
    fail_task(task, "tests_red", root=root)
    assert compute_boss_view(root=root).slots_free == 4
    kickoff_graph_queue_event(feature, root=root)
    messages = ensure_feature_graph(feature, root=root).get_state(thread_config(feature)).values["messages"]
    assert sum(m.get("name") == "TaskReviewRequested" for m in messages) == 1
    state = {"messages": messages, "feature_id": feature}
    assert _first_feature_role(state) == "feature_architect"
    first = execution_view(task, root=root)["task_review"]["review_id"]
    with pytest.raises(ValueError, match="validated"):
        review_task(task, first, "accept", feature_id=feature, root=root)
    original_run = get_task_run(task)
    review_task(task, first, "request_changes", "Fix the parser", feature_id=feature, root=root)
    assert not reconcile_approval_dispatch(root)["tasks"]
    assert get_task_run(task) is original_run
    assert task_dispatched_count(task, root=root) == 1
    kickoff_graph_queue_event(task, root=root)
    messages = ensure_task_graph(task, root=root).get_state(task_config(task)).values["messages"]
    assert any(m.get("name") == "TaskChangesRequested" and "Fix the parser" in m["content"] for m in messages)
    assert task not in pending_task_merges(root)
    assert compute_boss_view(root=root).slots_free == 3
    dependent = mint_task(
        "Dependent check", depends_on=[task], body_stub=f"See original {task}.",
        feature_id=feature, root=root,
    )
    fail_task(task, "tests_red", root=root)
    second = execution_view(task, root=root)["task_review"]["review_id"]
    with pytest.raises(ValueError, match="stale"):
        review_task(task, first, "request_changes", "Replay", feature_id=feature, root=root)
    args = task, second, "request_changes", "Use the standard library parser"
    replacement = review_task(*args, feature_id=feature, root=root)["replacement_id"]
    assert review_task(*args, feature_id=feature, root=root)["replacement_id"] == replacement
    assert read_doc(task, root=root).meta.status == "cancelled"
    assert "Use the standard library parser" in read_doc(replacement, root=root).body
    successor = read_doc(dependent, root=root)
    assert successor.meta.depends_on == [replacement]
    assert f"- {replacement}" in successor.body and f"See original {task}." in successor.body
    dispatched = reconcile_approval_dispatch(root)["tasks"]
    assert replacement in dispatched and dependent not in dispatched

    # A replaced Task must not leave the Feature waiting on cancellation consent.
    _scripted_swe(lifecycle_scenario, replacement, rel="replacement.txt")
    assert task_dispatched_count(dependent, root=root) == 1
    _scripted_swe(lifecycle_scenario, dependent, rel="dependent.txt")
    reconcile_completion_with_prompts(root=root)
    assert feature_review_pending(feature, root=root)
    assert read_doc(feature, root=root).meta.status == "completed"


def test_replacement_chain_returns_to_feature_then_publishes_once(lifecycle_scenario, monkeypatch):
    """An older product checkout must not cause recursive supervisor repair work."""
    import asyncio
    from unittest.mock import Mock

    from cascade.agent.graph_turn import run_planning_role_turn
    from cascade.agent.types import RoleResult
    from cascade.feature.graph import ingest_queue, invoke_tool
    from cascade.feature.publication import normalized_task_commit_id, prepare_feature_publication
    from cascade.feature.wiring import load_feature_tools
    from cascade.task.failure import fail_task
    from cascade.war_room.serialize import board_view_from_index
    from cascade.workspace.integration_worktree import refresh_merged_board

    root, ids = lifecycle_scenario.root, lifecycle_scenario.ids
    original, feature = ids.task_gate, ids.feature_gate
    owner = integration_worktree_path("feature", feature, trunk=root)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    install_scenario_review_recording(monkeypatch, lifecycle_scenario)
    publish = Mock(wraps=review.ensure_feature_review)
    monkeypatch.setattr(review, "ensure_feature_review", publish)
    load_feature_tools()
    monkeypatch.setattr("cascade.workspace.kickoff.model_turn_authorized", lambda: True)
    monkeypatch.setattr("cascade.watchdog.role_skills.load_role_skills_context", lambda *_: [])
    config = root / "cascade.toml"
    config.write_text(config.read_text().replace("[automation]", "[automation]\ntask_review_rounds = 0"))
    get_task_run(original).state = "coding"
    fail_task(original, "tests_red", root=root)

    def answer(task, decision, feedback):
        review = execution_view(task, root=root)["task_review"]
        return invoke_tool(feature, "review_task", {
            "task_id": task, "review_id": review["review_id"],
            "decision": decision, "feedback": feedback,
        }, root=root)

    successor = answer(original, "request_changes", "Use a fresh implementation.")["replacement_id"]
    assert reconcile_approval_dispatch(root)["tasks"] == [successor]
    get_task_run(successor).state = "coding"
    fail_task(successor, "tests_red", root=root)
    pending = execution_view(successor, root=root)["task_review"]
    assert pending["replacement_of"] == original
    reset_automation_memory()
    for _ in range(2):
        with pytest.raises(ValueError, match="budget exhausted"):
            answer(successor, "request_changes", "Try again")
        assert reconcile_approval_dispatch(root)["tasks"] == []
        assert execution_view(successor, root=root)["task_review"] == pending
    assert read_doc(feature, root=root).meta.children == [original, successor]
    board = board_view_from_index(refresh_merged_board(root), root=root, focused=True, feature_id=feature)
    parent = next(item for item in board["features"]["2_active"] if item["id"] == feature)
    assert parent["reviewing_task_ids"] == [successor]
    assert parent["team_phase"] == board["tasks"]["2_active"][0]["execution"]["phase"] == "reviewing"

    async def reviewer(role, model_id, prompt, **kwargs):
        # Model the old checkout's refusal of a cancellation without a disposition.
        # Even after normalization its answer disagrees with the running supervisor.
        retired = read_doc(original, root=owner).meta
        assert retired.status == "cancelled"
        assert not any(entry.child_id == original for entry in read_doc(feature, root=owner).meta.cancellation_feedback)
        assert f"{original} → {successor}" in prompt
        if "Child delivery is complete." in prompt:
            assert "review_id" not in kwargs
            return RoleResult(text="Ready for Feature review", status="finished")
        assert kwargs["review_id"] == pending["review_id"]
        assert pending["review_id"] in prompt and "Child delivery is incomplete." in prompt
        with pytest.raises(ValueError, match="new implementation approach"):
            answer(successor, "replan", "Use a fresh implementation.")
        # Clarify the replacement in the same review, without a new dispatch.
        from cascade.task.swe_turn import augment_swe_prompt_with_work_context
        revised = "Return the expected output directly. Verify with a focused test."
        assert invoke_tool(feature, "revise_task", {
            "task_id": successor, "body": revised,
        }, root=root)
        updated = read_doc(successor, root=root)
        assert updated.meta.parent_rev == read_doc(feature, root=root).sha
        assert revised in augment_swe_prompt_with_work_context(successor, "", root=root)
        assert execution_view(successor, root=root)["task_review"] == pending
        for _ in range(2):
            answer(successor, "replan", "Write the expected output directly and verify it.")
        return RoleResult(text="Replanned", status="finished")

    def run_reviewer(role):
        state = ingest_queue(feature, root=root)
        state.update(model_ids={role: "fixture"}, provider_ids={role: "codex"})
        return asyncio.run(run_planning_role_turn(
            role, state, root=root, run_turn=reviewer, feature_id=feature,
        ))

    assert run_reviewer("feature_architect") == "Replanned"
    assert execution_view(successor, root=root)["phase"] == "queued"
    events, _ = read_events(successor, 0, root=root)
    assert sum(event.type == "TaskChangesRequested" for event in events) == 1

    def resume_legacy_review():
        # A pre-upgrade review with no predecessor in the execution ledger
        # still has the handoff on the cancelled child in the Feature branch.
        from cascade.task.execution import _read, _write

        records = _read(root)
        records.pop(original)
        records[successor]["task_review"].pop("replacement_of")
        _write(root, records)
        reset_automation_memory()
        with pytest.raises(ValueError, match="budget exhausted"):
            answer(successor, "request_changes", "One more replacement")
        assert successor in pending_task_merges(root)
        assert read_doc(feature, root=root).meta.children == [original, successor]

    _scripted_swe(lifecycle_scenario, successor, rel="replacement.txt", before_accept=resume_legacy_review)
    reconcile_completion_with_prompts(root=root)
    assert feature_review_pending(feature, root=root)
    history = prepare_feature_publication(feature, root=root)
    assert history.task_ids == (successor,)
    assert [normalized_task_commit_id(owner, sha) for sha in history.commits] == [successor]
    assert _git(owner, "show", "HEAD:replacement.txt") == successor
    reset_automation_memory()
    assert run_reviewer("feature_lead") == "Ready for Feature review"
    reconcile_completion_with_prompts(root=root)
    publish.assert_called_once()
    assert task_dispatched_count(successor, root=root) == 1
    assert read_doc(feature, root=root).meta.children == [original, successor]


def test_progressive_plan_during_delivery(lifecycle_war_room, monkeypatch, tmp_path):
    """Exercise the real review page while the registered Epic team commits."""
    from dataclasses import replace

    from playwright.sync_api import expect, sync_playwright

    from cascade.board.store import write_doc
    from cascade.war_room import plan_comparison
    from cascade.workspace.integration_worktree import integration_worktree_path
    from tests.war_room.test_plan_comparison import commit

    room = lifecycle_war_room
    scenario = room.scenario
    work = scenario.ids.epic
    owner = integration_worktree_path("epic", work, trunk=scenario.root)
    design = owner / "scope/DESIGN.md"
    design.parent.mkdir()
    other_design = design.parent / "Other/DESIGN.md"
    other_design.parent.mkdir()
    other_design.write_text("# Second selection")

    def advance(label):
        design.write_text("# " + label)
        doc = read_doc(work, root=owner)
        write_doc(replace(doc, body=doc.body + "\n# " + label), root=owner)
        return commit(owner, label)

    # The scripted team has no Structurizr workspace. Supply only the renderer
    # result at the preview boundary, keyed by the actual planning checkout.
    old = advance("Original proposal")
    _, _, base, _ = plan_comparison.comparison_context(owner, work)
    pairs = {}

    def register(proposal):
        pairs[proposal] = {"current": "snapshot-base", "proposed": f"snapshot-{len(pairs)}"}

    register(old)
    errors = []

    def preview(root, work_id, *, snapshot_ids=None, resource, view_key=None, **kwargs):
        _, _, current, tip = plan_comparison.comparison_context(root, work_id)
        if current != base or tip not in pairs:
            errors.append((current, tip))
            raise ValueError("Unexpected comparison")
        pins = pairs[tip]
        if snapshot_ids is not None and snapshot_ids != pins:
            if snapshot_ids != pairs[old] or tip == old:
                errors.append((snapshot_ids, pins))
            raise ValueError("Preview snapshot belongs to a different project or proposal")
        views = [dict(key=key, level="systemContextViews", state="changed",
                      current_state="present", proposed_state="present")
                 for key in ("Context", "Services")]
        if resource == "view":
            if snapshot_ids != pins or view_key not in {"Context", "Services"}:
                errors.append((snapshot_ids, view_key))
                raise ValueError("Unexpected selection")
            views = [view for view in views if view["key"] == view_key]
            views[0].update(combined_empty=True, proposed=dict(repository_key=view_key, revision=tip))
        return dict(owner_work_id=work_id, project_comparison=True, draft=True,
                    approval_context=None, newer_revision_available=tip == old, snapshot_ids=pins, state="ready", views=views,
                    view_key=view_key or "Context", level="systemContextViews")

    monkeypatch.setattr(plan_comparison, "draft_diagrams", preview)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(45000)
        writes = []

        def record_write(request):
            if request.method == "POST" and not request.url.endswith("/plan-preview"):
                writes.append(request.url)

        page.on("request", record_write)
        # Delay delivery to the application only after both live HTTP bodies
        # have arrived. Tab changes normally abort deselected requests.
        page.add_init_script("""
          const request = window.fetch;
          window.lateReplies = [];
          window.previous = [];
          window.fetch = async (url, options = {}) => {
            const comparison = /design-comparison/.test(url) ||
              (/plan-preview/.test(url) && JSON.parse(options.body).resource === "view");
            if (!comparison || sessionStorage.getItem("heldOnce")) return request(url, options);
            delete options.signal;
            const result = await request(url, options);
            window.previous.push(await result.clone().json());
            await new Promise(release => {
              window.lateReplies.push(release);
              if (window.lateReplies.length === 2) sessionStorage.setItem("heldOnce", "yes");
            });
            return result;
          };
        """)

        def tab(name):
            return page.locator(f'[data-review-tab="{name}"]')

        entry = page.locator('[data-design-path="scope/DESIGN.md"]')
        selected = page.locator(".paired-c4-view-select")
        held = []

        def hold(route):
            response = route.fetch()
            assert response.ok, response.text()
            held.append((route, response))
            page.evaluate("count => window.heldCount = count", len(held))

        url = room.base_url + "/plan/" + work + "#plan-comments"
        page.goto(url)
        expect(page.locator("#plan-comments")).to_be_in_viewport()
        expect(page.locator("#plan-comment-status")).to_have_text("")
        tab("design").click()
        entry.click()
        page.wait_for_function("window.lateReplies.length === 1")
        expect(page.locator(".review-design-changes")).to_contain_text("Loading comparison")
        page.evaluate("""() => {
          window.live = [".review-design-panel", "#paired-c4-review"].map(
            selector => document.querySelector(selector));
        }""")
        tab("c4").click()
        page.wait_for_function("window.lateReplies.length === 2")
        markdown, diagram = page.evaluate("window.previous")
        def check_pair(markdown, diagram, proposal):
            assert markdown["current_revision"] == base
            assert markdown["proposed_revision"] == proposal
            assert diagram["snapshot_ids"] == pairs[proposal]
            print("Design and C4", base, proposal, pairs[proposal])

        check_pair(markdown, diagram, old)
        selected.select_option(index=1)
        revision = page.locator(".paired-c4-revision").last
        expect(revision).to_contain_text("Services")
        tab("design").click()
        other = page.locator('[data-design-path="scope/Other/DESIGN.md"]')
        other.click()
        changes = page.locator(".review-design-panel .review-diff-added code")
        expect(changes).to_have_text("+# Second selection")
        design.write_text("# Current proposal")
        tip = commit(owner, "Current proposal")
        register(tip)
        page.get_by_text("Refresh designs").click()
        with page.expect_response("**/design-comparison?*") as current_design:
            entry.click()
        expect(changes).to_have_text("+# Current proposal")
        recovered = current_design.value.json()
        tab("c4").click()
        with page.expect_response(lambda r: r.url.endswith("/plan-preview")
                                  and r.request.post_data_json["resource"] == "view"
                                  and r.request.post_data_json["snapshot_ids"] == pairs[tip]) as current_view:
            page.get_by_text("Compare latest revisions").click()
        check_pair(recovered, current_view.value.json(), tip)
        assert current_view.value.request.post_data_json["snapshot_ids"] == pairs[tip]
        assert recovered["comparison_id"] in current_design.value.request.url
        expect(revision).to_contain_text(tip)
        print("Recovered before obsolete delivery", tip, pairs[tip], page.evaluate("lateReplies.length"))
        page.evaluate("""async () => {
            if (!live.every(panel => panel.isConnected)) throw Error("Detached before release");
            window.lateReplies.forEach(release => release());
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        }""")
        expect(revision).to_contain_text(tip)
        tab("design").click()
        expect(changes).to_have_text("+# Current proposal")
        assert writes == []
        print("Released obsolete Design and C4 last", old, pairs[old])
        assert page.evaluate("""() => live.every(panel => panel.isConnected &&
            document.querySelector(panel.id ? "#" + panel.id : ".review-design-panel") === panel)""")
        tip = advance("Current proposal\n")
        register(tip)
        page.route("**/review-state?*", hold, times=1)
        page.evaluate("history.replaceState(null, '', location.pathname + '#plan-comments')")
        page.reload()
        expect(page.locator("#plan-body")).to_contain_text("Current proposal")
        expect(page.locator("#review-status")).to_contain_text("Checking")
        expect(page.locator(".epic-plan-readiness-approve:enabled")).to_have_count(0)
        page.wait_for_function("window.heldCount === 1")
        review, response = held.pop()
        assert response.json()["work_id"] == work
        assert response.json()["document_sha"] == read_doc(work, root=owner).sha
        review.fulfill(response=response)
        expect(page.locator("#review-status")).to_have_text("")
        expect(page.get_by_role("button", name="Approve plan", exact=True)).to_be_disabled()
        refused = page.request.post(room.base_url + "/api/approve_epic_plan", data={"id": work})
        assert refused.status == 409, refused.text()
        assert refused.json(), refused.text()
        page.locator("#plan-comment-body").fill("Review current scope")
        with page.expect_response("**/api/comment") as posted:
            page.locator("#plan-comment-send").click()
        assert posted.value.ok, posted.value.text()
        thread = page.locator(".plan-comment-body-text")
        expect(thread).to_have_text("Review current scope")

        def fail(route):
            route.fulfill(status=503, json={"error": "Interrupted"})

        def interrupt_design(route):
            assert tip in route.request.url
            fail(route)

        page.route("**/design-comparison?*", interrupt_design, times=1)
        tab("design").click()
        entry.click()
        retry = page.get_by_text("Retry comparison")
        retry.wait_for()
        page.screenshot(path=tmp_path / "design-retry.png")
        tab("work").click()
        expect(thread).to_be_visible()
        tab("design").click()
        with page.expect_response("**/design-comparison?*") as retried:
            retry.press("Enter")
        assert retried.value.json()["proposed_revision"] == tip
        expect(page.locator(".review-design-panel .review-diff-added code")).to_have_text("+# Current proposal")

        def interrupt_view(route):
            if route.request.post_data_json["resource"] == "view":
                assert route.request.post_data_json["snapshot_ids"] == pairs[tip]
                fail(route)
            else:
                route.continue_()

        page.route("**/plan-preview", interrupt_view)
        tab("c4").click()
        retry = page.get_by_text("Retry diagram")
        retry.wait_for()
        page.screenshot(path=tmp_path / "diagram-retry.png")
        page.unroute("**/plan-preview", interrupt_view)
        with page.expect_response("**/plan-preview") as ready:
            retry.press("Enter")
        check_pair(retried.value.json(), ready.value.json(), tip)
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        expect(revision).to_contain_text(tip)
        tab("design").click()
        expect(page.locator(".review-design-panel")).to_contain_text(tip)
        expect(page.locator(".review-design-panel .review-diff-added code")).to_have_text("+# Current proposal")
        tab("work").click()
        expect(thread).to_have_text("Review current scope")
        expect(page.locator("#plan-body")).to_contain_text("Current proposal")
        expect(page.get_by_role("button", name="Approve plan", exact=True)).to_be_disabled()
        page.screenshot(path=tmp_path / "current-plan.png")
        page.reload()
        expect(thread).to_have_text("Review current scope")
        tab("design").click()
        with page.expect_response("**/design-comparison?*") as refreshed:
            entry.click()
        with page.expect_response(lambda r: r.url.endswith("/plan-preview")
                                  and r.request.post_data_json["resource"] == "view") as view:
            tab("c4").click()
        check_pair(refreshed.value.json(), view.value.json(), tip)
        expect(revision).to_contain_text(tip)
        assert writes == [room.base_url + "/api/comment"]
        obsolete = page.request.post(room.base_url + "/api/architecture/plan-preview", data={
            "work_id": work, "resource": "view", "snapshot_ids": pairs[old],
            "view_key": "Context", "level": "systemContextViews",
        })
        assert obsolete.status == 503 and "different project or proposal" in obsolete.text()
        print("Old pin refusal", obsolete.status, obsolete.json())
        assert not errors
        feature = scenario.ids.feature_gate
        gate = integration_worktree_path("feature", feature, trunk=scenario.root)
        scope = read_doc(feature, root=gate)
        write_doc(replace(scope, body=scope.body + "\n## Scope\nChanged scope"), root=gate)
        page.goto(room.base_url + "/plan/" + feature + "#plan-comments")
        expect(page.locator("#plan-comments")).to_be_in_viewport()
        expect(page.locator("#review-status")).to_have_text("")
        # Once work is admitted, plan edits are reviewed on the PR.
        approval = page.request.post(
            room.base_url + "/api/approve_feature",
            data={"id": feature, "expected_scope_revision": "obsolete"},
        )
        assert approval.status == 200
        assert approval.json()["newly_approved"] is False
        assert approval.json()["approval_state"] == "approved"
        assert approval.json()["execution_state"] == "admitted"
        assert writes == [room.base_url + "/api/comment"]
        browser.close()


def test_replanned_delivery_waits_for_feature_when_unchanged(lifecycle_scenario, monkeypatch):
    from cascade.feature.task_review import nudge_idle_reviews, pending_task_reviews, review_task
    from cascade.task.failure import fail_task
    from cascade.task_rollup import retry_pending_task_merges
    from cascade.war_room.serialize import board_view_from_index
    from cascade.workspace.integration_worktree import refresh_merged_board

    root, ids = lifecycle_scenario.root, lifecycle_scenario.ids
    original, feature = ids.task_gate, ids.feature_gate
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    config = root / "cascade.toml"
    config.write_text(config.read_text().replace("[automation]", "[automation]\ntask_review_rounds = 0"))
    get_task_run(original).state = "coding"
    fail_task(original, "tests_red", root=root)
    first = execution_view(original, root=root)["task_review"]["review_id"]
    task = review_task(original, first, "request_changes", "Replace the broken implementation.",
                       feature_id=feature, root=root)["replacement_id"]
    assert reconcile_approval_dispatch(root)["tasks"] == [task]
    run = get_task_run(task)

    def validate():
        result = swe_run_tests(task_id=task, task_run=run, root=root)
        assert result["exit_code"] == 0, result
        on_tests_finished(task, result, root=root)
        assert retry_pending_task_merges(root) == []
        return execution_view(task, root=root)["task_review"]

    def requests():
        return [event for event in read_events(feature, 0, root=root)[0]
                if event.type == "TaskReviewRequested" and event.payload["task_id"] == task]

    swe_write("test_output.py", "def test_output(): assert True\n", task_id=task, task_run=run, root=root)
    swe_commit("Deliver initial fixture", task_id=task, task_run=run, root=root)
    proposed = validate()
    review_task(task, proposed["review_id"], "replan", "Measure the corrected fixture.",
                feature_id=feature, root=root)
    held = validate()
    reset_automation_memory()
    assert retry_pending_task_merges(root) == []
    assert not nudge_idle_reviews(feature, root=root, active_tasks={task})
    assert len(requests()) == 1
    assert pending_task_reviews(feature, root=root) == [held]
    board = board_view_from_index(refresh_merged_board(root), root=root, focused=True, feature_id=feature)
    row = next(item for item in board["tasks"]["2_active"] if item["id"] == task)
    assert row["execution"]["task_review"]["unchanged_after_replan"]
    assert task in pending_task_merges(root)

    # A deliberate team decision can resume work, and a changed delivery gets reviewed.
    review_task(task, held["review_id"], "replan", "The baseline is ready. Include measurements.",
                feature_id=feature, root=root)
    swe_write("results.txt", "Measured the corrected fixture.\n", task_id=task, task_run=run, root=root)
    swe_commit("Add measurements", task_id=task, task_run=run, root=root)
    updated = validate()
    assert len(requests()) == 2
    assert updated["evidence"] != proposed["evidence"]
    assert not updated.get("needs_attention")


def test_local_delivery_does_not_wait_for_unrelated_review(lifecycle_scenario, monkeypatch):
    from types import SimpleNamespace

    from cascade import automation
    from cascade.feature.task_review import review_task
    from cascade.task_rollup import retry_pending_task_merges
    from tests.lifecycle.scenario import commit_task_run

    root, ids = lifecycle_scenario.root, lifecycle_scenario.ids
    task, feature = ids.task_gate, ids.feature_gate
    install_scenario_review_recording(monkeypatch, lifecycle_scenario)
    commit_task_run(task)
    evidence = dict(task_id=task, deliverable_sha=_git(root, "rev-parse", f"task/{task}"),
                    feature_base_sha=_git(root, "rev-parse", f"feat/{feature}"))
    on_tests_finished(task, dict(exit_code=0, final_validation=evidence), root=root)
    historical = review.EpicReviewSnapshot(
        stage="completed", review_url="https://github.com/example/o/pull/1",
        source_branch="epic/epic_999", target_branch="main", forge_state="merged",
        generation=1, observation_identity="1" * 64, verified_closure=True,
    )
    assert review.persist_epic_review_snapshot("epic_999", historical, root=root)
    now = 1000
    monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr("cascade.review_health.reconcile_open_review_health", Mock())
    monkeypatch.setattr("cascade.watchdog.team_delivery.reconcile_team_delivery", Mock())
    automation.poll_reviews(root)
    assert not retry_pending_task_merges(root)
    review_id = execution_view(task, root=root)["task_review"]["review_id"]
    review_task(task, review_id, "accept", feature_id=feature, root=root)
    with monkeypatch.context() as busy:
        busy.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda work: work == feature)
        assert task in retry_pending_task_merges(root)
        assert not review.review_record_for_feature(feature, root=root)
    now += 10
    advance_work(root)
    assert review.review_record_for_feature(feature, root=root)


def test_drain_dispatches_task_minted_in_feature_checkout(lifecycle_scenario):
    from cascade.boss.orders import _handle_drain_requested
    from cascade.workspace.integration_worktree import refresh_merged_board
    from tests.support import add_doc, commit_board

    root, feature = lifecycle_scenario.root, lifecycle_scenario.ids.feature_gate
    checkout = integration_worktree_path("feature", feature, trunk=root)
    add_doc(checkout, id="task_777", title="followup", tier="task", parent=feature)
    commit_board(checkout, message="add followup")
    refresh_merged_board(root)
    _handle_drain_requested(dict(feature_id=feature), root)
    assert task_dispatched_count("task_777", root=root) == 1
    assert "task_777" not in reconcile_approval_dispatch(root)["tasks"]
