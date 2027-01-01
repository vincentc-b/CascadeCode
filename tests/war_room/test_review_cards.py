"""Exercise operator review cards in the production board with scripted HTTP responses."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REPLAY = ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py"


@pytest.mark.parametrize("width", [1280, 390])
def test_review_actions(width, tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    expect = playwright.expect
    spec = importlib.util.spec_from_file_location("board_lens_replay", REPLAY)
    replay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)

    class ReviewFixture(replay.Fixture):
        guarded = False
        generation = 1
        merged = False
        response = "confirmed"
        hold_board = False

        def board(self):
            board = super().board()
            epic = board["epics"]["2_active"][0]
            owner = epic["id"]
            review = {
                "url": "https://example.org/project/reviews/1",
                "state": "awaiting_review", "implementation_complete": True,
                "merge_supported": self.guarded, "merge_token": "d" * 64,
                "host_merged": self.merged,
                "merge_identity": {"work_id": owner, "current_generation": self.generation, "target_branch": "feat_" + "x" * 100,
                                   "source_head": "a" * 40, "target_head": "b" * 40,
                                   "url": "https://example.org/project/reviews/1"},
                "periodic_check": {"recheck_token": "c" * 64},
            }
            epic["implementation_review"] = {
                "close_stage": "implementation_review_pending", "forge_state": "open",
                "review_url": review["url"], "recovery": review,
            }
            feature = "feat_902"
            board["features"]["2_active"].append({
                "id": feature, "tier": "feature", "title": "Verify stacked review",
                "status": "active", "parent": owner,
                "review": {
                    **review, "draft": False, "merge_supported": False,
                    "accountable_feature_id": feature, "accountable_epic_id": owner,
                    "merge_identity": {**review["merge_identity"], "work_id": feature},
                },
            })
            return board

        def respond(self, route):
            if self.hold_board and "/api/board?" in route.request.url:
                self.hold_board = False
                self.held["board"] = (route, {})
            elif route.request.url.endswith("/open-reviews/merge"):
                payload = route.request.post_data_json
                self.requests.append(payload)
                if self.response == "hold":
                    self.held["merge"] = (route, {})
                elif self.response == "denied":
                    route.fulfill(status=403, json={"error": "forbidden"})
                elif self.response == "lost":
                    route.abort()
                else:
                    route.fulfill(json={"work_id": replay.EPIC, "disposition": self.response})
            elif route.request.url.endswith("/open-reviews/recheck"):
                payload = route.request.post_data_json
                self.requests.append(payload)
                route.fulfill(json={
                    "owner_id": replay.EPIC, "outcome": "waiting",
                    "wait_type": "closeout_pending", "reason": "epic_closeout_pending",
                })
            else:
                super().respond(route)

    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        page = browser.new_page(viewport={"width": width, "height": 900},
                                color_scheme="light" if width == 390 else "dark")
        fixture = ReviewFixture(page, "board", "populated")
        page.goto("http://fixture.invalid/war-room")
        panel = page.locator(".card-review").first
        expect(panel).to_be_visible()
        expect(page.get_by_role("button", name="Merge", exact=True)).to_have_count(0)
        expect(panel).to_contain_text("feat_" + "x" * 100)
        expect(panel).to_contain_text("cannot guarantee")
        page.locator(".board-card-details").first.locator("summary").first.press("Enter")
        feature = page.locator('.board-row[data-id="feat_902"]')
        expect(feature.locator(".card-review")).to_contain_text("cannot guarantee")
        expect(feature.get_by_role("link", name="Open review", exact=True)).to_be_visible()
        page.evaluate("document.documentElement.style.fontSize = '125%'")
        assert page.locator(".card-review").evaluate_all(
            "nodes => nodes.every(node => node.clientWidth && node.scrollWidth <= node.clientWidth)"
        )
        control = page.get_by_role("button", name="Recheck now").first
        page.screenshot(path=tmp_path / "fallback.png", full_page=True)
        # An older poll is already in flight when the operator merges at the host.
        stale = fixture.board()
        fixture.hold_board = True
        with page.expect_request("**/api/board?*"):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        fixture.merged = True
        control.press("Enter")
        expect(panel).to_contain_text("closeout pending")
        expect(control).to_be_focused()
        expect(page.locator(".board-card-details").first).to_have_attribute("open", "")
        expect(panel).to_contain_text("Owner:")
        assert {"work_id": replay.EPIC, "recheck_token": "c" * 64} in fixture.requests
        expect(panel).to_contain_text("Host merge confirmed")
        pending = panel.element_handle()
        with page.expect_request("**/api/board?*"):
            fixture.release("board", json=stale)
        page.wait_for_function("node => !node.isConnected", arg=pending)
        expect(panel).to_contain_text("Host merge confirmed")
        expect(panel).to_contain_text("closeout pending")
        expect(control).to_be_focused()
        expect(page.get_by_role("link", name="Open implementation review").first).to_have_attribute(
            "href", "https://example.org/project/reviews/1")
        expect(panel).to_be_visible()
        page.screenshot(path=tmp_path / "closeout.png", full_page=True)
        page.reload()
        expect(panel).to_contain_text("Host merge confirmed")
        assert not any("merge_token" in request for request in fixture.requests)

        if width == 1280:
            fixture.merged = False
            fixture.guarded = True
            merge = page.get_by_role("button", name="Merge", exact=True).first
            for disposition, message in [
                ("queued", "queued"), ("lost", "unknown"), ("refused", "refused"),
                ("denied", "Permission denied"), ("changed", "Review changed"), ("confirmed", "Host merge confirmed"),
            ]:
                fixture.response = disposition
                page.reload()
                merge.press("Enter")
                expect(panel).to_contain_text(message)
                expect(control).to_be_visible()
                assert {"work_id": replay.EPIC, "merge_token": "d" * 64} in fixture.requests
            # Hold a pre-confirmation board while the operator submits.
            page.reload()
            expect(merge).to_be_visible()
            stale = fixture.board()
            fixture.hold_board = True
            with page.expect_request("**/api/board?*"):
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            merge.click()
            expect(panel).to_contain_text("Host merge confirmed")
            with page.expect_request("**/api/board?*"):
                fixture.release("board", json=stale)
            expect(panel).to_contain_text("Host merge confirmed")
            page.reload()
            fixture.response = "hold"
            with page.expect_request("**/open-reviews/merge"):
                merge.click()
            fixture.generation += 1
            feature_panel = feature.locator(".card-review")
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(panel).to_contain_text("Review changed")
            fixture.release("merge", json={"work_id": replay.EPIC, "disposition": "confirmed"})
            expect(merge).to_be_enabled()
            expect(panel).not_to_contain_text("Host merge confirmed")
            expect(feature_panel).to_contain_text("cannot guarantee")
            expect(feature_panel).not_to_contain_text("Host merge confirmed")
        assert not fixture.errors
        browser.close()
