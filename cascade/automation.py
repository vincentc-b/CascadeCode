"""Dependency-aware, no-click progression between human approval boundaries."""

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Collection

from cascade.board.errors import GitError
from cascade.board.paths import column_for_status
from cascade.boss.view import compute_boss_view
from cascade.watchdog.config import AutomationConfig, read_automation_config
from cascade.watchdog.dispatch import dispatch_feature, dispatch_task
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import DispatchResult, Event
from cascade.workspace.integration_worktree import merged_board
from cascade.workspace.trunk import resolve_product_trunk
from cascade.workspace.errors import WorkspaceError

_last_remote_poll: dict[str, float] = {}


@dataclass
class _ReviewSchedule:
    checked: dict[str, float] = field(default_factory=dict)
    routes: dict[str, tuple] = field(default_factory=dict)
    heads: dict[str, str] = field(default_factory=dict)
    merge_recheck: set[str] = field(default_factory=set)
    next_probe: float = 0
    next_history: float = 0
    next_maintenance: float = 0


_last_review_poll: dict[str, _ReviewSchedule] = {}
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


def _branch_heads(root: Path, remote: str, branches: set[str]) -> dict[str, str] | None:
    """One Git advertisement for all open routes. It grants no review authority."""
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--heads", "--", remote, *sorted(f"refs/heads/{b}" for b in branches)],
            cwd=root, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            capture_output=True, text=True, timeout=10, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {ref.removeprefix("refs/heads/"): sha for sha, ref in
            (line.split("\t", 1) for line in result.stdout.splitlines() if "\t" in line)}


def _due_reviews(root: Path, cfg: AutomationConfig, now: float, schedule: _ReviewSchedule) -> set[str] | None:
    """Wake affected PRs on a publication, accepted merge or remote ref change."""
    from cascade.review import _load, review_poll_interval, review_poll_state
    from cascade.workspace.integration_worktree import locate_trunk

    records = {k: v for k, v in _load(locate_trunk(root)).items() if isinstance(v, dict)}
    live = {key: row for key, row in records.items()
            if not row.get("closed") and row.get("stage") != "completed"}
    pending = {key for key, row in records.items() if key not in live and row.get("kind") == "epic_close"
               and (row.get("post_merge_ci") or {}).get("state") == "pending"}
    routes = {key: tuple(row.get(name) for name in (
        "source_branch", "target_branch", "source_head", "current_generation",
        "accepted_merge_sha", "closed", "stage",
    )) for key, row in records.items()}
    changed = {branch for key, route in routes.items()
               if key in schedule.routes and route != schedule.routes[key] and key not in live
               for branch in route[:2] if branch}

    branches = {branch for key in live for branch in routes[key][:2] if branch}
    due = set()
    if branches and now >= schedule.next_probe:
        # Git may advertise the merge before the forge marks the PR merged.
        # Give still-open Epics one more observation, then resume normal cadence.
        due.update(schedule.merge_recheck.intersection(live))
        schedule.merge_recheck.clear()
        # While an Epic PR is open, a single Git advertisement catches a
        # target update on the normal automation tick without polling the API.
        epic_open = any(row.get("kind") == "epic_close" for row in live.values())
        schedule.next_probe = now + (cfg.poll_seconds if epic_open else max(60, cfg.poll_seconds))
        heads = _branch_heads(root, cfg.remote, branches)
        if heads is not None:
            moved = {b for b in branches if b in schedule.heads and schedule.heads[b] != heads.get(b, "")}
            changed.update(moved)
            for key, row in live.items():
                target = row.get("target_branch")
                if row.get("kind") != "epic_close" or not target:
                    continue
                if target in moved:
                    schedule.merge_recheck.add(key)
                elif target not in schedule.heads and key in schedule.routes:
                    # A failed initial Git probe left no baseline.
                    due.add(key)
            schedule.heads = {b: heads.get(b, "") for b in branches}

    history = now >= schedule.next_history
    if history:
        schedule.next_history = now + review_poll_interval(root, cfg.poll_seconds, records=records, state="terminal")
    for key in live.keys() | pending:
        cadence = review_poll_interval(
            root, cfg.poll_seconds, records=records, state=review_poll_state(records[key]),
        )
        if (key in due or routes[key] != schedule.routes.get(key)
                or (key in live and changed.intersection(routes[key][:2]))
                or now - schedule.checked.get(key, -float("inf")) >= cadence):
            due.add(key)
            schedule.checked[key] = now
    schedule.routes = routes
    if history:
        due.update(records.keys() - live.keys())
    return None if len(due) == len(records) else due


def wake_selected_review(
    root: Path, owner_id: str, record: dict[str, object], snapshot: dict[str, object],
) -> dict[str, list[str]]:
    """Consume a normalized Merge or Recheck result against its registry snapshot."""
    from cascade.completion_reconcile import reconcile_completion_with_prompts
    from cascade.review import _completion_identity, _load, _observe_review_state
    from cascade.workspace.integration_worktree import locate_trunk

    trunk = locate_trunk(root)
    empty = {"features": [], "epics": []}
    current = _load(trunk).get(owner_id)
    if not isinstance(current, dict) or not current or snapshot.get("state") not in ("merged", "closed"):
        return empty
    if not record or any(record.get(key) != current.get(key) for key in (
        "kind", "source_branch", "target_branch", "url", "review_url",
    )):
        return empty
    if current != record:
        # Epic verification versions the observation itself. Only a verified
        # receipt for this exact observation may resume interrupted retirement.
        if snapshot.get("state") != "merged":
            return empty
        if current.get("kind") == "epic_close":
            from cascade.review import _epic_merge_observation, epic_review_snapshot_from_record

            receipt = epic_review_snapshot_from_record(current)
            if not receipt or not receipt.verified_closure or not receipt.observation_identity:
                return empty
            if _epic_merge_observation(receipt, snapshot).get("observation_identity") != receipt.observation_identity:
                return empty
            if record.get("current_generation") != receipt.generation - 1:
                return empty
        elif (
            current.get("current_generation") != record.get("current_generation")
            or current.get("source_head") != record.get("source_head")
            or current.get("completion_receipt") != _completion_identity(current)
            or not snapshot.get("merge_sha")
            or current.get("accepted_merge_sha") != snapshot["merge_sha"]
        ):
            return empty
    url = current.get("review_url") or current.get("url")
    if not url or snapshot.get("url") != url or any(
        not current.get(key) or snapshot.get(key) != current[key]
        for key in ("source_branch", "target_branch")
    ):
        return empty
    if current.get("kind") == "epic_close" and snapshot.get("state") == "closed":
        from cascade.review import refresh_epic_review_snapshot

        refresh_epic_review_snapshot(owner_id, root=trunk, observed_review=(current, snapshot))
        return empty
    if current.get("kind") != "epic_close":
        expected = current
        _observe_review_state(owner_id, expected, snapshot, root=trunk)
        current = _load(trunk).get(owner_id)
        if not current or current != {**expected, "observed_review_state": snapshot.get("state")}:
            return empty
    if snapshot.get("state") != "merged":
        return empty
    return reconcile_completion_with_prompts(
        root=trunk, owner_id=owner_id, observed={owner_id: (current, snapshot)},
    )


def poll_reviews(root: Path) -> bool:
    """Run one completion pass for due reviews and local work. Return false on idle ticks."""
    cfg = read_automation_config(root)
    if not cfg.enabled:
        return False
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
    from cascade.review import poll_feature_reviews
    from cascade.review_health import reconcile_open_review_health
    from cascade.completion_reconcile import reconcile_completion_with_prompts

    schedule = _last_review_poll.setdefault(key, _ReviewSchedule())
    due = _due_reviews(root, cfg, now, schedule)
    idle = (due == set() or not schedule.routes) and now < schedule.next_maintenance
    if idle:
        local = unpublished_features(root, schedule.routes)
        if not local:
            return False
        reconcile_completion_with_prompts(root=root, review_ids=local)
        return True

    schedule.next_maintenance = now + (max(300, cfg.poll_seconds) if schedule.routes else cfg.poll_seconds)
    observed = {}
    try:
        observed = poll_feature_reviews(root) if due is None else poll_feature_reviews(root, due)
    except (GitError, OSError, WorkspaceError, ValueError):
        pass
    # An unrestricted sweep already covers unpublished Features. On a partial
    # pass, expand only completion. Forge health still observes just due PRs.
    health = {"observed": observed} if observed else {}
    completion = health.copy()
    if due is not None:
        health["review_ids"] = due
        completion["review_ids"] = due | unpublished_features(root, schedule.routes)
    for action in (
        lambda: reconcile_open_review_health(root, **health),
        lambda: reconcile_completion_with_prompts(root=root, **completion),
        lambda: reconcile_team_delivery(root, planning_only=False),
    ):
        try:
            action()
        except (GitError, OSError, WorkspaceError, ValueError):
            continue
    return True


def unpublished_features(root: Path, registered: Collection[str]) -> set[str]:
    """Nominate local Features for rollup without polling their siblings."""
    board = merged_board(root)
    candidates = {
        row.id for row in board.by_id.values()
        if row.tier == "feature" and row.status == "active" and row.id not in registered
    }
    finished = set()
    for task in board.by_id.values():
        if task.tier != "task" or task.parent not in candidates:
            continue
        if task.status == "completed":
            finished.add(task.parent)
        elif task.status != "cancelled":
            candidates.discard(task.parent)
    return candidates & finished


def advance_work(root: Path) -> dict[str, list[str]]:
    """Start eligible feature plans and tasks in dependency order.

    Stacked Features can start independently. Serial mode waits for sibling
    integration. Tasks use the configured parallelism cap.
    """

    repo = Path(root).resolve()
    cfg = read_automation_config(repo)
    if not cfg.enabled:
        return {"features": [], "tasks": []}
    # First honor already durable approvals. Merge/review maintenance can take
    # a long time (including network I/O), so it must not gate independent work.
    result = reconcile_approval_dispatch(repo)
    from cascade.task_rollup import retry_pending_task_merges

    merged = retry_pending_task_merges(repo)
    maintained = poll_reviews(repo)
    if merged or maintained:
        # Completion may release dependencies in this same tick.
        released = reconcile_approval_dispatch(repo)
        for tier in result:
            result[tier].extend(released[tier])
    return result


def reconcile_approval_dispatch(
    root: Path,
    *,
    completed_feature: str | None = None,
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

    from cascade.feature.readiness_evidence import migrate_legacy_approvals, read_dispatch_attempt
    from cascade.stacked_dispatch import plan_feature_dispatch

    board = merged_board(repo)
    if not completed_feature:
        migrate_legacy_approvals(board, root=repo)
    view = compute_boss_view(root=repo, board=board)
    for feature_id in view.dispatchable_features:
        meta = board.by_id.get(feature_id)
        if meta is None or (completed_feature and completed_feature not in meta.depends_on):
            continue
        parent = board.by_id.get(meta.parent)
        if parent is None or parent.path.parent.name != "2_active":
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

    if completed_feature:
        return result

    # Recompute after feature activation because its integration worktree may
    # change the merged board and expose task specs.
    if result["features"]:
        board = merged_board(repo)
        view = compute_boss_view(root=repo, board=board)
    retries = _stale_parent_failures(view.failed_tasks, board=board, root=repo)
    for task_id in [*retries, *view.dispatchable_tasks]:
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
