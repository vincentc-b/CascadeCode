"""End-to-end lifecycle scenario: approval through feature and epic rollup (task_010)."""

from __future__ import annotations

import json
import subprocess
import urllib.request

import pytest

from cascade.automation import advance_work, reconcile_approval_dispatch, reset_automation_memory
from cascade.board.store import read_doc
from cascade.boss.merge import merge_task_branch
from cascade.boss.rollup import try_complete_feature
from cascade.boss.epic_complete import reset_epic_close_prompt_surfaces
from cascade.completion_reconcile import reconcile_completion_with_prompts
from cascade import review
from cascade.review import feature_review_pending
from cascade.task.worktree import get_task_run
from cascade.tracking import MergeRequest
from cascade.watchdog import dispatch_feature, read_events
from cascade.workspace.integration_worktree import integration_worktree_path
from tests.test_epic_review_state import _green_post_merge_ci
from tests.lifecycle.scenario import (
    commit_task_run,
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


def _close_feature_review_and_rollup(scenario, feature_id: str) -> dict[str, list[str]]:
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
        "post_merge_ci": {"state": "green", "merge_sha": merge, "observed_target_sha": merge},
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
    _assert_rollup_blocked(scenario, feature_id, "intended_target_not_verified")

    epic_checkout = integration_worktree_path("epic", ids.epic, trunk=root)
    _git(epic_checkout, "merge", "--ff-only", merge)
    _git(root, "merge-base", "--is-ancestor", merge, target_branch)
    _git(root, "merge-base", "--is-ancestor", source, target_branch)
    assert review.feature_delivery_view(feature_id, root=root)["blocker"] == "completion_event_missing"
    result = reconcile_completion_with_prompts(root=root)
    assert review.feature_delivery_view(feature_id, root=root)["phase"] == "verified_integrated"
    return result



def _install_epic_review_observation(monkeypatch, scenario) -> None:
    """Accept the actual published Epic through a disposable local forge remote."""
    root, ids = scenario.root, scenario.ids
    mr = MergeRequest(
        "https://github.example/o/r/pull/90", "90", "github",
        f"epic/{ids.epic}", "main", False,
    )
    live = {"state": "open", "merge_sha": None}
    ensure_epic_review = review.ensure_epic_review

    def snapshot(_root, observed, **_kwargs):
        return live if observed.url == mr.url else {"state": "open"}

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
    # Runtime queues and checkpoint files belong to the isolated supervisor,
    # and must be excluded from the operator/reviewer checkout inspection.
    with (root / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
        exclude.write("\n.cascade/\ndocs/_queue/\n")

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

def _merge_scenario_task(scenario, task_id: str, *, rel: str) -> None:
    commit_task_run(task_id, rel=rel, content=f"{task_id}\n")
    result = merge_task_branch(task_id, root=scenario.root)
    assert result.ok, result.reason


def test_lifecycle_approval_to_rollup_system_scenario(
    lifecycle_scenario,
    lifecycle_war_room,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scenario = lifecycle_scenario
    ids = scenario.ids
    root = scenario.root
    install_scenario_review_recording(monkeypatch, scenario)
    _install_epic_review_observation(monkeypatch, scenario)
    reset_epic_close_prompt_surfaces()

    # Seeded approvals: gate feature is active; dependency-gated follow stays undispatched.
    assert gate_feature_active(scenario)
    assert follow_feature_blocked_in_backlog(scenario)
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 0
    assert task_dispatched_count(ids.task_gate, root=root) == 1
    assert task_dispatched_count(ids.task_follow, root=root) == 0
    assert get_task_run(ids.task_gate) is not None

    with urllib.request.urlopen(f"{lifecycle_war_room.base_url}/api/board") as resp:
        board_payload = json.loads(resp.read().decode())
    active_feature_ids = {
        row["id"] for row in board_payload["features"].get("2_active", [])
    }
    backlog_feature_ids = {
        row["id"] for row in board_payload["features"].get("1_backlog", [])
    }
    assert ids.feature_gate in active_feature_ids
    assert ids.feature_follow in backlog_feature_ids

    # Task merge opens review; terminal feature rollup stays blocked on the open MR.
    _merge_scenario_task(scenario, ids.task_gate, rel="gate.txt")
    reconcile_completion_with_prompts(root=root)
    gate = read_doc(ids.feature_gate, root=root)
    assert gate.meta.status == "completed"
    assert gate.meta.path.parent.name == "3_completed"
    assert feature_review_pending(ids.feature_gate, root=root)
    assert feature_completed_count(ids.epic, ids.feature_gate, root=root) == 0
    assert follow_feature_blocked_in_backlog(scenario)
    assert ready_to_plan_event_count(ids.feature_follow, root=root) == 0

    gate_rollup = _close_feature_review_and_rollup(scenario, ids.feature_gate)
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
    _merge_scenario_task(scenario, ids.task_follow, rel="follow.txt")
    reconcile_completion_with_prompts(root=root)
    assert feature_review_pending(ids.feature_follow, root=root)
    assert feature_completed_count(ids.epic, ids.feature_follow, root=root) == 0

    follow_rollup = _close_feature_review_and_rollup(scenario, ids.feature_follow)
    assert follow_rollup["features"] == [ids.feature_follow]
    assert follow_rollup["epics"] == [ids.epic]
    assert feature_completed_count(ids.epic, ids.feature_follow, root=root) == 1
    epic = read_doc(ids.epic, root=root)
    assert epic.meta.status == "completed"
    assert epic.meta.path.parent.name == "3_completed"
    assert epic_ready_to_close_toast_count(ids.epic, root=root) == 0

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
