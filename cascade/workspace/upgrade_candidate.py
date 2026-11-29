"""Read-only exact upgrade-candidate preparation and activation recheck."""

from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.metadata
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from datetime import datetime, timezone
from typing import Literal, NotRequired, TypedDict

from cascade.workspace.launcher_protocol import (
    ProtocolOffer,
    ProtocolPrerequisite,
    assess_protocol_compatibility,
    build_protocol_offer,
    parse_protocol_offer,
)
from cascade.workspace.source_fingerprint import source_fingerprint
from cascade.workspace.up import prepare_up

MAX_RECIPE_BYTES = 256 * 1024
MAX_PREFLIGHT_OUTPUT_BYTES = 64 * 1024
PREFLIGHT_TIMEOUT_SECONDS = 30.0


class PreparedCandidate(TypedDict):
    version: int
    request_id: str
    kind: Literal["source", "package"]
    workspace_root: str
    target_root: str
    tracking_root: str
    host: str
    port: int
    configuration_digest: str
    executable: str
    executable_sha256: str
    source_revision: str | None
    source_digest: str | None
    environment_root: str | None
    environment_digest: str | None
    artifact_digest: str | None
    import_closure_digest: str | None
    authority_reference: str | None
    activation_target: str | None
    recovery_target: NotRequired[str | None]
    candidate_offer: dict[str, object]
    candidate_digest: str
    preflight: dict[str, object]
    compatibility: dict[str, object]
    prepared_at: str
    deployment_verified: bool
    recipe_reference: NotRequired[str]
    recipe_digest: NotRequired[str]


_COMMON = {
    "version", "kind", "executable", "entry_points", "dependencies", "host", "port",
    "configuration_digest",
}
_SOURCE = _COMMON | {"source_root", "authority_reference"}
_PACKAGE = _COMMON | {
    "environment_root", "receipt", "authority_key", "activation_target"
}
_PACKAGE_WITH_RECOVERY = _PACKAGE | {"recovery_target"}


def _prerequisite(code: str, message: str) -> ProtocolPrerequisite:
    return ProtocolPrerequisite(code, message)


def _sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise _prerequisite("candidate_bytes_unavailable", "candidate bytes are unavailable") from exc


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False,
        timeout=10,
    )
    if result.returncode != 0:
        raise _prerequisite("source_not_git", "candidate source is not an inspectable Git checkout")
    return result.stdout.strip()


def _clean_revision(root: Path) -> str:
    revision = _git(root, "rev-parse", "HEAD^{commit}")
    if _git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise _prerequisite("source_dirty", "candidate source checkout is dirty")
    return revision


def _read_recipe(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise _prerequisite("recipe_unavailable", "candidate recipe is unavailable") from exc
    if len(raw) > MAX_RECIPE_BYTES:
        raise _prerequisite("recipe_oversized", "candidate recipe exceeds 256 KiB")
    try:
        text = raw.decode("utf-8")
        def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
            value: dict[str, object] = {}
            for key, item in pairs:
                if key in value:
                    raise _prerequisite("malformed_recipe", "candidate recipe has duplicate fields")
                value[key] = item
            return value
        def _invalid_constant(_value: str) -> object:
            raise _prerequisite("malformed_recipe", "candidate recipe contains a non-finite number")
        value = json.loads(
            text, object_pairs_hook=_unique, parse_constant=_invalid_constant
        )
    except UnicodeDecodeError as exc:
        raise _prerequisite("invalid_utf8", "candidate recipe is not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise _prerequisite("malformed_recipe", "candidate recipe is not valid JSON") from exc
    if not isinstance(value, dict):
        raise _prerequisite("malformed_recipe", "candidate recipe must be an object")
    def _check_depth(item: object, depth: int = 0) -> None:
        if depth > 16:
            raise _prerequisite("malformed_recipe", "candidate recipe nesting is too deep")
        if isinstance(item, dict):
            for child in item.values():
                _check_depth(child, depth + 1)
        elif isinstance(item, list):
            for child in item:
                _check_depth(child, depth + 1)
    _check_depth(value)
    kind = value.get("kind")
    expected_shapes = (
        (_SOURCE,)
        if kind == "source"
        else (_PACKAGE, _PACKAGE_WITH_RECOVERY)
        if kind == "package"
        else ()
    )
    if not expected_shapes or set(value) not in expected_shapes or value.get("version") != 1:
        raise _prerequisite("malformed_recipe", "candidate recipe has an invalid shape")
    if not isinstance(value.get("entry_points"), list) or any(
        not isinstance(row, str) or not row for row in value["entry_points"]
    ):
        raise _prerequisite("malformed_recipe", "candidate entry points are invalid")
    dependencies = value.get("dependencies")
    if not isinstance(dependencies, dict) or any(
        not isinstance(k, str) or not k or not isinstance(v, str) or not v
        for k, v in dependencies.items()
    ):
        raise _prerequisite("malformed_recipe", "candidate dependencies are invalid")
    return value


def _resolve_existing(value: object, *, directory: bool = False) -> Path:
    if not isinstance(value, str) or not value:
        raise _prerequisite("malformed_recipe", "candidate path is invalid")
    path = Path(value).resolve()
    if not (path.is_dir() if directory else path.is_file()):
        raise _prerequisite("candidate_path_unavailable", "candidate path is unavailable")
    return path


def _config_digest(path: Path) -> str:
    return _sha256(path)


def _run_preflight(
    *, executable: Path, import_root: Path, source_root: Path | None,
    entry_points: list[str], dependencies: dict[str, str],
) -> dict[str, object]:
    request = {
        "source_root": str(source_root) if source_root else None,
        "entry_points": entry_points,
        "dependencies": dependencies,
    }
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": str(import_root),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    try:
        completed = subprocess.run(
            [str(executable), "-P", "-m", "cascade.workspace.upgrade_candidate", "--preflight"],
            input=json.dumps(request).encode(), cwd=import_root, env=env,
            capture_output=True, timeout=PREFLIGHT_TIMEOUT_SECONDS, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise _prerequisite("candidate_preflight_timeout", "candidate preflight exceeded 30 seconds") from exc
    output = completed.stdout + completed.stderr
    if len(output) > MAX_PREFLIGHT_OUTPUT_BYTES:
        raise _prerequisite("candidate_preflight_output_oversized", "candidate preflight output exceeded 64 KiB")
    if completed.returncode != 0:
        raise _prerequisite("candidate_preflight_failed", "candidate syntax, import or dependency preflight failed")
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise _prerequisite("candidate_preflight_failed", "candidate preflight returned invalid output") from exc
    if not isinstance(result, dict) or result.get("ok") is not True:
        raise _prerequisite("candidate_preflight_failed", "candidate preflight did not succeed")
    return result


def _live_launcher_offer(host: str, port: int):
    """Observe the local serving pair; a status file alone is never live evidence."""

    if port == 0:
        return None
    address = "127.0.0.1" if host in {"localhost", "::1"} else host
    try:
        with urllib.request.urlopen(
            f"http://{address}:{port}/api/health", timeout=1.0
        ) as response:
            raw = response.read(64 * 1024 + 1)
    except (OSError, urllib.error.URLError):
        return None
    if len(raw) > 64 * 1024:
        return None
    try:
        health = json.loads(raw)
        if not isinstance(health, dict) or health.get("state") != "serving":
            return None
        admission = health.get("admission")
        if not isinstance(admission, dict) or admission.get("host_observed") is not True:
            return None
        offer = health.get("protocol_offer")
        if not isinstance(offer, dict):
            return None
        # Health intentionally omits the launcher's filesystem import root.  It is
        # irrelevant to compatibility, but the internal envelope parser requires
        # the field, so bind a non-path sentinel only after the live health and
        # host-observation checks above.
        return parse_protocol_offer({**offer, "import_root": "health-observation"})
    except (json.JSONDecodeError, ProtocolPrerequisite):
        return None


def _package_receipt(
    recipe: dict[str, object], environment: Path, executable: Path, *, recovery: bool
) -> dict[str, object]:
    from cascade.workspace.runtime_identity import verify_external_package_receipt

    receipt = _resolve_existing(recipe["receipt"])
    key = _resolve_existing(recipe["authority_key"])
    target = str(recipe["activation_target"])
    recovery_value = recipe.get("recovery_target")
    if recovery and (not isinstance(recovery_value, str) or not recovery_value):
        raise _prerequisite(
            "rollback_authority_required",
            "package recovery requires an explicit signed recovery target",
        )
    evidence = verify_external_package_receipt(
        receipt, authority_key=key, environment_root=environment,
        executable=executable,
        activation_target=target,
        recovery_target=str(recovery_value) if recovery else None,
    )
    if evidence.get("dependencies") != recipe["dependencies"] or evidence.get("entry_point") not in recipe["entry_points"]:
        raise _prerequisite(
            "package_authority_invalid", "package recipe conflicts with external import closure"
        )
    return evidence


def prepare_candidate(
    root: Path, *, request_id: str, recipe_path: Path, recovery: bool = False
) -> PreparedCandidate:
    if not request_id or len(request_id) > 256:
        raise _prerequisite("request_id_invalid", "candidate request ID is invalid")
    ws = prepare_up(root)
    recipe_reference = Path(recipe_path).resolve(strict=True)
    recipe_digest = _sha256(recipe_reference)
    recipe = _read_recipe(recipe_reference)
    executable = _resolve_existing(recipe["executable"])
    config_digest = _config_digest(ws.config)
    if recipe["configuration_digest"] != config_digest:
        raise _prerequisite("configuration_mismatch", "approved configuration digest does not match")
    host, port = recipe["host"], recipe["port"]
    if host not in {"127.0.0.1", "::1", "localhost"} or not isinstance(port, int) or isinstance(port, bool) or not 0 <= port <= 65535:
        raise _prerequisite("malformed_recipe", "candidate host or port is invalid")

    kind = str(recipe["kind"])
    revision = source_digest = environment_digest = artifact_digest = closure_digest = None
    authority_reference = activation_target = recovery_target = None
    source_root: Path | None = None
    if kind == "source":
        source_root = _resolve_existing(recipe["source_root"], directory=True)
        revision = _clean_revision(source_root)
        package_root = source_root / "cascade"
        if not package_root.is_dir():
            raise _prerequisite("candidate_source_missing", "candidate source has no Cascade package")
        source_digest = source_fingerprint(package_root)
        import_root = source_root
        reference = recipe.get("authority_reference")
        if reference is not None and (not isinstance(reference, str) or not reference):
            raise _prerequisite("malformed_recipe", "source authority reference is invalid")
        authority_reference = reference  # source evidence is retained, not promoted
        environment_root = None
    else:
        environment = _resolve_existing(recipe["environment_root"], directory=True)
        try:
            evidence = _package_receipt(recipe, environment, executable, recovery=recovery)
        except ProtocolPrerequisite:
            raise
        except Exception as exc:
            raise _prerequisite(
                "package_authority_invalid", "external package authority is invalid"
            ) from exc
        environment_root = str(environment)
        environment_digest = str(evidence["environment_digest"])
        artifact_digest = str(evidence["artifact_digest"])
        closure_digest = str(evidence["import_closure_digest"])
        authority_reference = str(evidence["receipt_id"])
        activation_target = str(recipe["activation_target"])
        recovery_target = recipe.get("recovery_target")
        import_root = environment

    preflight = _run_preflight(
        executable=executable, import_root=import_root, source_root=source_root,
        entry_points=list(recipe["entry_points"]), dependencies=dict(recipe["dependencies"]),
    )
    if kind == "package":
        preflight["package_evidence"] = evidence
    if source_root is not None and (_clean_revision(source_root) != revision or source_fingerprint(source_root / "cascade") != source_digest):
        raise _prerequisite("candidate_moved", "candidate source changed during preflight")
    offer = preflight["candidate_offer"]
    compatibility = assess_protocol_compatibility(
        _live_launcher_offer(str(host), port), offer  # type: ignore[arg-type]
    )
    candidate_material = {
        "request_id": request_id, "kind": kind, "executable": str(executable),
        "executable_sha256": _sha256(executable), "source_revision": revision,
        "source_digest": source_digest, "environment_digest": environment_digest,
        "artifact_digest": artifact_digest, "import_closure_digest": closure_digest,
        "configuration_digest": config_digest, "offer": offer,
    }
    candidate_digest = hashlib.sha256(
        json.dumps(candidate_material, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "version": 1, "request_id": request_id, "kind": kind,  # type: ignore[typeddict-item]
        "workspace_root": str(ws.path.resolve()),
        "target_root": str(ws.project.target.root.resolve()),
        "tracking_root": str(ws.project.tracking.root.resolve()),
        "host": str(host), "port": port, "configuration_digest": config_digest,
        "executable": str(executable), "executable_sha256": _sha256(executable),
        "source_revision": revision, "source_digest": source_digest,
        "environment_root": environment_root, "environment_digest": environment_digest,
        "artifact_digest": artifact_digest, "import_closure_digest": closure_digest,
        "authority_reference": authority_reference, "activation_target": activation_target,
        "recovery_target": recovery_target if kind == "package" else None,
        "candidate_offer": offer, "candidate_digest": candidate_digest,
        "preflight": preflight, "compatibility": compatibility,
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "deployment_verified": False,
        "recipe_reference": str(recipe_reference), "recipe_digest": recipe_digest,
    }


def recheck_prepared_candidate(
    candidate: PreparedCandidate,
    *,
    current_launcher_offer: ProtocolOffer | None = None,
) -> None:
    """Fail unless exact bytes, configuration, roots and authority still match."""

    if candidate.get("version") != 1:
        raise _prerequisite("prepared_candidate_unsupported", "prepared candidate version is unsupported")
    workspace = Path(candidate["workspace_root"])
    ws = prepare_up(workspace)
    if (
        str(ws.project.target.root.resolve()) != candidate["target_root"]
        or str(ws.project.tracking.root.resolve()) != candidate["tracking_root"]
        or _config_digest(ws.config) != candidate["configuration_digest"]
        or _sha256(Path(candidate["executable"])) != candidate["executable_sha256"]
    ):
        raise _prerequisite("candidate_recheck_failed", "prepared roots, executable or configuration changed")
    compatibility = candidate.get("compatibility")
    if isinstance(compatibility, dict) and compatibility.get("decision") == "worker_only":
        current = assess_protocol_compatibility(
            current_launcher_offer
            or _live_launcher_offer(candidate["host"], candidate["port"]),
            candidate["candidate_offer"],  # type: ignore[arg-type]
        )
        if (
            current["decision"] != "worker_only"
            or current["launcher_generation"] != compatibility.get("launcher_generation")
        ):
            raise _prerequisite("candidate_recheck_failed", "running launcher evidence changed")
    if candidate["kind"] == "source":
        source = Path(str(candidate["preflight"]["source_root"]))
        if _clean_revision(source) != candidate["source_revision"] or source_fingerprint(source / "cascade") != candidate["source_digest"]:
            raise _prerequisite("candidate_recheck_failed", "prepared source changed")
    else:
        environment = Path(str(candidate["environment_root"])).resolve()
        evidence = candidate["preflight"].get("package_evidence")
        if not isinstance(evidence, dict) or evidence.get("receipt_id") != candidate["authority_reference"]:
            raise _prerequisite("candidate_recheck_failed", "prepared package authority is unavailable")
        files = evidence.get("installed_files")
        if not isinstance(files, dict):
            raise _prerequisite("candidate_recheck_failed", "prepared package inventory is unavailable")
        measured = {}
        for relative in files:
            path = (environment / str(relative)).resolve()
            if not path.is_relative_to(environment) or not path.is_file():
                raise _prerequisite("candidate_recheck_failed", "prepared package file is unavailable")
            measured[str(relative)] = _sha256(path)
        digest = hashlib.sha256(
            json.dumps(measured, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        if measured != files or digest != candidate["environment_digest"]:
            raise _prerequisite("candidate_recheck_failed", "prepared package bytes changed")
        artifact = evidence.get("artifact_path")
        if not isinstance(artifact, str) or _sha256(Path(artifact)) != candidate["artifact_digest"]:
            raise _prerequisite("candidate_recheck_failed", "prepared package artifact changed")


def _preflight_main() -> int:
    try:
        request = json.loads(sys.stdin.buffer.read(MAX_RECIPE_BYTES + 1))
        source_value = request.get("source_root")
        if source_value:
            source = Path(source_value)
            total = 0
            for path in source.rglob("*.py"):
                data = path.read_bytes()
                total += len(data)
                if total > 64 * 1024 * 1024:
                    raise ValueError("source syntax inventory is too large")
                ast.parse(data, filename=str(path))
        for name in request["entry_points"]:
            importlib.import_module(name)
        for name, expected in request["dependencies"].items():
            if importlib.metadata.version(name) != expected:
                raise ValueError("declared dependency version mismatch")
        result = {
            "ok": True, "source_root": source_value,
            "candidate_offer": build_protocol_offer(),
            "entry_points": request["entry_points"], "dependencies": request["dependencies"],
        }
        sys.stdout.write(json.dumps(result, sort_keys=True, separators=(",", ":")))
        return 0
    except Exception:
        sys.stderr.write("candidate preflight refused\n")
        return 1


if __name__ == "__main__" and sys.argv[1:] == ["--preflight"]:
    raise SystemExit(_preflight_main())

