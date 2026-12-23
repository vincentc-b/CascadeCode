"""Synthetic snapshot replay on the actual War Room shell and shared SVG viewer."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
spec = importlib.util.spec_from_file_location(
    "baseline", HERE.parents[1] / "feat_067_003/browser/replay.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)

REV = "a" * 40
PATH = "cascade/war_room/static/architecture_tab.js"
SID = "architecture-snapshot-fixture"
TARGET = "element.code.architecture-browser.controller"
CONTEXTS = [
    {"context_id": key, "label": label, "branch": key, "revision": REV,
     "repository_key": "fixture-target"}
    for key, label in [("main", "Session target"), ("other", "Feature branch")]
]
VIEW = {"key": "cascade-architecture-browser-code", "level": "codeViews",
        "target_ids": [TARGET], "artifact_url": "/fixture/diagram.svg"}
SVG = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 180"><g data-cascade-semantic-id="{TARGET}" data-cascade-model-kind="element"><rect x="60" y="40" width="280" height="100" fill="#35618c"/><text x="80" y="90" fill="white">createController</text></g></svg>'
TARGET_ROW = {"kind": "element", "semantic_id": TARGET, "label": "createController",
              "source_kind": "Function", "source_path": PATH,
              "source_symbol": "createController", "source_url": "/fixture/source", "drill_choices": []}


PARENT_VIEWS = [
    {"key": key, "level": level, "target_ids": [identity],
     "artifact_url": "/fixture/" + key + ".svg"}
    for key, level, identity in [
        ("cascade-context", "systemContextViews", "element.system.cascade"),
        ("cascade-containers", "containerViews", "element.container.war-room"),
        ("cascade-war-room-components", "componentViews", "element.component.architecture-browser"),
    ]
]
PARENT_TARGETS = [
    {"kind": "element", "semantic_id": view["target_ids"][0], "label": view["key"],
     "drill_choices": [{"view_key": child["key"], "level": child["level"],
                        "scope_id": view["target_ids"][0]}]}
    for view, child in zip(PARENT_VIEWS, PARENT_VIEWS[1:] + [VIEW])
]


class Fixture(baseline.Fixture):
    def respond(self, route):
        request = route.request
        parsed = urlparse(request.url)
        path = parsed.path
        if path == "/api/architecture/contexts":
            if getattr(self, "hold_catalog", False):
                self.hold_catalog = False
                self.held["catalog"] = (route, {})
            elif getattr(self, "catalog_refusal", False):
                self.catalog_refusal = False
                route.fulfill(status=503, json={"error": "Catalog temporarily unavailable"})
            else:
                route.fulfill(json={"contexts": [{"context": row} for row in CONTEXTS],
                                    "default_context_id": "main"})
        elif path == "/api/architecture/snapshots" and request.method == "POST":
            key = request.post_data_json["context_id"]
            if key == "other":
                self.held["snapshot"] = (route, {})
            else:
                route.fulfill(json=self.payload())
        elif path.endswith("/context"):
            route.fulfill(json={"mapping_state": "unmapped"})
        elif path.endswith("/status"):
            route.fulfill(json={"state": "unchanged"})
        elif path == "/api/architecture/snapshots/" + SID:
            if parse_qs(parsed.query).get("cursor") == ["1"]:
                route.fulfill(json={"views": PARENT_VIEWS, "targets": PARENT_TARGETS,
                                    "pagination": {"next_cursor": None}})
            elif getattr(self, "hold_linked_snapshot", False):
                self.hold_linked_snapshot = False
                self.held["linked_snapshot"] = (route, {})
            else:
                route.fulfill(json=self.payload())
        elif path.startswith("/api/architecture/snapshots/"):
            route.fulfill(status=404, json={"error": "Pinned snapshot unavailable"})
        elif path == "/fixture/diagram.svg":
            self.diagram_requests = getattr(self, "diagram_requests", 0) + 1
            route.fulfill(content_type="image/svg+xml", body=SVG)
        elif path.startswith("/fixture/") and path.endswith(".svg"):
            view = next(v for v in PARENT_VIEWS if v["artifact_url"] == path)
            route.fulfill(content_type="image/svg+xml",
                          body=SVG.replace(TARGET, view["target_ids"][0]).replace("createController", view["key"]))
        elif path == "/fixture/source":
            self.held["source"] = (route, {})
        else:
            super().respond(route)

    def payload(self):
        return {"state": "ready", "snapshot_id": SID, "context": CONTEXTS[0],
                "provenance": {"repositories": {"code": "fixture-target"},
                               "revisions": {"code": REV}},
                "views": [VIEW], "targets": [TARGET_ROW], "resources": [],
                "pagination": {"next_cursor": 1},
                "initial_view": {"view_key": VIEW["key"], "level": VIEW["level"]}}


def run(out, after):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        for width in (1440, 390):
            page = browser.new_page(viewport={"width": width, "height": 900},
                                    color_scheme="dark", reduced_motion="reduce")
            fixture = Fixture(page, "board", "populated")
            start = time.monotonic()
            page.goto("http://fixture.invalid/war-room?tab=architecture")
            page.locator("#architecture-viewer .semantic-c4-svg").wait_for()
            ready_ms = round((time.monotonic() - start) * 1000)

            def capture(name, selector):
                node = page.locator(selector)
                node.scroll_into_view_if_needed()
                rows.append({"width": width, "state": name,
                             "measurement": node.evaluate("el => ({width: el.clientWidth, scrollWidth: el.scrollWidth, height: el.clientHeight, documentWidth: document.documentElement.scrollWidth, viewport: innerWidth, top: el.getBoundingClientRect().top})"),
                             "focus": page.evaluate("document.activeElement.id || document.activeElement.textContent.slice(0,80)"),
                             "ready_ms": ready_ms})
                page.screenshot(path=out / f"{width}-{name}.png")

            target = page.locator(f'[aria-label="element {TARGET}"]')
            target.focus()
            target.press("Enter")
            capture("selected", "#architecture-target-detail")
            button = page.get_by_role("button", name="Open pinned source")
            button.focus()
            button.press("Enter")
            page.locator("#architecture-document-preview").wait_for()
            capture("source-pending", "#architecture-document-preview")
            fixture.release("source", 200, body="function createController(options) {\n  return options;\n}")
            page.locator("#architecture-document-preview-body").get_by_text("function createController", exact=False).wait_for()
            capture("source-ready", "#architecture-document-preview")
            page.locator("#architecture-document-preview-close").press("Enter")
            rows[-1]["close_focus_restored"] = button.evaluate("el => el === document.activeElement")
            if after:
                assert rows[-1]["close_focus_restored"]
            page.locator("#architecture-context").select_option("other")
            page.get_by_text("Pinning the selected revisions", exact=False).wait_for()
            capture("switch-pending", "#architecture-status")
            rows[-1]["old_snapshot_visible"] = page.locator("#architecture-snapshot").is_visible()
            if after:
                assert not rows[-1]["old_snapshot_visible"]
            fixture.release("snapshot", 403, json={"error": "Snapshot access refused"})
            page.get_by_text("Snapshot access refused", exact=False).wait_for()
            capture("switch-refused", "#architecture-status")
            if after:
                # Retrying the refusal uses an explicit new request for the same context.
                page.get_by_role("button", name="Retry", exact=True).press("Enter")
                page.get_by_text("Pinning the selected revisions", exact=False).wait_for()
                fixture.release("snapshot", 403, json={"error": "Snapshot access refused"})
                page.get_by_text("Snapshot access refused", exact=False).wait_for()
                # Restore a known snapshot via a deep link, exercise the shared
                # viewport controls, and revisit the view using the warm SVG cache.
                page.locator("#architecture-context").select_option("main")
                page.locator("#architecture-viewer svg").wait_for()
                for parent in reversed(PARENT_VIEWS):
                    page.locator("#architecture-back").click()
                    page.locator(f'[aria-label="element {parent["target_ids"][0]}"]').wait_for()
                assert page.locator("#architecture-back").is_disabled()
                for parent in PARENT_VIEWS:
                    node = page.locator(f'[aria-label="element {parent["target_ids"][0]}"]')
                    node.press("Enter")
                target.wait_for()
                rows[-1]["navigation"] = "Code → Components → Containers → Context → Containers → Components → Code"
                svg = page.locator("#architecture-viewer svg")
                fitted = svg.get_attribute("viewBox")
                page.get_by_role("button", name="Zoom in", exact=True).click()
                assert svg.get_attribute("viewBox") != fitted
                page.get_by_role("button", name="Fit", exact=True).click()
                assert svg.get_attribute("viewBox") == fitted
                target.press("Enter")
                link = page.url
                assert TARGET in link
                warm = fixture.diagram_requests
                page.evaluate("history.back()")
                page.locator("#architecture-viewer svg").wait_for()
                page.wait_for_function("!location.search.includes('target=')")
                page.evaluate("history.forward()")
                page.wait_for_function("location.search.includes('target=')")
                page.locator(f'[aria-label="element {TARGET}"][aria-pressed="true"]').wait_for()
                assert fixture.diagram_requests == warm
                rows[-1]["warm_svg_requests"] = fixture.diagram_requests
                page.goto(link)
                page.locator(f'[aria-label="element {TARGET}"][aria-pressed="true"]').wait_for()
                button.press("Enter")
                page.wait_for_timeout(100)
                fixture.release("source", 404, body="Unavailable")
                page.get_by_text("Pinned resource unavailable.", exact=True).wait_for()
                capture("source-refused", "#architecture-document-preview")
                page.locator("#architecture-document-preview-close").press("Enter")
                assert button.evaluate("el => el === document.activeElement")
                fixture.hold_catalog = True
                fixture.hold_linked_snapshot = True
                page.goto(link)
                page.get_by_text("Loading known architecture contexts", exact=False).wait_for()
                for tab in ("#war-room-board-tab", "#war-room-architecture-tab"):
                    page.locator(tab).press("Enter")
                    assert parse_qs(urlparse(page.url).query)["snapshot"] == [SID]
                    assert parse_qs(urlparse(page.url).query)["target"] == [TARGET]
                capture("linked-catalog-loading", "#architecture-status")
                rows[-1]["linked_selection_retained"] = True
                fixture.release("catalog", json={"contexts": [{"context": row} for row in CONTEXTS],
                                                 "default_context_id": "main"})
                page.get_by_text("Loading pinned architecture snapshot", exact=False).wait_for()
                for tab in ("#war-room-board-tab", "#war-room-architecture-tab"):
                    page.locator(tab).press("Enter")
                    assert parse_qs(urlparse(page.url).query)["snapshot"] == [SID]
                    assert parse_qs(urlparse(page.url).query)["target"] == [TARGET]
                capture("linked-loading", "#architecture-status")
                rows[-1]["linked_selection_retained"] = True
                fixture.release("linked_snapshot", 503, json={"error": "Snapshot temporarily unavailable"})
                page.get_by_text("Snapshot temporarily unavailable", exact=True).wait_for()
                for tab in ("#war-room-board-tab", "#war-room-architecture-tab"):
                    page.locator(tab).press("Enter")
                    assert parse_qs(urlparse(page.url).query)["snapshot"] == [SID]
                    assert parse_qs(urlparse(page.url).query)["target"] == [TARGET]
                capture("linked-refused", "#architecture-status")
                rows[-1]["linked_selection_retained"] = True
                page.get_by_role("button", name="Retry", exact=True).press("Enter")
                page.locator(f'[aria-label="element {TARGET}"][aria-pressed="true"]').wait_for()
                rows[-1]["linked_retry_restored_selection"] = True
                page.goto(link.replace(SID, "missing-snapshot"))
                page.locator("#architecture-invalid-link").wait_for()
                assert not page.locator("#architecture-snapshot").is_visible()
                capture("invalid-link", "#architecture-invalid-link")
            assert not fixture.errors, fixture.errors
            page.close()
        browser.close()
    evidence = {"source_sha256": hashlib.sha256((ROOT / PATH).read_bytes()).hexdigest(),
                "assets": baseline.source_hashes(), "observations": rows,
                "replay_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "screenshots": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.png"))}}
    (out / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--after" in sys.argv)
