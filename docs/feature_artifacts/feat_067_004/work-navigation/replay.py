"""Targeted offline work-navigation replay, using the qualified browser fixture."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "qualified", ROOT / "docs/feature_artifacts/feat_067_003/browser/replay.py"
)
qualified = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualified)


class NavigationFixture(qualified.Fixture):
    chat_append = False

    def respond(self, route):
        url = urlparse(route.request.url)
        if self.state == "chat" and url.path == f"/api/transcript/v1/{qualified.EPIC}":
            query = parse_qs(url.query)
            messages = [{"id": str(index), "author": "epic_manager",
                         "body": "Review evidence " + ("long source path /workspace/repository/" * 8)}
                        for index in range(15)]
            if query.get("direction") == ["after"]:
                messages = [{"id": "new-message", "author": "epic_architect",
                             "body": "Review complete."}] if self.chat_append else []
            record = {"method": route.request.method, "path": url.path, "query": url.query}
            self.requests.append(record)
            self.fulfill(route, record, json={"graph_id": qualified.EPIC,
                "incarnation": "fixture", "items": messages, "high_water_mark": 16,
                "completeness": "complete", "older_cursor": None, "after_cursor": "after-15"})
        else:
            super().respond(route)

    def capture(self, name, selector, out):
        locator = self.page.locator(selector).first
        locator.wait_for(state="visible", timeout=15000)
        self.snapshots.append({"name": name, "locator": selector,
                               "observation": locator.evaluate(qualified.MEASURE)})
        locator.screenshot(path=out / f"{name}.png", timeout=15000)


def run(output, baseline, widths, chat_only, review_only, recovery_complete_only, board_poll_focus_only):
    output.mkdir(parents=True)
    if review_only:
        outdated = deepcopy(qualified.REVIEW["semantic_threads"][0])
        outdated["id"] = "outdated-fixture"
        outdated["freshness"] = "outdated"
        outdated["outdated_reason"] = "revision_mismatch"
        qualified.REVIEW["semantic_threads"].append(outdated)
    hashes = qualified.source_hashes()
    started = time.monotonic()
    evidence = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                "sources": hashes, "baseline": baseline, "cases": {}}
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        evidence["chromium"] = browser.version
        for width in widths:
            scenarios = (
                ("board", "empty", "dark"), ("board", "recovery", "dark"),
                ("plan", "missing", "dark"), ("plan", "missing", "light"),
            )
            if chat_only:
                scenarios = (("board", "chat", "dark"),)
            if review_only:
                scenarios = (("plan", "populated", "dark"), ("plan", "populated", "light"))
            if recovery_complete_only or board_poll_focus_only:
                scenarios = (("board", "recovery", "dark"),)
            for surface, state, theme in scenarios:
                name = f"{surface}-{state}-{width}-{theme}"
                page = browser.new_page(viewport={"width": width, "height": 900},
                                        color_scheme=theme, service_workers="block")
                fixture = NavigationFixture(page, surface, state)
                try:
                    page.goto("http://fixture.invalid/" + ("war-room" if surface == "board" else f"plan/{qualified.EPIC}"))
                    if state == "chat":
                        message = page.locator('[data-message-id="0"]')
                        expect(message).to_be_visible(timeout=15000)
                        expect(page.locator("#chat-body")).to_be_disabled()
                        message.focus()
                        page.locator("#chat-messages").evaluate("el => el.scrollTop = 0")
                        fixture.capture(name + "-history", "#epic-war-room-chat", output)
                        fixture.chat_append = True
                        expect(page.locator('[data-message-id="new-message"]')).to_be_attached(timeout=15000)
                        if not baseline:
                            assert page.evaluate("document.activeElement.dataset.messageId") == "0"
                            assert page.locator("#chat-messages").evaluate("el => el.scrollTop") == 0
                        fixture.capture(name + "-poll", "#epic-war-room-chat", output)
                    elif state == "empty":
                        page.wait_for_function("document.querySelector('#war-room-board')")
                        fixture.capture(name + "-loading", "#war-room-board", output)
                        fixture.release("board", 503, json={"error": "Fixture board offline"})
                        page.locator("#war-room-board .load-deadline").wait_for()
                        fixture.capture(name + "-error", "#war-room-board", output)
                        if not baseline:
                            retry = page.get_by_role("button", name="Retry board")
                            retry.focus()
                            retry.press("Enter")
                        page.locator("#war-room-board .load-deadline").wait_for(state="hidden", timeout=10000)
                        fixture.capture(name + "-empty", "#war-room-board", output)
                        assert page.locator(".board-row").count() == 0
                    elif state == "recovery":
                        if board_poll_focus_only:
                            trigger = page.get_by_role("button", name="Change provider", exact=True).first
                            trigger.focus()
                            original = trigger.element_handle()
                            page.wait_for_function("node => !node.isConnected", arg=original)
                            expect(trigger).to_be_focused()
                            fixture.capture(name + "-retained", "#war-room-board", output)
                            fixture.state = "populated"
                            expect(trigger).to_have_count(0, timeout=15000)
                            fixture.capture(name + "-removed", "#war-room-board", output)
                            if not baseline:
                                expect(page.locator("#board-heading")).to_be_focused()
                            assert not [r for r in fixture.requests if r["method"] == "POST"]
                        elif recovery_complete_only:
                            trigger = page.get_by_role("button", name="Change provider", exact=True).first
                            trigger.focus()
                            trigger.press("Enter")
                            dialog = page.get_by_role("dialog", name=f"Provider diagnostics for {qualified.EPIC}")
                            submit = dialog.locator("#btn-submit-provider-recovery")
                            expect(submit).to_be_disabled()
                            fixture.release("inventory", json=qualified.INVENTORY)
                            expect(submit).to_be_enabled()
                            submit.focus()
                            submit.press("Enter")
                            expect(dialog.get_by_text("Applying provider selection…")).to_be_visible()
                            fixture.state = "populated"
                            fixture.release("recovery", json={"ok": True})
                            expect(dialog).to_be_hidden()
                            expect(trigger).to_have_count(0)
                            page.wait_for_timeout(100)  # Allow the native dialog close event to run.
                            fixture.capture(name + "-completed", "#war-room-board", output)
                            if not baseline:
                                expect(page.locator("#board-heading")).to_be_focused()
                            attempts = [r for r in fixture.requests if r["path"] == f"/api/provider-recovery/{qualified.EPIC}/change"]
                            assert len(attempts) == 1 and attempts[0]["status"] == 200
                            assert attempts[0]["payload"] == qualified.RECOVERY["provider_recovery"]["selection"]
                        else:
                            fixture.recovery(name, output)
                        if not baseline and not recovery_complete_only and not board_poll_focus_only:
                            pending = next(item["observation"] for item in fixture.snapshots
                                           if item["name"].endswith("-pending"))
                            refused = next(item["observation"] for item in fixture.snapshots
                                           if item["name"].endswith("-refused"))
                            assert pending["focus"]["id"] == "provider-recovery-status"
                            assert refused["focus"]["id"] == "btn-submit-provider-recovery"
                    elif state == "missing":
                        fixture.capture(name + "-loading", "#plan-loading", output)
                        fixture.release("plan", 404, json={"error": "Fixture plan missing"})
                        fixture.capture(name + "-error", "#plan-error", output)
                        if not baseline:
                            fixture.state = "populated"
                            retry = page.get_by_role("button", name="Retry plan")
                            retry.focus()
                            retry.press("Enter")
                            expect(page.locator("#plan-body")).to_be_visible(timeout=15000)
                            fixture.capture(name + "-retried", "#plan-body", output)
                    else:
                        expect(page.locator("#plan-body")).to_be_visible(timeout=15000)
                        page.get_by_role("button", name="Comment on source line", exact=False).first.click()
                        fixture.capture(name + "-inline", ".plan-inline-comment-compose", output)
                        page.locator(".plan-inline-comment-compose").get_by_role("button", name="Cancel").click()
                        page.locator('[data-review-tab="c4"]').click()
                        fixture.capture(name + "-current", ".paired-c4-thread-current", output)
                        fixture.capture(name + "-outdated", ".paired-c4-thread-outdated", output)
                        expect(page.get_by_text("This outdated thread remains blocking until it is resolved.")).to_be_visible()
                    assert not fixture.errors, fixture.errors
                    evidence["cases"][name] = {"observations": fixture.snapshots, "requests": fixture.requests}
                finally:
                    page.close()
                # Keep completed case observations even if a later case fails.
                (output / "partial.json").write_text(json.dumps(evidence, indent=2) + "\n")
        browser.close()
    assert hashes == qualified.source_hashes()
    evidence["screenshots"] = {p.name: qualified.digest(p) for p in output.glob("*.png")}
    evidence["elapsed_seconds"] = time.monotonic() - started
    (output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--width", type=int, choices=[1440, 390], action="append")
    parser.add_argument("--chat-only", action="store_true")
    parser.add_argument("--review-only", action="store_true")
    parser.add_argument("--recovery-complete-only", action="store_true")
    parser.add_argument("--board-poll-focus-only", action="store_true")
    args = parser.parse_args()
    run(args.output, args.baseline, args.width or [1440, 390], args.chat_only, args.review_only,
        args.recovery_complete_only, args.board_poll_focus_only)
