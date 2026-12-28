"""Runtime-path observation for reusable supervised pytest checks."""

from __future__ import annotations

import atexit
import importlib.metadata
import json
import os
import sys
import sysconfig
from pathlib import Path

_REPORT_ENV = "CASCADE_VALIDATION_RUNTIME_REPORT"
_PATHS_ENV = "CASCADE_VALIDATION_RUNTIME_PATHS"
_WORKTREE_ENV = "CASCADE_VALIDATION_WORKTREE"
_ROOT_PID_ENV = "CASCADE_VALIDATION_ROOT_PID"
_PROCESS_ESCAPE_ENV = "CASCADE_VALIDATION_PROCESS_ESCAPE"
_unknown_paths: set[str] = set()
_observed_origins: set[str] = set()
_executed_origins: set[str] = set()
_read_origins: set[str] = set()
_process_events: set[str] = set()
_observer_installed = False
_ORIGIN_LIMIT = 100_000

_PROCESS_EVENTS = {
    "os.exec",
    "os.fork",
    "os.forkpty",
    "os.posix_spawn",
    "os.system",
    "pty.spawn",
    "subprocess.Popen",
}


def _resolved_path(value: object, worktree: Path) -> Path | None:
    if not isinstance(value, str):
        return None
    try:
        return (Path(value) if value else worktree).resolve()
    except OSError:
        return None


def _remember_executed_origin(value: object) -> None:
    """Bound executable path evidence collected by the audit hook."""

    if not isinstance(value, str) or not value or value.startswith("<"):
        return
    path = _resolved_path(value, Path(os.environ[_WORKTREE_ENV]).resolve())
    if path is None or str(path) in _executed_origins:
        return
    if len(_executed_origins) >= _ORIGIN_LIMIT:
        _unknown_paths.add("runtime-origin-limit-exceeded")
        return
    _executed_origins.add(str(path))


def _remember_read_origin(value: object) -> None:
    """Bound readable filesystem inputs without guessing from suffixes."""

    if not isinstance(value, (str, bytes, os.PathLike)):
        return
    try:
        path = Path(value).resolve()
    except (OSError, TypeError, ValueError):
        _unknown_paths.add("unresolved-readable-input")
        return
    try:
        if not path.is_file():
            return
    except OSError:
        _unknown_paths.add("unresolved-readable-input")
        return
    rendered = str(path)
    if rendered in _read_origins:
        return
    if len(_read_origins) >= _ORIGIN_LIMIT:
        _unknown_paths.add("runtime-read-limit-exceeded")
        return
    _read_origins.add(rendered)


def _observe_runtime(event: str, _args: tuple[object, ...]) -> None:
    """Remember executed code and refuse unobserved descendant boundaries."""

    if event in _PROCESS_EVENTS:
        _process_events.add(event)
        os.environ[_PROCESS_ESCAPE_ENV] = "1"
        return
    if event == "exec" and _args:
        _remember_executed_origin(getattr(_args[0], "co_filename", None))
        return
    if event == "compile" and len(_args) > 1:
        _remember_executed_origin(_args[1])
        return
    if event == "open" and _args:
        value = _args[0]
        mode = _args[1] if len(_args) > 1 else None
        flags = _args[2] if len(_args) > 2 else None
        readable = not (
            isinstance(mode, str)
            and any(marker in mode for marker in ("w", "a", "x"))
            and "+" not in mode
        )
        if mode is None and isinstance(flags, int):
            readable = flags & os.O_ACCMODE != os.O_WRONLY
        if readable:
            _remember_read_origin(value)
        return
    if event != "import":
        return
    if len(_args) > 1 and isinstance(_args[1], str) and _args[1]:
        _observed_origins.add(_args[1])
    worktree = Path(os.environ[_WORKTREE_ENV]).resolve()
    control_root = Path(os.environ["CASCADE_VALIDATION_CONTROL_ROOT"]).resolve()
    admitted = {
        Path(value).resolve()
        for value in json.loads(os.environ[_PATHS_ENV])
        if isinstance(value, str)
    }
    for value in sys.path:
        path = _resolved_path(value, worktree)
        if (
            path is None or path in admitted or path == worktree
            or worktree in path.parents or path == control_root
            or control_root in path.parents
        ):
            continue
        _unknown_paths.add(str(path))


def _write_report() -> None:
    report = os.environ.get(_REPORT_ENV)
    if not report:
        return
    worktree = Path(os.environ[_WORKTREE_ENV]).resolve()
    control_root = Path(os.environ["CASCADE_VALIDATION_CONTROL_ROOT"]).resolve()
    stdlib = Path(sysconfig.get_path("stdlib")).resolve()
    site_roots = {
        Path(sysconfig.get_path(name)).resolve() for name in ("purelib", "platlib")
    }
    allowed_files: set[Path] = set()
    allowed_files.update(
        Path(value).resolve()
        for value in json.loads(os.environ.get("CASCADE_VALIDATION_BASELINE_FILES", "[]"))
        if isinstance(value, str)
    )
    allowed_distributions = json.loads(
        os.environ.get("CASCADE_VALIDATION_DISTRIBUTIONS", "[]")
    )
    worktree_origins: set[str] = set()
    for name in allowed_distributions:
        try:
            distribution = importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            _unknown_paths.add(f"missing-distribution:{name}")
            continue
        for relative in distribution.files or ():
            allowed_files.add(Path(distribution.locate_file(relative)).resolve())
    for module in tuple(sys.modules.values()):
        origin = getattr(module, "__file__", None) if module is not None else None
        if isinstance(origin, str) and origin:
            _observed_origins.add(origin)
    for origin in _observed_origins | _executed_origins | _read_origins:
        path_origin = _resolved_path(origin, worktree)
        if path_origin is None:
            continue
        in_worktree = path_origin == worktree or worktree in path_origin.parents
        in_control = path_origin == control_root or control_root in path_origin.parents
        in_stdlib = (
            (path_origin == stdlib or stdlib in path_origin.parents)
            and not any(path_origin == root or root in path_origin.parents for root in site_roots)
        )
        if in_worktree:
            worktree_origins.add(str(path_origin))
        elif not in_control and not in_stdlib and path_origin not in allowed_files:
            _unknown_paths.add(str(path_origin))
    path = Path(report)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps({
            "version": 5,
            "unknown_paths": sorted(_unknown_paths),
            "worktree_origins": sorted(worktree_origins),
            "executed_origins": sorted(_executed_origins),
            "read_origins": sorted(_read_origins),
            "process_events": sorted(_process_events),
        }),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _install_observer() -> None:
    """Install the irreversible observer when Python imports sitecustomize."""

    global _observer_installed
    if _observer_installed:
        return
    if not all(os.environ.get(name) for name in (_REPORT_ENV, _PATHS_ENV, _WORKTREE_ENV)):
        return
    root_pid = os.environ.setdefault(_ROOT_PID_ENV, str(os.getpid()))
    if root_pid != str(os.getpid()) or os.environ.get(_PROCESS_ESCAPE_ENV):
        return
    sys.addaudithook(_observe_runtime)
    atexit.register(_write_report)
    _observer_installed = True


def pytest_configure() -> None:
    """Retain idempotent pytest-plugin compatibility for direct loading."""

    _install_observer()


_install_observer()

