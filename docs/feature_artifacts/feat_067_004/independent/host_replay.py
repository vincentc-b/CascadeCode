"""Replay canonical software status through production Board and Plan hosts.

All API responses and action deliveries are synthetic. Run from the admitted
checkout with PYTHONPATH=. and a fresh output directory.
"""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "qualified", ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py"
)
qualified = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualified)


class HostFixture(qualified.Fixture):
    def __init__(self, page, surface):
        super().__init__(page, surface, "populated")
        self.canonical = deepcopy(qualified.populated)
        self.canonical["dependencies"][0]["installation_approval"] = {
            "state": "current", "current": [{"approval_id": "fixture-receipt",
                "approver_id": "operator@example.test", "approved_at": "2026-12-21T10:05:00Z"}], "stale": [],
        }
        self.canonical["dependencies"][0]["evidence"]["next_action"] = "Current canonical evidence."
        self.canonical["planning_readiness"]["approve_disabled_explanation"] = "Canonical verification still blocked."
        self.doc_reads = 0
        self.settled = False

    def board(self):
        result = super().board()
        if self.settled:
            result["epics"]["2_active"][0]["software_dependency_status"] = self.canonical
        for tier, prefix, parent in (("epics", "epic", None), ("features", "feat", qualified.EPIC),
                                     ("tasks", "task", "feat_903")):
            for index, (lane, status) in enumerate((("1_backlog", "backlog"), ("3_completed", "completed"),
                                                     ("2_active", "active")), start=1):
                if tier == "epics" and lane == "2_active":
                    continue
                result[tier][lane] = [{"id": f"{prefix}_{900 + index}", "tier": tier[:-1], "parent": parent,
                                       "title": f"{tier} {lane} example", "status": status}]
        return result

    def respond(self, route):
        path = urlparse(route.request.url).path
        if path not in (f"/api/doc/{qualified.EPIC}", "/api/approve_dependency_installations", "/api/open-reviews"):
            return super().respond(route)
        record = {"method": route.request.method, "path": path}
        self.requests.append(record)
        if path == "/api/approve_dependency_installations":
            record["payload"] = route.request.post_data_json
            self.held["approval"] = (route, record)
        elif path == "/api/open-reviews":
            self.fulfill(route, record, json={"reviews": [], "team_checks": []})
        else:
            self.doc_reads += 1
            projection = self.canonical if self.settled else qualified.populated
            self.fulfill(route, record, json={
                "meta": {"title": "Verify diagram renderer", "tier": "epic", "status": "active",
                         "software_dependency_status": projection, "path": "docs/epics/fixture.md"},
                "plan_readiness": projection["planning_readiness"], "sha": "a" * 40,
                "body": "# Verify diagram renderer\n\nReview prerequisites.", "paired_review": qualified.REVIEW,
            })


def run(output):
    output.mkdir(parents=True)
    evidence = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                "sources": qualified.source_hashes(), "cases": {}}
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        evidence["chromium"] = browser.version
        for width in (1440, 390):
            for surface, theme in (("board", "dark"), ("plan", "dark"), ("plan", "light")):
                key = f"{surface}-{width}-{theme}"
                page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=theme)
                fixture = HostFixture(page, surface)
                if width == 1440:
                    fixture.canonical["manifest"]["revision"] = 5
                try:
                    page.goto("http://fixture.invalid/" + ("war-room" if surface == "board" else f"plan/{qualified.EPIC}"))
                    panel = page.locator(".dependency-review-panel").first
                    expect(panel).to_be_visible()
                    retry = panel.get_by_role("button", name="Retry verification")
                    approve = panel.get_by_role("button", name="Approve selected installations")
                    panel.get_by_text("Exact installation binding", exact=True).focus()
                    fixture.capture(key + "-initial", ".dependency-review-panel", output)
                    retry.focus()
                    retry.press("Enter")
                    expect(retry).to_be_disabled()
                    expect(approve).to_be_enabled()
                    approve.focus()
                    approve.press("Enter")
                    expect(approve).to_be_disabled()
                    fixture.capture(key + "-pending", ".dependency-review-panel", output)
                    first = "approval" if width == 1440 else "dependency"
                    second = "dependency" if first == "approval" else "approval"
                    # Reverse delivery, keeping both operations pending until canonical GET.
                    def settle(action):
                        if action == "approval":
                            fixture.release(action, json={"dependency_status": fixture.canonical,
                                "approvals": [{"approval_id": "fixture-receipt"}],
                                "continuation": {"ready": False, "next_action": "Verification remains blocked."}})
                        else:
                            fixture.release(action, 409, json={"dependency_status": qualified.populated,
                                "refusal": {"detail": "Retry refused."}})
                    settle(first)
                    first_text = "Installation approval saved." if first == "approval" else "Retry refused."
                    expect(panel.get_by_text(first_text, exact=False)).to_be_visible()
                    assert panel.get_by_text("Current canonical evidence.").count() == 0
                    fixture.settled = True
                    settle(second)
                    expect(panel.locator(".dependency-review-warning").filter(has_text="Current canonical evidence.")).to_be_visible()
                    expect(approve).to_have_count(0)
                    expect(panel.get_by_text("Installation approval saved.", exact=False)).to_be_visible()
                    expect(panel.get_by_text("Retry refused.", exact=False)).to_be_visible()
                    fixture.capture(key + "-canonical", ".dependency-review-panel", output)
                    assert fixture.doc_reads == (2 if surface == "plan" else 1)
                    if surface == "plan":
                        expect(page.locator(".epic-plan-approve-disabled-reason")).to_have_text("Canonical verification still blocked.")
                        expect(page.get_by_role("button", name="Approve plan", exact=True)).to_be_disabled()
                    else:
                        pane = page.locator("#open-reviews-pane")
                        summary = pane.locator("summary").first
                        refresh = pane.locator("#btn-refresh-open-reviews")
                        assert not refresh.is_visible()
                        assert not [r for r in fixture.requests if r["path"] == "/api/open-reviews"]
                        summary.focus()
                        summary.press("Enter")
                        expect(refresh).to_be_visible()
                        expect(page.locator("#open-reviews-status")).to_contain_text("0 open merge requests")
                        assert len([r for r in fixture.requests if r["path"] == "/api/open-reviews"]) == 1
                        refresh.focus()
                        expect(refresh).to_be_focused()
                        fixture.capture(key + "-disclosure", "#open-reviews-pane", output)
                        # Select the feature lens with the existing row interaction, then
                        # verify each completed disclosure and every lane's plan button.
                        page.locator('[data-id="feat_903"] .board-row-title').click()
                        for tier in ("epics", "features", "tasks"):
                            section = page.locator(f'[data-tier="{tier}"]').first
                            toggle = section.locator("[data-board-completed-collapse]")
                            if toggle.get_attribute("aria-expanded") == "false":
                                toggle.focus()
                                toggle.press("Enter")
                            expect(toggle).to_have_attribute("aria-expanded", "true")
                            for lane in ("1_backlog", "2_active", "3_completed"):
                                button = section.locator(f'[data-column="{lane}"]').get_by_role("button", name="View plan").first
                                expect(button).to_be_visible()
                                button.focus()
                                expect(button).to_be_focused()
                        fixture.capture(key + "-lanes", "#war-room-board", output)
                    posts = [r for r in fixture.requests if r["method"] == "POST"]
                    assert len(posts) == 2
                    assert posts[0]["payload"]["approval_references"] == {}
                    assert posts[0]["payload"]["request_id"]
                    assert posts[1]["payload"] == {"epic_id": qualified.EPIC, "manifest_revision": 4,
                        "entries": [{"dependency_id": qualified.binding["dependency_id"], "binding": qualified.binding}]}
                    assert all(s["observation"]["documentWidth"] <= width for s in fixture.snapshots)
                    assert not fixture.errors, fixture.errors
                    evidence["cases"][key] = {"requests": fixture.requests, "observations": fixture.snapshots,
                                               "doc_reads": fixture.doc_reads, "first": first}
                finally:
                    page.close()
                    (output / "partial.json").write_text(json.dumps(evidence, indent=2))
        browser.close()
    evidence["screenshots"] = {p.name: qualified.digest(p) for p in output.glob("*.png")}
    (output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
