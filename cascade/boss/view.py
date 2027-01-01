"""Read-only BossView over the board: dispatchable work, slots, and failures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cascade.board.context import resolve_root
from cascade.workspace.integration_worktree import merged_board
from cascade.board.types import BoardIndex, WorkMeta, WorkId
from cascade.watchdog.config import task_parallelism

_OPEN = {"backlog", "ready_to_plan"}


@dataclass(frozen=True)
class BossView:
    dispatchable_features: list[WorkId]
    dispatchable_tasks: list[WorkId]
    slots_free: int
    failed_tasks: list[WorkId]


def compute_boss_view(
    *, root: Path | None = None, board: BoardIndex | None = None, feature_id: str | None = None,
) -> BossView:
    """Inspect candidates without dispatching or resolving Git ancestry.

    Canonical dispatch proves and selects the current base for each candidate.
    """

    repo = resolve_root(root)
    from cascade.watchdog.dispatch import _active_task_count, dependencies_met

    if board is None:
        board = merged_board(repo)

    active = _active_task_count(board, root=repo)
    cap = task_parallelism(repo)
    slots_free = max(0, cap - active)
    at_cap = active >= cap

    dispatchable_features: list[WorkId] = []
    dispatchable_tasks: list[WorkId] = []
    failed_tasks: list[WorkId] = []
    from cascade.feature.readiness import compute_feature_readiness, feature_boss_dispatchable
    from cascade.feature.readiness_evidence import approval_evidence

    for work_id in sorted(board.by_id):
        meta = board.by_id[work_id]
        if feature_id is not None and (meta.tier != "task" or meta.parent != feature_id):
            continue
        if meta.tier == "feature" and _backlog_open(meta) and meta.parent:
            approval_state, _ = approval_evidence(meta, root=repo)
            readiness = compute_feature_readiness(
                work_id, root=repo, board=board, approval_state=approval_state,
                bounded_dispatch_base=False,
            )
            if readiness is not None and feature_boss_dispatchable(readiness):
                dispatchable_features.append(work_id)
        elif meta.tier == "task":
            # Retained children of closed Features are orphan diagnostics.
            # A repair moves its Feature back to active before dispatch.
            parent = board.by_id.get(meta.parent)
            if parent is not None and parent.path.parent.name == "3_completed":
                continue
            if meta.status == "blocked" and meta.path.parent.name == "2_active":
                failed_tasks.append(work_id)
            elif (
                _backlog_open(meta)
                and meta.parent
                and dependencies_met(board, meta, root=repo)
                and not _parent_cancellation_gated(board, meta)
                and not at_cap
            ):
                dispatchable_tasks.append(work_id)

    return BossView(
        dispatchable_features=dispatchable_features,
        dispatchable_tasks=dispatchable_tasks,
        slots_free=slots_free,
        failed_tasks=failed_tasks,
    )


def _backlog_open(meta: WorkMeta) -> bool:
    return meta.status in _OPEN and meta.path.parent.name == "1_backlog"


def _parent_cancellation_gated(board: BoardIndex, meta: WorkMeta) -> bool:
    if not meta.parent:
        return False
    parent = board.by_id.get(meta.parent)
    if parent is None:
        return False
    return any(
        item.disposition is None for item in parent.cancellation_feedback
    )
