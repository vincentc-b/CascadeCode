"""Durable, bounded C4 scheduling and interruption recovery."""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

import cascade.workspace.c4_render as c4_render
from cascade.workspace import (
    C4ArtifactRenderer,
    C4RenderAdmissionError,
    C4RenderArtifact,
    C4RenderFailure,
    C4RenderScheduler,
    C4SourceClosure,
    C4SourceFile,
    validate_c4_workspace,
)


class _ResultOperation:
    def __init__(self, result: C4RenderArtifact) -> None:
        self.result = result

    def wait(self, timeout: float | None = None) -> C4RenderArtifact:
        return self.result


class _RecordingRenderer(C4ArtifactRenderer):
    def __init__(self, cache_directory: Path, *, fail: bool = False) -> None:
        super().__init__(cache_directory)
        self.calls = 0
        self.fail = fail

    def submit(self, closure, settings=None):
        self.calls += 1
        if self.fail:
            result = C4RenderArtifact(
                status="render_error",
                closure_digest=closure.digest,
                failure=C4RenderFailure("export_failed", "svg_export", "fixture failure"),
            )
        else:
            result = C4RenderArtifact(
                status="ready", closure_digest=closure.digest,
                cache_key="cache-key", semantic_workspace_sha256="a" * 64,
                view_keys=("context",), revision=closure.revision,
            )
        return _ResultOperation(result)

    def verify_persisted(self, artifact, closure, identity_inputs):
        return replace(artifact, cache_hit=True)


class _CountingArtifactRenderer(C4ArtifactRenderer):
    def __init__(self, cache_directory: Path, *, delay: float = 0) -> None:
        super().__init__(cache_directory)
        self.verifications = 0
        self.delay = delay
        self._count_lock = threading.Lock()

    def verify_persisted(self, artifact, closure, identity_inputs):
        with self._count_lock:
            self.verifications += 1
        if self.delay:
            time.sleep(self.delay)
        return super().verify_persisted(artifact, closure, identity_inputs)


def test_scheduler_deduplicates_exact_identity_and_persists_verified_result(tmp_path: Path) -> None:
    root = _git_root(tmp_path)
    renderer = _RecordingRenderer(tmp_path / "cache")
    scheduler = C4RenderScheduler(root, renderer=renderer)
    try:
        closure = _closure(tmp_path, "one")
        cold_started = time.monotonic()
        first = scheduler.admit(closure, owner="feature", snapshot_id="a")
        duplicate = scheduler.admit(closure, owner="branch", snapshot_id="b")
        result = first.wait(2)
        cold_seconds = time.monotonic() - cold_started
        assert duplicate.operation_id == first.operation_id
        assert result.status == "ready"
        assert result.attempts == 1
        assert result.artifact and result.artifact.cache_key == "cache-key"
        assert renderer.calls == 1

        restarted = C4RenderScheduler(root, renderer=renderer, start_worker=False)
        try:
            warm_started = time.monotonic()
            durable = restarted.get(first.operation_id)
            warm_seconds = time.monotonic() - warm_started
            assert durable.status == "ready"
            assert durable.artifact and durable.artifact.semantic_workspace_sha256 == "a" * 64
            assert cold_seconds > 0 and warm_seconds >= 0
            print(
                f"C4 reuse phases: cold={cold_seconds:.6f}s "
                f"warm_restart={warm_seconds:.6f}s invocations={renderer.calls}"
            )
        finally:
            restarted.close()
    finally:
        scheduler.close()


def test_simultaneous_consumers_join_one_durable_render(tmp_path: Path) -> None:
    root = _git_root(tmp_path)
    closure = _closure(tmp_path, "shared")
    queued = C4RenderScheduler(root, start_worker=False)
    barrier = threading.Barrier(3)
    operations = []

    def admit(owner: str) -> None:
        barrier.wait()
        operations.append(queued.admit(closure, owner=owner, snapshot_id=owner))

    callers = [
        threading.Thread(target=admit, args=(owner,))
        for owner in ("browsing", "comparison", "publication")
    ]
    for caller in callers:
        caller.start()
    for caller in callers:
        caller.join()
    queued.close()

    assert len(operations) == 3
    assert len({operation.operation_id for operation in operations}) == 1
    renderer = _RecordingRenderer(tmp_path / "cache")
    restarted = C4RenderScheduler(root, renderer=renderer)
    try:
        deadline = time.monotonic() + 2
        while restarted.get(operations[0].operation_id).status in {"pending", "running"}:
            assert time.monotonic() < deadline
            time.sleep(0.02)
        assert restarted.get(operations[0].operation_id).status == "ready"
        assert renderer.calls == 1
    finally:
        restarted.close()


def test_scheduler_bounds_active_plus_pending_and_retry_keeps_identity(tmp_path: Path) -> None:
    root = _git_root(tmp_path)
    scheduler = C4RenderScheduler(
        root, renderer=_RecordingRenderer(tmp_path / "cache", fail=True),
        max_active=1, max_pending=1, start_worker=False,
    )
    try:
        one = scheduler.admit(_closure(tmp_path, "one"), owner="feature", snapshot_id="one")
        scheduler.admit(_closure(tmp_path, "two"), owner="feature", snapshot_id="two")
        with pytest.raises(C4RenderAdmissionError) as raised:
            scheduler.admit(_closure(tmp_path, "three"), owner="feature", snapshot_id="three")
        assert raised.value.code == "queue_full"
        assert raised.value.retry_after_seconds == 2
        assert one.snapshot().status == "pending"  # Reads do not start a renderer.
    finally:
        scheduler.close()

    failing = C4RenderScheduler(root, renderer=_RecordingRenderer(tmp_path / "cache", fail=True))
    try:
        failed = one.wait(2)
        assert failed.status == "failed"
        retried = failing.retry(one.operation_id)
        assert retried.operation_id == one.operation_id
        assert retried.wait(2).attempts == 2
    finally:
        failing.close()


def test_startup_reclaims_interruption_once_then_requires_explicit_retry(tmp_path: Path) -> None:
    root = _git_root(tmp_path)
    scheduler = C4RenderScheduler(root, start_worker=False)
    operation = scheduler.admit(_closure(tmp_path, "one"), owner="feature", snapshot_id="one")
    ledger_path = root / ".cascade" / "c4-render-operations.json"
    ledger = json.loads(ledger_path.read_text())
    row = ledger["operations"][operation.operation_id]
    row.update(
        status="running", attempts=1,
        lease={"worker_id": "dead", "pid": 99999999, "expires_at": time.time() - 1},
    )
    ledger_path.write_text(json.dumps(ledger))

    recovered = C4RenderScheduler(root, start_worker=False)
    try:
        assert recovered.get(operation.operation_id).status == "pending"
        assert recovered.get(operation.operation_id).recovery_attempts == 1
    finally:
        recovered.close()

    ledger = json.loads(ledger_path.read_text())
    row = ledger["operations"][operation.operation_id]
    row.update(
        status="running", attempts=2,
        lease={"worker_id": "dead-again", "pid": 99999999, "expires_at": time.time() - 1},
    )
    ledger_path.write_text(json.dumps(ledger))
    exhausted = C4RenderScheduler(root, start_worker=False)
    try:
        result = exhausted.get(operation.operation_id)
        assert result.status == "failed"
        assert result.failure and "automatic recovery attempt" in result.failure.message
    finally:
        exhausted.close()


def test_live_worker_recovers_expired_lease_and_fences_late_finish(tmp_path: Path) -> None:
    """An existing scheduler can reclaim an expired lease and fence any late finish."""

    root = _git_root(tmp_path)
    renderer = _RecordingRenderer(tmp_path / "cache")
    old = C4RenderScheduler(root, renderer=renderer, start_worker=False)
    existing = C4RenderScheduler(root, renderer=renderer, start_worker=False)
    operation = old.admit(
        _closure(tmp_path, "race"), owner="feature", snapshot_id="race"
    )
    claimed = old._claim()
    assert claimed is not None

    ledger_path = root / ".cascade" / "c4-render-operations.json"
    ledger = json.loads(ledger_path.read_text())
    row = ledger["operations"][operation.operation_id]
    row["lease"] = {
        "worker_id": "crashed-worker",
        "pid": 99999999,
        "expires_at": time.time() - 1,
    }
    assert existing._claim() is None  # The live attempt still owns the slot.
    ledger_path.write_text(json.dumps(ledger))

    try:
        recovered = existing._claim()
        assert recovered is not None
        assert recovered["attempts"] == 2

        old._finish(
            operation.operation_id,
            C4RenderArtifact(
                status="render_error",
                closure_digest=claimed["closure"]["digest"],
                failure=C4RenderFailure(
                    "internal_error", "scheduler", "late crashed-attempt result"
                ),
            ),
        )
        assert existing.get(operation.operation_id).status == "running"

        existing._finish(
            operation.operation_id,
            C4RenderArtifact(
                status="ready",
                closure_digest=recovered["closure"]["digest"],
                cache_key="recovered-cache",
                semantic_workspace_sha256="a" * 64,
                view_keys=("context",),
                revision="1" * 40,
            ),
        )
        final = existing.get(operation.operation_id)
        assert final.status == "ready"
        assert final.attempts == 2
        assert final.recovery_attempts == 1
        assert final.failure is None
    finally:
        old.close()
        existing.close()


def _git_root(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
    return root


def _closure(tmp_path: Path, name: str) -> C4SourceClosure:
    root = tmp_path / f"input-{name}"
    root.mkdir()
    (root / "workspace.contract.json").write_text(
        json.dumps({
            "version": 1,
            "workspace": {"source": "workspace.dsl", "owner": "feature"},
            "fragments": [],
            "elements": [],
            "relationships": [],
            "views": [],
            "renames": [],
        }) + "\n"
    )
    (root / "workspace.dsl").write_text(
        f"workspace \"{name}\" {{}}\n!impliedRelationships false\n"
    )
    revision = "1" * 40
    files = tuple(
        C4SourceFile(
            path=path.relative_to(root), repository_path=path.relative_to(root),
            owner="feature", revision=revision,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.iterdir())
    )
    closure = C4SourceClosure(
        target_repository_key="project", destination_repository_key="project",
        destination_repository_role="target", code_directory=Path("."),
        design_owner_directory=Path("."), revision=revision,
        architecture_root=Path("architecture/project"), source=Path("workspace.dsl"),
        files=files, digest="", input_directory=root,
        contract=validate_c4_workspace(root),
    )
    return replace(closure, digest=closure.computed_digest())


def _persist_schema3_render(
    scheduler: C4RenderScheduler,
    operation_id: str,
    closure: C4SourceClosure,
    directory: Path,
) -> tuple[str, str]:
    """Replace a fixture render with one complete historical schema-3 artifact."""

    import cascade.workspace.c4_scheduler as module

    ledger = scheduler._read()
    row = ledger["operations"].pop(operation_id)
    inputs = row.pop("identity_inputs")
    inputs.update(
        artifact_version=3,
        adapter_sha256="04a32a0141a2578724d6826b74d2192ba9bb94f971b00600350d1225d5ac3a2b",
    )
    identity = module._identity_digest(inputs)
    legacy_operation_id = "c4-render-" + identity
    row.update(operation_id=legacy_operation_id, render_identity=identity)

    output = directory / "output"
    (output / "json").mkdir(parents=True)
    (output / "static").mkdir()
    (output / "svg").mkdir()
    workspace = {
        "model": {},
        "views": {"systemLandscapeViews": [{"key": "context"}]},
    }
    workspace_json = json.dumps(workspace, separators=(",", ":"))
    (output / "json" / "workspace.json").write_text(workspace_json)
    (output / "embedded-workspace.json").write_text(workspace_json)
    encoded_workspace = base64.b64encode(workspace_json.encode()).decode()
    (output / "static" / "workspace.js").write_text(
        f"const jsonAsString = '{encoded_workspace}';"
    )
    (output / "static" / "index.html").write_text("<!doctype html>")
    (output / "svg" / "context.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"></svg>'
    )
    source_diff_reference = c4_render._source_diff_reference(closure)
    (output / "hit-targets.json").write_text(json.dumps({
        "version": 1,
        "interactive": True,
        "source_diff_reference": source_diff_reference,
        "views": [{"view_key": "context", "svg": "svg/context.svg", "targets": []}],
    }))
    artifact_cache_key = c4_render._identity_digest(
        c4_render._artifact_cache_identity(inputs)
    )
    manifest = {
        "version": 3, "status": "ready", "cache_key": artifact_cache_key,
        "closure_digest": closure.digest,
        "image": f"structurizr/structurizr@{inputs['image_digest']}",
        "image_digest": inputs["image_digest"], "settings": inputs["settings"],
        "revision": closure.revision, "source": closure.source.as_posix(),
        "source_provenance": c4_render._source_provenance(closure),
        "source_files": [
            {"path": item.path.as_posix(), "owner": item.owner,
             "revision": item.revision, "sha256": item.sha256}
            for item in closure.files
        ],
        "view_keys": ["context"], "binding_manifest": "hit-targets.json",
        "interactive": True, "source_diff_reference": source_diff_reference,
        "svg_files": ["svg/context.svg"],
        "artifact_sha256": c4_render._directory_hashes(output),
    }
    manifest_path = directory / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    row["artifact"].update(
        image_digest=inputs["image_digest"],
        artifact_directory=str(directory),
        cache_key=artifact_cache_key,
    )
    ledger["operations"][legacy_operation_id] = row
    scheduler._write(ledger)
    return legacy_operation_id, inputs["image_digest"]


def test_completed_render_keeps_pinned_identity_after_adapter_upgrade(tmp_path: Path, monkeypatch) -> None:
    import cascade.workspace.c4_scheduler as module
    root = _git_root(tmp_path)
    renderer = _RecordingRenderer(tmp_path / "cache")
    scheduler = C4RenderScheduler(root, renderer=renderer)
    try:
        closure = _closure(tmp_path, "pinned")
        op = scheduler.admit(closure, owner="feature", snapshot_id="snapshot")
        assert op.wait(2).status == "ready"
        replacement = tmp_path / "new-adapter.java"
        replacement.write_text("different adapter bytes")
        monkeypatch.setattr(module, "_BINDING_ADAPTER", replacement)
        monkeypatch.setattr(module, "_ARTIFACT_VERSION", 99)
        artifact = scheduler.get_semantic_artifact(op.operation_id, artifact_ref="snapshot")
        assert artifact.render.closure_digest == closure.digest
        assert renderer.calls == 1
        ledger = scheduler._read()
        ledger["operations"][op.operation_id]["identity_inputs"]["adapter_sha256"] = "f" * 64
        scheduler._write(ledger)
        with pytest.raises(C4RenderAdmissionError, match="identity") as raised:
            scheduler.get_semantic_artifact(op.operation_id, artifact_ref="snapshot")
        assert raised.value.code == "invalid_artifact"
    finally:
        scheduler.close()


@pytest.mark.parametrize("terminal_status", ["ready", "empty"])
def test_completed_render_without_artifact_fails_closed_after_restart(
    tmp_path: Path, terminal_status: str
) -> None:
    root = _git_root(tmp_path)
    renderer = _RecordingRenderer(tmp_path / "cache")
    scheduler = C4RenderScheduler(root, renderer=renderer)
    try:
        operation = scheduler.admit(
            _closure(tmp_path, "missing-artifact"),
            owner="feature",
            snapshot_id="snapshot",
        )
        assert operation.wait(2).status == "ready"
        ledger = scheduler._read()
        row = ledger["operations"][operation.operation_id]
        row["status"] = terminal_status
        row["artifact"] = None
        scheduler._write(ledger)
    finally:
        scheduler.close()

    restarted = C4RenderScheduler(root, renderer=renderer, start_worker=False)
    try:
        result = restarted.get(operation.operation_id)
        assert result.status == "failed"
        assert result.failure and result.failure.code == "invalid_artifact"
        assert result.artifact is None
        with pytest.raises(C4RenderAdmissionError) as raised:
            restarted.get_semantic_artifact(
                operation.operation_id, artifact_ref="snapshot"
            )
        assert raised.value.code == "invalid_artifact"
    finally:
        restarted.close()


def test_schema3_render_keeps_pinned_image_across_upgrade_and_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.workspace.c4_scheduler as module

    root = _git_root(tmp_path)
    closure = _closure(tmp_path, "schema3-upgrade")
    scheduler = C4RenderScheduler(
        root, renderer=_RecordingRenderer(tmp_path / "cache")
    )
    try:
        operation = scheduler.admit(
            closure, owner="feature", snapshot_id="snapshot"
        )
        assert operation.wait(2).status == "ready"
        operation_id, pinned_digest = _persist_schema3_render(
            scheduler, operation.operation_id, closure, tmp_path / "schema3-output"
        )
    finally:
        scheduler.close()

    upgraded_digest = "sha256:" + "f" * 64
    monkeypatch.setattr(module, "STRUCTURIZR_IMAGE_DIGEST", upgraded_digest)
    for _ in range(2):
        restarted = C4RenderScheduler(
            root,
            renderer=C4ArtifactRenderer(tmp_path / "cache"),
            start_worker=False,
        )
        try:
            first = restarted.get(operation_id)
            repeated = restarted.get(operation_id)
            assert first.status == repeated.status == "ready"
            assert first.artifact and first.artifact.image_digest == pinned_digest
            assert repeated.artifact and repeated.artifact.cache_hit is True
        finally:
            restarted.close()

    current = C4RenderScheduler(root, start_worker=False)
    try:
        admitted = current.admit(
            closure, owner="feature", snapshot_id="new-image"
        )
        assert admitted.operation_id != operation_id
        row = current._read()["operations"][admitted.operation_id]
        assert row["identity_inputs"]["image_digest"] == upgraded_digest
    finally:
        current.close()


def test_schema3_render_rejects_rehashed_tampered_image_digest(
    tmp_path: Path,
) -> None:
    import cascade.workspace.c4_scheduler as module

    root = _git_root(tmp_path)
    closure = _closure(tmp_path, "schema3-tamper")
    scheduler = C4RenderScheduler(
        root, renderer=_RecordingRenderer(tmp_path / "cache")
    )
    try:
        operation = scheduler.admit(
            closure, owner="feature", snapshot_id="snapshot"
        )
        assert operation.wait(2).status == "ready"
        operation_id, _ = _persist_schema3_render(
            scheduler, operation.operation_id, closure, tmp_path / "schema3-output"
        )
        ledger = scheduler._read()
        row = ledger["operations"].pop(operation_id)
        tampered_digest = "sha256:" + "e" * 64
        row["artifact"]["image_digest"] = tampered_digest
        tampered_inputs = {
            "closure_digest": closure.digest,
            "image_digest": tampered_digest,
            "artifact_version": 3,
            "adapter_format": 1,
            "adapter_sha256": "04a32a0141a2578724d6826b74d2192ba9bb94f971b00600350d1225d5ac3a2b",
            "settings": row["settings"],
        }
        tampered_identity = module._identity_digest(tampered_inputs)
        tampered_operation_id = "c4-render-" + tampered_identity
        row.update(
            operation_id=tampered_operation_id,
            render_identity=tampered_identity,
        )
        ledger["operations"][tampered_operation_id] = row
        scheduler._write(ledger)
    finally:
        scheduler.close()

    restarted = C4RenderScheduler(
        root, renderer=C4ArtifactRenderer(tmp_path / "cache"), start_worker=False
    )
    try:
        result = restarted.get(tampered_operation_id)
        assert result.status == "failed"
        assert result.failure and result.failure.code == "invalid_artifact"
        assert "provenance" in result.failure.message
        assert result.artifact is None
    finally:
        restarted.close()


@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_legacy_completed_render_refuses_invalid_output_after_restart(
    tmp_path: Path, damage: str
) -> None:
    root = _git_root(tmp_path)
    scheduler = C4RenderScheduler(root, renderer=_RecordingRenderer(tmp_path / "cache"))
    try:
        closure = _closure(tmp_path, "legacy")
        op = scheduler.admit(closure, owner="feature", snapshot_id="snapshot")
        assert op.wait(2).status == "ready"
        directory = tmp_path / "legacy-output"
        operation_id, _ = _persist_schema3_render(
            scheduler, op.operation_id, closure, directory
        )
        output = directory / "output"
        if damage == "missing":
            (output / "hit-targets.json").unlink()
        else:
            (output / "json" / "workspace.json").write_text("not JSON")
    finally:
        scheduler.close()

    restarted = C4RenderScheduler(
        root, renderer=C4ArtifactRenderer(tmp_path / "cache"), start_worker=False
    )
    try:
        result = restarted.get(operation_id)
        assert result.status == "failed"
        assert result.failure and result.failure.code == "invalid_artifact"
        assert result.artifact is None
        with pytest.raises(C4RenderAdmissionError) as raised:
            restarted.get_semantic_artifact(operation_id, artifact_ref="snapshot")
        assert raised.value.code == "invalid_artifact"
    finally:
        restarted.close()


def test_ready_reads_join_verification_and_recheck_changed_bytes(
    tmp_path: Path,
) -> None:
    root = _git_root(tmp_path)
    closure = _closure(tmp_path, "verified-read")
    fixture = C4RenderScheduler(
        root, renderer=_RecordingRenderer(tmp_path / "fixture-cache")
    )
    try:
        operation = fixture.admit(
            closure, owner="feature", snapshot_id="snapshot"
        )
        assert operation.wait(2).status == "ready"
        operation_id, _ = _persist_schema3_render(
            fixture,
            operation.operation_id,
            closure,
            tmp_path / "verified-output",
        )
    finally:
        fixture.close()

    renderer = _CountingArtifactRenderer(tmp_path / "cache", delay=0.05)
    scheduler = C4RenderScheduler(root, renderer=renderer, start_worker=False)
    barrier = threading.Barrier(5)
    results: list[C4RenderArtifact | None] = []

    def read_ready() -> None:
        barrier.wait()
        results.append(scheduler.get(operation_id).artifact)

    readers = [threading.Thread(target=read_ready) for _ in range(5)]
    for reader in readers:
        reader.start()
    for reader in readers:
        reader.join()
    try:
        assert all(result and result.status == "ready" for result in results)
        assert renderer.verifications == 1
        assert scheduler.get(operation_id).status == "ready"
        assert renderer.verifications == 1
        semantic_artifact = scheduler.get_semantic_artifact(
            operation_id, artifact_ref="snapshot"
        )
        assert semantic_artifact.render.status == "ready"
        assert renderer.verifications == 1

        semantic = tmp_path / "verified-output/output/json/workspace.json"
        semantic.write_text("not JSON", encoding="utf-8")
        corrupt = scheduler.get(operation_id)
        assert corrupt.status == "failed"
        assert corrupt.failure and corrupt.failure.code == "invalid_artifact"
        assert renderer.verifications == 2
        assert scheduler.get(operation_id).status == "failed"
        assert renderer.verifications == 2
    finally:
        scheduler.close()

    restarted_renderer = _CountingArtifactRenderer(tmp_path / "restart-cache")
    restarted = C4RenderScheduler(
        root, renderer=restarted_renderer, start_worker=False
    )
    try:
        assert restarted.get(operation_id).status == "failed"
        assert restarted_renderer.verifications == 1
    finally:
        restarted.close()


def test_ready_read_refuses_changed_pinned_source(tmp_path: Path) -> None:
    root = _git_root(tmp_path)
    closure = _closure(tmp_path, "source-change")
    fixture = C4RenderScheduler(
        root, renderer=_RecordingRenderer(tmp_path / "fixture-cache")
    )
    try:
        operation = fixture.admit(
            closure, owner="feature", snapshot_id="snapshot"
        )
        assert operation.wait(2).status == "ready"
        operation_id, _ = _persist_schema3_render(
            fixture, operation.operation_id, closure, tmp_path / "source-output"
        )
    finally:
        fixture.close()

    renderer = _CountingArtifactRenderer(tmp_path / "cache")
    scheduler = C4RenderScheduler(root, renderer=renderer, start_worker=False)
    try:
        assert scheduler.get(operation_id).status == "ready"
        row = scheduler._read()["operations"][operation_id]
        source = scheduler._source_path(row) / "workspace.dsl"
        source.chmod(0o644)
        source.write_text(source.read_text() + "\n", encoding="utf-8")
        changed = scheduler.get(operation_id)
        assert changed.status == "failed"
        assert changed.failure and "source bytes changed" in changed.failure.message
        assert renderer.verifications == 1
    finally:
        scheduler.close()


def test_pending_render_does_not_publish_new_adapter_under_old_identity(tmp_path: Path, monkeypatch) -> None:
    import cascade.workspace.c4_scheduler as module
    root = _git_root(tmp_path)
    queued = C4RenderScheduler(root, start_worker=False)
    closure = _closure(tmp_path, "queued")
    operation = queued.admit(closure, owner="branch", snapshot_id="old")
    queued.close()
    replacement = tmp_path / "new-adapter.java"
    replacement.write_text("new renderer")
    monkeypatch.setattr(module, "_BINDING_ADAPTER", replacement)
    renderer = _RecordingRenderer(tmp_path / "cache")
    current = C4RenderScheduler(root, renderer=renderer)
    try:
        result = operation.wait(2)
        assert result.status == "failed"
        assert "refresh the architecture snapshot" in result.failure.message
        assert renderer.calls == 0
        refreshed = current.admit(closure, owner="branch", snapshot_id="new")
        assert refreshed.operation_id != operation.operation_id
        assert refreshed.wait(2).status == "ready"
    finally:
        current.close()
