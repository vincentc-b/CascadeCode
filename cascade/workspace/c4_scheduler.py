"""Project-scoped, durable scheduling for C4 artifact renders."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import tempfile
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Literal

from cascade.task.lifecycle_lock import task_lifecycle_lock, task_lifecycle_read_lock
from cascade.workspace.c4_closure import C4SourceClosure, C4SourceFile
from cascade.workspace.c4_render import (
    STRUCTURIZR_IMAGE_DIGEST,
    C4ArtifactRenderer,
    C4RenderArtifact,
    C4RenderFailure,
    C4RenderSettings,
    _ARTIFACT_VERSION,
    _BINDING_ADAPTER,
    _binding_adapter_identity,
    _snapshot_verified_closure,
)
from cascade.workspace.c4_source import C4SourceError, validate_c4_workspace
from cascade.workspace.c4_diff import C4SemanticModelArtifact


ScheduledStatus = Literal["pending", "running", "ready", "empty", "failed", "cancelled"]
_LEDGER_VERSION = 1
_MAX_TASK_RECONCILIATIONS = 64
_MAX_VERIFIED_READS = 8
_MAX_EVIDENCE_ENTRIES = 20_000
_MAX_CACHED_EVIDENCE_ENTRIES = 20_000
_VERIFICATION_LOCK_STRIPES = 64
_VERIFICATION_EVIDENCE_VERSION = 1


class C4RenderAdmissionError(RuntimeError):
    """A stable scheduler admission failure suitable for an HTTP adapter."""

    def __init__(self, code: str, message: str, *, retry_after_seconds: int | None = None) -> None:
        self.code = code
        self.retry_after_seconds = retry_after_seconds
        super().__init__(f"{code}: {message}")


@dataclass(frozen=True)
class C4ScheduledRender:
    operation_id: str
    render_identity: str
    status: ScheduledStatus
    owner: str
    snapshot_id: str
    attempts: int
    recovery_attempts: int
    created_at: float
    updated_at: float
    failure: C4RenderFailure | None = None
    artifact: C4RenderArtifact | None = None


@dataclass(frozen=True)
class _VerifiedRead:
    row_identity: str
    filesystem_evidence: tuple[tuple[object, ...], ...]
    status: ScheduledStatus
    failure: C4RenderFailure | None
    artifact: C4RenderArtifact | None
    closure: C4SourceClosure | None


class C4ScheduledRenderOperation:
    """A durable operation handle; reads never start rendering."""

    def __init__(self, scheduler: "C4RenderScheduler", operation_id: str) -> None:
        self._scheduler = scheduler
        self.operation_id = operation_id

    def snapshot(self) -> C4ScheduledRender:
        return self._scheduler.get(self.operation_id)

    def wait(self, timeout: float | None = None) -> C4ScheduledRender:
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            result = self.snapshot()
            if result.status not in {"pending", "running"}:
                return result
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("C4 scheduled render is still running")
            time.sleep(0.02)

    def cancel(self) -> bool:
        return self._scheduler.cancel(self.operation_id)


class C4RenderScheduler:
    """Admit and run a bounded number of renders for one project.

    The ledger and source snapshots are operational metadata.  Review and
    acceptance authority remains in :class:`ArchitectureReviewStore`.
    """

    def __init__(
        self,
        project_root: Path | str,
        *,
        renderer: C4ArtifactRenderer | None = None,
        max_active: int = 1,
        max_pending: int = 32,
        ledger_path: Path | str | None = None,
        start_worker: bool = True,
    ) -> None:
        if max_active < 1 or max_pending < 0:
            raise ValueError("render scheduler bounds must be non-negative with an active worker")
        self.project_root = Path(project_root).resolve()
        self.renderer = renderer or C4ArtifactRenderer(
            self.project_root / ".cascade" / "c4-render-cache"
        )
        self.max_active = max_active
        self.max_pending = max_pending
        self.ledger_path = Path(ledger_path).resolve() if ledger_path else (
            self.project_root / ".cascade" / "c4-render-operations.json"
        )
        self.source_directory = self.ledger_path.parent / "c4-render-sources"
        self._worker_id = f"{os.getpid()}:{uuid.uuid4().hex}"
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._verified_reads_lock = threading.Lock()
        self._verification_locks = tuple(
            threading.Lock() for _ in range(_VERIFICATION_LOCK_STRIPES)
        )
        self._verified_reads: OrderedDict[str, _VerifiedRead] = OrderedDict()
        self._verified_evidence_entries = 0
        self.reconcile()
        if start_worker:
            for index in range(max_active):
                thread = threading.Thread(
                    target=self._worker,
                    name=f"c4-render-scheduler-{index}",
                    daemon=True,
                )
                thread.start()
                self._threads.append(thread)
            self._wake.set()

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        for thread in self._threads:
            thread.join(timeout=1)

    def __enter__(self) -> "C4RenderScheduler":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def admit(
        self,
        closure: C4SourceClosure,
        settings: C4RenderSettings | None = None,
        *,
        owner: str,
        snapshot_id: str,
    ) -> C4ScheduledRenderOperation:
        if not owner.strip() or not snapshot_id.strip():
            raise ValueError("render owner and snapshot ID must be non-blank")
        chosen = settings or C4RenderSettings()
        identity = render_identity(closure.digest, chosen)
        operation_id = f"c4-render-{identity}"
        now = time.time()
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            existing = ledger["operations"].get(operation_id)
            if existing is not None:
                if existing["owner"] != owner or existing["snapshot_id"] != snapshot_id:
                    associations = existing.setdefault("associations", [])
                    association = {"owner": owner, "snapshot_id": snapshot_id}
                    if association not in associations:
                        associations.append(association)
                        existing["updated_at"] = now
                        self._write(ledger)
                return C4ScheduledRenderOperation(self, operation_id)
            pending = sum(
                row["status"] == "pending" for row in ledger["operations"].values()
            )
            running = sum(
                row["status"] == "running" for row in ledger["operations"].values()
            )
            # One admission may become active immediately; the pending bound is
            # deliberately independent of the active bound.
            if pending + running >= self.max_pending + self.max_active:
                raise C4RenderAdmissionError(
                    "queue_full",
                    "the project render queue is full; retry after an active render completes",
                    retry_after_seconds=2,
                )
            source = self.source_directory / operation_id
            self._snapshot_source(closure, source)
            ledger["operations"][operation_id] = {
                "operation_id": operation_id,
                "render_identity": identity,
                "identity_inputs": _render_identity_inputs(closure.digest, chosen),
                "status": "pending",
                "owner": owner,
                "snapshot_id": snapshot_id,
                "associations": [],
                "closure": _closure_to_dict(closure),
                "settings": chosen.cache_payload(),
                "source_directory": source.relative_to(self.ledger_path.parent).as_posix(),
                "attempts": 0,
                "recovery_attempts": 0,
                "explicit_retries": 0,
                "created_at": now,
                "updated_at": now,
                "lease": None,
                "failure": None,
                "artifact": None,
            }
            self._write(ledger)
        self._wake.set()
        return C4ScheduledRenderOperation(self, operation_id)

    def get(self, operation_id: str) -> C4ScheduledRender:
        with task_lifecycle_read_lock(root=self.project_root):
            row = self._read()["operations"].get(operation_id)
        if row is None:
            raise KeyError(operation_id)
        return self._verified_scheduled(row)

    def get_semantic_artifact(
        self, operation_id: str, *, artifact_ref: str, allow_empty: bool = False
    ) -> C4SemanticModelArtifact:
        """Load one durable ready render with its validated source contract.

        Review projection is read-only: it may reuse a completed scheduled render,
        but it must never start renderer work or reconstruct identity from labels.
        """

        if not artifact_ref.strip():
            raise ValueError("semantic artifact reference must be non-blank")
        with task_lifecycle_read_lock(root=self.project_root):
            row = self._read()["operations"].get(operation_id)
        if row is None:
            raise KeyError(operation_id)
        scheduled = self._verified_scheduled(row)
        accepted = {"ready", "empty"} if allow_empty else {"ready"}
        if scheduled.status not in accepted or scheduled.artifact is None:
            failure = scheduled.failure
            raise C4RenderAdmissionError(
                failure.code if failure else "artifact_unavailable",
                failure.message if failure else f"render {operation_id} is {scheduled.status}",
            )
        row_identity = _verified_row_identity(row)
        with self._verified_reads_lock:
            cached = self._verified_reads.get(operation_id)
        closure = cached.closure if cached is not None else None
        if closure is None or cached.row_identity != row_identity:
            closure = _closure_from_row(row, self._source_path(row))
            if cached is not None and cached.row_identity == row_identity:
                with self._verified_reads_lock:
                    current = self._verified_reads.get(operation_id)
                    if current is cached:
                        self._verified_reads[operation_id] = replace(
                            cached, closure=closure
                        )
        return C4SemanticModelArtifact(artifact_ref, scheduled.artifact, closure.contract)

    def _verified_scheduled(self, row: dict[str, object]) -> C4ScheduledRender:
        scheduled = _scheduled_from_row(row)
        artifact = scheduled.artifact
        if scheduled.status not in {"ready", "empty"}:
            return scheduled
        if artifact is None:
            return replace(
                scheduled,
                status="failed",
                failure=C4RenderFailure(
                    "invalid_artifact", "cache", "durable render has no artifact"
                ),
            )
        # Test and integration adapters may persist an opaque artifact and own
        # verification themselves. They remain fully checked on every read;
        # filesystem evidence is available only for the production path.
        if artifact.artifact_directory is None:
            try:
                closure = _closure_from_row(row, self._source_path(row))
                inputs = _validate_pinned_render_identity(row, closure, artifact)
                verified = self.renderer.verify_persisted(artifact, closure, inputs)
                if verified.status == scheduled.status:
                    return replace(scheduled, artifact=verified)
                failure = verified.failure or C4RenderFailure(
                    "invalid_artifact", "cache", "durable render status changed"
                )
                return replace(
                    scheduled, status="failed", failure=failure, artifact=None
                )
            except (C4SourceError, OSError, TypeError, ValueError) as exc:
                return replace(
                    scheduled,
                    status="failed",
                    failure=C4RenderFailure("invalid_artifact", "cache", str(exc)),
                    artifact=None,
                )
        operation_id = scheduled.operation_id
        row_identity = _verified_row_identity(row)
        roots = (self._source_path(row), artifact.artifact_directory)
        verification_lock = self._verification_locks[
            int(hashlib.sha256(operation_id.encode()).hexdigest()[:8], 16)
            % len(self._verification_locks)
        ]
        with verification_lock:
            with self._verified_reads_lock:
                cached = self._verified_reads.get(operation_id)
            if cached is not None and cached.row_identity == row_identity:
                try:
                    evidence = _filesystem_evidence(roots)
                except (OSError, TypeError, ValueError):
                    evidence = None
                if evidence == cached.filesystem_evidence:
                    with self._verified_reads_lock:
                        self._verified_reads.move_to_end(operation_id)
                    return replace(
                        scheduled,
                        status=cached.status,
                        failure=cached.failure,
                        artifact=cached.artifact,
                    )
            with self._verified_reads_lock:
                removed = self._verified_reads.pop(operation_id, None)
                if removed is not None:
                    self._verified_evidence_entries -= len(
                        removed.filesystem_evidence
                    )
            try:
                evidence_before = _filesystem_evidence(roots)
                if _durable_evidence_matches(
                    row.get("verification_evidence"), row_identity, evidence_before
                ):
                    closure = None
                    result = replace(
                        scheduled, artifact=replace(artifact, cache_hit=True)
                    )
                else:
                    closure = _closure_from_row(row, self._source_path(row))
                    inputs = _validate_pinned_render_identity(row, closure, artifact)
                    verified = self.renderer.verify_persisted(artifact, closure, inputs)
                    if verified.status != scheduled.status:
                        failure = verified.failure or C4RenderFailure(
                            "invalid_artifact", "cache", "durable render status changed"
                        )
                        result = replace(
                            scheduled, status="failed", failure=failure, artifact=None
                        )
                    else:
                        result = replace(scheduled, artifact=verified)
                evidence_after = _filesystem_evidence(roots)
                if evidence_before != evidence_after:
                    raise ValueError("durable render changed while it was verified")
            except (C4SourceError, OSError, TypeError, ValueError) as exc:
                result = replace(
                    scheduled,
                    status="failed",
                    failure=C4RenderFailure("invalid_artifact", "cache", str(exc)),
                    artifact=None,
                )
                evidence_after = None
            if evidence_after is not None:
                with self._verified_reads_lock:
                    self._verified_reads[operation_id] = _VerifiedRead(
                        row_identity=row_identity,
                        filesystem_evidence=evidence_after,
                        status=result.status,
                        failure=result.failure,
                        artifact=result.artifact,
                        closure=closure,
                    )
                    self._verified_evidence_entries += len(evidence_after)
                    self._verified_reads.move_to_end(operation_id)
                    while (
                        len(self._verified_reads) > _MAX_VERIFIED_READS
                        or self._verified_evidence_entries
                        > _MAX_CACHED_EVIDENCE_ENTRIES
                    ):
                        _, evicted = self._verified_reads.popitem(last=False)
                        self._verified_evidence_entries -= len(
                            evicted.filesystem_evidence
                        )
            return result

    def retry(self, operation_id: str) -> C4ScheduledRenderOperation:
        # A verified read can fail while the published ledger row still says
        # ready. Bind that finding to this exact row across the lock upgrade.
        with task_lifecycle_read_lock(root=self.project_root):
            original = self._read()["operations"].get(operation_id)
        repair = (
            original and original["status"] in {"ready", "empty"}
            and self._verified_scheduled(original).status == "failed"
        )
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            row = ledger["operations"].get(operation_id)
            if row is None:
                raise KeyError(operation_id)
            if row["status"] not in {"failed", "cancelled"} and not (repair and row == original):
                raise C4RenderAdmissionError("retry_not_allowed", "only failed renders may be retried")
            if not self._source_path(row).is_dir():
                raise C4RenderAdmissionError("source_unavailable", "the exact render source is unavailable")
            admitted = sum(
                candidate["status"] in {"pending", "running"}
                for candidate in ledger["operations"].values()
            )
            if admitted >= self.max_pending + self.max_active:
                raise C4RenderAdmissionError(
                    "queue_full",
                    "the project render queue is full; retry after an active render completes",
                    retry_after_seconds=2,
                )
            row.update(
                status="pending", lease=None, failure=None, artifact=None,
                explicit_retries=row["explicit_retries"] + 1, updated_at=time.time(),
            )
            row.pop("task_reconciliation_pending", None)
            row.pop("verification_evidence", None)
            self._write(ledger)
        self._wake.set()
        return C4ScheduledRenderOperation(self, operation_id)

    def cancel(self, operation_id: str) -> bool:
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            row = ledger["operations"].get(operation_id)
            if row is None:
                raise KeyError(operation_id)
            if row["status"] != "pending":
                return False
            row.update(status="cancelled", updated_at=time.time())
            if _task_render_owners(row):
                row["task_reconciliation_pending"] = True
            self._write(ledger)
            completed = json.loads(json.dumps(row))
        if completed.get("task_reconciliation_pending") and (
            _reconcile_task_render_completion(self.project_root, completed)
        ):
            self._complete_task_reconciliation(operation_id)
        return True

    def reconcile(self) -> None:
        """Recover interrupted work once without rendering on the caller thread."""

        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            changed = _reconcile_running(ledger)
            if changed:
                self._write(ledger)
            completed = sorted(
                (
                    json.loads(json.dumps(row))
                    for row in ledger["operations"].values()
                    if row.get("status") in {"ready", "empty", "failed", "cancelled"}
                    and row.get("task_reconciliation_pending") is True
                ),
                key=lambda row: (row.get("updated_at", 0), row.get("operation_id", "")),
            )[:_MAX_TASK_RECONCILIATIONS]
        for row in completed:
            if _reconcile_task_render_completion(self.project_root, row):
                self._complete_task_reconciliation(str(row["operation_id"]))
        if changed:
            self._wake.set()

    def _worker(self) -> None:
        while not self._stop.is_set():
            row = self._claim()
            if row is None:
                self._wake.wait(0.5)
                self._wake.clear()
                continue
            operation_id = row["operation_id"]
            try:
                closure = _closure_from_row(row, self._source_path(row))
                settings = C4RenderSettings(**row["settings"])
                if row["render_identity"] != render_identity(closure.digest, settings):
                    raise ValueError(
                        "renderer version changed before this pinned render completed; "
                        "refresh the architecture snapshot to admit the current renderer"
                    )
                if row["explicit_retries"] and isinstance(self.renderer, C4ArtifactRenderer):
                    self.renderer.prepare_retry(closure, settings)
                result = self.renderer.submit(closure, settings).wait(
                    timeout=settings.timeout_seconds + 5
                )
            except (C4SourceError, OSError, ValueError) as exc:
                result = C4RenderArtifact(
                    status="render_error",
                    closure_digest=row["closure"]["digest"],
                    failure=C4RenderFailure("invalid_artifact", "source", str(exc)),
                )
            except Exception as exc:
                result = C4RenderArtifact(
                    status="render_error",
                    closure_digest=row["closure"]["digest"],
                    failure=C4RenderFailure("internal_error", "scheduler", str(exc)),
                )
            self._finish(operation_id, result)

    def _claim(self) -> dict[str, object] | None:
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            if _reconcile_running(ledger):
                self._write(ledger)
            active = sum(row["status"] == "running" for row in ledger["operations"].values())
            if active >= self.max_active:
                return None
            rows = sorted(
                (row for row in ledger["operations"].values() if row["status"] == "pending"),
                key=lambda row: (row["created_at"], row["operation_id"]),
            )
            if not rows:
                return None
            row = rows[0]
            settings = C4RenderSettings(**row["settings"])
            row["status"] = "running"
            row["attempts"] += 1
            row["updated_at"] = time.time()
            row["lease"] = {
                "worker_id": self._worker_id,
                "pid": os.getpid(),
                "expires_at": time.time() + settings.timeout_seconds + 10,
            }
            self._write(ledger)
            return json.loads(json.dumps(row))

    def _finish(self, operation_id: str, result: C4RenderArtifact) -> None:
        if (
            result.status in {"ready", "empty"}
            and result.artifact_directory is not None
        ):
            with task_lifecycle_lock(root=self.project_root):
                ledger = self._read()
                row = ledger["operations"].get(operation_id)
                if row is None or row["status"] != "running":
                    return
                lease = row.get("lease") or {}
                if lease.get("worker_id") != self._worker_id:
                    return
                # Keep the operation non-ready while complete verification and
                # evidence capture run. Polls stay responsive and cannot race a
                # ready receipt whose verified evidence is not available yet.
                settings = C4RenderSettings(**row["settings"])
                lease["expires_at"] = time.time() + settings.timeout_seconds + 10
                row["lease"] = lease
                self._write(ledger)
                candidate = json.loads(json.dumps(row))
                candidate.update(
                    status=result.status,
                    lease=None,
                    updated_at=time.time(),
                    artifact=_artifact_to_dict(result),
                    failure=None,
                )
            verified = self._verified_scheduled(candidate)
            if verified.status != result.status or verified.artifact is None:
                result = C4RenderArtifact(
                    status="render_error",
                    closure_digest=result.closure_digest,
                    failure=verified.failure
                    or C4RenderFailure(
                        "invalid_artifact",
                        "cache",
                        "completed render could not be verified",
                    ),
                )
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            row = ledger["operations"].get(operation_id)
            if row is None or row["status"] != "running":
                return
            lease = row.get("lease") or {}
            if lease.get("worker_id") != self._worker_id:
                return
            status: ScheduledStatus
            if result.status in {"ready", "empty"}:
                status = result.status
                row["artifact"] = _artifact_to_dict(result)
                row["failure"] = None
                with self._verified_reads_lock:
                    verified_read = self._verified_reads.get(operation_id)
                if verified_read is not None:
                    row["verification_evidence"] = _durable_evidence(
                        verified_read.row_identity,
                        verified_read.filesystem_evidence,
                    )
            elif result.status == "cancelled":
                status = "cancelled"
                row["failure"] = _failure_to_dict(result.failure)
                row.pop("verification_evidence", None)
            else:
                status = "failed"
                row.pop("verification_evidence", None)
                row["failure"] = _failure_to_dict(result.failure) or {
                    "code": "internal_error", "stage": "scheduler",
                    "message": f"renderer ended in {result.status}",
                }
            row.update(status=status, lease=None, updated_at=time.time())
            if _task_render_owners(row):
                row["task_reconciliation_pending"] = True
            self._write(ledger)
            completed = json.loads(json.dumps(row))
        if completed.get("task_reconciliation_pending") and (
            _reconcile_task_render_completion(self.project_root, completed)
        ):
            self._complete_task_reconciliation(operation_id)
        self._wake.set()

    def _complete_task_reconciliation(self, operation_id: str) -> None:
        with task_lifecycle_lock(root=self.project_root):
            ledger = self._read()
            row = ledger["operations"].get(operation_id)
            if (
                row is None
                or row.get("status") not in {"ready", "empty", "failed", "cancelled"}
                or row.pop("task_reconciliation_pending", None) is not True
            ):
                return
            self._write(ledger)

    def _snapshot_source(self, closure: C4SourceClosure, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}.", dir=destination.parent))
        try:
            _snapshot_verified_closure(closure, temporary)
            # A crash after snapshotting but before the atomic ledger write can
            # leave only this operation-owned directory behind.
            if destination.exists():
                shutil.rmtree(destination)
            os.replace(temporary, destination)
        finally:
            shutil.rmtree(temporary, ignore_errors=True)

    def _source_path(self, row: dict[str, object]) -> Path:
        relative = Path(str(row["source_directory"]))
        path = (self.ledger_path.parent / relative).resolve()
        if self.ledger_path.parent.resolve() not in path.parents:
            raise ValueError("render source path escapes operational metadata")
        return path

    def _read(self) -> dict[str, object]:
        if not self.ledger_path.exists():
            return {"version": _LEDGER_VERSION, "operations": {}}
        try:
            value = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"invalid C4 render ledger: {self.ledger_path}") from exc
        if (
            not isinstance(value, dict) or value.get("version") != _LEDGER_VERSION
            or set(value) != {"version", "operations"}
            or not isinstance(value["operations"], dict)
        ):
            raise RuntimeError(f"unsupported C4 render ledger: {self.ledger_path}")
        return value

    def _write(self, ledger: dict[str, object]) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(prefix=f".{self.ledger_path.name}.", dir=self.ledger_path.parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump(ledger, handle, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, self.ledger_path)
        finally:
            if os.path.exists(name):
                os.unlink(name)


def _render_identity_inputs(closure_digest: str, settings: C4RenderSettings) -> dict[str, object]:
    return {
        "closure_digest": closure_digest,
        "image_digest": STRUCTURIZR_IMAGE_DIGEST,
        "artifact_version": _ARTIFACT_VERSION,
        **_binding_adapter_identity(_BINDING_ADAPTER),
        "settings": settings.cache_payload(),
    }


def _reconcile_task_render_completion(
    project_root: Path, row: dict[str, object]
) -> bool:
    """Notify bounded Task evidence after the scheduler ledger is durable."""

    from cascade.task.execution import (
        ExecutionStoreUnavailable,
        reconcile_render_completion,
    )

    task_ids = _task_render_owners(row)
    if not task_ids:
        return True
    try:
        reconcile_render_completion(
            str(row.get("operation_id")), task_ids, root=project_root
        )
    except (ExecutionStoreUnavailable, OSError):
        # The terminal scheduler receipt is durable. A later scheduler startup
        # retries this bounded reconciliation without making projections write.
        return False
    return True


def _task_render_owners(row: dict[str, object]) -> tuple[str, ...]:
    owners = [row.get("owner")]
    owners.extend(
        association.get("owner")
        for association in row.get("associations", [])
        if isinstance(association, dict)
    )
    return tuple(
        dict.fromkeys(
            owner
            for owner in owners
            if isinstance(owner, str) and owner.startswith("task_")
        )
    )


def _identity_digest(payload: dict[str, object]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def render_identity(closure_digest: str, settings: C4RenderSettings) -> str:
    """New admissions use the current renderer; completed renders keep their inputs."""
    return _identity_digest(_render_identity_inputs(closure_digest, settings))


def _validate_pinned_render_identity(
    row: dict[str, object], closure: C4SourceClosure, artifact: C4RenderArtifact,
) -> dict[str, object]:
    inputs = row.get("identity_inputs")
    legacy = inputs is None
    if legacy:
        # The only pre-versioned adapter shipped with schema 3. Do not bless
        # arbitrary old digests or reinterpret completed renders as current.
        inputs = {
            "closure_digest": closure.digest,
            # Schema 3 predates persisted identity inputs. Its ledger artifact
            # is the durable copy of the producing image digest; the operation
            # identity and renderer manifest verification independently prove it.
            "image_digest": artifact.image_digest,
            "artifact_version": 3,
            "adapter_format": 1,
            "adapter_sha256": "04a32a0141a2578724d6826b74d2192ba9bb94f971b00600350d1225d5ac3a2b",
            "settings": row["settings"],
        }
    if (not isinstance(inputs, dict)
            or set(inputs) != {"closure_digest", "image_digest", "artifact_version",
                               "adapter_format", "adapter_sha256", "settings"}
            or inputs["closure_digest"] != closure.digest
            or inputs["settings"] != C4RenderSettings(**row["settings"]).cache_payload()
            or not isinstance(inputs["image_digest"], str)
            or not inputs["image_digest"].startswith("sha256:")
            or len(inputs["image_digest"]) != 71
            or any(character not in "0123456789abcdef"
                   for character in inputs["image_digest"][7:])
            or inputs["image_digest"] != artifact.image_digest
            or artifact.closure_digest != closure.digest
            or _identity_digest(inputs) != row["render_identity"]
            or row["operation_id"] != "c4-render-" + row["render_identity"]):
        raise ValueError("durable render identity is invalid")
    return inputs


def _verified_row_identity(row: dict[str, object]) -> str:
    """Bind process-local verification evidence to its durable inputs."""

    payload = {
        key: row.get(key)
        for key in (
            "operation_id",
            "render_identity",
            "identity_inputs",
            "status",
            "closure",
            "settings",
            "artifact",
        )
    }
    return hashlib.sha256(
        json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def _filesystem_evidence(
    roots: tuple[Path | None, ...],
) -> tuple[tuple[object, ...], ...]:
    """Capture bounded metadata that changes whenever verified files change.

    Full content and semantic verification remains the authority. This evidence
    avoids repeating it while the exact source and artifact trees retain their
    inode, size, mode and kernel-maintained change timestamps. A restart may
    match this inventory to evidence persisted only after a complete successful
    verification; missing or mismatched durable evidence performs a full check.
    """

    evidence: list[tuple[object, ...]] = []
    for root_index, root in enumerate(roots):
        if root is None:
            raise ValueError("durable render evidence root is missing")
        root = root.absolute()
        pending = [(root, ".")]
        while pending:
            path, relative = pending.pop()
            metadata = path.lstat()
            mode = metadata.st_mode
            if stat.S_ISLNK(mode):
                raise ValueError(f"durable render evidence contains symlink {relative!r}")
            if not stat.S_ISREG(mode) and not stat.S_ISDIR(mode):
                raise ValueError(
                    f"durable render evidence contains special file {relative!r}"
                )
            evidence.append(
                (
                    root_index,
                    relative,
                    mode,
                    metadata.st_dev,
                    metadata.st_ino,
                    metadata.st_size,
                    metadata.st_mtime_ns,
                    metadata.st_ctime_ns,
                )
            )
            if len(evidence) > _MAX_EVIDENCE_ENTRIES:
                raise ValueError("durable render evidence inventory is too large")
            if stat.S_ISDIR(mode):
                children = sorted(path.iterdir(), key=lambda item: item.name, reverse=True)
                pending.extend(
                    (child, child.relative_to(root).as_posix()) for child in children
                )
    return tuple(evidence)


def _durable_evidence(
    row_identity: str, evidence: tuple[tuple[object, ...], ...]
) -> dict[str, object]:
    return {
        "version": _VERIFICATION_EVIDENCE_VERSION,
        "row_identity": row_identity,
        "entries": len(evidence),
        "filesystem_sha256": hashlib.sha256(
            json.dumps(evidence, separators=(",", ":"), allow_nan=False).encode()
        ).hexdigest(),
    }


def _durable_evidence_matches(
    value: object,
    row_identity: str,
    evidence: tuple[tuple[object, ...], ...],
) -> bool:
    return isinstance(value, dict) and value == _durable_evidence(
        row_identity, evidence
    )


def _closure_to_dict(closure: C4SourceClosure) -> dict[str, object]:
    return {
        "target_repository_key": closure.target_repository_key,
        "destination_repository_key": closure.destination_repository_key,
        "destination_repository_role": closure.destination_repository_role,
        "code_directory": closure.code_directory.as_posix(),
        "design_owner_directory": closure.design_owner_directory.as_posix(),
        "revision": closure.revision,
        "architecture_root": closure.architecture_root.as_posix(),
        "source": closure.source.as_posix(),
        "digest": closure.digest,
        "files": [
            {**asdict(item), "path": item.path.as_posix(),
             "repository_path": item.repository_path.as_posix()}
            for item in closure.files
        ],
    }


def _closure_from_row(row: dict[str, object], source_directory: Path) -> C4SourceClosure:
    value = row["closure"]
    files = tuple(
        C4SourceFile(
            path=Path(item["path"]), repository_path=Path(item["repository_path"]),
            owner=item["owner"], revision=item["revision"], sha256=item["sha256"],
        )
        for item in value["files"]
    )
    _verify_source_files(source_directory, files)
    closure = C4SourceClosure(
        target_repository_key=value["target_repository_key"],
        destination_repository_key=value["destination_repository_key"],
        destination_repository_role=value["destination_repository_role"],
        code_directory=Path(value["code_directory"]),
        design_owner_directory=Path(value["design_owner_directory"]),
        revision=value["revision"], architecture_root=Path(value["architecture_root"]),
        source=Path(value["source"]), files=files, digest=value["digest"],
        input_directory=source_directory, contract=validate_c4_workspace(source_directory),
    )
    if closure.computed_digest() != closure.digest:
        raise ValueError("durable C4 closure identity is invalid")
    return closure


def _verify_source_files(
    source_directory: Path, files: tuple[C4SourceFile, ...]
) -> None:
    """Prove the durable source snapshot still has its exact pinned bytes."""

    for item in files:
        if item.path.is_absolute() or not item.path.parts or ".." in item.path.parts:
            raise ValueError(f"invalid durable C4 source path {item.path.as_posix()!r}")
    expected = {item.path: item.sha256 for item in files}
    if len(expected) != len(files):
        raise ValueError("durable C4 closure contains duplicate source paths")
    actual: set[Path] = set()
    for path in source_directory.rglob("*"):
        relative = path.relative_to(source_directory)
        metadata = path.lstat()
        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(
                f"durable C4 closure contains symlink {relative.as_posix()!r}"
            )
        if stat.S_ISREG(metadata.st_mode):
            actual.add(relative)
        elif not stat.S_ISDIR(metadata.st_mode):
            raise ValueError(
                f"durable C4 closure contains special file {relative.as_posix()!r}"
            )
    if actual != set(expected):
        missing = sorted(path.as_posix() for path in set(expected) - actual)
        extra = sorted(path.as_posix() for path in actual - set(expected))
        raise ValueError(
            f"durable C4 source inventory changed; missing={missing}, extra={extra}"
        )
    for relative, expected_hash in expected.items():
        descriptor = os.open(
            source_directory / relative,
            os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0),
        )
        with os.fdopen(descriptor, "rb") as source_file:
            if not stat.S_ISREG(os.fstat(source_file.fileno()).st_mode):
                raise ValueError(
                    f"durable C4 source is not regular: {relative.as_posix()!r}"
                )
            content = source_file.read()
        if hashlib.sha256(content).hexdigest() != expected_hash:
            raise ValueError(
                f"durable C4 source bytes changed: {relative.as_posix()!r}"
            )


def _artifact_to_dict(artifact: C4RenderArtifact) -> dict[str, object]:
    return {
        "status": artifact.status,
        "closure_digest": artifact.closure_digest,
        "image_digest": artifact.image_digest,
        "cache_key": artifact.cache_key,
        "cache_hit": artifact.cache_hit,
        "artifact_directory": str(artifact.artifact_directory) if artifact.artifact_directory else None,
        "semantic_workspace": str(artifact.semantic_workspace) if artifact.semantic_workspace else None,
        "semantic_workspace_sha256": artifact.semantic_workspace_sha256,
        "embedded_workspace": str(artifact.embedded_workspace) if artifact.embedded_workspace else None,
        "static_directory": str(artifact.static_directory) if artifact.static_directory else None,
        "svg_files": [str(path) for path in artifact.svg_files],
        "binding_manifest": str(artifact.binding_manifest) if artifact.binding_manifest else None,
        "interactive": artifact.interactive,
        "source_diff_reference": artifact.source_diff_reference,
        "view_keys": list(artifact.view_keys),
        "revision": artifact.revision,
        "source_files": list(artifact.source_files),
    }


def _artifact_from_dict(value: dict[str, object] | None) -> C4RenderArtifact | None:
    if value is None:
        return None
    artifact_directory = Path(value["artifact_directory"]) if value["artifact_directory"] else None
    semantic_workspace = Path(value["semantic_workspace"]) if value["semantic_workspace"] else None
    embedded_workspace = Path(value["embedded_workspace"]) if value["embedded_workspace"] else None
    static_directory = Path(value["static_directory"]) if value["static_directory"] else None
    binding_manifest = Path(value["binding_manifest"]) if value["binding_manifest"] else None
    return C4RenderArtifact(
        status=value["status"], closure_digest=value["closure_digest"],
        image_digest=value["image_digest"], cache_key=value["cache_key"],
        cache_hit=value["cache_hit"],
        artifact_directory=artifact_directory, semantic_workspace=semantic_workspace,
        semantic_workspace_sha256=value["semantic_workspace_sha256"],
        embedded_workspace=embedded_workspace, static_directory=static_directory,
        svg_files=tuple(Path(path) for path in value["svg_files"]),
        binding_manifest=binding_manifest, interactive=value["interactive"],
        source_diff_reference=value["source_diff_reference"],
        view_keys=tuple(value["view_keys"]), revision=value["revision"],
        source_files=tuple(value["source_files"]),
    )


def _failure_to_dict(failure: C4RenderFailure | None) -> dict[str, str] | None:
    return asdict(failure) if failure else None


def _scheduled_from_row(row: dict[str, object]) -> C4ScheduledRender:
    failure = C4RenderFailure(**row["failure"]) if row.get("failure") else None
    return C4ScheduledRender(
        operation_id=row["operation_id"], render_identity=row["render_identity"],
        status=row["status"], owner=row["owner"], snapshot_id=row["snapshot_id"],
        attempts=row["attempts"], recovery_attempts=row["recovery_attempts"],
        created_at=row["created_at"], updated_at=row["updated_at"], failure=failure,
        artifact=_artifact_from_dict(row.get("artifact")),
    )


def _reconcile_running(ledger: dict[str, object]) -> bool:
    changed = False
    for row in ledger["operations"].values():
        if row["status"] != "running" or _lease_is_live(row.get("lease")):
            continue
        row["lease"] = None
        row["updated_at"] = time.time()
        if row["recovery_attempts"] < 1:
            row["recovery_attempts"] += 1
            row["status"] = "pending"
        else:
            row["status"] = "failed"
            row["failure"] = {
                "code": "internal_error",
                "stage": "scheduler",
                "message": "render worker was interrupted after its automatic recovery attempt",
            }
        changed = True
    return changed


def _lease_is_live(lease: object) -> bool:
    if not isinstance(lease, dict):
        return False
    expires = lease.get("expires_at")
    pid = lease.get("pid")
    if not isinstance(expires, (int, float)) or expires <= time.time() or not isinstance(pid, int):
        return False
    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True
