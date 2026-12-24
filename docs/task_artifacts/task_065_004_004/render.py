"""Run with PYTHONPATH=. from the candidate checkout and a new output directory."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from cascade.board.store import move_doc
from tests.war_room.test_ui_render import ui_server


def show_pending_review(route):
    """Supply only review state. The local server owns the document and attachment."""
    board = route.fetch().json()
    feature = next(
        row for column in board["features"].values()
        for row in column if row["id"] == "feat_001"
    )
    feature["merged_attention"] = True
    feature["review"] = {
        "state": "awaiting_review",
        "delivery_status": "repair_in_progress",
        "accountable_feature_id": "feat_001",
        "implementation_complete": True,
        "url": "https://example.org/pull/342",
        "repair": {"phase": "review_pending", "action_id": "review:1"},
        "recovery": {
            "operation": "publish_repair_review",
            "updated_at": "2026-12-24T10:00Z",
        },
        "evidence": {"observed_at": "2026-12-24T10:00Z", "freshness": "current"},
    }
    route.fulfill(json=board)


def inspect_room(browser, base, width, output):
    page = browser.new_page(viewport={"width": width, "height": 900})
    page.route("**/api/board*", show_pending_review)
    page.goto(base)
    row = page.locator('.board-row[data-id="feat_001"]')
    row.wait_for(timeout=15000)
    assert "Publish the repair" in row.inner_text()
    overflow = row.evaluate("row => row.scrollWidth - row.clientWidth")
    link = row.get_by_role("link", name="Open review", exact=True)
    link.focus()
    assert link.evaluate("link => link === document.activeElement")
    row.screenshot(path=output / f"board-{width}.png")
    with page.expect_response(lambda response: response.url == base + "/api/attach") as response:
        row.get_by_role("button", name="Open team", exact=True).click()
    assert response.value.ok
    room = page.locator("#feature-room-review-state")
    room.get_by_text("Publish the repair", exact=False).first.wait_for()
    room.screenshot(path=output / f"room-{width}.png")
    assert room.get_by_role("link", name="Open original review").get_attribute("href") == (
        "https://example.org/pull/342"
    )
    print(json.dumps({"width": width, "overflow": overflow, "attach": response.value.status}))
    page.close()


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    destination.mkdir()
    with TemporaryDirectory() as folder, sync_playwright() as runtime:
        fixture = ui_server.__wrapped__(Path(folder))
        try:
            address, root = next(fixture)
            move_doc("feat_001", "active", root=root)
            browser = runtime.chromium.launch()
            for width in (390, 1280):
                inspect_room(browser, address, width, destination)
            browser.close()
        finally:
            fixture.close()
