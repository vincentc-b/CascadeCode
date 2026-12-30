"""Watchdog maintenance for in-flight SWE turn progress stalls (feat_012_004)."""

from __future__ import annotations

import contextvars
import hashlib
import json
import time
from datetime import datetime, timezone
from contextlib import contextmanager
from collections.abc import Iterator
from pathlib import Path

from cascade.agent.errors import ProviderBudgetRefusedError
from cascade.agent.turn_registry import LiveTurn, get_live_turn
from cascade.task.execution import (
    clear_in_flight_turn,
    patch_in_flight_turn,
    read_in_flight_turn,
    record_stage_observation,
    running_tasks_with_in_flight_turns,
)
from cascade.workspace.stall_recovery import handle_expired_stall_episode
from cascade.workspace.turn_progress import (
    TurnTransportLiveness,
    UsefulProgressEvidence,
    checkpoint_content_fingerprint,
    observe_turn_progress,
    task_worktree_content_fingerprint,
)

_tool_activity: contextvars.ContextVar[dict | None] = contextvars.ContextVar("swe_tool_activity", default=None)


def current_tool_activity() -> dict | None:
    return _tool_activity.get()


_current_swe_task: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "_current_swe_task",
    default=None,
)
_current_swe_task_root: contextvars.ContextVar[Path | None] = contextvars.ContextVar(
    "_current_swe_task_root",
    default=None,
)


def reset_in_flight_turn_watchdog_for_tests() -> None:
    """Clear task binding context (tests only)."""

    _current_swe_task.set(None)
    _current_swe_task_root.set(None)


def _active_repo(root: Path | None = None) -> Path:
    from cascade.board.context import resolve_root

    if root is not None:
        return Path(root).resolve()
    bound = _current_swe_task_root.get()
    if bound is not None:
        return bound
    return resolve_root(None)


def current_swe_task_binding() -> tuple[str, Path, int, str] | None:
    """Return the active Task attempt identity for local instrumentation only."""

    task_id = _current_swe_task.get()
    if task_id is None:
        return None
    repo = _active_repo()
    row = read_in_flight_turn(task_id, root=repo) or {}
    attempt = int(row.get("attempt") or 0)
    attempt_id = str(row.get("attempt_id") or "")
    if not attempt or not attempt_id:
        return None
    return task_id, repo, attempt, attempt_id


@contextmanager
def swe_task_turn_context(
    task_id: str,
    *,
    provider: str,
    model_id: str,
    root: Path,
    reasoning_level: str | None = None,
    flex_mode: bool = False,
) -> Iterator[dict]:
    """Mark the current asyncio SWE invoke as belonging to ``task_id``."""

    started_ns = time.monotonic_ns()
    from cascade.task.execution import execution_view

    execution = execution_view(task_id, root=root) or {}
    activity = {"started_ns": started_ns, "started_at": datetime.now(timezone.utc).isoformat()}
    token = _current_swe_task.set(task_id)
    root_token = _current_swe_task_root.set(Path(root).resolve())
    patch_in_flight_turn(
        task_id,
        {
            **activity,
            "tool_reporting": False,
            "last_tool_at": None,
            "attempt": execution.get("attempt"),
            "attempt_id": execution.get("attempt_id"),
            "provider": provider,
            "model_id": model_id,
            "provider_configuration_fingerprint": hashlib.sha256(
                json.dumps(
                    {
                        "provider": provider,
                        "model_id": model_id,
                        "reasoning_level": reasoning_level,
                        "flex_mode": flex_mode,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode("utf-8")
            ).hexdigest(),
            "provider_events": 0,
            "completed_tool_calls": 0,
            "transport_connected": False,
            "pending_provider_await": False,
        },
        root=root,
    )
    activity_token = _tool_activity.set(activity)
    try:
        yield activity
    except ProviderBudgetRefusedError:
        activity["launch_refused"] = True
        raise
    finally:
        _tool_activity.reset(activity_token)
        _current_swe_task.reset(token)
        _current_swe_task_root.reset(root_token)
        clear_in_flight_turn(task_id, root=root, started_ns=started_ns, activity=activity)


def notify_turn_registered(live: LiveTurn) -> None:
    """Bind a newly registered live turn to the active SWE task, when set."""

    task_id = _current_swe_task.get()
    if task_id is None or live.role != "swe":
        return
    repo = _active_repo()
    row = read_in_flight_turn(task_id, root=repo) or {}
    patch_in_flight_turn(
        task_id,
        {
            "turn_id": live.turn_id,
            "provider": row.get("provider"),
            "model_id": row.get("model_id"),
        },
        root=repo,
    )


def mark_provider_transport_active(*, root: Path | None = None) -> None:
    """Record connected provider transport with a pending await (not useful progress)."""

    repo = _active_repo(root)
    task_id = _current_swe_task.get()
    if task_id is None:
        return
    patch_in_flight_turn(
        task_id,
        {
            "transport_connected": True,
            "pending_provider_await": True,
            "provider_wait_started_ns": time.monotonic_ns(),
        },
        root=repo,
    )


def clear_provider_transport(*, root: Path | None = None) -> None:
    repo = _active_repo(root)
    task_id = _current_swe_task.get()
    if task_id is None:
        return
    row = read_in_flight_turn(task_id, root=repo) or {}
    started_ns = row.get("provider_wait_started_ns")
    patch_in_flight_turn(
        task_id,
        {
            "transport_connected": False,
            "pending_provider_await": False,
            "provider_wait_started_ns": None,
        },
        root=repo,
    )
    if isinstance(started_ns, int):
        record_stage_observation(
            task_id,
            "provider_outside_tools",
            root=repo,
            source="cascade.workspace.in_flight_turn_watchdog.clear_provider_transport",
            quality="measured",
            overlap_group="swe_session",
            elapsed_seconds=max(0, time.monotonic_ns() - started_ns) / 1e9,
            expected_attempt=int(row.get("attempt") or 0),
            expected_attempt_id=str(row.get("attempt_id") or ""),
        )


def record_provider_event(task_id: str, *, root: Path) -> None:
    row = read_in_flight_turn(task_id, root=root) or {}
    patch_in_flight_turn(
        task_id,
        {"provider_events": int(row.get("provider_events") or 0) + 1},
        root=root,
    )


def record_completed_tool_call(task_id: str, *, root: Path) -> None:
    row = read_in_flight_turn(task_id, root=root) or {}
    patch_in_flight_turn(
        task_id,
        {"completed_tool_calls": int(row.get("completed_tool_calls") or 0) + 1},
        root=root,
    )
    record_stage_observation(
        task_id,
        "tool_command",
        root=root,
        source="cascade.workspace.in_flight_turn_watchdog.record_completed_tool_call",
        quality="unknown",
        overlap_group="swe_session",
        elapsed_seconds=None,
        reason="provider_reported_completion_without_timing",
        expected_attempt=int(row.get("attempt") or 0),
        expected_attempt_id=str(row.get("attempt_id") or ""),
    )


def maintain_in_flight_turn_progress(root: Path) -> None:
    """Observe running SWE turns and handle bounded no-progress expiry."""

    repo = Path(root).resolve()
    for task_id, row in running_tasks_with_in_flight_turns(repo):
        turn_id = str(row.get("turn_id") or "")
        if not turn_id:
            continue
        provider = str(row.get("provider") or "cursor")
        model_id = row.get("model_id")
        model_text = str(model_id) if model_id is not None else None

        evidence = UsefulProgressEvidence(
            provider_events=int(row.get("provider_events") or 0),
            completed_tool_calls=int(row.get("completed_tool_calls") or 0),
            checkpoint_fingerprint=checkpoint_content_fingerprint(task_id, root=repo),
            worktree_fingerprint=task_worktree_content_fingerprint(task_id, root=repo),
        )
        live = get_live_turn(turn_id)
        transport = TurnTransportLiveness(
            transport_connected=bool(row.get("transport_connected")),
            pending_provider_await=bool(row.get("pending_provider_await")),
            process_alive=live is not None,
            lease_renewed=False,
        )
        observation = observe_turn_progress(
            turn_id,
            evidence=evidence,
            transport=transport,
            root=repo,
        )
        if observation.state != "no_progress_deadline_exceeded":
            continue
        handle_expired_stall_episode(
            observation,
            task_id=task_id,
            provider=provider,
            model_id=model_text,
            root=repo,
        )
