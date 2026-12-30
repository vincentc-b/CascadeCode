"""Verified, disposable closeout workspaces."""

from __future__ import annotations

import subprocess
import shutil
from pathlib import Path

import pytest

from cascade.board.errors import GitError
from cascade.board.context import set_project_context
from cascade.board.store import move_doc
from cascade.workspace.branch_synchronization import synchronize_operator_trunk
from cascade.workspace.closeout import create_verified_trunk_workspace
from cascade.workspace.types import ProjectContext
from tests.support import add_doc, commit_board, make_repo


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _initial_commit(root: Path) -> None:
    (root / "README.md").write_text("trunk\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-m", "initial")


def _remote_operator(tmp_path: Path) -> Path:
    root = make_repo(tmp_path / "operator")
    _initial_commit(root)
    (root / ".gitignore").write_text(".cascade/\n")
    _git(root, "add", ".gitignore")
    _git(root, "commit", "-m", "ignore runtime state")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", "main")
    return root


def _advance_remote(root: Path, tmp_path: Path, name: str = "remote-change") -> str:
    writer = tmp_path / name
    _git(
        tmp_path,
        "clone",
        "--branch",
        "main",
        _git(root, "remote", "get-url", "origin"),
        str(writer),
    )
    _git(writer, "config", "user.name", "Test")
    _git(writer, "config", "user.email", "test@example.com")
    (writer / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
    _git(writer, "add", f"{name}.txt")
    _git(writer, "commit", "-m", name)
    _git(writer, "push", "origin", "main")
    return _git(writer, "rev-parse", "HEAD")


def test_verified_closeout_workspace_is_detached_and_cleanup_preserves_operator(
    tmp_path: Path,
) -> None:
    root = _remote_operator(tmp_path)
    (root / "README.md").write_text("operator edit\n", encoding="utf-8")
    (root / "staged.txt").write_text("staged\n", encoding="utf-8")
    _git(root, "add", "staged.txt")
    (root / "untracked.txt").write_text("untracked\n", encoding="utf-8")
    before = {
        "head": _git(root, "rev-parse", "HEAD"),
        "branch": _git(root, "branch", "--show-current"),
        "index": _git(root, "ls-files", "-s"),
        "status": _git(root, "status", "--porcelain"),
        "readme": (root / "README.md").read_bytes(),
    }

    workspace = create_verified_trunk_workspace(root)
    assert workspace.revision == _git(root, "rev-parse", "origin/main")
    assert _git(workspace.path, "rev-parse", "HEAD") == workspace.revision
    assert _git(workspace.path, "branch", "--show-current") == ""
    assert (workspace.path / "README.md").read_text(encoding="utf-8") == "trunk\n"

    # A failed closeout may leave generated files behind; forced cleanup is
    # confined to the disposable worktree and remains safe to repeat.
    (workspace.path / "failed-closeout.txt").write_text("discard\n", encoding="utf-8")
    workspace.cleanup()
    workspace.cleanup()

    assert not workspace.path.exists()
    assert str(workspace.path) not in _git(root, "worktree", "list", "--porcelain")
    assert _git(root, "rev-parse", "HEAD") == before["head"]
    assert _git(root, "branch", "--show-current") == before["branch"]
    assert _git(root, "ls-files", "-s") == before["index"]
    assert _git(root, "status", "--porcelain") == before["status"]
    assert (root / "README.md").read_bytes() == before["readme"]


def test_closeout_refuses_duplicate_remote_board_without_leaking_worktree(
    tmp_path: Path,
) -> None:
    root = _remote_operator(tmp_path)
    original = add_doc(
        root, id="epic_001", title="Epic", tier="epic", status="completed"
    )
    duplicate = root / "docs/epics/1_backlog/epic_001_duplicate.md"
    duplicate.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(original.meta.path, duplicate)
    commit_board(root, message="duplicate remote board")
    _git(root, "push", "origin", "main")
    before = _git(root, "worktree", "list", "--porcelain")

    with pytest.raises(GitError, match="closeout history admission refused"):
        create_verified_trunk_workspace(root)

    assert _git(root, "worktree", "list", "--porcelain") == before


def test_closeout_history_proof_rejects_reopened_terminal_target(
    tmp_path: Path,
) -> None:
    root = _remote_operator(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    commit_board(root, message="accepted terminal board")
    _git(root, "push", "origin", "main")
    accepted = _git(root, "rev-parse", "HEAD")
    move_doc("epic_001", "active", root=root)
    commit_board(root, message="reopen terminal board")
    _git(root, "push", "origin", "main")

    with create_verified_trunk_workspace(root) as workspace:
        with pytest.raises(GitError, match="terminal status reopened"):
            workspace.verify_history(accepted_revision=accepted)


def test_operator_trunk_sync_fast_forwards_exact_proven_target_idempotently(
    tmp_path: Path,
) -> None:
    root = _remote_operator(tmp_path)
    local = _git(root, "rev-parse", "HEAD")
    remote = _advance_remote(root, tmp_path)

    result = synchronize_operator_trunk(root=root)

    assert result.ok
    assert result.local_sha == remote != local
    assert result.remote_sha == remote
    assert result.sync_result == "fast_forwarded"
    assert result.board_fingerprint
    assert _git(root, "rev-parse", "HEAD") == remote
    repeated = synchronize_operator_trunk(root=root)
    assert repeated.ok and repeated.sync_result == "current"
    assert repeated.local_sha == repeated.remote_sha == remote


@pytest.mark.parametrize("state", ["dirty", "wrong_branch", "diverged"])
def test_operator_trunk_sync_refusal_preserves_checkout_and_worktrees(
    tmp_path: Path, state: str
) -> None:
    root = _remote_operator(tmp_path)
    _advance_remote(root, tmp_path)
    if state == "dirty":
        (root / "operator.txt").write_text("preserve\n", encoding="utf-8")
        expected_reason = "dirty_checkout"
    elif state == "wrong_branch":
        _git(root, "switch", "-c", "operator-topic")
        expected_reason = "wrong_branch"
    else:
        (root / "local.txt").write_text("local\n", encoding="utf-8")
        _git(root, "add", "local.txt")
        _git(root, "commit", "-m", "local divergence")
        expected_reason = "diverged"
    before = {
        "head": _git(root, "rev-parse", "HEAD"),
        "branch": _git(root, "branch", "--show-current"),
        "index": _git(root, "ls-files", "-s"),
        "status": _git(root, "status", "--porcelain"),
        "worktrees": _git(root, "worktree", "list", "--porcelain"),
        "files": sorted(
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file() and ".git" not in path.parts
        ),
    }

    result = synchronize_operator_trunk(root=root)

    assert not result.ok and result.reason == expected_reason
    assert result.local_sha == before["head"]
    assert result.remote_sha
    assert result.owner == "operator" and result.prerequisite
    assert _git(root, "rev-parse", "HEAD") == before["head"]
    assert _git(root, "branch", "--show-current") == before["branch"]
    assert _git(root, "ls-files", "-s") == before["index"]
    assert _git(root, "status", "--porcelain") == before["status"]
    assert _git(root, "worktree", "list", "--porcelain") == before["worktrees"]
    assert sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.parts
    ) == before["files"]


def test_operator_trunk_sync_refetches_target_before_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.workspace.closeout import VerifiedTrunkWorkspace

    root = _remote_operator(tmp_path)
    first_remote = _advance_remote(root, tmp_path, "first")
    original = VerifiedTrunkWorkspace.verify_history
    calls = 0

    def move_after_admission(self, **kwargs):
        nonlocal calls
        calls += 1
        proof = original(self, **kwargs)
        if calls == 2:
            _advance_remote(root, tmp_path, "moved")
        return proof

    monkeypatch.setattr(VerifiedTrunkWorkspace, "verify_history", move_after_admission)
    local = _git(root, "rev-parse", "HEAD")

    result = synchronize_operator_trunk(root=root)

    assert not result.ok and result.reason == "target_changed"
    assert result.remote_sha != first_remote
    assert result.remote_sha == _git(root, "rev-parse", "origin/main")
    assert _git(root, "rev-parse", "HEAD") == local


def test_operator_trunk_sync_recovers_when_completion_observation_is_interrupted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.workspace import branch_synchronization

    root = _remote_operator(tmp_path)
    remote = _advance_remote(root, tmp_path, "interrupted")
    original = branch_synchronization._run

    def lose_completion(args, cwd, *, check=True):
        result = original(args, cwd, check=check)
        if args[:2] == ["merge", "--ff-only"]:
            return subprocess.CompletedProcess(args, 1, result.stdout, "interrupted")
        return result

    monkeypatch.setattr(branch_synchronization, "_run", lose_completion)

    result = synchronize_operator_trunk(root=root)

    assert result.ok and result.sync_result == "fast_forwarded"
    assert _git(root, "rev-parse", "HEAD") == remote
    monkeypatch.setattr(branch_synchronization, "_run", original)
    repeated = synchronize_operator_trunk(root=root)
    assert repeated.ok and repeated.sync_result == "current"


def test_operator_trunk_sync_uses_split_tracking_board_owner(tmp_path: Path) -> None:
    target = _remote_operator(tmp_path / "product")
    tracking = make_repo(tmp_path / "tracking")
    add_doc(tracking, id="epic_001", title="Epic", tier="epic", status="completed")
    set_project_context(ProjectContext.split(target, tracking))
    try:
        remote = _advance_remote(target, tmp_path, "split-target")
        result = synchronize_operator_trunk(root=target)
    finally:
        set_project_context(None)

    assert result.ok and result.remote_sha == remote
    assert result.board_fingerprint


def test_trunk_inspection_material_paths_and_restart(tmp_path: Path) -> None:
    from cascade.workspace.branch_synchronization import inspect_operator_trunk

    root = _remote_operator(tmp_path)
    remote = _advance_remote(root, tmp_path)
    clean = inspect_operator_trunk(root=root)
    assert clean.ok and clean.ahead == 0 and clean.behind == 1
    assert clean.remote_sha == remote
    assert inspect_operator_trunk(root=root).generation == clean.generation
    (root / "README.md").write_text("staged\n")
    _git(root, "add", "README.md")
    (root / "README.md").write_text("unstaged\n")
    for i in range(25):
        (root / f"untracked-{i:02}.txt").write_text("preserve")
    index = (root / ".git/index").read_bytes()
    dirty = inspect_operator_trunk(root=root, accepted_sha=remote)
    assert not dirty.ok and dirty.reason == "dirty_checkout"
    assert dirty.ownership == "unknown" and dirty.owner == "operator"
    assert dirty.accepted_sha == remote
    assert dirty.omitted_paths == 6 and len(dirty.paths) == 20
    assert ("MM", "README.md") in dirty.paths
    assert inspect_operator_trunk(root=root, accepted_sha=remote).generation == dirty.generation
    (root / "README.md").write_text("different unstaged\n")
    assert inspect_operator_trunk(root=root, accepted_sha=remote).generation != dirty.generation
    assert (root / ".git/index").read_bytes() == index
    assert not synchronize_operator_trunk(root=root).ok
    assert (root / "README.md").read_text() == "different unstaged\n"


def test_epic_review_does_not_fall_back_to_local_main_when_remote_is_missing(tmp_path, monkeypatch):
    from cascade.review import ensure_epic_review, epic_review_snapshot
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = _remote_operator(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    commit_board(root)
    _git(root, "push", "origin", "main")
    entry = create_integration_worktree("epic", "epic_001", branch="epic/epic_001",
                                        base_ref="main", trunk=root)
    before = _git(entry.path, "rev-parse", "HEAD")
    _git(root, "remote", "set-url", "origin", str(tmp_path / "unavailable.git"))
    monkeypatch.setattr("cascade.review.review_enabled", lambda _: True)
    monkeypatch.setattr("cascade.review.push_branch", lambda *a, **kw: pytest.fail("cannot publish"))
    with pytest.raises(GitError, match="unavailable"):
        ensure_epic_review("epic_001", root=root)
    assert _git(entry.path, "rev-parse", "HEAD") == before
    assert not _git(entry.path, "status", "--porcelain")
    assert epic_review_snapshot("epic_001", root=root) is None


def test_epic_review_uses_configured_remote_with_diverged_dirty_operator(tmp_path: Path, monkeypatch) -> None:
    from cascade.review import ensure_epic_review
    from cascade.tracking import MergeRequest
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = _remote_operator(tmp_path)
    (root / "cascade.toml").write_text('[automation]\nenabled = true\nremote = "product"\n')
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    commit_board(root)
    _git(root, "push", "origin", "main")
    entry = create_integration_worktree("epic", "epic_001", branch="epic/epic_001",
                                        base_ref="main", trunk=root)
    remote = _advance_remote(root, tmp_path)
    _git(root, "remote", "rename", "origin", "product")
    (root / "README.md").write_text("private commit")
    _git(root, "commit", "-am", "private")
    local = _git(root, "rev-parse", "HEAD")
    (root / "README.md").write_text("staged")
    _git(root, "add", "README.md")
    (root / "README.md").write_text("working")
    (root / "notes").write_text("untracked")
    index = (root / ".git/index").read_bytes()
    opened = []

    def create(path, **kwargs):
        assert path == entry.path and kwargs["remote"] == "product"
        assert kwargs["target_branch"] == "main" and kwargs["source_branch"] == entry.branch
        opened.append(MergeRequest("https://github.example/pull/1", "1", "github", entry.branch, "main", False))
        return opened[0]

    monkeypatch.setattr("cascade.review.forge_ready", lambda _, name: name == "product")
    monkeypatch.setattr("cascade.review.find_merge_request", lambda *a, **kw: opened[0] if opened else None)
    monkeypatch.setattr("cascade.review.create_merge_request", create)
    for _ in range(2):
        assert ensure_epic_review("epic_001", root=root) == opened[0]
    assert len(opened) == 1
    assert _git(root, "rev-parse", "HEAD") == local
    assert (root / ".git/index").read_bytes() == index
    assert (root / "README.md").read_text() == "working" and (root / "notes").read_text() == "untracked"
    assert _git(root, "ls-remote", "product", "refs/heads/main").split()[0] == remote
    published = _git(root, "ls-remote", "product", f"refs/heads/{entry.branch}").split()[0]
    assert published == _git(entry.path, "rev-parse", "HEAD")
    assert _git(root, "show", f"{published}:README.md") == "trunk"


def test_trunk_inspection_conflict_and_clean_local_commit(tmp_path: Path) -> None:
    from cascade.workspace.branch_synchronization import inspect_operator_trunk

    root = _remote_operator(tmp_path)
    (root / "README.md").write_text("local\n")
    _git(root, "commit", "-am", "docs: system-looking commit")
    local = _git(root, "rev-parse", "HEAD")
    result = inspect_operator_trunk(root=root)
    assert result.reason == "diverged" and result.ahead == 1
    assert result.ownership == "unknown"
    _git(root, "switch", "-c", "conflict-base", "origin/main")
    (root / "README.md").write_text("different\n")
    _git(root, "commit", "-am", "other work")
    _git(root, "switch", "main")
    merge = subprocess.run(["git", "merge", "conflict-base"], cwd=root, capture_output=True)
    assert merge.returncode
    result = inspect_operator_trunk(root=root)
    assert result.reason == "conflict" and "MERGE_HEAD" in result.operations
    assert not synchronize_operator_trunk(root=root).ok
    assert _git(root, "rev-parse", "HEAD") == local
    assert _git(root, "ls-files", "-u")


def test_operator_trunk_sync_refuses_local_edit_during_board_proof(tmp_path: Path, monkeypatch) -> None:
    from cascade.workspace.closeout import VerifiedTrunkWorkspace

    root = _remote_operator(tmp_path)
    _advance_remote(root, tmp_path)
    local = _git(root, "rev-parse", "HEAD")
    original = VerifiedTrunkWorkspace.verify_history

    def change_checkout(self, **kwargs):
        result = original(self, **kwargs)
        (root / "README.md").write_text("concurrent operator")
        return result

    monkeypatch.setattr(VerifiedTrunkWorkspace, "verify_history", change_checkout)
    result = synchronize_operator_trunk(root=root)
    assert not result.ok and result.reason == "dirty_checkout"
    assert _git(root, "rev-parse", "HEAD") == local
    assert (root / "README.md").read_text() == "concurrent operator"


def test_accepted_remote_delivery_waits_for_local_reconciliation(tmp_path: Path, monkeypatch) -> None:
    from cascade.boss.epic_complete import _merged_epic_review_landed
    from cascade.review import (
        ensure_epic_review, epic_review_snapshot, refresh_epic_review_snapshot,
    )
    from cascade.tracking import MergeRequest
    from cascade.workspace.integration_worktree import create_integration_worktree
    from tests.test_epic_review_state import _green_post_merge_ci

    root = _remote_operator(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    commit_board(root)
    _git(root, "push", "origin", "main")
    base = _git(root, "rev-parse", "HEAD")
    entry = create_integration_worktree("epic", "epic_001", branch="epic/epic_001",
                                        base_ref=base, trunk=root)
    review = MergeRequest("https://github.com/acme/project/pull/1", "1", "github",
                          "epic/epic_001", "main", False)
    monkeypatch.setattr("cascade.review.review_enabled", lambda _: True)
    monkeypatch.setattr("cascade.review.find_merge_request", lambda *_a, **_k: None)
    monkeypatch.setattr("cascade.review.create_merge_request", lambda *_a, **_k: review)
    monkeypatch.setattr("cascade.review.detect_forge", lambda _: "github")
    assert ensure_epic_review("epic_001", root=root) == review
    assert _git(root, "rev-parse", "HEAD") == base
    source = _git(entry.path, "rev-parse", "HEAD")
    writer = tmp_path / "reviewer"
    _git(tmp_path, "clone", "--branch", "main", _git(root, "remote", "get-url", "origin"), str(writer))
    _git(writer, "config", "user.name", "Reviewer")
    _git(writer, "config", "user.email", "reviewer@example.com")
    _git(writer, "merge", "--no-ff", "--no-edit", "origin/epic/epic_001")
    merged = _git(writer, "rev-parse", "HEAD")
    _git(writer, "push", "origin", "main")
    live = dict(state="merged", url=review.url, source_branch=review.source_branch,
                target_branch=review.target_branch, source_revision=source,
                merge_sha=merged, accepted_merge_identity=dict(
                    available=True, merge_sha=merged, review_url=review.url,
                    source_branch=review.source_branch, target_branch=review.target_branch,
                    source_revision=source, observed_target_head=merged),
                post_merge_ci=_green_post_merge_ci(merged, merged))
    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *_: live)
    (root / "README.md").write_text("operator bytes")
    observed = refresh_epic_review_snapshot("epic_001", root=root)
    assert observed and observed.accepted_merge_sha == merged
    assert _merged_epic_review_landed("epic_001", review, root) is None
    blocked = epic_review_snapshot("epic_001", root=root)
    assert blocked and blocked.accepted_merge_sha == merged and not blocked.verified_closure
    assert blocked.sync_receipt["inspection"]["reason"] == "dirty_checkout"
    assert _git(root, "rev-parse", "HEAD") == base
    assert (root / "README.md").read_text() == "operator bytes"
    # Preserve the edit explicitly before resuming the same review.
    (root / "README.md").rename(tmp_path / "preserved-readme")
    _git(root, "restore", "README.md")
    refreshed = refresh_epic_review_snapshot("epic_001", root=root)
    assert refreshed and refreshed.generation == blocked.generation
    accepted = _merged_epic_review_landed("epic_001", review, root)
    assert accepted and accepted.meta.status == "completed"
    final = epic_review_snapshot("epic_001", root=root)
    assert final and final.verified_closure
    assert final.sync_receipt["local_sha"] == final.sync_receipt["remote_sha"] == merged
    assert (tmp_path / "preserved-readme").read_text() == "operator bytes"

    # A concurrent checkout edit during retirement cannot release a terminal
    # snapshot or event, even after the accepted delivery was verified.
    import cascade.boss.epic_complete as boss
    from cascade.watchdog.events import read_events

    retire = boss._retire_epic_worktree

    def edit_during_retirement(*args):
        assert retire(*args) is None
        (root / "README.md").write_text("concurrent operator work")
        return None

    with monkeypatch.context() as race:
        race.setattr("cascade.tracking.detect_forge", lambda _: "github")
        race.setattr(boss, "_retire_epic_worktree", edit_during_retirement)
        result = boss._finish_epic_retirement("epic_001", root, final)
    assert not result.ok and result.blocker.code == "trunk_finalization_dirty_checkout"
    assert not entry.path.exists()
    blocked = epic_review_snapshot("epic_001", root=root)
    assert blocked.accepted_merge_sha == merged and not blocked.verified_closure
    assert (root / "README.md").read_text() == "concurrent operator work"
    assert _git(root, "rev-parse", "HEAD") == merged
    assert not any(e.type == "EpicCompleted" for e in read_events("war_room", 0, root=root)[0])

    # A restart of the same review after explicit preservation re-proves
    # both dimensions; no second review or operator-trunk commit is needed.
    (root / "README.md").rename(tmp_path / "concurrent-readme")
    _git(root, "restore", "README.md")
    assert boss.confirm_epic_complete_result("epic_001", "human", root=root).ok
    final = epic_review_snapshot("epic_001", root=root)
    assert final.generation == blocked.generation and final.verified_closure
    assert final.stage == "completed"
    assert (tmp_path / "concurrent-readme").read_text() == "concurrent operator work"
    assert sum(e.type == "EpicCompleted" for e in read_events("war_room", 0, root=root)[0]) == 1


def test_inspection_uses_fresh_configured_remote(tmp_path: Path) -> None:
    from cascade.workspace.branch_synchronization import inspect_operator_trunk

    root = _remote_operator(tmp_path)
    _git(root, "remote", "rename", "origin", "product")
    (root / "cascade.toml").write_text('[automation]\nenabled = true\nremote = "product"\n')
    _git(root, "add", "cascade.toml")
    _git(root, "commit", "-m", "configure product remote")
    _git(root, "push", "product", "main")
    observed = inspect_operator_trunk(root=root)
    assert observed.ok and observed.remote == "product"
    assert observed.local_sha == observed.remote_sha
    assert inspect_operator_trunk(root=root, target="other").reason == "wrong_target"


def test_operator_trunk_sync_refuses_unreachable_acceptance(tmp_path: Path) -> None:
    root = _remote_operator(tmp_path)
    local = _git(root, "rev-parse", "HEAD")
    remote = _advance_remote(root, tmp_path)
    _git(root, "switch", "-c", "operator-topic")
    (root / "operator.txt").write_text("unrelated commit")
    _git(root, "add", "operator.txt")
    _git(root, "commit", "-m", "operator work")
    unrelated = _git(root, "rev-parse", "HEAD")
    _git(root, "switch", "main")

    result = synchronize_operator_trunk(
        root=root, expected_remote_sha=remote, accepted_sha=unrelated,
    )
    assert not result.ok and result.reason == "accepted_merge_unavailable"
    assert result.inspection.accepted_sha == unrelated
    assert _git(root, "rev-parse", "HEAD") == local
    assert _git(root, "rev-parse", "operator-topic") == unrelated


def test_operator_trunk_sync_preserves_ignored_file_at_new_tracked_path(tmp_path: Path) -> None:
    root = _remote_operator(tmp_path)
    # Ignore locally, not in the remote's shared tree. The remote then adds a
    # file at that exact path, which plain git merge would silently overwrite.
    (root / ".git/info/exclude").write_text("remote-change.txt\n")
    local = _git(root, "rev-parse", "HEAD")
    remote = _advance_remote(root, tmp_path)
    path = root / "remote-change.txt"
    path.write_text("ignored operator work\n")
    index = (root / ".git/index").read_bytes()
    _git(root, "config", "merge.autostash", "true")

    result = synchronize_operator_trunk(root=root, expected_remote_sha=remote)

    assert not result.ok and result.reason == "fast_forward_failed"
    assert _git(root, "rev-parse", "HEAD") == local
    assert (root / ".git/index").read_bytes() == index
    assert path.read_text() == "ignored operator work\n"
    assert _git(root, "stash", "list") == ""


def test_physical_closeout_board_ignores_named_work_artifacts(tmp_path: Path) -> None:
    from cascade.workspace.closeout import CloseoutHistoryError, read_closeout_board

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="completed", parent="epic_001")
    for directory, name in (("epic_artifacts", "epic_001_inventory.md"),
                            ("feature_artifacts", "feat_001_review.md"),
                            ("epics/2_active/_planning", "epic_001_architecture_proposal.md")):
        artifact = root / "docs" / directory / name
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text("# Ordinary evidence without work-item frontmatter\n")
    amendment = root / "docs/epics/2_active/_amendments/feat_001_scope.diff.md"
    amendment.parent.mkdir(parents=True, exist_ok=True)
    amendment.write_text("<!-- Amendment: Scope -->\n--- before\n+++ after\n")
    commit_board(root)
    revision = _git(root, "rev-parse", "HEAD")
    board = read_closeout_board(root, revision, {"epic_001", "feat_001"})
    assert board.by_id["feat_001"].status == "completed"
    duplicate = root / "docs/features/3_completed/feat_001_duplicate.md"
    shutil.copyfile(board.by_id["feat_001"].path, duplicate)
    commit_board(root)
    with pytest.raises(CloseoutHistoryError, match="ambiguous"):
        read_closeout_board(root, _git(root, "rev-parse", "HEAD"), {"epic_001", "feat_001"})
