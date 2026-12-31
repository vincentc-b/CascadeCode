"""Cheap invalidation hints. Only the board projection authorizes controls."""

from hashlib import blake2s
from pathlib import Path


def board_revision(root: Path) -> str:
    """Watch atomic ledger replacements and board moves without taking lifecycle locks."""
    from cascade.board_changes import generation
    from cascade.workspace.kickoff import live_graph_owners

    state = root / ".cascade"
    paths = [state / name for name in (
        "executions.json", "reviews.json", "publication-failures", "worktrees.json", "approvals.json",
        "feature_approvals.json", "feature_attention.json", "feature_dispatch.json",
        "pending-task-merges.json", "backlog_epic_priority.json",
        "backlog_feature_priority.json", "resolution_actions.json", "provider_blockers.json",
    )]
    paths.extend(root / "docs" / tier / column
                 for tier in ("epics", "features", "tasks")
                 for column in ("1_backlog", "2_active", "3_completed"))
    # Branch updates from linked integration checkouts also replace loose refs.
    paths.extend(root / ".git" / "refs" / "heads" / name
                 for name in ("", "task", "feat", "epic"))
    digest = blake2s(digest_size=16)
    digest.update(str(generation()).encode())
    digest.update(repr(live_graph_owners()).encode())
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            digest.update(b"-")
        else:
            digest.update(f"{stat.st_ino},{stat.st_mtime_ns},{stat.st_size}|".encode())
    return digest.hexdigest()
