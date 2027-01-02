"""Select the repository's regression, Feature and post-merge checks."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from cascade.validation_command import affected_tests


def review_scope(event: str, head: str, base: str) -> str:
    if event == "push":
        return "smoke"
    if base == "main" or head.startswith("epic/"):
        return "full"
    return "feature"


def feature_tests(root: Path, base: str) -> list[str]:
    # On GitHub HEAD is the proposed merge. Comparing it to its first parent
    # excludes work inherited from the Epic or stacked predecessor.
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--"],
        cwd=root,
    )
    changed = tuple(os.fsdecode(diff).rstrip("\0").split("\0"))
    selected = set(affected_tests(root, changed))
    selected.add("tests/lifecycle/test_approval_to_rollup_scenario.py")
    # Cross-module consumers have different names from the behavior they exercise.
    paths = set(changed)
    if paths.intersection({
        "cascade/automation.py", "cascade/boss/view.py", "cascade/feature/readiness.py",
        "cascade/stacked_dispatch.py", "cascade/watchdog/dispatch.py",
        "cascade/dependency_evaluation.py",
    }):
        selected.update({
            "tests/watchdog/test_dispatch.py", "tests/test_approval_dispatch_integration.py",
            "tests/test_stacked_dispatch_integration.py",
        })
    if paths.intersection({"cascade/feature/repair.py", "cascade/review.py"}):
        selected.add("tests/feature/test_review_generations.py")
    if paths.intersection({
        "cascade/review.py", "cascade/review_health.py", "cascade/feature/repair.py",
        "cascade/feature/review_recovery.py", "cascade/war_room/serialize.py",
        "cascade/war_room/static/open_reviews_pane.js",
    }):
        selected.add("tests/war_room/test_open_reviews_api.py")
    closure = {
        "cascade/automation.py", "cascade/completion_reconcile.py", "cascade/boss/epic_complete.py",
        "cascade/review.py", "cascade/review_health.py",
    }
    if paths.intersection(closure):
        selected.update({
            "tests/boss/test_completion_wiring.py", "tests/test_epic_review_state.py",
            "tests/lifecycle/test_operator_trunk_closure_journey.py",
            "tests/lifecycle/test_single_review_epic_closure.py",
        })
    if paths.intersection(closure | {
        "cascade/review_rebase.py", "cascade/tracking.py",
        "cascade/team_review_recovery.py", "cascade/review_limit_replacement.py",
        "cascade/workspace/integration_worktree.py", "cascade/watchdog/incident_postcheck.py",
        "tests/lifecycle/controller.py", "tests/lifecycle/scenario.py",
    }):
        selected.add("tests/lifecycle/test_controller_journey.py")
    if "cascade/boss/epic_complete.py" in changed:
        selected.add("tests/boss/test_merge_targets.py")
    areas = set()
    for name in changed:
        parts = Path(name).parts
        if len(parts) >= 2 and parts[0] in {"cascade", "tests"}:
            areas.add(parts[1] if len(parts) > 2 else "")
    # The renderer journeys rebuild the whole product for each navigation
    # family. Run them for architecture changes and the full suite.
    architecture = any("architecture" in name or "c4_" in name for name in changed)
    if architecture:
        areas.add("war_room")
    if "war_room" in areas:
        selected.add("tests/war_room/test_ui_render.py")
    for area in areas:
        for pattern in ("test_*integration*.py", "test_*_journey.py", "test_*_e2e.py"):
            for test in (root / "tests" / area).glob(pattern):
                if test.name.startswith("test_architecture_") and not architecture:
                    continue
                selected.add(test.relative_to(root).as_posix())
    return sorted(selected)


def prepare_runner(scope: str, targets: list[str]) -> None:
    """Provision hosted PR runners only for the journeys selected."""
    if scope == "full" or any(t.startswith("tests/war_room/") for t in targets):
        subprocess.run(["node", "--version"], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "playwright==1.64.0"], check=True)
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"],
            check=True,
        )
    if scope == "full" or any(
        t.startswith(("tests/architecture/", "tests/workspace/test_c4_", "tests/war_room/test_architecture"))
        for t in targets
    ):
        from cascade.workspace import STRUCTURIZR_IMAGE

        subprocess.run(["docker", "pull", STRUCTURIZR_IMAGE], check=True)


def pytest_collection_modifyitems(items):
    """Hosted full runs distribute complete test modules across parallel jobs."""
    part = int(os.environ["CI_PART"])
    count = int(os.environ["CI_PARTS"])
    if not 1 <= part <= count:
        raise ValueError("invalid CI partition")
    modules = sorted({item.path for item in items})
    selected = set(modules[part - 1::count])
    items[:] = [item for item in items if item.path in selected]


def main(scope: str, base: str = "HEAD^1") -> int:
    hosted = scope == "github"
    if hosted:
        scope = review_scope(
            os.environ["GITHUB_EVENT_NAME"],
            os.environ.get("GITHUB_HEAD_REF", ""),
            os.environ.get("GITHUB_BASE_REF", ""),
        )
    if scope == "feature":
        targets = feature_tests(Path.cwd(), base)
    elif scope == "smoke":
        targets = ["tests/board/test_parse.py", "tests/test_completion_rollup_integration.py"]
    elif scope == "full":
        targets = []
    else:
        raise SystemExit("usage: python -m tests.ci [full|feature [base]|smoke|github]")
    print(f"Running {scope} checks", *targets, sep="\n", flush=True)
    if hosted:
        prepare_runner(scope, targets)
    plugin = ["-p", "tests.ci"] if hosted and scope == "full" and "CI_PARTS" in os.environ else []
    return subprocess.call([
        sys.executable, "-m", "pytest", *plugin, "-q", "-ra", "--tb=short", "--durations=25", "--", *targets,
    ])


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
