"""Public refusal checks against a real launcher and worker process pair."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tests.harness.cascade_up_subprocess import (
    get_supervisor_health,
    http_get,
    poll_until,
    process_exists,
    prepare_drain_test_repo,
    start_cascade_up,
    start_cascade_up_on_root,
)
from tests.workspace.test_runtime_identity import _bootstrap, _prepared_sources
from tests.workspace.test_activation_lifecycle_matrix import (
    configure_split_tracking,
    durable_upgrade_ownership_snapshot,
    seed_durable_upgrade_ownership,
)
from tests.workspace.test_upgrade_success_journey import (
    _candidate_source,
    _git,
    _prepare,
    _signed_authority,
)


def _upgrade(proc_root: Path, product: Path, action: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "cascade.cli",
            "upgrade",
            action,
            "--root",
            str(product),
            "--request-id",
            "missing-transition",
        ],
        cwd=proc_root,
        env={**os.environ, "PYTHONPATH": str(proc_root)},
        capture_output=True,
        text=True,
        timeout=15,
    )


def test_public_resume_and_recover_refusal_preserve_live_pair_and_reads(
    tmp_path: Path,
) -> None:
    proc = start_cascade_up(tmp_path)
    try:
        launcher_pid = proc.launcher.pid
        worker_pid = proc.worker_pid
        assert worker_pid is not None
        before_status, before_health = get_supervisor_health(proc.base)
        assert before_status == 200 and before_health is not None
        before_transition = proc.root / ".cascade" / "supervisor_transition.json"
        assert not before_transition.exists()

        for action in ("resume", "recover"):
            result = _upgrade(proc.install_root, proc.root, action)
            assert result.returncode == 1
            assert result.stdout == ""
            refusal = json.loads(result.stderr)
            assert refusal == {
                "version": 1,
                "ok": False,
                "prerequisite_code": "request_identity_conflict",
                "message": "persisted transition request is unavailable",
            }
            assert len(result.stderr.encode("utf-8")) < 256

            status, health = get_supervisor_health(proc.base)
            assert status == 200 and health is not None
            assert health["state"] == "serving"
            assert health["worker_pid"] == worker_pid
            assert health["admission"]["work_admitted"] is True
            assert health["operator_upgrade"]["reason"] == "no_transition"
            assert http_get(f"{proc.base}/api/board")[0] == 200
            assert process_exists(launcher_pid)
            assert process_exists(worker_pid)
            assert not before_transition.exists()

            public = json.dumps(health, sort_keys=True)
            assert "authority_reference" not in public
            assert "writer_fence" not in public
            assert "last_working_recipe" not in public
    finally:
        proc.stop()


def test_public_activation_recheck_refusal_keeps_old_pair_and_safe_prerequisite(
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
    authority_root = tmp_path / "authority"
    authority_root.mkdir()
    reviewed, _, integrated, _, key, receipt = _prepared_sources(authority_root)
    initial_authority = tmp_path / "initial-authority.json"
    assert _bootstrap(
        reviewed, integrated, key, receipt, initial_authority
    ).returncode == 0
    candidate = _candidate_source(
        tmp_path, reviewed, name="changed-candidate", protocol_change=False
    )
    candidate_authority, _ = _signed_authority(
        tmp_path, candidate, name="changed-candidate", key=key
    )
    process_root = tmp_path / "process"
    process_root.mkdir()
    proc = start_cascade_up_on_root(
        process_root,
        product,
        install_root=reviewed,
        runtime_authority=initial_authority,
        runtime_authority_key=key,
    )
    try:
        launcher_pid = proc.launcher.pid
        old_worker = proc.worker_pid
        assert old_worker is not None
        prepared_path = tmp_path / "prepared.json"
        _prepare(
            cli_root=reviewed,
            product=product,
            candidate=candidate,
            authority=candidate_authority,
            port=proc.port,
            request_id="changed-after-prepare",
            recipe=tmp_path / "recipe.json",
            prepared=prepared_path,
        )
        changed = candidate / "cascade" / "__init__.py"
        changed.write_text(
            changed.read_text(encoding="utf-8") + "\n# changed\n",
            encoding="utf-8",
        )
        activation = subprocess.run(
            [
                sys.executable,
                "-m",
                "cascade.cli",
                "upgrade",
                "activate",
                "--root",
                str(product),
                "--candidate",
                str(prepared_path),
                "--authority",
                str(candidate_authority),
            ],
            cwd=reviewed,
            env={**os.environ, "PYTHONPATH": str(reviewed)},
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert activation.returncode == 0

        health: dict | None = None

        def _refused() -> bool:
            nonlocal health
            _, health = get_supervisor_health(proc.base)
            return bool(
                health
                and (health.get("last_error") or {}).get("code")
                == "deployment_authority_required"
            )

        poll_until(_refused, timeout=30)
        assert health is not None
        assert (
            health["last_error"]["message"]
            == "current signed activation authority is required"
        )
        assert health["next_action"] == "prepare a fresh exact candidate and retry activation"
        assert health["admission"]["work_admitted"] is True
        assert health["worker_pid"] == old_worker
        assert process_exists(launcher_pid)
        assert process_exists(old_worker)
        board_status, _, board_raw = http_get(f"{proc.base}/api/board")
        assert board_status == 200
        assert "task_001" in board_raw.decode("utf-8")
        assert not (product / ".cascade" / "supervisor_transition.json").exists()
        assert durable_upgrade_ownership_snapshot(tracking) == durable_before
        assert _git(product, "rev-parse", "HEAD^{tree}") == original_tree
        assert (
            _git(product, "status", "--porcelain=v1", "--untracked-files=no")
            == original_status
        )
        public = json.dumps(health, sort_keys=True)
        for private in (
            str(candidate),
            str(candidate_authority),
            "authority_reference",
            "writer_fence",
            "stderr_tail",
        ):
            assert private not in public
    finally:
        proc.stop()
    assert durable_upgrade_ownership_snapshot(tracking) == durable_before

