"""Epic activation: trunk pointer and live spec on the epic integration worktree."""

from __future__ import annotations

from pathlib import Path

from cascade.board.gitutil import commit_paths, has_git
from cascade.board.paths import column_dir, filename_work_id
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.board.types import WorkDoc
from cascade.board.validate import missing_required_headings
from cascade.workspace.integration_worktree import IntegrationWorktree, automated_product_checkout, merged_board

_POINTER_BODY = """\
# {title}

## Intent

Live epic spec is on branch `{branch}` (worktree `{worktree}`). Edit there, not on the product trunk.

## Macro-architecture

_(see integration worktree)_

## Cross-module constraints

_(see integration worktree)_

## Core dependencies

_(see integration worktree)_

## Feature breakdown

_(see integration worktree)_

## Open questions

_(see integration worktree)_

## Decision log

_(see integration worktree)_

## Amendment log

_(see integration worktree)_
"""


def completed_task_parents(root: Path) -> set[str]:
    """Feature plans required to keep completed Task history readable in this checkout."""
    from cascade.board.store import list_board

    return {
        meta.parent for meta in list_board(root).by_id.values()
        if meta.tier == "task" and meta.parent and meta.path.parent.name == "3_completed"
    }


def prepare_epic_checkout(epic_root: Path) -> None:
    """Prepare inherited work records before the first live board scan."""
    from cascade.board.context import get_project_context

    project = get_project_context()
    if project is not None and project.target.root.resolve() != project.tracking.root.resolve():
        # Product and tracking files are separate in split projects.
        return
    from cascade.workspace.integration_worktree import locate_trunk

    if automated_product_checkout(locate_trunk(epic_root)):
        return
    # Manual boards keep their pending assignments in the operator checkout.
    # Keep completed records together with their parents on both branches.
    retained = completed_task_parents(epic_root)
    removed = []
    for tier in ("features", "tasks"):
        for column in ("1_backlog", "2_active"):
            for path in (epic_root / "docs" / tier / column).glob("*.md"):
                if filename_work_id(path) in retained:
                    continue
                path.unlink()
                removed.append(path)
    if removed and has_git(epic_root):
        commit_paths(epic_root, removed, "docs: keep pending assignments in the manual board")


def committed_lifecycle_input(work_id: str, checkout: Path) -> WorkDoc:
    """Read a clean committed input without claiming historical writer ownership."""
    import subprocess

    from cascade.board.errors import GitError
    from cascade.board.gitutil import _run, head_sha
    from cascade.board.store import read_doc_in_worktree

    revision = head_sha(checkout)
    if revision is None:
        raise GitError("lifecycle input has no committed revision")
    doc = read_doc_in_worktree(work_id, checkout, rev=revision)
    relative = doc.meta.path.relative_to(checkout).as_posix()
    committed = subprocess.check_output(["git", "show", f"{revision}:{relative}"], cwd=checkout)
    if (
        _run(["status", "--porcelain", "--untracked-files=all", "--", relative], checkout).stdout
        or doc.meta.path.is_symlink()
        or not doc.meta.path.is_file()
        or doc.meta.path.read_bytes() != committed
    ):
        raise GitError(f"preserve and reconcile dirty lifecycle input: {doc.meta.path}")
    return doc


def activate_epic_on_worktree(
    work_id: str,
    *,
    trunk: Path,
    epic_wt: IntegrationWorktree,
    snapshot_candidate: WorkDoc | None = None,
) -> None:
    """Move the live epic doc into the epic worktree; leave a trunk pointer."""

    from cascade.workspace.backlog_snapshot import is_snapshot_only_epic, snapshot_root

    from cascade.board.context import get_project_context

    project = get_project_context()
    if (
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
        and trunk.resolve() == project.target.root.resolve()
    ):
        # The product revision still supplies the reviewed branch base, but in
        # a split project the tracking checkout is the sole document owner.
        # Do not create a second live copy in the product worktree.
        move_doc(work_id, "active", root=trunk)
        live = read_doc(work_id, root=trunk)
        live.meta.integration_branch = epic_wt.branch
        live.meta.integration_worktree = epic_wt.path.relative_to(
            trunk.resolve()
        ).as_posix()
        write_doc(live, root=trunk)
        return

    # A returned Epic can leave a local backlog copy behind as lifecycle
    # evidence.  Once an edit is approved, the merged snapshot supersedes
    # that copy; materialize the reviewed snapshot without deleting it.
    visible = merged_board(trunk).by_id.get(work_id)
    reviewed_snapshot = visible is not None and visible.path.resolve().is_relative_to(
        snapshot_root(trunk).resolve()
    )
    if snapshot_candidate is not None or is_snapshot_only_epic(work_id, trunk=trunk) or reviewed_snapshot:
        _activate_snapshot_epic_on_worktree(
            work_id, trunk=trunk, epic_wt=epic_wt, snapshot_candidate=snapshot_candidate
        )
        return

    if automated_product_checkout(trunk):
        # Use the exact committed branch base, not possibly dirty operator bytes.
        from cascade.board.store import read_doc_in_worktree

        candidate = read_doc_in_worktree(work_id, epic_wt.path, rev=epic_wt.base_sha)
        _activate_snapshot_epic_on_worktree(
            work_id, trunk=trunk, epic_wt=epic_wt, snapshot_candidate=candidate
        )
        return

    live_root = epic_wt.path
    doc = read_doc(work_id, root=trunk)
    old_path = doc.meta.path.resolve()

    live = WorkDoc(meta=doc.meta, body=_plan_body(doc.body), sha=None)
    live.meta.status = "active"
    live.meta.path = (live_root / column_dir("epic", "active") / old_path.name).resolve()
    # Drop the branch's backlog copy first: feature parent_rev pins the commit that
    # last touched the live path, and that commit must hold exactly one epic copy.
    _drop_stale_copies(work_id, tier="epic", keep=live.meta.path, board_root=live_root)
    write_doc(live, root=live_root)

    if old_path.exists():
        old_path.unlink()

    rel_wt = epic_wt.path.relative_to(trunk.resolve()).as_posix()
    pointer = WorkDoc(
        meta=doc.meta,
        body=_POINTER_BODY.format(
            title=doc.meta.title,
            branch=epic_wt.branch,
            worktree=rel_wt,
        ),
        sha=None,
    )
    pointer.meta.status = "active"
    pointer.meta.integration_branch = epic_wt.branch
    pointer.meta.integration_worktree = rel_wt
    pointer.meta.path = (
        trunk / "docs" / "epics" / "2_active" / doc.meta.path.name
    ).resolve()
    write_doc(pointer, root=trunk)
    if has_git(trunk) and old_path != pointer.meta.path.resolve():
        commit_paths(trunk, [old_path], f"docs: {work_id} trunk pointer")


def _activate_snapshot_epic_on_worktree(
    work_id: str,
    *,
    trunk: Path,
    epic_wt: IntegrationWorktree,
    snapshot_candidate: WorkDoc | None = None,
) -> None:
    """Materialize a remote backlog epic on its integration worktree without trunk commits."""

    from cascade.workspace.backlog_snapshot import snapshot_root

    live_root = epic_wt.path
    # This path is selected only when the reviewed snapshot is authoritative;
    # read it directly so a preserved local backlog copy cannot reintroduce
    # its old provider or model pins.
    doc = snapshot_candidate or read_doc(work_id, root=snapshot_root(trunk))
    old_name = doc.meta.path.name

    live = WorkDoc(meta=doc.meta, body=_plan_body(doc.body), sha=None)
    live.meta.status = "active"
    live.meta.path = (live_root / column_dir("epic", "active") / old_name).resolve()
    _drop_stale_copies(work_id, tier="epic", keep=live.meta.path, board_root=live_root)
    write_doc(live, root=live_root)


def _plan_body(brief_body: str) -> str:
    """Keep the reviewed brief intact while giving the live plan its required sections."""

    missing = missing_required_headings(brief_body, "epic")
    if not missing:
        return brief_body
    sections = "\n\n".join(f"## {heading}\n\n_(To be developed during Epic planning.)_" for heading in missing)
    return f"{brief_body.rstrip()}\n\n{sections}\n"


def _drop_stale_copies(
    work_id: str,
    *,
    tier: str,
    keep: Path,
    board_root: Path,
) -> None:
    """Remove duplicate tier docs outside the kept path (branch checkout copies)."""

    keep_resolved = keep.resolve()
    removed: list[Path] = []
    from cascade.board.types import WorkTier

    tier_name: WorkTier = tier  # type: ignore[assignment]
    for column in ("backlog", "active", "completed"):
        folder = board_root / column_dir(tier_name, column)
        if not folder.is_dir():
            continue
        for path in folder.glob(f"{work_id}_*.md"):
            if path.resolve() == keep_resolved:
                continue
            removed.append(path)
    if has_git(board_root):
        from cascade.board.gitutil import _run
        from cascade.board.errors import GitError
        for path in [*removed, keep_resolved]:
            relative = path.relative_to(board_root).as_posix()
            if _run(["status", "--porcelain", "--untracked-files=all", "--", relative], board_root).stdout:
                raise GitError(f"preserve and reconcile dirty lifecycle document: {path}")
    for path in removed:
        path.unlink()
    if removed and has_git(board_root):
        commit_paths(board_root, removed, f"docs: drop stale copies of {work_id}")
        from cascade.workspace.integration_worktree import invalidate_merged_board, locate_trunk

        invalidate_merged_board(locate_trunk(board_root))
