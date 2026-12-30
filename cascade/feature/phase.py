"""Read-only feature lifecycle derived from the current board and delivery records."""

from collections.abc import Iterable

from cascade.board.types import WorkMeta


def feature_phase(
    feature: WorkMeta,
    tasks: Iterable[WorkMeta],
    *,
    reviewing: set[str],
    review_state: str | None,
    close_state: str | None,
    team_live: bool,
) -> str:
    """Recompute after a repair, restart or replacement without a transition ledger."""
    if feature.status in {"cancelling", "cancelled"}:
        return feature.status
    # A repair can reopen implementation while the original PR stays open.
    current = [task for task in tasks if task.status != "cancelled"]
    if feature.status == "active":
        if any(task.id in reviewing for task in current):
            return "reviewing"
        if any(task.status != "completed" for task in current):
            return "implementing"
    if close_state:
        return close_state
    if review_state == "awaiting_review":
        return "monitoring_pr"
    if review_state in {"preparing_review", "closed_unmerged"}:
        return "preparing_pr"
    if feature.status == "completed":
        return "preparing_pr" if team_live else "closed"
    if feature.status in {"backlog", "ready_to_plan"}:
        return "queued" if feature.approved_at else "awaiting_approval"
    return "preparing_pr" if current else "planning"
