import pytest

from cascade import review
from cascade.automation import reconcile_approval_dispatch
from cascade.feature.task_review import review_task
from cascade.task.failure import fail_task
from cascade.task.worktree import get_task_run
from cascade.task.execution import execution_view
from tests.lifecycle.controller import Controller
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
