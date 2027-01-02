import os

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


def open_epic(c):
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

    return replacement


def test_epic_68(controller):
    c = controller
    root, feature = c.root, c.scenario.ids.feature_gate
    replacement = open_epic(c)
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


@pytest.mark.parametrize("seed", [int(s) for s in os.getenv("CASCADE_CONTROLLER_SEEDS", "68,427").split(",")])
def test_controller_interruptions(controller, seed, monkeypatch, request):
    """Permute external transitions inside an admitted delivery, then let it settle."""
    from random import Random
    from cascade import review_health
    from cascade.boss import epic_complete
    from cascade.task.action_recovery import load_action
    from cascade.watchdog.events import read_events

    c = controller
    rng = Random(seed)
    request.addfinalizer(lambda: print("controller seed", seed, "trace", c.trace))
    open_epic(c)
    initial = c.head(c.source)
    c.poll()
    stale = c.snapshot(c.root, c.reviews[c.source])
    events = ["restart", "outage", "recheck", "pending", "prune", "advance", "retarget", "closed", "stale",
              "duplicate", "credentials"]
    rng.shuffle(events)
    for event in events:
        c.trace.append(event)
        if event == "advance":
            c.advance_target()
        elif event == "restart":
            c.restart()
        elif event == "prune":
            c.prune()
        elif event == "pending":
            c.check(None)
            c.poll()
        elif event == "recheck":
            c.recheck()
        else:
            def response(*a, **kw):
                if event == "credentials":
                    raise PermissionError("host credentials unavailable")
                if event == "duplicate":
                    return c.snapshot(*a, **kw, duplicate=True)
                if event == "outage":
                    raise OSError("forge unavailable")
                if event == "retarget":
                    return {**stale, "state": "merged", "target_branch": "other"}
                if event == "closed":
                    return {**stale, "state": "closed"}
                return stale

            with monkeypatch.context() as fault:
                fault.setattr(review_health, "merge_request_snapshot", response)
                review_health.reconcile_open_review_health(c.root, owner_id=c.epic)
        assert not c.owners() and not review.epic_review_snapshot(c.epic, root=c.root).verified_closure
        assert c.head(c.source) == initial
    if seed % 2:
        # Neither polling path can replace another writer's commit. The team
        # incorporates it explicitly before continuing with the new lease.
        c.poll()
        initial = c.advance_source()
        c.check("failure")
        rng.choice([c.poll, c.recheck])()
        assert c.head(c.source) == initial and not c.owners()
        git(c.checkout, "fetch", "origin")
        git(c.checkout, "merge", "--ff-only", initial)
    c.check("failure")
    c.until(c.owners)
    owner, = c.owners()
    key = owner["action_id"]
    for _ in range(rng.randint(1, 3)):
        rng.choice([c.poll, c.recheck])()
        assert [a["action_id"] for a in c.owners()] == [key]
    assert len(c.requests()) == 1
    (c.checkout / "fix.txt").write_text("correction")
    git(c.checkout, "add", "fix.txt")
    git(c.checkout, "commit", "-m", "Correct CI")
    correction = git(c.checkout, "rev-parse", "HEAD")
    if seed % 2 == 0:
        from cascade.epic.review_recovery import publish_review_resolution
        from cascade.task.action_recovery import acknowledge_team_recovery

        acknowledge_team_recovery(c.epic, root=c.root)
        c.advance_target("fix.txt")
        c.conflict = True
        c.poll()
        c.restart()
        c.recheck()
        assert [r["action_id"] for r in c.requests()] == [key, key]
        assert git(c.checkout, "rev-parse", "HEAD") == correction
        decision = publish_review_resolution(key, epic_id=c.epic, root=c.root, authorized_paths=["fix.txt"])
        assert decision["reason"] == "semantic_conflict_requires_decision", decision
        (c.checkout / "fix.txt").write_text("correction and " + git(c.checkout, "show", ":3:fix.txt"))
        git(c.checkout, "add", "fix.txt")
        git(c.checkout, "commit", "-m", "Combine the two fixes")
    target = c.advance_target("additional.txt")
    c.interrupt_publication(key)
    published = c.head(c.source)
    assert git(c.checkout, "merge-base", initial, published) == initial
    assert git(c.checkout, "merge-base", correction, published) == correction
    assert git(c.checkout, "merge-base", target, published) == target
    c.conflict = False
    if seed % 2:
        target = c.advance_target("after-push.txt")
    c.check(None)
    c.until(lambda: not c.owners())
    action = load_action(key, root=c.root)
    assert action["recovery_state"] == "completed" and action["attempt_count"] == 1
    assert review.review_record_for_feature(c.epic, root=c.root)["publication_action_id"] == key
    c.check("success")
    c.poll()
    restored = review.feature_review_view(c.epic, root=c.root)["periodic_check"]["restoration"]
    assert restored["state"] == "restored", restored
    assert (c.head(c.source), c.head("main")) == (published, target)
    operator = c.root / "operator.txt"
    operator.write_text("leave this alone")
    merge = c.merge_review(c.source)

    def power_loss(*args, **kwargs):
        raise OSError("completion append interrupted")

    with monkeypatch.context() as fault:
        fault.setattr(epic_complete, "append_event", power_loss)
        c.poll()
    assert review.epic_review_snapshot(c.epic, root=c.root).verified_closure
    c.restart()
    c.poll()
    assert operator.read_text() == "leave this alone"
    assert c.checkout.exists() and not c.owners()
    operator.rename(c.root.parent / "saved.txt")
    c.until(lambda: not c.checkout.exists())
    c.restart()
    c.poll()
    assert git(c.root, "rev-parse", "HEAD") == merge
    assert len([e for e in read_events("war_room", 0, root=c.root)[0] if e.type == "EpicCompleted"]) == 1
