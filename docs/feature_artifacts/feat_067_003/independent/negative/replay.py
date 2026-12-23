import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from cascade.workspace.ui_audit import run_bounded_command

p = Path(sys.argv[1])
deps = Path(sys.argv[2])
root = p / "synthetic"
root.mkdir()
scratch = p / "scratch"
scratch.mkdir()
subprocess.run(["git", "init", "-q", str(root)], check=True)
subprocess.run(
    [
        "git",
        "-C",
        str(root),
        "-c",
        "user.name=Verification",
        "-c",
        "user.email=verification@example.invalid",
        "commit",
        "--allow-empty",
        "-qm",
        "fixture",
    ],
    check=True,
)
(root / "ui").mkdir()
(root / "PRODUCT.md").write_text(
    "# Product\n\n<!-- impeccable:product-schema 1 -->\n\n## Platform\n\nweb\n"
)
(root / "ui/UI-DESIGN.md").write_text("# Fixture\n\n## Overview\n\nVISUAL_MARKER\n")
(root / "ui/index.html").write_text("<main>Review</main>")
(root / "ui/warning.css").write_text(
    ".card { border-radius: 8px; border-left: 4px solid blue; }"
)
(root / "ui/unsupported.py").write_text("pass\n")
(root / "ui/broken.html").write_text(
    '<link rel="stylesheet" href="absent.css"><main>Review</main>'
)
env = dict(os.environ, TMPDIR=str(scratch))
base = [
    sys.executable,
    "-m",
    "cascade.workspace.ui_audit",
    "--target-root",
    str(root),
    "--tracking-root",
    str(root),
    "--surface",
    "ui/index.html",
    "--visual-path",
    "ui/UI-DESIGN.md",
    "--context-marker",
    "VISUAL_MARKER",
    "--lookup-expected",
    "VISUAL_MARKER",
    "--archive",
    str(deps / "impeccable-source.tar.gz"),
    "--engine",
    str(deps / "impeccable"),
]
results = {}


def invoke(name, opts, interrupt=False):
    dest = p / (name + ".json")
    argv = base + ["--output", str(dest)] + opts
    if interrupt:
        proc = subprocess.Popen(
            argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        deadline = time.monotonic() + 15
        while not list(scratch.glob("cascade-visual-*")):
            assert proc.poll() is None and time.monotonic() < deadline
            time.sleep(0.01)
        time.sleep(0.15)
        proc.terminate()
        stdout, stderr = proc.communicate(timeout=15)
        code = proc.returncode
    else:
        proc = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=30)
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    data = json.loads(dest.read_text())
    assert not list(scratch.glob("cascade-visual-*"))
    results[name] = {
        "argv": argv,
        "exit": code,
        "stdout": stdout,
        "stderr": stderr,
        "status": data["status"],
        "errors": data["errors"],
        "coverage": data["coverage"],
        "run_id": data["run_id"],
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "stage_removed": True,
    }
    return data


first = invoke("first", ["--scan", "ui/warning.css"])
assert first["complete"] and first["findings"]
missing = invoke(
    "missing-engine", ["--scan", "ui/warning.css", "--engine", str(p / "absent")]
)
assert not missing["complete"]
missing = invoke(
    "missing-context", ["--scan", "ui/warning.css", "--visual-path", "ui/ABSENT.md"]
)
assert not missing["complete"]
bad = invoke(
    "unsupported-and-failed",
    ["--scan", "ui/broken.html", "--scan", "ui/unsupported.py"],
)
assert not bad["complete"] and bad["coverage"]["unsupported"] == 1
interrupted = invoke("interrupted", ["--scan", "ui/warning.css"], True)
assert interrupted["status"] == "interrupted"
(root / "ui/warning.css").write_text("main { color: black; }")
second = invoke("fresh", ["--scan", "ui/warning.css"])
assert (
    second["complete"]
    and not second["findings"]
    and second["sources"] != first["sources"]
)
assert (
    hashlib.sha256((p / "first.json").read_bytes()).hexdigest()
    == results["first"]["sha256"]
)
for name, code, opts, expected in [
    ("timeout", "import time; time.sleep(10)", {"timeout": 0.1}, "timeout"),
    ("output", 'print("x"*100000)', {"output_limit": 100}, "output_limit"),
    ("failed", "raise SystemExit(7)", {}, "ok"),
]:
    result = run_bounded_command([sys.executable, "-c", code], cwd=p, env={}, **opts)
    assert result["status"] == expected
    results[name] = result
(p / "negative-summary.json").write_text(json.dumps(results, indent=2) + "\n")
