"""Real descriptor and process checks for full-pair launcher handoff."""

from __future__ import annotations

import os
import hashlib
import json
import multiprocessing
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import cast

import pytest

from cascade.workspace.full_pair_activation import _start_retained_observer, activate_full_pair
from cascade.workspace.launcher import _spawn_worker, _wait_readiness, bind_listen_socket
from cascade.workspace.launcher_protocol import (
    ProtocolPrerequisite,
    ProtocolOffer,
    ReadinessEnvelope,
    build_protocol_offer,
    make_admission_ack,
)
from cascade.workspace.lock import SupervisorLock
from cascade.workspace.runtime_identity import RuntimeAuthority
from cascade.workspace.supervisor_transition import read_supervisor_transition
from cascade.workspace.upgrade_candidate import PreparedCandidate
from cascade.workspace.upgrade_candidate import prepare_candidate
from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    prepare_drain_test_repo,
)
from tests.workspace.test_runtime_identity import _bootstrap, _prepared_sources


def _candidate(root: Path, port: int) -> PreparedCandidate:
    return cast(PreparedCandidate, {
        "version": 1,
        "request_id": "full-pair-1",
        "kind": "source",
        "workspace_root": str(root.resolve()),
        "target_root": str(root.resolve()),
        "tracking_root": str(root.resolve()),
        "host": "127.0.0.1",
        "port": port,
        "configuration_digest": "c" * 64,
        "executable": str(Path(sys.executable).resolve()),
        "executable_sha256": "e" * 64,
        "source_revision": "1" * 40,
        "source_digest": "s" * 64,
        "environment_root": None,
        "environment_digest": None,
        "artifact_digest": None,
        "import_closure_digest": None,
        "authority_reference": "authority-1",
        "activation_target": None,
        "candidate_offer": {"version": 1},
        "candidate_digest": "d" * 64,
        "preflight": {"source_root": str(Path(__file__).resolve().parents[2])},
        "compatibility": {"decision": "full_launcher_required"},
        "prepared_at": "2026-11-29T00:00:00+00:00",
        "deployment_verified": False,
    })


def test_exec_failure_is_charged_and_keeps_same_lock_and_listener_for_explicit_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = bind_listen_socket(host="127.0.0.1", port=0)
    port = listener.getsockname()[1]
    lock = SupervisorLock(tmp_path)
    lock.acquire(blocking=False)
    old = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    candidate = _candidate(tmp_path, port)
    observer_source = Path(__file__).resolve().parents[2] / "cascade/workspace/upgrade_observer.py"
    observer_sha256 = hashlib.sha256(observer_source.read_bytes()).hexdigest()
    offer = cast(ProtocolOffer, {"version": 1})
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation.recheck_prepared_candidate", lambda _row: None
    )
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation._validate_candidate_runtime_authority",
        lambda _candidate, _authority, _authority_key: None,
    )
    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.recheck_prepared_candidate", lambda _row: None
    )
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation.assess_protocol_compatibility",
        lambda _launcher, _candidate: {
            "version": 1,
            "decision": "full_launcher_required",
            "prerequisite_code": None,
            "message": "full pair",
            "launcher_generation": "old",
            "candidate_generation": "new",
            "deployment_verified": False,
            "work_admitted": False,
        },
    )
    captured: dict[str, object] = {}

    def fail_exec(path: str, argv: list[str], env: dict[str, str]):
        captured.update(path=path, argv=argv, env=env)
        raise OSError("synthetic exec failure")

    try:
        with pytest.raises(ProtocolPrerequisite) as refused:
            activate_full_pair(
                workspace_root=tmp_path,
                listen_fd=listener.fileno(),
                lock=lock,
                old_worker=old,
                old_process_group=old.pid,
                launcher_offer=offer,
                prepared_candidate=candidate,
                authority="authority-1",
                runtime_authority=cast(RuntimeAuthority, {"manifest_id": "authority-1"}),
                runtime_authority_key=tmp_path / "authority.key",
                retained_observer_source=observer_source,
                retained_observer_sha256=observer_sha256,
                execve=fail_exec,
            )
        assert refused.value.code == "exec_failed"
        assert old.wait(timeout=10) == -15
        assert lock.held
        assert listener.getsockname()[1] == port
        assert "--cascade-exec-challenge=" in " ".join(captured["argv"])  # type: ignore[arg-type]
        record = read_supervisor_transition(tmp_path)
        assert record is not None
        assert record["stage"] == "activating"
        assert record["activation_starts"] == 1
        assert [row["stage"] for row in record["receipts"]] == [
            "prepared", "draining", "drained", "activating", "activating",
        ]

        contender = SupervisorLock(tmp_path)
        with pytest.raises(Exception, match="supervisor already running"):
            contender.acquire(blocking=False)
    finally:
        if old.poll() is None:
            old.terminate()
            old.wait(timeout=10)
        listener.close()
        lock.release()


def test_supervisor_lock_adopts_exact_open_description_without_relocking(tmp_path: Path) -> None:
    original = SupervisorLock(tmp_path)
    original.acquire(blocking=False)
    descriptor = os.fstat(original.fileno())
    inherited = os.dup(original.fileno())
    adopted = SupervisorLock.adopt_inherited(
        tmp_path,
        inherited,
        expected_device=descriptor.st_dev,
        expected_inode=descriptor.st_ino,
    )
    try:
        assert adopted.held
        assert os.get_inheritable(adopted.fileno()) is False
        contender = SupervisorLock(tmp_path)
        with pytest.raises(Exception, match="supervisor already running"):
            contender.acquire(blocking=False)
    finally:
        adopted.release()
        original.release()


def test_retained_observer_digest_is_rechecked_before_replay() -> None:
    fd, pid, path, digest = _start_retained_observer()
    try:
        os.close(fd)
        os.kill(pid, signal.SIGTERM)
        Path(path).write_text("raise SystemExit(0)\n", encoding="utf-8")
        with pytest.raises(ProtocolPrerequisite) as refused:
            _start_retained_observer(
                source_path=Path(path), trusted_source_sha256=digest
            )
        assert refused.value.code == "observer_unavailable"
    finally:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        Path(path).unlink(missing_ok=True)


@pytest.mark.parametrize("mutation", ["changed", "unavailable"])
def test_boot_pinned_observer_refuses_before_real_worker_drain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    listener = bind_listen_socket(host="127.0.0.1", port=0)
    lock = SupervisorLock(tmp_path)
    lock.acquire(blocking=False)
    old = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    observer_source = tmp_path / "retained-observer.py"
    observer_source.write_text("raise SystemExit(0)\n", encoding="utf-8")
    observer_sha256 = hashlib.sha256(observer_source.read_bytes()).hexdigest()
    if mutation == "changed":
        observer_source.write_text("raise SystemExit(1)\n", encoding="utf-8")
    else:
        observer_source.unlink()
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation.recheck_prepared_candidate", lambda _row: None
    )
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation._validate_candidate_runtime_authority",
        lambda _candidate, _authority, _authority_key: None,
    )
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation.assess_protocol_compatibility",
        lambda _launcher, _candidate: {
            "decision": "full_launcher_required",
            "prerequisite_code": None,
            "message": "full pair",
        },
    )
    try:
        with pytest.raises(ProtocolPrerequisite) as refused:
            activate_full_pair(
                workspace_root=tmp_path,
                listen_fd=listener.fileno(),
                lock=lock,
                old_worker=old,
                old_process_group=old.pid,
                launcher_offer=cast(ProtocolOffer, {"version": 1}),
                prepared_candidate=_candidate(tmp_path, listener.getsockname()[1]),
                authority="authority-1",
                runtime_authority=cast(RuntimeAuthority, {"manifest_id": "authority-1"}),
                runtime_authority_key=tmp_path / "authority.key",
                retained_observer_source=observer_source,
                retained_observer_sha256=observer_sha256,
            )
        assert refused.value.code == "observer_unavailable"
        assert old.poll() is None
        assert read_supervisor_transition(tmp_path) is None
        assert lock.held
    finally:
        old.terminate()
        old.wait(timeout=10)
        listener.close()
        lock.release()


def _full_pair_child(
    product: str,
    port: int,
    candidate: PreparedCandidate,
    authority: RuntimeAuthority,
    authority_key: str,
) -> None:
    root = Path(product)
    listener = bind_listen_socket(host="127.0.0.1", port=port)
    lock = SupervisorLock(root)
    lock.acquire(blocking=False)
    actual_offer = build_protocol_offer()
    old_offer = cast(ProtocolOffer, {**actual_offer, "protocol_generation": "old-generation"})
    old, control_fd, process_group = _spawn_worker(
        workspace_root=root,
        listen_fd=listener.fileno(),
        lock_fd=lock.fileno(),
        lock_token=str(lock.path.resolve()),
        runtime_authority=authority,
        launcher_offer=actual_offer,
        executable=sys.executable,
        import_root=str(Path(authority["installed_source_root"]).parent),
    )
    readiness = _wait_readiness(control_fd, proc=old, stop_requested=lambda: False)
    assert isinstance(readiness, ReadinessEnvelope)
    assert readiness.admission_request is not None
    os.write(
        control_fd,
        make_admission_ack(
            readiness.admission_request,
            launcher_generation=actual_offer["source_generation"],
            verdict="admitted",
            prerequisite_code=None,
            expires_at=(datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat(),
            deployment_verified=True,
        ),
    )
    observer_source = Path(__file__).resolve().parents[2] / "cascade/workspace/upgrade_observer.py"
    activate_full_pair(
        workspace_root=root,
        listen_fd=listener.fileno(),
        lock=lock,
        old_worker=old,
        old_process_group=process_group,
        launcher_offer=old_offer,
        prepared_candidate=candidate,
        authority=authority,
        runtime_authority=authority,
        runtime_authority_key=Path(authority_key),
        old_control_fd=control_fd,
        retained_observer_source=observer_source,
        retained_observer_sha256=hashlib.sha256(observer_source.read_bytes()).hexdigest(),
    )


def test_real_full_pair_exec_adopts_same_listener_and_admits_verified_worker(
    tmp_path: Path,
) -> None:
    reviewed, _, integrated, _, key, receipt = _prepared_sources(tmp_path)
    manifest = tmp_path / "runtime-authority.json"
    bootstrap = _bootstrap(reviewed, integrated, key, receipt, manifest)
    assert bootstrap.returncode == 0, bootstrap.stderr
    authority = cast(RuntimeAuthority, json.loads(manifest.read_text(encoding="utf-8")))

    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = int(reservation.getsockname()[1])
    config = product / "cascade.toml"
    recipe = tmp_path / "full-pair-candidate.json"
    recipe.write_text(
        json.dumps({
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
        }, sort_keys=True),
        encoding="utf-8",
    )
    candidate = prepare_candidate(product, request_id="full-pair-real", recipe_path=recipe)
    assert candidate["compatibility"]["decision"] == "full_launcher_required"

    context = multiprocessing.get_context("fork")
    launcher = context.Process(
        target=_full_pair_child,
        args=(str(product), port, candidate, authority, str(key)),
    )
    launcher.start()
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 90
        record = None
        while time.monotonic() < deadline:
            if launcher.exitcode is not None:
                raise AssertionError(f"successor launcher exited {launcher.exitcode}")
            try:
                record = read_supervisor_transition(product)
            except Exception:
                record = None
            if record is not None and record["stage"] == "admission_acknowledged":
                break
            time.sleep(0.1)
        assert record is not None and record["stage"] == "admission_acknowledged"
        assert record["activation_starts"] == 1
        status, health = get_supervisor_health(base)
        assert status == 200 and health is not None
        assert health["admission"]["work_admitted"] is True
        assert record["writer_fence"]["pid"] == launcher.pid
        assert record["writer_fence"]["generation"] == 1

        contender = SupervisorLock(product)
        with pytest.raises(Exception, match="supervisor already running"):
            contender.acquire(blocking=False)
    finally:
        if launcher.is_alive():
            os.kill(launcher.pid, signal.SIGTERM)
        launcher.join(timeout=30)
        if launcher.is_alive():
            os.kill(launcher.pid, signal.SIGKILL)
            launcher.join(timeout=10)
