"""Render the live fixture server at the existing Node phase boundaries."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from playwright.sync_api import sync_playwright, expect

OUT = Path(os.environ["TASK008_BROWSER_OUT"])
OUT.mkdir(exist_ok=True)
records = []

def observe(env, browser, node):
    base = env["WAR_ROOM_BASE"]
    branch = env.get("BRANCH_SYNC_FLOW_PHASE")
    review = env.get("OPEN_REVIEWS_FLOW_PHASE")
    close = env.get("EPIC_CLOSE_FLOW_PHASE")
    if branch not in (None, "behind", "disabled"):
        return
    label = branch or review or close
    for width in (1440, 390):
        context = browser.new_context(viewport={"width": width, "height": 900})
        page = context.new_page()
        requests = []
        page.on("response", lambda response: requests.append({
            "path": urlsplit(response.url).path, "status": response.status
        }) if response.url.startswith(base + "/api/") else None)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
        with page.expect_response(lambda response: urlsplit(response.url).path == "/api/board" and response.status == 200, timeout=15000):
            page.goto(base + "/", wait_until="domcontentloaded")
        if branch:
            row = page.locator('[data-id="feat_001"].board-row')
            if not row.count():
                lens = page.get_by_role("button", name="Show features for epic_001", exact=True)
                expect(lens).to_be_visible(timeout=15000)
                lens.click()
            button = row.get_by_role("button", name="Update branch", exact=True)
            expect(button).to_be_visible(timeout=15000)
            if branch == "disabled":
                expect(button).to_be_disabled()
            else:
                expect(button).to_be_enabled()
                button.focus()
                expect(button).to_be_focused()
            row.scroll_into_view_if_needed()
            content = row.inner_text()
        elif review:
            pane = page.locator("#open-reviews-pane")
            summary = pane.locator("summary")
            expect(summary).to_be_visible(timeout=15000)
            summary.focus()
            page.keyboard.press("Enter")
            expect(pane).to_have_attribute("open", "")
            status = page.locator("#open-reviews-status")
            expect(status).to_contain_text("1 open merge request." if review == "open" else "0 open merge requests.", timeout=15000)
            refresh = page.locator("#btn-refresh-open-reviews")
            expect(refresh).to_be_enabled()
            refresh.focus()
            expect(refresh).to_be_focused()
            with page.expect_response(lambda response: "/api/open-reviews" in response.url and response.request.method == "GET"):
                page.keyboard.press("Enter")
            expect(refresh).to_be_enabled(timeout=15000)
            if review == "open":
                expect(pane.locator(f'a[href="{env["EXPECT_REVIEW_URL"]}"]')).to_be_visible()
            pane.scroll_into_view_if_needed()
            content = pane.inner_text()
        else:
            row = page.locator(f'[data-id="{env["EPIC_ID"]}"].board-row')
            expect(row).to_be_visible(timeout=15000)
            status = row.locator(".epic-close-status")
            expect(status).to_have_text("Close blocked" if close == "blocked_finish" else "Implementation review pending")
            link = row.get_by_role("link", name="Open implementation review")
            expect(link).to_have_attribute("href", env["EXPECT_REVIEW_URL"])
            if close == "blocked_finish":
                expect(row.get_by_role("button", name="Finish close")).to_be_enabled()
                expect(row.locator(".epic-close-blocker")).to_have_text(env["EXPECT_BLOCKER_MESSAGE"])
            else:
                expect(row.get_by_role("button", name="Finish close")).to_have_count(0)
            page.reload(wait_until="domcontentloaded")
            expect(status).to_be_visible(timeout=15000)
            row.scroll_into_view_if_needed()
            content = row.inner_text()
        assert any(r["path"]=="/api/board" and r["status"]==200 for r in requests)
        geometry = page.evaluate("({viewport: innerWidth, documentWidth: document.documentElement.scrollWidth})")
        path = OUT / f"{len(records):02d}-{label}-{width}.png"
        page.screenshot(path=str(path))
        records.append({"node": node, "phase": label, "browser": browser.version, "viewport": width,
                        "geometry": geometry, "content": content, "requests": requests, "screenshot": path.name})
        (OUT/"browser.json").write_text(json.dumps(records,indent=2)+"\n")
        context.close()

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    module = item.module
    original = module._run_browser_phase
    from cascade.agent.providers import ProviderStatus
    from cascade.agent.discovery.inventory import get_provider_inventory
    with pytest.MonkeyPatch.context() as mp, sync_playwright() as runtime:
        mp.setattr("cascade.war_room.provider_routes.probe_providers", lambda: [ProviderStatus("codex", True, True, "cli-session")])
        mp.setattr("cascade.war_room.brief_inventory_routes.get_provider_inventory", lambda **kwargs: get_provider_inventory())
        browser = runtime.chromium.launch(headless=True)
        def wrapped(*args, **kwargs):
            observe(args[0] if args else kwargs, browser, item.nodeid)
            return original(*args, **kwargs)
        mp.setattr(module, "_run_browser_phase", wrapped)
        try:
            yield
        finally:
            browser.close()
