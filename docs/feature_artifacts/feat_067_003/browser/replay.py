"""Offline War Room evidence using production template renderers and static assets."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from cascade.war_room import views

ROOT = Path(__file__).resolve().parents[4]
UI = ROOT / "cascade/war_room"
# Dependency inputs adapted from feat_067_001/pilot/render.py for comparison.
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

RECOVERY = {
    "id": EPIC, "tier": "epic", "title": "Verify diagram renderer", "status": "planning",
    "provider_readiness": {
        "outcome": "transient", "message": "Provider capability could not be confirmed.",
        "inventory_freshness": {"stale": True}, "actions": {"refresh": {"eligible": True}},
    },
    "provider_recovery": {
        "actions": {"change_provider": {"eligible": True}},
        "selection": {"provider": "codex", "models": {"epic_manager": "worker", "epic_architect": "worker"}, "reasoning": {}, "flex_mode": False},
    },
}
INVENTORY = {
    "loading": False, "default_provider": "codex",
    "providers": [{"id": "codex", "display_name": "Codex", "supports_flex_mode": True,
                   "models": [{"id": "worker", "display_name": "Worker",
                               "reasoning": {"default_level": "medium", "override_levels": ["high"]}}]}],
}
REVIEW = {
    "state": "ready", "project_comparison": True, "owner_work_id": EPIC, "review_unit_id": "review-fixture",
    "reviewed_tuple_digest": "sha256:" + "ab" * 32,
    "repositories": [{"side": side, "repository_key": "fixture", "revision": char * 40}
                     for side, char in [("current", "a"), ("proposed", "b")]],
    "requirements": ["REQ-FIXTURE-001"], "views": [],
    "diffs": {"plan": "/fixture/plan", "source": "/fixture/diff"},
    "semantic_threads": [{
        "id": "comment-fixture", "body": "Confirm the verification rule.", "author": "human",
        "state": "open", "blocking": True,
        "semantic_anchor": {
            "kind": "requirement", "target_key": "REQ-FIXTURE-001", "source_side": "current",
            "repository_key": "fixture", "revision": "a" * 40,
            "review_unit_id": "review-fixture", "reviewed_tuple_digest": "sha256:" + "ab" * 32,
            "original_source_reference": "/fixture/plan", "original_diff_link": "/fixture/diff",
        },
    }],
}

MEASURE = """el => {
    const box = n => {const r=n.getBoundingClientRect();return {
        x:r.x,y:r.y,width:r.width,height:r.height,scrollWidth:n.scrollWidth,
        clientWidth:n.clientWidth};};
    const style = n => {const s=getComputedStyle(n);return {color:s.color,
        background:s.backgroundColor,font:s.fontSize,outline:s.outline,
        borderLeft:s.borderLeft};};
    const focus=document.activeElement;
    return {element:box(el),style:style(el),viewport:innerWidth,
        documentWidth:document.documentElement.scrollWidth,
        focus:{tag:focus.tagName,text:focus.innerText.slice(0,160),id:focus.id,...style(focus)},
        controls:[...el.querySelectorAll('button,summary,input,select,textarea,a')].filter(
          n=>n.getClientRects().length).slice(0,60).map(n=>({tag:n.tagName,
          text:n.innerText.slice(0,160),label:n.getAttribute('aria-label'),
          disabled:n.disabled,...box(n),...style(n)})),
        text:el.innerText.slice(0,10000)};
}"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes():
    listing = subprocess.check_output(["git", "ls-files", "cascade/war_room/static",
                                      "cascade/war_room/templates"], cwd=ROOT, text=True)
    paths = listing.splitlines() + ["cascade/war_room/views.py", "cascade/war_room/server.py",
                                   "PRODUCT.md", "cascade/war_room/UI-DESIGN.md",
                                   "skills/ui-design/SKILL.md", str(Path(__file__).relative_to(ROOT))]
    return {path: digest(ROOT / path) for path in paths}


class Fixture:
    def __init__(self, page, surface, state):
        self.page, self.surface, self.state = page, surface, state
        self.requests, self.errors, self.held, self.snapshots = [], [], {}, []
        self.dependency_attempt = 0
        self.inventory_attempt = 0
        self.recovery_attempt = 0
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.route("**/*", self.respond)
        page.set_default_timeout(8000)

    def fulfill(self, route, record, status=200, **kwargs):
        record["status"] = status
        route.fulfill(status=status, **kwargs)

    def release(self, key, status=200, **kwargs):
        route, record = self.held.pop(key)
        self.fulfill(route, record, status, **kwargs)

    def board(self):
        board = {tier: {column: [] for column in ("1_backlog", "2_active", "3_completed")}
                 for tier in ("epics", "features", "tasks")}
        if self.state == "recovery":
            board["epics"]["2_active"] = [RECOVERY]
        elif self.state != "empty":
            board["epics"]["2_active"] = [{
                "id": EPIC, "tier": "epic", "title": "Verify diagram renderer",
                "status": "planning", "software_dependency_status":
                incomplete if self.state == "missing" else populated,
            }]
        return board

    def respond(self, route):
        request = route.request
        url = urlparse(request.url)
        path = url.path
        record = {"method": request.method, "path": path, "query": url.query}
        if request.method == "POST":
            record["payload"] = request.post_data_json
        self.requests.append(record)
        if url.hostname != "fixture.invalid":
            record["status"] = "aborted_external"
            route.abort()
        elif path.startswith("/static/"):
            file = (UI / "static" / path.removeprefix("/static/")).resolve()
            if file.is_relative_to(UI / "static") and file.is_file():
                record["asset"] = str(file.relative_to(ROOT))
                self.fulfill(route, record, path=file)
            else:
                self.fulfill(route, record, 404, body="Missing static asset")
        elif path == "/war-room":
            with patch.object(views, "default_epic_graph_id", return_value=EPIC):
                self.fulfill(route, record, content_type="text/html",
                             body=views.render_war_room_page(root=ROOT))
        elif path == f"/plan/{EPIC}":
            self.fulfill(route, record, content_type="text/html", body=views.render_plan_page(EPIC))
        elif path == "/api/boss_view":
            self.fulfill(route, record, json={"slots_free": 2, "dispatchable_features": [],
                                             "dispatchable_tasks": [], "failed_tasks": []})
        elif path == "/api/board":
            if self.state == "empty" and not any(r.get("status") == 503 for r in self.requests):
                self.held["board"] = (route, record)
            else:
                self.fulfill(route, record, json=self.board())
        elif path == f"/api/doc/{EPIC}":
            if self.state == "missing":
                self.held["plan"] = (route, record)
            else:
                self.fulfill(route, record, json={
                    "meta": {"title": "Verify diagram renderer", "tier": "epic", "status": "planning",
                             "dependency_status": populated, "path": "docs/epics/fixture.md"},
                    "sha": "a" * 40, "body": "# Verify diagram renderer\n\nReview prerequisites.",
                    "paired_review": REVIEW,
                })
        elif path == "/api/ping_dependency_team":
            self.dependency_attempt += 1
            self.held["dependency"] = (route, record)
        elif path == "/api/brief/inventory":
            self.inventory_attempt += 1
            self.held["inventory"] = (route, record)
        elif path == "/api/brief/inventory/refresh":
            self.fulfill(route, record, json=INVENTORY)
        elif path == f"/api/provider-recovery/{EPIC}/change":
            self.recovery_attempt += 1
            self.held["recovery"] = (route, record)
        elif path == "/api/architecture/plan-preview":
            self.fulfill(route, record, json=REVIEW)
        elif request.method != "GET":
            self.fulfill(route, record, 403, json={"error": "Unscripted fixture mutation"})
        else:
            record["fallback"] = True
            self.fulfill(route, record, json={})

    def capture(self, name, selector, out):
        locator = self.page.locator(selector).first
        locator.wait_for(state="visible")
        self.snapshots.append({"name": name, "locator": selector,
                               "observation": locator.evaluate(MEASURE),
                               "accessibility": locator.aria_snapshot()[:12000]})
        locator.screenshot(path=out / f"{name}.png", timeout=8000)

    def dependency(self, name, out):
        panel = self.page.locator(".dependency-review-panel").first
        summary = panel.get_by_text("Exact installation binding", exact=True)
        summary.focus()
        self.page.keyboard.press("Enter")
        assert summary.locator("..").get_attribute("open") is None
        self.page.keyboard.press("Enter")
        assert summary.locator("..").get_attribute("open") is not None
        self.capture(name + "-populated", ".dependency-review-panel", out)
        retry = panel.get_by_role("button", name="Retry verification")
        retry.click()
        panel.get_by_text("Requesting a same-run dependency recheck…").wait_for()
        assert retry.is_disabled()
        self.capture(name + "-pending", ".dependency-review-panel", out)
        self.release("dependency", 409, json={"refusal": {"detail": "Fixture verification refused."}})
        panel.get_by_text("Fixture verification refused.").wait_for()
        assert retry.is_enabled()
        self.capture(name + "-refused", ".dependency-review-panel", out)
        retry.click()
        panel.get_by_text("Requesting a same-run dependency recheck…").wait_for()
        self.release("dependency", json={"dependency_status": populated, "continuation": {"ready": False}})
        panel.get_by_text("Verification is still blocked.", exact=False).wait_for()
        self.capture(name + "-retried", ".dependency-review-panel", out)
        attempts = [r for r in self.requests if r["path"] == "/api/ping_dependency_team"]
        assert len(attempts) == 2 and [r["status"] for r in attempts] == [409, 200]
        assert all(r["payload"]["epic_id"] == EPIC and r["payload"]["request_id"] for r in attempts)
        assert attempts[0]["payload"] == attempts[1]["payload"]
        assert attempts[0]["payload"]["approval_references"] == {}

    def recovery(self, name, out):
        page = self.page
        trigger = page.get_by_role("button", name="Change provider", exact=True).first
        trigger.click()
        dialog = page.get_by_role("dialog", name=f"Provider diagnostics for {EPIC}")
        dialog.get_by_text("Loading available providers", exact=False).wait_for()
        submit = dialog.locator("#btn-submit-provider-recovery")
        assert submit.is_disabled()
        self.capture(name + "-loading", "#provider-recovery-dialog", out)
        self.release("inventory", 503, json={"error": "Fixture inventory offline"})
        dialog.get_by_text("Could not refresh model inventory", exact=False).wait_for()
        self.capture(name + "-offline", "#provider-recovery-dialog", out)
        dialog.get_by_role("button", name="Refresh provider inventory").click()
        submit.wait_for()
        expect(submit).to_be_enabled()
        self.capture(name + "-ready", "#provider-recovery-dialog", out)
        dialog.get_by_role("button", name="Close").focus()
        page.keyboard.press("Tab")
        assert dialog.evaluate("el => el.contains(document.activeElement)")
        submit.click()
        dialog.get_by_text("Applying provider selection…").wait_for()
        assert submit.is_disabled()
        page.keyboard.press("Escape")
        assert dialog.is_visible()
        self.capture(name + "-pending", "#provider-recovery-dialog", out)
        self.release("recovery", 409, json={"reason": "Fixture selection changed"})
        dialog.get_by_text("Fixture selection changed").wait_for()
        assert submit.is_enabled()
        self.capture(name + "-refused", "#provider-recovery-dialog", out)
        submit.click()
        dialog.get_by_text("Applying provider selection…").wait_for()
        self.release("recovery", json={"ok": True})
        dialog.wait_for(state="hidden")
        self.capture(name + "-closed", "#war-room-board", out)
        attempts = [r for r in self.requests if r["path"] == f"/api/provider-recovery/{EPIC}/change"]
        assert len(attempts) == 2 and [r["status"] for r in attempts] == [409, 200]
        expected = {"provider": "codex", "models": {"epic_manager": "worker", "epic_architect": "worker"},
                    "flex_mode": False, "reasoning": {}}
        assert all(r["payload"] == expected for r in attempts)
        assert page.evaluate("document.activeElement.textContent") == "Change provider"

    def run(self, name, out):
        self.page.goto("http://fixture.invalid/" + ("war-room" if self.surface == "board" else f"plan/{EPIC}"))
        if self.state == "empty":
            self.capture(name + "-loading", "#war-room-board", out)
            self.release("board", 503, json={"error": "Fixture board offline"})
            self.page.locator("#war-room-board .load-deadline").wait_for()
            self.capture(name + "-error", "#war-room-board", out)
            self.page.locator("#war-room-board .load-deadline").wait_for(state="hidden", timeout=10000)
            assert self.page.locator(".board-row").count() == 0
            self.capture(name + "-empty", "#war-room-board", out)
        elif self.state == "missing" and self.surface == "plan":
            self.capture(name + "-loading", "#plan-loading", out)
            self.release("plan", 404, json={"error": "Fixture plan missing"})
            self.page.locator("#plan-error").wait_for()
            self.capture(name + "-missing", "#plan-error", out)
        elif self.state == "missing":
            self.capture(name, ".dependency-review-panel", out)
        elif self.state == "recovery":
            self.recovery(name, out)
        else:
            self.dependency(name, out)
            if self.surface == "plan":
                self.page.get_by_role("button", name="Comment on source line", exact=False).first.click()
                self.capture(name + "-inline-comment", ".plan-inline-comment-compose", out)
                self.page.locator(".plan-inline-comment-compose").get_by_role("button", name="Cancel").click()
                # Paired review is rendered through the plan's actual bootstrap.
                self.page.locator('[data-review-tab="c4"]').click()
                self.capture(name + "-semantic-thread", ".paired-c4-thread", out)
            else:
                self.page.evaluate("scrollTo(0, 0)")
                self.page.screenshot(path=out / f"{name}-viewport.png")
        assert not self.held, self.held
        assert not self.errors, self.errors
        assert all(r.get("status") == 200 for r in self.requests if r["path"].startswith("/static/")), self.requests
        assert not any(r.get("status") in (403, "aborted_external") for r in self.requests), self.requests


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    before = source_hashes()
    evidence = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                                     text=True).strip(),
                "source_sha256": before, "playwright": importlib.metadata.version("playwright"),
                "cases": {}}
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        evidence["chromium"] = browser.version
        try:
            for width in (1440, 390):
                for surface, state, scheme in [
                    ("board", "populated", "dark"), ("board", "missing", "dark"),
                    ("board", "empty", "dark"), ("board", "recovery", "dark"),
                    ("plan", "populated", "dark"), ("plan", "missing", "dark"),
                    ("plan", "populated", "light"),
                ]:
                    name = f"{surface}-{state}-{width}-{scheme}"
                    page = browser.new_page(viewport={"width": width, "height": 900},
                                            color_scheme=scheme, service_workers="block")
                    fixture = Fixture(page, surface, state)
                    case_started = time.monotonic()
                    try:
                        fixture.run(name, output)
                        evidence["cases"][name] = {
                            "viewport": [width, 900], "scheme": scheme, "requests": fixture.requests,
                            "page_errors": fixture.errors, "snapshots": fixture.snapshots,
                            "elapsed_seconds": round(time.monotonic() - case_started, 3),
                        }
                    finally:
                        page.close()
        finally:
            browser.close()
    assert source_hashes() == before, "Source changed during run"
    evidence["screenshots"] = {path.name: digest(path) for path in sorted(output.glob("*.png"))}
    evidence["elapsed_seconds"] = round(time.monotonic() - started, 3)
    evidence["complete"] = True
    temporary = output / "browser.json.tmp"
    temporary.write_text(json.dumps(evidence, indent=2) + "\n")
    temporary.rename(output / "browser.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh evidence directory")
    run(parser.parse_args().output.resolve())
