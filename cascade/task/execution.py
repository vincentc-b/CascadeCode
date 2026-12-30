"""Durable operational health for Task executions.

Board frontmatter remains lifecycle truth.  This sidecar only records whether the
local worker that owns an active Task is queued, alive, or finished.
"""

from __future__ import annotations

import json
import os
import re
import stat
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal, Mapping

from cascade.board_changes import board_changed
from cascade.board.context import resolve_root
from cascade.task.lifecycle_lock import (
    lifecycle_root,
    task_lifecycle_lock,
    task_lifecycle_read_lock,
)

ExecutionPhase = Literal[
    "queued", "running", "repair_blocked", "reviewing", "awaiting_merge", "merge_blocked", "terminal"
]
ExecutionOutcome = Literal["succeeded", "failed"]
StageQuality = Literal["measured", "estimated", "unknown"]
DEFAULT_STALE_AFTER = timedelta(minutes=2)
MAX_STAGE_OBSERVATIONS = 64
MAX_DISPATCH_OBSERVATIONS = 16
MAX_ATTEMPT_HISTORY = 16
MAX_VALIDATION_RECEIPTS = 32
JOURNEY_OBSERVATIONS_ENV = "CASCADE_TASK_JOURNEY_OBSERVATIONS"
JOURNEY_STAGES = frozenset(
    {
        "eligibility", "queue_recovery", "session", "provider_turn",
        "provider_outside_tools", "tool_command", "validation_setup",
        "validation", "git", "review_merge_wait", "render",
        "wrapper_persistence",
    }
)
_SOURCE_REFERENCE = re.compile(r"^cascade(?:\.[a-zA-Z_][a-zA-Z0-9_]*)+$")
_SAFE_REFERENCE = re.compile(r"^[a-zA-Z0-9_.:/-]{1,240}$")
# A validation miss gets two corrective turns before the third miss fails.
MAX_VALIDATION_FAILURES = 3


class ExecutionStoreUnavailable(RuntimeError):
    """The canonical execution ledger exists but cannot be read safely."""


def admit_validation_operation(
    task_id: str,
    *,
    root: Path,
    fingerprint: str,
    identity: Mapping[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Reuse, join, or reserve one exact validation operation atomically.

    Only a complete settled pass is reusable.  A live operation is joined, and
    a dead owner is recorded as interrupted before the bounded retry policy is
    applied.  The complete identity is retained beside its fingerprint so a
    digest collision or legacy/incomplete row cannot authorize reuse.
    """

    repo = resolve_root(root)
    canonical_identity = json.loads(
        json.dumps(dict(identity), sort_keys=True, separators=(",", ":"))
    )
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {"task_id": task_id}))
        receipts = [
            dict(item) for item in record.get("validation_receipts", [])
            if isinstance(item, dict)
        ]
        matching = [
            item for item in receipts
            if item.get("fingerprint") == fingerprint
            and item.get("identity") == canonical_identity
        ]
        for item in reversed(matching):
            if item.get("status") == "passed" and _complete_validation_result(
                item.get("result"), canonical_identity,
            ):
                return "reuse", item
            if item.get("status") != "running":
                continue
            owner_pid = item.get("owner_pid")
            owner_token = item.get("owner_start_token")
            if (
                isinstance(owner_pid, int)
                and _pid_is_alive(owner_pid)
                and (owner_token is None or _process_start_token(owner_pid) == owner_token)
            ):
                return "join", item
            item.update(status="interrupted", finished_at=_iso(_now()), result=None)
            break

        attempts = sum(
            1 for item in matching
            if item.get("status") not in {"passed", "ineligible"}
        )
        if attempts >= MAX_VALIDATION_FAILURES:
            return "refused", {
                "exit_code": 1,
                "output": "Validation retry policy exhausted for an orphaned exact operation.",
                "reason": "validation_retry_exhausted",
            }
        operation = {
            "version": 1,
            "operation_id": uuid.uuid4().hex,
            "fingerprint": fingerprint,
            "identity": canonical_identity,
            "status": "running",
            "created_at": _iso(_now()),
            "finished_at": None,
            "owner_pid": os.getpid(),
            "owner_start_token": _process_start_token(os.getpid()),
            "result": None,
        }
        receipts.append(operation)
        record["validation_receipts"] = receipts[-MAX_VALIDATION_RECEIPTS:]
        records[task_id] = record
        _write(repo, records)
        return "run", operation


def validation_operation_result(
    task_id: str, operation_id: str, *, root: Path
) -> dict[str, Any] | None:
    """Read a joined operation only after it reaches a terminal state."""

    repo = resolve_root(root)
    with task_lifecycle_read_lock(root=repo):
        record = _read(repo).get(task_id, {})
        for item in record.get("validation_receipts", []):
            if not isinstance(item, dict) or item.get("operation_id") != operation_id:
                continue
            if item.get("status") == "running":
                return None
            result = item.get("result")
            if isinstance(result, dict) and (
                item.get("status") != "passed"
                or _complete_validation_result(result, item.get("identity"))
            ):
                return dict(result)
            return {
                "exit_code": 1,
                "output": "Joined validation did not settle a complete result.",
                "reason": "validation_incomplete",
            }
    return {
        "exit_code": 1,
        "output": "Joined validation receipt is unavailable.",
        "reason": "validation_receipt_unavailable",
    }


def settle_validation_operation(
    task_id: str,
    operation_id: str,
    *,
    root: Path,
    status: str,
    result: Mapping[str, Any] | None,
) -> bool:
    """Atomically settle the exact live receipt; late completions lose."""

    if status not in {"passed", "failed", "timed_out", "interrupted", "ineligible"}:
        raise ValueError("invalid validation operation status")
    repo = resolve_root(root)
    safe_result = (
        json.loads(json.dumps(dict(result), sort_keys=True, separators=(",", ":")))
        if result is not None else None
    )
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None:
            return False
        receipts = record.get("validation_receipts", [])
        for item in receipts:
            if not isinstance(item, dict) or item.get("operation_id") != operation_id:
                continue
            if item.get("status") != "running":
                return False
            if status == "passed" and not _complete_validation_result(
                safe_result, item.get("identity"),
            ):
                status = "failed"
            item.update(status=status, finished_at=_iso(_now()), result=safe_result)
            _write(repo, records)
            return True
        return False


def _complete_validation_result(result: object, identity: object) -> bool:
    """Require the ordinary green result and exact final-validation pair."""

    if not isinstance(result, dict) or result.get("exit_code") != 0:
        return False
    pair = result.get("final_validation")
    if not isinstance(pair, dict) or not isinstance(identity, dict):
        return False
    source = identity.get("source")
    if not isinstance(source, dict):
        return False
    expected = {
        "task_id": identity.get("task_id"),
        "deliverable_sha": source.get("commit"),
        "feature_base_sha": identity.get("feature_base_sha"),
    }
    return all(isinstance(value, str) and value for value in expected.values()) and pair == expected


def journey_observations_enabled(
    environ: Mapping[str, str] | None = None,
) -> bool:
    """Return whether additive journey observations are enabled for this process.

    The default and explicit ``enabled`` value retain production behavior.  The
    explicit ``disabled`` value is reserved for matched overhead measurement;
    it does not alter lifecycle, authorization, delivery, or attempt identity.
    """

    values = os.environ if environ is None else environ
    return values.get(JOURNEY_OBSERVATIONS_ENV, "enabled").strip().lower() != "disabled"


def _path(root: Path) -> Path:
    return lifecycle_root(root) / ".cascade" / "executions.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _bounded_append(rows: object, row: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    retained = [dict(item) for item in rows if isinstance(item, dict)] if isinstance(rows, list) else []
    retained.append(row)
    return retained[-limit:]


def _bounded_stage_append(rows: object, row: dict[str, Any]) -> list[dict[str, Any]]:
    """Bound detail while retaining one anchor for every observed journey stage."""

    retained = (
        [dict(item) for item in rows if isinstance(item, dict)]
        if isinstance(rows, list)
        else []
    )
    retained.append(row)
    if len(retained) <= MAX_STAGE_OBSERVATIONS:
        return retained
    anchor_indexes: set[int] = set()
    anchored_stages: set[str] = set()
    for index, item in enumerate(retained):
        stage = item.get("stage")
        if isinstance(stage, str) and stage not in anchored_stages:
            anchored_stages.add(stage)
            anchor_indexes.add(index)
    detail_limit = MAX_STAGE_OBSERVATIONS - len(anchor_indexes)
    detail_indexes = [
        index for index in range(len(retained)) if index not in anchor_indexes
    ][-max(0, detail_limit):]
    keep = anchor_indexes | set(detail_indexes)
    return [item for index, item in enumerate(retained) if index in keep]


def _update_stage_aggregate(record: dict[str, Any], row: dict[str, Any]) -> None:
    """Keep one bounded, non-additive-across-stages summary per journey stage."""

    stage = str(row["stage"])
    aggregates = dict(record.get("stage_aggregates") or {})
    aggregate = dict(aggregates.get(stage) or {})
    aggregate["observation_count"] = int(aggregate.get("observation_count") or 0) + 1
    quality = str(row["quality"])
    quality_counts = dict(aggregate.get("quality_counts") or {})
    quality_counts[quality] = int(quality_counts.get(quality) or 0) + 1
    aggregate["quality_counts"] = quality_counts
    overlap_groups = list(aggregate.get("overlap_groups") or [])
    overlap_group = str(row["overlap_group"])
    if overlap_group not in overlap_groups:
        overlap_groups.append(overlap_group)
    aggregate["overlap_groups"] = overlap_groups[:8]
    aggregates[stage] = aggregate
    record["stage_aggregates"] = aggregates


def _append_stage_row(record: dict[str, Any], row: dict[str, Any]) -> None:
    if not journey_observations_enabled():
        return
    record["stage_observations"] = _bounded_stage_append(
        record.get("stage_observations"), row
    )
    _update_stage_aggregate(record, row)


def _replace_stage_aggregate(
    record: dict[str, Any], previous: dict[str, Any], replacement: dict[str, Any]
) -> None:
    """Adjust one summary without rebuilding it from bounded detail rows."""

    stage = str(replacement["stage"])
    aggregates = dict(record.get("stage_aggregates") or {})
    aggregate = dict(aggregates.get(stage) or {})
    if not aggregate:
        _update_stage_aggregate(record, replacement)
        return
    quality_counts = dict(aggregate.get("quality_counts") or {})
    previous_quality = str(previous["quality"])
    replacement_quality = str(replacement["quality"])
    if previous_quality != replacement_quality:
        remaining = int(quality_counts.get(previous_quality) or 0) - 1
        if remaining > 0:
            quality_counts[previous_quality] = remaining
        else:
            quality_counts.pop(previous_quality, None)
        quality_counts[replacement_quality] = (
            int(quality_counts.get(replacement_quality) or 0) + 1
        )
    aggregate["quality_counts"] = quality_counts
    aggregates[stage] = aggregate
    record["stage_aggregates"] = aggregates


def _stage_row(
    stage: str, *, source: str, quality: StageQuality, overlap_group: str,
    elapsed_seconds: float | None, started_at: datetime | None = None,
    finished_at: datetime | None = None, reason: str | None = None,
    owner: str | None = None, next_action: str | None = None,
    fingerprint: str | None = None,
) -> dict[str, Any]:
    """Build a small observation without accepting prompts, output, or arbitrary facts."""

    if stage not in JOURNEY_STAGES:
        raise ValueError("invalid journey stage")
    if not _SOURCE_REFERENCE.fullmatch(source):
        raise ValueError("stage source must be a code-symbol reference")
    if quality not in {"measured", "estimated", "unknown"}:
        raise ValueError("invalid stage observation quality")
    if not _SAFE_REFERENCE.fullmatch(overlap_group):
        raise ValueError("overlap group must be a compact reference")
    if quality == "unknown":
        elapsed_seconds = None
    elif elapsed_seconds is None or elapsed_seconds < 0:
        raise ValueError("measured and estimated observations require non-negative elapsed time")
    row: dict[str, Any] = {
        "stage": stage, "source": source, "quality": quality,
        "overlap_group": overlap_group,
        "elapsed_seconds": None if elapsed_seconds is None else round(elapsed_seconds, 6),
    }
    for key, value in (("reason", reason), ("owner", owner),
                       ("next_action", next_action), ("fingerprint", fingerprint)):
        if value is not None and _SAFE_REFERENCE.fullmatch(str(value)):
            row[key] = str(value)
    if started_at is not None:
        row["started_at"] = _iso(started_at)
    if finished_at is not None:
        row["finished_at"] = _iso(finished_at)
    return row


def _wall_elapsed(started: object, finished: datetime) -> float | None:
    try:
        value = datetime.fromisoformat(str(started))
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return max(0.0, (finished - value).total_seconds())
    except (TypeError, ValueError):
        return None


def _append_record_stage(record: dict[str, Any], stage: str, *, source: str,
                         quality: StageQuality, overlap_group: str,
                         elapsed_seconds: float | None, reason: str | None = None,
                         fingerprint: str | None = None) -> None:
    if not journey_observations_enabled() or not record.get("attempt_id"):
        return
    row = _stage_row(stage, source=source, quality=quality,
                     overlap_group=overlap_group, elapsed_seconds=elapsed_seconds,
                     reason=reason, fingerprint=fingerprint)
    row.update(attempt=int(record.get("attempt") or 1), attempt_id=record["attempt_id"])
    _append_stage_row(record, row)


def record_dispatch_observation(task_id: str, *, root: Path, elapsed_seconds: float,
                                eligible: bool, reason: str | None = None,
                                owner: str = "watchdog") -> None:
    """Retain bounded pre-attempt eligibility evidence without creating an attempt."""

    if not journey_observations_enabled():
        return
    repo = resolve_root(root)
    row = _stage_row(
        "eligibility", source="cascade.watchdog.dispatch.dispatch_task",
        quality="measured", overlap_group="dispatch",
        elapsed_seconds=max(0.0, elapsed_seconds),
        reason=None if eligible else (reason or "refused"), owner=owner,
        next_action=None if eligible else "resolve_dispatch_refusal",
    )
    row.update(eligible=eligible, observed_at=_iso(_now()))
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {"task_id": task_id}))
        record["dispatch_observations"] = _bounded_append(
            record.get("dispatch_observations"), row, MAX_DISPATCH_OBSERVATIONS
        )
        records[task_id] = record
        _write(repo, records)


def record_stage_observation(
    task_id: str, stage: str, *, root: Path, source: str,
    quality: StageQuality, overlap_group: str, elapsed_seconds: float | None,
    expected_attempt: int | None = None, expected_attempt_id: str | None = None,
    started_at: datetime | None = None, finished_at: datetime | None = None,
    reason: str | None = None, owner: str | None = None,
    next_action: str | None = None, fingerprint: str | None = None,
) -> bool:
    """Append one bounded observation only while its immutable attempt still owns it."""

    if not journey_observations_enabled():
        return False
    repo = resolve_root(root)
    row = _stage_row(stage, source=source, quality=quality,
                     overlap_group=overlap_group, elapsed_seconds=elapsed_seconds,
                     started_at=started_at, finished_at=finished_at, reason=reason,
                     owner=owner, next_action=next_action, fingerprint=fingerprint)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None or not record.get("attempt_id"):
            return False
        if expected_attempt is not None and int(record.get("attempt") or 0) != expected_attempt:
            return False
        if expected_attempt_id is not None and record.get("attempt_id") != expected_attempt_id:
            return False
        row.update(attempt=int(record.get("attempt") or 1), attempt_id=record["attempt_id"])
        _append_stage_row(record, row)
        records[task_id] = record
        _write(repo, records)
        return True


def record_tool_observations(
    task_id: str, *, root: Path, expected_attempt: int,
    expected_attempt_id: str, tool_elapsed_seconds: float,
    persistence_elapsed_seconds: float,
) -> bool:
    """Persist the tool and wrapper intervals together for one fenced completion."""

    if not journey_observations_enabled():
        return False
    repo = resolve_root(root)
    rows = (
        _stage_row(
            "tool_command", source="cascade.task.graph.invoke_tool",
            quality="measured", overlap_group="tool_invocation",
            elapsed_seconds=max(0.0, tool_elapsed_seconds),
        ),
        _stage_row(
            "wrapper_persistence", source="cascade.task.graph._record_tool_message",
            quality="measured", overlap_group="tool_invocation",
            elapsed_seconds=max(0.0, persistence_elapsed_seconds),
        ),
    )
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if (
            record is None
            or int(record.get("attempt") or 0) != expected_attempt
            or record.get("attempt_id") != expected_attempt_id
        ):
            return False
        for row in rows:
            row.update(attempt=expected_attempt, attempt_id=expected_attempt_id)
            _append_stage_row(record, row)
        records[task_id] = record
        _write(repo, records)
        return True


@contextmanager
def stage_activity(task_id: str, stage: str, *, root: Path, source: str,
                   overlap_group: str):
    """Measure a local interval and fence its completion to the opening attempt."""

    if not journey_observations_enabled():
        yield
        return
    view = execution_view(task_id, root=root)
    attempt = int(view.get("attempt") or 0) if view else 0
    attempt_id = str(view.get("attempt_id") or "") if view else ""
    begin = time.monotonic()
    interrupted = False
    try:
        yield
    except BaseException:
        interrupted = True
        raise
    finally:
        if attempt and attempt_id:
            record_stage_observation(
                task_id, stage, root=root, source=source, quality="measured",
                overlap_group=overlap_group,
                elapsed_seconds=max(0.0, time.monotonic() - begin),
                expected_attempt=attempt, expected_attempt_id=attempt_id,
                reason="interrupted" if interrupted else None,
            )


def _process_start_token(pid: int) -> str | None:
    """Return Linux's stable process start tick, when available.

    Pairing this with the PID prevents PID reuse from inheriting a live lease.
    Non-Linux hosts safely fall back to PID liveness plus heartbeat age.
    """

    try:
        # `/proc/<pid>/stat` field 22.  The command name may contain spaces and
        # parentheses, so split only after its final closing parenthesis.
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        tail = stat.rsplit(")", 1)[1].strip().split()
        return tail[19]
    except (OSError, IndexError):
        return None


def _pid_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


def _read(root: Path) -> dict[str, dict[str, Any]]:
    path = _path(root)
    if not path.exists():
        return {}
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise ExecutionStoreUnavailable(
                "canonical execution ledger is not a regular file"
            )
        raw = json.loads(path.read_text(encoding="utf-8"))
    except ExecutionStoreUnavailable:
        raise
    except (OSError, json.JSONDecodeError) as exc:
        raise ExecutionStoreUnavailable(
            "canonical execution ledger is unreadable"
        ) from exc
    records = raw.get("executions") if isinstance(raw, dict) else None
    if not isinstance(records, dict):
        return {}
    return {
        str(key): dict(value)
        for key, value in records.items()
        if isinstance(value, dict)
    }


def _write(root: Path, records: dict[str, dict[str, Any]]) -> None:
    """Atomically update executions without discarding additive lifecycle records."""

    path = _path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, json.JSONDecodeError):
        existing = {}
    payload = dict(existing) if isinstance(existing, dict) else {}
    payload["version"] = max(int(payload.get("version") or 1), 2)
    payload["executions"] = records
    temp = path.with_suffix(".tmp")
    try:
        with temp.open("w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        temp.replace(path)
        board_changed()
    finally:
        temp.unlink(missing_ok=True)


def mark_queued(
    task_id: str, *, root: Path, now: datetime | None = None
) -> dict[str, Any]:
    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        previous = records.get(task_id, {})
        history = list(previous.get("attempt_history", []))[-MAX_ATTEMPT_HISTORY:]
        if previous.get("attempt"):
            history.append(
                {k: v for k, v in previous.items() if k != "attempt_history"}
            )
            history = history[-MAX_ATTEMPT_HISTORY:]
        record = {
            "attempt_history": history,
            "contract_revisions": previous.get("contract_revisions", []),
            "task_id": task_id,
            "attempt": int(previous.get("attempt") or 0) + 1,
            "attempt_id": uuid.uuid4().hex,
            "phase": "queued",
            "outcome": None,
            "queued_at": _iso(current),
            "started_at": None,
            "heartbeat_at": _iso(current),
            "finished_at": None,
            "last_error": None,
            "validation_failures": 0,
            "owner_pid": None,
            "owner_start_token": None,
        }
        dispatch_rows = previous.get("dispatch_observations")
        if (
            journey_observations_enabled()
            and isinstance(dispatch_rows, list)
            and dispatch_rows
        ):
            promoted = dict(dispatch_rows[-1])
            promoted.update(attempt=record["attempt"], attempt_id=record["attempt_id"])
            _append_stage_row(record, promoted)
            record["dispatch_observations"] = dispatch_rows[-MAX_DISPATCH_OBSERVATIONS:]
        wait = previous.get("dispatch_blocker") or {}
        if wait.get("first_observed_at"):
            record["dispatch_wait_started_at"] = wait["first_observed_at"]
        records[task_id] = record
        _write(repo, records)
        return dict(record)


def mark_running(
    task_id: str, *, root: Path, now: datetime | None = None
) -> dict[str, Any]:
    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {}))
        record.update(
            {
                "task_id": task_id,
                "attempt": int(record.get("attempt") or 1),
                "attempt_id": record.get("attempt_id") or uuid.uuid4().hex,
                "phase": "running",
                "outcome": None,
                "queued_at": record.get("queued_at") or _iso(current),
                "started_at": record.get("started_at") or _iso(current),
                "heartbeat_at": _iso(current),
                "finished_at": None,
                "last_error": None,
                "validation_failures": int(record.get("validation_failures") or 0),
                "owner_pid": os.getpid(),
                "owner_start_token": _process_start_token(os.getpid()),
            }
        )
        if journey_observations_enabled():
            queue_elapsed = _wall_elapsed(record.get("queued_at"), current)
            _append_record_stage(
                record, "queue_recovery", source="cascade.task.execution.mark_running",
                quality="estimated" if queue_elapsed is not None else "unknown",
                overlap_group="task_elapsed", elapsed_seconds=queue_elapsed,
            )
        record.pop("validation_started_at", None)
        record.pop("merge_wait_started_at", None)
        record.pop("merge_blocker", None)
        records[task_id] = record
        _write(repo, records)
        return dict(record)


def mark_repair_blocked(task_id: str, reason: str, *, root: Path) -> None:
    """A refused launch has no SWE work for the Architect to review."""
    with task_lifecycle_lock(root=root):
        records = _read(root)
        row = records.setdefault(task_id, {"task_id": task_id})
        if row.get("phase") in {"terminal", "awaiting_merge", "reviewing"}:
            return
        row.update(phase="repair_blocked", last_error=f"mandatory_repair_budget:{reason}",
                   owner_pid=None, owner_start_token=None)
        _write(root, records)


def repair_blocker(row: dict[str, Any]) -> dict[str, str] | None:
    """Older supervisors filed pre-launch refusals as pending Task reviews."""
    if row.get("phase") == "reviewing":
        review = row.get("task_review") or {}
        if review.get("decision") != "pending" or review.get("evidence"):
            return None
        error = review.get("failure")
    elif row.get("phase") == "repair_blocked":
        error = row.get("last_error")
    else:
        return None
    if not isinstance(error, str) or not error.startswith("mandatory_repair_budget:"):
        return None
    reason = error.split(":", 1)[1]
    return repair_refusal(reason)


BUDGET_EXHAUSTION_REASONS = frozenset({
    "bounded_extension_required", "cumulative_allowance_exhausted", "elapsed_deadline_exhausted",
})


def repair_refusal(reason: str) -> dict[str, str]:
    if reason in BUDGET_EXHAUSTION_REASONS:
        return {"reason": reason, "label": "Repair budget exhausted",
                "detail": "An operator must authorize a bounded extension before another paid turn."}
    detail = {
        "serialized_operation_in_flight": "Another operation held the repair budget at launch.",
        "operation_identity_replayed": "This repair turn was already reserved. Check its result before retrying.",
        "refresh_current_mandatory_check": "Refresh the mandatory check for the current PR heads.",
    }.get(reason, reason.replace("_", " "))
    return {"reason": reason, "label": "Repair blocked", "detail": detail}


def mark_awaiting_merge(
    task_id: str, *, root: Path, now: datetime | None = None
) -> None:
    """The SWE turn has ended and its validated commit is waiting to land."""

    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None or record.get("phase") == "terminal":
            return
        first_wait_observation = not record.get("merge_wait_started_at")
        record.setdefault("merge_wait_started_at", _iso(current))
        if first_wait_observation and journey_observations_enabled():
            _append_record_stage(
                record, "review_merge_wait",
                source="cascade.task.execution.mark_awaiting_merge", quality="unknown",
                overlap_group="task_elapsed", elapsed_seconds=None,
                reason="awaiting_review_or_merge",
            )
        if journey_observations_enabled():
            _reconcile_render_observation(
                record, _task_render_receipt(repo, task_id, record)
            )
        record.update(
            phase="awaiting_merge",
            heartbeat_at=_iso(current),
            last_error=None,
            owner_pid=None,
            owner_start_token=None,
        )
        record.pop("validation_started_at", None)
        record.pop("merge_blocker", None)
        records[task_id] = record
        _write(repo, records)


def _reconcile_render_observation(
    record: dict[str, Any], receipt: dict[str, Any]
) -> bool:
    """Insert one render receipt or replace its persisted pending observation."""

    if not journey_observations_enabled():
        return False
    fingerprint = receipt.get("fingerprint")
    rows = record.get("stage_observations")
    if not isinstance(rows, list):
        rows = []
    replacement = _stage_row(
        "render", source=receipt["source"], quality=receipt["quality"],
        overlap_group="render", elapsed_seconds=receipt["elapsed_seconds"],
        reason=receipt["reason"], fingerprint=fingerprint,
    )
    replacement.update(
        attempt=int(record.get("attempt") or 1),
        attempt_id=record.get("attempt_id"),
    )
    if fingerprint:
        for index, row in enumerate(rows):
            if (
                isinstance(row, dict)
                and row.get("stage") == "render"
                and row.get("fingerprint") == fingerprint
                and row.get("attempt_id") == record.get("attempt_id")
            ):
                if row != replacement:
                    rows[index] = replacement
                    record["stage_observations"] = rows
                    _replace_stage_aggregate(record, row, replacement)
                    return True
                return False
    if any(isinstance(row, dict) and row.get("stage") == "render" for row in rows):
        return False
    _append_stage_row(record, replacement)
    return True


def reconcile_render_completion(
    operation_id: str, task_ids: tuple[str, ...], *, root: Path
) -> int:
    """Reconcile a terminal scheduler operation with its recorded Task attempt."""

    if (
        not journey_observations_enabled()
        or not _SAFE_REFERENCE.fullmatch(operation_id)
    ):
        return 0
    repo = resolve_root(root)
    reconciled = 0
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        for task_id in dict.fromkeys(task_ids):
            record = records.get(task_id)
            if not isinstance(record, dict):
                continue
            candidates = [record]
            history = record.get("attempt_history")
            if isinstance(history, list):
                candidates.extend(
                    attempt for attempt in history if isinstance(attempt, dict)
                )
            for attempt in candidates:
                rows = attempt.get("stage_observations")
                if not isinstance(rows, list) or not any(
                    isinstance(row, dict)
                    and row.get("stage") == "render"
                    and row.get("fingerprint") == operation_id
                    and row.get("attempt_id") == attempt.get("attempt_id")
                    for row in rows
                ):
                    continue
                receipt = _task_render_receipt(repo, task_id, attempt)
                if receipt.get("fingerprint") != operation_id:
                    continue
                if _reconcile_render_observation(attempt, receipt):
                    reconciled += 1
                break
        if reconciled:
            _write(repo, records)
    return reconciled


def _task_render_receipt(
    root: Path, task_id: str, record: dict[str, Any]
) -> dict[str, Any]:
    """Read one bounded scheduler receipt owned by this immutable attempt."""

    ledger_path = lifecycle_root(root) / ".cascade" / "c4-render-operations.json"
    if not ledger_path.exists():
        return {
            "source": "cascade.task.execution.mark_awaiting_merge",
            "quality": "unknown",
            "elapsed_seconds": None,
            "reason": "task_did_not_request_render",
        }
    try:
        payload = json.loads(ledger_path.read_text(encoding="utf-8"))
        operations = payload.get("operations") if isinstance(payload, dict) else None
    except (OSError, json.JSONDecodeError):
        operations = None
    if not isinstance(operations, dict):
        return {
            "source": "cascade.task.execution.mark_awaiting_merge",
            "quality": "unknown",
            "elapsed_seconds": None,
            "reason": "render_receipt_store_unavailable",
        }
    queued_at = record.get("queued_at")
    try:
        queued_epoch = datetime.fromisoformat(str(queued_at)).timestamp()
    except (TypeError, ValueError):
        queued_epoch = 0.0
    candidates: list[tuple[str, dict[str, Any]]] = []
    for operation_id, value in operations.items():
        if not isinstance(value, dict):
            continue
        associations = value.get("associations") or []
        owned = value.get("owner") == task_id or any(
            isinstance(item, dict) and item.get("owner") == task_id
            for item in associations
        )
        created = value.get("created_at")
        if owned and isinstance(created, (int, float)) and created >= queued_epoch:
            candidates.append((str(operation_id), value))
    if not candidates:
        return {
            "source": "cascade.task.execution.mark_awaiting_merge",
            "quality": "unknown",
            "elapsed_seconds": None,
            "reason": "task_did_not_request_render",
        }
    candidate_by_id = dict(candidates)
    observed_operation_id = next(
        (
            str(row.get("fingerprint"))
            for row in record.get("stage_observations", [])
            if isinstance(row, dict)
            and row.get("stage") == "render"
            and row.get("fingerprint") in candidate_by_id
        ),
        None,
    )
    if observed_operation_id is not None:
        operation_id = observed_operation_id
        receipt = candidate_by_id[operation_id]
    else:
        operation_id, receipt = max(
            candidates, key=lambda item: float(item[1].get("created_at") or 0)
        )
    created = receipt.get("created_at")
    updated = receipt.get("updated_at")
    if (
        receipt.get("status") in {"ready", "empty", "failed", "cancelled"}
        and isinstance(created, (int, float))
        and isinstance(updated, (int, float))
        and updated >= created
    ):
        return {
            "source": "cascade.workspace.c4_scheduler.C4RenderScheduler._finish",
            "quality": "estimated",
            "elapsed_seconds": updated - created,
            "reason": f"render_{receipt['status']}_scheduler_turnaround",
            "fingerprint": operation_id,
        }
    return {
        "source": "cascade.task.execution.mark_awaiting_merge",
        "quality": "unknown",
        "elapsed_seconds": None,
        "reason": f"render_{receipt.get('status', 'unknown')}_scheduler_turnaround",
        "fingerprint": operation_id,
    }


def mark_merge_blocked(
    task_id: str,
    *,
    root: Path,
    reason: str,
    conflict_paths: tuple[str, ...],
    source_sha: str | None,
    target_sha: str | None,
    now: datetime | None = None,
) -> bool:
    """Persist an actionable merge refusal; return true only for a new blocker."""

    repo = resolve_root(root)
    current = now or _now()
    blocker = {
        "reason": reason,
        "conflict_paths": list(conflict_paths),
        "source_sha": source_sha,
        "target_sha": target_sha,
    }
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None or record.get("phase") == "terminal":
            return False
        changed = (
            record.get("phase") != "merge_blocked"
            or record.get("merge_blocker") != blocker
        )
        if not changed:
            return False
        record.setdefault("merge_wait_started_at", _iso(current))
        record.update(
            phase="merge_blocked",
            heartbeat_at=_iso(current),
            last_error=reason,
            owner_pid=None,
            owner_start_token=None,
            merge_blocker=blocker,
        )
        if journey_observations_enabled():
            merge_elapsed = _wall_elapsed(record.get("merge_wait_started_at"), current)
            _append_record_stage(
                record, "review_merge_wait",
                source="cascade.task.execution.mark_merge_blocked",
                quality="estimated" if merge_elapsed is not None else "unknown",
                overlap_group="task_elapsed", elapsed_seconds=merge_elapsed, reason=reason,
            )
        records[task_id] = record
        _write(repo, records)
        return True


@contextmanager
def validation_activity(task_id: str, *, root: Path, preflight_started: float | None = None):
    """Show supervised checks without holding a lease lock across the subprocess."""
    repo = resolve_root(root)
    started = _iso(_now())
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        observed = record is not None and record.get("phase") == "running"
        attempt = int(record.get("attempt") or 0) if record else 0
        attempt_id = str(record.get("attempt_id") or "") if record else ""
        if observed:
            record["validation_started_at"] = started
            _write(repo, records)
    begin = time.monotonic()
    try:
        yield
    finally:
        duration = round(time.monotonic() - begin, 3)
        if observed:
            with task_lifecycle_lock(root=repo):
                records = _read(repo)
                record = records.get(task_id)
                if record and record.get("validation_started_at") == started:
                    del record["validation_started_at"]
                    record["last_validation_seconds"] = duration
                    record["validation_count"] = record.get("validation_count", 0) + 1
                    record["validation_seconds"] = round(record.get("validation_seconds", 0) + duration, 3)
                    if preflight_started is not None:
                        preflight_elapsed = max(0, begin - preflight_started)
                        record["validation_preflight_seconds"] = round(
                            record.get("validation_preflight_seconds", 0) + preflight_elapsed, 3
                        )
                        _append_record_stage(
                            record, "validation_setup",
                            source="cascade.task.git_tools.swe_run_tests",
                            quality="measured", overlap_group="validation",
                            elapsed_seconds=preflight_elapsed,
                        )
                    if journey_observations_enabled():
                        row = _stage_row(
                            "validation", source="cascade.task.git_tools.swe_run_tests",
                            quality="measured", overlap_group="validation",
                            elapsed_seconds=duration,
                        )
                        row.update(attempt=attempt, attempt_id=attempt_id)
                        _append_stage_row(record, row)
                    _write(repo, records)


def heartbeat(
    task_id: str, *, root: Path, now: datetime | None = None, activity: dict | None = None,
) -> None:
    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None or record.get("phase") == "terminal":
            return
        if activity:
            turn = record.get("in_flight_turn") or {}
            if turn.get("started_ns") != activity["started_ns"]:
                return
            turn.update(activity)
        record["heartbeat_at"] = _iso(current)
        records[task_id] = record
        _write(repo, records)


def record_running_error(
    task_id: str, error: str | None, *, root: Path, now: datetime | None = None
) -> None:
    """Record recoverable in-turn feedback without terminalizing the Task."""

    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None:
            record = mark_running(task_id, root=repo, now=current)
            records = _read(repo)
        if record.get("phase") == "terminal":
            return
        if error == "tests_red":
            record["phase"] = "running"
            # Attempt history survives a later pass. The retry budget is separate.
            record["failed_check_count"] = record.get("failed_check_count", 0) + 1
        record["heartbeat_at"] = _iso(current)
        record["last_error"] = error
        records[task_id] = record
        _write(repo, records)


def clear_validation_failures(task_id: str, *, root: Path) -> None:
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None:
            return
        record["validation_failures"] = 0
        record["last_error"] = None
        records[task_id] = record
        _write(repo, records)


def mark_validation_retry(task_id: str, error: str, *, root: Path) -> int:
    """Persist one failed/no-signal validation turn and requeue the same attempt."""

    repo = resolve_root(root)
    current = _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {}))
        failures = int(record.get("validation_failures") or 0) + 1
        record.update(
            {
                "task_id": task_id,
                "attempt": int(record.get("attempt") or 1),
                "attempt_id": record.get("attempt_id") or uuid.uuid4().hex,
                "phase": "queued",
                "outcome": None,
                "queued_at": _iso(current),
                "first_queued_at": record.get("first_queued_at") or record.get("queued_at") or _iso(current),
                "heartbeat_at": _iso(current),
                "finished_at": None,
                "last_error": error,
                "validation_failures": failures,
                "owner_pid": None,
                "owner_start_token": None,
            }
        )
        record.pop("validation_started_at", None)
        record.pop("merge_blocker", None)
        records[task_id] = record
        _write(repo, records)
        return failures


def mark_terminal(
    task_id: str,
    outcome: ExecutionOutcome,
    *,
    root: Path,
    error: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {}))
        record.update(
            {
                "task_id": task_id,
                "attempt": int(record.get("attempt") or 1),
                "attempt_id": record.get("attempt_id") or uuid.uuid4().hex,
                "phase": "terminal",
                "outcome": outcome,
                "queued_at": record.get("queued_at") or _iso(current),
                "started_at": record.get("started_at"),
                "heartbeat_at": _iso(current),
                "finished_at": _iso(current),
                "last_error": error,
                "validation_failures": int(record.get("validation_failures") or 0),
                "owner_pid": None,
                "owner_start_token": None,
            }
        )
        merge_elapsed = (
            _wall_elapsed(record.get("merge_wait_started_at"), current)
            if journey_observations_enabled() else None
        )
        if record.get("merge_wait_started_at") and journey_observations_enabled():
            _append_record_stage(
                record, "review_merge_wait",
                source="cascade.task.execution.mark_terminal",
                quality="estimated" if merge_elapsed is not None else "unknown",
                overlap_group="task_elapsed", elapsed_seconds=merge_elapsed,
                reason=error,
            )
        record.pop("validation_started_at", None)
        record.pop("merge_blocker", None)
        records[task_id] = record
        _write(repo, records)
        return dict(record)


def execution_view(
    task_id: str,
    *,
    root: Path,
    now: datetime | None = None,
    stale_after: timedelta = DEFAULT_STALE_AFTER,
) -> dict[str, Any] | None:
    repo = resolve_root(root)
    with task_lifecycle_read_lock(root=repo):
        record = _read(repo).get(task_id)
    if record is None:
        return None
    return _execution_view_from_record(
        record,
        now=now or _now(),
        stale_after=stale_after,
    )


def execution_views(
    task_ids: list[str] | tuple[str, ...] | set[str],
    *,
    root: Path,
    now: datetime | None = None,
    stale_after: timedelta = DEFAULT_STALE_AFTER,
) -> dict[str, dict[str, Any] | None]:
    """Build multiple execution views from one sidecar read."""

    if not task_ids:
        return {}

    repo = resolve_root(root)
    with task_lifecycle_read_lock(root=repo):
        records = _read(repo)
    current = now or _now()
    return {
        task_id: (
            _execution_view_from_record(
                records[task_id], now=current, stale_after=stale_after
            )
            if task_id in records
            else None
        )
        for task_id in task_ids
    }


def _execution_view_from_record(
    record: dict[str, Any],
    *,
    now: datetime,
    stale_after: timedelta,
) -> dict[str, Any]:
    health: str
    age_seconds: float | None = None
    phase = record.get("phase")
    if blocker := repair_blocker(record):
        return {**record, "phase": "repair_blocked", "health": "repair_blocked",
                "repair_blocker": blocker, "heartbeat_age_seconds": None}
    if phase is None and "heartbeat_at" not in record:
        # A Feature team can revise a Task contract before its first dispatch.
        health = "idle"
    elif phase == "terminal":
        health = str(record.get("outcome") or "failed")
    elif phase in {"reviewing", "awaiting_merge", "merge_blocked"}:
        health = phase
    else:
        try:
            heartbeat_at = datetime.fromisoformat(str(record["heartbeat_at"]))
            if heartbeat_at.tzinfo is None:
                heartbeat_at = heartbeat_at.replace(tzinfo=timezone.utc)
            age_seconds = max(0.0, (now - heartbeat_at).total_seconds())
        except (KeyError, TypeError, ValueError):
            age_seconds = None
        if age_seconds is None or age_seconds > stale_after.total_seconds():
            health = "stale"
        elif phase == "queued":
            health = "queued"
        else:
            health = "healthy"
    return {**record, "health": health, "heartbeat_age_seconds": age_seconds}


def read_stall_disposition(
    task_id: str, episode_signature: str, *, root: Path
) -> dict[str, Any] | None:
    """Return durable stall disposition for one episode signature, if recorded."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        record = _read(repo).get(task_id)
    if record is None:
        return None
    dispositions = record.get("stall_dispositions")
    if not isinstance(dispositions, dict):
        return None
    row = dispositions.get(episode_signature)
    return dict(row) if isinstance(row, dict) else None


def write_stall_disposition(
    task_id: str,
    episode_signature: str,
    patch: dict[str, Any],
    *,
    root: Path,
) -> dict[str, Any]:
    """Merge one episode-keyed stall disposition into the execution sidecar."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {"task_id": task_id}))
        dispositions = record.get("stall_dispositions")
        if not isinstance(dispositions, dict):
            dispositions = {}
        else:
            dispositions = dict(dispositions)
        current = dispositions.get(episode_signature)
        merged = dict(current) if isinstance(current, dict) else {}
        merged.update(patch)
        dispositions[episode_signature] = merged
        record["stall_dispositions"] = dispositions
        records[task_id] = record
        _write(repo, records)
        return dict(merged)


def read_in_flight_turn(task_id: str, *, root: Path) -> dict[str, Any] | None:
    """Return in-flight turn binding for a running task, if any."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        record = _read(repo).get(task_id)
    if record is None:
        return None
    row = record.get("in_flight_turn")
    return dict(row) if isinstance(row, dict) else None


def patch_in_flight_turn(
    task_id: str, patch: dict[str, Any], *, root: Path
) -> dict[str, Any]:
    """Merge in-flight turn metadata into the execution sidecar."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {"task_id": task_id}))
        current = record.get("in_flight_turn")
        merged = dict(current) if isinstance(current, dict) else {}
        merged.update(patch)
        record["in_flight_turn"] = merged
        provider_fingerprint = patch.get("provider_configuration_fingerprint")
        if isinstance(provider_fingerprint, str) and provider_fingerprint:
            existing_fingerprint = record.get("provider_configuration_fingerprint")
            if existing_fingerprint and existing_fingerprint != provider_fingerprint:
                record["provider_configuration_fingerprint_source"] = (
                    "mixed_swe_turn_configurations"
                )
            else:
                record["provider_configuration_fingerprint"] = provider_fingerprint
                record["provider_configuration_fingerprint_source"] = (
                    "swe_turn_configuration_v1"
                )
        records[task_id] = record
        _write(repo, records)
        return dict(merged)


def clear_in_flight_turn(
    task_id: str, *, root: Path, started_ns: int | None = None, activity: dict | None = None,
) -> None:
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = records.get(task_id)
        if record is None:
            return
        record = dict(record)
        if started_ns is not None:
            active = record.get("in_flight_turn") or {}
            if active.get("started_ns") != started_ns:
                return
        if started_ns is not None and not (activity or {}).get("launch_refused"):
            elapsed = max(0, time.monotonic_ns() - started_ns) / 1e9
            record["session_seconds"] = round(record.get("session_seconds", 0) + elapsed, 3)
            record["session_count"] = record.get("session_count", 0) + 1
            if (
                record.get("attempt_id")
                and active.get("attempt_id") == record.get("attempt_id")
                and int(active.get("attempt") or 0) == int(record.get("attempt") or 0)
            ):
                row = _stage_row(
                    "session",
                    source="cascade.workspace.in_flight_turn_watchdog.swe_task_turn_context",
                    quality="measured", overlap_group="swe_session",
                    elapsed_seconds=elapsed,
                )
                row.update(attempt=record["attempt"], attempt_id=record["attempt_id"])
                _append_stage_row(record, row)
            if activity and activity.get("completed_tool_calls"):
                record["session_tool_calls"] = record.get("session_tool_calls", 0) + activity["completed_tool_calls"]
        record.pop("in_flight_turn", None)
        records[task_id] = record
        _write(repo, records)


def running_tasks_with_in_flight_turns(root: Path) -> list[tuple[str, dict[str, Any]]]:
    """Return running tasks that currently expose an in-flight turn binding."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
    rows: list[tuple[str, dict[str, Any]]] = []
    for task_id, record in records.items():
        if record.get("phase") != "running":
            continue
        turn = record.get("in_flight_turn")
        if isinstance(turn, dict) and turn.get("turn_id"):
            rows.append((task_id, dict(turn)))
    return rows


def mark_stall_recovery_queued(
    task_id: str, *, root: Path, now: datetime | None = None
) -> dict[str, Any]:
    """Requeue the same attempt after a bounded in-flight stall (no retry-loop counter)."""

    repo = resolve_root(root)
    current = now or _now()
    with task_lifecycle_lock(root=repo):
        records = _read(repo)
        record = dict(records.get(task_id, {}))
        record.update(
            {
                "task_id": task_id,
                "attempt": int(record.get("attempt") or 1),
                "phase": "queued",
                "outcome": None,
                "queued_at": _iso(current),
                "first_queued_at": record.get("first_queued_at") or record.get("queued_at") or _iso(current),
                "heartbeat_at": _iso(current),
                "finished_at": None,
                "owner_pid": None,
                "owner_start_token": None,
            }
        )
        records[task_id] = record
        _write(repo, records)
        return dict(record)


def execution_lease_is_live(
    task_id: str,
    *,
    root: Path,
    now: datetime | None = None,
    stale_after: timedelta = DEFAULT_STALE_AFTER,
) -> bool:
    """Whether a running Task lease is fresh enough to fence a restart.

    A provider bridge may survive its supervisor parent.  Therefore a fresh
    heartbeat fences recovery even when ``owner_pid`` has exited; stale age is
    the safe reclaim boundary.  PID/start-token remain diagnostic identity and
    protect future targeted cancellation work.
    """

    view = execution_view(task_id, root=root, now=now, stale_after=stale_after)
    if (
        view is None
        or view.get("phase") != "running"
        or view.get("health") != "healthy"
    ):
        return False
    return True
