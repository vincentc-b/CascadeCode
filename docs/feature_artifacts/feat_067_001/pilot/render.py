"""Offline browser replay of the real board and plan dependency panel."""
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[4]
UI = ROOT / "cascade/war_room"
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
EPIC = "epic_901"
binding = {
    "dependency_id": "dep_renderer", "version": "1.2.3",
    "source": "https://packages.example.test/renderer/1.2.3.tar.gz",
    "digest": "sha256:" + "ab" * 32,
    "target_environment": {"environment_id": "review-container", "kind": "container",
                           "os": "linux", "architecture": "x86_64"},
    "install_scope": "project-local", "install_destination": ".tools/renderer",
    "operation": "extract reviewed archive into .tools/renderer",
    "cleanup_plan": "remove .tools/renderer",
}
row = {
    "dependency_id": "dep_renderer", "status": "blocked", "responsible_actor": "human",
    "binding": binding, "why_needed": ["Render architecture diagrams"],
    "actual_environment": binding["target_environment"], "environment_matches_target": True,
    "last_check": {"operation": "renderer --version", "result": "failed",
                   "redacted_output": "renderer: command not found",
                   "completed_at": "2026-12-21T10:00:01Z"},
    "evidence": {"state": "failed", "next_action": "Review the exact installation binding."},
    "guidance": {"verification_operation": ".tools/renderer --version",
                 "expected_verification": "renderer 1.2.3"},
    "installation_approval": {"state": "missing", "current": [], "stale": []},
}
package = {
    "ecosystem": "npm", "name": "@example/renderer", "version": "1.2.3",
    "relationship": "direct", "licences": ["MIT"], "source": binding["source"],
    "hashes": [binding["digest"]], "datasets": {"state": "not_applicable"},
    "security": {"state": "unknown", "provenance": ["registry metadata only"]},
}
populated = {
    "epic_id": EPIC, "status": "dependency_blocked", "responsible_actor": "human",
    "manifest": {"revision": 4}, "dependencies": [row], "errors": [],
    "package_review": {"state": "complete", "packages": [package]},
    "planning_readiness": {"status": "planning", "can_approve_plan": False,
                          "approve_disabled_reason": "dependency_evidence_not_ready"},
}
incomplete = {
    "epic_id": EPIC, "status": "dependency_blocked", "errors": [{"code": "missing_manifest"}],
    "package_review": {"state": "incomplete", "packages": [],
                       "diagnostics": [{"message": "Package delta evidence is unavailable."}]},
}
measure = """el => {
    const rect = n => {const r=n.getBoundingClientRect();return {width:r.width,height:r.height,x:r.x,y:r.y}};
    const styles = n => {const s=getComputedStyle(n);return {color:s.color,background:s.backgroundColor,
      font:s.fontSize,outline:s.outline,display:s.display}};
    return {panel:rect(el),style:styles(el),scrollWidth:el.scrollWidth,
      viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,
      fields:[...el.querySelectorAll('.dependency-review-fields')].map(styles),
      warnings:[...el.querySelectorAll('.dependency-review-warning')].map(n=>({text:n.textContent,...styles(n)})),
      controls:[...el.querySelectorAll('button,summary,input')].map(n=>({text:n.innerText||n.getAttribute('type'),
        ...rect(n),...styles(n),disabled:n.disabled})),text:el.innerText};
}"""
results = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    results["chromium"] = browser.version
    for surface, state, width, scheme in [
        ("board", "populated", 1440, "dark"),
        ("board", "incomplete", 1440, "dark"),
        ("board", "pending", 1440, "dark"),
        ("board", "populated", 390, "dark"),
        ("board", "incomplete", 390, "dark"),
        ("board", "pending", 390, "dark"),
        ("board", "populated", 390, "light"),
        ("plan", "populated", 1440, "dark"),
        ("plan", "populated", 390, "dark"),
        ("plan", "populated", 390, "light"),
    ]:
        projection = incomplete if state == "incomplete" else populated
        name = f"{surface}-{state}-{width}-{scheme}"
        page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
        errors, requests, actions, held = [], [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def respond(route):
            path = urlparse(route.request.url).path
            requests.append(path)
            if path.startswith("/static/"):
                file = UI / "static" / path.removeprefix("/static/")
                if file.is_file() and file.is_relative_to(UI / "static"):
                    return route.fulfill(path=file)
            if path in ("/war-room", "/plan"):
                template = UI / "templates" / ("war_room.html" if surface == "board" else "plan_viewer.html")
                body = template.read_text().replace("${epic_graph_id}", EPIC).replace(
                    "${work_id}", EPIC).replace("${boss_panel_markup}", "").replace(
                    "${branch_label_example}", "task_901_001_001")
                return route.fulfill(content_type="text/html", body=body)
            if path == "/api/board":
                board = {tier: {col: [] for col in ("1_backlog", "2_active", "3_completed")}
                         for tier in ("epics", "features", "tasks")}
                board["epics"]["2_active"] = [{"id": EPIC, "title": "Verify diagram renderer",
                                                "status": "planning", "software_dependency_status": projection}]
                return route.fulfill(json=board)
            if path == f"/api/doc/{EPIC}":
                return route.fulfill(json={"meta": {"title": "Verify diagram renderer", "tier": "epic",
                    "status": "planning", "dependency_status": projection},
                    "sha": "a" * 40, "body": "# Verify diagram renderer\n\nReview prerequisites."})
            if path == "/api/ping_dependency_team":
                actions.append(route.request.post_data_json)
                # Hold through the pending screenshot; fulfill with synthetic data.
                held.append(route)
                return
            return route.fulfill(json={})

        page.route("**/*", respond)
        page.goto("http://fixture.invalid/" + ("war-room" if surface == "board" else "plan"))
        panel = page.locator(".dependency-review-panel").first
        panel.wait_for(state="visible", timeout=10000)
        if state == "pending":
            panel.get_by_role("button", name="Retry verification").click()
            panel.get_by_text("Requesting a same-run dependency recheck…").wait_for()
        elif state == "populated":
            # Capture the normal collapsed state plus keyboard disclosure evidence.
            summary = panel.get_by_text("Exact installation binding", exact=True)
            summary.focus()
            page.keyboard.press("Enter")
            assert summary.locator("..").get_attribute("open") is None
            page.keyboard.press("Enter")
            assert summary.locator("..").get_attribute("open") is not None
        panel.screenshot(path=OUT / f"{name}.png", timeout=10000)
        if name == "board-populated-1440-dark":
            page.evaluate("scrollTo(0, 0)")
            page.screenshot(path=OUT / "board-viewport.png")
        results[name] = {"measurements": panel.evaluate(measure), "errors": errors,
                         "requests": sorted(set(requests)), "actions": actions}
        if state == "populated":
            results[name]["focus"] = page.evaluate("() => ({tag:document.activeElement.tagName, outline:getComputedStyle(document.activeElement).outline})")
        for route in held:
            route.fulfill(json={"dependency_status": projection, "continuation": {"ready": False}})
        if held:
            panel.get_by_text("Verification is still blocked.", exact=False).wait_for()
        page.close()
    browser.close()
(OUT / "browser.json").write_text(json.dumps(results, indent=2) + "\n")
