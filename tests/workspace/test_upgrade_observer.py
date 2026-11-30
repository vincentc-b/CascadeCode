"""Real-process checks for the retained launcher/worker observer."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from cascade.workspace.upgrade_observer import (
    ObserverError,
    _source_tree_digest,
    observe_worker_activation,
    observe_runtime_pair,
    run_retained_observer,
)


def _start_process(root: Path, challenge: str) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(30)",
            f"--cascade-exec-challenge={challenge}",
        ],
        env={**os.environ, "PYTHONPATH": str(root)},
        text=True,
    )


def _start_id(pid: int) -> str:
    stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    ticks = stat[stat.rfind(")") + 2 :].split()[19]
    boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
    return f"linux:{boot}:{pid}:{ticks}"


def _report(role: str, process: subprocess.Popen[str], root: Path, challenge: str) -> dict[str, object]:
    module = root / "cascade" / "__init__.py"
    return {
        "version": 1,
        "role": role,
        "pid": process.pid,
        "process_start_id": _start_id(process.pid),
        "executable": str(Path(sys.executable).resolve()),
        "import_root": str(root.resolve()),
        "workspace_root": "/workspace",
        "target_root": "/target",
        "tracking_root": "/tracking",
        "exec_challenge": challenge,
        "candidate_digest": "candidate-v2",
        "authority_digest": "signed-authority-v3",
        "recipe_digest": "recipe-v1",
        "protocol_generation": "protocol-v2",
        "capability_generation": "capabilities-v4",
        "loaded_modules": {
            "cascade": {
                "origin": str(module.resolve()),
                "sha256": hashlib.sha256(module.read_bytes()).hexdigest(),
            }
        },
    }


def _request(launcher: subprocess.Popen[str], worker: subprocess.Popen[str], root: Path, challenge: str) -> dict[str, object]:
    launcher_report = _report("launcher", launcher, root, challenge)
    worker_report = _report("worker", worker, root, challenge)
    return {
        "version": 1,
        "nonce": "one-use-observation-1",
        "exec_challenge": challenge,
        "candidate_digest": "candidate-v2",
        "authority_digest": "signed-authority-v3",
        "recipe_digest": "recipe-v1",
        "workspace_root": "/workspace",
        "target_root": "/target",
        "tracking_root": "/tracking",
        "protocol_generation": "protocol-v2",
        "capability_generation": "capabilities-v4",
        "launcher_expected_modules": {
            name: dict(row) for name, row in launcher_report["loaded_modules"].items()  # type: ignore[union-attr]
        },
        "worker_expected_modules": {
            name: dict(row) for name, row in worker_report["loaded_modules"].items()  # type: ignore[union-attr]
        },
        "launcher_report": launcher_report,
        "worker_report": worker_report,
    }


def test_retained_observer_independently_checks_both_live_processes() -> None:
    root = Path(__file__).resolve().parents[2]
    challenge = "fresh-exec-generation"
    launcher = _start_process(root, challenge)
    worker = _start_process(root, challenge)
    try:
        request = _request(launcher, worker, root, challenge)
        source = Path(run_retained_observer.__code__.co_filename).read_bytes()
        verdict = run_retained_observer(
            request, trusted_source_sha256=hashlib.sha256(source).hexdigest()
        )
        assert verdict["verdict"] == "current"
        assert verdict["exec_challenge"] == challenge
        assert verdict["launcher_process_start_id"] == _start_id(launcher.pid)
        assert len(verdict["live_fact_digest"]) == 64

        worker.terminate()
        worker.wait(timeout=10)
        with pytest.raises(ObserverError, match="refused"):
            run_retained_observer(
                request, trusted_source_sha256=hashlib.sha256(source).hexdigest()
            )
    finally:
        launcher.terminate()
        launcher.wait(timeout=10)
        if worker.poll() is None:
            worker.terminate()
            worker.wait(timeout=10)


def test_observer_rejects_pid_only_old_exec_and_mixed_roots(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    launcher = _start_process(root, "old-generation")
    worker = _start_process(root, "new-generation")
    try:
        request = _request(launcher, worker, root, "new-generation")
        with pytest.raises(ObserverError, match="exec challenge"):
            observe_runtime_pair(request)

        request = _request(launcher, worker, root, "new-generation")
        request["launcher_report"]["exec_challenge"] = "old-generation"  # type: ignore[index]
        with pytest.raises(ObserverError, match="exec_challenge conflicts"):
            observe_runtime_pair(request)

        launcher.terminate()
        launcher.wait(timeout=10)
        launcher = _start_process(root, "new-generation")
        request = _request(launcher, worker, root, "new-generation")
        request["worker_report"]["loaded_modules"].pop("cascade")  # type: ignore[index]
        with pytest.raises(ObserverError, match="approved evidence"):
            observe_runtime_pair(request)

        foreign = tmp_path / "foreign.py"
        foreign.write_text("# foreign\n", encoding="utf-8")
        request = _request(launcher, worker, root, "new-generation")
        foreign_row = {
            "origin": str(foreign),
            "sha256": hashlib.sha256(foreign.read_bytes()).hexdigest(),
        }
        request["worker_report"]["loaded_modules"]["cascade"] = foreign_row  # type: ignore[index]
        request["worker_expected_modules"]["cascade"] = foreign_row  # type: ignore[index]
        with pytest.raises(ObserverError, match="mixed roots"):
            observe_runtime_pair(request)
    finally:
        launcher.terminate()
        worker.terminate()
        launcher.wait(timeout=10)
        worker.wait(timeout=10)


def test_observer_refuses_changed_retained_bytes() -> None:
    with pytest.raises(ObserverError, match="bytes"):
        run_retained_observer({}, trusted_source_sha256="0" * 64)


def test_worker_activation_observer_rejects_same_pid_exec_generation(
    tmp_path: Path,
) -> None:
    root = Path(__file__).resolve().parents[2]
    trigger = tmp_path / "exec-now"
    launcher_env = dict(os.environ)
    launcher_env.pop("PYTHONPATH", None)
    launcher = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import os, pathlib, sys, time; "
                "p=pathlib.Path(sys.argv[1]); "
                "\nwhile not p.exists(): time.sleep(.01); "
                "\nos.execv(sys.executable, [sys.executable, '-c', "
                "'import time; time.sleep(30)', '--after-exec'])"
            ),
            str(trigger),
        ],
        env=launcher_env,
        text=True,
    )
    worker = _start_process(root, "worker-generation")
    try:
        module = root / "cascade" / "__init__.py"
        closure = {
            "cascade": {
                "origin": str(module.resolve()),
                "sha256": hashlib.sha256(module.read_bytes()).hexdigest(),
            }
        }
        original_argv = [
            item.decode("utf-8")
            for item in Path(f"/proc/{launcher.pid}/cmdline").read_bytes().split(b"\0")
            if item
        ]
        request = {
            "version": 1,
            "observer_nonce": "nonce-1",
            "request_id": "upgrade-1",
            "candidate_digest": "candidate-1",
            "authority_digest": "authority-1",
            "workspace_root": "/workspace",
            "launcher_pid": launcher.pid,
            "launcher_process_start_id": _start_id(launcher.pid),
            "launcher_executable": str(Path(sys.executable).resolve()),
            "launcher_import_root": "pythonpath:absent",
            "launcher_source_root": str((root / "cascade").resolve()),
            "launcher_source_generation": _source_tree_digest(root / "cascade"),
            "launcher_protocol_generation": "protocol-1",
            "launcher_offer_digest": "offer-1",
            "launcher_expected_argv_sha256": hashlib.sha256(
                json.dumps(
                    original_argv, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")
            ).hexdigest(),
            "worker_pid": worker.pid,
            "worker_process_start_id": _start_id(worker.pid),
            "worker_executable": str(Path(sys.executable).resolve()),
            "worker_import_root": str(root.resolve()),
            "worker_capability_generation": "capability-1",
            "worker_generation": "worker-1",
            "worker_modules": closure,
        }
        original_start = _start_id(launcher.pid)
        trigger.touch()
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            argv = [
                item
                for item in Path(f"/proc/{launcher.pid}/cmdline")
                .read_bytes()
                .split(b"\0")
                if item
            ]
            if argv and argv[-1] == b"--after-exec":
                break
            time.sleep(0.01)
        else:
            pytest.fail("launcher did not exec in place")

        assert _start_id(launcher.pid) == original_start
        with pytest.raises(ObserverError, match="argv generation"):
            observe_worker_activation(request)
    finally:
        launcher.terminate()
        worker.terminate()
        launcher.wait(timeout=10)
        worker.wait(timeout=10)
