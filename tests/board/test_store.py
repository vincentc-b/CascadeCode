"""write_doc, move_doc, list_board, allocate_id, read_doc, and pin_parent."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from cascade.board import (
    CycleError,
    GitError,
    NotFound,
    SchemaError,
    allocate_id,
    list_board,
    move_doc,
    pin_parent,
    read_doc,
    scan_physical_board,
    write_doc,
)
from tests.support import add_doc, make_repo


def _porcelain(root: Path) -> str:
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _subject(root: Path) -> str:
    result = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def test_write_without_git_returns_none(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    doc = add_doc(root, id="epic_001", title="No git epic", tier="epic")
    assert doc.sha is None
    assert doc.meta.path.is_file()
    assert doc.meta.status == "backlog"
    listed = list_board(root)
    assert set(listed.by_id) == {"epic_001"}


def test_physical_scan_reports_every_identity_defect_with_exact_paths(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    epic = add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    feature = add_doc(
        root,
        id="feat_001_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
    )
    amendments = root / "docs/epics/2_active/_amendments"
    amendments.mkdir()
    (amendments / "feat_001_001_feature_breakdown.diff.md").write_text(
        "<!-- Amendment: Feature breakdown -->\n--- before\n+++ after\n"
    )
    planning = root / "docs/epics/2_active/_planning"
    planning.mkdir()
    (planning / "epic_001_architecture_proposal.md").write_text("# Proposal\n")
    feature_planning = root / "docs/features/2_active/_planning"
    feature_planning.mkdir()
    (feature_planning / "feat_001_001_architecture_proposal.md").write_text("# Proposal\n")
    assert set(scan_physical_board(root).by_id) == {"epic_001", "feat_001_001"}
    misplaced_feature = feature_planning / feature.meta.path.name
    misplaced_feature.write_bytes(feature.meta.path.read_bytes())
    misplaced = planning / epic.meta.path.name
    misplaced.write_bytes(epic.meta.path.read_bytes())

    invalid_amendment = amendments / "feat_001_unmarked.diff.md"
    invalid_amendment.write_text("invalid card")
    duplicate = root / "docs/features/3_completed" / feature.meta.path.name
    duplicate.write_bytes(feature.meta.path.read_bytes())
    wrong_filename = root / "docs/epics/1_backlog/not_an_epic.md"
    wrong_filename.write_bytes(epic.meta.path.read_bytes())
    wrong_tier = root / "docs/tasks/1_backlog" / feature.meta.path.name
    wrong_tier.write_bytes(feature.meta.path.read_bytes())
    ambiguous_filename = root / "docs/features/1_backlog/feat_001_999_alias.md"
    ambiguous_filename.write_text(
        feature.meta.path.read_text(encoding="utf-8").replace(
            "feat_001_001", "feat_001"
        ),
        encoding="utf-8",
    )
    wrong_parent = root / "docs/features/1_backlog/feat_002_001_wrong_parent.md"
    wrong_parent.write_text(
        feature.meta.path.read_text(encoding="utf-8")
        .replace("feat_001_001", "feat_002_001"),
        encoding="utf-8",
    )
    linked = root / "docs/tasks/1_backlog/task_001_link.md"
    linked.symlink_to(feature.meta.path)

    with pytest.raises(SchemaError) as raised:
        scan_physical_board(root)

    message = str(raised.value)
    for path in (
        duplicate,
        invalid_amendment,
        feature.meta.path,
        wrong_filename,
        wrong_tier,
        ambiguous_filename,
        wrong_parent,
        linked,
        misplaced,
        misplaced_feature,
    ):
        assert str(path) in message
    assert "duplicate id feat_001_001" in message
    assert "status backlog is not legal in 3_completed" in message
    assert "tier feature is not in docs/features" in message
    assert "encodes 'feat_001_999', not id feat_001" in message
    assert "parent 'epic_001' does not match epic segment epic_002" in message
    assert "symlink" in message


def test_write_commits_only_that_file(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    staged = root / "notes.txt"
    staged.write_text("leave me staged\n", encoding="utf-8")
    subprocess.run(["git", "add", "notes.txt"], cwd=root, check=True)
    scratch = root / "scratch.txt"
    scratch.write_text("untracked\n", encoding="utf-8")

    doc = add_doc(root, id="epic_001", title="Committed epic", tier="epic")
    assert doc.sha is not None and len(doc.sha) == 40
    assert _subject(root) == "docs: epic_001 Committed epic"

    show = subprocess.run(
        ["git", "show", "--name-only", "--pretty=format:", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    names = [line for line in show.stdout.splitlines() if line.strip()]
    assert names == ["docs/epics/1_backlog/epic_001_committed_epic.md"]

    status = _porcelain(root)
    assert "notes.txt" in status
    assert "scratch.txt" in status
    assert "epic_001" not in status


def test_write_restores_existing_file_when_commit_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    doc = add_doc(root, id="epic_001", title="Original", tier="epic")
    original = doc.meta.path.read_bytes()
    edited = read_doc("epic_001", root=root)
    edited.meta.title = "Must roll back"

    def fail_commit(*_args, **_kwargs):
        raise GitError("commit rejected")

    monkeypatch.setattr("cascade.board.store.commit_paths", fail_commit)
    with pytest.raises(GitError, match="commit rejected"):
        write_doc(edited, root=root)

    assert doc.meta.path.read_bytes() == original
    assert read_doc("epic_001", root=root).meta.title == "Original"
    assert "epic_001" not in _porcelain(root)


def test_write_removes_new_file_and_invalidates_cache_when_commit_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    doc = add_doc(root, id="epic_001", title="Template", tier="epic")
    doc.meta.id = "epic_002"
    doc.meta.title = "Transient"
    doc.meta.path = root / "docs/epics/1_backlog/epic_002_transient.md"
    invalidations: list[Path] = []

    def fail_commit(*_args, **_kwargs):
        raise GitError("commit rejected")

    monkeypatch.setattr("cascade.board.store.commit_paths", fail_commit)
    monkeypatch.setattr(
        "cascade.workspace.integration_worktree.invalidate_merged_board",
        lambda trunk: invalidations.append(trunk),
    )
    with pytest.raises(GitError, match="commit rejected"):
        write_doc(doc, root=root)

    assert not doc.meta.path.exists()
    assert invalidations == [root.resolve(), root.resolve()]


def test_move_doc_sets_column_default_status(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    doc = add_doc(root, id="epic_001", title="Movable epic", tier="epic", status="ready_to_plan")
    old = doc.meta.path
    sha = move_doc("epic_001", "active", root=root)
    assert sha is not None
    assert not old.exists()
    moved = read_doc("epic_001", root=root)
    assert moved.meta.status == "active"
    assert moved.meta.path.parent.name == "2_active"
    assert "epic_001" not in _porcelain(root)


def test_move_doc_does_not_move_when_validate_fails(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    doc = add_doc(root, id="epic_001", title="Stay put", tier="epic")
    original = doc.meta.path.read_bytes()
    doc.meta.path.write_text(doc.meta.path.read_text(encoding="utf-8").replace("## Intent\n", "", 1), encoding="utf-8")
    broken = doc.meta.path.read_bytes()
    dest = root / "docs" / "epics" / "2_active" / doc.meta.path.name
    with pytest.raises(SchemaError):
        move_doc("epic_001", "active", root=root)
    assert doc.meta.path.read_bytes() == broken
    assert not dest.exists()
    assert original != broken


def test_write_rejects_cycle_without_creating_the_edge(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature A", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="feat_002",
        title="Feature B",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    doc = read_doc("feat_001", root=root)
    doc.meta.depends_on = ["feat_002"]
    with pytest.raises(CycleError):
        write_doc(doc, root=root)
    assert read_doc("feat_001", root=root).meta.depends_on == []


def test_allocate_id_uses_hierarchical_scoping(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="One", tier="epic")
    add_doc(root, id="epic_003", title="Three", tier="epic")
    add_doc(
        root,
        id="feat_001",
        title="Legacy feature",
        tier="feature",
        parent="epic_001",
    )
    board = list_board(root)
    assert allocate_id("epic", board) == "epic_004"
    assert allocate_id("feature", board, parent_id="epic_001") == "feat_001_002"
    assert allocate_id("task", board, parent_id="feat_001") == "task_001_000_001"


def test_read_doc_at_revision(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Original title", tier="epic")
    first = read_doc("epic_001", root=root)
    assert first.sha is not None
    edited = read_doc("epic_001", root=root)
    edited.meta.title = "Changed title"
    write_doc(edited, root=root)
    old = read_doc("epic_001", first.sha, root=root)
    assert old.meta.title == "Original title"
    assert read_doc("epic_001", root=root).meta.title == "Changed title"


def test_pin_parent_records_parent_sha(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Parent epic", tier="epic")
    add_doc(root, id="feat_001", title="Child feature", tier="feature", parent="epic_001")
    parent = read_doc("epic_001", root=root)
    returned = pin_parent("feat_001", "epic_001", root=root)
    child = read_doc("feat_001", root=root)
    assert parent.sha is not None
    assert child.meta.parent_rev == parent.sha
    assert returned == child.sha
    assert returned != parent.sha


def test_pin_parent_follows_newer_parent_commit(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Parent epic", tier="epic")
    add_doc(root, id="feat_001", title="Child feature", tier="feature", parent="epic_001")
    pin_parent("feat_001", "epic_001", root=root)
    first = read_doc("feat_001", root=root).meta.parent_rev
    parent = read_doc("epic_001", root=root)
    parent.meta.title = "Edited parent"
    write_doc(parent, root=root)
    newer = read_doc("epic_001", root=root).sha
    assert first is not None and newer is not None and newer != first
    pin_parent("feat_001", "epic_001", root=root)
    assert read_doc("feat_001", root=root).meta.parent_rev == newer


def test_read_doc_revision_before_column_move(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    created = add_doc(root, id="epic_001", title="Before move", tier="epic")
    assert created.sha is not None
    move_doc("epic_001", "active", root=root)
    old = read_doc("epic_001", created.sha, root=root)
    assert old.meta.status == "backlog"
    assert old.meta.title == "Before move"
    assert old.meta.path.parent.name == "1_backlog"
    assert read_doc("epic_001", root=root).meta.status == "active"


def test_pin_parent_without_git_history_sets_null(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Parent epic", tier="epic")
    add_doc(root, id="feat_001", title="Child feature", tier="feature", parent="epic_001")
    assert pin_parent("feat_001", "epic_001", root=root) is None
    assert read_doc("feat_001", root=root).meta.parent_rev is None


def test_move_unknown_id_raises(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    with pytest.raises(NotFound):
        move_doc("epic_999", "active", root=root)


def test_list_board_sees_new_files(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    assert list_board(root).by_id == {}
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    assert "epic_001" in list_board(root).by_id


def test_list_board_reuses_unchanged_frontmatter_but_sees_edits_and_deletes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.board import store

    root = make_repo(tmp_path, git=False)
    path = add_doc(root, id="epic_001", title="Original", tier="epic").meta.path
    store._scan_meta_cache.pop(path, None)
    original_parse = store.parse_doc
    parsed: list[Path] = []

    def counted_parse(candidate: Path):
        parsed.append(candidate)
        return original_parse(candidate)

    monkeypatch.setattr(store, "parse_doc", counted_parse)
    first = list_board(root)
    first.by_id["epic_001"].title = "Caller mutation"
    assert list_board(root).by_id["epic_001"].title == "Original"
    assert parsed == [path]

    path.write_text(
        path.read_text(encoding="utf-8").replace("Original", "Modified"),
        encoding="utf-8",
    )
    assert list_board(root).by_id["epic_001"].title == "Modified"
    assert parsed == [path, path]

    path.unlink()
    assert "epic_001" not in list_board(root).by_id


def test_board_scan_snapshot_is_limited_to_one_read(tmp_path: Path) -> None:
    from cascade.board.store import board_scan_snapshot

    root = make_repo(tmp_path, git=False)
    path = add_doc(root, id="epic_001", title="Original", tier="epic").meta.path

    with board_scan_snapshot():
        first = list_board(root)
        path.write_text(
            path.read_text(encoding="utf-8").replace("Original", "Modified"),
            encoding="utf-8",
        )
        assert list_board(root) is first

    assert list_board(root).by_id["epic_001"].title == "Modified"
