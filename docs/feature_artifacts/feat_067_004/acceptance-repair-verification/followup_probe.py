"""Read-only observations around the unchanged rollup and close-review nodes."""
import json
import os
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

OUT = Path(os.environ["TASK010_FOLLOWUP_OUT"])


def save(name, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(data, indent=2) + "\n")


def revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def observe_rollup(item):
    from cascade.review import feature_delivery_satisfies_integration, feature_delivery_view

    scenario = item.funcargs["lifecycle_scenario"]
    ident = scenario.ids.feature_gate
    registry = json.loads((scenario.root / ".cascade/reviews.json").read_text())
    delivery = feature_delivery_view(ident, root=scenario.root)
    save("rollup-gate.json", {
        "revision": revision(), "node": item.nodeid,
        "registry": registry[ident], "delivery": delivery,
        "permits_integration": feature_delivery_satisfies_integration(delivery),
    })


def observe_blocked(env):
    base = env["WAR_ROOM_BASE"]
    observations = []
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(headless=True)
        for width in (1440, 390):
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base + "/") else route.abort())
            page.goto(base + "/", wait_until="domcontentloaded")
            row = page.locator(f'[data-id="{env["EPIC_ID"]}"].board-row')
            button = row.get_by_role("button", name="Finish close")
            expect(button).to_be_enabled(timeout=15000)
            expect(row.locator(".epic-close-blocker")).to_have_text(env["EXPECT_BLOCKER_MESSAGE"])
            expect(page.locator("#flight-report-body li").first).to_be_visible(timeout=15000)
            context = page.evaluate("""() => {
              const panel = document.querySelector('#room-panels').getBoundingClientRect();
              const board = document.querySelector('#war-room-board').getBoundingClientRect();
              const elements = [...document.querySelectorAll('#epic-room-review-state *, #flight-report-body li')]
                .filter(el => el.childElementCount === 0 && el.textContent.trim());
              const lines = elements.flatMap(el => {
                const range = document.createRange();
                range.selectNodeContents(el);
                return [...range.getClientRects()].filter(r => r.right > panel.right + 1).map(r => ({
                  text: el.textContent, right: r.right,
                  outsideContext: r.right - panel.right,
                  intoBoard: r.bottom > board.top && r.top < board.bottom
                      ? Math.max(0, Math.min(r.right, board.right) - Math.max(r.left, board.left)) : 0,
                }));
              });
              return {contextRight: panel.right, boardLeft: board.left,
                      viewport: innerWidth, documentWidth: document.documentElement.scrollWidth,
                      overflowLines: lines};
            }""")
            OUT.mkdir(parents=True, exist_ok=True)
            page.locator("#flight-report-body").scroll_into_view_if_needed()
            context_screenshot = f"blocked-context-{width}.png"
            page.screenshot(path=str(OUT / context_screenshot))
            button.scroll_into_view_if_needed()
            button.focus()
            expect(button).to_be_focused()
            expect(button).to_be_in_viewport()
            box = button.bounding_box()
            hit = page.evaluate("([x,y]) => document.elementFromPoint(x,y)?.textContent",
                                [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
            assert hit == "Finish close", hit
            screenshot = f"blocked-action-{width}.png"
            OUT.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(OUT / screenshot))
            observations.append({
                "width": width, "browser": browser.version, "context": context,
                "action": {"bounds": box, "hit": hit, "focused": True, "enabled": True},
                "screenshot": screenshot, "contextScreenshot": context_screenshot,
            })
            page.close()
        browser.close()
    save("blocked-layout.json", {"revision": revision(), "observations": observations})


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    if "approval_to_rollup" in item.nodeid:
        yield
        observe_rollup(item)
    elif "epic_close_review_browser_flow" in item.nodeid:
        original = item.module._run_browser_phase
        with pytest.MonkeyPatch.context() as patch:
            def wrapped(**env):
                if env.get("EPIC_CLOSE_FLOW_PHASE") == "blocked_finish":
                    observe_blocked(env)
                return original(**env)
            patch.setattr(item.module, "_run_browser_phase", wrapped)
            yield
    else:
        yield
