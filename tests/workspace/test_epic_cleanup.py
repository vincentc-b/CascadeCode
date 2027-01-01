"""Closing an Epic releases only its own idle local branch names."""

from __future__ import annotations

import subprocess

import pytest

from cascade.board.errors import GitError
from cascade.workspace import epic_cleanup
from tests.support import add_doc, commit_board, make_repo


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


@pytest.fixture
def closed(tmp_path):
    root = make_repo(tmp_path)
    for key, tier, parent in [
        ("epic_001", "epic", None), ("feat_007", "feature", "epic_001"),
        ("task_090", "task", "feat_007"), ("epic_002", "epic", None),
    ]:
        add_doc(root, id=key, title=key, tier=tier, parent=parent, status="completed")
    add_doc(root, id="task_091", title="Open", tier="task", parent="feat_007", status="active")
    commit_board(root)
    return root


def test_closed_scope_keeps_unrelated_names_and_recovers_rewritten_tips(closed):
    retire = {
        "epic/epic_001", "feat/feat_007", "task/task_090", "cascade/brief/epic_001",
        "cascade/brief-edit/epic_001-123456ab", "cascade/epic-close/epic_001",
    }
    keep = {"epic/epic_002", "epic/epic_001-local", "task/task_091", "fix/epic_001",
            "cascade/brief-edit/epic_001-custom"}
    for branch in retire | keep:
        git(closed, "branch", branch)
    git(closed, "switch", "-q", "task/task_090")
    git(closed, "commit", "--allow-empty", "-m", "original Task history")
    tip = git(closed, "rev-parse", "HEAD")
    git(closed, "switch", "-q", "main")
    git(closed, "update-ref", "refs/remotes/origin/task/task_090", tip)

    git(closed, "config", "branch.task/task_090.remote", "origin")
    git(closed, "config", "branch.task/task_090.merge", "refs/heads/task/task_090")
    git(closed, "config", "branch.feat/feat_007.description", "operator note")
    assert set(epic_cleanup.retire_epic_branches(closed, {"epic_001"})) == retire
    assert set(git(closed, "branch", "--format=%(refname:short)").splitlines()) == keep | {"main"}
    assert git(closed, "rev-parse", f"refs/cascade/closed/task/task_090/{tip}") == tip
    assert git(closed, "rev-parse", "refs/remotes/origin/task/task_090") == tip
    assert "branch.task/task_090." not in git(closed, "config", "--local", "--name-only", "--list")
    assert git(closed, "config", "branch.feat/feat_007.description") == "operator note"
    assert epic_cleanup.retire_epic_branches(closed, {"epic_001"}) == []


def test_checked_out_and_registered_branches_survive(closed, tmp_path):
    from cascade.workspace.integration_worktree import create_integration_worktree

    create_integration_worktree("epic", "epic_001", branch="epic/epic_001",
                                base_ref="main", trunk=closed)
    checkout = tmp_path / "operator"
    git(closed, "worktree", "add", "-q", "-b", "task/task_090", str(checkout))
    (checkout / "notes").write_text("keep")
    assert epic_cleanup.retire_epic_branches(closed, {"epic_001"}) == []
    assert (checkout / "notes").read_text() == "keep"


def test_ref_change_aborts_transaction(closed, monkeypatch):
    git(closed, "branch", "task/task_090")
    git(closed, "branch", "epic/epic_001")
    git(closed, "commit", "--allow-empty", "-m", "newer work")
    original = epic_cleanup._git

    def advance(repo, command, *args, **kwargs):
        if command == "update-ref":
            git(repo, "branch", "-f", "task/task_090", "HEAD")
        return original(repo, command, *args, **kwargs)

    monkeypatch.setattr(epic_cleanup, "_git", advance)
    with pytest.raises(GitError):
        epic_cleanup.retire_epic_branches(closed, {"epic_001"})
    assert git(closed, "rev-parse", "task/task_090") == git(closed, "rev-parse", "HEAD")
    assert git(closed, "rev-parse", "epic/epic_001") == git(closed, "rev-parse", "HEAD^")
    assert not git(closed, "for-each-ref", "refs/cascade/closed")


def test_replay_retires_normalized_task_only_after_lease_and_edits_clear(closed, monkeypatch):
    from cascade.workspace.integration_worktree import create_integration_worktree, load_registry

    entry = create_integration_worktree(
        "task", "task_090", branch="task/task_090", base_ref="main", trunk=closed,
    )
    git(entry.path, "commit", "--allow-empty", "-m", "original before normalization")
    original = git(entry.path, "rev-parse", "HEAD")
    with monkeypatch.context() as live:
        live.setattr("cascade.task.execution.execution_lease_is_live", lambda *a, **kw: True)
        assert epic_cleanup.retire_epic_branches(closed, {"epic_001"}) == []
    notes = entry.path / "notes"
    notes.write_text("uncommitted")
    assert epic_cleanup.retire_epic_branches(closed, {"epic_001"}) == []
    assert notes.read_text() == "uncommitted"
    notes.unlink()
    assert epic_cleanup.retire_epic_branches(closed, {"epic_001"}) == ["task/task_090"]
    assert not entry.path.exists() and not load_registry(closed)
    assert git(closed, "rev-parse", f"refs/cascade/closed/task/task_090/{original}") == original
