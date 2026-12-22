"""Fixed source-baseline experiment; run from the admitted colocated checkout.

No discovery of scan targets or general audit interface. The Feature's runner owns
production selection, failure handling and evidence format.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tarfile
import tempfile
import time

from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import resolve_visual_context, stage_visual_context

ROOT = Path.cwd().resolve()
DEPS = Path(sys.argv[1]).resolve(strict=True)
OUTPUT = Path(sys.argv[2]).resolve()
WR = Path("cascade/war_room")
SURFACE = WR / "templates/war_room.html"
VISUAL = WR / "UI-DESIGN.md"
TOKENS = [WR / "static" / name for name in (
    "war_room.css", "plan_viewer.css", "dependency_review.css", "architecture_tab.css"
)]
SAMPLE = [*TOKENS, WR / "static/dependency_review_ui.js", SURFACE,
          WR / "templates/plan_viewer.html"]
UNSUPPORTED = WR / "views.py"
ENGINE = DEPS / "impeccable"
ARCHIVE = DEPS / "impeccable-source.tar.gz"
LIMIT = 32768
PREFIX = "impeccable-cd6468b3fa292d0c1625ebf275e0221d14858b77/"
SKILL = ".agents/skills/impeccable/"
MEMBERS = ["ENGINE_VERSION", SKILL + "SKILL.md", *(
    SKILL + "reference/" + name + ".md"
    for name in ("operate", "critique", "critique-rubric", "audit")
)]
SKILLS = [Path("skills") / name / "SKILL.md" for name in (
    "ui-design", "design", "roles/frugal_engineering", "roles/software_developer",
    "roles/code_reviewer"
)]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def identities(paths):
    return {str(path): digest(ROOT / path) for path in paths}


def cap_file_size():
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))


assert git("rev-parse", "--show-toplevel").decode().strip() == str(ROOT)
pins = {str(ENGINE): digest(ENGINE), str(ARCHIVE): digest(ARCHIVE)}
assert pins[str(ENGINE)] == "0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8"
assert pins[str(ARCHIVE)] == "58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73"
with tarfile.open(ARCHIVE) as archive:
    texts = {name: archive.extractfile(PREFIX + name).read() for name in MEMBERS}
assert texts["ENGINE_VERSION"].strip() == b"0.1.51"
assert b"metadata:\n  version: 4.13.16" in texts[SKILL + "SKILL.md"]

tracked = [Path(os.fsdecode(path)) for path in git("ls-files", "-z").split(b"\0") if path]
architecture = [path for path in tracked if path.name == "DESIGN.md" or path.parts[0] == "architecture"]
source_paths = [path for path in tracked if path.is_relative_to(WR / "static")
                or path.is_relative_to(WR / "templates")]
inventory = []
for path in source_paths:
    assert (ROOT / path).is_file() and not (ROOT / path).is_symlink()
    vendor = path.is_relative_to(WR / "static/vendor")
    inventory.append({
        "path": str(path), "sha256": digest(ROOT / path), "bytes": (ROOT / path).stat().st_size,
        "git_blob": git("rev-parse", f"HEAD:{path}").decode().strip(),
        "disposition": "excluded: vendored" if vendor else (
            "sampled" if path in SAMPLE else "owned: not sampled"),
    })
    assert git("show", f"HEAD:{path}") == (ROOT / path).read_bytes()

inputs = [*source_paths, *SKILLS, Path("PRODUCT.md"), VISUAL, UNSUPPORTED,
          Path("cascade/workspace/visual_context.py"), Path("cascade/war_room/server.py"),
          Path("docs/epics/2_active/_dependency_evidence/epic_067.json")]
before = identities(inputs)
arch_before = identities(architecture)
status_before = git("status", "--porcelain=v1", "-z")
revision = git("rev-parse", "HEAD").decode().strip()
context = resolve_visual_context(ProjectContext.colocated(ROOT), SURFACE, VISUAL)
commands = []
started = time.monotonic()
with stage_visual_context(context, token_paths=[
    *TOKENS, WR / "static/dependency_review_ui.js", WR / "templates/plan_viewer.html",
    UNSUPPORTED,
]) as stage:
    assert stage.product_path.read_bytes() == context.product_path.read_bytes()
    assert stage.design_path.read_bytes() == context.visual_path.read_bytes()
    for path in [*SAMPLE, UNSUPPORTED]:
        assert (stage.cwd / path).read_bytes() == (ROOT / path).read_bytes()
    # Read the complete staged inputs; the report refers to the originals.
    product = stage.product_path.read_text()
    design = stage.design_path.read_text()
    env = {"PATH": os.environ["PATH"], "IMPECCABLE_OFFLINE": "1",
           "IMPECCABLE_NO_TELEMETRY": "1", "IMPECCABLE_NO_UPDATE_CHECK": "1"}
    for key in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        directory = stage.cwd / key
        directory.mkdir()
        env[key] = str(directory)

    def invoke(*args):
        argv = [str(ENGINE), *map(str, args)]
        remaining = min(30, 180 - (time.monotonic() - started))
        assert remaining > 0
        began = time.monotonic()
        with tempfile.TemporaryFile(dir=stage.cwd) as out, tempfile.TemporaryFile(dir=stage.cwd) as err:
            result = subprocess.run(argv, cwd=stage.cwd, env=env, stdout=out, stderr=err,
                                    timeout=remaining, preexec_fn=cap_file_size)
            out.seek(0)
            err.seek(0)
            stdout, stderr = out.read(LIMIT), err.read(LIMIT)
        record = {
            "argv": argv, "cwd": str(stage.cwd), "exit": result.returncode,
            "elapsed_seconds": round(time.monotonic() - began, 6),
            "stdout_bytes": len(stdout), "stderr_bytes": len(stderr),
            "stdout": stdout.decode(), "stderr": stderr.decode(),
            "timeout_seconds": remaining, "output_limit_reached": max(len(stdout), len(stderr)) >= LIMIT,
        }
        commands.append(record)
        assert not record["output_limit_reached"], record
        return record

    version = invoke("--version")
    assert version["exit"] == 0 and "0.1.51+engine" in version["stdout"]
    result = invoke("context", "--target", stage.target, "--command", "critique")
    resolved = json.loads(next(line.split(": ", 1)[1] for line in result["stdout"].splitlines()
                               if line.startswith("RESOLVED_CONTEXT: ")))
    assert result["exit"] == 0 and resolved["targetExists"]
    assert resolved["targetPath"] == str(stage.target)
    assert Path(resolved["projectRoot"]) == stage.cwd
    assert stage.cwd / resolved["productPath"] == stage.product_path
    assert stage.cwd / resolved["designPath"] == stage.design_path
    assert "Name: Cascade War Room" in result["stdout"] and "engineering" in product
    lookup = invoke("design-lookup", "--target", stage.target, "overview", "--panel")
    assert lookup["exit"] == 0 and "--panel" in lookup["stdout"] and "#1a1d24" in lookup["stdout"]
    assert "Operate" in design
    for path in [*SAMPLE, UNSUPPORTED, WR / "static/absent-baseline.html"]:
        invoke("detect", "--json", "--no-config", path)

assert not stage.cwd.exists()
assert before == identities(inputs)
assert arch_before == identities(architecture)
assert status_before == git("status", "--porcelain=v1", "-z")
assert revision == git("rev-parse", "HEAD").decode().strip()
assert pins == {str(ENGINE): digest(ENGINE), str(ARCHIVE): digest(ARCHIVE)}
report = {
    "revision": revision, "checkout": str(ROOT), "layout": "colocated target/tracking",
    "manifest_revision": 1, "dependency_ids": ["dep_impeccable_skill", "dep_impeccable_engine"],
    "pins": pins, "archive_member_sha256": {
        PREFIX + name: hashlib.sha256(content).hexdigest() for name, content in texts.items()
    },
    "archive_engine_version": "0.1.51", "archive_skill_version": "4.13.16",
    "input_sha256": before, "architecture_sha256_before_and_after": arch_before,
    "checkout_status_unchanged": True, "input_bytes_unchanged": True, "stage_removed": True,
    "scope_inventory": inventory, "resolved_context": resolved, "private_env": env,
    "process_timeout_seconds": 30, "native_run_budget_seconds": 180,
    "stream_limit_bytes": LIMIT, "native_elapsed_seconds": round(time.monotonic() - started, 6),
    "commands": commands,
}
with OUTPUT.open("x") as stream:
    json.dump(report, stream, indent=2)
    stream.write("\n")
