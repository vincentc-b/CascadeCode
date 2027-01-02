"""Focused source, process and real pinned audit evidence checks."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from cascade.workspace import ui_audit as audit
from cascade.workspace.types import ProjectContext


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "target"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Test", "-c",
                    "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "fixture"], check=True)
    (root / "ui").mkdir()
    (root / "PRODUCT.md").write_text("# Product\n\n<!-- impeccable:product-schema 1 -->\n\n## Platform\n\nweb\n")
    (root / "ui/UI-DESIGN.md").write_text("# Fixture\n\n## Overview\n\nVISUAL_MARKER\n")
    (root / "ui/index.html").write_text("<main>Review</main>")
    (root / "ui/clean.css").write_text("main { color: black; }")
    (root / "ui/warning.css").write_text(".card { border-radius: 8px; border-left: 4px solid blue; }")
    tracking = tmp_path / "tracking"
    tracking.mkdir()
    return ProjectContext.split(root, tracking, architecture_destination="tracking")


@pytest.fixture
def pins():
    # Respect explicit Epic-local fixtures, otherwise use the project pins.
    common = subprocess.check_output(["git", "rev-parse", "--path-format=absolute",
                                      "--git-common-dir"], text=True).strip()
    archive, engine = audit.project_tool_paths(Path(common).parent)
    archive = Path(os.environ.get("CASCADE_UI_AUDIT_ARCHIVE", archive))
    engine = Path(os.environ.get("CASCADE_UI_AUDIT_ENGINE", engine))
    if not archive.is_file() or not engine.is_file():
        pytest.skip("approved local Impeccable inputs unavailable")
    return archive, engine


def invoke(project, tmp_path, pins, name="evidence.json", **overrides):
    archive, engine = pins
    args = dict(surface="ui/index.html", visual_path="ui/UI-DESIGN.md",
                scan_paths=["ui/clean.css", "ui/warning.css"], archive=archive, engine=engine,
                output=tmp_path / name, context_marker="VISUAL_MARKER", lookup_expected="VISUAL_MARKER")
    args.update(overrides)
    result = audit.run_ui_audit(project, **args)
    assert json.loads((tmp_path / name).read_text())["run_id"] == result["run_id"]
    return result


def test_source_inventory(project):
    root = project.target.root
    (root / "ui/vendor").mkdir()
    (root / "ui/vendor/third.js").write_text("vendor")
    (root / "ui/generated").mkdir()
    (root / "ui/generated/output.html").write_text("generated")
    (root / "ui/alias.css").symlink_to(root / "ui/clean.css")
    (root / "ui/large.css").write_bytes(b"x" * (audit.MAX_SOURCE_BYTES + 1))
    rows = {row["path"]: row for row in audit.select_sources(project, ["ui", "../escape", "."])}
    assert rows["ui/vendor"]["status"] == rows["ui/generated"]["status"] == "excluded"
    assert rows["ui/UI-DESIGN.md"]["status"] == "unsupported"
    assert rows["ui/alias.css"]["reason"] == "symlink_alias"
    assert rows["ui/large.css"]["reason"] == "source_size_limit"
    assert rows["../escape"]["status"] == rows["."]["status"] == "refused"
    assert rows["ui/clean.css"]["sha256"] == hashlib.sha256((root / "ui/clean.css").read_bytes()).hexdigest()


def test_bounded_processes(tmp_path):
    def run(code, **kwargs):
        return audit.run_bounded_command([sys.executable, "-c", code], cwd=tmp_path,
                                         env={}, **kwargs)

    assert run("print('ok')")["stdout"] == "ok\n"
    assert run("raise SystemExit(7)")["exit_code"] == 7
    result = run("import time; time.sleep(10)", timeout=0.1)
    assert result["status"] == "timeout"
    assert result["duration_seconds"] < 2
    result = run("import sys; sys.stderr.write('x' * 100000)", output_limit=100)
    assert result["status"] == "output_limit"
    assert result["limited_stream"] == "stderr"
    assert len(result["stderr"]) == 100
    assert run("print('too late')", deadline=time.monotonic() - 1)["status"] == "attempt_timeout"
    assert audit.run_bounded_command([str(tmp_path / "absent")], cwd=tmp_path, env={})["status"] == "spawn_or_io_error"


def test_missing_inputs_and_immutable_evidence(project, tmp_path):
    result = invoke(project, tmp_path, (tmp_path / "archive", tmp_path / "engine"))
    assert not result["complete"]
    assert "missing_or_relative_pin" in result["errors"][0]
    original = (tmp_path / "evidence.json").read_bytes()
    with pytest.raises(FileExistsError):
        invoke(project, tmp_path, (tmp_path / "archive", tmp_path / "engine"))
    assert (tmp_path / "evidence.json").read_bytes() == original
    (project.target.root / "PRODUCT.md").unlink()
    result = invoke(project, tmp_path, (tmp_path / "archive", tmp_path / "engine"), "missing.json")
    assert not result["complete"]
    assert "context_input" in result["errors"][0]


def test_project_tools_select_target_pins_without_installing(project, tmp_path):
    target = project.target.root
    archive, engine = audit.project_tool_paths(target)
    assert archive.parent == engine.parent
    assert archive.is_relative_to(target / ".cascade" / "tools")
    output = tmp_path / "result.json"
    args = [
        "--target-root", str(target), "--tracking-root", str(project.tracking.root),
        "--project-tools", "--output", str(output), "--scan", "ui/clean.css",
        "--surface", "ui/index.html", "--visual-path", "ui/UI-DESIGN.md",
        "--context-marker", "VISUAL_MARKER", "--lookup-expected", "VISUAL_MARKER",
    ]
    assert audit.main(args) == 1
    result = json.loads(output.read_text())
    assert result["dependencies"]["dep_impeccable_skill"]["path"] == str(archive)
    assert not archive.parent.exists()
    with pytest.raises(SystemExit, match="2"):
        audit.main([*args, "--engine", str(engine)])
    archive.parent.parent.mkdir(parents=True)
    archive.parent.symlink_to(project.tracking.root, target_is_directory=True)
    with pytest.raises(SystemExit, match="2"):
        audit.main(args)


def test_real_pins_findings_and_fresh_rerun(project, tmp_path, pins):
    first = invoke(project, tmp_path, pins)
    assert first["complete"], first["errors"]
    assert first["coverage"]["attempted"] == 2
    assert any(item["antipattern"] == "side-tab" for item in first["findings"])
    assert any(item["exit_code"] == 2 for item in first["commands"])
    assert not Path(first["context"]["resolved"]["projectRoot"]).exists()
    original = (tmp_path / "evidence.json").read_bytes()
    (project.target.root / "ui/warning.css").write_text("main { color: black; }")
    second = invoke(project, tmp_path, pins, "fresh.json")
    assert second["complete"] and not second["findings"]
    assert second["sources"] != first["sources"]
    assert second["run_id"] != first["run_id"]
    assert (tmp_path / "evidence.json").read_bytes() == original


def test_failed_partial_and_interrupted_attempts(project, tmp_path, pins, monkeypatch):
    real = audit.run_bounded_command

    def with_detector_fault(argv, **kwargs):
        result = real(argv, **kwargs)
        if "detect" in argv:
            if str(argv[-1]).endswith("clean.css"):
                result.update(status="ok", exit_code=0, stdout="")
            else:
                result.update(status="ok", exit_code=7, stdout="")
        return result

    monkeypatch.setattr(audit, "run_bounded_command", with_detector_fault)
    malformed = invoke(project, tmp_path, pins)
    assert not malformed["complete"]
    assert {row["detector_status"] for row in malformed["sources"]} == {"malformed_output", "failed_command"}

    def interrupt(argv, **kwargs):
        if "detect" in argv:
            raise KeyboardInterrupt
        return real(argv, **kwargs)

    monkeypatch.setattr(audit, "run_bounded_command", interrupt)
    interrupted = invoke(project, tmp_path, pins, "interrupted.json")
    assert interrupted["status"] == "interrupted"
    assert not interrupted["complete"]
    assert not Path(interrupted["context"]["resolved"]["projectRoot"]).exists()

    def change_source(argv, **kwargs):
        result = real(argv, **kwargs)
        if "detect" in argv:
            (project.target.root / "ui/warning.css").write_text("main { color: red; }")
        return result

    monkeypatch.setattr(audit, "run_bounded_command", change_source)
    changed = invoke(project, tmp_path, pins, "changed.json")
    assert not changed["complete"]
    assert "changed_source_inventory" in changed["errors"]


def test_actual_diagnostic_and_unsupported_scope(project, tmp_path, pins):
    root = project.target.root
    (root / "ui/index.html").write_text(
        '<link rel="stylesheet" href="absent.css"><main>Review</main>'
    )
    (root / "ui/template.jinja").write_text("{{ body }}")
    result = invoke(project, tmp_path, pins, scan_paths=["ui/index.html", "ui/template.jinja"])
    assert not result["complete"]
    assert result["coverage"]["unsupported"] == 1
    rows = {row["path"]: row for row in result["sources"]}
    assert rows["ui/index.html"]["detector_status"] == "diagnostic_coverage_gap"
    command = result["commands"][rows["ui/index.html"]["command_index"]]
    assert "could not read linked stylesheet" in command["stderr"]
