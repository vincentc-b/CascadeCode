"""Replaceable ``cascade up`` worker: War Room on an inherited listen fd + watchdog.

Spawned only by the launcher (``task_018_001_002``). Refuses to start without the
handshake env vars below; does not take ``.cascade/supervisor.lock``.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import sys
import threading
import time
import traceback
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, NoReturn

from cascade.workspace.drain import begin_drain, draining_event
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.launcher_protocol import (
    MAX_ENVELOPE_BYTES,
    CompatibilityDecision,
    ProtocolOffer,
    ProtocolPrerequisite,
    assess_protocol_compatibility,
    build_protocol_offer,
    candidate_identity_digest,
    make_admission_request,
    make_readiness_envelope,
    parse_admission_ack,
    parse_descriptor_envelope,
)
from cascade.workspace.admission import AdmissionGate
from cascade.workspace.supervisor_status import (
    LastError,
    SupervisorState,
    SupervisorStatus,
    read_supervisor_status,
    utc_now_iso,
    write_supervisor_status,
)
from cascade.workspace.update_preflight import run_update_preflight
from cascade.workspace.runtime_identity import (
    LoadedRuntimeIdentity,
    authority_from_environment,
    loaded_runtime_identity,
)
from cascade.workspace.up import (
    _SOURCE_CHECK_INTERVAL_SECONDS,
    _source_fingerprint,
    prepare_up,
    repair_registered_worktrees,
    submit_recovered_turns,
)

# Launcher passes these when spawning ``python -P -m cascade.workspace.worker``.
ENV_LISTEN_FD = "CASCADE_SUPERVISOR_LISTEN_FD"
ENV_READINESS_FD = "CASCADE_SUPERVISOR_READINESS_FD"
ENV_LOCK_TOKEN = "CASCADE_SUPERVISOR_LOCK_TOKEN"
ENV_LOCK_FD = "CASCADE_SUPERVISOR_LOCK_FD"
ENV_LOG_STDERR_FD = "CASCADE_SUPERVISOR_LOG_STDERR_FD"
ENV_DESCRIPTOR_ENVELOPE = "CASCADE_SUPERVISOR_DESCRIPTOR"
ENV_ACTIVATION_REQUEST_ID = "CASCADE_SUPERVISOR_ACTIVATION_REQUEST_ID"
ENV_ACTIVATION_CANDIDATE_DIGEST = "CASCADE_SUPERVISOR_ACTIVATION_CANDIDATE_DIGEST"
ENV_ACTIVATION_EXEC_CHALLENGE = "CASCADE_SUPERVISOR_ACTIVATION_EXEC_CHALLENGE"

READINESS_MESSAGE = b"ready\n"
EXIT_UPDATE = 75
CANCEL_GRACE_S = 5.0


@dataclass(frozen=True)
class LauncherHandshake:
    listen_fd: int
    readiness_fd: int
    lock_fd: int
    lock_token: str
    workspace_root: str | None = None
    authority_manifest_id: str | None = None
    launcher_offer: ProtocolOffer | None = None


def _fail(message: str, *, code: int = 2) -> NoReturn:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def parse_launcher_handshake(
    environ: Mapping[str, str] | None = None,
) -> LauncherHandshake:
    """Return handshake fields or exit non-zero with a clear message."""

    env = environ if environ is not None else os.environ
    descriptor_raw = env.get(ENV_DESCRIPTOR_ENVELOPE)
    if descriptor_raw is not None:
        try:
            descriptor = parse_descriptor_envelope(descriptor_raw.encode("utf-8"))
            for fd in (
                descriptor.listen_fd, descriptor.readiness_fd, descriptor.lock_fd
            ):
                os.fstat(fd)
        except ProtocolPrerequisite as exc:
            _fail(f"launcher_protocol:{exc.code}: {exc.safe_message}")
        except UnicodeEncodeError:
            _fail("launcher_protocol:invalid_utf8: descriptor is not valid UTF-8")
        except OSError:
            _fail("launcher_protocol:invalid_descriptor: inherited descriptor is not open")
        return LauncherHandshake(
            listen_fd=descriptor.listen_fd,
            readiness_fd=descriptor.readiness_fd,
            lock_fd=descriptor.lock_fd,
            lock_token=descriptor.lock_token,
            workspace_root=descriptor.workspace_root,
            authority_manifest_id=descriptor.authority_manifest_id,
            launcher_offer=descriptor.launcher_offer,
        )

    missing = [
        name
        for name in (ENV_LISTEN_FD, ENV_READINESS_FD, ENV_LOCK_FD, ENV_LOCK_TOKEN)
        if not env.get(name)
    ]
    if missing:
        _fail(
            "cascade workspace worker requires launcher handshake env "
            f"({', '.join(missing)} missing); start via `cascade up`, not directly"
        )

    token = env[ENV_LOCK_TOKEN].strip()
    if not token:
        _fail(
            f"{ENV_LOCK_TOKEN} is empty; cascade workspace worker must run under the launcher"
        )

    try:
        listen_fd = int(env[ENV_LISTEN_FD])
        readiness_fd = int(env[ENV_READINESS_FD])
        lock_fd = int(env[ENV_LOCK_FD])
    except ValueError:
        _fail(
            f"{ENV_LISTEN_FD}, {ENV_READINESS_FD}, and {ENV_LOCK_FD} must be "
            "integer file descriptors"
        )

    return LauncherHandshake(
        listen_fd=listen_fd,
        readiness_fd=readiness_fd,
        lock_fd=lock_fd,
        lock_token=token,
    )


def _attach_launcher_log_stderr() -> None:
    """Duplicate the launcher's stderr onto fd 2 so logs survive stderr piping."""

    raw = os.environ.get(ENV_LOG_STDERR_FD)
    if not raw:
        return
    try:
        log_fd = int(raw)
    except ValueError:
        return
    try:
        os.dup2(log_fd, 2)
    except OSError:
        return


def _write_readiness(
    readiness_fd: int,
    runtime_identity: object,
    *,
    candidate_offer: ProtocolOffer | None = None,
    compatibility: CompatibilityDecision | None = None,
    admission_request: object | None = None,
) -> None:
    try:
        if candidate_offer is not None and compatibility is not None:
            body = make_readiness_envelope(
                runtime_identity=runtime_identity,
                candidate_offer=candidate_offer,
                compatibility=compatibility,
                admission_request=admission_request,  # type: ignore[arg-type]
            )
        else:
            body = json.dumps(
                runtime_identity, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        wire = READINESS_MESSAGE.rstrip(b"\n") + b" " + body + b"\n"
        if len(wire) > MAX_ENVELOPE_BYTES:
            raise ProtocolPrerequisite(
                "envelope_oversized", "worker readiness envelope exceeds 64 KiB"
            )
        os.write(readiness_fd, wire)
    except ProtocolPrerequisite as exc:
        _fail(f"launcher_protocol:{exc.code}: {exc.safe_message}")
    except OSError as exc:
        _fail(f"failed to write readiness to launcher pipe: {exc}")


def _await_admission(
    control_fd: int, *, request, launcher_generation: str, timeout: float = 30.0,
):
    import selectors

    deadline = time.monotonic() + timeout
    body = b""
    while b"\n" not in body:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ProtocolPrerequisite(
                "admission_ack_timeout", "launcher acknowledgement deadline expired"
            )
        with selectors.DefaultSelector() as poller:
            poller.register(control_fd, selectors.EVENT_READ)
            if not poller.select(remaining):
                continue
        chunk = os.read(control_fd, min(4096, MAX_ENVELOPE_BYTES + 1 - len(body)))
        if not chunk:
            raise ProtocolPrerequisite(
                "admission_ack_eof", "launcher closed the admission channel"
            )
        body += chunk
        if len(body) > MAX_ENVELOPE_BYTES:
            raise ProtocolPrerequisite(
                "envelope_oversized", "admission acknowledgement exceeds 64 KiB"
            )
    line, trailing = body.split(b"\n", 1)
    if trailing:
        raise ProtocolPrerequisite(
            "malformed_envelope", "admission channel contains trailing data"
        )
    return parse_admission_ack(
        line, expected=request, launcher_generation=launcher_generation
    )


def _worker_supervisor_status(
    workspace_root: Path,
    *,
    state: SupervisorState,
    last_error: LastError | None = None,
    next_action: str | None = None,
    runtime_identity: LoadedRuntimeIdentity | None = None,
) -> SupervisorStatus:
    existing = read_supervisor_status(workspace_root)
    now = utc_now_iso()
    previous_state = existing.get("state") if existing else None
    since = existing["since"] if existing and previous_state == state else now
    status: SupervisorStatus = {
        "state": state,
        "worker_pid": os.getpid(),
        "restart_count": int(existing.get("restart_count", 0)) if existing else 0,
        "last_error": last_error,
        "next_action": next_action,
        "trunk_lock_warning": existing.get("trunk_lock_warning") if existing else None,
        "since": since,
        "updated_at": now,
    }
    retained_identity = runtime_identity or (existing or {}).get("runtime_identity")
    if retained_identity is not None:
        status["runtime_identity"] = retained_identity
    retained_compatibility = (existing or {}).get("compatibility")
    if retained_compatibility is not None:
        status["compatibility"] = retained_compatibility
    retained_offer = (existing or {}).get("protocol_offer")
    if retained_offer is not None:
        status["protocol_offer"] = retained_offer
    launcher_pid = (existing or {}).get("launcher_pid")
    if isinstance(launcher_pid, int) and not isinstance(launcher_pid, bool):
        status["launcher_pid"] = launcher_pid
    launcher_start = (existing or {}).get("launcher_process_start_id")
    if isinstance(launcher_start, str):
        status["launcher_process_start_id"] = launcher_start
    upgrade_observation = (existing or {}).get("upgrade_process_observation")
    if isinstance(upgrade_observation, dict):
        status["upgrade_process_observation"] = upgrade_observation  # type: ignore[typeddict-item]
    return status


def _publish_worker_supervisor_state(
    workspace_root: Path,
    *,
    state: SupervisorState,
    last_error: LastError | None = None,
    next_action: str | None = None,
    runtime_identity: LoadedRuntimeIdentity | None = None,
) -> None:
    write_supervisor_status(
        workspace_root,
        _worker_supervisor_status(
            workspace_root,
            state=state,
            last_error=last_error,
            next_action=next_action,
            runtime_identity=runtime_identity,
        ),
    )


def drain_and_shutdown(
    server,
    server_thread: threading.Thread,
    *,
    root: Path,
    reason: Literal["update", "stop", "crash", "launcher_lost"],
    drain_seconds: float,
    launcher_parent_pid: int | None = None,
) -> bool:
    """Drain HTTP handlers and live turns, then shut down the War Room server."""

    from cascade.agent.turn_registry import cancel_live_turns, wait_until_idle
    from cascade.war_room.server import HTTP_HANDLER_JOIN_TIMEOUT_S, REQUEST_DEADLINE_S

    if reason != "launcher_lost":
        begin_drain()
    snapshot = server.snapshot_handler_threads()
    started = time.monotonic()
    if reason in ("crash", "launcher_lost"):
        turn_window = 0.0
    else:
        turn_window = drain_seconds

    def _launcher_parent_gone() -> bool:
        return (
            launcher_parent_pid is not None and os.getppid() != launcher_parent_pid
        )

    http_abandoned: list[str] = []
    cancelled_turn_count = 0

    def _http_join() -> None:
        http_abandoned.extend(
            server.join_handler_threads(snapshot, timeout=HTTP_HANDLER_JOIN_TIMEOUT_S)
        )

    def _wait_idle_or_parent_gone(timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if _launcher_parent_gone():
                return False
            if wait_until_idle(min(0.05, max(0.0, deadline - time.monotonic()))):
                return True
        return wait_until_idle(0.0)

    def _grace_after_agent_sigterm() -> None:
        deadline = time.monotonic() + CANCEL_GRACE_S
        while time.monotonic() < deadline:
            if _launcher_parent_gone():
                return
            wait_until_idle(min(0.05, max(0.0, deadline - time.monotonic())))

    def _turn_drain() -> None:
        nonlocal cancelled_turn_count
        if reason == "launcher_lost" or _launcher_parent_gone():
            cancelled_turn_count = len(cancel_live_turns())
            _grace_after_agent_sigterm()
            return
        if not _wait_idle_or_parent_gone(turn_window):
            cancelled_turn_count = len(cancel_live_turns())
            _wait_idle_or_parent_gone(CANCEL_GRACE_S)

    http_thread = threading.Thread(target=_http_join, name="worker-http-drain", daemon=True)
    turn_thread = threading.Thread(target=_turn_drain, name="worker-turn-drain", daemon=True)
    http_thread.start()
    turn_thread.start()
    http_thread.join()
    turn_thread.join()

    server.shutdown()
    final_abandoned = server.join_handler_threads(
        server.snapshot_handler_threads(),
        timeout=REQUEST_DEADLINE_S,
    )
    http_abandoned.extend(final_abandoned)
    server.server_close()
    server_thread.join(timeout=10)

    snapshot_names = {t.name for t in snapshot}
    abandoned_from_snapshot = {n for n in http_abandoned if n in snapshot_names}
    joined_handlers = len(snapshot) - len(abandoned_from_snapshot)
    elapsed = time.monotonic() - started
    sys.stderr.write(
        f"worker drain ({reason}): elapsed={elapsed:.1f}s "
        f"handlers_joined≈{max(0, joined_handlers)} "
        f"handlers_abandoned={len(http_abandoned)} "
        f"turns_cancelled={cancelled_turn_count}\n"
    )
    sys.stderr.flush()
    return bool(http_abandoned)


def run_worker(*, stop_event: threading.Event | None = None) -> tuple[int, bool]:
    """Run until operator stop (0), source update (75), or crash (other non-zero)."""

    handshake = parse_launcher_handshake()
    candidate_offer = build_protocol_offer()
    compatibility = assess_protocol_compatibility(
        handshake.launcher_offer, candidate_offer
    )
    if (
        handshake.launcher_offer is not None
        and compatibility["decision"] != "worker_only"
    ):
        _write_readiness(
            handshake.readiness_fd,
            None,
            candidate_offer=candidate_offer,
            compatibility=compatibility,
        )
        _fail(
            f"launcher_protocol:{compatibility['prerequisite_code']}: "
            f"{compatibility['message']}"
        )
    _attach_launcher_log_stderr()
    # Inherited ``handshake.lock_fd`` (supervisor lock) stays open until process exit.
    launcher_parent_pid = os.getppid()
    operator_stop = stop_event if stop_event is not None else threading.Event()

    def on_operator_stop(_signum: int, _frame: object | None) -> None:
        operator_stop.set()

    signal.signal(signal.SIGTERM, on_operator_stop)
    signal.signal(signal.SIGINT, on_operator_stop)

    from cascade.war_room.server import serve
    from cascade.war_room.human_auth import load_or_create_local_human_verifier
    from cascade.epic.local_dependency_executor import LocalBoundedDependencyExecutor
    from cascade.watchdog.audit_lane import HealthAuditLane, run_bounded_audit_pass
    from cascade.watchdog.audit_recovery import AuditRecoveryWorker
    from cascade.watchdog.audit_agent_lane import AuditInvestigationWorker
    from cascade.watchdog.config import (
        ConfigError,
        HealthAuditConfig,
        read_health_audit_config,
        worker_drain_seconds,
    )
    from cascade.watchdog.loop import run_watchdog

    ws = prepare_up()
    runtime_authority = authority_from_environment()
    if (
        handshake.workspace_root is not None
        and Path(handshake.workspace_root).resolve() != ws.path.resolve()
    ):
        _fail(
            "launcher_protocol:workspace_binding_mismatch: "
            "descriptor names another workspace"
        )
    manifest_id = runtime_authority.get("manifest_id") if runtime_authority else None
    if handshake.authority_manifest_id != manifest_id:
        _fail(
            "launcher_protocol:authority_binding_mismatch: "
            "descriptor authority does not match"
        )
    drain_seconds = worker_drain_seconds(ws.path)
    source_at_start = _source_fingerprint()
    source_changed = False
    blocked_preflight_fingerprint: str | None = None
    next_source_check_at = time.monotonic() + _SOURCE_CHECK_INTERVAL_SECONDS
    shutdown_reason: Literal["update", "stop", "crash", "launcher_lost"] = "stop"
    launcher_lost = False
    abnormal_exit = False
    handlers_abandoned = False
    audit_lane: HealthAuditLane | None = None
    audit_recovery: AuditRecoveryWorker | None = None
    audit_investigations: AuditInvestigationWorker | None = None

    def should_stop() -> bool:
        nonlocal next_source_check_at, source_changed, shutdown_reason, launcher_lost
        nonlocal blocked_preflight_fingerprint
        if os.getppid() != launcher_parent_pid:
            shutdown_reason = "launcher_lost"
            launcher_lost = True
            return True
        if operator_stop.is_set():
            begin_drain()
            shutdown_reason = "stop"
            return True
        now = time.monotonic()
        if now < next_source_check_at:
            return False
        next_source_check_at = now + _SOURCE_CHECK_INTERVAL_SECONDS
        fingerprint = _source_fingerprint()
        if fingerprint == source_at_start:
            return False
        if fingerprint == blocked_preflight_fingerprint:
            return False
        preflight = run_update_preflight(ws.path)
        if not preflight.ok:
            blocked_preflight_fingerprint = fingerprint
            _publish_worker_supervisor_state(
                ws.path,
                state="update_blocked",
                last_error={
                    "exit_code": preflight.exit_code,
                    "stderr_tail": preflight.stderr_tail or None,
                    "message": preflight.message,
                },
                next_action="Fix the syntax error and save again.",
            )
            return False
        blocked_preflight_fingerprint = None
        _publish_worker_supervisor_state(
            ws.path,
            state="serving",
            last_error=None,
            next_action=None,
        )
        source_changed = True
        begin_drain()
        shutdown_reason = "update"
        return True

    try:
        # Duplicate the inherited descriptor so retained exception frames cannot
        # later close a descriptor number that the embedding process has reused.
        # In the normal worker process both copies close together at process exit.
        listen_socket = socket.socket(fileno=os.dup(handshake.listen_fd))
    except OSError as exc:
        _fail(f"invalid inherited listen fd {handshake.listen_fd}: {exc}")

    # Resolve and measure lazy recovery entry points only after inherited process
    # descriptors are adopted, but before HTTP or watchdog work is admitted.
    from cascade.watchdog.capabilities import default_capability_registry
    runtime_identity = loaded_runtime_identity(
        runtime_authority,
        workspace_root=ws.path,
        capability_generation=default_capability_registry().fingerprint(),
        started_at=utc_now_iso(),
    )
    admission_gate = AdmissionGate()
    worker_generation = candidate_identity_digest(candidate_offer)
    activation_request_id = os.environ.get(ENV_ACTIVATION_REQUEST_ID)
    activation_candidate_digest = os.environ.get(ENV_ACTIVATION_CANDIDATE_DIGEST)
    activation_exec_challenge = os.environ.get(ENV_ACTIVATION_EXEC_CHALLENGE)
    activation_values = (
        activation_request_id, activation_candidate_digest, activation_exec_challenge
    )
    if any(value is not None for value in activation_values) and not all(
        isinstance(value, str) and value for value in activation_values
    ):
        _fail("launcher_protocol:activation_identity_incomplete: activation identity is incomplete")
    admission_request = make_admission_request(
        request_id=activation_request_id or f"local-{uuid.uuid4().hex}",
        candidate_digest=activation_candidate_digest or worker_generation,
        worker_generation=worker_generation,
        worker_pid=os.getpid(),
        process_identity=runtime_identity["process_start_id"],
    )

    human_verifier = load_or_create_local_human_verifier(ws.path)
    server = serve(
        root=ws.path,
        listen_socket=listen_socket,
        draining=draining_event(),
        human_identity_verifier=human_verifier,
        dependency_executor=LocalBoundedDependencyExecutor(ws.path),
        admission_gate=admission_gate,
    )
    print(
        "War Room authorized actions: "
        f"http://127.0.0.1:{server.server_port}/#human_token={human_verifier.token}",
        file=sys.stderr,
    )
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    from cascade.workspace.supervisor_readiness import (
        observe_http_live,
        observe_startup_phase,
    )

    observe_http_live(live=True)
    _write_readiness(
        handshake.readiness_fd,
        runtime_identity,
        candidate_offer=candidate_offer if handshake.launcher_offer is not None else None,
        compatibility=compatibility if handshake.launcher_offer is not None else None,
        admission_request=admission_request if handshake.launcher_offer is not None else None,
    )
    try:
        ack = _await_admission(
            handshake.readiness_fd,
            request=admission_request,
            launcher_generation=handshake.launcher_offer["source_generation"] if handshake.launcher_offer else "legacy",
        )
        admission_gate.admit(ack)
        server.enable_work()
    except ProtocolPrerequisite as exc:
        admission_gate.refuse(exc.code)
        _fail(f"launcher_protocol:{exc.code}: {exc.safe_message}")
    observe_startup_phase("recovery")

    # This supervisor-owned lane must be live before any startup maintenance
    # that can block on Git or worktree state.  The pass callback is deliberately
    # a narrow seam: bounded observation and repair admission are added without
    # moving scheduling back into the ordinary watchdog chain.
    try:
        audit_config = read_health_audit_config(ws.path)
        audit_recovery = AuditRecoveryWorker(ws.path)
        if audit_config.enabled:
            audit_investigations = AuditInvestigationWorker(
                ws.path, interval_seconds=audit_config.interval_seconds,
            ).start()
        audit_lane = HealthAuditLane(
            root=ws.path,
            config=audit_config,
            run_pass=lambda cursor, cancel: run_bounded_audit_pass(
                ws.path, cursor, cancel
            ),
            handoff=audit_recovery.submit,
            stop_event=operator_stop,
        ).start()
        server.health_audit_request = getattr(audit_lane, "request_manual_pass", None)
    except ConfigError as exc:
        print(f"health audit configuration error: {exc}", file=sys.stderr)
        # Invalid periodic settings fail closed for scheduling, but the
        # authenticated manual diagnostic remains available to the operator.
        audit_recovery = AuditRecoveryWorker(ws.path)
        audit_lane = HealthAuditLane(
            root=ws.path,
            config=HealthAuditConfig(enabled=False),
            run_pass=lambda cursor, cancel: run_bounded_audit_pass(
                ws.path, cursor, cancel
            ),
            handoff=audit_recovery.submit,
            stop_event=operator_stop,
        ).start()
        server.health_audit_request = getattr(audit_lane, "request_manual_pass", None)
    except OSError as exc:
        print(f"health audit runtime state unavailable: {exc}", file=sys.stderr)

    try:
        repair_registered_worktrees(ws.path)

        def _submit_recovery() -> None:
            submit_recovered_turns(ws.path)

        threading.Thread(
            target=_submit_recovery,
            name="worker-recovery",
            daemon=True,
        ).start()
        run_watchdog(root=ws.path, stop_when=should_stop)
    except BaseException:
        abnormal_exit = True
        if not operator_stop.is_set() and not source_changed:
            shutdown_reason = "crash"
        raise
    finally:
        if audit_lane is not None:
            audit_lane.stop(timeout=5.0)
        if audit_recovery is not None:
            audit_recovery.stop(timeout=5.0)
        if audit_investigations is not None:
            audit_investigations.stop(timeout=5.0)
        if abnormal_exit and not operator_stop.is_set() and not source_changed:
            shutdown_reason = "crash"
        elif launcher_lost:
            shutdown_reason = "launcher_lost"
        elif operator_stop.is_set():
            shutdown_reason = "stop"
        elif source_changed:
            shutdown_reason = "update"
        handlers_abandoned = drain_and_shutdown(
            server,
            server_thread,
            root=ws.path,
            reason=shutdown_reason,
            drain_seconds=drain_seconds,
            launcher_parent_pid=launcher_parent_pid,
        )
        if abnormal_exit and handlers_abandoned:
            traceback.print_exc()
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(1)

    if launcher_lost:
        return 1, handlers_abandoned
    if operator_stop.is_set():
        return 0, handlers_abandoned
    if source_changed:
        return EXIT_UPDATE, handlers_abandoned
    return 0, handlers_abandoned


def main() -> None:
    try:
        code, handlers_abandoned = run_worker()
    except WorkspaceError as exc:
        _fail(str(exc))
    except SystemExit:
        raise
    except Exception:
        raise
    else:
        if handlers_abandoned:
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(code)
        raise SystemExit(code)


if __name__ == "__main__":
    main()
