"""Authoritative lifecycle evaluation for declared work dependencies."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from cascade.board.context import resolve_tracking_root
from cascade.board.paths import legal_folder
from cascade.board.types import BoardIndex, WorkMeta, WorkStatus, WorkTier
from cascade.workspace.integration_worktree import merged_board

DependencyOutcome = Literal[
    "satisfied",
    "dependency_unmet",
    "dependency_status_unavailable",
]
DependencyReason = Literal[
    "dependency_incomplete",
    "dependency_cancelled",
    "dependency_status_column_mismatch",
    "dependency_not_found",
    "dependency_source_unavailable",
]


@dataclass(frozen=True)
class DependencyStatus:
    """Safe canonical lifecycle facts for one declared dependency."""

    work_id: str
    tier: WorkTier | None
    status: WorkStatus | None
    column: str | None
    outcome: DependencyOutcome
    reason: DependencyReason | None

    @property
    def complete(self) -> bool:
        return self.outcome == "satisfied"


@dataclass(frozen=True)
class DependencyEvaluation:
    """Ordered evaluation of every dependency declared by one work item."""

    dependencies: tuple[DependencyStatus, ...]
    outcome: DependencyOutcome

    @property
    def satisfied(self) -> bool:
        return self.outcome == "satisfied"

    @property
    def unsatisfied_ids(self) -> list[str]:
        return [row.work_id for row in self.dependencies if not row.complete]


def evaluate_dependencies(
    meta: WorkMeta,
    *,
    root: Path,
    board: BoardIndex | None = None,
) -> DependencyEvaluation:
    """Evaluate declared dependencies against the canonical merged board.

    A supplied board pins the caller's already-authoritative snapshot. Without
    one, planning ownership is resolved first so managed target worktrees read
    the tracking repository. Source failures are projected without exception
    text and fail closed for every declared dependency.
    """

    dependency_ids = tuple(meta.depends_on)
    if not dependency_ids:
        return DependencyEvaluation(dependencies=(), outcome="satisfied")

    if board is None:
        try:
            board = merged_board(resolve_tracking_root(root))
        except Exception:
            rows = tuple(
                _unavailable(dep_id, "dependency_source_unavailable")
                for dep_id in dependency_ids
            )
            return DependencyEvaluation(
                dependencies=rows,
                outcome="dependency_status_unavailable",
            )

    epics = [dep for key in dependency_ids if (dep := board.by_id.get(key)) and dep.tier == "epic"]
    statuses = {}
    if epics:
        from cascade.review import epic_close_documents_staged, epic_delivery_status, epic_review_snapshots

        try:
            tracking = resolve_tracking_root(root)
            snapshots = epic_review_snapshots([epic.id for epic in epics], root=tracking)
            staged = epic_close_documents_staged(epics, root=tracking)
            statuses = {
                epic.id: epic_delivery_status(epic, snapshots[epic.id], staged=staged.get(epic.id, False))
                for epic in epics
            }
        except Exception:
            return DependencyEvaluation(
                dependencies=tuple(_unavailable(key, "dependency_source_unavailable") for key in dependency_ids),
                outcome="dependency_status_unavailable",
            )
    rows = tuple(_evaluate_one(dep_id, board, statuses.get(dep_id)) for dep_id in dependency_ids)
    # Repair keeps the Feature document active until the PR merges. Once
    # the repaired commit is published, stacked dependents can use it.
    if meta.tier == "feature" and meta.parent and any(
        row.tier == "feature" and row.status == "active" for row in rows
    ):
        from cascade.war_room.room_settings import effective_stacked_pr_enabled

        if effective_stacked_pr_enabled(meta.id, meta.parent, root=root):
            rows = tuple(
                replace(row, outcome="satisfied", reason=None)
                if (row.reason == "dependency_incomplete" and row.status == "active"
                    and row.tier == "feature" and board.by_id[row.work_id].parent == meta.parent
                    and _repair_published(row.work_id, root=root)) else row
                for row in rows
            )
    if any(row.outcome == "dependency_status_unavailable" for row in rows):
        outcome: DependencyOutcome = "dependency_status_unavailable"
    elif any(row.outcome == "dependency_unmet" for row in rows):
        outcome = "dependency_unmet"
    else:
        outcome = "satisfied"
    return DependencyEvaluation(dependencies=rows, outcome=outcome)


def _repair_published(feature_id: str, *, root: Path) -> bool:
    from cascade.feature.repair import current_feature_repair_record
    from cascade.review import review_record_for_feature

    repair = current_feature_repair_record(feature_id, root=root)
    if not repair or repair["phase"] != "integration_pending" or not repair.get("publication_receipt"):
        return False
    review = review_record_for_feature(feature_id, root=root) or {}
    candidate = (repair["publication_receipt"].get("identity") or {}).get("candidate") or {}
    if not candidate.get("source_sha") or not candidate.get("target_sha"):
        return False
    return bool(
        review.get("url") == repair["review_url"] and not review.get("closed")
        and review.get("action_id") == repair["action_id"]
        and review.get("current_generation") == repair["generation"]
        and review.get("source_head") == candidate["source_sha"]
        and review.get("target_head") == candidate["target_sha"]
    )


def _evaluate_one(work_id: str, board: BoardIndex, delivery: WorkStatus | None = None) -> DependencyStatus:
    meta = board.by_id.get(work_id)
    if meta is None:
        return _unavailable(work_id, "dependency_not_found")

    column = meta.path.parent.name
    status = meta.status
    if column != legal_folder(status):
        reason: DependencyReason | None = "dependency_status_column_mismatch"
    else:
        status = delivery or status
        column = legal_folder(status)
        reason = None if status == "completed" else (
            "dependency_cancelled" if status == "cancelled" else "dependency_incomplete"
        )
    return DependencyStatus(
        work_id=work_id, tier=meta.tier, status=status, column=column,
        outcome="dependency_unmet" if reason else "satisfied", reason=reason,
    )


def _unavailable(work_id: str, reason: DependencyReason) -> DependencyStatus:
    return DependencyStatus(
        work_id=work_id,
        tier=None,
        status=None,
        column=None,
        outcome="dependency_status_unavailable",
        reason=reason,
    )
