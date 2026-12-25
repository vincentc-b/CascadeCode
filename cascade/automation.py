"""Dependency-aware, no-click progression between human approval boundaries."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from cascade.board.errors import GitError
from cascade.board.paths import column_for_status
from cascade.boss.view import compute_boss_view
from cascade.watchdog.config import read_automation_config
from cascade.watchdog.dispatch import dispatch_feature, dispatch_task
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import DispatchResult, Event
from cascade.workspace.integration_worktree import merged_board
from cascade.workspace.trunk import resolve_product_trunk
from cascade.workspace.errors import WorkspaceError

_last_remote_poll: dict[str, float] = {}
_last_review_poll: dict[str, float] = {}
_last_planning_poll: dict[str, float] = {}


def reset_automation_memory() -> None:
    _last_remote_poll.clear()
    _last_review_poll.clear()
    _last_planning_poll.clear()


def sync_briefs(root: Path, *, force: bool = False) -> dict[str, object]:
    """Refresh remote backlog briefs and report newly visible epic ids."""

    repo = Path(root).resolve()
    cfg = read_automation_config(repo)
    now = time.monotonic()
    key = str(repo)
    if not force and now - _last_remote_poll.get(key, 0.0) < cfg.poll_seconds:
        return {"ok": True, "skipped": True, "new_briefs": []}
    before = {
        meta.id for meta in merged_board(repo).by_id.values()
        if meta.tier == "epic" and column_for_status(meta.status) == "backlog"
    }
    trunk_branch = resolve_product_trunk(repo)
    if cfg.enabled:
        from cascade.workspace.backlog_snapshot import refresh_remote_backlog_snapshot

        refresh = refresh_remote_backlog_snapshot(
            repo,
            remote=cfg.remote,
            trunk_branch=trunk_branch,
        )
        sha = refresh.sha
        payload_extras: dict[str, object] = {
            "unchanged": refresh.unchanged,
            "omitted_ids": list(refresh.omitted_ids),
            "diagnostics": list(refresh.diagnostics),
        }
    else:
        from cascade.tracking import fast_forward_trunk

        sha = fast_forward_trunk(repo, trunk_branch, remote=cfg.remote)
        payload_extras = {}
    _last_remote_poll[key] = now
    after = {
        meta.id for meta in merged_board(repo).by_id.values()
        if meta.tier == "epic" and column_for_status(meta.status) == "backlog"
    }
    added = sorted(after - before)
    for epic_id in added:
        append_event(
            "war_room",
            Event(
                type="Toast",
                ts=datetime.now(timezone.utc),
                payload={
                    "kind": "brief_imported",
                    "id": epic_id,
                    "message": f"New brief {epic_id} is ready to activate",
                },
                dest="war_room",
            ),
            root=repo,
        )
    return {
        "ok": True,
        "skipped": False,
        "sha": sha,
        "new_briefs": added,
        **payload_extras,
    }


def maybe_sync_briefs(root: Path) -> None:
    cfg = read_automation_config(root)
    if not cfg.enabled:
        return
    try:
        sync_briefs(root)
    except (GitError, OSError, WorkspaceError):
        # Dirty/offline workspaces remain usable. The force-pull endpoint exposes
        # the concrete error when the operator wants to resolve it.
        return


def poll_reviews(root: Path) -> None:
    cfg = read_automation_config(root)
    if not cfg.enabled:
        return
    key = str(Path(root).resolve())
    now = time.monotonic()
    from cascade.watchdog.team_delivery import LIFECYCLE_CADENCE_SECONDS, reconcile_team_delivery

    last_planning = _last_planning_poll.get(key)
    if last_planning is None or now - last_planning >= LIFECYCLE_CADENCE_SECONDS:
        _last_planning_poll[key] = now
        try:
            reconcile_team_delivery(root, planning_only=True)
        except (GitError, OSError, WorkspaceError, ValueError):
            pass
    last_poll = _last_review_poll.get(key)
    if last_poll is not None and now - last_poll < cfg.poll_seconds:
        return
    _last_review_poll[key] = now
    try:
        from cascade.review import poll_feature_reviews

        poll_feature_reviews(root)
        from cascade.review_health import reconcile_open_review_health

        reconcile_open_review_health(root)
        from cascade.completion_reconcile import reconcile_completion_with_prompts

        reconcile_completion_with_prompts(root=root)
    except (GitError, OSError, WorkspaceError):
        pass
    try:
        reconcile_team_delivery(root, planning_only=False)
    except (GitError, OSError, WorkspaceError, ValueError):
        return


def advance_work(root: Path) -> dict[str, list[str]]:
    """Start eligible feature plans and tasks in dependency order.

    One feature per epic is planned at a time so the Epic Team can incorporate
    each result holistically. Tasks use the configured parallelism cap.
    """

    repo = Path(root).resolve()
    cfg = read_automation_config(repo)
    if not cfg.enabled:
        return {"features": [], "tasks": []}
    # First honor already durable approvals. Merge/review maintenance can take
    # a long time (including network I/O), so it must not gate independent work.
    result = reconcile_approval_dispatch(repo)
    from cascade.task_rollup import retry_pending_task_merges

    retry_pending_task_merges(repo)
    from cascade.completion_reconcile import reconcile_completion_with_prompts

    reconcile_completion_with_prompts(root=repo)
    # Completion may release dependencies in this same tick.
    released = reconcile_approval_dispatch(repo)
    for tier in result:
        result[tier].extend(released[tier])
    return result


def reconcile_approval_dispatch(
    root: Path,
    *,
    on_refusal: Callable[[str, DispatchResult], None] | None = None,
) -> dict[str, list[str]]:
    """Re-evaluate durable approval and dependency gates through canonical dispatch.

    Restart-safe: already-dispatched work is skipped by dispatch law; idempotent
    approval timestamps are not rewritten.
    """

    repo = Path(root).resolve()
    cfg = read_automation_config(repo)
    result: dict[str, list[str]] = {"features": [], "tasks": []}
    if not cfg.enabled:
        return result

    from cascade.feature.readiness import compute_feature_readiness
    from cascade.feature.readiness_evidence import migrate_legacy_approvals, read_dispatch_attempt
    from cascade.stacked_dispatch import plan_feature_dispatch

    board = merged_board(repo)
    migrate_legacy_approvals(board, root=repo)
    view = compute_boss_view(root=repo)
    for feature_id in view.dispatchable_features:
        meta = board.by_id.get(feature_id)
        if meta is None:
            continue
        readiness = compute_feature_readiness(feature_id, root=repo, board=board)
        if readiness is None or "epic_inactive" in readiness.blockers:
            continue
        last = read_dispatch_attempt(feature_id, root=repo)
        if last and last.get("reason_code") == "unsupported_topology":
            # Observe actual refs on each sweep. Only repeat admission (and
            # provider discovery) after the refusal or its evidence changes.
            plan = plan_feature_dispatch(feature_id, meta, board, root=repo)
            if plan.reason == "unsupported_topology" and plan.detail == last.get("detail"):
                continue
        dispatched = dispatch_feature(feature_id, "boss", root=repo)
        if dispatched.ok:
            result["features"].append(feature_id)
            if meta.parent:
                append_event(
                    meta.parent,
                    Event(
                        type="FeaturePlanningStarted",
                        ts=datetime.now(timezone.utc),
                        payload={
                            "feature_id": feature_id,
                            "epic_id": meta.parent,
                            "instruction": "Provide holistic constraints or sequencing input to the Feature Team through the shared plan artifacts and amendment protocol.",
                        },
                        dest=meta.parent,
                    ),
                    root=repo,
                )
        elif dispatched.preflight is not None and on_refusal is not None:
            on_refusal(feature_id, dispatched)

    # Recompute after feature activation because its integration worktree may
    # change the merged board and expose task specs.
    view = compute_boss_view(root=repo)
    for task_id in _stale_parent_failures(view.failed_tasks, board=merged_board(repo), root=repo):
        dispatched = dispatch_task(task_id, "boss", root=repo)
        if dispatched.ok:
            result["tasks"].append(task_id)
        elif dispatched.preflight is not None and on_refusal is not None:
            on_refusal(task_id, dispatched)
        elif dispatched.reason == "cap":
            break

    view = compute_boss_view(root=repo)
    for task_id in view.dispatchable_tasks:
        dispatched = dispatch_task(task_id, "boss", root=repo)
        if dispatched.ok:
            result["tasks"].append(task_id)
        elif dispatched.preflight is not None and on_refusal is not None:
            on_refusal(task_id, dispatched)
        elif dispatched.reason == "cap":
            break
    return result


def _stale_parent_failures(
    failed_tasks: list[str], *, board, root: Path
) -> list[str]:
    """Return failed children whose latest lifecycle event is stale-parent boot.

    This recovery is deterministic: no SWE work ran before the revision guard
    failed.  Other task failures remain with the Feature Team for diagnosis so
    the supervisor cannot loop an unchanged implementation indefinitely.
    """

    recoverable: list[str] = []
    for task_id in failed_tasks:
        meta = board.by_id.get(task_id)
        if meta is None or not meta.parent:
            continue
        events, _ = read_events(meta.parent, 0, root=root)
        latest: str | None = None
        for event in events:
            if event.payload.get("task_id") != task_id:
                continue
            if event.type == "TaskActivated":
                latest = "activated"
            elif event.type == "TaskFailed":
                latest = str(event.payload.get("reason") or "")
        if latest == "stale_parent_rev":
            recoverable.append(task_id)
    return recoverable
