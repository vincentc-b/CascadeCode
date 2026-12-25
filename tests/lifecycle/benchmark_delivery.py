"""Paired local Git benchmark. Run with python -m tests.lifecycle.benchmark_delivery."""

from __future__ import annotations

from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

from cascade.task import git_tools


def _baseline(run):
    """Reference walk from d05aa3ae2, kept here to alternate on the same repository."""
    git = git_tools._git
    commits = git(run.worktree, "rev-list", "--reverse", f"{run.base_sha}..HEAD")
    selected = []
    for sha in commits.stdout.splitlines():
        names = git(run.worktree, "diff-tree", "--no-commit-id", "--name-only", "-r", sha)
        if any(git_tools.is_deliverable_path(name) for name in names.stdout.splitlines()):
            selected.append(sha)
    return selected


def measure(root: Path, samples: int = 20) -> None:
    def git(*args):
        return git_tools._git(root, *args).stdout.strip()

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Delivery benchmark")
    git("config", "user.email", "benchmark@example.invalid")
    git("commit", "--allow-empty", "-qm", "base")
    run = SimpleNamespace(worktree=root, base_sha=git("rev-parse", "HEAD"))
    expected = []
    for n in range(1, 21):
        name = "product.py" if n % 2 else "docs/tasks/checkpoint.md"
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"value = {n}\n")
        git("add", name)
        git("commit", "-qm", name)
        if n % 2:
            expected.append(git("rev-parse", "HEAD"))
        if n not in (1, 5, 10, 20):
            continue
        methods = (_baseline, git_tools._deliverable_commits)
        durations = {method: [] for method in methods}
        counts = {}
        for method in methods:
            with patch.object(git_tools, "_git", wraps=git_tools._git) as calls:
                assert method(run) == expected
                counts[method] = calls.call_count
        for trial in range(samples):
            for method in methods[::1 if trial % 2 else -1]:
                start = perf_counter()
                result = method(run)
                durations[method].append(1000 * (perf_counter() - start))
                assert result == expected
        for method, times in durations.items():
            p95 = sorted(times)[ceil(0.95 * samples) - 1]
            print(n, method.__name__, counts[method], f"{median(times):.2f}", f"{p95:.2f}")


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        print("commits method subprocesses median_ms p95_ms")
        measure(Path(scratch))
