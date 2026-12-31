"""Real-process worker-only activation on retained supervisor descriptors."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import signal
import selectors
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cascade.watchdog.capabilities import default_capability_registry
from cascade.watchdog.config import worker_drain_seconds
from cascade.workspace.launcher import _spawn_worker, _wait_readiness, bind_listen_socket
from cascade.workspace.launcher_protocol import (
    ProtocolPrerequisite,
    ReadinessEnvelope,
    build_protocol_offer,
    candidate_identity_digest,
    make_admission_ack,
)
from cascade.workspace.lock import SupervisorLock
from cascade.workspace.supervisor_status import utc_now_iso, write_supervisor_status
from cascade.workspace.supervisor_transition import read_supervisor_transition
from cascade.workspace.upgrade_candidate import prepare_candidate
from cascade.workspace.upgrade_observer import observe_worker_activation
from cascade.workspace.worker_activation import _drain_worker, activate_worker_only
from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    prepare_drain_test_repo,
    wait_for_http,
)
from tests.workspace.test_runtime_identity import _bootstrap, _prepared_sources


def _package_candidate(
    tmp_path: Path,
    *,
    product: Path,
    reviewed: Path,
    reviewed_revision: str,
    integrated: Path,
    integrated_revision: str,
    key: Path,
    deployment_receipt: Path,
    port: int,
) -> tuple[dict[str, object], dict[str, object]]:
    """Prepare externally installed bytes plus both signed authority layers."""

    environment = tmp_path / "package-environment"
    environment.mkdir()
    shutil.copytree(reviewed / "cascade", environment / "cascade")
    artifact = tmp_path / "candidate.whl"
    artifact.write_bytes(b"externally prepared activation artifact")
    manifest, recipe = _test_package_recipe(
        tmp_path, product=product, reviewed=reviewed, integrated=integrated,
        reviewed_revision=reviewed_revision, integrated_revision=integrated_revision,
        key=key, deployment_receipt=deployment_receipt, port=port,
        environment=environment, executable=Path(sys.executable), artifact=artifact,
        dependencies={},
    )
    candidate = prepare_candidate(product, request_id="package-worker-reload-1", recipe_path=recipe)
    assert candidate["kind"] == "package"
    return candidate, json.loads(manifest.read_text())


def _test_package_recipe(
    tmp_path: Path, *, product: Path, reviewed: Path, integrated: Path,
    reviewed_revision: str, integrated_revision: str, key: Path, deployment_receipt: Path,
    port: int, environment: Path, executable: Path, artifact: Path, dependencies: dict[str, str],
) -> tuple[Path, Path]:
    """Sign a fixture receipt for the exact bytes measured in the test environment."""
    manifest = tmp_path / "package-runtime-authority.json"
    bootstrap = subprocess.run(
        [
            str(executable),
            "-m",
            "cascade.cli",
            "runtime-bootstrap",
            "--reviewed-source",
            str(reviewed),
            "--integrated-source",
            str(integrated),
            "--deployment-receipt",
            str(deployment_receipt),
            "--authority-key",
            str(key),
            "--output",
            str(manifest),
        ],
        cwd=environment,
        env={**os.environ, "PYTHONPATH": str(environment)},
        capture_output=True,
        text=True,
    )
    assert bootstrap.returncode == 0, bootstrap.stderr
    runtime_authority = json.loads(manifest.read_text(encoding="utf-8"))
    assert runtime_authority["installed_source_root"] == str((environment / "cascade").resolve())

    files = {
        path.relative_to(environment).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((environment / "cascade").rglob("*.py"))
    }
    closure = hashlib.sha256(
        json.dumps(
            {
                "entry_point": "cascade.workspace.worker",
                "files": files,
                "dependencies": dependencies,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    unsigned: dict[str, object] = {
        "version": 3,
        "kind": "package",
        "environment_root": str(environment.resolve()),
        "interpreter": str(executable.resolve()),
        "entry_point": "cascade.workspace.worker",
        "installed_files": files,
        "dependencies": dependencies,
        "artifact_path": str(artifact.resolve()),
        "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "import_closure_sha256": closure,
        "accepted_review_url": "https://forge.example/reviews/package-activation",
        "reviewed_repository": str(reviewed.resolve()),
        "reviewed_revision": reviewed_revision,
        "integrated_repository": str(integrated.resolve()),
        "integrated_revision": integrated_revision,
        "activation_target": "local-worker",
        "recovery_target": "local-worker-rollback",
    }
    encoded = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode()
    receipt_id = hashlib.sha256(encoded).hexdigest()
    signed = {**unsigned, "receipt_id": receipt_id}
    signed["signature"] = hmac.new(
        key.read_bytes(),
        json.dumps(signed, sort_keys=True, separators=(",", ":")).encode(),
        hashlib.sha256,
    ).hexdigest()
    receipt = tmp_path / "package-receipt.json"
    receipt.write_text(json.dumps(signed), encoding="utf-8")
    recipe = tmp_path / "package-candidate.json"
    recipe.write_text(
        json.dumps(
            {
                "version": 1,
                "kind": "package",
                "executable": str(executable.resolve()),
                "entry_points": ["cascade.workspace.worker"],
                "dependencies": dependencies,
                "host": "127.0.0.1",
                "port": port,
                "configuration_digest": hashlib.sha256(
                    (product / "cascade.toml").read_bytes()
                ).hexdigest(),
                "environment_root": str(environment.resolve()),
                "receipt": str(receipt.resolve()),
                "authority_key": str(key.resolve()),
                "activation_target": "local-worker",
                "recovery_target": "local-worker-rollback",
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    return manifest, recipe


def test_configured_worker_drain_is_capped_at_five_minutes(tmp_path: Path) -> None:
    (tmp_path / "cascade.toml").write_text("[worker]\ndrain_seconds = 900\n", encoding="utf-8")
    assert worker_drain_seconds(tmp_path) == 300.0


def test_real_uncooperative_process_group_is_escalated_and_reaped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
            "print('ready', flush=True); time.sleep(30)",
        ],
        start_new_session=True,
        stdout=subprocess.PIPE,
    )
    monkeypatch.setattr("cascade.workspace.worker_activation._DRAIN_WINDOW_SECONDS", 0.1)
    monkeypatch.setattr("cascade.workspace.worker_activation._CANCELLATION_GRACE_SECONDS", 0.1)
    monkeypatch.setattr(
        "cascade.workspace.worker_activation._PROCESS_GROUP_ESCALATION_SECONDS", 0.1
    )
    try:
        assert process.stdout is not None
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            assert selector.select(timeout=10)
        assert process.stdout.readline() == b"ready\n"
        _drain_worker(process, process.pid)
        assert process.returncode == -signal.SIGKILL
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)


@pytest.mark.parametrize(
    ("candidate_kind", "admission_proof_defect"),
    [
        ("source", None),
        ("source", "default_observer"),
        ("source", "stale_nonce"),
        ("source", "missing_nonce"),
        ("source", "changed_generation"),
        ("package", None),
    ],
)
def test_real_worker_only_activation_requires_fresh_proof_on_retained_listener(
    tmp_path: Path, candidate_kind: str, admission_proof_defect: str | None,
) -> None:
    reviewed, reviewed_revision, integrated, integrated_revision, key, receipt = _prepared_sources(tmp_path)
    manifest = tmp_path / "runtime-authority.json"
    bootstrap = _bootstrap(reviewed, integrated, key, receipt, manifest)
    assert bootstrap.returncode == 0, bootstrap.stderr
    authority = json.loads(manifest.read_text(encoding="utf-8"))

    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    listener = bind_listen_socket(host="127.0.0.1", port=0)
    port = listener.getsockname()[1]
    offer = build_protocol_offer()
    lock = SupervisorLock(product)
    lock.acquire(blocking=False)
    old = new = None
    old_control = -1
    observer_requests: list[dict[str, object]] = []

    def observer(request: dict[str, object]) -> dict[str, object]:
        observer_requests.append(request)
        verdict = observe_worker_activation(request)
        if len(observer_requests) == 2:
            if admission_proof_defect == "stale_nonce":
                verdict["observer_nonce"] = str(observer_requests[0]["observer_nonce"])
            elif admission_proof_defect == "missing_nonce":
                verdict.pop("observer_nonce")
            elif admission_proof_defect == "changed_generation":
                verdict["worker_generation"] = "changed-worker-generation"
        return verdict

    try:
        write_supervisor_status(
            product,
            {
                "state": "serving",
                "worker_pid": None,
                "restart_count": 0,
                "last_error": None,
                "next_action": None,
                "trunk_lock_warning": None,
                "since": utc_now_iso(),
                "updated_at": utc_now_iso(),
                "protocol_offer": offer,
            },
        )
        old, old_control, old_pgid = _spawn_worker(
            workspace_root=product,
            listen_fd=listener.fileno(),
            lock_fd=lock.fileno(),
            lock_token=str(lock.path.resolve()),
            runtime_authority=authority,
            launcher_offer=offer,
            executable=sys.executable,
            import_root=str(reviewed),
        )
        old_ready = _wait_readiness(old_control, proc=old, stop_requested=lambda: False)
        assert isinstance(old_ready, ReadinessEnvelope)
        assert old_ready.admission_request is not None
        os.write(
            old_control,
            make_admission_ack(
                old_ready.admission_request,
                launcher_generation=offer["source_generation"],
                verdict="admitted",
                prerequisite_code=None,
                expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
                deployment_verified=True,
            ),
        )
        base = f"http://127.0.0.1:{port}"
        wait_for_http(f"{base}/api/health")
        old_pid = old.pid

        if candidate_kind == "package":
            candidate, candidate_authority = _package_candidate(
                tmp_path,
                product=product,
                reviewed=reviewed,
                reviewed_revision=reviewed_revision,
                integrated=integrated,
                integrated_revision=integrated_revision,
                key=key,
                deployment_receipt=receipt,
                port=port,
            )
        else:
            config = product / "cascade.toml"
            recipe = tmp_path / "candidate.json"
            recipe.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "kind": "source",
                        "executable": str(Path(sys.executable).resolve()),
                        "entry_points": ["cascade.workspace.worker"],
                        "dependencies": {},
                        "host": "127.0.0.1",
                        "port": port,
                        "configuration_digest": hashlib.sha256(config.read_bytes()).hexdigest(),
                        "source_root": str(reviewed),
                        "authority_reference": authority["manifest_id"],
                    },
                    sort_keys=True,
                ),
                encoding="utf-8",
            )
            candidate = prepare_candidate(
                product, request_id="worker-reload-1", recipe_path=recipe
            )
            candidate_authority = authority
        def activate():
            return activate_worker_only(
                workspace_root=product,
                listen_fd=listener.fileno(),
                lock=lock,
                lock_token=str(lock.path.resolve()),
                old_worker=old,
                old_process_group=old_pgid,
                launcher_offer=offer,
                prepared_candidate=candidate,
                authority=candidate_authority,
                runtime_authority=candidate_authority,
                expected_capability_generation=default_capability_registry().fingerprint(),
                observer=None if admission_proof_defect == "default_observer" else observer,
            )

        if admission_proof_defect not in {None, "default_observer"}:
            with pytest.raises(ProtocolPrerequisite, match="fresh admission observer"):
                activate()
            assert old.poll() == 0
            assert len(observer_requests) == 2
            assert observer_requests[0]["observer_nonce"] != observer_requests[1]["observer_nonce"]
            record = read_supervisor_transition(product)
            assert record is not None
            assert record["stage"] == "verified"
            assert record["activation_starts"] == 1
            return

        result = activate()
        new = result.process
        assert old.poll() == 0
        assert new.pid != old_pid
        assert result.transition["stage"] == "admission_acknowledged"
        if admission_proof_defect == "default_observer":
            assert observer_requests == []
        else:
            assert len(observer_requests) == 2
            assert observer_requests[0]["observer_nonce"] != observer_requests[1]["observer_nonce"]
            for request in observer_requests:
                assert "exec_challenge" not in request
                assert request["launcher_offer_digest"] == candidate_identity_digest(offer)
                assert request["worker_generation"] == candidate_identity_digest(
                    candidate["candidate_offer"]
                )
        record = read_supervisor_transition(product)
        assert record is not None
        assert record["activation_starts"] == 1
        assert [row["stage"] for row in record["receipts"]] == [
            "prepared", "draining", "drained", "activating", "ready",
            "verified", "admission_acknowledged",
        ]
        status, health = get_supervisor_health(base)
        assert status == 200 and health is not None
        assert health["admission"]["work_admitted"] is True

        contender = SupervisorLock(product)
        try:
            try:
                contender.acquire(blocking=False)
            except Exception as exc:
                assert "supervisor already running" in str(exc)
            else:  # pragma: no cover - an ownership regression is the failure
                raise AssertionError("retained supervisor lock became acquirable")
        finally:
            contender.release()
    finally:
        for process in (new, old):
            if process is not None and process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                    process.wait(timeout=15)
                except ProcessLookupError:
                    pass
        if old_control >= 0:
            os.close(old_control)
        if new is not None:
            try:
                os.close(result.control_fd)
            except OSError:
                pass
        listener.close()
        lock.release()
