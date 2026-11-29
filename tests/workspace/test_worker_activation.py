"""Real-process worker-only activation on retained supervisor descriptors."""

from __future__ import annotations

import hashlib
import json
import os
import signal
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
from cascade.workspace.worker_activation import activate_worker_only
from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    prepare_drain_test_repo,
    wait_for_http,
)
from tests.workspace.test_runtime_identity import _bootstrap, _prepared_sources


def test_configured_worker_drain_is_capped_at_five_minutes(tmp_path: Path) -> None:
    (tmp_path / "cascade.toml").write_text("[worker]\ndrain_seconds = 900\n", encoding="utf-8")
    assert worker_drain_seconds(tmp_path) == 300.0


@pytest.mark.parametrize(
    "admission_proof_defect",
    [None, "default_observer", "stale_nonce", "missing_nonce", "changed_generation"],
)
def test_real_worker_only_activation_requires_fresh_proof_on_retained_listener(
    tmp_path: Path, admission_proof_defect: str | None,
) -> None:
    reviewed, _, integrated, _, key, receipt = _prepared_sources(tmp_path)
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
        candidate = prepare_candidate(product, request_id="worker-reload-1", recipe_path=recipe)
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
                authority=authority,
                runtime_authority=authority,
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
