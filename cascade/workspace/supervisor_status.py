"""Atomic read/write of ``.cascade/supervisor_status.json`` (stdlib-only)."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

from cascade.workspace.launcher_protocol import CompatibilityDecision, ProtocolOffer
from cascade.workspace.runtime_identity import LoadedRuntimeIdentity

SupervisorState = Literal[
    "serving", "draining", "restarting", "update_blocked", "degraded"
]

_STATUS_FILENAME = "supervisor_status.json"
MAX_STATUS_BYTES = 64 * 1024
MAX_STATUS_NESTING = 8


def _within_nesting_limit(value: object, *, depth: int = 1) -> bool:
    if isinstance(value, dict):
        if depth > MAX_STATUS_NESTING:
            return False
        return all(
            _within_nesting_limit(item, depth=depth + 1) for item in value.values()
        )
    if isinstance(value, list):
        if depth > MAX_STATUS_NESTING:
            return False
        return all(_within_nesting_limit(item, depth=depth + 1) for item in value)
    return True


class LastError(TypedDict, total=False):
    code: str | None
    exit_code: int | None
    stderr_tail: str | None
    message: str | None


class UpgradeProcessSlot(TypedDict):
    pid: int
    boot_id: str
    process_start_id: str
    source_digest: str
    protocol_generation: NotRequired[str]
    capability_generation: NotRequired[str]


class UpgradeProcessObservation(TypedDict):
    """Fresh pair evidence already checked by the independent observer."""

    version: int
    observed_at: str
    request_id: str
    candidate_digest: str
    sequence: int
    writer_generation: int
    launcher_incarnation: str
    exec_challenge: str
    launcher_argv_sha256: str
    launcher_import_root: str
    live_fact_digest: str
    launcher: UpgradeProcessSlot
    worker: UpgradeProcessSlot


class SupervisorStatus(TypedDict):
    state: SupervisorState
    worker_pid: int | None
    restart_count: int
    last_error: LastError | None
    next_action: str | None
    trunk_lock_warning: str | None
    since: str
    updated_at: str
    runtime_identity: NotRequired[LoadedRuntimeIdentity]
    compatibility: NotRequired[CompatibilityDecision]
    protocol_offer: NotRequired[ProtocolOffer]
    launcher_pid: NotRequired[int]
    launcher_process_start_id: NotRequired[str]
    upgrade_process_observation: NotRequired[UpgradeProcessObservation]


def status_path(workspace_root: Path) -> Path:
    return Path(workspace_root).resolve() / ".cascade" / _STATUS_FILENAME


def read_supervisor_status(workspace_root: Path) -> SupervisorStatus | None:
    path = status_path(workspace_root)
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_STATUS_BYTES + 1)
    except OSError:
        return None
    if len(raw) > MAX_STATUS_BYTES:
        return None
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(parsed, dict) or not _within_nesting_limit(parsed):
        return None
    return parsed  # type: ignore[return-value]


def write_supervisor_status(workspace_root: Path, status: SupervisorStatus) -> None:
    path = status_path(workspace_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(status, indent=2, sort_keys=True) + "\n"
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_name = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        temp_name = None
    finally:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
