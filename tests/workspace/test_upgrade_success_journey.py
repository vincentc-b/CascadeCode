"""Public-CLI successful upgrade journey with real launcher and worker processes."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
from pathlib import Path

from cascade.workspace.source_fingerprint import source_fingerprint
from cascade.workspace.supervisor_status import read_supervisor_status
from cascade.workspace.supervisor_transition import read_supervisor_transition
from cascade.workspace.upgrade_candidate import _live_launcher_offer
from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    http_get,
    poll_until,
    prepare_drain_test_repo,
    process_exists,
    start_cascade_up_on_root,
)
from tests.workspace.test_runtime_identity import _bootstrap, _prepared_sources
from tests.workspace.test_activation_lifecycle_matrix import (
    configure_split_tracking,
    durable_upgrade_ownership_snapshot,
    seed_durable_upgrade_ownership,
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _signed_authority(
    tmp_path: Path, source: Path, *, name: str, key: Path
) -> tuple[Path, Path]:
    integrated = tmp_path / f"{name}-integrated"
    _git(tmp_path, "clone", str(source), str(integrated))
    _git(integrated, "config", "user.email", "journey@example.test")
    _git(integrated, "config", "user.name", "Journey Test")
    (integrated / "integrated.txt").write_text(f"{name}\n", encoding="utf-8")
    _git(integrated, "add", "integrated.txt")
    _git(integrated, "commit", "-m", f"integrate {name}")
    reviewed_revision = _git(source, "rev-parse", "HEAD^{commit}")
    integrated_revision = _git(integrated, "rev-parse", "HEAD^{commit}")
    unsigned: dict[str, object] = {
        "version": 1,
        "accepted_review_url": f"https://forge.example/reviews/{name}",
        "authorized_actor": "release-operator@example.test",
        "environment": f"journey-{name}",
        "reviewed_repository": str(source.resolve()),
        "reviewed_revision": reviewed_revision,
        "integrated_repository": str(integrated.resolve()),
        "integrated_revision": integrated_revision,
        "installed_source_sha256": source_fingerprint(source / "cascade"),
    }
    body = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode()
    receipt_id = hashlib.sha256(body).hexdigest()
    signed = {**unsigned, "receipt_id": receipt_id}
    signed["signature"] = hmac.new(
        key.read_bytes(),
        json.dumps(signed, sort_keys=True, separators=(",", ":")).encode(),
        hashlib.sha256,
    ).hexdigest()
    receipt = tmp_path / f"{name}-deployment-receipt.json"
    receipt.write_text(json.dumps(signed, sort_keys=True), encoding="utf-8")
    manifest = tmp_path / f"{name}-runtime-authority.json"
    result = _bootstrap(source, integrated, key, receipt, manifest)
    assert result.returncode == 0, result.stderr
    return manifest, integrated


def _candidate_source(
    tmp_path: Path, base: Path, *, name: str, protocol_change: bool
) -> Path:
    candidate = tmp_path / name
    _git(tmp_path, "clone", str(base), str(candidate))
    _git(candidate, "config", "user.email", "journey@example.test")
    _git(candidate, "config", "user.name", "Journey Test")
    if protocol_change:
        protocol = candidate / "cascade" / "workspace" / "launcher_protocol.py"
        text = protocol.read_text(encoding="utf-8")
        marker = '    "bounded_envelopes", "positive_compatibility", "generation_bound_admission"\n'
        assert marker in text
        protocol.write_text(
            text.replace(
                marker,
                marker.rstrip("\n") + ', "journey_protocol_v2"\n',
                1,
            ),
            encoding="utf-8",
        )
    else:
        init = candidate / "cascade" / "__init__.py"
        init.write_text(init.read_text(encoding="utf-8") + "\n# editable journey\n", encoding="utf-8")
    _git(candidate, "add", "cascade")
    _git(candidate, "commit", "-m", name)
    return candidate


def _run_cli(import_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "cascade.cli", *args],
        cwd=import_root,
        env={**os.environ, "PYTHONPATH": str(import_root)},
        capture_output=True,
        text=True,
        timeout=45,
    )


def _prepare(
    *,
    cli_root: Path,
    product: Path,
    candidate: Path,
    authority: Path,
    port: int,
    request_id: str,
    recipe: Path,
    prepared: Path,
) -> dict[str, object]:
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
                "configuration_digest": hashlib.sha256(
                    (product / "cascade.toml").read_bytes()
                ).hexdigest(),
                "source_root": str(candidate.resolve()),
                "authority_reference": json.loads(
                    authority.read_text(encoding="utf-8")
                )["manifest_id"],
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    result = _run_cli(
        cli_root,
        "upgrade",
        "prepare",
        "--root",
        str(product),
        "--request-id",
        request_id,
        "--recipe",
        str(recipe),
    )
    assert result.returncode == 0, result.stderr
    value = json.loads(result.stdout)
    prepared.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
    return value


def _activate_and_observe(
    *,
    cli_root: Path,
    product: Path,
    base: str,
    candidate: Path,
    authority: Path,
    old_worker_pid: int,
    resume_request_id: str | None = None,
) -> tuple[dict, set[str], bool]:
    if resume_request_id is None:
        command = ["activate", "--candidate", str(candidate), "--authority", str(authority)]
    else:
        command = ["resume", "--request-id", resume_request_id]
    accepted = _run_cli(cli_root, "upgrade", *command, "--root", str(product))
    assert accepted.returncode == 0, accepted.stderr
    assert json.loads(accepted.stdout)["accepted"] is True

    stages: set[str] = set()
    board_while_closed = False
    resume_attempted = False
    health: dict | None = None
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        record = read_supervisor_transition(product)
        if record is not None:
            stages.add(record["stage"])
        try:
            status, candidate_health = get_supervisor_health(base)
            if status == 200 and candidate_health is not None:
                health = candidate_health
                if candidate_health["admission"]["work_admitted"] is False:
                    board_status, _, _ = http_get(f"{base}/api/board")
                    board_while_closed = board_status == 200
                upgrade = candidate_health["operator_upgrade"]
                if (
                    not resume_attempted
                    and record is not None
                    and record["stage"] == "prepared"
                    and (candidate_health.get("last_error") or {}).get("code")
                    == "candidate_recheck_failed"
                ):
                    resumed = _run_cli(
                        cli_root,
                        "upgrade",
                        "resume",
                        "--root",
                        str(product),
                        "--request-id",
                        str(record["request_id"]),
                    )
                    assert resumed.returncode == 0, resumed.stderr
                    assert json.loads(resumed.stdout)["accepted"] is True
                    resume_attempted = True
                if (
                    upgrade["state"] == "available"
                    and upgrade["stage"] == "admission_acknowledged"
                    and not process_exists(old_worker_pid)
                ):
                    return candidate_health, stages, board_while_closed
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.01)
    raise AssertionError(f"upgrade did not converge; stages={stages}, health={health}")


def test_public_cli_successful_editable_and_full_pair_upgrade_journey(
    tmp_path: Path,
) -> None:
    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    tracking_parent = tmp_path / "tracking"
    tracking_parent.mkdir()
    tracking = prepare_drain_test_repo(tracking_parent)
    configure_split_tracking(product, tracking)
    durable_before = seed_durable_upgrade_ownership(tracking)
    _git(tracking, "add", "-A")
    _git(tracking, "commit", "-m", "track split repository configuration")
    _git(product, "add", "cascade.toml")
    _git(product, "commit", "-m", "configure split tracking repository")
    original_tree = _git(product, "rev-parse", "HEAD^{tree}")
    original_status = _git(
        product, "status", "--porcelain=v1", "--untracked-files=no"
    )

    local_root = tmp_path / "local-start"
    local_root.mkdir()
    local_product = prepare_drain_test_repo(local_root)
    local_process_root = tmp_path / "local-process"
    local_process_root.mkdir()
    local = start_cascade_up_on_root(local_process_root, local_product)
    try:
        local_health: dict | None = None

        def _local_admitted() -> bool:
            nonlocal local_health
            _, local_health = get_supervisor_health(local.base)
            return bool(
                local_health
                and local_health["admission"]["work_admitted"] is True
            )

        poll_until(_local_admitted)
        assert local_health is not None
        assert local_health["admission"]["work_admitted"] is True
        assert local_health["admission"]["deployment_verified"] is False
        assert local_health["operator_upgrade"]["reason"] == "no_transition"
    finally:
        assert local.stop() is not None

    authority_base = tmp_path / "authority-base"
    authority_base.mkdir()
    reviewed, _, _, _, key, receipt = _prepared_sources(authority_base)
    initial_manifest = tmp_path / "initial-runtime-authority.json"
    # Reuse the externally signed source authority fixture only for source candidates;
    # this is not package acceptance evidence.
    initial_integrated = tmp_path / "authority-base" / "integrated"
    initial_bootstrap = _bootstrap(
        reviewed, initial_integrated, key, receipt, initial_manifest
    )
    assert initial_bootstrap.returncode == 0, initial_bootstrap.stderr

    editable = _candidate_source(tmp_path, reviewed, name="editable", protocol_change=False)
    editable_manifest, _ = _signed_authority(
        tmp_path, editable, name="editable", key=key
    )
    protocol = _candidate_source(
        tmp_path, editable, name="protocol-pair", protocol_change=True
    )
    protocol_manifest, _ = _signed_authority(
        tmp_path, protocol, name="protocol-pair", key=key
    )

    authorized_process_root = tmp_path / "authorized-process"
    authorized_process_root.mkdir()
    proc = start_cascade_up_on_root(
        authorized_process_root,
        product,
        install_root=reviewed,
        runtime_authority=initial_manifest,
        runtime_authority_key=key,
    )
    try:
        initial_launcher_pid = proc.launcher.pid
        initial_worker_pid = proc.worker_pid
        assert initial_worker_pid is not None
        before_status = 0
        before_health: dict | None = None

        def _authorized_admitted() -> bool:
            nonlocal before_status, before_health
            before_status, before_health = get_supervisor_health(proc.base)
            return bool(
                before_health
                and before_health.get("state") == "serving"
                and isinstance(before_health.get("protocol_offer"), dict)
                and before_health["admission"]["deployment_verified"] is True
                and before_health["admission"]["work_admitted"] is True
            )

        poll_until(_authorized_admitted)
        assert before_status == 200 and before_health is not None
        assert before_health["admission"]["deployment_verified"] is True
        board_status, _, board_raw = http_get(f"{proc.base}/api/board")
        assert board_status == 200
        assert "task_001" in board_raw.decode("utf-8")
        assert _live_launcher_offer("127.0.0.1", proc.port) is not None
        assert durable_upgrade_ownership_snapshot(tracking) == durable_before

        editable_prepared_path = tmp_path / "editable-prepared.json"
        editable_prepared = _prepare(
            cli_root=reviewed,
            product=product,
            candidate=editable,
            authority=editable_manifest,
            port=proc.port,
            request_id="editable-worker-reload",
            recipe=tmp_path / "editable-recipe.json",
            prepared=editable_prepared_path,
        )
        assert editable_prepared["compatibility"]["decision"] == "worker_only"
        worker_health, worker_stages, worker_board_closed = _activate_and_observe(
            cli_root=reviewed,
            product=product,
            base=proc.base,
            candidate=editable_prepared_path,
            authority=editable_manifest,
            old_worker_pid=initial_worker_pid,
        )
        worker_slot = worker_health["operator_upgrade"]["current"]["worker"]
        launcher_slot = worker_health["operator_upgrade"]["current"]["launcher"]
        assert launcher_slot["pid"] == initial_launcher_pid
        assert worker_slot["pid"] != initial_worker_pid
        assert worker_slot["source_digest"] == source_fingerprint(editable / "cascade")
        assert worker_slot["deployment_verified"] is True
        assert worker_stages & {"draining", "drained", "activating", "ready", "verified"}
        assert worker_board_closed
        assert durable_upgrade_ownership_snapshot(tracking) == durable_before

        protocol_prepared_path = tmp_path / "protocol-prepared.json"
        protocol_prepared = _prepare(
            cli_root=editable,
            product=product,
            candidate=protocol,
            authority=protocol_manifest,
            port=proc.port,
            request_id="protocol-full-pair",
            recipe=tmp_path / "protocol-recipe.json",
            prepared=protocol_prepared_path,
        )
        assert protocol_prepared["compatibility"]["decision"] == "full_launcher_required"
        assert (
            protocol_prepared["compatibility"]["prerequisite_code"]
            == "protocol_change_requires_launcher_restart"
        )
        old_exec_generation = launcher_slot["exec_generation"]
        current_worker_pid = worker_slot["pid"]
        pair_health, pair_stages, pair_board_closed = _activate_and_observe(
            cli_root=editable,
            product=product,
            base=proc.base,
            candidate=protocol_prepared_path,
            authority=protocol_manifest,
            old_worker_pid=current_worker_pid,
        )
        pair = pair_health["operator_upgrade"]["current"]
        assert pair["launcher"]["pid"] == initial_launcher_pid
        assert pair["launcher"]["exec_generation"] != old_exec_generation
        assert pair["worker"]["pid"] != current_worker_pid
        assert pair["worker"]["source_digest"] == source_fingerprint(protocol / "cascade")
        assert pair["launcher"]["protocol_generation"] == pair_health["protocol_offer"]["protocol_generation"]
        assert pair["worker"]["capability_generation"] == pair_health["runtime_identity"]["capability_generation"]
        assert pair_stages & {"draining", "drained", "activating", "ready", "verified"}
        assert pair_board_closed
        assert http_get(f"{proc.base}/api/board")[0] == 200
        assert durable_upgrade_ownership_snapshot(tracking) == durable_before

        first_observed_at = pair_health["operator_upgrade"]["observed_at"]
        time.sleep(10.5)
        refreshed_status, refreshed_health = get_supervisor_health(proc.base)
        assert refreshed_status == 200 and refreshed_health is not None
        assert refreshed_health["operator_upgrade"]["state"] == "available"
        assert refreshed_health["operator_upgrade"]["observed_at"] != first_observed_at
        assert refreshed_health["operator_upgrade"]["current"] == pair

        serialized = json.dumps(pair_health, sort_keys=True)
        assert "signature" not in serialized
        assert "manifest_signature" not in serialized
        assert str(receipt) not in serialized
        assert str(key) not in serialized
        assert str(protocol_manifest) not in serialized
        assert _git(product, "rev-parse", "HEAD^{tree}") == original_tree
        assert (
            _git(product, "status", "--porcelain=v1", "--untracked-files=no")
            == original_status
        )
        assert durable_upgrade_ownership_snapshot(tracking) == durable_before

        contender = _run_cli(
            protocol,
            "up",
            "--root",
            str(product),
            "--host",
            "127.0.0.1",
            "--port",
            str(proc.port),
            "--runtime-authority",
            str(protocol_manifest),
            "--runtime-authority-key",
            str(key),
        )
        assert contender.returncode == 1
        assert "supervisor already running" in contender.stderr
    finally:
        if proc.launcher.poll() is None:
            proc.launcher.send_signal(signal.SIGTERM)
        try:
            proc.launcher.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.launcher.kill()
            proc.launcher.wait(timeout=10)
        proc.stderr_stream.close()
        stderr = proc.stderr_path.read_text(encoding="utf-8")
    assert durable_upgrade_ownership_snapshot(tracking) == durable_before
    assert "worker drain (stop)" in stderr


def test_public_upgrade_activates_an_installed_wheel(tmp_path: Path) -> None:
    from tests.workspace.test_distribution_contents import build_wheel

    wheel = build_wheel(tmp_path)
    venv = tmp_path / "venv"
    subprocess.run(
        [sys.executable, "-m", "venv", "--copies", "--system-site-packages", str(venv)],
        check=True,
        timeout=60,
    )
    interpreter = venv / "bin/python"
    subprocess.run(
        [
            str(interpreter),
            "-I",
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--no-index",
            "--ignore-installed",
            str(wheel),
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        timeout=60,
    )
    environment = Path(
        subprocess.check_output(
            [
                str(interpreter),
                "-I",
                "-c",
                "import sysconfig; print(sysconfig.get_path('purelib'))",
            ],
            cwd=tmp_path,
            text=True,
        ).strip()
    )
    _exercise_installed_wheel(
        tmp_path, wheel, interpreter, environment, _prepared_sources(tmp_path)
    )


def _exercise_installed_wheel(
    tmp_path: Path,
    wheel: Path,
    interpreter: Path,
    environment: Path,
    sources: tuple[Path, str, Path, str, Path, Path],
) -> None:
    from tests.workspace.test_worker_activation import _test_package_recipe

    reviewed, source, integrated, target, key, receipt = sources
    old_source = _candidate_source(
        tmp_path, reviewed, name="old-protocol", protocol_change=True
    )
    old_authority, _ = _signed_authority(tmp_path, old_source, name="old", key=key)
    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    proc = start_cascade_up_on_root(
        tmp_path,
        product,
        install_root=old_source,
        runtime_authority=old_authority,
        runtime_authority_key=key,
    )
    try:
        poll_until(lambda: _live_launcher_offer("127.0.0.1", proc.port) is not None)
        old_worker = proc.worker_pid
        assert old_worker is not None
        authority, recipe = _test_package_recipe(
            tmp_path,
            product=product,
            reviewed=reviewed,
            integrated=integrated,
            reviewed_revision=source,
            integrated_revision=target,
            key=key,
            deployment_receipt=receipt,
            port=proc.port,
            environment=environment,
            executable=interpreter,
            artifact=wheel,
            dependencies=json.loads(
                subprocess.check_output(
                    [
                        str(interpreter),
                        "-I",
                        "-c",
                        "import json, sys; from importlib.metadata import version; "
                        "print(json.dumps({n: version(n) for n in sys.argv[1:]}))",
                        "PyYAML",
                        "cursor-sdk",
                        "langgraph",
                        "langgraph-checkpoint-sqlite",
                    ],
                    cwd=tmp_path,
                    text=True,
                    timeout=20,
                )
            ),
        )
        files = json.loads((tmp_path / "package-receipt.json").read_text())[
            "installed_files"
        ]
        request_id = "installed-wheel"
        prepared = _run_cli(
            reviewed,
            "upgrade",
            "prepare",
            "--root",
            str(product),
            "--request-id",
            request_id,
            "--recipe",
            str(recipe),
        )
        assert prepared.returncode == 0, prepared.stderr
        candidate = json.loads(prepared.stdout)
        assert candidate["compatibility"]["decision"] == "full_launcher_required"
        assert (
            candidate["artifact_digest"]
            == hashlib.sha256(wheel.read_bytes()).hexdigest()
        )
        assert (
            candidate["environment_digest"]
            == hashlib.sha256(
                json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
        )
        prepared_path = tmp_path / "prepared.json"
        prepared_path.write_text(prepared.stdout)
        # Interrupt before drain at the real observer-availability gate. Pause
        # the disposable old worker so its source watcher cannot reload while
        # the old launcher's observer file is temporarily unavailable.
        observer = old_source / "cascade/workspace/upgrade_observer.py"
        held_observer = tmp_path / "held-observer"
        os.kill(old_worker, signal.SIGSTOP)
        try:
            observer.rename(held_observer)
            submission = _run_cli(
                reviewed,
                "upgrade",
                "activate",
                "--root",
                str(product),
                "--candidate",
                str(prepared_path),
                "--authority",
                str(authority),
            )
            assert submission.returncode == 0, submission.stderr

            def refused_before_drain() -> bool:
                status = read_supervisor_status(product) or {}
                return (status.get("last_error") or {}).get(
                    "code"
                ) == "observer_unavailable"

            poll_until(refused_before_drain)
            interrupted = read_supervisor_transition(product)
            assert (
                interrupted["stage"] == "prepared"
                and interrupted["activation_starts"] == 0
            )
        finally:
            if held_observer.exists():
                held_observer.rename(observer)
            os.kill(old_worker, signal.SIGCONT)
        health, _, _ = _activate_and_observe(
            cli_root=reviewed,
            product=product,
            base=proc.base,
            candidate=prepared_path,
            authority=authority,
            old_worker_pid=old_worker,
            resume_request_id=request_id,
        )
        pair = health["operator_upgrade"]["current"]
        assert pair["launcher"]["pid"] == proc.launcher.pid
        assert pair["worker"]["pid"] != old_worker
        for role in ("launcher", "worker"):
            assert pair[role]["source_digest"] == source_fingerprint(
                environment / "cascade"
            )
            assert pair[role]["exec_generation"]
            pid = pair[role]["pid"]
            assert Path(f"/proc/{pid}/exe").resolve() == interpreter.resolve()
        record = read_supervisor_transition(product)
        assert record["stage"] == "admission_acknowledged"
        assert record["candidate"]["environment_root"] == str(environment)
        assert (
            health["admission"]["deployment_verified"]
            and health["admission"]["work_admitted"]
        )
        resumed = _run_cli(
            reviewed,
            "upgrade",
            "resume",
            "--root",
            str(product),
            "--request-id",
            request_id,
        )
        assert resumed.returncode == 1
        assert (
            json.loads(resumed.stderr)["prerequisite_code"]
            == "request_already_completed"
        )
        status, after_resume = get_supervisor_health(proc.base)
        assert status == 200
        assert after_resume["operator_upgrade"]["current"] == pair
        assert after_resume["admission"]["work_admitted"]
        assert (
            read_supervisor_transition(product)["activation_starts"]
            == record["activation_starts"]
        )
    finally:
        stderr = proc.stop()
    assert "worker drain (stop)" in stderr
    assert not process_exists(proc.launcher.pid)
    assert not process_exists(pair["worker"]["pid"])
