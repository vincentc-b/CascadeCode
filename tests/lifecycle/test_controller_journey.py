import pytest

from cascade import review
from cascade.automation import reconcile_approval_dispatch
from cascade.feature.task_review import review_task
from cascade.task.failure import fail_task
from cascade.task.worktree import get_task_run
from cascade.task.execution import execution_view
from tests.lifecycle.controller import Controller, git
from tests.lifecycle.scenario import quiet_lifecycle_dispatch, seed_lifecycle_scenario, teardown_lifecycle_scenario
from tests.lifecycle.test_approval_to_rollup_scenario import _scripted_swe


@pytest.fixture
def controller(tmp_path, monkeypatch):
    quiet_lifecycle_dispatch(monkeypatch)
    scenario = seed_lifecycle_scenario(tmp_path, monkeypatch, single_feature=True)
    try:
        yield Controller(scenario, monkeypatch)
    finally:
        teardown_lifecycle_scenario(scenario.root)


def test_epic_68(controller):
    c = controller
    ids, root = c.scenario.ids, c.root
    task, feature = ids.task_gate, ids.feature_gate
    get_task_run(task).state = "coding"
    for feedback in ("Correct the parser", "Replace this approach"):
        fail_task(task, "tests_red", root=root)
        request = execution_view(task, root=root)["task_review"]
        result = review_task(task, request["review_id"], "request_changes", feedback,
                             feature_id=feature, root=root)
    replacement = result["replacement_id"]
    assert replacement in reconcile_approval_dispatch(root)["tasks"]
    _scripted_swe(c.scenario, replacement, rel="replacement.txt")
    c.until(lambda: f"feat/{feature}" in c.reviews)
    c.merge_review(f"feat/{feature}")
    c.until(lambda: (review.review_record_for_feature(feature, root=root) or {}).get("completion_receipt"))
    assert feature in c.prune()
    c.until(lambda: c.source in c.reviews)

    from cascade.epic.review_recovery import publish_review_resolution
    from cascade.watchdog.events import read_events
    from cascade.task.action_recovery import acknowledge_team_recovery
    from cascade.feature.publication import normalized_task_commit_id

    assert normalized_task_commit_id(root, c.head(f"feat/{feature}")) == replacement
    path = f"test_{replacement}.py"
    c.advance_target(path)
    c.conflict = True
    c.poll()
    c.recheck()
    request, = c.requests()
    conflict = request["action_id"]
    acknowledge_team_recovery(c.epic, root=root)
    decision = publish_review_resolution(conflict, epic_id=c.epic, root=root, authorized_paths=[path])
    assert decision["reason"] == "semantic_conflict_requires_decision", decision
    # Both versions matter. Retain the peer's data alongside the delivered parser.
    peer = git(c.checkout, "show", ":3:" + path)
    original = git(c.checkout, "show", ":2:" + path)
    (c.checkout / path).write_text(original + f"\n\nPEER_INPUT = {peer!r}\n")
    git(c.checkout, "add", path)
    git(c.checkout, "commit", "-m", "Retain peer input separately")
    resolution = git(c.checkout, "rev-parse", "HEAD")
    new_target = c.advance_target()
    c.restart()
    c.poll()
    published = c.head(c.source)
    assert git(c.checkout, "merge-base", resolution, published) == resolution
    assert git(c.checkout, "merge-base", new_target, published) == new_target
    assert not c.owners()
    c.conflict = False
    c.check(None)
    c.poll()
    c.check("failure")
    c.recheck()
    c.poll()
    repair, = c.owners()
    assert repair["action_id"] != conflict
    assert len(c.requests()) == 2
    acknowledge_team_recovery(c.epic, root=root)
    (c.checkout / "test_peer.py").write_text(
        f"from test_{replacement} import PEER_INPUT\ndef test_peer():\n    assert PEER_INPUT.startswith('peer ')\n"
    )
    git(c.checkout, "add", "test_peer.py")
    git(c.checkout, "commit", "-m", "Verify preservation of peer input")
    correction = git(c.checkout, "rev-parse", "HEAD")
    target = c.advance_target("other.txt")
    c.restart()
    c.poll()
    fixed = c.head(c.source)
    assert git(c.checkout, "merge-base", correction, fixed) == correction
    assert git(c.checkout, "merge-base", target, fixed) == target
    assert not c.owners() and len(c.requests()) == 2
    c.check("success")
    c.poll()
    assert review.feature_review_view(c.epic, root=root)["periodic_check"]["restoration"]["state"] == "restored"
    merge = c.merge_review(c.source)
    c.poll()
    c.restart()
    c.poll()
    assert review.epic_review_snapshot(c.epic, root=root).verified_closure
    assert git(root, "rev-parse", "HEAD") == merge
    assert not c.checkout.exists()
    assert not c.owners()
    assert len([e for e in read_events("war_room", 0, root=root)[0] if e.type == "EpicCompleted"]) == 1
