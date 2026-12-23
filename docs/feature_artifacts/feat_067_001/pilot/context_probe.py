"""Replay the pinned engine in private fixtures, keeping command output and hashes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[4]
DEPS = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
ENGINE = DEPS / "impeccable"
ARCHIVE = DEPS / "impeccable-source.tar.gz"
PINS = {
    ENGINE: "0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8",
    ARCHIVE: "58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73",
}
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

for path, expected in PINS.items():
    assert digest(path) == expected
prefix = "impeccable-cd6468b3fa292d0c1625ebf275e0221d14858b77/"
with tarfile.open(ARCHIVE) as archive:
    inspected = ["crates/context/src/" + name + ".rs" for name in
                 ("context", "context_cli", "design_lookup")]
    inspected += ["skill/reference/" + name + ".md" for name in
                  ("critique", "critique-rubric", "audit", "init", "document", "polish", "operate")]
    upstream = {name: hashlib.sha256(archive.extractfile(prefix + name).read()).hexdigest()
                for name in inspected}
    for name in ("ENGINE_VERSION", "package.json"):
        content = archive.extractfile(prefix + name).read().decode()
        upstream[name] = content.strip() if name == "ENGINE_VERSION" else json.loads(content)["version"]

PRODUCT = "# Product\n\n<!-- impeccable:product-schema 1 -->\n\n## Platform\n\nweb\n\n## Users\n\nSynthetic operator reviews prerequisites.\n"
VISUAL = """---
name: Fixture visual
colors:
  ink: "#e8eaed"
---
# Fixture visual
## Overview
VISUAL_MARKER: compact operational evidence.
## Colors
Tokens live in `styles/tokens.css`.
"""
SIDECAR = {"components": [{"name": "PanelMarker", "description": "SIDECAR_MARKER compact panel",
                           "css": ".panel { color: white; }"}]}
SOURCE_PATHS = [
    "cascade/war_room/static/dependency_review.css",
    "cascade/war_room/static/dependency_review_ui.js",
    "cascade/war_room/static/war_room.css",
    "cascade/war_room/static/plan_viewer.css",
    "cascade/war_room/templates/war_room.html",
    "cascade/war_room/templates/plan_viewer.html",
]
records = []
tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
architecture_paths = [p for p in tracked if p and
                      (Path(p).name == "DESIGN.md" or p.startswith("architecture/"))]
def checkout_hashes():
    return {p: digest(ROOT / p) for p in architecture_paths}

checkout_before = checkout_hashes()
def write(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)

with tempfile.TemporaryDirectory(prefix="cascade-visual-pilot-") as folder:
    base = Path(folder)
    home = base / "private-home"
    home.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
           "XDG_CACHE_HOME": str(home / "cache"), "IMPECCABLE_OFFLINE": "1",
           "IMPECCABLE_NO_TELEMETRY": "1", "IMPECCABLE_NO_UPDATE_CHECK": "1"}

    def run(label, cwd, *args, extra=None):
        r = subprocess.run([str(ENGINE), *args], cwd=cwd, env=env | (extra or {}),
                           capture_output=True, text=True, timeout=30)
        clean = lambda value: value.replace(str(base), "<fixture>").replace(str(ENGINE), "<engine>")
        records.append({"label": label, "cwd": clean(str(cwd)), "argv": list(map(clean, args)),
                        "env_override": {k: clean(v) for k, v in (extra or {}).items()},
                        "exit": r.returncode, "stdout": clean(r.stdout), "stderr": clean(r.stderr)})
        return r

    run("version", base, "--version")
    run("context-help", base, "context", "--help")
    run("lookup-help", base, "design-lookup", "--help")
    for layout in ("colocated", "split"):
        target = base / layout / "target"
        tracking = target if layout == "colocated" else base / layout / "tracking"
        for root in {target, tracking}:
            (root / ".git").mkdir(parents=True)
        architecture = []
        for rel, name in [("DESIGN.md", "ROOT_ARCH_MARKER"), ("ui/DESIGN.md", "CHILD_ARCH_MARKER")]:
            path = tracking / rel
            write(path, f"# Architecture\n\n## Ownership\n{name}: authoritative requirements.\n")
            architecture.append(path)
        # Split layout includes a target-owned architecture sentinel outside the mapped tracking tree.
        if tracking != target:
            path = target / "other/DESIGN.md"
            write(path, "# Other architecture\nTARGET_ARCH_MARKER\n")
            architecture.append(path)
        before = {str(p.relative_to(base)): digest(p) for p in architecture}
        write(target / "PRODUCT.md", PRODUCT)
        write(target / "ui/UI-DESIGN.md", VISUAL)
        write(target / "ui/index.html", "<main class='panel'>Review dependencies</main>")
        write(target / "ui/styles/tokens.css", ":root { --marker-token: #e8eaed; }\n")
        (target / "ui/alias.md").symlink_to(architecture[0])
        stage = base / layout / "private-stage"
        (stage / ".git").mkdir(parents=True)
        shutil.copyfile(target / "PRODUCT.md", stage / "PRODUCT.md")
        shutil.copyfile(target / "ui/UI-DESIGN.md", stage / "DESIGN.md")
        write(stage / "ui/index.html", (target / "ui/index.html").read_text())
        write(stage / ".impeccable/design.json", json.dumps(SIDECAR))
        for label, cwd, selected, extra in [
            ("root", target, ".", None),
            ("child", target, "ui/index.html", None),
            ("explicit-visual-file", target, "ui/UI-DESIGN.md", None),
            ("fallback-env", target, "ui/index.html", {"IMPECCABLE_CONTEXT_DIR": str(stage)}),
            ("external-stage-target", target, str(stage / "ui/index.html"), None),
            ("stage", stage, "ui/index.html", None),
            ("missing-target", stage, "ui/absent.html", None),
        ]:
            c = run(f"{layout}-{label}-context", cwd, "context", "--target", selected, "--command", "polish", extra=extra)
            run(f"{layout}-{label}-lookup", cwd, "design-lookup", "--target", selected,
                "overview", "ownership", "marker-token", "PanelMarker", extra=extra)
            if label == "stage":
                assert c.returncode == 0 and "VISUAL_MARKER" in c.stdout
        run(f"{layout}-explicit-design-option", target, "context", "--target", "ui/index.html",
            "--design-path", "ui/UI-DESIGN.md", "--command", "polish")
        empty = base / layout / "empty"
        empty.mkdir()
        run(f"{layout}-env-only-fallback", empty, "context", "--command", "polish",
            extra={"IMPECCABLE_CONTEXT_DIR": str(stage)})
        records.append({"label": layout + "-unsupported-target-decision",
                        "target": "ui/absent.html", "decision": "refuse before staging (missing source)"})
        # Lookup resolves token paths beside the selected DESIGN.md. Restore relative copy.
        write(stage / "styles/tokens.css", (target / "ui/styles/tokens.css").read_text())
        lookup = run(f"{layout}-stage-tokens", stage, "design-lookup", "--target", "ui/index.html",
                     "marker-token", "PanelMarker")
        assert "--marker-token" in lookup.stdout and "SIDECAR_MARKER" in lookup.stdout
        # Native resolves case variants by first name; a caller must refuse ambiguity.
        write(stage / "design.md", "# AMBIGUOUS_MARKER\n")
        run(f"{layout}-ambiguous", stage, "context", "--target", "ui/index.html", "--command", "document")
        records.append({"label": layout + "-ambiguous-decision", "decision": "refuse generation: multiple conventional candidates"})
        (stage / "design.md").unlink()
        # Agent playbook exercise: init with only visual design; document to conventional
        # staged destination, and polish refresh of staged visual text. All synthetic.
        (stage / "PRODUCT.md").unlink()
        run(f"{layout}-init-before", stage, "context", "--target", "ui/index.html", "--command", "init")
        write(stage / "PRODUCT.md", PRODUCT)
        run(f"{layout}-init-after", stage, "context", "--target", "ui/index.html", "--command", "init")
        run(f"{layout}-document-before", stage, "context", "--target", "ui/index.html", "--command", "document")
        write(stage / "DESIGN.md", VISUAL + "\n## Components\n\n### Panel\nUse concise labels and review evidence.\n")
        run(f"{layout}-stamp", stage, "design-sidecar", "stamp", "--target", "ui/index.html")
        run(f"{layout}-document-after", stage, "design-lookup", "--target", "ui/index.html", "panel")
        run(f"{layout}-polish-before", stage, "context", "--target", "ui/index.html", "--command", "polish")
        # Simulate a refined candidate. Destination decision uses the Feature's explicit allowlist.
        candidate = stage / "DESIGN.md"
        write(candidate, candidate.read_text() + "\nKeep exact binding visible on demand.\n")
        for destination in ["DESIGN.md", "ui/DESIGN.md", "ui/alias.md", "../tracking/DESIGN.md",
                            "/outside.md", "ui/absent.md", "ui/UI-DESIGN.md"]:
            path = target / destination
            allowed = destination == "ui/UI-DESIGN.md" and path.is_file() and not path.is_symlink()
            if allowed:
                shutil.copyfile(candidate, path)
            records.append({"label": layout + "-agent-destination", "destination": destination,
                            "decision": "copy reviewed candidate" if allowed else "refuse"})
        # Missing and ambiguous authoring context: no actual candidate promotion.
        (stage / "DESIGN.md").unlink()
        run(f"{layout}-missing-design", stage, "context", "--target", "ui/index.html", "--command", "document")
        run(f"{layout}-missing-lookup", stage, "design-lookup", "--target", "ui/index.html", "panel")
        records.append({"label": layout + "-missing-decision", "decision": "refuse refinement: no explicit visual input"})
        after = {str(p.relative_to(base)): digest(p) for p in architecture}
        assert before == after
        records.append({"label": layout + "-architecture", "before": before, "after": after})

    # Bounded scan of copies, keeping relative paths and no real architecture context.
    scan = base / "scan"
    for path in SOURCE_PATHS:
        (scan / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, scan / path)
    write(scan / "PRODUCT.md", PRODUCT)
    write(scan / "DESIGN.md", VISUAL.replace("styles/tokens.css", "cascade/war_room/static/war_room.css"))
    run("real-panel-context", scan, "context", "--target", SOURCE_PATHS[4], "--command", "critique")
    run("real-panel-lookup", scan, "design-lookup", "--target", SOURCE_PATHS[4], "overview", "--panel")
    for path in SOURCE_PATHS:
        run("detect-" + Path(path).name, scan, "detect", "--json", "--no-config", path)
    run("detect-bounded-markup", scan, "detect", "--json", "--no-config", *SOURCE_PATHS[4:])

checkout_after = checkout_hashes()
assert checkout_before == checkout_after
report = {"checkout_architecture_before": checkout_before, "checkout_architecture_after": checkout_after,
          "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
          "pins": {p.name: d for p, d in PINS.items()}, "upstream": upstream,
          "source_digests": {p: digest(ROOT / p) for p in SOURCE_PATHS}, "runs": records}
(OUT / "native.json").write_text(json.dumps(report, indent=2) + "\n")
