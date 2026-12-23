"""Independent production Board probe, with synthetic focused GET responses."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "replay", ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
BASELINE = "e8bcdfafbe5caf65aea29a2ada98067b7e03f6b7"
LANES = ("1_backlog", "2_active", "3_completed")
STATUSES = ("backlog", "active", "completed")


class Board(replay.Fixture):
    def __init__(self, page, baseline):
        super().__init__(page, "board", "populated")
        self.baseline = baseline
        self.manual = False
        self.removed = set()

    def data(self, query):
        data = {tier: {lane: [] for lane in LANES} for tier in ("epics", "features", "tasks")}
        epic = query.get("epic", ["epic_920"])[0]
        feature = query.get("feature", [""])[0]
        room = query.get("room_feature", [""])[0]
        for number, lane, status in zip((910, 920, 930), LANES, STATUSES):
            eid = f"epic_{number}"
            if eid not in self.removed:
                entry = {"id": eid, "title": f"Delivery {number}", "tier": "epic", "status": status}
                if number == 920:
                    entry["software_dependency_status"] = replay.populated
                data["epics"][lane].append(entry)
            for offset, flane, fstatus in zip((1, 2, 3), LANES, STATUSES):
                fid = f"feat_{number + offset}"
                if fid in self.removed or eid in self.removed:
                    continue
                if epic == eid or room == fid:
                    data["features"][flane].append({"id": fid, "parent": eid, "title": f"Inspect {fid}",
                                                    "tier": "feature", "status": fstatus})
                if feature == fid:
                    data["tasks"]["1_backlog"].append({"id": f"task_{number + offset}", "parent": fid,
                                                        "title": "Validate evidence", "tier": "task", "status": "backlog"})
        return data

    def respond(self, route):
        url = urlparse(route.request.url)
        if self.baseline and url.path in ("/static/war_room.js", "/static/war_room.css"):
            path = "cascade/war_room" + url.path
            body = subprocess.check_output(["git", "show", f"{BASELINE}:{path}"], cwd=ROOT)
            self.fulfill(route, {"path": url.path}, body=body,
                         content_type="application/javascript" if path.endswith(".js") else "text/css")
            return
        if url.path not in ("/api/board", "/api/attach"):
            return super().respond(route)
        record = {"path": url.path, "method": route.request.method, "query": url.query}
        self.requests.append(record)
        if url.path == "/api/attach":
            record["payload"] = route.request.post_data_json
            self.fulfill(route, record, json={})
        elif self.manual:
            self.held["read"] = (route, record)
        else:
            self.fulfill(route, record, json=self.data(parse_qs(url.query)))

    def pending(self, **scope):
        for _ in range(200):
            self.page.wait_for_timeout(20)
            if "read" not in self.held:
                continue
            query = parse_qs(self.held["read"][1]["query"])
            assert query.get("view") == ["focused"], query
            if all(query.get(field) == ([scope[field]] if field in scope else None)
                   for field in ("epic", "feature", "room_feature")):
                return query
            # A periodic read may already be pending when the operator toggles.
            # Resolve it so the production host can issue the new scope.
            self.release("read", json=self.data(query))
        raise AssertionError(f"missing focused request {scope}")

    def complete(self, control, **scope):
        prior = control.element_handle()
        self.release("read", json=self.data(self.pending(**scope)))
        self.page.wait_for_function("(el) => !el.isConnected", arg=prior)
        expect(control).to_be_focused()


def run_case(browser, width, baseline, output):
    page = browser.new_page(viewport={"width": width, "height": 900})
    fixture = Board(page, baseline)
    page.goto("http://fixture.invalid/war-room")

    def row(id):
        return page.locator(f'[data-id="{id}"].board-row')

    def lens(id):
        return row(id).get_by_role("button", name=f"Show {'features' if id.startswith('epic') else 'tasks'} for {id}", exact=True)

    def observe(control, name):
        expect(control).to_be_focused()
        info = control.evaluate("""el => {
          const s = getComputedStyle(el), r = el.getBoundingClientRect();
          return {pressed: el.getAttribute('aria-pressed'), focusVisible: el.matches(':focus-visible'),
            outline: s.outline, width:r.width, height:r.height, x:r.x, y:r.y,
            documentWidth:document.documentElement.scrollWidth, viewport:innerWidth};
        }""")
        assert info["documentWidth"] <= width and info["height"] >= 32, info
        fixture.snapshots.append({"name": name, "aria": control.aria_snapshot(), **info})
        return info

    def keyboard(control, key, pressed, name):
        control.focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        expect(control).to_be_focused()
        page.keyboard.press(key)
        expect(control).to_have_attribute("aria-pressed", str(pressed).lower())
        info = observe(control, name)
        assert info["focusVisible"] and "2px" in info["outline"], info

    expect(row("feat_921")).to_be_visible()
    if baseline:
        assert lens("feat_921").count() == 0
        assert lens("epic_920").count() == 0
        row("feat_921").focus()
        assert row("feat_921").evaluate("el => document.activeElement !== el && el.tabIndex === -1")
        plan = row("feat_921").get_by_role("button", name="View plan")
        assert row("feat_921").locator("button,a").count() == 1
        plan.focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        expect(plan).to_be_focused()
        fixture.snapshots.append({"baseline_feature": row("feat_921").aria_snapshot(),
                                  "baseline_epic": row("epic_920").aria_snapshot()})
        row("feat_921").locator(".board-row-title").click()
        expect(row("task_921")).to_be_visible()
        page.screenshot(path=output / f"baseline-{width}.png")
    else:
        for tier in ("epics", "features"):
            toggle = page.locator(f'[data-board-tier="{tier}"][data-board-completed-collapse]')
            if toggle.get_attribute("aria-expanded") == "false":
                toggle.focus()
                page.keyboard.press("Enter")
        row("feat_922").get_by_role("button", name="Open team").click()
        expect(page.locator("#attachment-label")).to_have_text("Attached: feat_922")
        expect(row("task_922")).to_be_visible()
        fixture.manual = True
        room = {"room_feature": "feat_922"}
        keyboard(lens("feat_922"), "Space", False, "attached feature deselection")
        fixture.complete(lens("feat_922"), epic="epic_920", **room)
        keyboard(lens("epic_920"), "Enter", False, "initial epic deselection")
        fixture.complete(lens("epic_920"), **room)
        for number in (910, 920, 930):
            eid = f"epic_{number}"
            control = lens(eid)
            keyboard(control, "Space", True, eid + " keyboard selected")
            fixture.complete(control, epic=eid, **room)
            observe(control, eid + " after GET")
            expect(row(f"feat_{number+1}")).to_be_visible()
            if number == 920:
                page.screenshot(path=output / f"epic-{width}.png")
            row(eid).locator(".board-row-title").click()
            expect(control).to_have_attribute("aria-pressed", "false")
            fixture.complete(control, **room)
            control.click()
            expect(control).to_have_attribute("aria-pressed", "true")
            fixture.complete(control, epic=eid, **room)
            keyboard(control, "Enter", False, eid + " keyboard deselected")
            fixture.complete(control, **room)
        # Return to an active Epic, then exercise all three feature lanes.
        keyboard(lens("epic_920"), "Enter", True, "active epic selected")
        fixture.complete(lens("epic_920"), epic="epic_920", **room)
        summary = row("epic_920").get_by_text("Exact installation binding", exact=True)
        before = summary.locator("..").get_attribute("open")
        summary.focus()
        page.keyboard.press("Enter")
        assert summary.locator("..").get_attribute("open") != before
        expect(lens("epic_920")).to_have_attribute("aria-pressed", "true")
        assert "read" not in fixture.held
        for number in (921, 922, 923):
            fid = f"feat_{number}"
            control = lens(fid)
            keyboard(control, "Enter", True, fid + " keyboard selected")
            fixture.complete(control, epic="epic_920", feature=fid, **room)
            expect(row(f"task_{number}")).to_be_visible()
            observe(control, fid + " after GET")
            if number == 923:
                page.screenshot(path=output / f"feature-{width}.png")
            row(fid).locator(".board-row-title").click()
            expect(control).to_have_attribute("aria-pressed", "false")
            fixture.complete(control, epic="epic_920", **room)
            expect(row(f"task_{number}")).to_have_count(0)
            control.click()
            fixture.complete(control, epic="epic_920", feature=fid, **room)
            keyboard(control, "Space", False, fid + " keyboard deselected")
            fixture.complete(control, epic="epic_920", **room)
        first, second = lens("feat_921"), lens("feat_923")
        keyboard(first, "Enter", True, "obsolete request")
        old = fixture.pending(epic="epic_920", feature="feat_921", **room)
        second.scroll_into_view_if_needed()
        box = second.bounding_box()
        page.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
        page.mouse.down()
        stale = fixture.data(old)
        stale["epics"]["2_active"][0]["title"] = "OBSOLETE DELIVERY"
        fixture.release("read", json=stale)
        page.wait_for_timeout(150)
        expect(page.get_by_text("OBSOLETE DELIVERY")).to_have_count(0)
        page.mouse.up()
        fixture.pending(epic="epic_920", feature="feat_923", **room)
        fixture.release("read", 503, json={"error": "Independent read refusal"})
        expect(page.locator("#board-load-status")).to_contain_text("last loaded board")
        expect(second).to_be_focused()
        expect(second).to_have_attribute("aria-pressed", "true")
        expect(row("task_921")).to_have_count(0)
        expect(page.get_by_text("OBSOLETE DELIVERY")).to_have_count(0)
        page.locator("#board-load-status").screenshot(path=output / f"failure-{width}.png")
        page.locator("#btn-retry-board").focus()
        page.keyboard.press("Enter")
        fixture.release("read", json=fixture.data(fixture.pending(epic="epic_920", feature="feat_923", **room)))
        expect(row("task_923")).to_be_visible()
        expect(page.locator("#board-heading")).to_be_focused()
        keyboard(second, "Enter", False, "clear recovered selection")
        fixture.complete(second, epic="epic_920", **room)
        keyboard(second, "Enter", True, "removed feature")
        query = fixture.pending(epic="epic_920", feature="feat_923", **room)
        fixture.removed.add("feat_923")
        fixture.release("read", json=fixture.data(query))
        expect(second).to_have_count(0)
        expect(page.locator("#board-heading")).to_be_focused()
        removed_epic = lens("epic_930")
        keyboard(removed_epic, "Enter", True, "removed epic")
        query = fixture.pending(epic="epic_930", **room)
        fixture.removed.add("epic_930")
        fixture.release("read", json=fixture.data(query))
        expect(removed_epic).to_have_count(0)
        expect(page.locator("#board-heading")).to_be_focused()
        expect(page.locator("#attachment-label")).to_have_text("Attached: feat_922")
        assert [r["payload"] for r in fixture.requests if r["method"] == "POST"] == [{"graph_id": "feat_922"}]
        assert not fixture.errors, fixture.errors
    page.close()
    return {"viewport": [width, 900], "baseline": baseline, "observations": fixture.snapshots,
            "requests": [r for r in fixture.requests if r["path"].startswith("/api/")], "errors": fixture.errors}


class PriorityBoard(Board):
    """Two peers in each backlog, with observable token-bound reorder acknowledgements."""
    def __init__(self, page):
        super().__init__(page, False)
        self.epics = {"epic_ids": ["epic_910", "epic_911"], "token": "epic-initial"}
        self.features = {"feature_ids": ["feat_921", "feat_924"], "token": "feature-initial"}

    def data(self, query):
        data = super().data(query)
        data["epics"]["1_backlog"].append({"id": "epic_911", "title": "Second delivery",
                                            "tier": "epic", "status": "backlog"})
        if query.get("epic", ["epic_920"])[0] == "epic_920":
            data["features"]["1_backlog"].append({"id": "feat_924", "parent": "epic_920",
                                                   "title": "Second backlog feature", "tier": "feature", "status": "backlog"})
        data["backlog_epic_priority"] = self.epics
        data["backlog_feature_priorities"] = {"epic_920": self.features}
        return data

    def respond(self, route):
        path = urlparse(route.request.url).path
        if path not in ("/api/reorder_backlog_epics", "/api/reorder_backlog_features"):
            return super().respond(route)
        payload = route.request.post_data_json
        record = {"path": path, "method": route.request.method, "payload": payload}
        self.requests.append(record)
        projection = self.epics if path.endswith("epics") else self.features
        field = "epic_ids" if path.endswith("epics") else "feature_ids"
        assert payload["expected_token"] == projection["token"]
        assert sorted(payload[field]) == sorted(projection[field])
        projection.update({field: payload[field], "token": projection["token"] + "-saved"})
        self.fulfill(route, record, json=projection)


def reorder_case(browser, width, output):
    page = browser.new_page(viewport={"width": width, "height": 900})
    fixture = PriorityBoard(page)
    page.goto("http://fixture.invalid/war-room")
    def row(id):
        return page.locator(f'[data-id="{id}"].board-row')
    expect(row("feat_924")).to_be_visible()
    for tier, first, second in (("epics", "epic_910", "epic_911"),
                                ("features", "feat_921", "feat_924")):
        source = row(second).locator(".backlog-drag-hint")
        source.drag_to(row(first), target_position={"x": 20, "y": 8})
        page.wait_for_function("""([tier, first, second]) =>
            [...document.querySelectorAll('[data-tier="'+tier+'"] [data-column="1_backlog"] .board-row')]
              .map(r => r.dataset.id).join(',') === second+','+first""", arg=[tier, first, second])
        expect(row(second).locator(".board-lens-toggle")).to_have_attribute("aria-pressed", "false")
        move = row(first).locator('[data-backlog-move="up"]')
        move.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("""([tier, first, second]) =>
            [...document.querySelectorAll('[data-tier="'+tier+'"] [data-column="1_backlog"] .board-row')]
              .map(r => r.dataset.id).join(',') === first+','+second""", arg=[tier, first, second])
        expect(row(first).locator(".board-lens-toggle")).to_have_attribute("aria-pressed", "false")
        expect(row(first).locator('[data-backlog-move="down"]')).to_be_focused()
    posts = [r for r in fixture.requests if r["method"] == "POST"]
    assert len(posts) == 4 and all("reorder_backlog" in r["path"] for r in posts), posts
    assert not fixture.errors, fixture.errors
    assert page.evaluate("document.documentElement.scrollWidth") == width
    page.screenshot(path=output / f"reorder-{width}.png")
    page.close()
    return {"viewport": [width, 900], "posts": posts, "page_errors": fixture.errors}


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True)
    # All rendered assets other than these two files match the prior candidate.
    diff = subprocess.check_output(["git", "diff", "--name-only", BASELINE, "HEAD", "--",
                                    "cascade/war_room/static", "cascade/war_room/templates"], text=True).splitlines()
    assert set(diff) == {"cascade/war_room/static/war_room.js", "cascade/war_room/static/war_room.css"}, diff
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        evidence = {"chromium": browser.version, "baseline": BASELINE, "source_hashes": replay.source_hashes(), "cases": []}
        if "--reorder" in sys.argv:
            evidence["reorder"] = [reorder_case(browser, width, output) for width in (1440, 390)]
        for width in (() if "--reorder" in sys.argv else (1440, 390)):
            for baseline in (True, False):
                evidence["cases"].append(run_case(browser, width, baseline, output))
                (output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")
        browser.close()
    evidence["screenshots"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.glob("*.png")}
    (output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")
