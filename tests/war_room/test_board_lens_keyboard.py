"""Keyboard and pointer lens selection through the production Board host."""

import importlib.util
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

ROOT = Path(__file__).resolve().parents[2]
REPLAY = ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py"


@pytest.mark.parametrize("width", [1280, 390])
def test_board_lens_keyboard(width, tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    expect = playwright.expect
    spec = importlib.util.spec_from_file_location("board_lens_replay", REPLAY)
    replay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)

    class LensFixture(replay.Fixture):
        def __init__(self, page):
            super().__init__(page, "board", "populated")
            self.ready_projection = None
            self.defer = False
            self.remove = None

        def projection(self, query):
            lanes = ("1_backlog", "2_active", "3_completed")
            statuses = ("backlog", "active", "completed")
            board = {tier: {lane: [] for lane in lanes} for tier in ("epics", "features", "tasks")}
            epic_scope = query.get("epic", ["epic_920"])[0]
            feature_scope = query.get("feature", [None])[0]
            room = query.get("room_feature", [None])[0]
            for epic_no, epic_lane, status in zip((910, 920, 930), lanes, statuses):
                epic = f"epic_{epic_no}"
                board["epics"][epic_lane].append({
                    "id": epic, "title": f"Delivery group {epic_no}", "tier": "epic", "status": status,
                })
                if epic_no == 920:
                    board["epics"][epic_lane][0].update(
                        team_phase="planning", plan_readiness=replay.populated["planning_readiness"],
                        software_dependency_status=self.ready_projection or {**replay.populated, "epic_id": epic},
                    )
                for index, lane, feature_status in zip((1, 2, 3), lanes, statuses):
                    feature = f"feat_{epic_no + index}"
                    if feature == self.remove:
                        continue
                    if epic == epic_scope or feature == room:
                        board["features"][lane].append({
                            "id": feature, "title": f"Verify delivery {feature}", "tier": "feature",
                            "status": feature_status, "parent": epic,
                        })
                    if feature == feature_scope:
                        board["tasks"]["1_backlog"].append({
                            "id": f"task_{epic_no + index}", "title": "Inspect evidence",
                            "tier": "task", "status": "backlog", "parent": feature,
                        })
            return board

        def respond(self, route):
            url = urlparse(route.request.url)
            if url.path not in ("/api/board", "/api/attach"):
                return super().respond(route)
            record = {"method": route.request.method, "path": url.path, "query": url.query}
            self.requests.append(record)
            if url.path == "/api/attach":
                record["payload"] = route.request.post_data_json
                self.fulfill(route, record, json={})
            elif self.defer:
                assert "board" not in self.held
                self.held["board"] = (route, record)
            else:
                self.fulfill(route, record, json=self.projection(parse_qs(url.query)))

        def wait_board(self, **expected):
            for _ in range(200):
                if "board" in self.held:
                    break
                self.page.wait_for_timeout(20)
            assert "board" in self.held, "focused board GET did not arrive"
            query = parse_qs(self.held["board"][1]["query"])
            assert query["view"] == ["focused"]
            for key in ("epic", "feature", "room_feature"):
                assert query.get(key) == ([expected[key]] if key in expected else None), query
            return query

        def settle(self, control, *, failure=False, **expected):
            query = self.wait_board(**expected)
            if failure:
                self.release("board", 503, json={"error": "Fixture read failed"})
                expect(self.page.locator("#board-load-status")).to_contain_text("last loaded board")
            else:
                previous = control.element_handle()
                self.release("board", json=self.projection(query))
                self.page.wait_for_function("(node) => !node.isConnected", arg=previous)
                expect(control).to_be_focused()

    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        page = browser.new_page(viewport={"width": width, "height": 900})
        fixture = LensFixture(page)
        if width == 390:
            page.context.add_cookies([{"name": "cascade_human_session", "value": "expired",
                                       "url": "http://fixture.invalid"}])
        page.goto("http://fixture.invalid/war-room")

        def row(work_id):
            return page.locator(f'.board-row[data-id="{work_id}"]')

        def lens(work_id):
            label = "Show features" if work_id.startswith("epic_") else "Show tasks"
            return row(work_id).get_by_role("button", name=f"{label} for {work_id}", exact=True)

        def press(control, key, selected):
            # Verify the native control is in the sequential tab order.
            control.focus()
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")
            expect(control).to_be_focused()
            page.keyboard.press(key)
            expect(control).to_have_attribute("aria-pressed", str(selected).lower())
            expect(control).to_be_focused()
            expect(control).to_have_js_property("tagName", "BUTTON")

        for tier in ("epics", "features"):
            page.locator(f'[data-board-tier="{tier}"][data-board-completed-collapse]').click()
        expect(row("feat_922")).to_be_visible()
        # Approval review is reachable from the collapsed planning card, before sign-off.
        card = row("epic_920")
        panel = card.get_by_role("region", name="Software dependency review for epic_920")
        expect(card.get_by_role("button", name="View plan")).to_be_disabled()
        expect(panel).to_be_hidden()
        review = card.get_by_role("button", name="Review dependencies")
        expect(review).to_be_visible()
        if width == 390:
            review.click()
        else:
            review.press("Enter")
        expect(panel).to_be_focused()
        expect(panel.get_by_text("Software dependencies", exact=True)).to_be_in_viewport()
        approve = panel.get_by_role("button", name="Approve selected installations")
        expect(approve).to_be_disabled()
        choice = panel.get_by_role("checkbox").first
        expect(choice).not_to_be_checked()
        choice.focus()
        expect(choice).to_be_focused()
        choice.press("Space")
        expect(approve).to_be_enabled()
        posts = []
        current = {**replay.populated, "epic_id": "epic_920", "manifest": {"revision": 5}}

        def respond_action(route):
            posts.append(route.request.post_data_json)
            if len(posts) == 1:
                route.fulfill(status=409, json={"refusal": {"detail": "Manifest changed"},
                                                "dependency_status": current})
            elif len(posts) == 2:
                saved = {**replay.row, "installation_approval": {"state": "current",
                         "current": [{"approval_id": "saved", "approver_id": "local:operator",
                                      "approved_at": "now"}]}}
                route.fulfill(json={"approvals": [{}], "continuation": {"ready": False},
                                    "dependency_status": {**current, "dependencies": [saved]}})
            else:
                route.fulfill(json={"ping": {"ready": True}, "dependency_status": {
                    **current, "status": "ready", "dependencies": []}})

        page.route("**/api/approve_dependency_installations", respond_action)
        page.route("**/api/ping_dependency_team", respond_action)
        approve.press("Enter")
        status = panel.locator(".dependency-review-feedback")
        expect(status).to_contain_text("Manifest changed")
        expect(status).to_be_focused()
        expect(choice).not_to_be_checked()
        expect(approve).to_be_disabled()
        choice.click()
        approve.click()
        expect(status).to_contain_text("Installation approval saved")
        expect(status).to_contain_text("Verification is still blocked")
        expect(panel.get_by_text("Current approval", exact=False).first).to_be_visible()
        assert posts[1] == {"epic_id": "epic_920", "manifest_revision": 5,
                            "entries": [{"dependency_id": "dep_renderer", "binding": replay.binding}]}
        panel.get_by_role("button", name="Retry verification").press("Enter")
        expect(status).to_contain_text("Dependencies verified")
        assert len(posts) == 3

        # Let the real board poll replace the row before and after admission.
        page.clock.install()
        for outcome, message in (("queued", "Planning queued"), ("retry_required", "Planning did not start")):
            page.evaluate("localStorage.clear()")
            page.reload()
            review.click()
            choice.check()
            pending = []
            page.route("**/api/approve_dependency_installations", lambda route: pending.append(route))
            with page.expect_request("**/api/approve_dependency_installations"):
                approve.press("Enter")

            def poll():
                old = card.element_handle()
                page.clock.fast_forward(61000)
                page.wait_for_function("row => !row.isConnected", arg=old)

            poll()
            expect(status).to_contain_text("Approving installation")
            assert len(pending) == 1
            fixture.defer = True
            old_card = card.element_handle()
            with page.expect_request("**/api/board?*"):
                page.clock.fast_forward(61000)
            stale_board = fixture.projection({})
            saved_row = {**replay.row, "status": "ready", "installation_approval": {
                "state": "current", "current": [{"approval_id": "saved", "approver_id": "local:operator",
                                                  "approved_at": "now"}]}}
            fixture.ready_projection = {**replay.populated, "epic_id": "epic_920", "bootstrap": None,
                                        "dependencies": [saved_row], "status": "ready"}
            pending[0].fulfill(json={"approvals": [{"approval_id": "saved"}],
                                     "dependency_status": fixture.ready_projection,
                                     "continuation": {"ready": True, "planning_resumed": False,
                                                      "planning_status": outcome}})
            expect(status).to_contain_text(message)
            fixture.defer = False
            fixture.release("board", json=stale_board)
            page.wait_for_function("row => !row.isConnected", arg=old_card)
            expect(status).to_contain_text(message)
            poll()
            expect(status).to_be_visible()
            expect(status).to_contain_text(message)
            assert panel.inner_text().count(message) == 1
            expect(panel.get_by_role("button", name="Retry planning")).to_have_count(
                int(outcome == "retry_required"))
            saved_row["installation_approval"]["current"][0]["approval_id"] = "replacement"
            poll()
            expect(panel).not_to_contain_text(message)
            fixture.ready_projection = None
            page.unroute("**/api/approve_dependency_installations")
        page.evaluate("localStorage.clear()")

        # Lose the acknowledgement after verification. Only the canonical read
        # establishes which binding was approved and which work remains.
        verified = {**replay.row, "status": "ready", "installation_approval": {
            "state": "current", "current": [{"approval_id": "recovered",
                "approver_id": "local:operator", "approved_at": "now"}]}}
        refreshed = {**replay.populated, "epic_id": "epic_920", "bootstrap": None,
                     "dependencies": [verified], "status": "ready"}
        if width == 390:
            refreshed["dependencies"].append({**replay.row, "dependency_id": "remaining"})
            refreshed["status"] = "dependency_blocked"
        page.route("**/api/doc/epic_920?*", lambda route: route.fulfill(
            json={"sha": "current", "meta": {"id": "epic_920"}}))
        page.route("**/api/plan/epic_920/review-state?*", lambda route: route.fulfill(json={
            "work_id": "epic_920", "document_sha": "current",
            "meta": {"software_dependency_status": refreshed}}))

        def disconnect(route):
            posts.append(route.request.post_data_json)
            route.abort()

        page.route("**/api/approve_dependency_installations", disconnect)
        page.reload()
        for tier in ("epics", "features"):
            page.locator(f'[data-board-tier="{tier}"][data-board-completed-collapse]').click()
        review.click()
        choice.check()
        approve.press("Enter")
        expect(status).to_contain_text("Installation approval saved")
        expect(status).to_contain_text("Remaining prerequisites" if width == 390 else "Dependencies verified")
        expect(panel.get_by_text("Current approval recovered", exact=False)).to_be_visible()
        assert len(posts) == 4
        if width != 390:
            expect(panel.get_by_text("Planning status unknown", exact=False)).to_be_visible()

            def queue_retry(route):
                assert route.request.post_data_json == posts[-1]
                route.fulfill(json={"approvals": [{"approval_id": "recovered"}],
                                    "dependency_status": refreshed,
                                    "continuation": {"ready": True, "planning_resumed": False,
                                                     "planning_status": "queued"}})

            page.route("**/api/approve_dependency_installations", queue_retry)
            panel.get_by_role("button", name="Retry planning").press("Enter")
            expect(status).to_contain_text("Planning queued")
        page.reload()
        for tier in ("epics", "features"):
            page.locator(f'[data-board-tier="{tier}"][data-board-completed-collapse]').click()
        review.click()
        expect(panel).to_be_visible()
        expect(card.get_by_role("button", name="View plan")).to_be_disabled()
        expect(lens("epic_920")).to_have_attribute("aria-pressed", "false")
        # Disclosure within a card is independent of the card's lens.
        details = card.locator(".board-card-details > summary")
        details.press("Enter")
        expect(panel).to_be_hidden()
        details.press("Enter")
        expect(lens("epic_920")).to_have_attribute("aria-pressed", "false")
        summary = row("epic_920").get_by_text("Exact installation binding", exact=True)
        summary.click()
        expect(summary.locator("..")).not_to_have_attribute("open", "")
        expect(lens("epic_920")).to_have_attribute("aria-pressed", "false")
        # Establish a real attachment through its independent nested action.
        row("feat_922").get_by_role("button", name="Open team").click()
        expect(page.locator("#attachment-label")).to_have_text("Attached: feat_922")
        expect(lens("feat_922")).to_have_attribute("aria-pressed", "true")
        expect(row("task_922")).to_be_visible()
        fixture.defer = True
        press(lens("feat_922"), "Space", False)
        fixture.settle(lens("feat_922"), epic="epic_920", room_feature="feat_922")
        expect(row("task_922")).to_have_count(0)
        # Clear the Epic lens before testing all three Epic lanes.
        press(lens("epic_920"), "Enter", False)
        fixture.settle(lens("epic_920"), room_feature="feat_922")

        for number in (910, 920, 930):
            epic = f"epic_{number}"
            control = lens(epic)
            press(control, "Enter", True)
            fixture.settle(control, epic=epic, room_feature="feat_922")
            expect(row(f"feat_{number + 1}")).to_be_visible()
            fixture.snapshots.append({"epic": epic, "aria": control.aria_snapshot(),
                                      "geometry": control.bounding_box()})
            if number == 910:
                page.screenshot(path=tmp_path / f"epic-{width}.png")
            # Pointer title and native keyboard toggle share the same selection.
            row(epic).locator(".board-row-title").click()
            expect(control).to_have_attribute("aria-pressed", "false")
            fixture.settle(control, room_feature="feat_922")

        for number in (921, 922, 923):
            feature = f"feat_{number}"
            control = lens(feature)
            press(control, "Space", True)
            fixture.settle(control, epic="epic_920", feature=feature, room_feature="feat_922")
            expect(row(f"task_{number}")).to_be_visible()
            geometry = control.evaluate("""button => {
                const r = button.getBoundingClientRect(), s = getComputedStyle(button);
                return {width: r.width, height: r.height, x: r.x, y: r.y,
                    outline: s.outlineStyle, outlineWidth: s.outlineWidth,
                    focusVisible: button.matches(':focus-visible'),
                    documentWidth: document.documentElement.scrollWidth};
            }""")
            assert geometry["height"] >= 32 and geometry["documentWidth"] <= width
            assert geometry["focusVisible"] and geometry["outlineWidth"] == "2px"
            fixture.snapshots.append({"feature": feature, "geometry": geometry,
                                      "aria": control.aria_snapshot()})
            if number == 921:
                page.screenshot(path=tmp_path / f"feature-{width}.png")
            control.click()
            expect(control).to_have_attribute("aria-pressed", "false")
            fixture.settle(control, epic="epic_920", room_feature="feat_922")
            expect(row(f"task_{number}")).to_have_count(0)

        # An obsolete response must never render after a second selection.
        first, second = lens("feat_921"), lens("feat_923")
        press(first, "Enter", True)
        old_query = fixture.wait_board(epic="epic_920", feature="feat_921", room_feature="feat_922")
        # A read can arrive while a pointer is pressed on another lens.
        second.scroll_into_view_if_needed()
        box = second.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        obsolete = fixture.projection(old_query)
        obsolete["epics"]["2_active"][0]["title"] = "Obsolete response"
        fixture.release("board", json=obsolete)
        # Allow the response and the cancellation lookup to settle while pressed.
        page.wait_for_timeout(150)
        expect(page.get_by_text("Obsolete response")).to_have_count(0)
        page.mouse.up()
        expect(second).to_have_attribute("aria-pressed", "true")
        fixture.settle(second, failure=True, epic="epic_920", feature="feat_923", room_feature="feat_922")
        expect(page.get_by_text("Obsolete response")).to_have_count(0)
        expect(row("feat_921")).to_be_visible()
        expect(row("task_921")).to_have_count(0)
        expect(second).to_be_focused()
        expect(second).to_have_attribute("aria-pressed", "true")
        page.screenshot(path=tmp_path / f"failure-{width}.png")
        page.locator("#board-load-status").screenshot(path=tmp_path / f"status-{width}.png")
        retry = page.locator("#btn-retry-board")
        retry.focus()
        page.keyboard.press("Enter")
        query = fixture.wait_board(epic="epic_920", feature="feat_923", room_feature="feat_922")
        fixture.release("board", json=fixture.projection(query))
        expect(row("task_923")).to_be_visible()
        expect(page.locator("#board-heading")).to_be_focused()
        # Simulate disappearance on the next selected read.
        press(second, "Enter", False)
        fixture.settle(second, epic="epic_920", room_feature="feat_922")
        press(second, "Enter", True)
        query = fixture.wait_board(epic="epic_920", feature="feat_923", room_feature="feat_922")
        fixture.remove = "feat_923"
        fixture.release("board", json=fixture.projection(query))
        expect(row("feat_923")).to_have_count(0)
        expect(page.locator("#board-heading")).to_be_focused()
        expect(page.locator("#attachment-label")).to_have_text("Attached: feat_922")
        assert [r for r in fixture.requests if r["method"] == "POST"] == [{
            "method": "POST", "path": "/api/attach", "query": "",
            "payload": {"graph_id": "feat_922"}, "status": 200,
        }]
        assert not fixture.errors, fixture.errors
        (tmp_path / f"observations-{width}.json").write_text(json.dumps({
            "chromium": browser.version, "sources": replay.source_hashes(),
            "viewport": [width, 900], "observations": fixture.snapshots,
            "requests": [r for r in fixture.requests if r["path"] in ("/api/board", "/api/attach")],
        }, indent=2) + "\n")
        browser.close()
