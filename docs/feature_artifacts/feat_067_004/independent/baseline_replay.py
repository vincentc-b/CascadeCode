"""Reproduce each qualified baseline case independently, retaining partial evidence."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

root = Path.cwd()
output = Path(sys.argv[1])
output.mkdir(parents=True)
spec = importlib.util.spec_from_file_location(
    "qualified", root / "docs/feature_artifacts/feat_067_003/browser/replay.py"
)
qualified = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualified)
evidence = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "sources": qualified.source_hashes(), "cases": {}}
with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    evidence["chromium"] = browser.version
    for width in (1440, 390):
        for surface, state, scheme in (
            ("board", "populated", "dark"), ("board", "missing", "dark"),
            ("board", "empty", "dark"), ("board", "recovery", "dark"),
            ("plan", "populated", "dark"), ("plan", "missing", "dark"),
            ("plan", "populated", "light"), ("plan", "missing", "light"),
        ):
            name = f"{surface}-{state}-{width}-{scheme}"
            page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
            fixture = qualified.Fixture(page, surface, state)
            started = time.monotonic()
            error = None
            try:
                fixture.run(name, output)
            except Exception as exc:
                error = str(exc)
                page.screenshot(path=output / f"{name}-failure.png")
            finally:
                evidence["cases"][name] = {"observations": fixture.snapshots, "requests": fixture.requests,
                    "page_errors": fixture.errors, "failure": error, "seconds": time.monotonic() - started}
                page.close()
    browser.close()
evidence["screenshots"] = {p.name: qualified.digest(p) for p in output.glob("*.png")}
(output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")
