"""Reproduce out-of-order dependency action delivery with production assets."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "baseline", root / "docs/feature_artifacts/feat_067_003/browser/replay.py"
)
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)
revision, output = sys.argv[1], Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=False)
assets, observations, screenshots = {}, [], {}


def source(name):
    path = "cascade/war_room/static/" + name
    data = (root / path).read_bytes() if revision == "working" else subprocess.check_output(
        ["git", "show", f"{revision}:{path}"], cwd=root
    )
    assets[path] = hashlib.sha256(data).hexdigest()
    return data.decode()


def capture(page, key):
    panel = page.locator("#panel")
    result = panel.evaluate(baseline.MEASURE)
    result.update(key=key, applied=page.evaluate("applied"), reads=page.evaluate("reads"))
    observations.append(result)
    path = output / f"{key}.png"
    panel.screenshot(path=path, animations="disabled")
    screenshots[path.name] = baseline.digest(path)
    return result


with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    for width in (1440, 390):
        for scheme in ("dark", "light"):
            key = f"{width}-{scheme}"
            canonical = copy.deepcopy(baseline.populated)
            canonical["manifest"]["revision"] = 5 if width == 1440 else 4
            canonical["dependencies"][0]["installation_approval"] = {
                "state": "current", "current": [{
                    "approval_id": "fixture-receipt", "approver_id": "operator@example.test",
                    "approved_at": "2026-12-21T10:05:00Z",
                }], "stale": [],
            }
            canonical["dependencies"][0]["evidence"]["next_action"] = "Current canonical evidence."
            page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
            page.route("**/*", lambda route: route.abort())
            page.set_content('<main id="panel"></main>')
            for css in ("plan_viewer.css", "dependency_review.css"):
                page.add_style_tag(content=source(css))
            page.add_script_tag(content=source("dependency_review_ui.js"))
            page.evaluate("""data => {
                window.panel = document.querySelector('#panel');
                window.calls = []; window.applied = []; window.reads = [];
                window.fetch = (url, options) => {
                    reads.push({url, options});
                    return new Promise(resolve => { window.finishRead = resolve; });
                };
                DependencyReviewUi.renderInto(document, panel, data, {
                    post: (path, payload) => new Promise((resolve, reject) => {
                        calls.push({path, payload, resolve, reject});
                    }),
                    onProjection: next => applied.push({
                        revision:next.manifest.revision,
                        approval:next.dependencies[0].installation_approval.state
                    })
                });
            }""", baseline.populated)
            retry = page.get_by_role("button", name="Retry verification")
            retry.focus()
            page.keyboard.press("Enter")
            approve = page.get_by_role("button", name="Approve selected installations")
            assert approve.is_enabled()
            approve.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("calls.length === 2")
            capture(page, key + "-pending")
            page.evaluate("""next => calls[1].resolve({
                dependency_status:next, approvals:[{approval_id:'fixture-receipt'}],
                continuation:{ready:false,next_action:'Verification remains blocked.'}
            })""", canonical)
            page.get_by_text("Verification remains blocked.", exact=False).wait_for()
            capture(page, key + "-approval-first")
            page.evaluate("""next => calls[0].reject(Object.assign(new Error('Retry refused.'), {
                body:{refusal:{detail:'Retry refused.'},dependency_status:next}
            }))""", baseline.populated)
            page.get_by_text("Retry refused.", exact=False).wait_for()
            if revision == "working":
                page.wait_for_function("reads.length === 1")
                capture(page, key + "-reconcile")
                page.evaluate("""next => finishRead({ok:true,json:async()=>({
                    meta:{software_dependency_status:next}
                })})""", canonical)
                page.locator(".dependency-review-warning").filter(has_text="Current canonical evidence.").wait_for()
            result = capture(page, key + "-final")
            result["requests"] = page.evaluate("calls.map(({path,payload})=>({path,payload}))")
            assert result["requests"][1]["payload"]["entries"] == [{
                "dependency_id": baseline.binding["dependency_id"], "binding": baseline.binding,
            }]
            if revision == "working":
                assert result["applied"] == [{
                    "revision": canonical["manifest"]["revision"], "approval": "current",
                }]
                assert not approve.count()
                assert result["focus"]["tag"] == "P"
                assert "Installation approval saved." in result["text"]
                assert "Retry refused." in result["text"]
                assert result["documentWidth"] <= width
            else:
                assert result["applied"][-1] == {"revision": 4, "approval": "missing"}
            page.close()
    browser.close()

(output / "browser.json").write_text(json.dumps({
    "revision": revision, "assets": assets, "observations": observations,
    "screenshots": screenshots,
}, indent=2) + "\n")
