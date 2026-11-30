"""Worker-only activation ordered by the retained launcher.

This module is intentionally a coordinator, not another supervisor.  Its caller
must already own ``SupervisorLock`` and the bound listener.  Every irreversible
effect follows a durable transition write, and the candidate worker remains
behind its process-local admission gate until the verified receipt is durable.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Mapping

from cascade.workspace.errors import WorkspaceError
from cascade.workspace.launcher import _spawn_worker, _wait_readiness
from cascade.workspace.launcher_protocol import (
    AdmissionRequest,
    CompatibilityDecision,
    ProtocolOffer,
    ProtocolPrerequisite,
    ReadinessEnvelope,
    assess_protocol_compatibility,
    candidate_identity_digest,
    make_admission_ack,
)
from cascade.workspace.lock import SupervisorLock
from cascade.workspace.runtime_identity import (
    LoadedRuntimeIdentity,
    RuntimeAuthority,
    verify_loaded_runtime_identity,
)
from cascade.workspace.supervisor_status import UpgradeProcessObservation, utc_now_iso
from cascade.workspace.supervisor_transition import (
    SupervisorTransitionWriter,
    TransitionProjection,
    read_supervisor_transition,
    transition_projection,
)
from cascade.workspace.upgrade_candidate import PreparedCandidate, recheck_prepared_candidate

_DRAIN_WINDOW_SECONDS = 300.0
_CANCELLATION_GRACE_SECONDS = 5.0
_PROCESS_GROUP_ESCALATION_SECONDS = 30.0
_NO_IMPORT_ROOT = "pythonpath:absent"


@dataclass(frozen=True)
class ActivatedWorker:
    """A newly admitted worker returned to the retained launcher's supervision."""

    process: subprocess.Popen[bytes]
    process_group: int
    control_fd: int
    identity: LoadedRuntimeIdentity
    compatibility: CompatibilityDecision
    transition: TransitionProjection
    process_observation: UpgradeProcessObservation


PairObserver = Callable[[dict[str, object]], dict[str, object]]


def _live_launcher_exec_evidence(pid: int) -> tuple[str, str]:
    try:
        argv = [
            item.decode("utf-8")
            for item in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            if item
        ]
        environ = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        pythonpath = next(
            (row.split(b"=", 1)[1] for row in environ if row.startswith(b"PYTHONPATH=")),
            b"",
        )
        import_root = pythonpath.decode("utf-8").split(os.pathsep, 1)[0]
    except (OSError, UnicodeDecodeError) as exc:
        raise WorkspaceError("launcher exec evidence is unavailable") from exc
    if not argv:
        raise WorkspaceError("launcher exec evidence is unavailable")
    argv_sha256 = hashlib.sha256(
        json.dumps(argv, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return (
        argv_sha256,
        str(Path(import_root).resolve()) if import_root else _NO_IMPORT_ROOT,
    )


def refresh_upgrade_process_observation(
    *,
    workspace_root: Path,
    observation: UpgradeProcessObservation,
    launcher_offer: ProtocolOffer,
    worker_identity: LoadedRuntimeIdentity,
    observer: PairObserver | None = None,
) -> UpgradeProcessObservation:
    """Reinspect an admitted pair without advancing its durable transition."""

    record = read_supervisor_transition(workspace_root)
    fence = record.get("writer_fence") if isinstance(record, Mapping) else None
    if (
        record is None
        or record.get("stage") != "admission_acknowledged"
        or not isinstance(fence, Mapping)
        or observation.get("request_id") != record.get("request_id")
        or observation.get("candidate_digest") != record.get("candidate_digest")
        or observation.get("sequence") != record.get("sequence")
        or observation.get("writer_generation") != fence.get("generation")
        or observation.get("launcher_incarnation")
        != fence.get("launcher_incarnation")
        or observation.get("exec_challenge") != fence.get("exec_challenge")
    ):
        raise WorkspaceError("upgrade process observation no longer owns the transition")
    launcher = observation["launcher"]
    worker = observation["worker"]
    if (
        launcher_offer.get("source_generation") != launcher.get("source_digest")
        or launcher_offer.get("protocol_generation")
        != launcher.get("protocol_generation")
        or worker_identity.get("worker_pid") != worker.get("pid")
        or worker_identity.get("process_start_id") != worker.get("process_start_id")
        or worker_identity.get("installed_source_sha256")
        != worker.get("source_digest")
        or worker_identity.get("capability_generation")
        != worker.get("capability_generation")
    ):
        raise WorkspaceError("upgrade process observation conflicts with live status")

    modules = worker_identity.get("loaded_modules")
    if not isinstance(modules, dict) or not modules:
        raise WorkspaceError("worker verification omitted its loaded import closure")
    closure = {
        name: {"origin": row["origin"], "sha256": row["sha256"]}
        for name, row in modules.items()
        if isinstance(row, dict)
        and isinstance(row.get("origin"), str)
        and isinstance(row.get("sha256"), str)
    }
    if len(closure) != len(modules):
        raise WorkspaceError("worker verification returned an invalid import closure")
    request = {
        "version": 1,
        "observer_nonce": secrets.token_hex(16),
        "request_id": observation["request_id"],
        "candidate_digest": observation["candidate_digest"],
        "authority_digest": record["authority_digest"],
        "workspace_root": str(workspace_root.resolve()),
        "launcher_pid": launcher["pid"],
        "launcher_process_start_id": launcher["process_start_id"],
        "launcher_executable": str(Path(sys.executable).resolve()),
        "launcher_import_root": observation["launcher_import_root"],
        "launcher_source_root": str(Path(launcher_offer["import_root"]).resolve()),
        "launcher_source_generation": launcher["source_digest"],
        "launcher_protocol_generation": launcher["protocol_generation"],
        "launcher_offer_digest": candidate_identity_digest(launcher_offer),
        "launcher_expected_argv_sha256": observation["launcher_argv_sha256"],
        "worker_pid": worker["pid"],
        "worker_process_start_id": worker["process_start_id"],
        "worker_executable": worker_identity["python_executable"],
        "worker_import_root": str(
            Path(worker_identity["installed_source_root"]).resolve().parent
        ),
        "worker_capability_generation": worker["capability_generation"],
        "worker_generation": worker["capability_generation"],
        "worker_modules": closure,
    }
    verdict = (observer or _default_observer)(request)
    if (
        verdict.get("verdict") != "current"
        or verdict.get("observer_nonce") != request["observer_nonce"]
        or verdict.get("request_id") != observation["request_id"]
        or verdict.get("candidate_digest") != observation["candidate_digest"]
        or verdict.get("launcher_offer_digest") != request["launcher_offer_digest"]
        or verdict.get("worker_generation") != request["worker_generation"]
        or verdict.get("launcher_process_start_id")
        != launcher["process_start_id"]
        or verdict.get("launcher_argv_sha256")
        != observation["launcher_argv_sha256"]
        or verdict.get("launcher_import_root")
        != observation["launcher_import_root"]
        or verdict.get("worker_process_start_id") != worker["process_start_id"]
    ):
        raise WorkspaceError("independent observer refused the admitted process pair")
    return {
        **observation,
        "observed_at": utc_now_iso(),
        "live_fact_digest": str(verdict["live_fact_digest"]),
    }


def _group_exists(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    return True


def _drain_worker(process: subprocess.Popen[bytes], pgid: int) -> None:
    """Request the worker's existing drain and prove its whole group is gone."""

    try:
        process.send_signal(signal.SIGTERM)
    except ProcessLookupError:
        pass
    graceful_deadline = time.monotonic() + _DRAIN_WINDOW_SECONDS + _CANCELLATION_GRACE_SECONDS
    while time.monotonic() < graceful_deadline:
        process.poll()
        if not _group_exists(pgid):
            return
        time.sleep(0.05)

    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    escalation_deadline = time.monotonic() + _PROCESS_GROUP_ESCALATION_SECONDS
    while time.monotonic() < escalation_deadline:
        process.poll()
        if not _group_exists(pgid):
            return
        time.sleep(0.05)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired as exc:
        raise WorkspaceError("old worker process group did not exit") from exc
    if _group_exists(pgid):
        raise WorkspaceError("old worker process group did not exit")


def _candidate_import_root(candidate: PreparedCandidate) -> str:
    if candidate["kind"] == "source":
        value = candidate["preflight"].get("source_root")
    else:
        value = candidate.get("environment_root")
    if not isinstance(value, str) or not value:
        raise ProtocolPrerequisite(
            "candidate_recheck_failed", "prepared candidate import root is unavailable"
        )
    return str(Path(value).resolve())


def _default_observer(request: dict[str, object]) -> dict[str, object]:
    """Run the retained independent observer without inheriting supervisor FDs."""

    from cascade.workspace.upgrade_observer import (
        run_worker_activation_observer,
    )

    source = Path(run_worker_activation_observer.__code__.co_filename).read_bytes()
    return run_worker_activation_observer(
        request, trusted_source_sha256=hashlib.sha256(source).hexdigest()
    )


def _observer_request(
    *,
    writer: SupervisorTransitionWriter,
    candidate: PreparedCandidate,
    launcher_offer: ProtocolOffer,
    worker_identity: LoadedRuntimeIdentity,
    worker_generation: str,
) -> dict[str, object]:
    modules = worker_identity.get("loaded_modules")
    if not isinstance(modules, dict) or not modules:
        raise WorkspaceError("worker verification omitted its loaded import closure")
    closure = {
        name: {"origin": row["origin"], "sha256": row["sha256"]}
        for name, row in modules.items()
        if isinstance(row, dict)
        and isinstance(row.get("origin"), str)
        and isinstance(row.get("sha256"), str)
    }
    if len(closure) != len(modules):
        raise WorkspaceError("worker verification returned an invalid import closure")
    record = read_supervisor_transition(Path(candidate["workspace_root"]))
    if record is None or record["writer_fence"] != writer.fence:
        raise WorkspaceError("activation transition ownership changed")
    launcher_argv_sha256, launcher_import_root = _live_launcher_exec_evidence(os.getpid())
    return {
        "version": 1,
        "observer_nonce": secrets.token_hex(16),
        "request_id": candidate["request_id"],
        "candidate_digest": candidate["candidate_digest"],
        "authority_digest": record["authority_digest"],
        "workspace_root": candidate["workspace_root"],
        "launcher_pid": os.getpid(),
        "launcher_process_start_id": (
            writer.fence["process_start_identity"]
        ),
        "launcher_executable": str(Path(sys.executable).resolve()),
        "launcher_import_root": launcher_import_root,
        "launcher_source_root": str(Path(launcher_offer["import_root"]).resolve()),
        "launcher_source_generation": launcher_offer["source_generation"],
        "launcher_protocol_generation": launcher_offer["protocol_generation"],
        "launcher_offer_digest": candidate_identity_digest(launcher_offer),
        "launcher_expected_argv_sha256": launcher_argv_sha256,
        "worker_pid": worker_identity["worker_pid"],
        "worker_process_start_id": worker_identity["process_start_id"],
        "worker_executable": worker_identity["python_executable"],
        "worker_import_root": str(Path(worker_identity["installed_source_root"]).parent),
        "worker_capability_generation": worker_identity["capability_generation"],
        "worker_generation": worker_generation,
        "worker_modules": closure,
    }


def activate_worker_only(
    *,
    workspace_root: Path,
    listen_fd: int,
    lock: SupervisorLock,
    lock_token: str,
    old_worker: subprocess.Popen[bytes] | None,
    old_process_group: int | None,
    launcher_offer: ProtocolOffer,
    prepared_candidate: PreparedCandidate,
    authority: object,
    runtime_authority: RuntimeAuthority,
    expected_capability_generation: str,
    observer: PairObserver | None = None,
    resume: bool = False,
    recovery_authority_reference: Path | None = None,
) -> ActivatedWorker:
    """Activate one positively compatible worker on the retained descriptors."""

    if not lock.held:
        raise ProtocolPrerequisite("transition_stale_owner", "supervisor lock is not held")
    # The lock owner supplies its measured launcher offer because public health
    # deliberately clears host-observed evidence once a transition is active.
    # A refusal still happens before drain intent, leaving the old worker untouched.
    recheck_prepared_candidate(
        prepared_candidate, current_launcher_offer=launcher_offer
    )
    compatibility = assess_protocol_compatibility(
        launcher_offer, prepared_candidate["candidate_offer"]  # type: ignore[arg-type]
    )
    if compatibility["decision"] != "worker_only":
        raise ProtocolPrerequisite(
            compatibility["prerequisite_code"] or "protocol_incompatible",
            compatibility["message"],
        )

    writer = SupervisorTransitionWriter(workspace_root, lock)
    record = (
        writer.adopt_for_resume(
            prepared_candidate["request_id"],
            authority=authority,
            current_launcher_offer=launcher_offer,
        )
        if resume
        else writer.request(
            prepared_candidate["request_id"],
            prepared_candidate,
            authority,
            authority_reference=recovery_authority_reference,
        )
    )
    if record["stage"] == "admission_acknowledged":
        raise ProtocolPrerequisite(
            "request_already_completed", "the activation request is already complete"
        )
    if not resume and record["stage"] != "prepared":
        raise ProtocolPrerequisite(
            "transition_in_progress", "the activation request requires explicit resume"
        )
    stage = record["stage"]
    old_pid = str(old_worker.pid) if old_worker is not None else "none"
    if stage == "prepared":
        writer.persist_stage(
            "draining", process_identities={"old_worker": old_pid}
        )
        stage = "draining"
    if stage == "draining":
        if old_worker is not None and old_process_group is not None:
            _drain_worker(old_worker, old_process_group)
        writer.persist_stage("drained", process_identities={"old_worker": old_pid})
        stage = "drained"
    elif stage in {"drained", "activating", "ready", "verified"}:
        # A launcher restart may have brought up a provisional worker before the
        # explicit resume arrived.  Saved PIDs are never trusted: drain the live
        # group supplied by the lock owner and reconstruct a gated candidate.
        if old_worker is not None and old_process_group is not None:
            _drain_worker(old_worker, old_process_group)
    else:
        raise ProtocolPrerequisite(
            "transition_in_progress", "the persisted activation stage cannot be resumed"
        )
    writer.charge_activation_start()
    writer.persist_stage("activating")

    process: subprocess.Popen[bytes] | None = None
    control_fd = -1
    pgid = -1
    try:
        process, control_fd, pgid = _spawn_worker(
            workspace_root=workspace_root,
            listen_fd=listen_fd,
            lock_fd=lock.fileno(),
            lock_token=lock_token,
            runtime_authority=runtime_authority,
            launcher_offer=launcher_offer,
            executable=prepared_candidate["executable"],
            import_root=_candidate_import_root(prepared_candidate),
            activation_request_id=prepared_candidate["request_id"],
            activation_candidate_digest=prepared_candidate["candidate_digest"],
            exec_challenge=writer.fence["exec_challenge"],
        )
        readiness = _wait_readiness(control_fd, proc=process, stop_requested=lambda: False)
        if not isinstance(readiness, ReadinessEnvelope) or readiness.admission_request is None:
            raise ProtocolPrerequisite(
                "versioned_readiness_required", "activation requires versioned readiness"
            )
        fresh_compatibility = assess_protocol_compatibility(
            launcher_offer, readiness.candidate_offer
        )
        if fresh_compatibility["decision"] != "worker_only":
            raise ProtocolPrerequisite(
                fresh_compatibility["prerequisite_code"] or "protocol_incompatible",
                fresh_compatibility["message"],
            )
        request = readiness.admission_request
        if (
            request["request_id"] != prepared_candidate["request_id"]
            or request["candidate_digest"] != prepared_candidate["candidate_digest"]
            or request["worker_generation"] != candidate_identity_digest(readiness.candidate_offer)
            or request["worker_pid"] != process.pid
        ):
            raise ProtocolPrerequisite(
                "admission_identity_mismatch", "activation readiness identity conflicts"
            )
        verification = verify_loaded_runtime_identity(
            readiness.runtime_identity,
            authority=runtime_authority,
            worker_pid=process.pid,
            expected_workspace_root=workspace_root,
            expected_capability_generation=expected_capability_generation,
            observed_at=utc_now_iso(),
            expected_installed_source_root=Path(runtime_authority["installed_source_root"]),
        )
        if verification["state"] != "current" or verification["identity"] is None:
            raise ProtocolPrerequisite(
                "worker_verification_failed",
                verification["reason"] or "worker runtime verification failed",
            )
        identity = verification["identity"]
        if request["process_identity"] != identity["process_start_id"]:
            raise ProtocolPrerequisite(
                "admission_identity_mismatch", "worker process identity conflicts"
            )
        writer.persist_stage("ready", process_identities={"worker": identity["process_start_id"]})
        observer_request = _observer_request(
            writer=writer,
            candidate=prepared_candidate,
            launcher_offer=launcher_offer,
            worker_identity=identity,
            worker_generation=request["worker_generation"],
        )
        verdict = (observer or _default_observer)(observer_request)
        if (
            verdict.get("verdict") != "current"
            or verdict.get("observer_nonce") != observer_request["observer_nonce"]
            or verdict.get("request_id") != prepared_candidate["request_id"]
            or verdict.get("candidate_digest") != prepared_candidate["candidate_digest"]
            or verdict.get("launcher_offer_digest")
            != observer_request["launcher_offer_digest"]
            or verdict.get("worker_generation") != request["worker_generation"]
            or verdict.get("launcher_argv_sha256")
            != observer_request["launcher_expected_argv_sha256"]
            or verdict.get("launcher_import_root")
            != observer_request["launcher_import_root"]
            or verdict.get("worker_process_start_id") != identity["process_start_id"]
        ):
            raise ProtocolPrerequisite(
                "worker_verification_failed", "independent observer refused activation"
            )
        writer.persist_stage(
            "verified", process_identities={
                "worker": identity["process_start_id"],
                "observer": str(verdict.get("live_fact_digest")),
            }
        )
        recipe_reference = prepared_candidate.get("recipe_reference")
        recipe_digest = prepared_candidate.get("recipe_digest")
        if (
            isinstance(recipe_reference, str)
            and isinstance(recipe_digest, str)
            and recovery_authority_reference is not None
        ):
            writer.retain_working_recipe(
                reference=recipe_reference,
                content_digest=recipe_digest,
                authority_reference=str(Path(recovery_authority_reference).resolve()),
            )
        final = acknowledge_verified_worker(
            writer=writer,
            prepared_candidate=prepared_candidate,
            launcher_offer=launcher_offer,
            worker_identity=identity,
            admission_request=request,
            control_fd=control_fd,
            observer=observer,
        )
        process_observation: UpgradeProcessObservation = {
            "version": 1,
            "observed_at": utc_now_iso(),
            "request_id": prepared_candidate["request_id"],
            "candidate_digest": prepared_candidate["candidate_digest"],
            "sequence": final["sequence"],
            "writer_generation": writer.fence["generation"],
            "launcher_incarnation": writer.fence["launcher_incarnation"],
            "exec_challenge": writer.fence["exec_challenge"],
            "launcher_argv_sha256": str(verdict["launcher_argv_sha256"]),
            "launcher_import_root": str(verdict["launcher_import_root"]),
            "live_fact_digest": str(verdict["live_fact_digest"]),
            "launcher": {
                "pid": writer.fence["pid"],
                "boot_id": writer.fence["boot_id"],
                "process_start_id": writer.fence["process_start_identity"],
                "source_digest": launcher_offer["source_generation"],
                "protocol_generation": launcher_offer["protocol_generation"],
            },
            "worker": {
                "pid": identity["worker_pid"],
                "boot_id": identity["host_boot_id"],
                "process_start_id": identity["process_start_id"],
                "source_digest": identity["installed_source_sha256"],
                "capability_generation": identity["capability_generation"],
            },
        }
        return ActivatedWorker(
            process=process,
            process_group=pgid,
            control_fd=control_fd,
            identity=identity,
            compatibility=fresh_compatibility,
            transition=transition_projection(final),
            process_observation=process_observation,
        )
    except BaseException:
        if control_fd >= 0:
            try:
                os.close(control_fd)
            except OSError:
                pass
        if process is not None and process.poll() is None:
            try:
                os.killpg(pgid, signal.SIGTERM)
                process.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        raise


def acknowledge_verified_worker(
    *,
    writer: SupervisorTransitionWriter,
    prepared_candidate: PreparedCandidate,
    launcher_offer: ProtocolOffer,
    worker_identity: LoadedRuntimeIdentity,
    admission_request: AdmissionRequest,
    control_fd: int,
    observer: PairObserver | None = None,
) -> dict[str, object]:
    """Reinspect a durable ``verified`` stage, then acknowledge its exact worker.

    This separate boundary is deliberate: if the launcher is interrupted after
    persisting ``verified``, an explicit resume must reconstruct the live control
    facts and call here.  The receipt alone can never authorize acknowledgement.
    """

    record = read_supervisor_transition(Path(prepared_candidate["workspace_root"]))
    if (
        record is None
        or record["writer_fence"] != writer.fence
        or record["stage"] != "verified"
        or admission_request["request_id"] != record["request_id"]
        or admission_request["candidate_digest"] != record["candidate_digest"]
        or admission_request["worker_pid"] != worker_identity["worker_pid"]
        or admission_request["process_identity"] != worker_identity["process_start_id"]
    ):
        raise ProtocolPrerequisite(
            "admission_identity_mismatch", "verified activation identity conflicts"
        )
    # Always obtain a new verdict after durable persistence.  A crash between
    # the preceding inspection and journal write therefore cannot replay it.
    observer_request = _observer_request(
        writer=writer,
        candidate=prepared_candidate,
        launcher_offer=launcher_offer,
        worker_identity=worker_identity,
        worker_generation=admission_request["worker_generation"],
    )
    verdict = (observer or _default_observer)(observer_request)
    if (
        verdict.get("verdict") != "current"
        or verdict.get("observer_nonce") != observer_request["observer_nonce"]
        or verdict.get("request_id") != record["request_id"]
        or verdict.get("candidate_digest") != record["candidate_digest"]
        or verdict.get("launcher_offer_digest")
        != observer_request["launcher_offer_digest"]
        or verdict.get("worker_generation") != admission_request["worker_generation"]
        or verdict.get("worker_process_start_id") != worker_identity["process_start_id"]
    ):
        raise ProtocolPrerequisite(
            "worker_verification_failed", "fresh admission observer refused activation"
        )
    os.write(
        control_fd,
        make_admission_ack(
            admission_request,
            launcher_generation=launcher_offer["source_generation"],
            verdict="admitted",
            prerequisite_code=None,
            expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
            deployment_verified=True,
        ),
    )
    return writer.persist_stage(
        "admission_acknowledged",
        process_identities={"worker": worker_identity["process_start_id"]},
    )


__all__ = ["ActivatedWorker", "acknowledge_verified_worker", "activate_worker_only"]
