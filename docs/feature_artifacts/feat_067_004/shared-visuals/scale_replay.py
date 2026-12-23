"""Measure representative production-style controls at enlarged root text and reduced motion."""
import importlib.util
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "baseline", ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py"
)
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)
output = Path(sys.argv[1])
output.mkdir(parents=True)
observations = []

with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    for width in (1440, 390):
        for theme in ("dark", "light"):
            page = browser.new_page(
                viewport={"width": width, "height": 900},
                color_scheme=theme, reduced_motion="reduce",
            )
            fixture = baseline.Fixture(page, "plan", "missing")
            page.goto(f"http://fixture.invalid/plan/{baseline.EPIC}")
            page.locator("#plan-loading").wait_for()
            fixture.release("plan", 404, json={"error": "Fixture plan missing"})
            target = page.locator("#plan-error")
            target.wait_for()
            page.evaluate("document.documentElement.style.fontSize='200%'")
            retry = page.get_by_role("button", name="Retry plan")
            retry.focus()
            observation = target.evaluate(baseline.MEASURE)
            name = f"{width}-{theme}-enlarged-plan-error"
            file = output / f"{name}.png"
            target.screenshot(path=file)
            observation.update(case=name, screenshot=baseline.digest(file))
            observations.append(observation)
            assert observation["documentWidth"] == width
            assert retry.is_enabled()
            fixture.state = "populated"
            retry.press("Enter")
            page.locator("#plan-body").wait_for()
            page.get_by_role("button", name="Comment on source line", exact=False).first.focus()
            observations.append({
                "case": f"{width}-{theme}-enlarged-plan-loaded",
                "viewport": width,
                "documentWidth": page.evaluate("document.documentElement.scrollWidth"),
                "gutterTransition": page.locator(".plan-gutter-add").first.evaluate(
                    "node => getComputedStyle(node).transitionDuration"
                ),
            })
            assert not fixture.errors
            page.close()
        page = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce", color_scheme="dark")
        fixture = baseline.Fixture(page, "board", "recovery")
        page.goto("http://fixture.invalid/war-room")
        trigger = page.get_by_role("button", name="Change provider", exact=True).first
        trigger.focus()
        trigger.press("Enter")
        dialog = page.locator("#provider-recovery-dialog")
        dialog.wait_for()
        page.evaluate("document.documentElement.style.fontSize='200%'")
        observation = dialog.evaluate(baseline.MEASURE)
        name = f"{width}-dark-enlarged-provider"
        file = output / f"{name}.png"
        dialog.screenshot(path=file)
        observation.update(case=name, screenshot=baseline.digest(file))
        observations.append(observation)
        fixture.release("inventory", 503, json={"error": "Fixture inventory offline"})
        dialog.get_by_text("Could not refresh model inventory", exact=False).wait_for()
        page.keyboard.press("Escape")
        dialog.wait_for(state="hidden")
        assert not fixture.errors
        page.close()
    browser.close()
(output / "browser.json").write_text(json.dumps({
    "sources": baseline.source_hashes(),
    "observations": observations,
}, indent=2) + "\n")
