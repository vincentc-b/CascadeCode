"""Authoritative read-only supervisor readiness projection (feat_012_001 / task_012_001_001).

Startup, watchdog, and lifecycle-reconciliation code publish process-local evidence;
``project_supervisor_health`` merges that with ``supervisor_status.json`` for operators.
Observation and projection must not dispatch work or mutate board lifecycle state.
"""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Mapping, TypedDict

from cascade.workspace.supervisor_status import (
    SupervisorState,
    SupervisorStatus,
    read_supervisor_status,
    utc_now_iso,
)

StartupPhase = Literal[
    "starting",
    "http_serving",
    "recovery",
    "watchdog",
    "ready",
]

LoopName = Literal["watchdog", "reconciliation"]


class LoopLastError(TypedDict, total=False):
    code: str
    message: str
    at: str


class LoopActivity(TypedDict, total=False):
    last_started_at: str | None
    last_success_at: str | None
    last_error: LoopLastError | None


class HttpLiveness(TypedDict):
    live: bool


class RecoveryFailure(TypedDict):
    work_id: str
    code: str
    message: str
    at: str


class RecoveryProgress(TypedDict):
    in_flight: int
    failures: list[RecoveryFailure]


class AutomationReadiness(TypedDict):
    ready: bool
    phase: StartupPhase
    degraded_reasons: list[str]


class LoopBundle(TypedDict):
    watchdog: LoopActivity
    reconciliation: LoopActivity


class SupervisorHealthProjection(TypedDict, total=False):
    state: SupervisorState
    worker_pid: int | None
    restart_count: int
    last_error: dict[str, object] | None
    next_action: str | None
    trunk_lock_warning: str | None
    since: str
    updated_at: str
    http: HttpLiveness
    automation: AutomationReadiness
    loops: LoopBundle
    recovery: RecoveryProgress
    runtime_identity: dict[str, object]
    compatibility: dict[str, object]
    protocol_offer: dict[str, object]
    upgrade: dict[str, object]


_MAX_PUBLIC_STRING_BYTES = 512
_MAX_STDERR_BYTES = 4096
_MAX_PUBLIC_ARRAY = 16
_MAX_OPERATOR_TEXT_BYTES = 256
_MAX_OPERATOR_ID_BYTES = 128
_MAX_OPERATOR_DIAGNOSTICS = 8
_MAX_HEALTH_BYTES = 16 * 1024
_MAX_PROJECTION_SECONDS = 0.100
_MAX_OBSERVATION_AGE_SECONDS = 10.0
_HEX_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_SUPERVISOR_STATES = {"serving", "draining", "restarting", "update_blocked", "degraded"}


def _bounded_text(
    value: object, *, limit: int = _MAX_PUBLIC_STRING_BYTES
) -> str | None:
    if not isinstance(value, str):
        return None
    encoded = value.encode("utf-8", errors="replace")
    if len(encoded) <= limit:
        return value
    return encoded[:limit].decode("utf-8", errors="ignore") + "…"


def _safe_last_error(value: object) -> dict[str, object] | None:
    if not isinstance(value, Mapping):
        return None
    result: dict[str, object] = {}
    for name in ("code", "message"):
        text = _bounded_text(value.get(name))
        if text is not None:
            result[name] = text
    stderr = _bounded_text(value.get("stderr_tail"), limit=_MAX_STDERR_BYTES)
    if stderr is not None:
        result["stderr_tail"] = stderr
    exit_code = value.get("exit_code")
    if isinstance(exit_code, int) and not isinstance(exit_code, bool):
        result["exit_code"] = exit_code
    return result or None


def _safe_compatibility(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    result: dict[str, object] = {}
    for name in ("decision", "prerequisite_code", "message"):
        text = _bounded_text(value.get(name))
        if text is not None:
            result[name] = text
    for name in ("deployment_verified", "work_admitted"):
        flag = value.get(name)
        if isinstance(flag, bool):
            result[name] = flag
    for name in ("launcher_generation", "candidate_generation"):
        text = _bounded_text(value.get(name))
        if text is not None:
            result[name] = text
    return result


def _safe_protocol_offer(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    result: dict[str, object] = {}
    for name in ("version", "worker_protocol_min", "worker_protocol_max"):
        number = value.get(name)
        if isinstance(number, int) and not isinstance(number, bool):
            result[name] = number
    for name in ("protocol_generation", "source_generation"):
        text = _bounded_text(value.get(name))
        if text is not None:
            result[name] = text
    for name in (
        "startup_versions",
        "readiness_versions",
        "health_versions",
        "descriptor_versions",
        "required_capabilities",
        "capabilities",
    ):
        rows = value.get(name)
        if not isinstance(rows, list) or len(rows) > _MAX_PUBLIC_ARRAY:
            continue
        safe_rows = []
        for row in rows:
            if isinstance(row, int) and not isinstance(row, bool):
                safe_rows.append(row)
            else:
                text = _bounded_text(row)
                if text is None:
                    safe_rows = []
                    break
                safe_rows.append(text)
        if safe_rows or not rows:
            result[name] = safe_rows
    return result


def _safe_runtime_identity(
    value: object, *, expected_worker_pid: int | None
) -> tuple[dict[str, object] | None, str | None]:
    if not isinstance(value, Mapping):
        return None, "runtime_identity_unavailable"
    worker_pid = value.get("worker_pid")
    process_start = _bounded_text(value.get("process_start_id"))
    capability = _bounded_text(value.get("capability_generation"))
    if (
        not isinstance(worker_pid, int)
        or isinstance(worker_pid, bool)
        or worker_pid <= 0
        or expected_worker_pid != worker_pid
        or process_start is None
        or capability is None
    ):
        return None, "runtime_identity_stale"
    host_start = _bounded_text(value.get("host_process_start_id"))
    host_observed = (
        host_start == process_start
        and _bounded_text(value.get("host_verified_at")) is not None
    )
    verified = value.get("verified") is True and host_observed
    result: dict[str, object] = {
        "identity": _bounded_text(value.get("installed_source_sha256")),
        "pid": worker_pid,
        "worker_pid": worker_pid,
        "process_start_id": process_start,
        "capability_generation": capability,
        "host_observed": host_observed,
        "deployment_verified": verified,
        "verified": verified,
    }
    for name in (
        "reason",
        "reviewed_revision",
        "integrated_revision",
        "started_at",
        "host_process_start_id",
        "host_boot_id",
        "authority_manifest_id",
        "deployment_receipt_id",
        "accepted_review_url",
        "authorized_actor",
        "environment",
    ):
        text = _bounded_text(value.get(name))
        if text is not None:
            result[name] = text
    modules = value.get("loaded_modules")
    if isinstance(modules, Mapping) and len(modules) <= _MAX_PUBLIC_ARRAY:
        safe_modules: dict[str, object] = {}
        for raw_name, raw_module in sorted(
            modules.items(), key=lambda item: str(item[0])
        ):
            name = _bounded_text(raw_name)
            if name is None or not isinstance(raw_module, Mapping):
                continue
            sha = _bounded_text(raw_module.get("sha256"))
            callables = raw_module.get("callables")
            if (
                sha is None
                or not isinstance(callables, list)
                or len(callables) > _MAX_PUBLIC_ARRAY
            ):
                continue
            safe_callables = [_bounded_text(item) for item in callables]
            if any(item is None for item in safe_callables):
                continue
            safe_modules[name] = {"sha256": sha, "callables": safe_callables}
        result["loaded_modules"] = safe_modules
    return result, None


def _process_projection(status: SupervisorStatus | None) -> dict[str, object]:
    if status is None:
        return {
            "availability": "unavailable",
            "reason": "supervisor_status_unavailable",
            "launcher": None,
            "worker": None,
        }
    worker_pid = status.get("worker_pid")
    expected_worker_pid = (
        worker_pid
        if isinstance(worker_pid, int)
        and not isinstance(worker_pid, bool)
        and worker_pid > 0
        else None
    )
    worker, worker_reason = _safe_runtime_identity(
        status.get("runtime_identity"), expected_worker_pid=expected_worker_pid
    )
    offer = _safe_protocol_offer(status.get("protocol_offer"))
    launcher_pid = status.get("launcher_pid")
    launcher_start = _bounded_text(status.get("launcher_process_start_id"))
    launcher = None
    if (
        isinstance(launcher_pid, int)
        and not isinstance(launcher_pid, bool)
        and launcher_pid > 0
        and launcher_start is not None
        and offer.get("source_generation") is not None
    ):
        launcher = {
            "identity": offer.get("source_generation"),
            "pid": launcher_pid,
            "process_start_id": launcher_start,
            "capability_generation": offer.get("protocol_generation"),
        }
    reasons = [
        reason
        for reason in (
            "launcher_identity_unavailable" if launcher is None else None,
            worker_reason,
        )
        if reason
    ]
    return {
        "availability": "current" if not reasons else "unavailable",
        "reason": ",".join(reasons) if reasons else None,
        "launcher": launcher,
        "worker": worker,
    }


def _unavailable_transition(reason: str) -> dict[str, object]:
    return {
        "availability": "unavailable",
        "reason": reason,
        "version": None,
        "request_id": None,
        "current_identity": None,
        "candidate_identity": None,
        "stage": "unavailable",
        "compatibility": {},
        "remaining_activation_starts": None,
        "outage_state": "unknown",
        "safe_next_step": "inspect_transition_evidence",
    }


def _upgrade_projection(
    workspace_root: Path, status: SupervisorStatus | None
) -> dict[str, object]:
    from cascade.workspace.supervisor_transition import (
        TransitionRefusal,
        read_supervisor_transition_projection,
    )

    processes = _process_projection(status)
    try:
        transition = read_supervisor_transition_projection(workspace_root)
    except TransitionRefusal as exc:
        safe_transition = _unavailable_transition(exc.code)
    else:
        if transition is None:
            safe_transition = _unavailable_transition("transition_not_active")
            safe_transition["safe_next_step"] = "prepare_candidate"
        else:
            safe_transition = dict(transition)
            safe_transition["availability"] = "current"
            safe_transition["compatibility"] = _safe_compatibility(
                transition.get("compatibility")
            )
    candidate_identity = safe_transition.get("candidate_identity")
    candidate = None
    if isinstance(candidate_identity, str):
        candidate = {
            "launcher": {
                "identity": safe_transition.get("candidate_launcher_identity")
                or candidate_identity,
                "pid": None,
                "process_start_id": None,
                "capability_generation": safe_transition.get(
                    "candidate_capability_generation"
                ),
            },
            "worker": {
                "identity": safe_transition.get("candidate_worker_identity")
                or candidate_identity,
                "pid": None,
                "process_start_id": None,
                "capability_generation": safe_transition.get(
                    "candidate_capability_generation"
                ),
            },
        }
    return {"transition": safe_transition, "current": processes, "candidate": candidate}


def _exact_text(value: object, *, limit: int = _MAX_OPERATOR_ID_BYTES) -> str | None:
    if (
        not isinstance(value, str)
        or not value
        or len(value.encode("ascii", errors="ignore")) != len(value)
    ):
        return None
    return value if len(value.encode("ascii")) <= limit else None


def _exact_digest(value: object) -> str | None:
    return value if isinstance(value, str) and _HEX_DIGEST.fullmatch(value) else None


def _fresh_observation(value: object) -> str | None:
    text = _exact_text(value)
    if text is None:
        return None
    try:
        observed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if observed.tzinfo is None:
        return None
    age = (
        datetime.now(timezone.utc) - observed.astimezone(timezone.utc)
    ).total_seconds()
    return text if -1.0 <= age <= _MAX_OBSERVATION_AGE_SECONDS else None


def _operator_processes(
    status: SupervisorStatus | None,
    admission: Mapping[str, object],
) -> tuple[dict[str, object], str | None]:
    slots: dict[str, object] = {"launcher": None, "worker": None}
    if status is None:
        return slots, "status_unavailable"
    observed_at = _fresh_observation(status.get("updated_at"))
    if observed_at is None:
        return slots, "process_observation_stale"
    offer = status.get("protocol_offer")
    runtime = status.get("runtime_identity")
    launcher_pid = status.get("launcher_pid")
    launcher_start = _exact_text(status.get("launcher_process_start_id"))
    launcher_digest = (
        _exact_digest(offer.get("source_generation"))
        if isinstance(offer, Mapping)
        else None
    )
    protocol_generation = (
        _exact_text(offer.get("protocol_generation"))
        if isinstance(offer, Mapping)
        else None
    )
    if (
        isinstance(launcher_pid, int)
        and not isinstance(launcher_pid, bool)
        and launcher_pid > 0
        and launcher_start is not None
        and launcher_digest is not None
        and protocol_generation is not None
    ):
        slots["launcher"] = {
            "source_digest": launcher_digest,
            "pid": launcher_pid,
            "boot_id": None,
            "process_start_id": launcher_start,
            "exec_generation": None,
            "protocol_generation": protocol_generation,
            "transport_ready": admission.get("transport_ready") is True,
            "host_observed": False,
            "deployment_verified": False,
            "work_admitted": admission.get("work_admitted") is True,
        }
    worker_pid = status.get("worker_pid")
    if isinstance(runtime, Mapping):
        worker_start = _exact_text(runtime.get("process_start_id"))
        worker_digest = _exact_digest(runtime.get("installed_source_sha256"))
        worker_boot = _exact_text(runtime.get("host_boot_id"))
        capability = _exact_text(runtime.get("capability_generation"))
        if (
            isinstance(worker_pid, int)
            and not isinstance(worker_pid, bool)
            and worker_pid > 0
            and runtime.get("worker_pid") == worker_pid
            and worker_start is not None
            and worker_digest is not None
            and worker_boot is not None
            and capability is not None
        ):
            slots["worker"] = {
                "source_digest": worker_digest,
                "pid": worker_pid,
                "boot_id": worker_boot,
                "process_start_id": worker_start,
                "exec_generation": None,
                "capability_generation": capability,
                "transport_ready": admission.get("transport_ready") is True,
                "host_observed": False,
                "deployment_verified": False,
                "work_admitted": admission.get("work_admitted") is True,
            }
    reason = (
        None
        if slots["launcher"] is not None and slots["worker"] is not None
        else "process_identity_incomplete"
    )
    return slots, reason


def _operator_upgrade_projection(
    workspace_root: Path,
    status: SupervisorStatus | None,
    admission: Mapping[str, object],
    *,
    started_at: float,
) -> dict[str, object]:
    from cascade.workspace.supervisor_transition import (
        TransitionRefusal,
        read_supervisor_transition,
        read_supervisor_transition_projection,
    )

    processes, process_reason = _operator_processes(status, admission)
    observed_at = (
        _fresh_observation(status.get("updated_at")) if status is not None else None
    )
    base: dict[str, object] = {
        "version": 1,
        "state": "unavailable",
        "reason": process_reason,
        "observed_at": observed_at,
        "sequence": None,
        "request_id": None,
        "stage": "unavailable",
        "compatibility": None,
        "remaining_activation_starts": None,
        "expected_outage": "unknown",
        "safe_next_step": "inspect_supervisor_status",
        "current": processes,
        "candidate": {"launcher": None, "worker": None},
        "diagnostics": [],
    }
    if time.monotonic() - started_at > _MAX_PROJECTION_SECONDS:
        base["reason"] = "projection_budget_exceeded"
        return base
    try:
        transition = read_supervisor_transition_projection(workspace_root)
    except TransitionRefusal as exc:
        base["reason"] = _exact_text(exc.code) or "transition_unavailable"
        base["safe_next_step"] = "inspect_transition_evidence"
        return base
    if time.monotonic() - started_at > _MAX_PROJECTION_SECONDS:
        base["reason"] = "projection_budget_exceeded"
        return base
    if transition is None:
        if status is not None and "upgrade_process_observation" in status:
            base["reason"] = "transition_missing"
            base["safe_next_step"] = "inspect_transition_evidence"
        else:
            base["reason"] = "no_transition"
            base["safe_next_step"] = "prepare_candidate"
        return base
    request_id = _exact_text(transition.get("request_id"))
    candidate_digest = _exact_digest(transition.get("candidate_digest"))
    base.update(
        {
            "sequence": transition.get("sequence")
            if isinstance(transition.get("sequence"), int)
            else None,
            "request_id": request_id,
            "stage": _exact_text(transition.get("stage")) or "unavailable",
            "compatibility": _exact_text(
                (transition.get("compatibility") or {}).get("decision")
            )
            if isinstance(transition.get("compatibility"), Mapping)
            else None,
            "remaining_activation_starts": transition.get("remaining_activation_starts")
            if isinstance(transition.get("remaining_activation_starts"), int)
            else None,
            "expected_outage": "bounded_service_interruption"
            if transition.get("outage_state") == "admission_closed"
            else "none",
            "safe_next_step": _bounded_text(
                transition.get("safe_next_step"), limit=_MAX_OPERATOR_TEXT_BYTES
            )
            or "inspect_transition_evidence",
        }
    )
    if request_id is None or candidate_digest is None:
        base["reason"] = "transition_identity_invalid"
        return base
    observation = status.get("upgrade_process_observation") if status is not None else None
    try:
        record = (
            read_supervisor_transition(workspace_root)
            if isinstance(observation, Mapping)
            else None
        )
    except TransitionRefusal as exc:
        base["reason"] = _exact_text(exc.code) or "transition_unavailable"
        return base
    if record is not None and any(
        transition.get(name) != record.get(name)
        for name in ("request_id", "candidate_digest", "sequence")
    ):
        base["reason"] = "transition_generation_changed"
        base["safe_next_step"] = "refresh_health"
        return base
    joined, join_reason, joined_at = _join_upgrade_process_observation(
        observation,
        status=status,
        record=record,
        admission=admission,
    )
    if joined is None:
        base["reason"] = join_reason or process_reason or "process_observation_unavailable"
        return base
    base.update(
        {
            "state": "available",
            "reason": None,
            "observed_at": joined_at,
            "safe_next_step": "none",
            "current": joined,
            "candidate": joined,
        }
    )
    return base


def _join_upgrade_process_observation(
    observation: object,
    *,
    status: SupervisorStatus | None,
    record: Mapping[str, object] | None,
    admission: Mapping[str, object],
) -> tuple[dict[str, object] | None, str | None, str | None]:
    """Fail closed unless one fresh observer tuple matches journal and live gate."""

    if not isinstance(observation, Mapping):
        return None, "process_observation_unavailable", None
    observed_at = _fresh_observation(observation.get("observed_at"))
    if observed_at is None:
        return None, "process_observation_stale", None
    if status is None or record is None:
        return None, "process_observation_unavailable", observed_at
    fence = record.get("writer_fence")
    if not isinstance(fence, Mapping):
        return None, "process_observation_mismatch", observed_at
    exact_pairs = (
        (observation.get("request_id"), record.get("request_id")),
        (observation.get("candidate_digest"), record.get("candidate_digest")),
        (observation.get("sequence"), record.get("sequence")),
        (observation.get("writer_generation"), fence.get("generation")),
        (observation.get("launcher_incarnation"), fence.get("launcher_incarnation")),
        (observation.get("exec_challenge"), fence.get("exec_challenge")),
    )
    if observation.get("version") != 1 or any(left != right for left, right in exact_pairs):
        return None, "process_observation_mismatch", observed_at
    if record.get("stage") != "admission_acknowledged":
        return None, "admission_generation_unconfirmed", observed_at
    live_fact_digest = _exact_digest(observation.get("live_fact_digest"))
    launcher = observation.get("launcher")
    worker = observation.get("worker")
    if live_fact_digest is None or not isinstance(launcher, Mapping) or not isinstance(worker, Mapping):
        return None, "process_observation_invalid", observed_at

    def positive_pid(value: object) -> int | None:
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None

    launcher_pid = positive_pid(launcher.get("pid"))
    worker_pid = positive_pid(worker.get("pid"))
    launcher_start = _exact_text(launcher.get("process_start_id"))
    worker_start = _exact_text(worker.get("process_start_id"))
    launcher_boot = _exact_text(launcher.get("boot_id"))
    worker_boot = _exact_text(worker.get("boot_id"))
    launcher_source = _exact_digest(launcher.get("source_digest"))
    worker_source = _exact_digest(worker.get("source_digest"))
    protocol_generation = _exact_text(launcher.get("protocol_generation"))
    capability_generation = _exact_text(worker.get("capability_generation"))
    exec_generation = _exact_text(observation.get("exec_challenge"))
    offer = status.get("protocol_offer")
    runtime = status.get("runtime_identity")
    if (
        launcher_pid is None
        or worker_pid is None
        or launcher_pid == worker_pid
        or None in (
            launcher_start, worker_start, launcher_boot, worker_boot,
            launcher_source, worker_source, protocol_generation,
            capability_generation, exec_generation,
        )
        or status.get("launcher_pid") != launcher_pid
        or status.get("launcher_process_start_id") != launcher_start
        or status.get("worker_pid") != worker_pid
        or not isinstance(offer, Mapping)
        or offer.get("source_generation") != launcher_source
        or offer.get("protocol_generation") != protocol_generation
        or not isinstance(runtime, Mapping)
        or runtime.get("worker_pid") != worker_pid
        or runtime.get("process_start_id") != worker_start
        or runtime.get("host_boot_id") != worker_boot
        or runtime.get("installed_source_sha256") != worker_source
        or runtime.get("capability_generation") != capability_generation
    ):
        return None, "process_observation_mismatch", observed_at
    if not (
        admission.get("transport_ready") is True
        and admission.get("host_observed") is True
        and admission.get("deployment_verified") is True
        and admission.get("work_admitted") is True
    ):
        return None, "admission_generation_unconfirmed", observed_at

    common = {
        "transport_ready": True,
        "host_observed": True,
        "deployment_verified": True,
        "work_admitted": True,
    }
    return (
        {
            "launcher": {
                "source_digest": launcher_source,
                "pid": launcher_pid,
                "boot_id": launcher_boot,
                "process_start_id": launcher_start,
                "exec_generation": exec_generation,
                "protocol_generation": protocol_generation,
                **common,
            },
            "worker": {
                "source_digest": worker_source,
                "pid": worker_pid,
                "boot_id": worker_boot,
                "process_start_id": worker_start,
                "exec_generation": exec_generation,
                "capability_generation": capability_generation,
                **common,
            },
        },
        None,
        observed_at,
    )


@dataclass
class _LoopEvidence:
    last_started_at: str | None = None
    last_success_at: str | None = None
    last_error: LoopLastError | None = None


@dataclass
class SupervisorReadinessEvidence:
    """Mutable process-local recorder state (worker only)."""

    startup_phase: StartupPhase = "starting"
    http_live: bool = False
    watchdog: _LoopEvidence = field(default_factory=_LoopEvidence)
    reconciliation: _LoopEvidence = field(default_factory=_LoopEvidence)
    recovery_in_flight: int = 0
    recovery_failures: list[RecoveryFailure] = field(default_factory=list)

    def has_signal(self) -> bool:
        return (
            self.http_live
            or self.startup_phase != "starting"
            or bool(
                self.watchdog.last_started_at
                or self.watchdog.last_success_at
                or self.reconciliation.last_started_at
                or self.reconciliation.last_success_at
                or self.recovery_in_flight
                or self.recovery_failures
            )
        )


_lock = threading.Lock()
_evidence = SupervisorReadinessEvidence()
_recovery_work_ids: set[str] = set()


def reset_supervisor_readiness_for_tests() -> None:
    """Clear in-process evidence (tests only)."""

    global _evidence
    with _lock:
        _evidence = SupervisorReadinessEvidence()
        _recovery_work_ids.clear()


def snapshot_readiness_evidence() -> SupervisorReadinessEvidence:
    with _lock:
        wd = _evidence.watchdog
        rc = _evidence.reconciliation
        return SupervisorReadinessEvidence(
            startup_phase=_evidence.startup_phase,
            http_live=_evidence.http_live,
            watchdog=_LoopEvidence(
                last_started_at=wd.last_started_at,
                last_success_at=wd.last_success_at,
                last_error=(
                    dict(_evidence.watchdog.last_error)
                    if wd.last_error is not None
                    else None
                ),
            ),
            reconciliation=_LoopEvidence(
                last_started_at=rc.last_started_at,
                last_success_at=rc.last_success_at,
                last_error=(
                    dict(_evidence.reconciliation.last_error)
                    if rc.last_error is not None
                    else None
                ),
            ),
            recovery_in_flight=_evidence.recovery_in_flight,
            recovery_failures=[dict(row) for row in _evidence.recovery_failures],
        )


def observe_http_live(*, live: bool) -> None:
    with _lock:
        _evidence.http_live = live
        if live and _evidence.startup_phase == "starting":
            _evidence.startup_phase = "http_serving"


def observe_startup_phase(phase: StartupPhase) -> None:
    with _lock:
        _evidence.startup_phase = phase


def record_recovery_enqueued(work_id: str) -> None:
    """Mark a graph whose recovered turn was queued during startup recovery."""

    with _lock:
        _recovery_work_ids.add(work_id)


def note_recovery_turn_started(work_id: str) -> None:
    with _lock:
        if work_id not in _recovery_work_ids:
            return
        _evidence.recovery_in_flight += 1


def note_recovery_turn_finished(work_id: str) -> None:
    with _lock:
        if work_id not in _recovery_work_ids:
            return
        _recovery_work_ids.discard(work_id)
        if _evidence.recovery_in_flight > 0:
            _evidence.recovery_in_flight -= 1


def record_recovery_failure(
    work_id: str,
    *,
    code: str,
    message: str,
    at: str | None = None,
) -> None:
    stamp = at or utc_now_iso()
    failure: RecoveryFailure = {
        "work_id": work_id,
        "code": code,
        "message": message,
        "at": stamp,
    }
    with _lock:
        if work_id not in _recovery_work_ids:
            return
        _recovery_work_ids.discard(work_id)
        if _evidence.recovery_in_flight > 0:
            _evidence.recovery_in_flight -= 1
        _evidence.recovery_failures.append(failure)


def record_loop_started(loop: LoopName, *, at: str | None = None) -> None:
    stamp = at or utc_now_iso()
    with _lock:
        target = _evidence.watchdog if loop == "watchdog" else _evidence.reconciliation
        target.last_started_at = stamp


def record_loop_success(loop: LoopName, *, at: str | None = None) -> None:
    stamp = at or utc_now_iso()
    with _lock:
        target = _evidence.watchdog if loop == "watchdog" else _evidence.reconciliation
        target.last_success_at = stamp
        target.last_error = None
        if loop == "watchdog" and _evidence.startup_phase == "watchdog":
            _evidence.startup_phase = "ready"


def record_loop_error(
    loop: LoopName,
    *,
    code: str,
    message: str,
    at: str | None = None,
) -> None:
    stamp = at or utc_now_iso()
    err: LoopLastError = {"code": code, "message": message, "at": stamp}
    with _lock:
        target = _evidence.watchdog if loop == "watchdog" else _evidence.reconciliation
        target.last_error = err


def _loop_activity(evidence: _LoopEvidence) -> LoopActivity:
    return {
        "last_started_at": evidence.last_started_at,
        "last_success_at": evidence.last_success_at,
        "last_error": evidence.last_error,
    }


def _supervisor_degraded_reasons(
    status: SupervisorStatus | None,
) -> list[str]:
    if status is None:
        return []
    state = status.get("state")
    if state in ("degraded", "restarting", "update_blocked"):
        return [f"supervisor:{state}"]
    return []


def _automation_readiness(
    evidence: SupervisorReadinessEvidence,
    status: SupervisorStatus | None,
) -> AutomationReadiness:
    reasons = _supervisor_degraded_reasons(status)
    phase = evidence.startup_phase

    if phase != "ready":
        reasons.append(f"startup:{phase}")
    if evidence.watchdog.last_success_at is None:
        reasons.append("watchdog:no_success_yet")
    if evidence.reconciliation.last_success_at is None:
        reasons.append("reconciliation:no_success_yet")
    for failure in evidence.recovery_failures:
        reasons.append(f"recovery:{failure['work_id']}:{failure['code']}")

    # Stable order for tests and UI diffs.
    reasons = list(dict.fromkeys(reasons))
    ready = not reasons
    return {"ready": ready, "phase": phase, "degraded_reasons": reasons}


def project_supervisor_health(
    status: SupervisorStatus | None,
    evidence: SupervisorReadinessEvidence,
    *,
    http_serving: bool = False,
) -> SupervisorHealthProjection | None:
    """Return an immutable health dict; None only when there is no status and no HTTP signal."""

    http_live = evidence.http_live or http_serving
    if status is None and not http_live and not evidence.has_signal():
        return None

    automation = _automation_readiness(evidence, status)
    loops: LoopBundle = {
        "watchdog": _loop_activity(evidence.watchdog),
        "reconciliation": _loop_activity(evidence.reconciliation),
    }
    recovery: RecoveryProgress = {
        "in_flight": evidence.recovery_in_flight,
        "failures": [dict(row) for row in evidence.recovery_failures],
    }
    projection: SupervisorHealthProjection = {
        "http": {"live": http_live},
        "automation": automation,
        "loops": loops,
        "recovery": recovery,
    }
    if status is not None:
        state = status.get("state")
        projection["state"] = state if state in _SUPERVISOR_STATES else "degraded"  # type: ignore[typeddict-item]
        worker_pid = status.get("worker_pid")
        projection["worker_pid"] = (
            worker_pid
            if isinstance(worker_pid, int)
            and not isinstance(worker_pid, bool)
            and worker_pid > 0
            else None
        )
        restart_count = status.get("restart_count")
        projection["restart_count"] = (
            restart_count
            if isinstance(restart_count, int)
            and not isinstance(restart_count, bool)
            and restart_count >= 0
            else 0
        )
        projection["last_error"] = _safe_last_error(status.get("last_error"))
        projection["next_action"] = _bounded_text(status.get("next_action"))
        projection["trunk_lock_warning"] = (
            "present" if _bounded_text(status.get("trunk_lock_warning")) else None
        )
        projection["since"] = _bounded_text(status.get("since")) or "unavailable"
        projection["updated_at"] = (
            _bounded_text(status.get("updated_at")) or "unavailable"
        )
        runtime_identity, _reason = _safe_runtime_identity(
            status.get("runtime_identity"), expected_worker_pid=projection["worker_pid"]
        )
        if runtime_identity is not None:
            projection["runtime_identity"] = runtime_identity
        compatibility = _safe_compatibility(status.get("compatibility"))
        if compatibility:
            projection["compatibility"] = compatibility
        protocol_offer = _safe_protocol_offer(status.get("protocol_offer"))
        if protocol_offer:
            projection["protocol_offer"] = protocol_offer
    return projection


def read_supervisor_health_projection(
    workspace_root: Path,
    *,
    http_serving: bool = False,
    status: SupervisorStatus | None = None,
) -> SupervisorHealthProjection | None:
    """Read-only merge of on-disk supervisor status and in-process readiness evidence."""

    if status is None:
        status = read_supervisor_status(workspace_root)
    evidence = snapshot_readiness_evidence()
    projection = project_supervisor_health(status, evidence, http_serving=http_serving)
    if projection is not None:
        projection["upgrade"] = _upgrade_projection(workspace_root, status)
    return projection


def supervisor_health_http_payload(
    workspace_root: Path,
    *,
    http_serving: bool,
    status: SupervisorStatus | None = None,
    error: str | None = None,
    admission: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Authoritative allowlisted JSON body for serving and degraded health."""

    started_at = time.monotonic()
    if status is None:
        status = read_supervisor_status(workspace_root)
    payload_obj = project_supervisor_health(
        status,
        snapshot_readiness_evidence(),
        http_serving=http_serving,
    )
    raw_automation = payload_obj.get("automation") if payload_obj else None
    safe_reasons: list[str] = []
    if isinstance(raw_automation, Mapping):
        reasons = raw_automation.get("degraded_reasons")
        if isinstance(reasons, list):
            safe_reasons = [
                text
                for row in reasons[:_MAX_OPERATOR_DIAGNOSTICS]
                if (text := _bounded_text(row, limit=_MAX_OPERATOR_TEXT_BYTES))
                is not None
            ]
    safe_automation = {
        "ready": bool(
            isinstance(raw_automation, Mapping)
            and raw_automation.get("ready") is True
        ),
        "phase": (
            raw_automation.get("phase")
            if isinstance(raw_automation, Mapping)
            and raw_automation.get("phase")
            in {"starting", "http_serving", "recovery", "watchdog", "ready"}
            else "starting"
        ),
        "degraded_reasons": safe_reasons,
    }
    safe_loops: dict[str, object] = {}
    raw_loops = payload_obj.get("loops") if payload_obj else None
    for loop_name in ("watchdog", "reconciliation"):
        row = raw_loops.get(loop_name) if isinstance(raw_loops, Mapping) else None
        last_error = row.get("last_error") if isinstance(row, Mapping) else None
        safe_loops[loop_name] = {
            "last_started_at": _exact_text(row.get("last_started_at"))
            if isinstance(row, Mapping)
            else None,
            "last_success_at": _exact_text(row.get("last_success_at"))
            if isinstance(row, Mapping)
            else None,
            "last_error": {
                key: value
                for key, value in {
                    "code": _exact_text(last_error.get("code")),
                    "message": _bounded_text(
                        last_error.get("message"), limit=_MAX_OPERATOR_TEXT_BYTES
                    ),
                    "at": _exact_text(last_error.get("at")),
                }.items()
                if value is not None
            }
            if isinstance(last_error, Mapping)
            else None,
        }
    payload: dict[str, object] = {
        "state": payload_obj.get("state", "degraded") if payload_obj else "degraded",
        "http": payload_obj.get("http", {"live": http_serving})
        if payload_obj
        else {"live": http_serving},
        "automation": safe_automation,
        "loops": safe_loops,
        "recovery": {"in_flight": 0, "failures": []},
        "worker_pid": payload_obj.get("worker_pid") if payload_obj else None,
        "restart_count": payload_obj.get("restart_count", 0) if payload_obj else 0,
        "last_error": None,
        "next_action": None,
        "trunk_lock_warning": "present"
        if payload_obj and payload_obj.get("trunk_lock_warning")
        else None,
    }
    if error is not None:
        payload["error"] = (
            _bounded_text(error, limit=_MAX_OPERATOR_TEXT_BYTES) or "degraded"
        )
    if payload_obj:
        last_error = payload_obj.get("last_error")
        if isinstance(last_error, Mapping):
            payload["last_error"] = {
                key: value
                for key, value in {
                    "code": _bounded_text(
                        last_error.get("code"), limit=_MAX_OPERATOR_TEXT_BYTES
                    ),
                    "message": _bounded_text(
                        last_error.get("message"), limit=_MAX_OPERATOR_TEXT_BYTES
                    ),
                    "exit_code": last_error.get("exit_code")
                    if isinstance(last_error.get("exit_code"), int)
                    else None,
                }.items()
                if value is not None
            } or None
        payload["next_action"] = _bounded_text(
            payload_obj.get("next_action"), limit=_MAX_OPERATOR_TEXT_BYTES
        )
        recovery = payload_obj.get("recovery")
        if isinstance(recovery, Mapping):
            in_flight = recovery.get("in_flight")
            failures = recovery.get("failures")
            safe_failures: list[dict[str, object]] = []
            if isinstance(failures, list):
                for row in failures[:_MAX_OPERATOR_DIAGNOSTICS]:
                    if not isinstance(row, Mapping):
                        continue
                    safe_failures.append(
                        {
                            key: value
                            for key, value in {
                                "work_id": _exact_text(row.get("work_id")),
                                "code": _exact_text(row.get("code")),
                                "message": _bounded_text(
                                    row.get("message"), limit=_MAX_OPERATOR_TEXT_BYTES
                                ),
                                "at": _exact_text(row.get("at")),
                            }.items()
                            if value is not None
                        }
                    )
            payload["recovery"] = {
                "in_flight": in_flight
                if isinstance(in_flight, int)
                and not isinstance(in_flight, bool)
                and in_flight >= 0
                else 0,
                "failures": safe_failures,
            }
        if status is not None:
            worker_pid = payload.get("worker_pid")
            safe_runtime, _ = _safe_runtime_identity(
                status.get("runtime_identity"),
                expected_worker_pid=(
                    worker_pid
                    if isinstance(worker_pid, int) and not isinstance(worker_pid, bool)
                    else None
                ),
            )
            if safe_runtime is not None:
                payload["runtime_identity"] = safe_runtime
            safe_compatibility = _safe_compatibility(status.get("compatibility"))
            if safe_compatibility:
                payload["compatibility"] = safe_compatibility
            safe_offer = _safe_protocol_offer(status.get("protocol_offer"))
            if safe_offer:
                payload["protocol_offer"] = safe_offer
    if admission is None:
        admission_payload: dict[str, object] = {
            "transport_ready": http_serving and error is None,
            "host_observed": False,
            "deployment_verified": False,
            "work_admitted": False,
            "prerequisite_code": "work_admission_unavailable",
        }
    else:
        admission_payload = {
            "transport_ready": admission.get("transport_ready") is True,
            "host_observed": admission.get("host_observed") is True,
            "deployment_verified": admission.get("deployment_verified") is True,
            "work_admitted": admission.get("work_admitted") is True,
            "prerequisite_code": _exact_text(admission.get("prerequisite_code")),
        }
    payload["admission"] = admission_payload
    payload["operator_upgrade"] = _operator_upgrade_projection(
        workspace_root,
        status,
        admission_payload,
        started_at=started_at,
    )
    upgrade = payload["operator_upgrade"]
    if (
        isinstance(upgrade, Mapping)
        and upgrade.get("state") != "available"
        and (
            upgrade.get("stage") != "unavailable"
            or upgrade.get("reason") != "no_transition"
        )
    ):
        admission_payload["host_observed"] = False
        admission_payload["deployment_verified"] = False
        runtime = payload.get("runtime_identity")
        if isinstance(runtime, dict):
            runtime["host_observed"] = False
            runtime["deployment_verified"] = False
            runtime["verified"] = False
    if (
        len(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        > _MAX_HEALTH_BYTES
    ):
        return {
            "state": "degraded",
            "http": {"live": http_serving},
            "automation": {
                "ready": False,
                "phase": "starting",
                "degraded_reasons": ["health:response_too_large"],
            },
            "admission": {
                "transport_ready": admission_payload["transport_ready"],
                "host_observed": False,
                "deployment_verified": False,
                "work_admitted": False,
                "prerequisite_code": "health_response_too_large",
            },
            "operator_upgrade": {
                "version": 1,
                "state": "unavailable",
                "reason": "response_too_large",
                "observed_at": None,
                "sequence": None,
                "request_id": None,
                "stage": "unavailable",
                "compatibility": None,
                "remaining_activation_starts": None,
                "expected_outage": "unknown",
                "safe_next_step": "inspect_supervisor_status",
                "current": {"launcher": None, "worker": None},
                "candidate": {"launcher": None, "worker": None},
                "diagnostics": [],
            },
        }
    return payload
