"""Bounded, one-use host inspection for a candidate launcher/worker pair.

This module intentionally uses only the standard library.  The transition owner
starts it from retained bytes; the observer has no API for the listener, lock,
journal, or admission gate.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TypedDict

MAX_OBSERVER_MESSAGE_BYTES = 64 * 1024
OBSERVER_TIMEOUT_SECONDS = 30.0
_NO_IMPORT_ROOT = "pythonpath:absent"


class ObserverError(RuntimeError):
    """Safe refusal from the independent runtime observer."""


class ObserverVerdict(TypedDict):
    version: int
    verdict: str
    nonce: str
    exec_challenge: str
    launcher_argv_sha256: str
    launcher_import_root: str
    launcher_process_start_id: str
    worker_process_start_id: str
    live_fact_digest: str


_ACTIVATION_FIELDS = {
    "version", "observer_nonce", "request_id", "candidate_digest",
    "authority_digest", "workspace_root", "launcher_pid",
    "launcher_process_start_id", "launcher_executable", "launcher_import_root",
    "launcher_source_root", "launcher_source_generation",
    "launcher_protocol_generation", "launcher_offer_digest", "worker_pid",
    "launcher_expected_argv_sha256",
    "worker_process_start_id", "worker_executable", "worker_import_root",
    "worker_capability_generation", "worker_generation", "worker_modules",
}


_REQUEST_FIELDS = {
    "version", "nonce", "exec_challenge", "candidate_digest",
    "authority_digest", "recipe_digest", "workspace_root", "target_root",
    "tracking_root", "protocol_generation", "capability_generation",
    "launcher_expected_modules", "worker_expected_modules", "launcher_report",
    "worker_report",
}
_REPORT_FIELDS = {
    "version", "role", "pid", "process_start_id", "executable",
    "import_root", "workspace_root", "target_root", "tracking_root",
    "exec_challenge", "candidate_digest", "authority_digest", "recipe_digest",
    "protocol_generation", "capability_generation", "loaded_modules",
}


def observe_runtime_pair(request: object) -> ObserverVerdict:
    """Re-read both live processes and bind their facts to one fresh challenge."""

    if not isinstance(request, dict) or set(request) != _REQUEST_FIELDS or request.get("version") != 1:
        raise ObserverError("observer request has an invalid shape")
    for name in _REQUEST_FIELDS - {
        "version", "launcher_expected_modules", "worker_expected_modules",
        "launcher_report", "worker_report",
    }:
        value = request.get(name)
        if not isinstance(value, str) or not value:
            raise ObserverError(f"observer request {name} is invalid")
    launcher = _inspect_report(request["launcher_report"], "launcher", request)
    worker = _inspect_report(request["worker_report"], "worker", request)
    if launcher["pid"] == worker["pid"]:
        raise ObserverError("launcher and worker process identities conflict")
    facts = {
        "nonce": request["nonce"],
        "exec_challenge": request["exec_challenge"],
        "candidate_digest": request["candidate_digest"],
        "authority_digest": request["authority_digest"],
        "recipe_digest": request["recipe_digest"],
        "workspace_root": request["workspace_root"],
        "target_root": request["target_root"],
        "tracking_root": request["tracking_root"],
        "protocol_generation": request["protocol_generation"],
        "capability_generation": request["capability_generation"],
        "launcher": launcher,
        "worker": worker,
    }
    digest = hashlib.sha256(_canonical(facts)).hexdigest()
    return {
        "version": 1,
        "verdict": "current",
        "nonce": str(request["nonce"]),
        "exec_challenge": str(request["exec_challenge"]),
        "launcher_argv_sha256": str(launcher["argv_sha256"]),
        "launcher_import_root": str(launcher["import_root"]),
        "launcher_process_start_id": str(launcher["process_start_id"]),
        "worker_process_start_id": str(worker["process_start_id"]),
        "live_fact_digest": digest,
    }


def run_retained_observer(
    request: object,
    *,
    trusted_source_sha256: str,
    python_executable: Path | None = None,
) -> ObserverVerdict:
    """Execute an immutable in-memory copy with only its source FD inherited."""

    encoded = _canonical(request)
    if len(encoded) > MAX_OBSERVER_MESSAGE_BYTES:
        raise ObserverError("observer request exceeds 64 KiB")
    source = Path(__file__).read_bytes()
    if hashlib.sha256(source).hexdigest() != trusted_source_sha256:
        raise ObserverError("retained observer bytes are unavailable or changed")
    retained_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="cascade-upgrade-observer-", suffix=".py", delete=False
        ) as retained:
            retained.write(source)
            retained.flush()
            os.fsync(retained.fileno())
            retained_path = retained.name
        completed = subprocess.run(
            [str(python_executable or Path(sys.executable)), "-P", retained_path],
            input=encoded, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            close_fds=True, cwd="/",
            env={"PATH": os.environ.get("PATH", ""), "PYTHONNOUSERSITE": "1"},
            timeout=OBSERVER_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ObserverError("retained observer was unavailable or exceeded 30 seconds") from exc
    finally:
        if retained_path is not None:
            Path(retained_path).unlink(missing_ok=True)
    if completed.returncode != 0 or len(completed.stdout) > MAX_OBSERVER_MESSAGE_BYTES:
        raise ObserverError("retained observer refused the live process evidence")
    try:
        value = _decode_message(completed.stdout)
    except ObserverError as exc:
        raise ObserverError("retained observer returned an invalid verdict") from exc
    if not isinstance(value, dict) or value.get("verdict") != "current":
        raise ObserverError("retained observer did not verify the live process evidence")
    return value  # type: ignore[return-value]


def observe_worker_activation(request: object) -> dict[str, object]:
    """Independently re-read a retained launcher and one gated candidate worker."""

    if (
        not isinstance(request, dict)
        or set(request) != _ACTIVATION_FIELDS
        or request.get("version") != 1
    ):
        raise ObserverError("worker activation request has an invalid shape")
    for name in _ACTIVATION_FIELDS - {
        "version", "launcher_pid", "worker_pid", "worker_modules"
    }:
        if not isinstance(request.get(name), str) or not request[name]:
            raise ObserverError(f"worker activation request {name} is invalid")
    launcher_pid = request.get("launcher_pid")
    worker_pid = request.get("worker_pid")
    if (
        type(launcher_pid) is not int
        or launcher_pid <= 0
        or type(worker_pid) is not int
        or worker_pid <= 0
        or launcher_pid == worker_pid
    ):
        raise ObserverError("worker activation process identities conflict")

    launcher = _inspect_process(launcher_pid, require_import_root=False)
    worker = _inspect_process(worker_pid)
    for role, process, prefix in (
        ("launcher", launcher, "launcher"),
        ("worker", worker, "worker"),
    ):
        if process["process_start_id"] != request[f"{prefix}_process_start_id"]:
            raise ObserverError(f"{role} process identity is stale")
        if process["executable"] != str(Path(str(request[f"{prefix}_executable"])).resolve()):
            raise ObserverError(f"{role} executable conflicts with host evidence")
        expected_import_root = request[f"{prefix}_import_root"]
        observed_import_root = process["import_root"]
        import_root_matches = (
            observed_import_root == ""
            if role == "launcher" and expected_import_root == _NO_IMPORT_ROOT
            else observed_import_root
            == str(Path(str(expected_import_root)).resolve())
        )
        if not import_root_matches:
            raise ObserverError(f"{role} import root conflicts with host evidence")
    launcher_argv_sha256 = hashlib.sha256(_canonical(launcher["argv"])).hexdigest()
    if launcher_argv_sha256 != request["launcher_expected_argv_sha256"]:
        raise ObserverError("launcher argv generation conflicts with approved evidence")
    launcher_source = Path(str(request["launcher_source_root"])).resolve()
    if _source_tree_digest(launcher_source) != request["launcher_source_generation"]:
        raise ObserverError("launcher source bytes changed")
    worker_closure = _inspect_closure(
        request["worker_modules"], Path(str(request["worker_import_root"])), "worker"
    )
    facts = {
        "observer_nonce": request["observer_nonce"],
        "request_id": request["request_id"],
        "candidate_digest": request["candidate_digest"],
        "authority_digest": request["authority_digest"],
        "workspace_root": request["workspace_root"],
        "launcher_protocol_generation": request["launcher_protocol_generation"],
        "launcher_offer_digest": request["launcher_offer_digest"],
        "worker_capability_generation": request["worker_capability_generation"],
        "worker_generation": request["worker_generation"],
        "launcher": launcher,
        "launcher_argv_sha256": launcher_argv_sha256,
        "worker": worker,
        "worker_closure": worker_closure,
    }
    return {
        "version": 1,
        "verdict": "current",
        "observer_nonce": request["observer_nonce"],
        "request_id": request["request_id"],
        "candidate_digest": request["candidate_digest"],
        "launcher_offer_digest": request["launcher_offer_digest"],
        "worker_generation": request["worker_generation"],
        "launcher_process_start_id": launcher["process_start_id"],
        "launcher_argv_sha256": launcher_argv_sha256,
        "launcher_import_root": launcher["import_root"] or _NO_IMPORT_ROOT,
        "worker_process_start_id": worker["process_start_id"],
        "live_fact_digest": hashlib.sha256(_canonical(facts)).hexdigest(),
    }


def run_worker_activation_observer(
    request: object,
    *,
    trusted_source_sha256: str,
    python_executable: Path | None = None,
) -> dict[str, object]:
    """Run the worker-only inspection from an exact retained observer copy."""

    return _run_observer_process(
        request,
        trusted_source_sha256=trusted_source_sha256,
        python_executable=python_executable,
    )


def _run_observer_process(
    request: object,
    *,
    trusted_source_sha256: str,
    python_executable: Path | None,
) -> dict[str, object]:
    encoded = _canonical(request)
    if len(encoded) > MAX_OBSERVER_MESSAGE_BYTES:
        raise ObserverError("observer request exceeds 64 KiB")
    source = Path(__file__).read_bytes()
    if hashlib.sha256(source).hexdigest() != trusted_source_sha256:
        raise ObserverError("retained observer bytes are unavailable or changed")
    retained_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="cascade-upgrade-observer-", suffix=".py", delete=False
        ) as retained:
            retained.write(source)
            retained.flush()
            os.fsync(retained.fileno())
            retained_path = retained.name
        completed = subprocess.run(
            [str(python_executable or Path(sys.executable)), "-P", retained_path],
            input=encoded,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            cwd="/",
            env={"PATH": os.environ.get("PATH", ""), "PYTHONNOUSERSITE": "1"},
            timeout=OBSERVER_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ObserverError("retained observer was unavailable or exceeded 30 seconds") from exc
    finally:
        if retained_path is not None:
            Path(retained_path).unlink(missing_ok=True)
    if completed.returncode != 0 or len(completed.stdout) > MAX_OBSERVER_MESSAGE_BYTES:
        raise ObserverError("retained observer refused the live process evidence")
    value = _decode_message(completed.stdout)
    if not isinstance(value, dict) or value.get("verdict") != "current":
        raise ObserverError("retained observer returned an invalid verdict")
    return value


def _inspect_report(report: object, role: str, request: dict[str, object]) -> dict[str, object]:
    if not isinstance(report, dict) or set(report) != _REPORT_FIELDS or report.get("version") != 1:
        raise ObserverError(f"{role} report has an invalid shape")
    if report.get("role") != role:
        raise ObserverError(f"{role} report role conflicts")
    pid = report.get("pid")
    if type(pid) is not int or pid <= 0:
        raise ObserverError(f"{role} report PID is invalid")
    for name in _REPORT_FIELDS - {"version", "pid", "loaded_modules", "role"}:
        if not isinstance(report.get(name), str) or not report[name]:
            raise ObserverError(f"{role} report {name} is invalid")
    for name in (
        "workspace_root", "target_root", "tracking_root", "exec_challenge",
        "candidate_digest", "authority_digest", "recipe_digest",
        "protocol_generation", "capability_generation",
    ):
        if report[name] != request[name]:
            raise ObserverError(f"{role} report {name} conflicts")
    process = _inspect_process(pid)
    if report["process_start_id"] != process["process_start_id"]:
        raise ObserverError(f"{role} process identity is stale")
    if str(Path(str(report["executable"])).resolve()) != process["executable"]:
        raise ObserverError(f"{role} executable conflicts with host evidence")
    import_root = str(Path(str(report["import_root"])).resolve())
    if import_root != process["import_root"]:
        raise ObserverError(f"{role} import root conflicts with host evidence")
    marker = f"--cascade-exec-challenge={request['exec_challenge']}"
    if marker not in process["argv"]:
        raise ObserverError(f"{role} exec challenge is not present in live argv")
    expected_modules = request[f"{role}_expected_modules"]
    if report.get("loaded_modules") != expected_modules:
        raise ObserverError(f"{role} loaded import closure conflicts with approved evidence")
    closure = _inspect_closure(expected_modules, Path(import_root), role)
    return {
        "pid": pid,
        "process_start_id": process["process_start_id"],
        "executable": process["executable"],
        "import_root": import_root,
        "argv_sha256": hashlib.sha256(_canonical(process["argv"])).hexdigest(),
        "closure": closure,
    }


def _inspect_process(pid: int, *, require_import_root: bool = True) -> dict[str, object]:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        start_ticks = stat[stat.rfind(")") + 2 :].split()[19]
        boot_id = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
        executable = str(Path(f"/proc/{pid}/exe").resolve())
        environ = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        argv = [item.decode("utf-8") for item in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if item]
    except (OSError, IndexError, UnicodeDecodeError) as exc:
        raise ObserverError("live host process evidence is unavailable") from exc
    pythonpath = next((row.split(b"=", 1)[1] for row in environ if row.startswith(b"PYTHONPATH=")), b"")
    try:
        import_root = pythonpath.decode("utf-8").split(os.pathsep, 1)[0]
    except UnicodeDecodeError as exc:
        raise ObserverError("live process import root is invalid") from exc
    if (require_import_root and not import_root) or not argv:
        raise ObserverError("live process import or argv evidence is unavailable")
    return {
        "process_start_id": f"linux:{boot_id}:{pid}:{start_ticks}",
        "executable": executable,
        "import_root": str(Path(import_root).resolve()) if import_root else "",
        "argv": argv,
    }


def _inspect_closure(value: object, root: Path, role: str) -> dict[str, str]:
    if not isinstance(value, dict) or not value:
        raise ObserverError(f"{role} loaded import closure is unavailable")
    measured: dict[str, str] = {}
    for name, row in value.items():
        if not isinstance(name, str) or not name or not isinstance(row, dict) or set(row) != {"origin", "sha256"}:
            raise ObserverError(f"{role} loaded import closure is invalid")
        origin_value = row.get("origin")
        if not isinstance(origin_value, str):
            raise ObserverError(f"{role} loaded import origin is invalid")
        origin = Path(origin_value).resolve()
        if not origin.is_relative_to(root) or not origin.is_file():
            raise ObserverError(f"{role} loaded import closure has mixed roots")
        digest = hashlib.sha256(origin.read_bytes()).hexdigest()
        if row.get("sha256") != digest:
            raise ObserverError(f"{role} loaded import bytes changed")
        measured[name] = digest
    return measured


def _source_tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    try:
        paths = sorted(root.rglob("*.py"), key=lambda path: path.relative_to(root).as_posix())
        for path in paths:
            relative = path.relative_to(root).as_posix().encode()
            body = path.read_bytes()
            digest.update(len(relative).to_bytes(4, "big"))
            digest.update(relative)
            digest.update(len(body).to_bytes(8, "big"))
            digest.update(body)
    except OSError as exc:
        raise ObserverError("launcher source bytes are unavailable") from exc
    return digest.hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _decode_message(raw: bytes) -> object:
    if len(raw) > MAX_OBSERVER_MESSAGE_BYTES:
        raise ObserverError("observer message exceeds 64 KiB")
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ObserverError("observer message contains duplicate fields")
            result[key] = value
        return result
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ObserverError("observer message is invalid JSON") from exc
    def depth(item: object, level: int = 0) -> None:
        if level > 16:
            raise ObserverError("observer message nesting is too deep")
        if isinstance(item, dict):
            for child in item.values():
                depth(child, level + 1)
        elif isinstance(item, list):
            for child in item:
                depth(child, level + 1)
    depth(value)
    return value


def _main() -> int:
    try:
        raw = sys.stdin.buffer.read(MAX_OBSERVER_MESSAGE_BYTES + 1)
        request = _decode_message(raw)
        verdict = (
            observe_worker_activation(request)
            if isinstance(request, dict) and set(request) == _ACTIVATION_FIELDS
            else observe_runtime_pair(request)
        )
        encoded = _canonical(verdict)
        if len(encoded) > MAX_OBSERVER_MESSAGE_BYTES:
            raise ObserverError("observer verdict exceeds 64 KiB")
        sys.stdout.buffer.write(encoded)
        return 0
    except (ObserverError, OSError, ValueError):
        return 2


if __name__ == "__main__":
    raise SystemExit(_main())
