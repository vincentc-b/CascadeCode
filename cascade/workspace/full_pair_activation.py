"""PID-preserving launcher replacement on retained supervisor descriptors.

The old launcher prepares and persists the handoff, drains the worker group,
starts the retained observer, and then replaces itself.  The successor adopts
the same open flock and listening socket; it never opens, locks, or binds a
replacement.  Readiness and admission remain separate follow-up gates.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Never, TypedDict

from cascade.workspace.errors import WorkspaceError
from cascade.workspace.launcher_protocol import (
    ReadinessEnvelope,
    ProtocolOffer,
    ProtocolPrerequisite,
    assess_protocol_compatibility,
    build_protocol_offer,
    candidate_identity_digest,
    make_admission_ack,
)
from cascade.workspace.launcher import (
    UPGRADE_OBSERVATION_REFRESH_S,
    _spawn_worker,
    _wait_readiness,
)
from cascade.workspace.lock import SupervisorLock
from cascade.workspace.runtime_identity import (
    RuntimeAuthority,
    authority_from_environment,
    encode_runtime_authority,
    validate_runtime_authority,
    verify_loaded_runtime_identity,
)
from cascade.workspace.supervisor_status import (
    SupervisorStatus,
    UpgradeProcessObservation,
    utc_now_iso,
    write_supervisor_status,
)
from cascade.workspace.supervisor_transition import (
    SupervisorTransitionWriter,
    read_supervisor_transition,
)
from cascade.workspace.upgrade_candidate import PreparedCandidate, recheck_prepared_candidate
from cascade.workspace.worker_activation import ActivatedWorker, _drain_worker

ENV_FULL_PAIR_HANDOFF = "CASCADE_SUPERVISOR_FULL_PAIR_HANDOFF"
MAX_HANDOFF_BYTES = 64 * 1024
AUTHORITY_CHECK_TIMEOUT_SECONDS = 30.0


class FullPairHandoff(TypedDict):
    version: int
    request_id: str
    candidate_digest: str
    workspace_root: str
    target_root: str
    tracking_root: str
    configuration_digest: str
    host: str
    port: int
    lock_fd: int
    lock_device: int
    lock_inode: int
    listen_fd: int
    listen_device: int
    listen_inode: int
    observer_fd: int
    observer_pid: int
    observer_path: str
    observer_sha256: str
    runtime_authority_key: str
    runtime_authority_reference: str
    launcher_incarnation: str
    exec_challenge: str
    generation: int


_HANDOFF_FIELDS = set(FullPairHandoff.__annotations__)


@dataclass(frozen=True)
class AdoptedFullPair:
    """Validated successor ownership of the inherited supervisor resources."""

    lock: SupervisorLock
    listen_socket: socket.socket
    observer_fd: int
    observer_pid: int
    observer_path: Path
    observer_sha256: str
    runtime_authority_key: Path
    runtime_authority_reference: Path
    writer: SupervisorTransitionWriter
    candidate: PreparedCandidate


Execve = Callable[[str, list[str], dict[str, str]], Never]


def _canonical(value: object) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ProtocolPrerequisite("exec_failed", "full-pair handoff is not canonical") from exc


def _candidate_import_root(candidate: PreparedCandidate) -> str:
    value = (
        candidate["preflight"].get("source_root")
        if candidate["kind"] == "source"
        else candidate.get("environment_root")
    )
    if not isinstance(value, str) or not value:
        raise ProtocolPrerequisite(
            "candidate_recheck_failed", "prepared candidate import root is unavailable"
        )
    return str(Path(value).resolve())


def _start_retained_observer(
    *, source_path: Path | None = None, trusted_source_sha256: str | None = None
) -> tuple[int, int, str, str]:
    """Start the pinned observer before exec with only one control socket."""

    from cascade.workspace import upgrade_observer

    retained_source = (
        Path(upgrade_observer.__file__).resolve()
        if source_path is None
        else Path(source_path).resolve(strict=True)
    )
    source = retained_source.read_bytes()
    trusted_digest = hashlib.sha256(source).hexdigest()
    if trusted_source_sha256 is not None and trusted_digest != trusted_source_sha256:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer source digest changed before replay"
        )
    path: str | None = None
    parent, child = socket.socketpair()
    try:
        with tempfile.NamedTemporaryFile(
            prefix="cascade-retained-observer-", suffix=".py", delete=False
        ) as handle:
            handle.write(source)
            handle.flush()
            os.fsync(handle.fileno())
            path = handle.name
        # Fence the executable copy against movement between the retained
        # import read and process creation.  The successor verifies it again
        # before consuming the observer verdict.
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != trusted_digest:
            raise ProtocolPrerequisite(
                "observer_unavailable", "retained observer bytes changed before launch"
            )
        process = subprocess.Popen(
            [sys.executable, "-P", path],
            stdin=child.fileno(),
            stdout=child.fileno(),
            stderr=subprocess.DEVNULL,
            close_fds=True,
            cwd="/",
            env={"PATH": os.environ.get("PATH", ""), "PYTHONNOUSERSITE": "1"},
        )
    except BaseException:
        parent.close()
        if path is not None:
            Path(path).unlink(missing_ok=True)
        raise
    finally:
        child.close()
    fd = parent.detach()
    os.set_inheritable(fd, True)
    return fd, process.pid, path, trusted_digest


def _verify_retained_observer_pin(
    source_path: Path | None, trusted_source_sha256: str | None
) -> None:
    """Fail before drain unless observer bytes match the launcher's boot pin."""

    if source_path is None or trusted_source_sha256 is None:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer boot measurement is unavailable"
        )
    try:
        source = Path(source_path).resolve(strict=True).read_bytes()
    except OSError as exc:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer source is unavailable"
        ) from exc
    if hashlib.sha256(source).hexdigest() != trusted_source_sha256:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer source changed after launcher boot"
        )


def _listener_identity(listen_fd: int) -> tuple[int, int, str, int]:
    try:
        descriptor = os.fstat(listen_fd)
        duplicate = socket.socket(fileno=os.dup(listen_fd))
        try:
            accepting = duplicate.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN)
            address = duplicate.getsockname()
        finally:
            duplicate.close()
    except OSError as exc:
        raise ProtocolPrerequisite("transition_stale_owner", "listener identity is unavailable") from exc
    if not stat.S_ISSOCK(descriptor.st_mode) or accepting != 1 or not isinstance(address, tuple):
        raise ProtocolPrerequisite("transition_stale_owner", "inherited listener is not accepting")
    return descriptor.st_dev, descriptor.st_ino, str(address[0]), int(address[1])


def _validate_candidate_runtime_authority(
    candidate: PreparedCandidate,
    authority: RuntimeAuthority,
    authority_key: Path,
) -> None:
    """Reauthenticate exact candidate bytes from the candidate environment."""

    script = (
        "import json,sys;"
        "from pathlib import Path;"
        "from cascade.workspace.runtime_identity import validate_runtime_authority;"
        "validate_runtime_authority(json.load(sys.stdin), authority_key=Path(sys.argv[1]))"
    )
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": _candidate_import_root(candidate),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    try:
        completed = subprocess.run(
            [candidate["executable"], "-P", "-c", script, str(Path(authority_key).resolve())],
            input=_canonical(authority),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=candidate["workspace_root"],
            env=env,
            timeout=AUTHORITY_CHECK_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ProtocolPrerequisite(
            "deployment_authority_required", "candidate authority check was unavailable"
        ) from exc
    if completed.returncode != 0:
        raise ProtocolPrerequisite(
            "deployment_authority_required", "current signed activation authority is required"
        )


def activate_full_pair(
    *,
    workspace_root: Path,
    listen_fd: int,
    lock: SupervisorLock,
    old_worker: subprocess.Popen[bytes] | None,
    old_process_group: int | None,
    launcher_offer: ProtocolOffer,
    prepared_candidate: PreparedCandidate,
    authority: object,
    runtime_authority: RuntimeAuthority,
    runtime_authority_key: Path,
    old_control_fd: int | None = None,
    execve: Execve = os.execve,
    resume: bool = False,
    recovery_authority_reference: Path | None = None,
    retained_observer_source: Path | None = None,
    retained_observer_sha256: str | None = None,
) -> Never:
    """Drain the old worker and exec the candidate launcher in this process."""

    if not lock.held:
        raise ProtocolPrerequisite("transition_stale_owner", "supervisor lock is not held")
    recheck_prepared_candidate(prepared_candidate)
    _validate_candidate_runtime_authority(
        prepared_candidate, runtime_authority, runtime_authority_key
    )
    compatibility = assess_protocol_compatibility(
        launcher_offer, prepared_candidate["candidate_offer"]  # type: ignore[arg-type]
    )
    if compatibility["decision"] != "full_launcher_required":
        raise ProtocolPrerequisite(
            compatibility["prerequisite_code"] or "protocol_incompatible",
            "candidate does not require a full launcher replacement",
        )
    _verify_retained_observer_pin(
        retained_observer_source, retained_observer_sha256
    )
    writer = SupervisorTransitionWriter(workspace_root, lock)
    record = (
        writer.adopt_for_resume(prepared_candidate["request_id"], authority=authority)
        if resume
        else writer.request(
            prepared_candidate["request_id"],
            prepared_candidate,
            authority,
            authority_reference=recovery_authority_reference,
        )
    )
    if not resume and record["stage"] != "prepared":
        raise ProtocolPrerequisite(
            "transition_in_progress", "the full-pair transition requires explicit resume"
        )
    stage = record["stage"]
    old_pid = str(old_worker.pid) if old_worker is not None else "none"
    if stage == "prepared":
        writer.persist_stage("draining", process_identities={"old_worker": old_pid})
        stage = "draining"
    if stage == "draining":
        if old_worker is not None and old_process_group is not None:
            _drain_worker(old_worker, old_process_group)
        if old_control_fd is not None:
            try:
                os.close(old_control_fd)
            except OSError:
                pass
        writer.persist_stage("drained", process_identities={"old_worker": old_pid})
        stage = "drained"
    elif stage in {"drained", "activating", "ready", "verified"}:
        if old_worker is not None and old_process_group is not None:
            _drain_worker(old_worker, old_process_group)
    else:
        raise ProtocolPrerequisite(
            "transition_in_progress", "the persisted full-pair stage cannot be resumed"
        )
    if old_control_fd is not None:
        try:
            os.close(old_control_fd)
        except OSError:
            pass
    observer_fd = -1
    observer_pid = -1
    observer_path = ""
    observer_sha256 = ""
    try:
        observer_fd, observer_pid, observer_path, observer_sha256 = _start_retained_observer(
            source_path=retained_observer_source,
            trusted_source_sha256=retained_observer_sha256,
        )
        writer.charge_activation_start()
        writer.persist_stage("activating", process_identities={"observer": str(observer_pid)})
        lock_stat = os.fstat(lock.fileno())
        listen_device, listen_inode, host, port = _listener_identity(listen_fd)
        configured_host = prepared_candidate["host"]
        host_matches = (
            host in {"127.0.0.1", "::1"}
            if configured_host == "localhost"
            else host == configured_host
        )
        if port != prepared_candidate["port"] or not host_matches:
            raise ProtocolPrerequisite(
                "candidate_recheck_failed", "configured listener address changed"
            )
        handoff: FullPairHandoff = {
            "version": 1,
            "request_id": prepared_candidate["request_id"],
            "candidate_digest": prepared_candidate["candidate_digest"],
            "workspace_root": str(Path(workspace_root).resolve()),
            "target_root": prepared_candidate["target_root"],
            "tracking_root": prepared_candidate["tracking_root"],
            "configuration_digest": prepared_candidate["configuration_digest"],
            "host": host,
            "port": port,
            "lock_fd": lock.fileno(),
            "lock_device": lock_stat.st_dev,
            "lock_inode": lock_stat.st_ino,
            "listen_fd": listen_fd,
            "listen_device": listen_device,
            "listen_inode": listen_inode,
            "observer_fd": observer_fd,
            "observer_pid": observer_pid,
            "observer_path": observer_path,
            "observer_sha256": observer_sha256,
            "runtime_authority_key": str(Path(runtime_authority_key).resolve()),
            "runtime_authority_reference": str(
                Path(recovery_authority_reference or runtime_authority_key).resolve()
            ),
            "launcher_incarnation": writer.fence["launcher_incarnation"],
            "exec_challenge": writer.fence["exec_challenge"],
            "generation": writer.fence["generation"] + 1,
        }
        encoded = _canonical(handoff)
        if len(encoded) > MAX_HANDOFF_BYTES:
            raise ProtocolPrerequisite("exec_failed", "full-pair handoff exceeds 64 KiB")
        for fd in (lock.fileno(), listen_fd, observer_fd):
            os.set_inheritable(fd, True)
        env = os.environ.copy()
        env[ENV_FULL_PAIR_HANDOFF] = encoded.decode("ascii")
        env["PYTHONPATH"] = _candidate_import_root(prepared_candidate)
        env["CASCADE_RUNTIME_AUTHORITY"] = encode_runtime_authority(runtime_authority)
        argv = [
            prepared_candidate["executable"], "-P", "-m",
            "cascade.workspace.full_pair_activation", "--successor",
            f"--cascade-exec-challenge={writer.fence['exec_challenge']}",
        ]
        execve(prepared_candidate["executable"], argv, env)
        raise AssertionError("execve returned")
    except OSError as exc:
        if observer_fd >= 0:
            os.set_inheritable(observer_fd, False)
            os.close(observer_fd)
        os.set_inheritable(lock.fileno(), False)
        os.set_inheritable(listen_fd, False)
        if observer_pid > 0:
            try:
                os.kill(observer_pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if observer_path:
            Path(observer_path).unlink(missing_ok=True)
        writer.persist_stage("activating", process_identities={"exec_failure": type(exc).__name__})
        raise ProtocolPrerequisite("exec_failed", "candidate launcher exec failed") from exc
    except BaseException:
        if observer_fd >= 0:
            try:
                os.close(observer_fd)
            except OSError:
                pass
        if observer_pid > 0:
            try:
                os.kill(observer_pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if observer_path:
            Path(observer_path).unlink(missing_ok=True)
        raise


def _decode_handoff(raw: str | None) -> FullPairHandoff:
    if raw is None or len(raw.encode("utf-8")) > MAX_HANDOFF_BYTES:
        raise ProtocolPrerequisite("exec_failed", "full-pair handoff is unavailable")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProtocolPrerequisite("exec_failed", "full-pair handoff is malformed") from exc
    if not isinstance(value, dict) or set(value) != _HANDOFF_FIELDS or value.get("version") != 1:
        raise ProtocolPrerequisite("exec_failed", "full-pair handoff has an invalid shape")
    return value  # type: ignore[return-value]


def _open_descriptors() -> set[int]:
    try:
        candidates = {int(path.name) for path in Path("/proc/self/fd").iterdir()}
    except (OSError, ValueError) as exc:
        raise ProtocolPrerequisite("exec_failed", "inherited descriptor inventory is unavailable") from exc
    opened: set[int] = set()
    for fd in candidates:
        try:
            fcntl.fcntl(fd, fcntl.F_GETFD)
        except OSError:
            continue
        opened.add(fd)
    return opened


def adopt_full_pair_handoff(
    *,
    environ: dict[str, str] | None = None,
    argv: list[str] | None = None,
) -> AdoptedFullPair:
    """Validate and adopt the exact post-exec descriptor and journal fence."""

    env = os.environ if environ is None else environ
    handoff = _decode_handoff(env.get(ENV_FULL_PAIR_HANDOFF))
    marker = f"--cascade-exec-challenge={handoff['exec_challenge']}"
    if marker not in (sys.argv if argv is None else argv):
        raise ProtocolPrerequisite("exec_failed", "fresh exec challenge is absent")
    workspace = Path(handoff["workspace_root"]).resolve()
    record = read_supervisor_transition(workspace)
    if (
        record is None
        or record["stage"] != "activating"
        or record["request_id"] != handoff["request_id"]
        or record["candidate_digest"] != handoff["candidate_digest"]
        or record["writer_fence"]["launcher_incarnation"] != handoff["launcher_incarnation"]
        or record["writer_fence"]["exec_challenge"] != handoff["exec_challenge"]
        or handoff["generation"] != record["writer_fence"]["generation"] + 1
    ):
        raise ProtocolPrerequisite("transition_stale_owner", "full-pair journal fence changed")
    candidate = record["candidate"]
    if any(
        candidate[key] != handoff[key]
        for key in (
            "workspace_root", "target_root", "tracking_root", "configuration_digest",
            "candidate_digest", "request_id", "port",
        )
    ):
        raise ProtocolPrerequisite("candidate_evidence_changed", "full-pair candidate facts changed")
    try:
        observer_digest = hashlib.sha256(Path(handoff["observer_path"]).read_bytes()).hexdigest()
    except OSError as exc:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer bytes are unavailable"
        ) from exc
    if observer_digest != handoff["observer_sha256"]:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer bytes changed across launcher exec"
        )
    expected = {0, 1, 2, handoff["lock_fd"], handoff["listen_fd"], handoff["observer_fd"]}
    unexpected = _open_descriptors() - expected
    if unexpected:
        raise ProtocolPrerequisite("exec_failed", "unexpected descriptors survived launcher exec")
    listen_device, listen_inode, host, port = _listener_identity(handoff["listen_fd"])
    if (
        (listen_device, listen_inode) != (handoff["listen_device"], handoff["listen_inode"])
        or (host, port) != (handoff["host"], handoff["port"])
    ):
        raise ProtocolPrerequisite("transition_stale_owner", "inherited listener identity changed")
    lock = SupervisorLock.adopt_inherited(
        workspace,
        handoff["lock_fd"],
        expected_device=handoff["lock_device"],
        expected_inode=handoff["lock_inode"],
    )
    listener = socket.socket(fileno=handoff["listen_fd"])
    os.set_inheritable(listener.fileno(), False)
    os.set_inheritable(handoff["observer_fd"], False)
    writer = SupervisorTransitionWriter(
        workspace,
        lock,
        launcher_incarnation=handoff["launcher_incarnation"],
        exec_challenge=handoff["exec_challenge"],
        generation=handoff["generation"],
    )
    writer.adopt_for_resume(handoff["request_id"])
    env.pop(ENV_FULL_PAIR_HANDOFF, None)
    return AdoptedFullPair(
        lock=lock,
        listen_socket=listener,
        observer_fd=handoff["observer_fd"],
        observer_pid=handoff["observer_pid"],
        observer_path=Path(handoff["observer_path"]),
        observer_sha256=handoff["observer_sha256"],
        runtime_authority_key=Path(handoff["runtime_authority_key"]),
        runtime_authority_reference=Path(handoff["runtime_authority_reference"]),
        writer=writer,
        candidate=candidate,
    )


def _observer_exchange(fd: int, request: dict[str, object]) -> dict[str, object]:
    payload = _canonical(request)
    if len(payload) > MAX_HANDOFF_BYTES:
        raise ProtocolPrerequisite("launcher_verification_failed", "observer request exceeds 64 KiB")
    channel = socket.socket(fileno=os.dup(fd))
    try:
        channel.settimeout(30.0)
        channel.sendall(payload)
        channel.shutdown(socket.SHUT_WR)
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = channel.recv(min(65536, MAX_HANDOFF_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > MAX_HANDOFF_BYTES:
                raise ProtocolPrerequisite(
                    "launcher_verification_failed", "observer verdict exceeds 64 KiB"
                )
    except (OSError, TimeoutError) as exc:
        raise ProtocolPrerequisite(
            "observer_unavailable", "retained observer did not return within 30 seconds"
        ) from exc
    finally:
        channel.close()
    try:
        verdict = json.loads(b"".join(chunks))
    except json.JSONDecodeError as exc:
        raise ProtocolPrerequisite(
            "launcher_verification_failed", "retained observer returned an invalid verdict"
        ) from exc
    if not isinstance(verdict, dict):
        raise ProtocolPrerequisite(
            "launcher_verification_failed", "retained observer returned an invalid verdict"
        )
    return verdict


def _closure(identity: dict[str, object]) -> dict[str, dict[str, str]]:
    modules = identity.get("loaded_modules")
    if not isinstance(modules, dict) or not modules:
        raise ProtocolPrerequisite(
            "worker_verification_failed", "worker import closure is unavailable"
        )
    result: dict[str, dict[str, str]] = {}
    for name, row in modules.items():
        if (
            not isinstance(name, str)
            or not isinstance(row, dict)
            or not isinstance(row.get("origin"), str)
            or not isinstance(row.get("sha256"), str)
        ):
            raise ProtocolPrerequisite(
                "worker_verification_failed", "worker import closure is invalid"
            )
        result[name] = {"origin": row["origin"], "sha256": row["sha256"]}
    return result


def complete_full_pair_activation(
    adopted: AdoptedFullPair,
    *,
    runtime_authority: RuntimeAuthority,
    expected_capability_generation: str,
) -> ActivatedWorker:
    """Complete successor readiness, retained observation, and exact admission."""

    candidate = adopted.candidate
    offer = build_protocol_offer()
    if candidate_identity_digest(offer) != candidate_identity_digest(
        candidate["candidate_offer"]  # type: ignore[arg-type]
    ):
        raise ProtocolPrerequisite(
            "launcher_verification_failed", "successor launcher offer differs from the candidate"
        )
    process: subprocess.Popen[bytes] | None = None
    control_fd = -1
    process_group = -1
    completed = False
    try:
        process, control_fd, process_group = _spawn_worker(
            workspace_root=Path(candidate["workspace_root"]),
            listen_fd=adopted.listen_socket.fileno(),
            lock_fd=adopted.lock.fileno(),
            lock_token=str(adopted.lock.path.resolve()),
            runtime_authority=runtime_authority,
            launcher_offer=offer,
            executable=candidate["executable"],
            import_root=_candidate_import_root(candidate),
            activation_request_id=candidate["request_id"],
            activation_candidate_digest=candidate["candidate_digest"],
            exec_challenge=adopted.writer.fence["exec_challenge"],
        )
        readiness = _wait_readiness(control_fd, proc=process, stop_requested=lambda: False)
        if not isinstance(readiness, ReadinessEnvelope) or readiness.admission_request is None:
            raise ProtocolPrerequisite(
                "versioned_readiness_required", "full-pair activation requires versioned readiness"
            )
        compatibility = assess_protocol_compatibility(offer, readiness.candidate_offer)
        if compatibility["decision"] != "worker_only":
            raise ProtocolPrerequisite(
                compatibility["prerequisite_code"] or "protocol_incompatible",
                compatibility["message"],
            )
        request = readiness.admission_request
        if (
            request["request_id"] != candidate["request_id"]
            or request["candidate_digest"] != candidate["candidate_digest"]
            or request["worker_pid"] != process.pid
            or request["worker_generation"] != candidate_identity_digest(readiness.candidate_offer)
        ):
            raise ProtocolPrerequisite(
                "admission_identity_mismatch", "successor worker readiness identity conflicts"
            )
        verification = verify_loaded_runtime_identity(
            readiness.runtime_identity,
            authority=runtime_authority,
            worker_pid=process.pid,
            expected_workspace_root=Path(candidate["workspace_root"]),
            expected_capability_generation=expected_capability_generation,
            observed_at=utc_now_iso(),
            expected_installed_source_root=Path(runtime_authority["installed_source_root"]),
        )
        if verification["state"] != "current" or verification["identity"] is None:
            raise ProtocolPrerequisite(
                "worker_verification_failed",
                verification["reason"] or "successor worker verification failed",
            )
        identity = verification["identity"]
        if request["process_identity"] != identity["process_start_id"]:
            raise ProtocolPrerequisite(
                "admission_identity_mismatch", "successor worker process identity conflicts"
            )
        adopted.writer.persist_stage(
            "ready", process_identities={"worker": identity["process_start_id"]}
        )
        record = read_supervisor_transition(Path(candidate["workspace_root"]))
        if record is None or record["writer_fence"] != adopted.writer.fence:
            raise ProtocolPrerequisite(
                "transition_stale_owner", "successor transition ownership changed"
            )
        closure = _closure(identity)
        challenge = adopted.writer.fence["exec_challenge"]
        import_root = _candidate_import_root(candidate)
        common = {
            "workspace_root": candidate["workspace_root"],
            "target_root": candidate["target_root"],
            "tracking_root": candidate["tracking_root"],
            "exec_challenge": challenge,
            "candidate_digest": candidate["candidate_digest"],
            "authority_digest": record["authority_digest"],
            "recipe_digest": record["evidence_fingerprint"],
            "protocol_generation": offer["protocol_generation"],
            "capability_generation": expected_capability_generation,
        }
        launcher_report = {
            "version": 1, "role": "launcher", "pid": os.getpid(),
            "process_start_id": adopted.writer.fence["process_start_identity"],
            "executable": str(Path(sys.executable).resolve()), "import_root": import_root,
            **common, "loaded_modules": closure,
        }
        worker_report = {
            "version": 1, "role": "worker", "pid": process.pid,
            "process_start_id": identity["process_start_id"],
            "executable": identity["python_executable"],
            "import_root": str(Path(identity["installed_source_root"]).parent),
            **common, "loaded_modules": closure,
        }
        observer_request = {
            "version": 1,
            "nonce": os.urandom(16).hex(),
            **common,
            "launcher_expected_modules": closure,
            "worker_expected_modules": closure,
            "launcher_report": launcher_report,
            "worker_report": worker_report,
        }
        verdict = _observer_exchange(adopted.observer_fd, observer_request)
        if (
            verdict.get("verdict") != "current"
            or verdict.get("nonce") != observer_request["nonce"]
            or verdict.get("exec_challenge") != challenge
            or verdict.get("launcher_process_start_id")
            != adopted.writer.fence["process_start_identity"]
            or verdict.get("worker_process_start_id") != identity["process_start_id"]
        ):
            raise ProtocolPrerequisite(
                "launcher_verification_failed", "retained observer refused the successor pair"
            )
        adopted.writer.persist_stage(
            "verified",
            process_identities={
                "launcher": adopted.writer.fence["process_start_identity"],
                "worker": identity["process_start_id"],
                "observer": str(verdict.get("live_fact_digest")),
            },
        )
        recipe_reference = candidate.get("recipe_reference")
        recipe_digest = candidate.get("recipe_digest")
        if isinstance(recipe_reference, str) and isinstance(recipe_digest, str):
            adopted.writer.retain_working_recipe(
                reference=recipe_reference,
                content_digest=recipe_digest,
                authority_reference=str(adopted.runtime_authority_reference.resolve()),
            )
        os.write(
            control_fd,
            make_admission_ack(
                request,
                launcher_generation=offer["source_generation"],
                verdict="admitted",
                prerequisite_code=None,
                expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
                deployment_verified=True,
            ),
        )
        final = adopted.writer.persist_stage(
            "admission_acknowledged",
            process_identities={"worker": identity["process_start_id"]},
        )
        process_observation: UpgradeProcessObservation = {
            "version": 1,
            "observed_at": utc_now_iso(),
            "request_id": candidate["request_id"],
            "candidate_digest": candidate["candidate_digest"],
            "sequence": final["sequence"],
            "writer_generation": adopted.writer.fence["generation"],
            "launcher_incarnation": adopted.writer.fence["launcher_incarnation"],
            "exec_challenge": adopted.writer.fence["exec_challenge"],
            "launcher_argv_sha256": str(verdict["launcher_argv_sha256"]),
            "launcher_import_root": str(verdict["launcher_import_root"]),
            "live_fact_digest": str(verdict["live_fact_digest"]),
            "launcher": {
                "pid": adopted.writer.fence["pid"],
                "boot_id": adopted.writer.fence["boot_id"],
                "process_start_id": adopted.writer.fence["process_start_identity"],
                "source_digest": offer["source_generation"],
                "protocol_generation": offer["protocol_generation"],
            },
            "worker": {
                "pid": identity["worker_pid"],
                "boot_id": identity["host_boot_id"],
                "process_start_id": identity["process_start_id"],
                "source_digest": identity["installed_source_sha256"],
                "capability_generation": identity["capability_generation"],
            },
        }
        from cascade.workspace.supervisor_transition import transition_projection

        result = ActivatedWorker(
            process=process,
            process_group=process_group,
            control_fd=control_fd,
            identity=identity,
            compatibility=compatibility,
            transition=transition_projection(final),
            process_observation=process_observation,
        )
        completed = True
        return result
    except BaseException:
        if control_fd >= 0:
            try:
                os.close(control_fd)
            except OSError:
                pass
        if process is not None and process.poll() is None:
            try:
                os.killpg(process_group, signal.SIGTERM)
                process.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process_group, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        raise
    finally:
        try:
            os.close(adopted.observer_fd)
        except OSError:
            pass
        if completed:
            adopted.observer_path.unlink(missing_ok=True)


def _publish_successor_status(root: Path, activated: ActivatedWorker) -> None:
    """Publish the newly exec'd pair only after its generation gate admitted work."""

    now = utc_now_iso()
    observation = activated.process_observation
    status: SupervisorStatus = {
        "state": "serving",
        "worker_pid": activated.process.pid,
        "restart_count": 0,
        "last_error": None,
        "next_action": None,
        "trunk_lock_warning": None,
        "since": now,
        "updated_at": now,
        "runtime_identity": activated.identity,
        "compatibility": activated.compatibility,
        "protocol_offer": build_protocol_offer(),
        "launcher_pid": observation["launcher"]["pid"],
        "launcher_process_start_id": observation["launcher"]["process_start_id"],
        "upgrade_process_observation": observation,
    }
    write_supervisor_status(root, status)


def _refresh_successor_status(root: Path, activated: ActivatedWorker) -> ActivatedWorker:
    """Refresh the admitted successor pair through the independent observer."""

    from dataclasses import replace
    from cascade.workspace.worker_activation import refresh_upgrade_process_observation

    observation = refresh_upgrade_process_observation(
        workspace_root=root,
        observation=activated.process_observation,
        launcher_offer=build_protocol_offer(),
        worker_identity=activated.identity,
    )
    refreshed = replace(activated, process_observation=observation)
    _publish_successor_status(root, refreshed)
    return refreshed


def _run_successor() -> None:
    adopted = adopt_full_pair_handoff()
    authority = authority_from_environment()
    if authority is None:
        raise SystemExit("full-pair successor requires deployment authority")
    try:
        validate_runtime_authority(
            authority, authority_key=adopted.runtime_authority_key
        )
    except Exception as exc:
        raise SystemExit("full-pair successor authority is no longer current") from exc
    from cascade.watchdog.capabilities import default_capability_registry

    capability_generation = default_capability_registry().fingerprint()
    from cascade.workspace.launcher import activate_launcher_transition, run_launcher_loop
    from cascade.workspace.transition_control import LauncherTransitionServer

    transition_server = LauncherTransitionServer(Path(adopted.candidate["workspace_root"]))
    activated: ActivatedWorker | None = None
    stop_requested = False

    def request_stop(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(signum, request_stop)
    authority_reference = adopted.runtime_authority_reference
    try:
        try:
            activated = complete_full_pair_activation(
                adopted, runtime_authority=authority,
                expected_capability_generation=capability_generation,
            )
            _publish_successor_status(Path(adopted.candidate["workspace_root"]), activated)
        except (OSError, RuntimeError, TimeoutError, ProtocolPrerequisite):
            # The successor still owns the exact inherited listener and flock.
            # It remains a bounded, admission-closed control process until the
            # operator explicitly submits a resume; it never starts an
            # unjournaled daemon or silently spends another attempt.
            while activated is None:
                if stop_requested:
                    return
                requested = transition_server.poll()
                if requested is None:
                    time.sleep(0.05)
                    continue
                activated = activate_launcher_transition(
                    requested,
                    workspace_root=Path(adopted.candidate["workspace_root"]),
                    listen_fd=adopted.listen_socket.fileno(),
                    lock=adopted.lock,
                    lock_token=str(adopted.lock.path.resolve()),
                    old_worker=None,
                    old_process_group=None,
                    launcher_offer=build_protocol_offer(),
                    runtime_authority=authority,
                    runtime_authority_key=adopted.runtime_authority_key,
                    runtime_authority_reference=authority_reference,
                    retained_observer_source=adopted.observer_path,
                    retained_observer_sha256=adopted.observer_sha256,
                    expected_capability_generation=capability_generation,
                )
                _publish_successor_status(
                    Path(adopted.candidate["workspace_root"]), activated
                )
                if isinstance(requested.authority, dict):
                    authority = requested.authority  # type: ignore[assignment]
                if requested.authority_reference is not None:
                    authority_reference = requested.authority_reference

        next_observation_refresh = (
            time.monotonic() + UPGRADE_OBSERVATION_REFRESH_S
        )
        while activated.process.poll() is None:
            if stop_requested:
                _drain_worker(activated.process, activated.process_group)
                os.close(activated.control_fd)
                return
            requested = transition_server.poll()
            if requested is None:
                if time.monotonic() >= next_observation_refresh:
                    next_observation_refresh = (
                        time.monotonic() + UPGRADE_OBSERVATION_REFRESH_S
                    )
                    try:
                        activated = _refresh_successor_status(
                            Path(adopted.candidate["workspace_root"]), activated
                        )
                    except (OSError, RuntimeError, WorkspaceError):
                        pass
                time.sleep(0.05)
                continue
            previous = activated
            activated = activate_launcher_transition(
                requested,
                workspace_root=Path(adopted.candidate["workspace_root"]),
                listen_fd=adopted.listen_socket.fileno(),
                lock=adopted.lock,
                lock_token=str(adopted.lock.path.resolve()),
                old_worker=previous.process,
                old_process_group=previous.process_group,
                launcher_offer=build_protocol_offer(),
                runtime_authority=authority,
                runtime_authority_key=adopted.runtime_authority_key,
                runtime_authority_reference=authority_reference,
                expected_capability_generation=capability_generation,
            )
            _publish_successor_status(Path(adopted.candidate["workspace_root"]), activated)
            next_observation_refresh = (
                time.monotonic() + UPGRADE_OBSERVATION_REFRESH_S
            )
            if isinstance(requested.authority, dict):
                authority = requested.authority  # type: ignore[assignment]
            if requested.authority_reference is not None:
                authority_reference = requested.authority_reference
            try:
                os.close(previous.control_fd)
            except OSError:
                pass
        os.close(activated.control_fd)
        run_launcher_loop(
            stop_when=lambda: stop_requested,
            workspace_root=Path(adopted.candidate["workspace_root"]),
            listen_sock=adopted.listen_socket,
            lock_token=str(adopted.lock.path.resolve()),
            lock_fd=adopted.lock.fileno(),
            runtime_authority=authority,
            runtime_authority_key=adopted.runtime_authority_key,
            runtime_authority_reference=authority_reference,
            expected_capability_generation=capability_generation,
            supervisor_lock=adopted.lock,
            transition_request=transition_server.poll,
        )
    finally:
        transition_server.close()
        adopted.listen_socket.close()
        adopted.lock.release()


if __name__ == "__main__" and "--successor" in sys.argv:
    _run_successor()


__all__ = [
    "AdoptedFullPair", "ENV_FULL_PAIR_HANDOFF", "FullPairHandoff",
    "activate_full_pair", "adopt_full_pair_handoff", "complete_full_pair_activation",
]
