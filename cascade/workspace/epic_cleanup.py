"""Retire local branch names after Epic delivery, independently of checkout retirement."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from cascade.board.store import list_board
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.workspace.integration_worktree import (
    _git, integration_branch, integration_worktree_path, load_registry_readonly,
)

_LOG = logging.getLogger(__name__)
_BRIEF_CHANGE = re.compile(r"cascade/brief-(?:edit|cancel)/(epic_[0-9]{3})-[0-9a-f]{8}")


def _closed_branches(trunk: Path, epic_ids: set[str]) -> set[str]:
    """Follow recorded ownership, including older non-hierarchical Task IDs."""
    rows = list_board(trunk).by_id.values()
    completed = [row for row in rows if row.path.parent.name == "3_completed"]
    epics = {
        row.id for row in completed
        if row.tier == "epic" and row.status == "completed" and row.id in epic_ids
    }
    children = [row for row in completed if row.status in {"completed", "cancelled"}]
    features = {row.id for row in children if row.tier == "feature" and row.parent in epics}
    tasks = {row.id for row in children if row.tier == "task" and row.parent in features}
    return (
        {integration_branch("epic", key) for key in epics}
        | {integration_branch("feature", key) for key in features}
        | {integration_branch("task", key) for key in tasks}
        | {f"cascade/brief/{key}" for key in epics}
        | {f"cascade/epic-close/{key}" for key in epics}
    )


def _release_finished_tasks(trunk: Path, owned: set[str]) -> None:
    """A normalized Feature can contain the Task without its original ancestry."""
    from cascade.task.execution import execution_lease_is_live
    from cascade.task.worktree import retire_task_checkout

    for entry in load_registry_readonly(trunk, strict=True):
        if entry.kind != "task" or entry.branch not in owned:
            continue
        task_id = entry.work_id
        path = entry.path
        if (
            entry.branch == integration_branch("task", task_id)
            and path == integration_worktree_path("task", task_id, trunk=trunk)
            and path.is_dir() and not Path.cwd().resolve().is_relative_to(path)
            and _git(path, "branch", "--show-current").stdout.strip() == entry.branch
            and not execution_lease_is_live(task_id, root=trunk)
        ):
            retire_task_checkout(task_id, path, root=trunk)


def _remove_upstreams(trunk: Path, retired: list[str]) -> None:
    """update-ref leaves branch tracking settings behind. Preserve custom sections."""
    keys = _git(trunk, "config", "--local", "--name-only", "--list").stdout.splitlines()
    settings: dict[str, set[str]] = {}
    for key in keys:
        section, _, option = key.rpartition(".")
        settings.setdefault(section, set()).add(option)
    for branch in retired:
        section = f"branch.{branch}"
        options = settings.get(section)
        if options and options <= {"remote", "merge"}:
            _git(trunk, "config", "--local", "--remove-section", section)


def retire_epic_branches(trunk: Path, epic_ids: set[str]) -> list[str]:
    """Keep rewritten tips recoverable and never remove a registered or checked-out branch."""
    with task_lifecycle_lock(root=trunk):
        owned = _closed_branches(trunk, epic_ids)
        if not owned:
            return []
        _release_finished_tasks(trunk, owned)
        registered = {entry.branch for entry in load_registry_readonly(trunk, strict=True)}
        refs = _git(
            trunk, "for-each-ref", "--format=%(refname:strip=2)%00%(objectname)%00%(symref)%00%(worktreepath)",
            "refs/heads",
        )
        commands = []
        retired = []
        for line in refs.stdout.splitlines():
            branch, tip, symbolic, checkout = line.split("\0", 3)
            if symbolic or checkout or branch in registered:
                continue
            change = _BRIEF_CHANGE.fullmatch(branch)
            if branch not in owned and not (change and f"cascade/brief/{change[1]}" in owned):
                continue
            # Publication normalizes commits. Ancestry alone cannot prove that
            # the old Task tip is disposable. Move both refs in one transaction
            # and abort if a writer advanced any branch after enumeration.
            commands.append(f"update refs/cascade/closed/{branch}/{tip} {tip}\n")
            commands.append(f"delete refs/heads/{branch} {tip}\n")
            retired.append(branch)
        if commands:
            _git(trunk, "update-ref", "--no-deref", "--stdin", input_text="".join(commands))
            _remove_upstreams(trunk, retired)
            _LOG.info("Retired local branches for completed Epics: %s", ", ".join(retired))
        return retired
