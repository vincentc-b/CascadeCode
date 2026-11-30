"""Exact source-candidate preparation and recheck contract."""

from __future__ import annotations

import hashlib
import hmac
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import cascade.workspace.upgrade_candidate as candidates
from cascade.workspace.launcher_protocol import ProtocolPrerequisite
from cascade.workspace.upgrade_candidate import prepare_candidate, recheck_prepared_candidate
from cascade.workspace.runtime_identity import verify_external_package_receipt
from cascade.workspace.errors import WorkspaceError
from tests.harness.cascade_up_subprocess import (
    prepare_drain_test_repo,
    start_cascade_up_on_root,
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def test_prepare_source_candidate_in_separate_process_and_recheck(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    source = tmp_path / "candidate"
    source.mkdir()
    shutil.copytree(Path(__file__).resolve().parents[2] / "cascade", source / "cascade")
    _git(source, "init")
    _git(source, "config", "user.email", "test@example.com")
    _git(source, "config", "user.name", "Test")
    _git(source, "add", "cascade")
    _git(source, "commit", "-m", "candidate")
    config_digest = hashlib.sha256((product / "cascade.toml").read_bytes()).hexdigest()
    recipe = tmp_path / "recipe.json"
    recipe.write_text(
        json.dumps({
            "version": 1,
            "kind": "source",
            "executable": sys.executable,
            "entry_points": ["cascade.cli"],
            "dependencies": {},
            "host": "127.0.0.1",
            "port": 8765,
            "configuration_digest": config_digest,
            "source_root": str(source),
            "authority_reference": None,
        }),
        encoding="utf-8",
    )

    prepared = prepare_candidate(product, request_id="upgrade-1", recipe_path=recipe)

    assert prepared["kind"] == "source"
    assert prepared["preflight"]["ok"] is True
    assert prepared["candidate_offer"]["version"] == 1
    assert prepared["compatibility"]["decision"] == "full_launcher_required"
    assert prepared["compatibility"]["prerequisite_code"] == "legacy_launcher_restart_required"
    assert prepared["deployment_verified"] is False
    recheck_prepared_candidate(prepared)

    proc = start_cascade_up_on_root(tmp_path, product)
    try:
        live_recipe = json.loads(recipe.read_text(encoding="utf-8"))
        live_recipe["port"] = proc.port
        recipe.write_text(json.dumps(live_recipe), encoding="utf-8")
        live = prepare_candidate(product, request_id="upgrade-live", recipe_path=recipe)
        assert live["compatibility"]["decision"] == "worker_only"
        assert live["compatibility"]["work_admitted"] is False
        recheck_prepared_candidate(live)
        launcher_offer = candidates._live_launcher_offer("127.0.0.1", proc.port)
        assert launcher_offer is not None
        monkeypatch.setattr(candidates, "_live_launcher_offer", lambda *_args: None)
        recheck_prepared_candidate(live, current_launcher_offer=launcher_offer)
    finally:
        stderr = proc.stop()
    assert proc.launcher.returncode == 0, stderr

    (source / "cascade" / "__init__.py").write_text("# moved\n", encoding="utf-8")
    with pytest.raises(ProtocolPrerequisite) as moved:
        recheck_prepared_candidate(prepared)
    assert moved.value.code == "source_dirty"


def test_external_package_receipt_binds_existing_bytes_and_target(tmp_path: Path) -> None:
    environment = tmp_path / "environment"
    environment.mkdir()
    shutil.copytree(Path(__file__).resolve().parents[2] / "cascade", environment / "cascade")
    installed = environment / "cascade" / "__init__.py"
    artifact = tmp_path / "candidate.whl"
    artifact.write_bytes(b"externally prepared artifact")
    key = b"k" * 32
    key_path = tmp_path / "authority.key"
    key_path.write_bytes(key)
    lineage = tmp_path / "lineage"
    lineage.mkdir()
    (lineage / "reviewed.txt").write_text("accepted\n", encoding="utf-8")
    _git(lineage, "init")
    _git(lineage, "config", "user.email", "test@example.com")
    _git(lineage, "config", "user.name", "Test")
    _git(lineage, "add", "reviewed.txt")
    _git(lineage, "commit", "-m", "accepted")
    revision = _git(lineage, "rev-parse", "HEAD")
    files = {
        path.relative_to(environment).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((environment / "cascade").rglob("*.py"))
    }
    dependencies: dict[str, str] = {}
    closure = hashlib.sha256(json.dumps({
        "entry_point": "cascade.cli", "files": files, "dependencies": dependencies,
    }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    unsigned = {
        "version": 3, "kind": "package",
        "environment_root": str(environment.resolve()),
        "interpreter": str(Path(sys.executable).resolve()),
        "entry_point": "cascade.cli", "installed_files": files,
        "dependencies": dependencies, "artifact_path": str(artifact.resolve()),
        "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "import_closure_sha256": closure,
        "accepted_review_url": "https://example.test/reviews/1",
        "reviewed_repository": str(lineage.resolve()),
        "reviewed_revision": revision,
        "integrated_repository": str(lineage.resolve()),
        "integrated_revision": revision,
        "activation_target": "local-worker",
        "recovery_target": "local-worker-rollback",
    }
    receipt_id = hashlib.sha256(
        json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    signed = {**unsigned, "receipt_id": receipt_id}
    signed["signature"] = hmac.new(
        key,
        json.dumps(signed, sort_keys=True, separators=(",", ":")).encode(),
        hashlib.sha256,
    ).hexdigest()
    receipt = tmp_path / "package-receipt.json"
    receipt.write_text(json.dumps(signed), encoding="utf-8")

    evidence = verify_external_package_receipt(
        receipt, authority_key=key_path, environment_root=environment,
        executable=Path(sys.executable), activation_target="local-worker",
    )
    assert evidence["receipt_id"] == receipt_id
    assert evidence["reviewed_revision"] == revision
    assert evidence["recovery_target"] == "local-worker-rollback"

    product_parent = tmp_path / "product"
    product_parent.mkdir()
    product = prepare_drain_test_repo(product_parent)
    recipe = tmp_path / "package-recipe.json"
    recipe.write_text(json.dumps({
        "version": 1,
        "kind": "package",
        "executable": sys.executable,
        "entry_points": ["cascade.cli"],
        "dependencies": {},
        "host": "127.0.0.1",
        "port": 0,
        "configuration_digest": hashlib.sha256((product / "cascade.toml").read_bytes()).hexdigest(),
        "environment_root": str(environment),
        "receipt": str(receipt),
        "authority_key": str(key_path),
        "activation_target": "local-worker",
        "recovery_target": "local-worker-rollback",
    }), encoding="utf-8")
    prepared = prepare_candidate(product, request_id="package-upgrade-1", recipe_path=recipe)
    assert prepared["kind"] == "package"
    assert prepared["authority_reference"] == receipt_id
    assert prepared["deployment_verified"] is False
    recheck_prepared_candidate(prepared)
    recovery = prepare_candidate(
        product,
        request_id="package-recovery-1",
        recipe_path=recipe,
        recovery=True,
    )
    assert recovery["recovery_target"] == "local-worker-rollback"
    assert recovery["environment_digest"] == prepared["environment_digest"]

    legacy_recipe = json.loads(recipe.read_text(encoding="utf-8"))
    legacy_recipe.pop("recovery_target")
    recipe.write_text(json.dumps(legacy_recipe), encoding="utf-8")
    with pytest.raises(ProtocolPrerequisite) as absent_recovery:
        prepare_candidate(
            product,
            request_id="package-recovery-without-authority",
            recipe_path=recipe,
            recovery=True,
        )
    assert absent_recovery.value.code == "rollback_authority_required"
    legacy_recipe["recovery_target"] = "local-worker-rollback"
    recipe.write_text(json.dumps(legacy_recipe), encoding="utf-8")

    with pytest.raises(WorkspaceError, match="another recovery target"):
        verify_external_package_receipt(
            receipt, authority_key=key_path, environment_root=environment,
            executable=Path(sys.executable), recovery_target="different-rollback",
        )

    installed.write_text("# changed package bytes\n", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="installed package bytes"):
        verify_external_package_receipt(
            receipt, authority_key=key_path, environment_root=environment,
            executable=Path(sys.executable), activation_target="local-worker",
        )

    shutil.copy2(Path(__file__).resolve().parents[2] / "cascade" / "__init__.py", installed)
    (lineage / "untracked.txt").write_text("dirty\n", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="reviewed checkout is dirty"):
        verify_external_package_receipt(
            receipt, authority_key=key_path, environment_root=environment,
            executable=Path(sys.executable), activation_target="local-worker",
        )

