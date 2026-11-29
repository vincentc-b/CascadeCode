"""Real worker process remains read-only until exact owner acknowledgement."""

from __future__ import annotations

import os
import signal
from datetime import datetime, timedelta, timezone

from cascade.workspace.launcher import _spawn_worker, _wait_readiness, bind_listen_socket
from cascade.workspace.launcher_protocol import (
    ReadinessEnvelope,
    build_protocol_offer,
    make_admission_ack,
)
from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    http_post_json,
    prepare_drain_test_repo,
)


def test_real_worker_refusal_keeps_http_and_background_work_closed(tmp_path) -> None:
    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    listen = bind_listen_socket(host="127.0.0.1", port=0)
    lock_path = tmp_path / "supervisor.lock"
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    offer = build_protocol_offer()
    proc = None
    control_fd = -1
    try:
        proc, control_fd, _pgid = _spawn_worker(
            workspace_root=product,
            listen_fd=listen.fileno(),
            lock_fd=lock_fd,
            lock_token=str(lock_path),
            runtime_authority=None,
            launcher_offer=offer,
        )
        receipt = _wait_readiness(
            control_fd, proc=proc, stop_requested=lambda: False
        )
        assert isinstance(receipt, ReadinessEnvelope)
        assert receipt.admission_request is not None
        base = f"http://127.0.0.1:{listen.getsockname()[1]}"
        status, health = get_supervisor_health(base)
        assert status == 200 and health is not None
        assert health["admission"]["work_admitted"] is False
        post_status, _headers, refusal = http_post_json(
            f"{base}/api/health/audit", expect_error=True
        )
        assert post_status == 503
        assert refusal["prerequisite_code"] == "host_observation_required"

        os.write(
            control_fd,
            make_admission_ack(
                receipt.admission_request,
                launcher_generation=offer["source_generation"],
                verdict="refused",
                prerequisite_code="pair_verification_required",
                expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
                deployment_verified=False,
            ),
        )
        assert proc.wait(timeout=15) == 2
    finally:
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(timeout=10)
        if control_fd >= 0:
            os.close(control_fd)
        os.close(lock_fd)
        listen.close()

