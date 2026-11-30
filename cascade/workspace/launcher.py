"""Stdlib-only ``cascade up`` launcher loop.

After ``cascade.workspace.up`` validates the workspace and binds the listen
socket, this module owns worker spawn, process-group sweep, a post-exit hook,
and relaunch. It must not import changing Cascade packages.
"""

from __future__ import annotations

import hashlib
import json
import os
import selectors
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from cascade.workspace.degraded_responder import serve_one_degraded_request
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.git_lock_sweep import GitLockSweepResult, sweep_stale_git_locks
from cascade.workspace.launcher_protocol import (
    MAX_ENVELOPE_BYTES,
    CompatibilityDecision,
    ProtocolOffer,
    ProtocolPrerequisite,
    ReadinessEnvelope,
    assess_protocol_compatibility,
    build_protocol_offer,
    candidate_identity_digest,
    make_admission_ack,
    make_descriptor_envelope,
    parse_readiness_envelope,
)
from cascade.workspace.source_fingerprint import source_fingerprint
from cascade.workspace.runtime_identity import (
    ENV_RUNTIME_AUTHORITY,
    LoadedRuntimeIdentity,
    RuntimeAuthority,
    _read_process_start,
    encode_runtime_authority,
    validate_runtime_authority,
    verify_loaded_runtime_identity,
)
from cascade.workspace.supervisor_status import (
    LastError,
    SupervisorState,
    SupervisorStatus,
    UpgradeProcessObservation,
    read_supervisor_status,
    utc_now_iso,
    write_supervisor_status,
)

if TYPE_CHECKING:
    from cascade.workspace.lock import SupervisorLock
    from cascade.workspace.upgrade_candidate import PreparedCandidate

EXIT_UPDATE = 75
POST_READY_CRASH_DELAY_S = 1.0
BACKOFF_INITIAL_S = 1.0
BACKOFF_MAX_S = 30.0
MAX_PRE_READY_ATTEMPTS = 5
READY_RESET_S = 60.0
UPGRADE_OBSERVATION_REFRESH_S = 3.0
STDERR_TAIL_MAX_BYTES = 8192
LISTEN_BACKLOG = 64
READINESS_TIMEOUT_S = 300.0
READINESS_MESSAGE = b"ready\n"

ENV_LISTEN_FD = "CASCADE_SUPERVISOR_LISTEN_FD"
ENV_READINESS_FD = "CASCADE_SUPERVISOR_READINESS_FD"
ENV_LOCK_TOKEN = "CASCADE_SUPERVISOR_LOCK_TOKEN"
ENV_LOCK_FD = "CASCADE_SUPERVISOR_LOCK_FD"
ENV_LOG_STDERR_FD = "CASCADE_SUPERVISOR_LOG_STDERR_FD"
ENV_DESCRIPTOR_ENVELOPE = "CASCADE_SUPERVISOR_DESCRIPTOR"
ENV_ACTIVATION_REQUEST_ID = "CASCADE_SUPERVISOR_ACTIVATION_REQUEST_ID"
ENV_ACTIVATION_CANDIDATE_DIGEST = "CASCADE_SUPERVISOR_ACTIVATION_CANDIDATE_DIGEST"
ENV_ACTIVATION_EXEC_CHALLENGE = "CASCADE_SUPERVISOR_ACTIVATION_EXEC_CHALLENGE"

_WORKER_MODULE = "cascade.workspace.worker"
_CASCADE_SOURCE_PARENT = str(Path(__file__).resolve().parents[2])


def _retained_observer_boot_measurement() -> tuple[Path, str | None]:
    """Measure the retained observer before mutable source is watched."""

    source_path = Path(__file__).with_name("upgrade_observer.py").resolve()
    try:
        digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    except OSError:
        digest = None
    return source_path, digest


class _StopRequested(Exception):
    """Internal control flow for a stop requested during worker startup."""


class _EscalatedStop(Exception):
    """Second operator signal while stopping: kill worker group and exit."""


@dataclass(frozen=True)
class LauncherTransitionRequest:
    """One exact activation delivered to the lock-owning launcher."""

    prepared_candidate: "PreparedCandidate"
    authority: object
    resume: bool = False
    recovery_from_request_id: str | None = None
    authority_reference: Path | None = None


@dataclass
class _OperatorStopState:
    requested: bool = False
    worker_stop_forwarded: bool = False
    escalate: bool = False


@dataclass
class _LauncherStatusContext:
    workspace_root: Path
    restart_count: int = 0
    worker_pid: int | None = None
    last_error: LastError | None = None
    next_action: str | None = None
    trunk_lock_warning: str | None = None
    runtime_identity: LoadedRuntimeIdentity | None = None
    compatibility: CompatibilityDecision | None = None
    protocol_offer: ProtocolOffer | None = None
    launcher_pid: int = field(default_factory=os.getpid)
    launcher_process_start_id: str | None = None
    upgrade_process_observation: UpgradeProcessObservation | None = None
    _state: SupervisorState = "restarting"
    _since: str = field(default_factory=utc_now_iso)

    def apply_sweep(self, sweep: GitLockSweepResult) -> None:
        if sweep.trunk_index_lock_path is not None:
            self.trunk_lock_warning = sweep.trunk_index_lock_path

    def snapshot_status(self) -> SupervisorStatus:
        status: SupervisorStatus = {
            "state": self._state,
            "worker_pid": self.worker_pid,
            "restart_count": self.restart_count,
            "last_error": self.last_error,
            "next_action": self.next_action,
            "trunk_lock_warning": self.trunk_lock_warning,
            "since": self._since,
            "updated_at": utc_now_iso(),
        }
        if self.runtime_identity is not None:
            status["runtime_identity"] = self.runtime_identity
        if self.compatibility is not None:
            status["compatibility"] = self.compatibility
        if self.protocol_offer is not None:
            status["protocol_offer"] = self.protocol_offer
        status["launcher_pid"] = self.launcher_pid
        if self.launcher_process_start_id is not None:
            status["launcher_process_start_id"] = self.launcher_process_start_id
        if self.upgrade_process_observation is not None:
            status["upgrade_process_observation"] = self.upgrade_process_observation
        return status


class _StderrForwarder:
    """Forward worker stderr to the launcher and keep a bounded tail."""

    def __init__(self, *, max_bytes: int = STDERR_TAIL_MAX_BYTES) -> None:
        self._max_bytes = max_bytes
        self._tail = ""
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def start(self, stream: object) -> None:
        self._thread = threading.Thread(
            target=self._run,
            args=(stream,),
            name="launcher-worker-stderr",
            daemon=True,
        )
        self._thread.start()

    def _run(self, stream: object) -> None:
        readline = getattr(stream, "readline", None)
        if readline is None:
            return
        while True:
            try:
                chunk = readline()
            except (OSError, ValueError):
                break
            if not chunk:
                break
            try:
                sys.stderr.buffer.write(chunk)
                sys.stderr.buffer.flush()
            except OSError:
                pass
            text = chunk.decode("utf-8", errors="replace")
            with self._lock:
                self._tail += text
                if len(self._tail) > self._max_bytes:
                    self._tail = self._tail[-self._max_bytes :]

    def tail(self) -> str:
        with self._lock:
            return self._tail

    def join(self, timeout: float | None = None) -> None:
        if self._thread is not None:
            self._thread.join(timeout=timeout)


def _launcher_transition(
    ctx: _LauncherStatusContext,
    *,
    state: SupervisorState,
    log_line: str,
    worker_pid: int | None | object = ...,
    last_error: LastError | None | object = ...,
    next_action: str | None | object = ...,
) -> None:
    print(log_line, file=sys.stderr)
    if state != ctx._state:
        ctx._state = state
        ctx._since = utc_now_iso()
    if worker_pid is not ...:
        ctx.worker_pid = worker_pid  # type: ignore[assignment]
    if last_error is not ...:
        ctx.last_error = last_error  # type: ignore[assignment]
    if next_action is not ...:
        ctx.next_action = next_action  # type: ignore[assignment]
    status: SupervisorStatus = {
        "state": ctx._state,
        "worker_pid": ctx.worker_pid,
        "restart_count": ctx.restart_count,
        "last_error": ctx.last_error,
        "next_action": ctx.next_action,
        "trunk_lock_warning": ctx.trunk_lock_warning,
        "since": ctx._since,
        "updated_at": utc_now_iso(),
    }
    if ctx.runtime_identity is not None:
        status["runtime_identity"] = ctx.runtime_identity
    if ctx.compatibility is not None:
        status["compatibility"] = ctx.compatibility
    if ctx.protocol_offer is not None:
        status["protocol_offer"] = ctx.protocol_offer
    status["launcher_pid"] = ctx.launcher_pid
    if ctx.launcher_process_start_id is not None:
        status["launcher_process_start_id"] = ctx.launcher_process_start_id
    if ctx.upgrade_process_observation is not None:
        status["upgrade_process_observation"] = ctx.upgrade_process_observation
    write_supervisor_status(ctx.workspace_root, status)


def bind_listen_socket(*, host: str, port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, port))
        sock.listen(LISTEN_BACKLOG)
    except OSError:
        sock.close()
        raise
    return sock


def post_worker_exit(workspace_root: Path) -> GitLockSweepResult:
    """Hook after the worker process group is gone: sweep stale git locks."""

    return sweep_stale_git_locks(workspace_root)


def _readable(fileobj: int | socket.socket, timeout: float) -> bool:
    """Wait for readiness without ``select()``'s low file descriptor limit."""

    with selectors.DefaultSelector() as poller:
        poller.register(fileobj, selectors.EVENT_READ)
        return bool(poller.select(timeout))


def _wait_readiness(
    readiness_fd: int,
    *,
    proc: subprocess.Popen[bytes],
    stop_requested: Callable[[], bool],
) -> object | None:
    buf = b""
    deadline = time.monotonic() + READINESS_TIMEOUT_S
    while b"\n" not in buf:
        if stop_requested():
            raise _StopRequested
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ProtocolPrerequisite(
                "startup_deadline_exceeded",
                "worker readiness exceeded the absolute startup deadline",
                deterministic=False,
            )
        if not _readable(readiness_fd, min(remaining, 0.2)):
            if proc.poll() is not None:
                raise RuntimeError(
                    f"worker exited before readiness (code {proc.returncode})"
                )
            continue
        chunk = os.read(readiness_fd, 4096)
        if not chunk:
            raise ProtocolPrerequisite(
                "readiness_incomplete",
                "worker readiness ended before one envelope was received",
            )
        buf += chunk
        if len(buf) > MAX_ENVELOPE_BYTES:
            raise ProtocolPrerequisite(
                "envelope_oversized", "worker readiness envelope exceeds 64 KiB"
            )
    line, trailing = buf.split(b"\n", 1)
    if trailing:
        raise ProtocolPrerequisite(
            "malformed_envelope", "worker readiness contains trailing data"
        )
    if line == READINESS_MESSAGE.rstrip(b"\n"):
        return None
    prefix = READINESS_MESSAGE.rstrip(b"\n") + b" "
    if not line.startswith(prefix):
        raise ProtocolPrerequisite(
            "malformed_envelope", "worker readiness has unsupported framing"
        )
    body = line[len(prefix) :]
    try:
        decoded = parse_readiness_envelope(body)
    except ProtocolPrerequisite as protocol_error:
        # A structured receipt from an older local worker is retained only as
        # explicitly unverified startup. Deployment-authorized startup requires
        # the versioned envelope and is checked by the caller.
        try:
            legacy = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise protocol_error
        if not isinstance(legacy, dict) or "kind" in legacy or "version" in legacy:
            raise protocol_error
        return legacy
    return decoded


def _kill_worker_group(
    pgid: int, *, proc: subprocess.Popen[bytes] | None = None
) -> None:
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    grace_deadline = time.monotonic() + 5.0
    while time.monotonic() < grace_deadline:
        if proc is not None:
            proc.poll()
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _backoff_delay_s(restart_count: int) -> float:
    """Exponential backoff after a pre-ready failure (1s doubling, capped at 30s)."""

    if restart_count <= 0:
        return BACKOFF_INITIAL_S
    exponent = min(restart_count - 1, 20)
    return min(BACKOFF_INITIAL_S * (2**exponent), BACKOFF_MAX_S)


def _wait_for_delay(
    delay_s: float, stop_requested: Callable[[], bool]
) -> bool:
    """Return false when shutdown interrupts a restart delay."""

    deadline = time.monotonic() + delay_s
    while time.monotonic() < deadline:
        if stop_requested():
            return False
        time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))
    return not stop_requested()


def _pre_ready_next_action(restart_count: int) -> str:
    if restart_count >= MAX_PRE_READY_ATTEMPTS:
        return (
            "Fix the worker error and save Cascade source; the launcher will "
            "retry automatically on the next change. To retry now, stop and "
            "rerun `cascade up`."
        )
    return (
        "The launcher is retrying with exponential backoff. Fix source errors "
        "or wait for the next automatic attempt."
    )


def _run_degraded_responder(
    *,
    listen_sock: socket.socket,
    status_ctx: _LauncherStatusContext,
    stop_requested: Callable[[], bool],
    stop_state: _OperatorStopState,
) -> bool:
    """Hold the listen socket and serve 503 until source changes. Returns True to relaunch."""

    fingerprint_at_entry = source_fingerprint()
    _launcher_transition(
        status_ctx,
        state="degraded",
        log_line="cascade launcher: degraded (worker unavailable)",
        worker_pid=None,
        next_action=(
            status_ctx.next_action
            or _pre_ready_next_action(status_ctx.restart_count)
        ),
    )
    while True:
        if stop_state.escalate or stop_requested():
            return False
        if source_fingerprint() != fingerprint_at_entry:
            status_ctx.restart_count = 0
            # A stopped worker's receipt must never survive into a new spawn.
            status_ctx.runtime_identity = None
            status_ctx.upgrade_process_observation = None
            status_ctx.compatibility = None
            _launcher_transition(
                status_ctx,
                state="restarting",
                log_line="cascade launcher: source changed, relaunching worker",
                worker_pid=None,
            )
            return True
        if not _readable(listen_sock, 0.5):
            continue
        try:
            conn, _addr = listen_sock.accept()
        except OSError:
            continue
        with conn:
            status = read_supervisor_status(status_ctx.workspace_root)
            if status is None:
                status = status_ctx.snapshot_status()
            serve_one_degraded_request(
                conn,
                workspace_root=status_ctx.workspace_root,
                status=status,
            )


def _spawn_worker(
    *,
    workspace_root: Path,
    listen_fd: int,
    lock_fd: int,
    lock_token: str,
    runtime_authority: RuntimeAuthority | None,
    launcher_offer: ProtocolOffer,
    executable: str | None = None,
    import_root: str | None = None,
    activation_request_id: str | None = None,
    activation_candidate_digest: str | None = None,
    exec_challenge: str | None = None,
) -> tuple[subprocess.Popen[bytes], int, int]:
    activation_values = (activation_request_id, activation_candidate_digest, exec_challenge)
    if any(value is not None for value in activation_values) and not all(
        isinstance(value, str) and value for value in activation_values
    ):
        raise ValueError("activation worker identity must be complete")
    readiness_parent, readiness_child = socket.socketpair()
    readiness_r = readiness_parent.detach()
    readiness_w = readiness_child.detach()
    env = os.environ.copy()
    env[ENV_LISTEN_FD] = str(listen_fd)
    env[ENV_READINESS_FD] = str(readiness_w)
    env[ENV_LOCK_FD] = str(lock_fd)
    env[ENV_LOCK_TOKEN] = lock_token
    authority_manifest_id = (
        runtime_authority.get("manifest_id") if runtime_authority is not None else None
    )
    descriptor = make_descriptor_envelope(
        listen_fd=listen_fd,
        readiness_fd=readiness_w,
        lock_fd=lock_fd,
        lock_token=lock_token,
        workspace_root=workspace_root,
        authority_manifest_id=authority_manifest_id,
        launcher_offer=launcher_offer,
    )
    env[ENV_DESCRIPTOR_ENVELOPE] = descriptor.decode("utf-8")
    if runtime_authority is not None:
        env[ENV_RUNTIME_AUTHORITY] = encode_runtime_authority(runtime_authority)
    else:
        env.pop(ENV_RUNTIME_AUTHORITY, None)
    if any(value is not None for value in activation_values):
        env[ENV_ACTIVATION_REQUEST_ID] = activation_request_id or ""
        env[ENV_ACTIVATION_CANDIDATE_DIGEST] = activation_candidate_digest or ""
        env[ENV_ACTIVATION_EXEC_CHALLENGE] = exec_challenge or ""
    else:
        env.pop(ENV_ACTIVATION_REQUEST_ID, None)
        env.pop(ENV_ACTIVATION_CANDIDATE_DIGEST, None)
        env.pop(ENV_ACTIVATION_EXEC_CHALLENGE, None)
    log_stderr_fd = os.dup(2)
    env[ENV_LOG_STDERR_FD] = str(log_stderr_fd)
    selected_import_root = import_root or _CASCADE_SOURCE_PARENT
    current_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        selected_import_root
        if not current_pythonpath
        else os.pathsep.join((selected_import_root, current_pythonpath))
    )

    argv = [executable or sys.executable, "-P", "-m", _WORKER_MODULE]
    if exec_challenge is not None:
        argv.append(f"--cascade-exec-challenge={exec_challenge}")

    try:
        proc = subprocess.Popen(
            # The workspace may itself contain a Cascade repair.  Safe-path
            # mode prevents that cwd copy from preceding the launcher's
            # reviewed source parent on sys.path.
            argv,
            cwd=workspace_root,
            env=env,
            pass_fds=(listen_fd, readiness_w, lock_fd, log_stderr_fd),
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except BaseException:
        os.close(readiness_r)
        os.close(readiness_w)
        os.close(log_stderr_fd)
        raise
    else:
        os.close(readiness_w)
        os.close(log_stderr_fd)
    pgid = proc.pid
    return proc, readiness_r, pgid


def activate_launcher_transition(
    request: LauncherTransitionRequest,
    *,
    workspace_root: Path,
    listen_fd: int,
    lock: "SupervisorLock",
    lock_token: str,
    old_worker: subprocess.Popen[bytes] | None,
    old_process_group: int | None,
    launcher_offer: ProtocolOffer,
    runtime_authority: RuntimeAuthority | None,
    runtime_authority_key: Path | None,
    runtime_authority_reference: Path | None = None,
    retained_observer_source: Path | None = None,
    retained_observer_sha256: str | None = None,
    expected_capability_generation: str,
):
    """Route one exact request through the live launcher owner.

    A compatible request returns the admitted replacement worker.  An
    incompatible request replaces this launcher with ``execve`` and does not
    return.  Both paths use the same listener and flock description.
    """

    from cascade.workspace.full_pair_activation import (
        _validate_candidate_runtime_authority,
        activate_full_pair,
    )
    from cascade.workspace.supervisor_transition import (
        recover_supervisor_transition,
        request_supervisor_transition,
        resume_supervisor_transition,
    )
    from cascade.workspace.worker_activation import activate_worker_only

    candidate = request.prepared_candidate
    if Path(candidate["workspace_root"]).resolve() != Path(workspace_root).resolve():
        raise ProtocolPrerequisite(
            "candidate_evidence_changed", "activation workspace differs from the launcher"
        )
    if runtime_authority is None or runtime_authority_key is None:
        raise ProtocolPrerequisite(
            "deployment_authority_required",
            "activation requires current runtime authority and its trust key",
        )
    candidate_runtime_authority = runtime_authority
    if request.authority != runtime_authority:
        if not isinstance(request.authority, dict):
            raise ProtocolPrerequisite(
                "deployment_authority_required", "candidate runtime authority is invalid"
            )
        _validate_candidate_runtime_authority(
            candidate,
            request.authority,  # type: ignore[arg-type]
            runtime_authority_key,
        )
        candidate_runtime_authority = request.authority  # type: ignore[assignment]
    coordinator_resume = request.resume
    candidate_authority_reference = request.authority_reference or runtime_authority_reference
    if request.recovery_from_request_id is not None:
        recover_supervisor_transition(
            request.recovery_from_request_id,
            candidate,
            request.authority,
            lock=lock,
        )
        coordinator_resume = False
    elif request.resume:
        # The public resume boundary performs the first exact evidence reread.
        # The selected coordinator then adopts the same record into its writer
        # fence and performs stage-specific live reconciliation.
        resume_supervisor_transition(
            candidate["request_id"],
            authority=request.authority,
            workspace_root=workspace_root,
            lock=lock,
            current_launcher_offer=launcher_offer,
        )
    else:
        request_supervisor_transition(
            candidate["request_id"],
            candidate,
            request.authority,
            lock=lock,
            authority_reference=candidate_authority_reference,
        )

    compatibility = assess_protocol_compatibility(
        launcher_offer, candidate["candidate_offer"]  # type: ignore[arg-type]
    )
    if compatibility["decision"] == "worker_only":
        return activate_worker_only(
            workspace_root=workspace_root,
            listen_fd=listen_fd,
            lock=lock,
            lock_token=lock_token,
            old_worker=old_worker,
            old_process_group=old_process_group,
            launcher_offer=launcher_offer,
            prepared_candidate=candidate,
            authority=request.authority,
            runtime_authority=candidate_runtime_authority,
            expected_capability_generation=expected_capability_generation,
            resume=coordinator_resume,
            recovery_authority_reference=candidate_authority_reference,
        )
    if compatibility["decision"] == "full_launcher_required":
        return activate_full_pair(
            workspace_root=workspace_root,
            listen_fd=listen_fd,
            lock=lock,
            old_worker=old_worker,
            old_process_group=old_process_group,
            launcher_offer=launcher_offer,
            prepared_candidate=candidate,
            authority=request.authority,
            runtime_authority=candidate_runtime_authority,
            runtime_authority_key=runtime_authority_key,
            resume=coordinator_resume,
            recovery_authority_reference=candidate_authority_reference,
            retained_observer_source=retained_observer_source,
            retained_observer_sha256=retained_observer_sha256,
        )
    raise ProtocolPrerequisite(
        compatibility["prerequisite_code"] or "protocol_incompatible",
        compatibility["message"],
    )


def run_launcher_loop(
    *,
    workspace_root: Path,
    listen_sock: socket.socket,
    lock_token: str,
    lock_fd: int,
    stop_when: Callable[[], bool] | None = None,
    runtime_authority: RuntimeAuthority | None = None,
    runtime_authority_key: Path | None = None,
    runtime_authority_reference: Path | None = None,
    expected_capability_generation: str = "",
    supervisor_lock: "SupervisorLock | None" = None,
    transition_request: Callable[[], LauncherTransitionRequest | None] | None = None,
) -> None:
    """Spawn workers on ``listen_sock`` until operator stop or ``stop_when``."""

    # This offer and import/source identity are measured once, before mutable
    # source is watched or any candidate worker is spawned.
    launcher_offer = build_protocol_offer()
    retained_observer_source, retained_observer_sha256 = (
        _retained_observer_boot_measurement()
    )
    if runtime_authority is not None:
        if runtime_authority_key is None:
            raise WorkspaceError("runtime authority key is required")
        validate_runtime_authority(runtime_authority, authority_key=runtime_authority_key)

    listen_fd = listen_sock.fileno()
    stop_state = _OperatorStopState()
    installed_signal_handlers = threading.current_thread() is threading.main_thread()
    previous_handlers: dict[int, signal.Handlers] = {}
    try:
        launcher_process_start_id = _read_process_start(os.getpid())[1]
    except WorkspaceError:
        launcher_process_start_id = None
    status_ctx = _LauncherStatusContext(
        workspace_root=workspace_root,
        protocol_offer=launcher_offer,
        launcher_process_start_id=launcher_process_start_id,
    )

    def on_operator_signal(_signum: int, _frame: object | None) -> None:
        if stop_state.requested and stop_state.worker_stop_forwarded:
            stop_state.escalate = True
        stop_state.requested = True

    if installed_signal_handlers:
        for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
            previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, on_operator_signal)

    def stop_requested() -> bool:
        return stop_state.requested or (stop_when is not None and stop_when())

    def raise_if_escalated(
        pgid: int, *, proc: subprocess.Popen[bytes] | None = None
    ) -> None:
        if not stop_state.escalate:
            return
        _kill_worker_group(pgid, proc=proc)
        if proc is not None:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
        raise _EscalatedStop()

    try:
        while True:
            if stop_requested():
                return

            # A stopped worker's receipt must never survive into a new spawn.
            status_ctx.runtime_identity = None
            status_ctx.upgrade_process_observation = None
            _launcher_transition(
                status_ctx,
                state="restarting",
                log_line="cascade launcher: restarting worker",
                worker_pid=None,
                last_error=None,
            )

            if runtime_authority is not None:
                if runtime_authority_key is None:
                    raise WorkspaceError("runtime authority key is required")
                validate_runtime_authority(
                    runtime_authority, authority_key=runtime_authority_key
                )

            proc, readiness_fd, pgid = _spawn_worker(
                workspace_root=workspace_root,
                listen_fd=listen_fd,
                lock_fd=lock_fd,
                lock_token=lock_token,
                runtime_authority=runtime_authority,
                launcher_offer=launcher_offer,
            )
            stderr_forwarder = _StderrForwarder()
            if proc.stderr is not None:
                stderr_forwarder.start(proc.stderr)

            def _finalize_worker() -> None:
                _kill_worker_group(pgid, proc=proc)
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
                stderr_forwarder.join(timeout=2.0)
                status_ctx.apply_sweep(post_worker_exit(workspace_root))

            def _handle_pre_ready_failure(
                exc: BaseException, *, deterministic: bool = False
            ) -> bool:
                """Return True to continue the outer spawn loop, False to exit the launcher."""

                status_ctx.restart_count = (
                    MAX_PRE_READY_ATTEMPTS
                    if deterministic
                    else status_ctx.restart_count + 1
                )
                _kill_worker_group(pgid, proc=proc)
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
                stderr_forwarder.join(timeout=2.0)
                exit_code = proc.returncode
                prerequisite_code = (
                    exc.code if isinstance(exc, ProtocolPrerequisite) else None
                )
                next_action = (
                    exc.safe_message
                    if isinstance(exc, ProtocolPrerequisite) and exc.deterministic
                    else _pre_ready_next_action(status_ctx.restart_count)
                )
                _launcher_transition(
                    status_ctx,
                    state="restarting",
                    log_line=f"cascade launcher: worker readiness failed: {exc}",
                    worker_pid=proc.pid,
                    last_error={
                        "code": prerequisite_code,
                        "exit_code": exit_code,
                        "stderr_tail": stderr_forwarder.tail() or None,
                        "message": str(exc),
                    },
                    next_action=next_action,
                )
                status_ctx.apply_sweep(post_worker_exit(workspace_root))
                if status_ctx.restart_count >= MAX_PRE_READY_ATTEMPTS:
                    return _run_degraded_responder(
                        listen_sock=listen_sock,
                        status_ctx=status_ctx,
                        stop_requested=stop_requested,
                        stop_state=stop_state,
                    )
                delay = _backoff_delay_s(status_ctx.restart_count)
                return _wait_for_delay(delay, stop_requested)

            try:
                readiness_identity = _wait_readiness(
                    readiness_fd,
                    proc=proc,
                    stop_requested=stop_requested,
                )
                admission_request = None
                if isinstance(readiness_identity, ReadinessEnvelope):
                    envelope = readiness_identity
                    decision = assess_protocol_compatibility(
                        launcher_offer, envelope.candidate_offer
                    )
                    status_ctx.compatibility = decision
                    if decision["decision"] != "worker_only":
                        raise ProtocolPrerequisite(
                            decision["prerequisite_code"] or "protocol_incompatible",
                            decision["message"],
                        )
                    admission_request = envelope.admission_request
                    readiness_identity = envelope.runtime_identity
                elif runtime_authority is not None:
                    raise ProtocolPrerequisite(
                        "versioned_readiness_required",
                        "Deployment-authorized startup requires a versioned readiness envelope.",
                    )
                else:
                    status_ctx.compatibility = {
                        "version": 1,
                        "decision": "refused",
                        "prerequisite_code": "local_startup_unverified",
                        "message": (
                            "Legacy local startup is serving without positive "
                            "protocol compatibility."
                        ),
                        "launcher_generation": launcher_offer["source_generation"],
                        "candidate_generation": None,
                        "deployment_verified": False,
                        "work_admitted": False,
                    }
                verification = verify_loaded_runtime_identity(
                    readiness_identity,
                    authority=runtime_authority,
                    worker_pid=proc.pid,
                    expected_workspace_root=workspace_root,
                    expected_capability_generation=expected_capability_generation,
                    observed_at=utc_now_iso(),
                )
                if verification["state"] == "refused":
                    raise WorkspaceError(
                        verification["reason"] or "loaded runtime evidence refused"
                    )
                status_ctx.runtime_identity = verification["identity"]
                if admission_request is None:
                    raise ProtocolPrerequisite(
                        "versioned_admission_required",
                        "Worker admission requires a versioned control exchange.",
                    )
                identity = verification["identity"] or {}
                if (
                    admission_request["worker_pid"] != proc.pid
                    or admission_request["process_identity"] != identity.get("process_start_id")
                    or admission_request["candidate_digest"]
                    != candidate_identity_digest(envelope.candidate_offer)
                ):
                    raise ProtocolPrerequisite(
                        "admission_identity_mismatch",
                        "Admission request conflicts with host-observed worker evidence.",
                    )
                deployment_verified = verification["state"] == "current"
                os.write(
                    readiness_fd,
                    make_admission_ack(
                        admission_request,
                        launcher_generation=launcher_offer["source_generation"],
                        verdict="admitted",
                        prerequisite_code=None,
                        expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
                        deployment_verified=deployment_verified,
                    ),
                )
            except _EscalatedStop:
                _finalize_worker()
                return
            except _StopRequested:
                _launcher_transition(
                    status_ctx,
                    state="draining",
                    log_line="cascade launcher: draining worker (stop during startup)",
                    worker_pid=proc.pid,
                )
                _finalize_worker()
                return
            except ProtocolPrerequisite as exc:
                if not _handle_pre_ready_failure(exc, deterministic=exc.deterministic):
                    return
                continue
            except (OSError, RuntimeError, TimeoutError, WorkspaceError) as exc:
                if not _handle_pre_ready_failure(exc):
                    return
                continue
            finally:
                os.close(readiness_fd)

            _launcher_transition(
                status_ctx,
                state="serving",
                log_line=f"cascade launcher: worker ready (pid {proc.pid})",
                worker_pid=proc.pid,
                last_error=None,
                next_action=None,
            )
            ready_since = time.monotonic()
            restart_count_reset = False
            next_upgrade_observation = ready_since + UPGRADE_OBSERVATION_REFRESH_S

            while True:
                raise_if_escalated(pgid, proc=proc)
                requested = transition_request() if transition_request is not None else None
                if requested is not None:
                    if supervisor_lock is None:
                        raise WorkspaceError(
                            "launcher transition routing requires the held supervisor lock"
                        )
                    old_forwarder = stderr_forwarder
                    try:
                        activated = activate_launcher_transition(
                            requested,
                            workspace_root=workspace_root,
                            listen_fd=listen_fd,
                            lock=supervisor_lock,
                            lock_token=lock_token,
                            old_worker=proc,
                            old_process_group=pgid,
                            launcher_offer=launcher_offer,
                            runtime_authority=runtime_authority,
                            runtime_authority_key=runtime_authority_key,
                            runtime_authority_reference=runtime_authority_reference,
                            retained_observer_source=retained_observer_source,
                            retained_observer_sha256=retained_observer_sha256,
                            expected_capability_generation=expected_capability_generation,
                        )
                    except ProtocolPrerequisite as exc:
                        worker_alive = proc.poll() is None
                        from cascade.workspace.supervisor_transition import (
                            read_supervisor_transition,
                        )

                        try:
                            retained_transition = read_supervisor_transition(workspace_root)
                        except ProtocolPrerequisite:
                            next_action = (
                                "inspect the persisted supervisor transition before retry"
                            )
                        else:
                            next_action = (
                                "explicitly resume the persisted supervisor transition"
                                if retained_transition is not None
                                else "prepare a fresh exact candidate and retry activation"
                            )
                        _launcher_transition(
                            status_ctx,
                            state="serving" if worker_alive else "degraded",
                            log_line=f"cascade launcher: activation refused: {exc.safe_message}",
                            worker_pid=proc.pid if worker_alive else None,
                            last_error={
                                "code": exc.code,
                                "exit_code": proc.returncode,
                                "stderr_tail": old_forwarder.tail() or None,
                                "message": exc.safe_message,
                            },
                            next_action=next_action,
                        )
                        if worker_alive:
                            continue
                        old_forwarder.join(timeout=2.0)
                        status_ctx.apply_sweep(post_worker_exit(workspace_root))
                        _run_degraded_responder(
                            listen_sock=listen_sock,
                            status_ctx=status_ctx,
                            stop_requested=stop_requested,
                            stop_state=stop_state,
                        )
                        return
                    old_forwarder.join(timeout=2.0)
                    status_ctx.apply_sweep(post_worker_exit(workspace_root))
                    proc = activated.process
                    pgid = activated.process_group
                    os.close(activated.control_fd)
                    stderr_forwarder = _StderrForwarder()
                    if proc.stderr is not None:
                        stderr_forwarder.start(proc.stderr)
                    status_ctx.runtime_identity = activated.identity
                    status_ctx.compatibility = activated.compatibility
                    status_ctx.upgrade_process_observation = activated.process_observation
                    if isinstance(requested.authority, dict):
                        runtime_authority = requested.authority  # type: ignore[assignment]
                    if requested.authority_reference is not None:
                        runtime_authority_reference = requested.authority_reference
                    _launcher_transition(
                        status_ctx,
                        state="serving",
                        log_line=f"cascade launcher: activated worker (pid {proc.pid})",
                        worker_pid=proc.pid,
                        last_error=None,
                        next_action=None,
                    )
                    ready_since = time.monotonic()
                    next_upgrade_observation = (
                        ready_since + UPGRADE_OBSERVATION_REFRESH_S
                    )
                    restart_count_reset = status_ctx.restart_count == 0
                    continue
                if (
                    status_ctx.upgrade_process_observation is not None
                    and status_ctx.runtime_identity is not None
                    and time.monotonic() >= next_upgrade_observation
                ):
                    from cascade.workspace.worker_activation import (
                        refresh_upgrade_process_observation,
                    )

                    next_upgrade_observation = (
                        time.monotonic() + UPGRADE_OBSERVATION_REFRESH_S
                    )
                    try:
                        status_ctx.upgrade_process_observation = (
                            refresh_upgrade_process_observation(
                                workspace_root=workspace_root,
                                observation=status_ctx.upgrade_process_observation,
                                launcher_offer=launcher_offer,
                                worker_identity=status_ctx.runtime_identity,
                            )
                        )
                    except (OSError, RuntimeError, WorkspaceError):
                        # The previous tuple expires naturally after ten seconds;
                        # a failed refresh never manufactures a newer timestamp.
                        pass
                    write_supervisor_status(
                        status_ctx.workspace_root, status_ctx.snapshot_status()
                    )
                if (
                    not restart_count_reset
                    and status_ctx.restart_count > 0
                    and time.monotonic() - ready_since >= READY_RESET_S
                ):
                    status_ctx.restart_count = 0
                    restart_count_reset = True
                    _launcher_transition(
                        status_ctx,
                        state="serving",
                        log_line=(
                            f"cascade launcher: worker stable (pid {proc.pid}); "
                            "restart counter reset"
                        ),
                        worker_pid=proc.pid,
                    )
                if stop_requested():
                    if not stop_state.worker_stop_forwarded:
                        _launcher_transition(
                            status_ctx,
                            state="draining",
                            log_line="cascade launcher: draining worker",
                            worker_pid=proc.pid,
                        )
                        proc.send_signal(signal.SIGTERM)
                        stop_state.worker_stop_forwarded = True
                try:
                    code = proc.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    continue
                break

            _finalize_worker()

            if stop_requested() or code == 0:
                return
            if code == EXIT_UPDATE:
                status_ctx.restart_count = 0
                _launcher_transition(
                    status_ctx,
                    state="restarting",
                    log_line="cascade launcher: worker exited for source update",
                    worker_pid=None,
                )
                continue
            _launcher_transition(
                status_ctx,
                state="restarting",
                log_line=f"cascade launcher: worker exited unexpectedly (code {code})",
                worker_pid=None,
                last_error={
                    "exit_code": code,
                    "stderr_tail": stderr_forwarder.tail() or None,
                    "message": f"worker exited with code {code}",
                },
            )
            if not _wait_for_delay(POST_READY_CRASH_DELAY_S, stop_requested):
                return
    finally:
        if installed_signal_handlers:
            for signum, handler in previous_handlers.items():
                signal.signal(signum, handler)
