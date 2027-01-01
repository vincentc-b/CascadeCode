"""Explicit, advisory static UI evidence using the approved native Linux engine."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import selectors
import signal
import subprocess
import tarfile
import tempfile
import time
import uuid
from pathlib import Path

from cascade.workspace.errors import WorkspaceError
from cascade.workspace.integration_worktree import locate_trunk
from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import (
    resolve_visual_context,
    stage_visual_context,
)

ADAPTER_VERSION = "1.1.0"
ARCHIVE_SHA256 = "58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73"
ENGINE_SHA256 = "0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8"
UPSTREAM = "cd6468b3fa292d0c1625ebf275e0221d14858b77"
SKILL_VERSION = "4.13.16"
ENGINE_VERSION = "0.1.51"
PROCESS_SECONDS = 30
ATTEMPT_SECONDS = 180
STREAM_BYTES = 32 * 1024
MAX_SOURCES = 128
MAX_ENTRIES = 512
MAX_SOURCE_BYTES = 512 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
SOURCE_SUFFIXES = {".html", ".htm", ".css", ".js"}
EXCLUDED_DIRS = {"vendor", "vendors", "node_modules", "dist", "build", "generated", "__pycache__"}


class AuditError(Exception):
    """An incomplete or refused audit attempt."""


def project_tool_paths(target: Path) -> tuple[Path, Path]:
    """Stable, versioned destinations for new project-scoped declarations."""
    folder = (
        locate_trunk(target) / ".cascade" / "tools" / "impeccable"
        / f"{SKILL_VERSION}-{ENGINE_VERSION}-linux-x86_64"
    )
    paths = folder / "impeccable-source.tar.gz", folder / "impeccable"
    if any(path.resolve() != path for path in paths):
        raise AuditError("project tool paths must not contain symbolic links")
    return paths


def planning_tool_paths(target: Path) -> tuple[Path, Path] | None:
    """Only suggest shared pins to projects that adopted this adapter."""
    guide = target / "skills/ui-design/SKILL.md"
    try:
        if not guide.is_file() or guide.resolve() != guide:
            return None
        with guide.open("rb") as stream:
            text = stream.read(64 * 1024)
        if not all(value.encode() in text for value in (
            f"  version: {ADAPTER_VERSION}\n", ARCHIVE_SHA256, ENGINE_SHA256
        )):
            return None
        return project_tool_paths(target)
    except (OSError, RuntimeError, AuditError):
        return None


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _deadline_check(deadline: float) -> None:
    if time.monotonic() >= deadline:
        raise AuditError("attempt_timeout")


def select_sources(project: ProjectContext, scan_paths, *, exclusions=(), deadline=float("inf")):
    """Inventory only declared product-relative files/directories, without aliases."""
    root = project.target.root
    rows = {}
    excluded = {Path(path) for path in exclusions}
    total = 0
    selected_count = 0
    visited = 0

    def visit(relative):
        nonlocal total, selected_count, visited
        _deadline_check(deadline)
        if str(relative) in rows:
            return
        visited += 1
        if visited > MAX_ENTRIES:
            raise AuditError("source_inventory_limit")
        path = root / relative
        reason = None
        status = "excluded"
        if relative.is_absolute() or not relative.parts or ".." in relative.parts:
            reason, status = "unconfined_or_repository_root", "refused"
        elif any(part.startswith(".") or part.casefold() in EXCLUDED_DIRS
                 for part in relative.parts):
            reason = "vendor_generated_or_hidden"
        elif any(relative == item or item in relative.parents for item in excluded):
            reason = "declared_exclusion"
        elif any((root / ancestor).is_symlink()
                 for ancestor in (relative, *relative.parents)):
            reason, status = "symlink_alias", "refused"
        elif path.is_dir():
            # Bound traversal as well as the number of selected sources.
            for child in path.iterdir():
                visit(child.relative_to(root))
            return
        elif not path.is_file() or path.stat().st_nlink != 1:
            reason, status = "missing_nonregular_or_aliased", "refused"
        elif path.suffix.lower() not in SOURCE_SUFFIXES:
            reason, status = "unsupported_type", "unsupported"
        elif path.stat().st_size > MAX_SOURCE_BYTES:
            reason, status = "source_size_limit", "refused"
        else:
            size = path.stat().st_size
            if selected_count >= MAX_SOURCES or total + size > MAX_TOTAL_BYTES:
                reason, status = "source_count_or_total_size_limit", "refused"
            else:
                total += size
                selected_count += 1
                rows[str(relative)] = {"path": str(relative), "status": "selected",
                                       "size": size, "sha256": _digest(path)}
                return
        rows[str(relative)] = {"path": str(relative), "status": status, "reason": reason}

    try:
        for path in scan_paths:
            visit(Path(path))
    except AuditError as exc:
        rows["<inventory>"] = {"path": "<inventory>", "status": "refused", "reason": str(exc)}
    return [rows[key] for key in sorted(rows)]


def run_bounded_command(argv, *, cwd: Path, env: dict, timeout=PROCESS_SECONDS,
                        output_limit=STREAM_BYTES, deadline=float("inf")) -> dict:
    """Capture two bounded streams and terminate the process group on failure."""
    if timeout <= 0 or output_limit <= 0:
        raise ValueError("command bounds must be positive")
    started = time.monotonic()
    end = min(started + min(timeout, PROCESS_SECONDS), deadline)
    limit = min(output_limit, STREAM_BYTES)
    result = {"argv": list(map(str, argv)), "cwd": str(cwd), "status": "ok", "exit_code": None}
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    process = None
    try:
        if started >= end:
            result["status"] = "attempt_timeout"
        else:
            process = subprocess.Popen(result["argv"], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       start_new_session=True)
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ, "stdout")
                selector.register(process.stderr, selectors.EVENT_READ, "stderr")
                while selector.get_map():
                    remaining = end - time.monotonic()
                    if remaining <= 0:
                        result["status"] = "attempt_timeout" if end == deadline else "timeout"
                        break
                    for key, _ in selector.select(remaining):
                        chunk = os.read(key.fd, 8192)
                        if not chunk:
                            selector.unregister(key.fileobj)
                            continue
                        buffer = streams[key.data]
                        available = limit - len(buffer)
                        buffer.extend(chunk[:available])
                        if len(chunk) > available:
                            result.update(status="output_limit", limited_stream=key.data)
                            break
                    if result["status"] != "ok":
                        break
            if result["status"] == "ok":
                try:
                    process.wait(timeout=max(0, end - time.monotonic()))
                except subprocess.TimeoutExpired:
                    result["status"] = "attempt_timeout" if end == deadline else "timeout"
    except KeyboardInterrupt:
        result["status"] = "interrupted"
    except OSError as exc:
        result.update(status="spawn_or_io_error", error=str(exc))
    finally:
        if process is not None:
            if result["status"] != "ok":
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            result["exit_code"] = process.wait()
            process.stdout.close()
            process.stderr.close()
    for name, buffer in streams.items():
        try:
            result[name] = buffer.decode("utf-8")
        except UnicodeDecodeError:
            result[name] = buffer.decode("utf-8", errors="replace")
            if result["status"] == "ok":
                result["status"] = "invalid_utf8"
    result["duration_seconds"] = round(time.monotonic() - started, 6)
    return result


def _verify_pins(archive, engine, evidence):
    for name, path, expected in (
        ("dep_impeccable_skill", archive, ARCHIVE_SHA256),
        ("dep_impeccable_engine", engine, ENGINE_SHA256),
    ):
        record = {"path": str(path), "expected_sha256": expected}
        evidence[name] = record
        if not path.is_absolute() or not path.is_file() or path.is_symlink():
            raise AuditError(f"missing_or_relative_pin: {name}")
        if path.stat().st_size > 64 * 1024 * 1024:
            raise AuditError(f"oversized_pin: {name}")
        record["sha256"] = _digest(path)
        if record["sha256"] != expected:
            raise AuditError(f"pin_mismatch: {name}")
    prefix = f"impeccable-{UPSTREAM}/"
    skill = prefix + ".agents/skills/impeccable/"
    with tarfile.open(archive, "r:gz") as bundle:
        version = bundle.extractfile(prefix + "ENGINE_VERSION").read().decode().strip()
        skill_text = bundle.extractfile(skill + "SKILL.md").read()
        if version != ENGINE_VERSION or not re.search(
            rb"(?m)^  version: " + SKILL_VERSION.encode().replace(b".", rb"\.") + rb"$", skill_text
        ):
            raise AuditError("archive_metadata_mismatch")
        evidence["engine_version_in_archive"] = version
        evidence["skill_version"] = SKILL_VERSION
        evidence["upstream_revision"] = UPSTREAM
        evidence["guidance_sha256"] = {
            name: hashlib.sha256(bundle.extractfile(skill + name).read()).hexdigest()
            for name in ("SKILL.md", "reference/critique.md", "reference/critique-rubric.md", "reference/audit.md")
        }


def _private_env(cwd):
    env = {"PATH": os.environ["PATH"], "IMPECCABLE_OFFLINE": "1",
           "IMPECCABLE_NO_TELEMETRY": "1", "IMPECCABLE_NO_UPDATE_CHECK": "1"}
    for variable in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        directory = cwd / ".audit-private" / variable
        directory.mkdir(parents=True)
        env[variable] = str(directory)
    return env


def _verify_context(result, staged, marker, visual_text):
    stdout = result["stdout"]
    resolved, = [json.loads(line.removeprefix("RESOLVED_CONTEXT: "))
                 for line in stdout.splitlines() if line.startswith("RESOLVED_CONTEXT: ")]
    if not isinstance(resolved, dict):
        raise AuditError("malformed_resolved_context")
    expected = {"targetPath": str(staged.target), "targetExists": True,
                "projectRoot": str(staged.cwd), "productPath": "PRODUCT.md", "designPath": "DESIGN.md"}
    if any(resolved.get(key) != value for key, value in expected.items()):
        raise AuditError("resolved_context_mismatch")
    if not marker or marker not in visual_text or marker not in stdout:
        raise AuditError("visual_marker_mismatch")
    diagnostics = []
    for line in stdout.splitlines():
        if line.startswith("CONTEXT_STALE: "):
            diagnostic, _ = json.JSONDecoder().raw_decode(line.removeprefix("CONTEXT_STALE: "))
            diagnostics.extend(diagnostic)
    if any(item != {"id": "design-md-dead-path", "path": "DESIGN.md"} for item in diagnostics):
        raise AuditError("unexpected_context_diagnostic")
    if any(line.startswith(("NO_PRODUCT_MD:", "WORLD_DISCOVERY_REQUIRED:"))
           for line in stdout.splitlines()):
        raise AuditError("missing_context")
    return {"resolved": resolved, "diagnostics": diagnostics, "marker": marker}


def _reject_json_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def _detector_result(command, path, staged):
    if command["status"] != "ok":
        return command["status"], []
    if command["exit_code"] not in (0, 2):
        return "failed_command", []
    try:
        findings = json.loads(command["stdout"], parse_constant=_reject_json_constant)
        if not isinstance(findings, list) or bool(findings) != (command["exit_code"] == 2):
            raise ValueError("unexpected findings or exit")
        for finding in findings:
            if (not isinstance(finding, dict)
                    or not all(isinstance(finding.get(key), str) and finding[key]
                               for key in ("antipattern", "severity", "file", "description"))
                    or type(finding.get("line")) is not int or finding["line"] < 1
                    or Path(finding["file"]) != staged.cwd / path):
                raise ValueError("invalid finding")
            finding["file"] = path
    except (ValueError, TypeError):
        return "malformed_output", []
    if command["stderr"].strip():
        return "diagnostic_coverage_gap", findings
    return ("findings" if findings else "no_findings"), findings


def _write_evidence(output, evidence):
    """Publish atomically without replacing another run's evidence."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(evidence, stream, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            os.link(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def run_ui_audit(
    project: ProjectContext, *, surface, visual_path, scan_paths, archive, engine,
    output, context_marker, lookup_expected, token_paths=(), exclusions=(), lookup_terms=("overview",),
) -> dict:
    """Run a fresh explicit scan and publish one immutable advisory evidence artifact."""
    started = time.monotonic()
    deadline = started + ATTEMPT_SECONDS
    root = project.target.root
    archive, engine, output = map(Path, (archive, engine, output))
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"evidence destination already exists: {output}")
    if not output.parent.is_dir():
        raise ValueError("evidence parent must be an existing authorized artifact directory")
    scan_paths, token_paths, exclusions, lookup_terms = (
        tuple(map(str, paths)) for paths in (scan_paths, token_paths, exclusions, lookup_terms)
    )
    evidence = {
        "schema_version": 1, "run_id": uuid.uuid4().hex, "advisory": True,
        "adapter_version": ADAPTER_VERSION, "runner_sha256": _digest(Path(__file__)),
        "complete": False, "status": "incomplete", "errors": [], "commands": [],
        "target_root": str(root), "tracking_root": str(project.tracking.root),
        "architecture_destination": project.architecture_destination,
        "scope": {"surface": str(surface), "visual": str(visual_path), "product": "PRODUCT.md",
                  "scan_paths": scan_paths, "tokens": token_paths, "exclusions": exclusions,
                  "lookup_terms": lookup_terms},
        "dependencies": {}, "sources": [], "input_sha256": {}, "findings": [],
        "limits": {"process_seconds": PROCESS_SECONDS, "attempt_seconds": ATTEMPT_SECONDS,
                   "stream_bytes": STREAM_BYTES, "sources": MAX_SOURCES, "entries": MAX_ENTRIES,
                   "source_bytes": MAX_SOURCE_BYTES, "total_source_bytes": MAX_TOTAL_BYTES},
        "limitations": ["Static rule coverage only; JavaScript DOM behavior is unverified.",
                        "Server-rendered template and linked CSS coverage can be incomplete.",
                        "Browser review, agent critique and technical audit are separate evidence.",
                        "Local Linux pilot; package review acquisition_incomplete is informational."],
    }

    def command(argv, cwd, env, purpose):
        result = run_bounded_command(argv, cwd=cwd, env=env, deadline=deadline)
        result["purpose"] = purpose
        result["cwd_role"] = "target" if cwd == root else "private_stage"
        evidence["commands"].append(result)
        if result["status"] == "interrupted":
            raise KeyboardInterrupt
        return result

    def require_success(result):
        if result["status"] != "ok" or result["exit_code"] != 0 or result["stderr"].strip():
            raise AuditError(f"{result['purpose']}: {result['status']} exit={result['exit_code']}")

    def revision():
        env = {"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
        result = command(["git", "rev-parse", "HEAD"], root, env, "revision")
        require_success(result)
        return result["stdout"].strip()

    inputs = {"PRODUCT.md", str(visual_path), str(surface), *token_paths}

    def check_context_inputs():
        # Resolve reads the documents, so bound their sizes and reject aliases first.
        if len(inputs) > MAX_SOURCES:
            raise AuditError("context_input_count_limit")
        context_bytes = 0
        for path in inputs:
            _deadline_check(deadline)
            relative = Path(path)
            candidate = root / relative
            if (relative.is_absolute() or ".." in relative.parts
                    or any(part.startswith(".") or part.casefold() in EXCLUDED_DIRS
                           for part in relative.parts)
                    or any(relative == Path(item) or Path(item) in relative.parents for item in exclusions)
                    or any((root / ancestor).is_symlink() for ancestor in (relative, *relative.parents))
                    or not candidate.is_file() or candidate.stat().st_size > MAX_SOURCE_BYTES):
                raise AuditError(f"invalid_or_oversized_context_input: {path}")
            context_bytes += candidate.stat().st_size
            if context_bytes > MAX_TOTAL_BYTES:
                raise AuditError("context_input_total_size_limit")

    try:
        evidence["source_revision"] = revision()
        check_context_inputs()
        context = resolve_visual_context(project, surface, visual_path)
        sources = select_sources(project, scan_paths, exclusions=exclusions, deadline=deadline)
        evidence["sources"] = sources
        selected = {row["path"]: row["sha256"] for row in sources if row["status"] == "selected"}
        if not selected:
            raise AuditError("no_supported_sources")
        with stage_visual_context(context, token_paths=token_paths) as staged:
            for path in sorted(inputs):
                original = root / path
                copy = (staged.product_path if original == context.product_path else
                        staged.design_path if original == context.visual_path else staged.cwd / path)
                digest = _digest(original)
                if _digest(copy) != digest:
                    raise AuditError(f"changed_source: {path}")
                evidence["input_sha256"][path] = digest
            for path, digest in selected.items():
                _deadline_check(deadline)
                destination = staged.cwd / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                with (root / path).open("rb") as stream:
                    data = stream.read(MAX_SOURCE_BYTES + 1)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise AuditError(f"changed_source: {path}")
                if destination.exists() and destination.read_bytes() != data:
                    raise AuditError(f"staged_path_collision: {path}")
                destination.write_bytes(data)
            _verify_pins(archive, engine, evidence["dependencies"])
            env = _private_env(staged.cwd)
            result = command([engine, "--version"], staged.cwd, env, "engine_version")
            require_success(result)
            if result["stdout"].strip() != ENGINE_VERSION + "+engine":
                raise AuditError("engine_version_mismatch")
            result = command([engine, "context", "--target", staged.target, "--command", "critique"],
                             staged.cwd, env, "context")
            require_success(result)
            evidence["context"] = _verify_context(result, staged, context_marker, staged.design_path.read_text())
            result = command([engine, "design-lookup", "--target", staged.target, *lookup_terms],
                             staged.cwd, env, "design_lookup")
            require_success(result)
            if not lookup_expected or lookup_expected not in result["stdout"]:
                raise AuditError("lookup_mismatch")
            evidence["lookup_expected"] = lookup_expected
            for row in sources:
                if row["status"] != "selected":
                    continue
                _deadline_check(deadline)
                path = row["path"]
                row["command_index"] = len(evidence["commands"])
                row["detector_status"] = "incomplete"
                result = command([engine, "detect", "--json", "--no-config", staged.cwd / path],
                                 staged.cwd, env, "detect")
                row["detector_status"], findings = _detector_result(result, path, staged)
                evidence["findings"].extend(findings)
                if result["status"] == "attempt_timeout":
                    raise AuditError("attempt_timeout")
        check_context_inputs()
        if resolve_visual_context(project, surface, visual_path) != context:
            raise AuditError("changed_context")
        if select_sources(project, scan_paths, exclusions=exclusions, deadline=deadline) != [
            {key: value for key, value in row.items() if key not in {"detector_status", "command_index"}}
            for row in sources
        ]:
            raise AuditError("changed_source_inventory")
        if any((root / path).resolve() != root / path or _digest(root / path) != digest
               for path, digest in evidence["input_sha256"].items()):
            raise AuditError("changed_context_input")
        if revision() != evidence["source_revision"]:
            raise AuditError("changed_source_revision")
        if _digest(archive) != ARCHIVE_SHA256 or _digest(engine) != ENGINE_SHA256:
            raise AuditError("changed_dependency")
        _deadline_check(deadline)
        evidence["complete"] = all(
            row["status"] == "excluded" or row.get("detector_status") in {"findings", "no_findings"}
            for row in sources
        )
        evidence["status"] = "complete" if evidence["complete"] else "coverage_incomplete"
    except KeyboardInterrupt:
        evidence["status"] = "interrupted"
    except (AuditError, WorkspaceError, OSError, ValueError, TypeError, KeyError, tarfile.TarError) as exc:
        evidence["errors"].append(str(exc))
    evidence["duration_seconds"] = round(time.monotonic() - started, 6)
    evidence["coverage"] = {
        "selected": sum(row["status"] == "selected" for row in evidence["sources"]),
        "attempted": sum("detector_status" in row for row in evidence["sources"]),
        "excluded": sum(row["status"] == "excluded" for row in evidence["sources"]),
        "unsupported": sum(row["status"] == "unsupported" for row in evidence["sources"]),
        "refused": sum(row["status"] == "refused" for row in evidence["sources"]),
        "valid_results": sum(row.get("detector_status") in {"findings", "no_findings", "diagnostic_coverage_gap"}
                             for row in evidence["sources"]),
    }
    _write_evidence(output, evidence)
    return evidence


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("target-root", "tracking-root", "surface", "visual-path",
                 "output", "context-marker", "lookup-expected"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--project-tools", action="store_true",
                        help="Use the project's pinned Impeccable files without installing anything")
    parser.add_argument("--archive")
    parser.add_argument("--engine")
    parser.add_argument("--architecture-destination", choices=("target", "tracking"), default="target")
    parser.add_argument("--scan", action="append", required=True)
    parser.add_argument("--token", action="append", default=[])
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--lookup-term", action="append", default=[])
    args = parser.parse_args(argv)
    if args.project_tools:
        if args.archive or args.engine:
            parser.error("--project-tools cannot be combined with --archive or --engine")
        try:
            args.archive, args.engine = project_tool_paths(Path(args.target_root))
        except (OSError, RuntimeError, AuditError) as exc:
            parser.error(str(exc))
    elif not (args.archive and args.engine):
        parser.error("specify --project-tools or both --archive and --engine")
    project = ProjectContext.split(Path(args.target_root), Path(args.tracking_root),
                                   architecture_destination=args.architecture_destination)
    # SIGTERM permits supervised cancellation to publish an interrupted artifact.
    previous = signal.signal(signal.SIGTERM, lambda *_: _interrupt())
    try:
        evidence = run_ui_audit(
            project, surface=args.surface, visual_path=args.visual_path, scan_paths=args.scan,
            archive=args.archive, engine=args.engine, output=args.output, token_paths=args.token,
            exclusions=args.exclude, context_marker=args.context_marker,
            lookup_expected=args.lookup_expected, lookup_terms=("overview", *args.lookup_term),
        )
    finally:
        signal.signal(signal.SIGTERM, previous)
    print(f"{evidence['status']}: {args.output}")
    return 0 if evidence["complete"] else 1


def _interrupt():
    raise KeyboardInterrupt


if __name__ == "__main__":
    raise SystemExit(main())
