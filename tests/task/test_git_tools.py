"""swe_run_tests and swe_commit on task branch only (task_034)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from cascade.board.store import read_doc
from cascade.task.git_tools import register_task_git_tools, swe_commit, swe_run_tests
from cascade.task.guard import TaskToolDenied
from cascade.task.registry import clear_task_tools, task_tools
from cascade.task.worktree import clear_task_runs, create_task_worktree
from tests.support import add_doc, make_repo


@pytest.fixture(autouse=True)
def _git_tools_isolation() -> None:
    clear_task_runs()
    clear_task_tools()
    yield
    clear_task_runs()
    clear_task_tools()


def _initial_commit(root: Path) -> str:
    (root / "README.md").write_text("board\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return sha.stdout.strip()


@pytest.fixture
def board(tmp_path: Path):
    root = make_repo(tmp_path)
    _initial_commit(root)
    add_doc(
        root,
        id="epic_001",
        title="Epic",
        tier="epic",
        status="active",
    )
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    add_doc(
        root,
        id="task_034",
        title="Git tools task",
        tier="task",
        status="active",
        parent="feat_001",
    )
    run = create_task_worktree(
        "task_034",
        root=root,
        parent_rev=read_doc("task_034", root=root).meta.parent_rev,
        skills=[],
    )
    return {"root": root, "run": run}


def test_swe_run_tests_rejects_git_or_push_in_cmd(board) -> None:
    run = board["run"]
    root = board["root"]
    with pytest.raises(TaskToolDenied, match="forbidden"):
        swe_run_tests(
            task_id="task_034",
            task_run=run,
            root=root,
            cmd=["git", "status"],
        )
    with pytest.raises(TaskToolDenied, match="forbidden"):
        swe_run_tests(
            task_id="task_034",
            task_run=run,
            root=root,
            cmd=["python3", "-m", "pytest", "-q", "push"],
        )


def test_swe_commit_happy_path_on_task_branch(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    patch = wt / "cascade" / "patch.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("value = 1\n", encoding="utf-8")

    sha = swe_commit("task work", task_id="task_034", task_run=run, root=root)

    assert len(sha) == 40
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert head == sha
    branch = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert branch == "task/task_034"
    assert patch.read_text(encoding="utf-8") == "value = 1\n"
    message = subprocess.run(
        ["git", "log", "-1", "--format=%B"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "Cascade-Task: task_034" in message


def test_swe_commit_amends_existing_task_deliverable(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    patch = wt / "cascade" / "patch.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("value = 1\n", encoding="utf-8")
    first = swe_commit("task work", task_id="task_034", task_run=run, root=root)

    patch.write_text("value = 2\n", encoding="utf-8")
    amended = swe_commit("ignored retry message", task_id="task_034", task_run=run, root=root)

    assert amended != first
    count = subprocess.run(
        ["git", "rev-list", "--count", f"{run.base_sha}..HEAD"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert count == "1"
    assert patch.read_text(encoding="utf-8") == "value = 2\n"
    message = subprocess.run(
        ["git", "log", "-1", "--format=%B"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert message.count("Cascade-Task: task_034") == 1


def test_swe_commit_replaces_model_supplied_task_trailer(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    patch = wt / "cascade" / "patch.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("value = 1\n", encoding="utf-8")

    swe_commit(
        "task work\n\nCascade-Task: task_999",
        task_id="task_034",
        task_run=run,
        root=root,
    )

    message = subprocess.run(
        ["git", "log", "-1", "--format=%B"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "Cascade-Task: task_999" not in message
    assert message.count("Cascade-Task: task_034") == 1


def test_swe_commit_preserves_preexisting_multi_commit_task_history(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    for index in (1, 2):
        path = wt / f"manual_{index}.py"
        path.write_text(f"VALUE = {index}\n", encoding="utf-8")
        subprocess.run(["git", "add", path.name], cwd=wt, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", f"manual {index}"],
            cwd=wt,
            check=True,
            capture_output=True,
        )
    (wt / "retry.py").write_text("VALUE = 3\n", encoding="utf-8")

    swe_commit("retry", task_id="task_034", task_run=run, root=root)
    assert subprocess.run(["git", "rev-list", "--count", f"{run.base_sha}..HEAD"], cwd=wt, capture_output=True, text=True, check=True).stdout.strip() == "3"


def test_swe_commit_ignores_prior_task_lifecycle_commits(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    note = wt / "docs" / "tasks" / "2_active" / "task_034_notes.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    for index in range(4):
        note.write_text(f"attempt {index}\n", encoding="utf-8")
        subprocess.run(["git", "add", str(note)], cwd=wt, check=True)
        subprocess.run(["git", "commit", "-m", "docs: task lifecycle"], cwd=wt, check=True)
    patch = wt / "cascade" / "patch.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("value = 1\n", encoding="utf-8")

    sha = swe_commit("task work", task_id="task_034", task_run=run, root=root)

    assert sha == subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=wt, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert patch.read_text(encoding="utf-8") == "value = 1\n"
    assert subprocess.run(
        ["git", "rev-list", "--count", f"{run.base_sha}..HEAD"],
        cwd=wt, check=True, capture_output=True, text=True,
    ).stdout.strip() == "5"


def test_swe_commit_does_not_amend_lifecycle_commit_after_deliverable(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    patch = wt / "cascade" / "patch.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("value = 1\n", encoding="utf-8")
    swe_commit("task work", task_id="task_034", task_run=run, root=root)
    note = wt / "docs" / "tasks" / "2_active" / "task_034_notes.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("attempt 2\n", encoding="utf-8")
    subprocess.run(["git", "add", str(note)], cwd=wt, check=True)
    subprocess.run(["git", "commit", "-m", "docs: task lifecycle"], cwd=wt, check=True)
    patch.write_text("value = 2\n", encoding="utf-8")

    swe_commit("retry", task_id="task_034", task_run=run, root=root)

    assert patch.read_text(encoding="utf-8") == "value = 2\n"
    assert subprocess.run(
        ["git", "status", "--porcelain"], cwd=wt, check=True, capture_output=True, text=True
    ).stdout.strip() == ""


def test_swe_commit_refused_wrong_branch(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    subprocess.run(["git", "checkout", "-b", "wrong-branch"], cwd=wt, check=True, capture_output=True)
    (wt / "note.txt").write_text("x\n", encoding="utf-8")

    with pytest.raises(TaskToolDenied, match="commit refused"):
        swe_commit("nope", task_id="task_034", task_run=run, root=root)


def test_swe_commit_refused_epic_path(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    epic = read_doc("epic_001", root=root)
    rel = epic.meta.path.relative_to(root)
    target = wt / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# hacked\n", encoding="utf-8")

    with pytest.raises(TaskToolDenied, match="commit refused"):
        swe_commit("bad epic", task_id="task_034", task_run=run, root=root)


def test_swe_commit_refused_feature_path(board) -> None:
    root = board["root"]
    run = board["run"]
    wt = run.worktree
    feature = read_doc("feat_001", root=root)
    rel = feature.meta.path.relative_to(root)
    target = wt / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# hacked\n", encoding="utf-8")

    with pytest.raises(TaskToolDenied, match="commit refused"):
        swe_commit("bad feature", task_id="task_034", task_run=run, root=root)


def test_swe_run_tests_uses_worktree_cwd(board, monkeypatch: pytest.MonkeyPatch) -> None:
    import cascade.task.git_tools as git_tools_mod

    run = board["run"]
    wt = run.worktree.resolve()
    seen: list[Path | None] = []
    real_run = subprocess.run

    def capture_run(
        args: list[str] | tuple[str, ...],
        *a: object,
        **kw: object,
    ) -> subprocess.CompletedProcess[str]:
        seen.append(kw.get("cwd"))  # type: ignore[arg-type]
        return real_run(args, *a, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(git_tools_mod.subprocess, "run", capture_run)

    (wt / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    result = swe_run_tests(
        task_id="task_034",
        task_run=run,
        root=board["root"],
        cmd=["python3", "-m", "pytest", "-q", "test_ok.py"],
    )

    assert seen and all(cwd == wt for cwd in seen)
    assert result["exit_code"] == 0
    assert "passed" in str(result["output"])
    assert result["delivery_ready"] is False
    assert result["reason"] == "final_validation_required"
    assert "Commit" in result["next_step"]
    assert "final_validation" not in result


def test_no_git_push(monkeypatch: pytest.MonkeyPatch, board) -> None:
    import cascade.task.git_tools as git_tools_mod

    pushes: list[list[str]] = []
    real_run = subprocess.run

    def guarded_run(
        args: list[str] | tuple[str, ...],
        *a: object,
        **kw: object,
    ) -> subprocess.CompletedProcess[str]:
        if args and args[0] == "git" and "push" in args:
            pushes.append(list(args))
        return real_run(args, *a, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(git_tools_mod.subprocess, "run", guarded_run)

    wt = board["run"].worktree
    patch = wt / "cascade" / "demo.py"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("x = 1\n", encoding="utf-8")
    swe_commit("local only", task_id="task_034", task_run=board["run"], root=board["root"])
    (wt / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    swe_run_tests(
        task_id="task_034",
        task_run=board["run"],
        root=board["root"],
        cmd=["python3", "-m", "pytest", "-q", "test_ok.py"],
    )

    assert pushes == []


def test_register_task_git_tools_idempotent() -> None:
    register_task_git_tools()
    names = task_tools()
    assert "swe_run_tests" in names
    assert "swe_commit" in names
    register_task_git_tools()
    assert len([n for n in task_tools() if n.startswith("swe_")]) == 2


def test_commit_then_validate_produces_exact_head_evidence(board) -> None:
    root, run = board["root"], board["run"]
    (run.worktree / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    subprocess.run(["git", "branch", "feat/feat_001", run.base_sha], cwd=root, check=True)
    sha = swe_commit("implement", task_id="task_034", task_run=run, root=root)
    result = swe_run_tests(
        task_id="task_034", task_run=run, root=root,
        cmd=["python3", "-m", "pytest", "-q", "test_ok.py"],
    )
    assert result["exit_code"] == 0
    assert result["final_validation"]["deliverable_sha"] == sha
    assert "next_step" not in result


def test_deliverable_history_uses_one_walk_and_preserves_path_boundaries(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cascade.task import git_tools

    root = make_repo(tmp_path)
    base = _initial_commit(root)
    expected = []
    for name in ("docs/tasks/example.md", None, "work\nfile", "docs/_queue/message", "product.py"):
        if name:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("test")
            subprocess.run(["git", "add", "-f", name], cwd=root, check=True)
        subprocess.run(["git", "commit", "-qm", "change", "--allow-empty"], cwd=root, check=True)
        if name and not name.startswith("docs/"):
            expected.append(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip())

    original = git_tools._git
    calls = []

    def measured(repo, *args, **kwargs):
        calls.append(args)
        return original(repo, *args, **kwargs)

    monkeypatch.setattr(git_tools, "_git", measured)
    run = SimpleNamespace(worktree=root, base_sha=base)
    assert git_tools._deliverable_commits(run) == expected
    assert len(calls) == 1


def test_default_validation_tracks_task_changes_and_excludes_parent_tests(board):
    root, run = board["root"], board["run"]
    wt = run.worktree

    def git(*args):
        subprocess.run(["git", *args], cwd=wt, check=True, capture_output=True)

    # Set up a Feature with one relevant test and an unrelated failing file.
    (wt / "tests").mkdir()
    (wt / "tests/test_value.py").write_text("from value import VALUE\ndef test_value(): assert VALUE == 1\n")
    (wt / "tests/test_other.py").write_text("def test_other(): assert False\n")
    (wt / "tests/ui").mkdir()
    (wt / "tests/ui/test_viewer.py").write_text(
        "from pathlib import Path\ndef test_style(): assert Path('app/ui/static/viewer.css').is_file()\n"
    )
    (wt / ".gitignore").write_text("__pycache__/\n")
    git("add", ".")
    git("commit", "-m", "Feature base")
    git("branch", "feat/feat_001")
    run.base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=wt, text=True).strip()
    (wt / "value.py").write_text("VALUE = 1\n")
    (wt / "test_extra.py").write_text("def test_extra(): pass\n")
    (wt / "app/ui/static").mkdir(parents=True)
    (wt / "app/ui/static/viewer.css").write_text("body { color: blue }\n")
    (wt / "app/ui/static/viewer.js").write_text("void 0;\n")
    head = swe_commit("Implement value", task_id=run.task_id, task_run=run, root=root)

    result = swe_run_tests(task_id=run.task_id, task_run=run, root=root)
    assert result["exit_code"] == 0, result
    assert set(result["selected_tests"]) == {"test_extra.py", "tests/test_value.py", "tests/ui/test_viewer.py"}
    assert result["final_validation"]["deliverable_sha"] == head


def test_default_validation_handles_new_files_and_asks_swe_for_unmapped_work(board):
    root, run = board["root"], board["run"]
    wt = run.worktree
    (wt / "README.md").write_text("Document a workflow\n")
    with pytest.raises(TaskToolDenied, match="Choose relevant tests"):
        swe_run_tests(task_id=run.task_id, task_run=run, root=root)

    (wt / "test_new.py").write_text("def test_new(): assert False\n")
    result = swe_run_tests(task_id=run.task_id, task_run=run, root=root)
    assert result["exit_code"] == 1
    assert result["selected_tests"] == ["test_new.py"]
    assert "final_validation" not in result

    (root / "cascade.toml").write_text('[validation]\ncommand = ["python3", "-c", "print(42)"]\n')
    result = swe_run_tests(task_id=run.task_id, task_run=run, root=root)
    assert result["exit_code"] == 0 and "42" in result["output"]
    assert "selected_tests" not in result
