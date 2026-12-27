"""Append-only JSONL queues under docs/_queue/{dest}.jsonl."""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Literal

from cascade.board.lock import projection_lock
from cascade.watchdog.types import Event

OPERATOR_ANSWER_EVENT = "OperatorDecisionAnswered"


def append_event(dest: str, event: Event, *, root: Path | None = None) -> None:
    """Append one event line. Prior lines are not rewritten."""

    repo = _resolve_root(root)
    queue_dest = _safe_dest(dest)
    if event.ts.tzinfo is None or event.ts.utcoffset() is None:
        raise ValueError("event.ts must be timezone-aware")
    stored = Event(
        type=event.type,
        ts=event.ts.astimezone(timezone.utc),
        payload=dict(event.payload),
        dest=queue_dest,
    )
    line = (_encode(stored) + "\n").encode("utf-8")
    path = _queue_path(repo, queue_dest)
    with _process_lock():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("ab") as handle:
            handle.write(line)
            if stored.type == OPERATOR_ANSWER_EVENT:
                handle.flush()
                os.fsync(handle.fileno())


def read_events(
    dest: str,
    after_offset: int,
    *,
    root: Path | None = None,
    operator_answers: Literal["include", "defer", "isolate"] = "include",
) -> tuple[list[Event], int]:
    """Return events after a byte offset, and the offset after the lines consumed.

    Malformed lines are skipped. A trailing partial line is left for the next read.
    The returned offset advances past skipped lines so they are not read again.
    Planning activation can defer operator answers to the owner queue worker.
    Classified delivery isolates each answer in its own checkpointed batch.
    """

    repo = _resolve_root(root)
    queue_dest = _safe_dest(dest)
    path = _queue_path(repo, queue_dest)
    with projection_lock():
        try:
            with path.open("rb") as handle:
                return _decode_stream(handle, after_offset, operator_answers=operator_answers)
        except FileNotFoundError:
            return [], 0


def remove_queue_if_unchanged(
    dest: str,
    *,
    expected_size: int,
    root: Path | None = None,
) -> bool:
    """Remove a fully acknowledged queue without racing a concurrent append.

    Callers first read and process through ``expected_size``.  The shared lock
    makes the size check and unlink atomic with respect to ``append_event``.
    A queue that gained another event is deliberately left intact.
    """

    repo = _resolve_root(root)
    queue_dest = _safe_dest(dest)
    path = _queue_path(repo, queue_dest)
    with _process_lock():
        try:
            if path.stat().st_size != expected_size:
                return False
        except FileNotFoundError:
            return True
        path.unlink()
    return True


def prune_completed_work_queues(*, root: Path | None = None) -> list[str]:
    """Remove queues whose work graph has reached its durable terminal state.

    Active and blocked work queues double as dispatch-authorization evidence,
    so they must not be removed merely because their current events were read.
    A completed Feature also remains live while its merge request is pending,
    and a completed planning team remains live while it owns a routed recovery
    decision. Special feeds (``boss`` and ``war_room``) have their own lifecycle.
    """

    repo = _resolve_root(root)
    queue_dir = repo / "docs" / "_queue"
    if not queue_dir.is_dir():
        return []

    from cascade.board.errors import SchemaError
    from cascade.board.work_ids import tier_of_work_id
    from cascade.workspace.integration_worktree import merged_board

    from cascade.task.action_recovery import pending_recovery_team_ids

    board = merged_board(repo)
    pending_recovery = pending_recovery_team_ids(root=repo)
    removable: list[str] = []
    for path in sorted(queue_dir.glob("*.jsonl")):
        work_id = path.stem
        try:
            tier_of_work_id(work_id)
        except SchemaError:
            continue
        meta = board.by_id.get(work_id)
        if (
            meta is None
            or meta.status != "completed"
            or meta.path.parent.name != "3_completed"
        ):
            continue
        if meta.tier == "epic":
            from cascade.workspace.integration_worktree import get_integration_worktree

            if get_integration_worktree(repo, "epic", work_id) is not None:
                # FeatureCompleted events still prove child integration until
                # the parent close review lands and the Epic checkout retires.
                continue
        if meta.tier == "feature":
            from cascade.review import feature_review_pending

            if feature_review_pending(work_id, root=repo):
                continue
        if work_id in pending_recovery:
            continue
        removable.append(work_id)

    removed: list[str] = []
    with _process_lock():
        # Recheck under the unlink lock so a concurrently routed recovery cannot
        # lose the queue that authorized its owning-team turn.
        pending_recovery = pending_recovery_team_ids(root=repo)
        for work_id in removable:
            if work_id in pending_recovery:
                continue
            path = _queue_path(repo, work_id)
            try:
                path.unlink()
            except FileNotFoundError:
                continue
            removed.append(work_id)
    return removed


def _queue_path(root: Path, dest: str) -> Path:
    return root / "docs" / "_queue" / f"{dest}.jsonl"


def _resolve_root(root: Path | None) -> Path:
    # Queue primitives are exported while the watchdog package initializes.
    # Delay the board package import so a clean spawned worker cannot re-enter
    # the half-initialized watchdog through workspace/comment modules.
    from cascade.board.context import resolve_root

    return resolve_root(root)


@contextmanager
def _process_lock():
    from cascade.watchdog.lock import process_lock

    with process_lock:
        yield


def _safe_dest(dest: str) -> str:
    if not isinstance(dest, str) or not dest or dest in {".", ".."}:
        raise ValueError(f"invalid queue dest: {dest!r}")
    if any(sep in dest for sep in ("/", "\\", "\x00")):
        raise ValueError(f"invalid queue dest: {dest!r}")
    if Path(dest).name != dest:
        raise ValueError(f"invalid queue dest: {dest!r}")
    return dest


def _encode(event: Event) -> str:
    payload = {
        "type": event.type,
        "ts": event.ts.astimezone(timezone.utc).isoformat(),
        "payload": event.payload,
        "dest": event.dest,
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _decode_stream(
    handle: BinaryIO, after_offset: int, *, operator_answers: Literal["include", "defer", "isolate"] = "include",
) -> tuple[list[Event], int]:
    """Read complete lines from a byte cursor without loading its acknowledged prefix."""

    handle.seek(0, 2)
    size = handle.tell()
    if after_offset < 0:
        after_offset = 0
    if after_offset > size:
        after_offset = 0
    start = after_offset
    if start > 0:
        handle.seek(start - 1)
        if handle.read(1) != b"\n":
            handle.seek(start)
            skipped = handle.readline(size - start)
            if not skipped.endswith(b"\n"):
                return [], start
            start = handle.tell()
    handle.seek(start)
    events: list[Event] = []
    position = start
    while position < size:
        raw = handle.readline(size - position)
        if not raw.endswith(b"\n"):
            break
        start_of_line = position
        position = handle.tell()
        raw = raw[:-1]
        if not raw.strip():
            continue
        try:
            event = _decode_line(raw)
        except (ValueError, TypeError, json.JSONDecodeError, UnicodeError):
            continue
        if event.type == OPERATOR_ANSWER_EVENT and operator_answers != "include":
            if events or operator_answers == "defer":
                return events, start_of_line
            return [event], position
        events.append(event)
    return events, position


def _decode_line(raw: bytes) -> Event:
    loaded = json.loads(raw.decode("utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError("event must be an object")
    event_type = loaded.get("type")
    dest = loaded.get("dest")
    payload = loaded.get("payload")
    stamp = loaded.get("ts")
    if not isinstance(event_type, str) or not isinstance(dest, str) or not isinstance(stamp, str):
        raise ValueError("event fields missing")
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    ts = datetime.fromisoformat(stamp)
    if ts.tzinfo is None or ts.utcoffset() is None:
        raise ValueError("event.ts must be timezone-aware")
    return Event(type=event_type, ts=ts, payload=payload, dest=dest)
