"""Inspect keyboard reachability of the existing non-active feature lens."""
import json
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright
from host_replay import HostFixture, qualified


class LensFixture(HostFixture):
    def board(self):
        data = super().board()
        for items in data["tasks"].values():
            for item in items:
                item["parent"] = "feat_901"
        return data


output = Path(sys.argv[1])
output.mkdir(parents=True)
observations = []
with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    for width in (1440, 390):
        page = browser.new_page(viewport={"width": width, "height": 900})
        fixture = LensFixture(page, "board")
        page.goto("http://fixture.invalid/war-room")
        row = page.locator('[data-id="feat_901"]')
        title = row.locator(".board-row-title")
        expect(title).to_be_visible()
        # The lens row is clickable, but does it have a corresponding keyboard control?
        row.focus()
        state = row.evaluate("""row => ({tag: row.tagName, tabIndex: row.tabIndex,
          role: row.getAttribute('role'), focused: document.activeElement === row,
          actions: [...row.querySelectorAll('button,a')].map(el => ({text:el.innerText,
            label:el.getAttribute('aria-label'), disabled:el.disabled}))})""")
        assert page.locator('[data-id="task_901"]').count() == 0
        title.click()
        expect(page.locator('[data-id="task_901"]')).to_be_visible()
        state.update(width=width, task_visible_after_pointer_selection=True,
                     row_aria=row.aria_snapshot(), document_width=page.evaluate("document.documentElement.scrollWidth"))
        observations.append(state)
        page.screenshot(path=output / f"lens-{width}.png")
        page.close()
    browser.close()
(output / "browser.json").write_text(json.dumps({"sources": qualified.source_hashes(), "observations": observations,
    "screenshots": {p.name: qualified.digest(p) for p in output.glob("*.png")}}, indent=2) + "\n")
