"""Independent, bounded replay of the approved local engine through the adapter."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from cascade.workspace.architecture import resolve_design_ownership
from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import (
    VisualContextError, resolve_visual_context, stage_visual_context,
    validate_visual_destination,
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def refused(call):
    try:
        call()
    except VisualContextError as exc:
        return str(exc)
    raise AssertionError("unsafe request accepted")


def inspect(project, surface, visual, tokens, arch, product_marker, visual_marker,
            lookup_key, engine, env, *, fixture):
    before = {str(p): p.read_bytes() for p in arch}
    result = {"commands": [], "refusals": {}, "inputs": {}, "candidates": []}
    context = resolve_visual_context(project, surface, visual)
    for p in [context.product_path, context.visual_path, context.surface,
              *(project.target.root / t for t in tokens)]:
        result["inputs"][str(p)] = digest(p)

    def run(stage, *args, expected=0):
        completed = subprocess.run([str(engine), *args], cwd=stage.cwd,
                                   env=env, text=True, capture_output=True, timeout=30)
        assert completed.returncode == expected, completed
        result["commands"].append(dict(cwd=str(stage.cwd), argv=args,
                                      exit=completed.returncode,
                                      stdout=completed.stdout, stderr=completed.stderr))
        return completed.stdout

    def verify(stage, verb, product, design):
        output = run(stage, "context", "--target", str(stage.target), "--command", verb)
        resolved = json.loads(next(line.split(": ", 1)[1] for line in output.splitlines()
                                   if line.startswith("RESOLVED_CONTEXT: ")))
        assert resolved["targetExists"] and resolved["targetPath"] == str(stage.target)
        assert Path(resolved["projectRoot"]) == stage.cwd
        assert stage.cwd / resolved["productPath"] == stage.product_path
        assert stage.cwd / resolved["designPath"] == stage.design_path
        assert product in output and (design in output or
                                      (not fixture and "Name: Cascade War Room" in output)), (verb, output)
        assert "ARCH_SENTINEL" not in output

    for verb in ("critique", "audit", "init", "document", "polish"):
        with stage_visual_context(context, token_paths=tokens) as stage:
            assert stage.product_path.read_bytes() == context.product_path.read_bytes()
            assert stage.design_path.read_bytes() == context.visual_path.read_bytes()
            verify(stage, verb, product_marker, visual_marker)
            lookup = run(stage, "design-lookup", "--target", str(stage.target),
                         "overview", lookup_key)
            assert visual_marker in lookup and lookup_key in lookup
            assert ("#e8eaed" if fixture else "#1a1d24") in lookup
            assert "ARCH_SENTINEL" not in lookup
            if verb == "init":
                # Candidate clarification of existing purpose; only fixtures are edited.
                addition = ("\n## Product Principles\n\nRetain exact bindings.\n" if fixture else
                            "\nKeep exact installation-binding evidence accessible to operators.\n")
                stage.product_path.write_text(stage.product_path.read_text() + addition)
                destination = validate_visual_destination(project, "PRODUCT.md")
                result["candidates"].append({"verb": verb, "destination": str(destination),
                    "before": digest(destination), "candidate": digest(stage.product_path),
                    "applied": fixture})
                if fixture:
                    destination.write_bytes(stage.product_path.read_bytes())
                    assert digest(destination) == digest(stage.product_path)
            if verb == "document":
                # Observe existing main markup and token per document scan guidance.
                addition = ("\n## Components\n\nNative main region.\n" if fixture else
                            "\nRendered review: keep exact binding details accessible at the action.\n")
                stage.design_path.write_text(stage.design_path.read_text() + addition)
                write(stage.cwd / ".impeccable/design.json", "{}")
                run(stage, "design-sidecar", "stamp", expected=1)
                destination = validate_visual_destination(project, visual)
                result["candidates"].append({"verb": verb, "destination": str(destination),
                    "before": digest(destination), "candidate": digest(stage.design_path),
                    "applied": fixture})
                if fixture:
                    destination.write_bytes(stage.design_path.read_bytes())
                    assert digest(destination) == digest(stage.design_path)
            if fixture and verb == "polish":
                # Refine the staged sample surface only, keeping its exact content.
                candidate = stage.cwd / stage.target
                candidate.write_text(candidate.read_text().replace("<main>", '<main aria-label="Dependencies">'))
                assert 'aria-label="Dependencies"' in candidate.read_text()
                assert 'aria-label' not in context.surface.read_text()
                result["candidates"].append({"verb": verb, "destination": str(context.surface),
                    "before": digest(context.surface), "candidate": digest(candidate), "applied": False})
        assert not stage.cwd.exists()

    for path in arch:
        result["refusals"][str(path)] = refused(
            lambda: validate_visual_destination(project, path))
        if path.is_relative_to(project.target.root):
            relative = path.relative_to(project.target.root)
            result["refusals"][str(relative)] = refused(
                lambda: validate_visual_destination(project, relative))

    if fixture:
        target = project.target.root
        for path in ("DESIGN.md", "ui/DESIGN.md", "../tracking/DESIGN.md",
                     "../tracking/UI-DESIGN.md", "architecture/UI-DESIGN.md"):
            result["refusals"][path] = refused(lambda: validate_visual_destination(project, path))
        alias = target / "alias"
        alias.mkdir()
        (alias / "UI-DESIGN.md").symlink_to(arch[0])
        result["refusals"]["alias"] = refused(
            lambda: validate_visual_destination(project, "alias/UI-DESIGN.md"))
        duplicate = write(target / "product.md", "ambiguous")
        result["refusals"]["ambiguous"] = refused(
            lambda: resolve_visual_context(project, surface, visual))
        duplicate.unlink()
        result["refusals"]["missing"] = refused(
            lambda: resolve_visual_context(project, surface, "missing/UI-DESIGN.md"))
        try:
            with stage_visual_context(context) as interrupted:
                interrupted.design_path.write_text("abandoned candidate")
                subprocess.run([str(target / "absent-engine"), "--version"],
                               cwd=interrupted.cwd, env=env, check=True, timeout=30)
        except FileNotFoundError:
            assert not interrupted.cwd.exists()
            result["refusals"]["unavailable_engine"] = "FileNotFoundError; stage removed"
        else:
            raise AssertionError("missing engine unexpectedly ran")
        context.visual_path.write_text(context.visual_path.read_text().replace(visual_marker, "FRESH_MARKER"))
        context.product_path.write_text(context.product_path.read_text().replace(product_marker, "FRESH_PRODUCT"))
        fresh = resolve_visual_context(project, surface, visual)
        with stage_visual_context(fresh, token_paths=tokens) as stage:
            assert stage.cwd != interrupted.cwd
            verify(stage, "critique", "FRESH_PRODUCT", "FRESH_MARKER")
            lookup = run(stage, "design-lookup", "--target", str(stage.target), "overview", lookup_key)
            assert "FRESH_MARKER" in lookup and visual_marker not in lookup

    after = {str(p): p.read_bytes() for p in arch}
    assert before == after
    result["architecture_before"] = {p: hashlib.sha256(b).hexdigest() for p, b in before.items()}
    result["architecture_after"] = {p: hashlib.sha256(b).hexdigest() for p, b in after.items()}
    return result


def main():
    engine = Path(sys.argv[1]).resolve()
    assert digest(engine) == "0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8"
    out = Path(sys.argv[2]).resolve()
    repo = Path.cwd()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    paths = subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
    architecture = [repo / p for p in paths if p and
                    (Path(p).name == "DESIGN.md" or p.startswith("architecture/"))]
    results = {"source_revision": revision, "engine_sha256": digest(engine)}
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        home = base / "home"
        home.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": str(home),
               "XDG_CONFIG_HOME": str(home / "config"), "XDG_CACHE_HOME": str(home / "cache"),
               "IMPECCABLE_OFFLINE": "1", "IMPECCABLE_NO_TELEMETRY": "1",
               "IMPECCABLE_NO_UPDATE_CHECK": "1"}
        results["engine_version"] = subprocess.check_output([str(engine), "--version"], env=env, text=True).strip()
        results["real"] = inspect(
            ProjectContext.colocated(repo), "cascade/war_room/templates/war_room.html",
            "cascade/war_room/UI-DESIGN.md", ["cascade/war_room/static/war_room.css",
            "cascade/war_room/static/dependency_review.css", "cascade/war_room/static/plan_viewer.css"],
            architecture, "engineering", "Mode: **Operate**", "--panel", engine, env, fixture=False)
        for layout in ("colocated", "split"):
            target = base / layout / "target"
            target.mkdir(parents=True)
            tracking = target if layout == "colocated" else base / layout / "tracking"
            tracking.mkdir(exist_ok=True)
            project = (ProjectContext.colocated(target) if tracking == target else
                       ProjectContext.split(target, tracking, architecture_destination="tracking"))
            for root in {target, tracking}:
                subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
            arch = [write(resolve_design_ownership(project, directory).design_path,
                          f"# Architecture\n\nARCH_SENTINEL {directory}\n")
                    for directory in (".", "ui")]
            arch += [project.design_ownership_path]
            if tracking != target:
                arch.append(write(target / "other/DESIGN.md", "TARGET_ARCH_SENTINEL"))
            write(target / "PRODUCT.md", "# Product\n\n<!-- impeccable:product-schema 1 -->\n\n## Platform\n\nweb\n\n## Users\n\nPRODUCT_MARKER\n")
            write(target / "ui/UI-DESIGN.md", "# Visual\n\n## Overview\n\nVISUAL_MARKER\n\n## Colors\n\nTokens: `styles/tokens.css`.\n")
            write(target / "ui/index.html", "<main>Review dependencies</main>")
            write(target / "ui/styles/tokens.css", ":root { --marker-token: #e8eaed; }")
            results[layout] = inspect(project, "ui/index.html", "ui/UI-DESIGN.md",
                                      ["ui/styles/tokens.css"], arch, "PRODUCT_MARKER",
                                      "VISUAL_MARKER", "marker-token", engine, env, fixture=True)
        overlap = base / "overlap"
        child = overlap / "tracking"
        child.mkdir(parents=True)
        project = ProjectContext.split(overlap, child, architecture_destination="tracking")
        results["unsupported_layout"] = refused(
            lambda: resolve_visual_context(project, "ui/index.html", "ui/UI-DESIGN.md"))
    out.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
