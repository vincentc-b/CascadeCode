"""Product/architecture separation through the explicit visual context boundary."""

import hashlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from cascade.workspace.architecture import resolve_design_ownership
from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import (
    VisualContextError,
    resolve_visual_context,
    stage_visual_context,
    validate_visual_destination,
)

SURFACE = "ui/index.html"
VISUAL = "ui/UI-DESIGN.md"
TOKEN = "ui/styles/tokens.css"


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def _hashes(paths):
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


@pytest.fixture(params=["colocated", "split"])
def layout(tmp_path, request):
    target = tmp_path / "target"
    target.mkdir()
    tracking = tmp_path / "tracking"
    if request.param == "split":
        tracking.mkdir()
        project = ProjectContext.split(target, tracking, architecture_destination="tracking")
    else:
        project = ProjectContext.colocated(target)
    architecture = []
    for directory in (".", "ui"):
        owner = resolve_design_ownership(project, directory)
        architecture.append(_write(owner.design_path, f"ARCHITECTURE_SENTINEL {directory}"))
    architecture.append(project.design_ownership_path)
    _write(target / "PRODUCT.md", "# Product\n<!-- impeccable:product-schema 1 -->\n\n## Platform\n\nweb\n")
    _write(target / VISUAL, "# Visual\n\n## Overview\n\nVISUAL_MARKER\n\n## Colors\n\nTokens: `styles/tokens.css`.\n")
    _write(target / SURFACE, "<main>Review dependencies</main>")
    _write(target / TOKEN, ":root { --marker-token: #e8eaed; }")
    return project, architecture


def test_stage_candidate_and_restart_preserve_architecture(layout):
    project, architecture = layout
    root = project.target.root
    before = _hashes(architecture)
    context = resolve_visual_context(project, SURFACE, VISUAL)
    with pytest.raises(RuntimeError, match="interrupted"):
        with stage_visual_context(context, token_paths=[TOKEN]) as staged:
            assert staged.target == Path(SURFACE)
            assert (staged.cwd / staged.target).read_bytes() == context.surface.read_bytes()
            assert staged.design_path.read_bytes() == context.visual_path.read_bytes()
            assert staged.product_path.read_bytes() == context.product_path.read_bytes()
            assert (staged.cwd / "styles/tokens.css").read_bytes() == (root / TOKEN).read_bytes()
            assert (staged.cwd / TOKEN).is_file()
            assert not (staged.cwd / "ui/DESIGN.md").exists()
            staged.design_path.write_text("candidate discarded on interruption")
            _write(staged.cwd / ".impeccable/design.json", "private")
            raise RuntimeError("interrupted")
    assert not staged.cwd.exists()
    assert "VISUAL_MARKER" in context.visual_path.read_text()
    assert not (root / ".impeccable").exists()
    context.visual_path.write_text("# Refreshed visual")
    with stage_visual_context(context) as retry:
        assert retry.cwd != staged.cwd
        assert retry.design_path.read_text() == "# Refreshed visual"
        retry.design_path.write_text("# Reviewed candidate")
        # The actual write still uses the explicit, freshly validated destination.
        destination = validate_visual_destination(project, VISUAL)
        assert destination == context.visual_path
        destination.write_bytes(retry.design_path.read_bytes())
    assert not retry.cwd.exists()
    assert (root / VISUAL).read_text() == "# Reviewed candidate"
    assert _hashes(architecture) == before


def test_refuses_missing_ambiguous_and_aliased_inputs(layout):
    project, architecture = layout
    root = project.target.root
    before = _hashes(architecture)
    for path in ("DESIGN.md", "ui/DESIGN.md", "../tracking/DESIGN.md",
                 root / VISUAL, "ui/other.md", "ui/missing/UI-DESIGN.md",
                 "architecture/UI-DESIGN.md", architecture[0]):
        with pytest.raises(VisualContextError):
            validate_visual_destination(project, path)
    (root / "ui/alias").symlink_to(architecture[0].parent, target_is_directory=True)
    with pytest.raises(VisualContextError, match="symlink"):
        validate_visual_destination(project, "ui/alias/UI-DESIGN.md")
    (root / VISUAL).unlink()
    (root / VISUAL).symlink_to(architecture[0])
    with pytest.raises(VisualContextError, match="symlink"):
        resolve_visual_context(project, SURFACE, VISUAL)
    (root / VISUAL).unlink()
    (root / VISUAL).hardlink_to(architecture[0])
    with pytest.raises(VisualContextError, match="hard link"):
        resolve_visual_context(project, SURFACE, VISUAL)
    (root / VISUAL).unlink()
    with pytest.raises(VisualContextError, match="missing"):
        resolve_visual_context(project, SURFACE, VISUAL)
    _write(root / VISUAL, "")
    with pytest.raises(VisualContextError, match="empty"):
        resolve_visual_context(project, SURFACE, VISUAL)
    _write(root / VISUAL, "visual")
    for path in ("ui/ui-design.md", "product.md"):
        duplicate = _write(root / path, "ambiguous")
        with pytest.raises(VisualContextError, match="ambiguous"):
            resolve_visual_context(project, SURFACE, VISUAL)
        duplicate.unlink()
    for surface in ("ui", "ui/missing.html", "../outside", "PRODUCT.md", "ui/DESIGN.md"):
        with pytest.raises(VisualContextError):
            resolve_visual_context(project, surface, VISUAL)
    context = resolve_visual_context(project, SURFACE, VISUAL)
    for path in ("../outside.css", "ui/DESIGN.md", "ui/missing.css"):
        with pytest.raises(VisualContextError):
            with stage_visual_context(context, token_paths=[path]):
                pytest.fail("staged invalid token input")
    with stage_visual_context(context) as staged:
        # Rechecking the edit destination must refuse a changed alias.
        (root / VISUAL).unlink()
        (root / VISUAL).symlink_to(architecture[0])
        with pytest.raises(VisualContextError, match="symlink"):
            validate_visual_destination(project, VISUAL)
        assert staged.design_path.read_text() == "visual"
    (root / VISUAL).unlink()
    _write(root / VISUAL, "visual")
    (root / "PRODUCT.md").unlink()
    with pytest.raises(VisualContextError, match="missing"):
        with stage_visual_context(context):
            pytest.fail("staged missing input")
    assert _hashes(architecture) == before


def test_overlapping_layout_is_refused(tmp_path):
    tracking = tmp_path / "tracking"
    tracking.mkdir()
    project = ProjectContext.split(tmp_path, tracking, architecture_destination="tracking")
    with pytest.raises(VisualContextError, match="overlapping"):
        resolve_visual_context(project, SURFACE, VISUAL)


@pytest.mark.skipif(not os.getenv("CASCADE_VISUAL_ENGINE"), reason="requires approved local engine path")
def test_pinned_engine_reads_actual_copies(layout, tmp_path):
    project, architecture = layout
    engine = Path(os.environ["CASCADE_VISUAL_ENGINE"]).resolve()
    assert hashlib.sha256(engine.read_bytes()).hexdigest() == (
        "0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8"
    )
    home = tmp_path / "private-home"
    home.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(home),
           "XDG_CONFIG_HOME": str(home / "config"), "XDG_CACHE_HOME": str(home / "cache"),
           "IMPECCABLE_OFFLINE": "1", "IMPECCABLE_NO_TELEMETRY": "1",
           "IMPECCABLE_NO_UPDATE_CHECK": "1"}
    before = _hashes(architecture)
    context = resolve_visual_context(project, SURFACE, VISUAL)
    with stage_visual_context(context, token_paths=[TOKEN]) as staged:
        def run(*args):
            return subprocess.run([str(engine), *args], cwd=staged.cwd, env=env,
                                  text=True, capture_output=True, check=True, timeout=30).stdout

        assert "0.1.51" in run("--version")
        output = run("context", "--target", str(staged.target), "--command", "document")
        resolved = json.loads(next(line.removeprefix("RESOLVED_CONTEXT: ")
                                   for line in output.splitlines()
                                   if line.startswith("RESOLVED_CONTEXT: ")))
        assert resolved["targetExists"]
        assert Path(resolved["projectRoot"]) == staged.cwd
        assert staged.cwd / resolved["productPath"] == staged.product_path
        assert staged.cwd / resolved["designPath"] == staged.design_path
        assert resolved["targetPath"] == str(staged.target)
        assert "VISUAL_MARKER" in output and "ARCHITECTURE_SENTINEL" not in output
        lookup = run("design-lookup", "--target", str(staged.target), "overview", "marker-token")
        assert "VISUAL_MARKER" in lookup
        assert "--marker-token: #e8eaed (styles/tokens.css:1)" in lookup
        print(resolved, lookup, before)
    assert _hashes(architecture) == before
