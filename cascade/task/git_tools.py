"""Task-scoped test runner and local commits (no push, no board lifecycle)."""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import tempfile
import time
import tomllib
from pathlib import Path
from typing import Any, Mapping

from cascade.board.errors import GitError
from cascade.task.guard import TaskToolDenied, task_tool_guard
from cascade.task.lifecycle_lock import lifecycle_root
from cascade.task.registry import register_task_tool
from cascade.task.worktree import TaskRun, get_task_run
from cascade.validation_command import affected_tests, configured_validation_command

_OUTPUT_SUMMARY_LIMIT = 32_000
_NON_DELIVERABLE_PREFIXES = ("docs/tasks/", "docs/_queue/", "docs/_war_room/")
_IDENTITY_VERSION = 5
_DEPENDENCY_FILES = (
    "Pipfile", "Pipfile.lock", "poetry.lock", "pyproject.toml", "pytest.ini",
    "requirements-dev.txt", "requirements.txt", "setup.cfg", "tox.ini", "uv.lock",
)
_JOIN_POLL_SECONDS = 0.05
_JOIN_TIMEOUT_SECONDS = 60 * 60
_RUNTIME_PROBE_TIMEOUT_SECONDS = 60
_RUNTIME_IDENTITY_MAX_FILES = 100_000
_RUNTIME_IDENTITY_MAX_BYTES = 16 * 1024 * 1024 * 1024

_RUNTIME_IDENTITY_PROBE = r'''import contextlib
import hashlib
import importlib.metadata
import io
import json
import pathlib
import re
import sys
import sysconfig

worktree = pathlib.Path(sys.argv[3]).resolve()
raw_runtime_paths = [
    pathlib.Path(entry).resolve() if entry else worktree for entry in sys.path
]

with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    from _pytest.config import get_config
    get_config()

files = {}
total_size = 0

def remember(path, packaged_hash=None, packaged_size=None):
    global total_size
    path = path.resolve()
    if path in files:
        return
    stat = path.stat()
    size = stat.st_size
    if len(files) + 1 > int(sys.argv[1]):
        raise RuntimeError("importable runtime identity exceeds its file bound")
    if total_size + size > int(sys.argv[2]):
        raise RuntimeError("importable runtime identity exceeds its byte bound")
    files[path] = {
        "path": str(path),
        "size": size,
        "mtime_ns": stat.st_mtime_ns,
        "ctime_ns": stat.st_ctime_ns,
        "packaged_hash": packaged_hash,
        "packaged_size": packaged_size,
    }
    total_size += size

baseline_files = []
for module in tuple(sys.modules.values()):
    origin = getattr(module, "__file__", None) if module is not None else None
    if origin:
        path = pathlib.Path(origin).resolve()
        if path.is_file():
            remember(path)
            baseline_files.append(str(path))

# Freeze pytest's declared runtime dependency graph. Auto-loaded plugins and
# dependencies imported only by selected tests are observable by the physical
# run and make that run ineligible instead of silently widening this set.
selected = {}
pending = ["pytest", "setuptools"]
while pending:
    requested = pending.pop()
    key = requested.casefold().replace("_", "-")
    if key in selected:
        continue
    try:
        distribution = importlib.metadata.distribution(requested)
    except importlib.metadata.PackageNotFoundError:
        continue
    selected[key] = distribution
    for requirement in distribution.requires or ():
        if ";" in requirement and "extra ==" in requirement:
            continue
        match = re.match(r"[A-Za-z0-9_.-]+", requirement)
        if match:
            pending.append(match.group(0))

# Package manifests supply expected content identity while live size and change
# timestamps prove that each member still represents that installed package.
distributions = []
for distribution in selected.values():
    name = distribution.metadata["Name"]
    if not name or distribution.files is None:
        raise RuntimeError("installed distribution has no complete file manifest")
    distributions.append({"name": name, "version": distribution.version})
    for relative in distribution.files:
        path = pathlib.Path(distribution.locate_file(relative)).resolve()
        if not path.is_file():
            raise RuntimeError(f"installed distribution file is unavailable: {path}")
        declared_hash = str(relative.hash) if relative.hash is not None else None
        remember(path, declared_hash, relative.size)

# Hash the complete standard library, including extension modules, while
# excluding installed distributions handled above. The committed worktree is
# represented by its exact Git tree.
ignored_parts = {".cascade", ".git", ".pytest_cache", "__pycache__"}
runtime_paths = []
for entry_path in raw_runtime_paths:
    trusted = not (entry_path in worktree.parents and entry_path != worktree)
    runtime_paths.append({
        "path": str(entry_path), "exists": entry_path.exists(), "trusted": trusted,
    })
stdlib = pathlib.Path(sysconfig.get_path("stdlib")).resolve()
site_roots = {
    pathlib.Path(sysconfig.get_path(name)).resolve()
    for name in ("purelib", "platlib")
}
conda_manifests = sorted((pathlib.Path(sys.prefix) / "conda-meta").glob("python-*.json"))
if len(conda_manifests) == 1:
    conda_data = json.loads(conda_manifests[0].read_text(encoding="utf-8"))
    for row in conda_data.get("paths_data", {}).get("paths", []):
        relative_name = row.get("_path")
        if not isinstance(relative_name, str):
            continue
        path = (pathlib.Path(sys.prefix) / relative_name).resolve()
        if path.is_file() and (path == stdlib or stdlib in path.parents):
            packaged_hash = row.get("sha256")
            remember(
                path,
                "sha256=" + packaged_hash if isinstance(packaged_hash, str) else None,
                row.get("size_in_bytes"),
            )
else:
    for path in stdlib.rglob("*"):
        relative = path.relative_to(stdlib)
        if any(part in ignored_parts for part in relative.parts):
            continue
        if any(path == root or root in path.parents for root in site_roots):
            continue
        if path.is_symlink():
            target = path.resolve(strict=True)
            if target.is_file():
                remember(target)
        elif path.is_file():
            remember(path)

# Bounds are enforced while collecting paths so an oversized environment fails
# closed. Package-manifest hashes avoid rereading large installed artifacts;
# loose and manifest-less files are hashed from their current bytes.
ordered_paths = sorted(files, key=str)
size = total_size

modules = []
for path in ordered_paths:
    row = files[path]
    if row["packaged_hash"] is None:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        row["sha256"] = digest.hexdigest()
    modules.append(row)

print(json.dumps({
    "version": 4,
    "interpreter": str(pathlib.Path(sys.executable).resolve()),
    "distributions": sorted(
        distributions, key=lambda item: (item["name"].casefold(), item["version"]),
    ),
    "module_files_sha256": hashlib.sha256(json.dumps(
        modules, sort_keys=True, separators=(",", ":"),
    ).encode()).hexdigest(),
    "file_count": len(ordered_paths),
    "byte_count": size,
    "runtime_paths": runtime_paths,
    "stdlib": str(stdlib),
    "baseline_files": sorted(set(baseline_files)),
}, sort_keys=True, separators=(",", ":")))
'''


def is_deliverable_path(path: str) -> bool:
    """Board lifecycle writes do not count as Task implementation."""

    return bool(path.strip()) and not path.startswith(_NON_DELIVERABLE_PREFIXES)


def swe_run_tests(
    *,
    task_id: str,
    task_run: TaskRun,
    root: Path,
    cmd: list[str] | None = None,
) -> dict[str, object]:
    """Run repository checks in the Task worktree and bind evidence to tested heads."""

    from cascade.task.execution import (
        admit_validation_operation,
        settle_validation_operation,
        validation_activity,
        validation_operation_result,
    )

    preflight_started = time.monotonic()
    _assert_task_run(task_id, task_run)
    wt = task_run.worktree.resolve()
    configured = configured_validation_command(root)
    argv = list(cmd) if cmd is not None else list(configured or ())
    if cmd is not None and tuple(argv) != configured:
        _validate_pytest_cmd(argv)
    if not _git(wt, "status", "--porcelain").stdout.strip() and _deliverable_commits(task_run):
        synchronization = integrate_feature(task_id=task_id, task_run=task_run, root=root)
        if not synchronization["ok"]:
            return {"exit_code": 1, "output": synchronization["output"], "recovery": synchronization}
    final_validation = _validation_target(task_id, task_run, root=Path(root).resolve())
    tests = ()
    if not argv:
        base = final_validation["feature_base_sha"] if final_validation else task_run.base_sha
        tracked = _git(wt, "diff", "--name-only", "--no-renames", "-z", base, "--").stdout
        new = _git(wt, "ls-files", "--others", "--exclude-standard", "-z").stdout
        tests = affected_tests(wt, tuple((tracked + new).split("\0")))
        if not tests:
            raise TaskToolDenied(
                "No matching tests found. Choose relevant tests from the Task plan and "
                'retry swe_run_tests with cmd such as ["pytest", "tests/test_example.py", "-q"].'
            )
        argv = ["python3", "-m", "pytest", "-q", "--", *tests]
    material = _validation_identity(
        task_id=task_id, root=Path(root).resolve(), worktree=wt, argv=argv,
        final_validation=final_validation,
        configured=tuple(argv) == configured,
    )
    operation: Mapping[str, Any] | None = None
    runtime_report: Path | None = None
    runtime_control_dir: Path | None = None
    if material is not None and not material[2]:
        identity, fingerprint, _mandatory_fresh = material
        admission, operation = admit_validation_operation(
            task_id, root=root, fingerprint=fingerprint, identity=identity,
        )
        if admission == "reuse":
            return dict(operation["result"])
        if admission == "refused":
            return dict(operation)
        if admission == "join":
            deadline = time.monotonic() + _JOIN_TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                joined = validation_operation_result(
                    task_id, str(operation["operation_id"]), root=root,
                )
                if joined is not None:
                    return joined
                time.sleep(_JOIN_POLL_SECONDS)
            return {
                "exit_code": 1,
                "output": "Timed out waiting for the matching supervised validation.",
                "reason": "validation_join_timeout",
            }

    try:
        run_environment = None
        if operation is not None:
            descriptor, report_name = tempfile.mkstemp(
                prefix="validation-runtime-", suffix=".json",
                dir=lifecycle_root(Path(root).resolve()),
            )
            os.close(descriptor)
            runtime_report = Path(report_name)
            runtime_report.unlink()
            runtime_control_dir = Path(tempfile.mkdtemp(
                prefix="validation-control-", dir=lifecycle_root(Path(root).resolve()),
            ))
            shutil.copy2(
                Path(__file__).with_name("validation_runtime.py"),
                runtime_control_dir / "sitecustomize.py",
            )
            run_environment = dict(os.environ)
            run_environment["CASCADE_VALIDATION_RUNTIME_REPORT"] = str(runtime_report)
            run_environment["CASCADE_VALIDATION_WORKTREE"] = str(wt)
            run_environment["CASCADE_VALIDATION_CONTROL_ROOT"] = str(runtime_control_dir)
            run_environment["PYTHONPYCACHEPREFIX"] = str(runtime_control_dir / "pycache")
            run_environment["PYTHONPATH"] = os.pathsep.join(
                value for value in (
                    str(runtime_control_dir), run_environment.get("PYTHONPATH", ""),
                ) if value
            )
            run_environment["CASCADE_VALIDATION_RUNTIME_PATHS"] = json.dumps(
                [
                    row["path"]
                    for row in identity["runtime"]["import_identity"]["runtime_paths"]
                    if row.get("trusted") is True
                ],
                separators=(",", ":"),
            )
            run_environment["CASCADE_VALIDATION_DISTRIBUTIONS"] = json.dumps(
                [
                    row["name"]
                    for row in identity["runtime"]["import_identity"]["distributions"]
                ],
                separators=(",", ":"),
            )
            run_environment["CASCADE_VALIDATION_BASELINE_FILES"] = json.dumps(
                identity["runtime"]["import_identity"]["baseline_files"],
                separators=(",", ":"),
            )
        with validation_activity(task_id, root=root, preflight_started=preflight_started):
            result = subprocess.run(
                argv,
                cwd=wt,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=run_environment,
            )
        outcome = _validation_outcome(result, final_validation, tests)
    except subprocess.TimeoutExpired as exc:
        outcome = {
            "exit_code": 1,
            "output": _output_summary(str(exc.stdout or ""), str(exc.stderr or "")),
            "reason": "validation_timed_out",
        }
        if operation is not None:
            settle_validation_operation(
                task_id, str(operation["operation_id"]), root=root,
                status="timed_out", result=outcome,
            )
        _cleanup_validation_runtime(runtime_report, runtime_control_dir)
        return outcome
    except BaseException:
        if operation is not None:
            settle_validation_operation(
                task_id, str(operation["operation_id"]), root=root,
                status="interrupted", result=None,
            )
        _cleanup_validation_runtime(runtime_report, runtime_control_dir)
        raise
    if operation is not None:
        runtime_paths_proved = _runtime_paths_proved(
            runtime_report, wt, final_validation["deliverable_sha"]
        )
        settle_validation_operation(
            task_id, str(operation["operation_id"]), root=root,
            status=(
                "passed" if outcome.get("exit_code") == 0 and runtime_paths_proved
                else "ineligible" if outcome.get("exit_code") == 0
                else "failed"
            ),
            result=outcome,
        )
    _cleanup_validation_runtime(runtime_report, runtime_control_dir)
    return outcome


def _runtime_paths_proved(
    report: Path | None, worktree: Path, source_sha: str,
) -> bool:
    """Prove imported, executed and readable paths; reject process escapes."""

    if report is None:
        return False
    try:
        payload = json.loads(report.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if (
        not isinstance(payload, dict)
        or payload.get("version") != 5
        or payload.get("unknown_paths") != []
        or payload.get("process_events") != []
        or not isinstance(payload.get("worktree_origins"), list)
        or not isinstance(payload.get("executed_origins"), list)
        or not isinstance(payload.get("read_origins"), list)
    ):
        return False
    resolved_worktree = worktree.resolve()
    for value in payload["worktree_origins"]:
        if not isinstance(value, str):
            return False
        try:
            origin = Path(value).resolve(strict=True)
            relative = origin.relative_to(resolved_worktree)
        except (OSError, ValueError):
            return False
        if not origin.is_file():
            return False
        tree_entry = subprocess.run(
            ["git", "ls-tree", "-z", source_sha, "--", relative.as_posix()],
            cwd=resolved_worktree,
            capture_output=True,
            check=False,
        )
        rows = [row for row in tree_entry.stdout.split(b"\0") if row]
        if tree_entry.returncode != 0 or len(rows) != 1:
            return False
        metadata, separator, recorded_path = rows[0].partition(b"\t")
        fields = metadata.split()
        if (
            not separator
            or len(fields) != 3
            or fields[1] != b"blob"
            or os.fsdecode(recorded_path) != relative.as_posix()
        ):
            return False
        committed = subprocess.run(
            ["git", "cat-file", "blob", os.fsdecode(fields[2])],
            cwd=resolved_worktree,
            capture_output=True,
            check=False,
        )
        try:
            current = origin.read_bytes()
        except OSError:
            return False
        if committed.returncode != 0 or committed.stdout != current:
            return False
    return True


def _cleanup_validation_runtime(report: Path | None, control: Path | None) -> None:
    """Remove bounded observer artifacts after every physical outcome."""

    if report is not None:
        report.unlink(missing_ok=True)
    if control is not None:
        shutil.rmtree(control, ignore_errors=True)


def _validation_outcome(
    result: subprocess.CompletedProcess[str],
    final_validation: dict[str, str] | None,
    tests: tuple[str, ...] = (),
) -> dict[str, object]:
    """Preserve the public supervised-run result shape for cold and warm calls."""

    outcome: dict[str, object] = {
        "exit_code": result.returncode,
        "output": _output_summary(result.stdout, result.stderr),
    }
    if tests:
        outcome["selected_tests"] = list(tests)
    if final_validation is not None:
        outcome["final_validation"] = final_validation
    elif result.returncode == 0:
        outcome["delivery_ready"] = False
        outcome["reason"] = "final_validation_required"
        outcome["next_step"] = (
            "Tests passed, but this run did not validate a clean committed deliverable. "
            "Commit the implementation with swe_commit, then call swe_run_tests again. "
            "Finish only after a green result includes final_validation; any later edit, "
            "commit or merge requires another supervised test run."
        )
    return outcome


def _validation_identity(
    *,
    task_id: str,
    root: Path,
    worktree: Path,
    argv: list[str],
    final_validation: dict[str, str] | None,
    configured: bool,
) -> tuple[dict[str, Any], str, bool] | None:
    """Build the bounded JSON-safe identity for an eligible committed check."""

    if final_validation is None or not argv:
        return None
    source_sha = final_validation["deliverable_sha"]
    source_tree = _git(worktree, "rev-parse", f"{source_sha}^{{tree}}", check=False)
    if source_tree.returncode != 0 or not source_tree.stdout.strip():
        return None
    executable = shutil.which(argv[0], path=os.environ.get("PATH"))
    if executable is None:
        return None
    executable_path = Path(executable).resolve()
    try:
        if not _runtime_environment_is_admissible(worktree):
            return None
        executable_digest = _file_digest(executable_path)
        interpreter_path = _effective_python_interpreter(executable_path)
        interpreter_digest = _file_digest(interpreter_path)
        import_identity = _installed_import_identity(
            interpreter_path, worktree, [],
        )
        if import_identity["interpreter"] != str(interpreter_path):
            return None
        if any(
            not isinstance(row, dict) or row.get("trusted") is not True
            for row in import_identity["runtime_paths"]
        ):
            return None
        validation_config = _validation_config(root)
        dependency_identity = _dependency_identity(worktree)
    except (OSError, ValueError, subprocess.SubprocessError, tomllib.TOMLDecodeError):
        return None
    policy = _validation_reuse_policy(validation_config, argv)
    identity: dict[str, Any] = {
        "version": _IDENTITY_VERSION,
        "task_id": task_id,
        "source": {"commit": source_sha, "tree": source_tree.stdout.strip()},
        "feature_base_sha": final_validation["feature_base_sha"],
        "request": {
            "argv": list(argv),
            "selected_scope": _selected_test_scope(argv),
            "configured_command": configured,
        },
        "validation": {"config": validation_config, "reuse_policy": policy},
        "runtime": {
            "executable": str(executable_path),
            "executable_sha256": executable_digest,
            "interpreter": str(interpreter_path),
            "interpreter_sha256": interpreter_digest,
            "dependency_identity": dependency_identity,
            "import_identity": import_identity,
            "environment_identity": _environment_identity(),
            "observer_sha256": _file_digest(Path(__file__).with_name("validation_runtime.py")),
        },
    }
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    return identity, hashlib.sha256(encoded).hexdigest(), bool(policy["mandatory_fresh"])


def _runtime_environment_is_admissible(worktree: Path) -> bool:
    """Refuse broad caller-supplied import roots outside the committed tree."""

    for value in os.environ.get("PYTHONPATH", "").split(os.pathsep):
        if not value:
            continue
        try:
            path = Path(value).resolve()
        except OSError:
            return False
        if path != worktree and worktree not in path.parents:
            return False
    return True


def _validation_config(root: Path) -> dict[str, Any]:
    path = root / "cascade.toml"
    if not path.is_file():
        return {}
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    validation = raw.get("validation", {})
    if not isinstance(validation, dict):
        raise ValueError("validation config must be a table")
    return json.loads(json.dumps(validation, sort_keys=True, separators=(",", ":")))


def _validation_reuse_policy(config: Mapping[str, Any], argv: list[str]) -> dict[str, Any]:
    """Resolve conservative opt-outs and exact mandatory-fresh command rules."""

    reuse = config.get("reuse", True)
    mandatory = reuse is False or config.get("mandatory_fresh") is True
    commands = config.get("mandatory_fresh_commands", config.get("fresh_commands", []))
    normalized: list[list[str]] = []
    if isinstance(commands, list):
        for command in commands:
            if isinstance(command, list) and all(isinstance(part, str) for part in command):
                normalized.append(list(command))
                mandatory = mandatory or list(command) == argv
    scopes = config.get("mandatory_fresh_scopes", [])
    normalized_scopes = [value for value in scopes if isinstance(value, str)] if isinstance(scopes, list) else []
    mandatory = mandatory or any(value in argv for value in normalized_scopes)
    return {
        "reuse_enabled": reuse is not False,
        "mandatory_fresh": mandatory,
        "mandatory_fresh_commands": normalized,
        "mandatory_fresh_scopes": normalized_scopes,
    }


def _selected_test_scope(argv: list[str]) -> list[str]:
    return [
        value for value in argv
        if "::" in value or value.endswith((".py", ".pyx")) or value.startswith("tests/")
    ]


def _dependency_identity(worktree: Path) -> dict[str, Any]:
    names = set(_DEPENDENCY_FILES)
    names.update(path.name for path in worktree.glob("requirements*.txt") if path.is_file())
    files = []
    for name in sorted(names):
        path = worktree / name
        if path.is_file() and not path.is_symlink():
            files.append({"path": name, "sha256": _file_digest(path)})
    return {"version": 1, "files": files}


def _effective_python_interpreter(executable: Path) -> Path:
    """Resolve the interpreter behind Python and standard console-script commands."""

    if executable.name.lower().startswith(("python", "pypy")):
        return executable.resolve(strict=True)
    with executable.open("rb") as handle:
        first_line = handle.readline(4096).decode("utf-8", errors="strict").strip()
    if not first_line.startswith("#!"):
        raise ValueError("validation executable has no provable Python interpreter")
    command = shlex.split(first_line[2:].strip())
    if not command:
        raise ValueError("validation executable has an empty shebang")
    if Path(command[0]).name == "env":
        command = command[1:]
        if command[:1] == ["-S"]:
            command = shlex.split(" ".join(command[1:]))
        while command and command[0].startswith("-"):
            command.pop(0)
        if not command:
            raise ValueError("validation executable has an unresolved env shebang")
        resolved = shutil.which(command[0], path=os.environ.get("PATH"))
        if resolved is None:
            raise ValueError("validation interpreter is unavailable")
        interpreter = Path(resolved)
    else:
        interpreter = Path(command[0])
    interpreter = interpreter.resolve(strict=True)
    if not interpreter.name.lower().startswith(("python", "pypy")):
        raise ValueError("validation executable does not use a Python interpreter")
    return interpreter


def _installed_import_identity(
    interpreter: Path, worktree: Path, _import_roots: list[str],
) -> dict[str, Any]:
    """Hash the bounded complete path-based Python runtime environment."""

    output = subprocess.check_output(
        [
            str(interpreter), "-c", _RUNTIME_IDENTITY_PROBE,
            str(_RUNTIME_IDENTITY_MAX_FILES), str(_RUNTIME_IDENTITY_MAX_BYTES),
            str(worktree),
        ],
        cwd=worktree,
        text=True,
        encoding="utf-8",
        stderr=subprocess.DEVNULL,
        timeout=_RUNTIME_PROBE_TIMEOUT_SECONDS,
    )
    identity = json.loads(output)
    if (
        not isinstance(identity, dict)
        or identity.get("version") != 4
        or not isinstance(identity.get("interpreter"), str)
        or not isinstance(identity.get("distributions"), list)
        or not isinstance(identity.get("module_files_sha256"), str)
        or not isinstance(identity.get("runtime_paths"), list)
        or not isinstance(identity.get("baseline_files"), list)
    ):
        raise ValueError("invalid installed import identity")
    return identity


def _environment_identity() -> dict[str, Any]:
    selected = dict(os.environ)
    return {
        "version": 1,
        "names": sorted(selected),
        "sha256": _secret_digest(json.dumps(selected, sort_keys=True, separators=(",", ":"))),
    }


def _secret_digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validation_target(task_id: str, task_run: TaskRun, *, root: Path) -> dict[str, str] | None:
    """Capture the immutable branch pair immediately before final pytest runs."""

    if _git(task_run.worktree.resolve(), "status", "--porcelain").stdout.strip():
        return None
    if not _deliverable_commits(task_run):
        return None
    from cascade.board.store import read_doc
    from cascade.workspace.integration_worktree import integration_branch

    task = read_doc(task_id, root=root)
    if not task.meta.parent:
        return None
    source = _git(root, "rev-parse", "--verify", f"{task_run.branch}^{{commit}}", check=False)
    target = _git(
        root, "rev-parse", "--verify", f"{integration_branch('feature', task.meta.parent)}^{{commit}}",
        check=False,
    )
    if source.returncode != 0 or target.returncode != 0:
        return None
    if _git(task_run.worktree, "merge-base", "--is-ancestor", target.stdout.strip(), source.stdout.strip(), check=False).returncode:
        return None
    return {
        "task_id": task_id,
        "deliverable_sha": source.stdout.strip(),
        "feature_base_sha": target.stdout.strip(),
    }


def swe_commit(
    message: str,
    *,
    task_id: str,
    task_run: TaskRun,
    root: Path,
) -> str:
    """Commit scoped Task work, preserving additive recovery history; never push."""

    from cascade.task.execution import stage_activity

    with stage_activity(
        task_id, "git", root=root, source="cascade.task.git_tools.swe_commit",
        overlap_group="tool_command",
    ):
        return _swe_commit_impl(
            message, task_id=task_id, task_run=task_run, root=root,
        )


def _swe_commit_impl(
    message: str, *, task_id: str, task_run: TaskRun, root: Path,
) -> str:
    """Perform the guarded Git mutation inside the attributed stage."""

    repo = Path(root).resolve()
    _assert_task_run(task_id, task_run)
    wt = task_run.worktree.resolve()
    _assert_task_branch(task_id, wt)
    _assert_commit_paths_allowed(task_id, wt, board_root=repo)
    deliverable_commits = _deliverable_commits(task_run)
    count = len(deliverable_commits)
    _git(wt, "add", "-A")
    trailer = f"Cascade-Task: {task_id}"
    if count == 1 and deliverable_commits[0] == _git(wt, "rev-parse", "HEAD").stdout.strip() and _git(wt, "rev-parse", "--verify", "MERGE_HEAD", check=False).returncode != 0:
        existing = _git(wt, "log", "-1", "--format=%B").stdout.strip()
        commit_message = _with_task_trailer(existing or message, trailer)
        _git(wt, "commit", "--amend", "-m", commit_message)
    else:
        _git(wt, "commit", "-m", _with_task_trailer(message, trailer))
    sha = _git(wt, "rev-parse", "HEAD").stdout.strip()
    if not sha:
        raise GitError("commit succeeded but HEAD sha is empty")
    # Amending a deliverable changes the identity that validation attests to.
    # Do this at commit time so no old ready/queue record survives until a
    # later replay happens to notice it.
    from cascade.task.wiring import invalidate_validated_delivery

    invalidate_validated_delivery(task_id, root=repo)
    return sha


def _deliverable_commits(task_run: TaskRun) -> list[str]:
    """Find commits that changed implementation, ignoring board lifecycle commits."""

    wt = task_run.worktree.resolve()
    # One history walk instead of one diff-tree subprocess per commit.
    # Match diff-tree's default merge behavior. NULs delimit filenames,
    # including names with newlines and paths that resemble commit IDs.
    history = _git(
        wt, "log", "--reverse", "--no-merges", "--no-renames", "--no-show-signature",
        "--format=%x00%H", "--name-only", "-z", f"{task_run.base_sha}..HEAD",
    ).stdout
    commits: list[str] = []
    for entry in history.removeprefix("\0").split("\0\0"):
        sha, _, names = entry.partition("\0")
        if any(is_deliverable_path(name) for name in names.removeprefix("\n").split("\0")):
            commits.append(sha)
    return commits


def _with_task_trailer(message: str, trailer: str) -> str:
    # The task id is orchestration-owned metadata.  Strip any model-supplied
    # value before appending the canonical trailer so publication cannot end up
    # with duplicate or spoofed task identities.
    body = "\n".join(
        line for line in message.strip().splitlines() if not line.startswith("Cascade-Task:")
    ).rstrip()
    return f"{body}\n\n{trailer}"


def register_task_git_tools() -> None:
    """Register swe_run_tests and swe_commit on the task tool registry (idempotent)."""

    from cascade.task.registry import task_tools

    expected = ("swe_run_tests", "swe_commit")
    if all(name in task_tools() for name in expected):
        return
    register_task_tool("swe_run_tests", _swe_run_tests_tool)
    register_task_tool("swe_commit", _swe_commit_tool)


def _swe_run_tests_tool(
    *,
    task_id: str,
    root: Path,
    cmd: list[str] | None = None,
) -> dict[str, object]:
    run = get_task_run(task_id)
    if run is None:
        raise TaskToolDenied(f"no active task run for {task_id}")
    return swe_run_tests(task_id=task_id, task_run=run, root=root, cmd=cmd)


def _swe_commit_tool(message: str, *, task_id: str, root: Path) -> str:
    run = get_task_run(task_id)
    if run is None:
        raise TaskToolDenied(f"no active task run for {task_id}")
    return swe_commit(message, task_id=task_id, task_run=run, root=root)


def _validate_pytest_cmd(argv: list[str]) -> None:
    """Allow only pytest invocations; reject shell/git escape hatches."""

    if not argv:
        raise TaskToolDenied("empty test command")
    forbidden = frozenset({"git", "push", "-c"})
    for arg in argv:
        if arg in forbidden:
            raise TaskToolDenied(f"test command rejected: forbidden token {arg!r}")

    first = argv[0]
    if first == "pytest" or first.endswith("/pytest"):
        return
    if first in ("python", "python3") and len(argv) >= 3 and argv[1] == "-m" and argv[2] == "pytest":
        return
    raise TaskToolDenied("test command must invoke pytest only")


def _assert_task_run(task_id: str, task_run: TaskRun) -> None:
    if task_run.task_id != task_id:
        raise TaskToolDenied(
            f"task_run.task_id {task_run.task_id!r} != task_id {task_id!r}"
        )


def _assert_task_branch(task_id: str, worktree: Path) -> None:
    branch = _git(worktree, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    expected = f"task/{task_id}"
    if branch != expected:
        raise TaskToolDenied(
            f"commit refused: worktree on {branch!r}, expected {expected!r}"
        )


def _assert_commit_paths_allowed(
    task_id: str,
    worktree: Path,
    *,
    board_root: Path,
) -> None:
    for rel in _changed_paths(worktree):
        if not task_tool_guard(
            rel,
            "write",
            task_id=task_id,
            worktree_root=worktree,
            board_root=board_root,
        ):
            # A supervised merge may stage protected planning files from the
            # parent. Accept only byte-identical parent versions; the Task
            # still cannot author or resolve protected paths.
            merge = _git(worktree, "rev-parse", "--verify", "MERGE_HEAD", check=False)
            if merge.returncode == 0:
                parent = merge.stdout.strip()
                if (_git(worktree, "diff", "--quiet", parent, "--", rel, check=False).returncode == 0
                    and _git(worktree, "diff", "--cached", "--quiet", parent, "--", rel, check=False).returncode == 0):
                    continue
            raise TaskToolDenied(f"commit refused: path not allowed: {rel}")


def _changed_paths(worktree: Path) -> list[str]:
    result = _git(worktree, "status", "--porcelain", check=False)
    paths: list[str] = []
    for line in (result.stdout or "").splitlines():
        if len(line) < 4:
            continue
        entry = line[3:].strip()
        if " -> " in entry:
            entry = entry.split(" -> ", 1)[1].strip()
        if entry.startswith('"') and entry.endswith('"'):
            entry = entry[1:-1]
        if entry:
            paths.append(entry)
    return paths


def _output_summary(stdout: str, stderr: str) -> str:
    parts: list[str] = []
    if stdout:
        parts.append(stdout.rstrip())
    if stderr:
        parts.append(stderr.rstrip())
    combined = "\n".join(parts).strip()
    if len(combined) <= _OUTPUT_SUMMARY_LIMIT:
        return combined
    omitted = len(combined) - _OUTPUT_SUMMARY_LIMIT
    return combined[:_OUTPUT_SUMMARY_LIMIT] + f"\n... [{omitted} chars truncated]"


def _git(worktree: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    if args and args[0] == "push":
        raise GitError("git push is not allowed from task git tools")
    result = subprocess.run(
        ["git", *args],
        cwd=worktree,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise GitError(detail or f"git {' '.join(args)} failed")
    return result


def integrate_feature(*, task_id: str, task_run: TaskRun, root: Path) -> dict[str, object]:
    """Serialize the hold recheck with the integration merge."""

    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=root):
        return _integrate_feature(task_id=task_id, task_run=task_run, root=root)


def _integrate_feature(*, task_id: str, task_run: TaskRun, root: Path) -> dict[str, object]:
    """Integrate only the authoritative parent into the existing owned branch."""
    from cascade.board.store import read_doc
    _assert_task_run(task_id, task_run)
    wt = task_run.worktree.resolve()
    _assert_task_branch(task_id, wt)
    task = read_doc(task_id, root=root)
    if task.meta.status != "active" or not task.meta.parent:
        raise TaskToolDenied("integration requires an active Task and its parent")
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.workspace.architecture_review import ArchitectureProposalError

    try:
        require_lifecycle_review_gate(task_id, "integration", root=root)
    except ArchitectureProposalError as exc:
        raise TaskToolDenied(str(exc)) from exc
    if _git(wt, "status", "--porcelain").stdout.strip():
        return {"ok": False, "output": "Commit scoped edits or resolve the existing merge before integrating."}
    target = f"refs/heads/feat/{task.meta.parent}"
    result = _git(wt, "merge", "--no-edit", target, check=False)
    from cascade.task.wiring import invalidate_validated_delivery
    invalidate_validated_delivery(task_id, root=root)
    return {"ok": result.returncode == 0, "output": _output_summary(result.stdout, result.stderr),
            "owner": task_id, "supervisor": task.meta.parent, "target": target,
            "conflict_paths": _git(wt, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()}
