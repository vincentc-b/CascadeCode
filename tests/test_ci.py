"""Exercise the hosted scope choices with Git and real pytest subprocesses."""

from pathlib import Path
import subprocess

from tests import ci
from tests.support import make_repo


def test_pr_and_merge_scopes_do_not_hide_regressions(tmp_path, monkeypatch, capfd):
    repo = make_repo(tmp_path)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")

    def git(*args):
        subprocess.run(["git", *args], check=True, capture_output=True)

    def write(name, body="pass"):
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"def test_check(): {body}\n")

    scenario = "tests/lifecycle/test_approval_to_rollup_scenario.py"
    unit = "tests/task/test_tools.py"
    integration = "tests/task/test_delivery_boundary_integration.py"
    unrelated = "tests/board/test_unrelated.py"
    for name in (scenario, unit, integration, "tests/board/test_parse.py",
                 "tests/test_completion_rollup_integration.py"):
        write(name)
    dispatch = "tests/watchdog/test_dispatch.py"
    reviews = "tests/war_room/test_open_reviews_api.py"
    generations = "tests/feature/test_review_generations.py"
    for name in (dispatch, reviews, generations, "tests/test_approval_dispatch_integration.py",
                 "tests/test_stacked_dispatch_integration.py"):
        write(name)
    renderer = "tests/war_room/test_architecture_planning_browser_journey.py"
    write(renderer)
    write("tests/war_room/test_ui_render.py")
    git("add", ".")
    git("commit", "-m", "base")
    git("checkout", "-b", "feat/child")
    write("cascade/task/tools.py")
    write("tests/task/test_added.py")
    git("add", ".")
    git("commit", "-m", "child")
    git("checkout", "main")
    write(unrelated, "assert False")
    git("add", ".")
    git("commit", "-m", "predecessor advanced")
    git("merge", "--no-ff", "--no-edit", "feat/child")

    assert ci.feature_tests(repo, "HEAD^1") == sorted([scenario, unit, integration, "tests/task/test_added.py"])
    assert ci.main(ci.review_scope("pull_request", "feat/child", "feat/parent")) == 0
    assert "4 passed" in capfd.readouterr().out
    assert ci.review_scope("pull_request", "feat/child", "epic/example") == "feature"
    assert ci.review_scope("pull_request", "other", "main") == "full"
    assert ci.main(ci.review_scope("pull_request", "epic/example", "main")) == 1
    assert unrelated in capfd.readouterr().out
    assert ci.main(ci.review_scope("push", "", "")) == 0
    assert "2 passed" in capfd.readouterr().out

    # The same stacked branch changes test scope when retargeted to main.
    assert ci.review_scope("pull_request", "feat/child", "main") == "full"
    for source, expected, excluded in (
        ("stacked_dispatch", {dispatch}, reviews),
        ("feature/repair", {reviews, generations}, dispatch),
    ):
        write(f"cascade/{source}.py")
        git("add", "cascade")
        git("commit", "-m", source)
        selected = ci.feature_tests(repo, "HEAD^1")
        assert expected.issubset(selected)
        assert excluded not in selected and unrelated not in selected
        assert ci.main(ci.review_scope("pull_request", "feat/child", "feat/parent")) == 0

    for name, run_renderer in (("controls.js", False), ("architecture.js", True)):
        asset = Path("cascade/war_room/static") / name
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.write_text("// changed")
        git("add", str(asset))
        git("commit", "-m", name)
        selected = ci.feature_tests(repo, "HEAD^1")
        assert "tests/war_room/test_ui_render.py" in selected
        assert (renderer in selected) == run_renderer

    closure = {
        "tests/lifecycle/test_controller_journey.py",
        "tests/boss/test_completion_wiring.py", "tests/test_epic_review_state.py",
        "tests/lifecycle/test_operator_trunk_closure_journey.py",
        "tests/lifecycle/test_single_review_epic_closure.py",
    }
    assert closure.isdisjoint(selected)
    for source in ("automation", "completion_reconcile", "boss/epic_complete", "review", "review_health"):
        write(f"cascade/{source}.py")
        git("add", "cascade")
        git("commit", "-m", source)
        selected = ci.feature_tests(repo, "HEAD^1")
        assert closure.issubset(selected)
        if source == "review":
            assert generations in selected
        assert ("tests/boss/test_merge_targets.py" in selected) == (source == "boss/epic_complete")
        assert unrelated not in selected and renderer not in selected


def test_parallel_regression_jobs_cover_each_test_once(monkeypatch):
    from types import SimpleNamespace

    tests = [SimpleNamespace(path=f"test_{i // 2}.py", case=i) for i in range(17)]
    monkeypatch.setenv("CI_PARTS", "3")
    executed = []
    for part in range(1, 4):
        monkeypatch.setenv("CI_PART", str(part))
        items = tests.copy()
        ci.pytest_collection_modifyitems(items)
        executed.extend(item.case for item in items)
    assert sorted(executed) == list(range(len(tests)))
