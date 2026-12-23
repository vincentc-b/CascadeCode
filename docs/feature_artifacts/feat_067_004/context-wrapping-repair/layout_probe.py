"""Observe production War Room CSS at the original lifecycle assertion phases.

Replay with pytest -p layout_probe and the unchanged epic-close lifecycle node.
TASK012_OUT names a fresh evidence directory; TASK012_REQUIRE_WRAP=1 gates geometry.
Only the stress cases intercept flight reads, with explicit synthetic payloads.
TASK012_BASELINE_REV optionally serves the exact admitted CSS Git blob for comparison.
TASK012_BLOCKED_ONLY=1 limits observations to actual blocked data.
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

OUT = Path(os.environ["TASK012_OUT"])
REQUIRE_WRAP = os.environ.get("TASK012_REQUIRE_WRAP") == "1"
BLOCKED_ONLY = os.environ.get("TASK012_BLOCKED_ONLY") == "1"
WIDTHS = (1440, 720, 390)
LONG_ID = "evidence_" + "0123456789abcdef" * 12
LONG_PATH = "docs/features/2_active/" + LONG_ID + ".md"
ROOT = Path(__file__).resolve().parents[4]
CSS_PATH = "cascade/war_room/static/war_room.css"
BASELINE_REV = os.environ.get("TASK012_BASELINE_REV")
CSS_BYTES = (subprocess.check_output(["git", "show", f"{BASELINE_REV}:{CSS_PATH}"])
             if BASELINE_REV else (ROOT / CSS_PATH).read_bytes())

# Measure actual rendered text fragments, including mixed inline descendants.
# Compare against the immediate evidence container and the Context column.
GEOMETRY = """() => {
  const rect = el => el.getBoundingClientRect();
  const context = rect(document.querySelector('#room-panels'));
  const board = rect(document.querySelector('#war-room-board'));
  const roots = [...document.querySelectorAll('#epic-room-review-state, #flight-report-body')];
  function textRects(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const lines = [];
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) {
        if (!r.width || !r.height) continue;
        lines.push({text: node.textContent, left:r.left, right:r.right,
                    top:r.top, bottom:r.bottom});
      }
    }
    return lines;
  }
  const accountability = [...document.querySelectorAll(
    '#war-room-board .feature-review-accountability, #war-room-board .epic-review-recovery, #war-room-board .epic-close-delivery-evidence'
  )].flatMap(textRects);
  const evidence = roots.map(root => {
    const bounds = rect(root);
    const lines = textRects(root);
    return {id:root.id, text:root.textContent, bounds:bounds.toJSON(),
      links:[...root.querySelectorAll('a')].map(a=>({text:a.textContent,href:a.getAttribute('href')})),
      scrollWidth:root.scrollWidth, clientWidth:root.clientWidth,
      lineCount:lines.length,
      outside:lines.filter(r=>r.right>bounds.right+1 || r.left<bounds.left-1).map(r=>({
        ...r, outsideLocal:Math.max(r.right-bounds.right,bounds.left-r.left,0),
        outsideContext:Math.max(r.right-context.right,context.left-r.left,0),
        intoBoard:r.bottom>board.top && r.top<board.bottom ?
          Math.max(0,Math.min(r.right,board.right)-Math.max(r.left,board.left)):0,
        accountabilityOverlap:accountability.filter(a=>a.top<r.bottom && a.bottom>r.top && a.left<r.right && a.right>r.left)
      }))
    };
  });
  return {viewport:innerWidth, documentWidth:document.documentElement.scrollWidth,
          context:context.toJSON(), board:board.toJSON(), evidence};
}"""


def observe(page, label, cases, browser_version):
    result = page.evaluate(GEOMETRY)
    result.update(label=label, browser=browser_version)
    cases.append(result)
    if REQUIRE_WRAP:
        assert result["documentWidth"] <= result["viewport"], result
        for evidence in result["evidence"]:
            assert evidence["lineCount"], evidence
            assert evidence["scrollWidth"] <= evidence["clientWidth"] + 1, evidence
            assert not evidence["outside"], evidence
    return result


def observe_phase(env, sequence):
    base = env["WAR_ROOM_BASE"]
    phase = env["EPIC_CLOSE_FLOW_PHASE"]
    cases = []
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        for width in WIDTHS:
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base + "/") else route.abort())
            if BASELINE_REV:
                page.route("**/static/war_room.css*", lambda route: route.fulfill(
                    body=CSS_BYTES, content_type="text/css"))
            page.goto(base + "/", wait_until="domcontentloaded")
            row = page.locator(f'[data-id="{env["EPIC_ID"]}"].board-row')
            review = page.locator("#epic-room-review-state")
            flight = page.locator("#flight-report-body")
            blocked = phase == "blocked_finish"
            expect(review.locator(".epic-close-status")).to_have_text(
                "Close blocked" if blocked else "Implementation review pending", timeout=15000)
            expect(flight.locator("li").first).to_be_visible(timeout=15000)
            link = review.get_by_role("link", name="Open implementation review")
            expect(link).to_have_attribute("href", env["EXPECT_REVIEW_URL"])
            link.focus()
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")
            expect(link).to_be_focused()
            button = row.get_by_role("button", name="Finish close")
            if blocked:
                expect(button).to_be_enabled()
                expect(row.locator(".epic-close-blocker")).to_have_text(env["EXPECT_BLOCKER_MESSAGE"])
            else:
                expect(button).to_have_count(0)
            result = observe(page, f"{sequence}-{phase}-{width}-actual", cases, browser.version)
            flight.scroll_into_view_if_needed()
            page.screenshot(path=str(OUT / (result["label"] + ".png")))
            if blocked and not BLOCKED_ONLY:
                button.scroll_into_view_if_needed()
                button.focus()
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("Tab")
                expect(button).to_be_focused()
                expect(button).to_be_in_viewport()
                box = button.bounding_box()
                assert page.evaluate("([x,y]) => document.elementFromPoint(x,y)?.textContent",
                                     [box["x"]+box["width"]/2, box["y"]+box["height"]/2]) == "Finish close"
                result["action"] = {"bounds":box, "enabled":True, "keyboard":True,
                                    "focusVisible":button.evaluate("el => el.matches(':focus-visible')"),
                                    "hit":"Finish close"}
                assert result["action"]["focusVisible"]
                page.screenshot(path=str(OUT / f"{sequence}-{width}-action.png"))
                # Preserve the actual fixture read and add stress cases via the
                # production /api/flight renderer with realistic response data.
                payload = page.request.get(base + "/api/flight").json()
                feature = payload["features"][0]
                feature["branch"] = LONG_ID
                ident = feature["work_id"]
                payload["changed_paths"][ident].append(LONG_PATH)
                payload["overlaps"] = [{"work_ids":[ident, env["EPIC_ID"]], "paths":[LONG_PATH,LONG_ID]}]
                page.route("**/api/flight", lambda route: route.fulfill(json=payload))
                page.reload(wait_until="domcontentloaded")
                expect(flight.locator(".flight-overlap-row")).to_have_text(
                    f"{ident} vs {env['EPIC_ID']}: {LONG_PATH}, {LONG_ID}", timeout=15000)
                expect(flight.locator(".flight-feature-title").first).to_have_text(f"{ident} ({LONG_ID})")
                path_item = flight.get_by_text(LONG_PATH, exact=True)
                expect(path_item).to_have_count(1)
                assert path_item.evaluate("""el => {
                    const range = document.createRange();
                    range.selectNodeContents(el);
                    getSelection().removeAllRanges();
                    getSelection().addRange(range);
                    const selected = getSelection().toString();
                    getSelection().removeAllRanges();
                    return selected;
                }""") == LONG_PATH
                stress = observe(page, f"{width}-stress", cases, browser.version)
                flight.scroll_into_view_if_needed()
                page.screenshot(path=str(OUT / (stress["label"] + ".png")))
                if width == 1440:
                    handle = page.locator("#context-panel-resizer")
                    handle.focus()
                    handle.press("Home")
                    observe(page, "1440-stress-resized", cases, browser.version)
                    # Reflow the very same in-flight evidence.
                    page.set_viewport_size({"width":390,"height":900})
                    observe(page, "390-stress-after-resize", cases, browser.version)
                    page.set_viewport_size({"width":1440,"height":900})
                    page.locator("#btn-reset-panel-sizes").click()
                page.unroute("**/api/flight")
                page.route("**/api/flight", lambda route: route.fulfill(
                    json={"features":[],"changed_paths":{},"overlaps":[]}))
                page.reload(wait_until="domcontentloaded")
                expect(flight).to_have_text("Nothing in flight.", timeout=15000)
                observe(page, f"{width}-empty", cases, browser.version)
            page.close()
        browser.close()
    (OUT / f"{sequence}-{phase}.json").write_text(json.dumps({
        "revision":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "css_sha256":hashlib.sha256(CSS_BYTES).hexdigest(),
        "baseline_css_revision":BASELINE_REV,
        "cases":cases,
    }, indent=2)+"\n")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    if "epic_close_review_browser_flow" not in item.nodeid:
        yield
        return
    OUT.mkdir(parents=True, exist_ok=False)
    original = item.module._run_browser_phase
    sequence = 0
    with pytest.MonkeyPatch.context() as patch:
        def wrapped(**env):
            nonlocal sequence
            sequence += 1
            if not BLOCKED_ONLY or env["EPIC_CLOSE_FLOW_PHASE"] == "blocked_finish":
                observe_phase(env, sequence)
            return original(**env)
        patch.setattr(item.module, "_run_browser_phase", wrapped)
        yield
