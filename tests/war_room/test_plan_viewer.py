"""Plan viewer HTML route (task_056)."""

from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request
from http import HTTPStatus
from pathlib import Path

import pytest

from cascade.comments import section_slug

from dataclasses import replace

from cascade.board.store import read_doc, write_doc
from cascade.war_room.server import serve
from tests.support import add_doc, commit_board, make_repo

_PLAN_RENDER_APPENDIX = """

## Fixture appendix

| Key | Value |
|-----|-------|
| tier | feature |

```mermaid
flowchart TD
  A[Start] --> B[End]
```

Link: [feat_012](../../features/1_backlog/feat_012_plan_viewer.md).
"""

_STATIC_VENDOR = (
    Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "vendor"
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get_html(url: str) -> tuple[int, str, dict[str, str]]:
    with urllib.request.urlopen(url) as resp:
        raw = resp.read()
        headers = dict(resp.headers)
        return resp.status, raw.decode(), headers


def _get_html_expect_error(url: str) -> tuple[int, str]:
    try:
        _get_html(url)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()
    raise AssertionError("expected HTTP error")


@pytest.fixture
def war_room_server(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_get_plan_known_doc(war_room_server):
    base = war_room_server
    status, html, headers = _get_html(f"{base}/plan/epic_001")
    assert status == HTTPStatus.OK
    assert "text/html" in headers.get("Content-type", headers.get("Content-Type", ""))
    assert 'data-work-id="epic_001"' in html
    assert "Back to War Room" in html
    assert "/static/vendor/marked.min.js" in html
    assert 'src="/static/vendor/mermaid.min.js"' not in html
    assert "/static/plan_viewer.js" in html
    assert "Timed out after 10s" in html
    assert "load-deadline-banner" in html
    _status, plan_js, _headers = _get_html(f"{base}/static/plan_viewer.js")
    assert "/static/vendor/mermaid.min.js" in plan_js
    assert "Timed out after 10s" in plan_js
    assert "PAGE_LOAD_MS = 10000" in plan_js
    assert 'id="plan-meta-parent-rev-note"' in html
    assert 'id="plan-comments"' in html
    assert "setInterval" not in plan_js
    assert 'tier === "task"' in plan_js
    assert "data-src-line" in plan_js
    assert "data-comment-id" in plan_js
    assert "plan-comment-section" not in html
    assert "sectionSlug" in plan_js
    assert "plan-gutter-add" in plan_js
    assert "plan-comment-resolve" in plan_js
    assert "/api/comment/resolve" in plan_js
    assert "plan-inline-threads" in plan_js
    assert "partitionRootThreads" in plan_js
    assert "clearManagedInlineThreadContainers" in plan_js
    assert "initPlanComments: initPlanComments" in plan_js
    assert "options.testHooks" in plan_js


def test_feature_and_task_plan_resources(tmp_path):
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_001", title="Sample feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Sample task", tier="task", parent="feat_001")
    commit_board(root)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        status, html, _headers = _get_html(f"{base}/plan/task_001")
        assert status == HTTPStatus.OK
        assert 'data-work-id="task_001"' in html
        assert 'id="plan-comments"' in html
        playwright = pytest.importorskip("playwright.sync_api")
        with playwright.sync_playwright() as runtime:
            try:
                browser = runtime.chromium.launch()
            except playwright.Error as exc:
                pytest.skip(f"Chromium unavailable: {exc}")
            try:
                page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
                reads = []
                page.on("request", lambda req: reads.append(req.url))
                page.goto(base + "/plan/feat_001#plan-comments", wait_until="domcontentloaded")
                playwright.expect(page.locator("#plan-body")).to_be_visible()
                playwright.expect(page.locator("#plan-comments")).to_be_in_viewport()
                playwright.expect(page.locator("#plan-comment-status")).to_have_text("")
                playwright.expect(page.locator(".feature-plan-approval-button")).to_be_enabled()
                playwright.expect(page.locator(".feature-plan-approval-scope")).to_contain_text("written")
                page.goto(base + "/plan/task_001", wait_until="domcontentloaded")
                playwright.expect(page.locator("#plan-body")).to_be_visible()
                playwright.expect(page.locator("#review-status")).to_have_text("")
                playwright.expect(page.locator("#plan-comments")).to_be_hidden()
                playwright.expect(page.locator("#epic-plan-readiness-host")).to_be_hidden()
                assert not any("/api/comments/task_" in url or "/api/architecture/" in url
                               or "-comparison?" in url for url in reads)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_get_plan_markdown_fixture_doc(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_012", title="Plan viewer", tier="feature", parent="epic_001")
    doc = read_doc("feat_012", root=root)
    write_doc(replace(doc, body=doc.body + _PLAN_RENDER_APPENDIX), root=root)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        status, html, _headers = _get_html(f"{base}/plan/feat_012")
        assert status == HTTPStatus.OK
        assert 'data-work-id="feat_012"' in html
        assert "/static/vendor/marked.min.js" in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_plan_viewer_vendor_files_on_disk():
    marked = _STATIC_VENDOR / "marked.min.js"
    mermaid = _STATIC_VENDOR / "mermaid.min.js"
    assert marked.is_file()
    assert mermaid.is_file()


def test_get_plan_empty_id(war_room_server):
    base = war_room_server
    code, html = _get_html_expect_error(f"{base}/plan/")
    assert code == HTTPStatus.NOT_FOUND
    assert "Back to War Room" in html


def test_get_plan_unknown_doc(war_room_server):
    base = war_room_server
    code, html = _get_html_expect_error(f"{base}/plan/not_a_doc")
    assert code == HTTPStatus.NOT_FOUND
    assert "Back to War Room" in html


def test_get_plan_rejects_path_traversal(war_room_server):
    base = war_room_server
    code, _html = _get_html_expect_error(f"{base}/plan/epic_001/evil")
    assert code == HTTPStatus.NOT_FOUND


def test_section_slug_fixture_matches_python() -> None:
    fixture = Path(__file__).resolve().parent / "fixtures" / "section_slug_vectors.json"
    pairs = json.loads(fixture.read_text(encoding="utf-8"))
    for heading, expected in pairs:
        assert section_slug(heading) == expected
        assert "_" not in expected


def test_static_plan_viewer_js(war_room_server):
    base = war_room_server
    status, _body, headers = _get_html(f"{base}/static/plan_viewer.js")
    assert status == HTTPStatus.OK
    assert "javascript" in headers.get("Content-type", headers.get("Content-Type", "")).lower()


def test_post_plan_method_not_allowed(war_room_server):
    base = war_room_server
    req = urllib.request.Request(
        f"{base}/plan/epic_001",
        method="POST",
        data=b"{}",
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(req)
    assert exc_info.value.code == HTTPStatus.METHOD_NOT_ALLOWED


def test_active_epic_plan_and_comment_use_one_read_snapshot(tmp_path, monkeypatch):
    """A posted comment must not force repeated authoritative board refreshes."""
    from cascade.comments.store import comment
    from cascade.epic import plan_readiness
    from cascade.board import store

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Active epic", tier="epic", status="active")
    comment("epic_001", "global", "Keep this review visible", author="human", root=root)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)

    original = plan_readiness.project_epic_plan_readiness
    projected = []

    def project(*args, **kwargs):
        assert store._board_scan_snapshot.get() is not None
        projected.append(kwargs["board"])
        return original(*args, **kwargs)

    def unexpected_action_read(*args, **kwargs):
        pytest.fail("GET /api/doc must not run authoritative readiness admission")

    monkeypatch.setattr(plan_readiness, "project_epic_plan_readiness", project)
    monkeypatch.setattr(plan_readiness, "compute_epic_plan_readiness", unexpected_action_read)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        status, raw, _ = _get_html(f"{base}/api/doc/epic_001")
        assert status == HTTPStatus.OK
        payload = json.loads(raw)
        assert payload["meta"]["plan_readiness"] == payload["plan_readiness"]
        assert projected and all(board is projected[0] for board in projected)
        status, raw, _ = _get_html(f"{base}/api/comments/epic_001")
        assert status == HTTPStatus.OK
        assert [row["body"] for row in json.loads(raw)["comments"]] == ["Keep this review visible"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.mark.parametrize(("width", "theme"), [(1440, "dark"), (390, "light")])
def test_plan_bootstrap_mounts_canonical_software_dependency_review(
    tmp_path, width, theme
):
    """The ordinary Plan entry point consumes the same software facts as Board."""
    from copy import deepcopy

    from tests.war_room.test_dependency_actions_api import _prepare, _server

    playwright = pytest.importorskip("playwright.sync_api")
    root = make_repo(tmp_path, git=True)
    add_doc(root, id="epic_001", title="Active epic", tier="epic", status="active")
    add_doc(root, id="epic_002", title="Backlog epic", tier="epic")
    entry, _scope = _prepare(root)
    commit_board(root)

    with _server(root) as base, playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page(
                viewport={"width": width, "height": 900}, color_scheme=theme
            )
            with page.expect_response(base + "/api/plan/epic_001/review-state?*") as response:
                page.goto(base + "/plan/epic_001")
            payload = response.value.json()
            projection = payload["meta"]["software_dependency_status"]
            assert projection["dependencies"][0]["dependency_id"] == entry.dependency_id
            assert payload["plan_readiness"]["can_approve_plan"] is False
            playwright.expect(page.locator("#plan-body")).to_be_visible()
            approve = page.get_by_role("button", name="Approve plan", exact=True)
            playwright.expect(approve).to_be_disabled()
            page.screenshot(path=tmp_path / "plan-dependencies-initial.png")
            panel = page.get_by_role(
                "region", name="Software dependency review for epic_001"
            )
            playwright.expect(panel).to_be_visible()
            playwright.expect(
                panel.get_by_text(entry.version, exact=True).first
            ).to_be_visible()

            # Replay an action response at the existing endpoint. The GET above
            # and all page assets are real; no dependency operation is executed.
            refreshed = deepcopy(projection)
            updated_reason = "Verify the current dependency evidence before approval."
            refreshed["planning_readiness"] = {
                **payload["plan_readiness"],
                "approve_disabled_explanation": updated_reason,
            }
            calls = []

            def retry_response(route):
                calls.append(route.request.post_data_json)
                route.fulfill(json={"dependency_status": refreshed})

            page.route(base + "/api/ping_dependency_team", retry_response)
            # Only the revision-bound read can update the approval explanation.
            page.route(base + "/api/plan/epic_001/review-state?*", lambda route: route.fulfill(
                json={**payload, "plan_readiness": refreshed["planning_readiness"]}
            ))
            retry = panel.get_by_role("button", name="Retry verification")
            retry.focus()
            retry.press("Enter")
            playwright.expect(
                page.locator(".epic-plan-approve-disabled-reason")
            ).to_have_text(updated_reason)
            playwright.expect(approve).to_be_disabled()
            assert len(calls) == 1
            assert calls[0]["epic_id"] == "epic_001"
            assert calls[0]["request_id"]
            assert calls[0]["approval_references"] == {}
            page.screenshot(path=tmp_path / "plan-dependencies-refreshed.png")
            with page.expect_response(base + "/api/plan/epic_002/review-state?*") as absent:
                page.goto(base + "/plan/epic_002")
            assert "software_dependency_status" not in absent.value.json()["meta"]
            playwright.expect(page.locator("#plan-body")).to_be_visible()
            playwright.expect(page.locator("#dependency-review-host")).to_be_hidden()
        finally:
            browser.close()


def test_slow_document_survives_generic_deadline_and_shows_progress(war_room_server, monkeypatch):
    """A busy review read can outlast the normal ten-second HTTP deadline."""
    import time
    from cascade.war_room.server import WarRoomRequestHandler

    playwright = pytest.importorskip("playwright.sync_api")
    original = WarRoomRequestHandler._handle_plan_resource

    def slow_read(handler, work_id, resource):
        if resource == "content":
            time.sleep(10.25)
        original(handler, work_id, resource)

    monkeypatch.setattr(WarRoomRequestHandler, "_handle_plan_resource", slow_read)
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page()
            page.goto(war_room_server + "/plan/epic_001", wait_until="domcontentloaded")
            playwright.expect(page.locator("#plan-loading")).to_contain_text("Still loading epic_001")
            playwright.expect(page.locator("#plan-body")).to_be_visible(timeout=15000)
            playwright.expect(page.locator("#plan-error")).to_be_hidden()
        finally:
            browser.close()


@pytest.mark.parametrize(("width", "height", "theme"), [(1440, 900, "light"), (390, 844, "dark"), (1440, 900, "dark"), (390, 844, "light")])
def test_progressive_plan_resources(war_room_server, width, height, theme, tmp_path):
    """Hold secondary requests across real navigation and tab changes."""
    playwright = pytest.importorskip("playwright.sync_api")
    base = war_room_server
    sha = "a" * 40
    identity = {"work_id": "epic_001", "document_sha": sha}
    meta = {
        "tier": "epic", "id": "epic_001", "title": "Long title " + "x" * 96,
        "status": "active", "path": "docs/epics/2_active/epic_001_scope.md",
    }
    comparison = {
        "state": "draft", "owner_work_id": "epic_001",
        "current_revision": "b" * 40, "proposed_revision": "c" * 40,
        "plan": {"current": "Old scope", "proposed": "# Proposed scope"},
        "designs": [],
    }
    reads = []
    reviews = []
    threads = []
    briefs = []
    diagrams = []
    designs = []
    errors = []
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page(
                viewport={"width": width, "height": height}, color_scheme=theme
            )
            page.on("pageerror", lambda error: errors.append(str(error)))
            cancelled = []
            page.on("requestfailed", lambda request: cancelled.append((request.url, request.failure)))

            def route_api(route):
                path = route.request.url.removeprefix(base)
                reads.append(path)
                if path == "/api/doc/epic_001?view=content":
                    route.fulfill(json={"meta": meta, "sha": sha, "body": "# Proposed scope " + sha[:7]})
                elif path == "/api/comments/epic_001":
                    threads.append(route)
                elif path.startswith("/api/plan/epic_001/review-state?document_sha="):
                    reviews.append(route)
                elif path == "/api/plan/epic_001/brief-comparison?document_sha=" + sha:
                    briefs.append(route)
                elif path.startswith("/api/plan/epic_001/design-inventory?"):
                    designs.append(route)
                elif path == "/api/ping_dependency_team":
                    route.fulfill(json={"dependency_status": dependency})
                elif path.startswith("/api/architecture/"):
                    diagrams.append(route)
                else:
                    route.fulfill(status=503)

            page.route("**/api/**", route_api)
            expect = playwright.expect
            def hold_tabs():
                for tab, label in (("design", "Loading design"), ("c4", "Loading architecture")):
                    page.locator(f'[data-review-tab="{tab}"]').click()
                    expect(page.locator(".review-design-panel" if tab == "design" else "#architecture-status")).to_contain_text(label)
                page.locator('[data-review-tab="work"]').click()
                preview = diagrams.pop()
                diagrams.pop().fulfill(status=503)
                return designs.pop(), preview

            def check_work():
                expect(page.locator('[data-review-tab="work"]')).to_have_attribute("aria-pressed", "true")
                expect(page.locator("#plan-body")).to_contain_text(sha[:7])
                expect(page.locator(".plan-comment-body-text")).to_have_text("Check the scope " + sha[:7])
                expect(page.locator("#architecture-retry")).to_be_hidden()
                expect(page.locator("#architecture-status")).to_be_hidden()

            for attempt in range(2):
                if attempt:
                    sha = "e" * 40
                    identity["document_sha"] = sha
                    page.reload(wait_until="domcontentloaded")
                else:
                    page.goto(base + "/plan/epic_001#plan-comments", wait_until="domcontentloaded")
                expect(page.locator("#plan-body")).to_contain_text("Proposed scope")
                expect(page.locator("#plan-comments")).to_be_in_viewport()
                expect(page.locator("#plan-comment-status")).to_contain_text("Loading")
                body_ms = page.evaluate("performance.now()")
                threads[-1].fulfill(json={"comments": [{
                    "id": "review-1", "author": "human", "body": "Check the scope " + sha[:7],
                    "state": "open", "section": "global", "doc_sha": "d" * 40,
                }]})
                expect(page.locator("#plan-comment-status")).to_have_text("")
                expect(page.locator(".plan-comment-body-text")).to_have_text("Check the scope " + sha[:7])
                expect(page.locator("#review-status")).to_contain_text("Approval unavailable")
                assert not briefs and not diagrams and not designs
                print(theme, attempt, "Markdown", body_ms, "thread",
                      page.evaluate("performance.now()"), "ms", reads)
                assert any(url.endswith("/review-state?document_sha=" + sha) for url in reads)
                page.screenshot(path=tmp_path / f"{theme}-comments-{attempt}.png")
                if not attempt:
                    prior_design, prior_c4 = hold_tabs()
                    old_sha = sha
            check_work()
            expect(page.locator("#plan-comments")).to_be_in_viewport()
            expect(page.locator(".epic-plan-readiness-approve")).to_have_count(0)
            prior_design.fulfill(json={"meta": meta, "sha": old_sha, "comparison": comparison})
            prior_c4.fulfill(status=503)
            print("Reload cancellations", cancelled)
            check_work()
            reviews[0].fulfill(json={
                **identity, "document_sha": "a" * 40, "meta": meta,
                "paired_review": {"state": "missing_review"},
                "plan_readiness": {"status": "ready_for_review", "can_approve_plan": True},
            })
            expect(page.locator("#epic-plan-readiness-host")).to_be_hidden()
            reviews[-1].fulfill(json={**identity, "document_sha": "f" * 40, "meta": meta})
            retry = page.locator("#review-retry")
            expect(retry).to_be_visible()
            retry.focus()
            retry.press("Enter")
            expect(retry).to_have_text("Refresh review")
            expect(page.locator("#epic-plan-readiness-host")).to_be_hidden()
            expect(page.locator("#review-status")).to_contain_text("Checking")
            toggle = page.locator("#brief-toggle")
            toggle.focus()
            assert toggle.evaluate("el => getComputedStyle(el).outlineStyle !== 'none'")
            with page.expect_request("**/brief-comparison?*"):
                toggle.press("Enter")
            expect(toggle).to_have_attribute("aria-disabled", "true")
            expect(page.locator("#plan-body")).to_be_visible()
            briefs[0].fulfill(status=503)
            expect(toggle).to_be_enabled()
            with page.expect_request("**/brief-comparison?*"):
                toggle.press("Enter")
            expect(toggle).to_have_attribute("aria-disabled", "true")
            briefs[-1].fulfill(json={**identity, **comparison})
            expect(page.locator(".review-rendered-before")).to_contain_text("Old scope")
            toggle.press("Enter")
            expect(page.locator(".review-rendered-before")).to_be_hidden()
            expect(page.locator("#plan-body")).to_have_count(1)
            expect(page.locator(".plan-comment-body-text")).to_have_count(1)
            reviews[-1].fulfill(status=503)
            expect(retry).to_be_visible()
            retry.press("Enter")
            expect(retry).to_have_text("Refresh review")
            expect(page.locator("#review-status")).to_contain_text("Checking")
            old = reviews[-1]
            with page.expect_request("**/review-state?*"):
                retry.press("Enter")
            old.fulfill(json={
                **identity, "meta": meta,
                "paired_review": {"state": "missing_review"},
                "plan_readiness": {"status": "ready_for_review", "can_approve_plan": True},
            })
            expect(page.locator("#epic-plan-readiness-host")).to_be_hidden()
            dependency = {
                "epic_id": "epic_001", "status": "dependency_blocked",
                "manifest": {"revision": 4}, "responsible_actor": "human",
                "planning_readiness": {"can_approve_plan": True},
            }
            review = {
                **identity, "meta": {**meta, "parent_rev": "123456789",
                                     "software_dependency_status": dependency},
                "paired_review": {"state": "pending"},
                "plan_readiness": {"status": "ready_for_review", "can_approve_plan": True},
            }
            reviews[-1].fulfill(json=review)
            ping = page.get_by_role("button", name="Retry verification")
            approve = page.locator(".epic-plan-readiness-approve")
            expect(ping).to_be_visible()
            expect(page.locator("#plan-meta-parent-rev-note")).to_contain_text("1234567")
            expect(approve).to_have_count(0)
            context = {
                "owner_work_id": "epic_001", "plan_revision": sha,
                "review_unit_id": "unit-1", "reviewed_tuple_digest": "d" * 64,
                "target_repository_key": "target-1",
            }
            review["paired_review"] = {
                "state": "ready", "approval_context": context,
                "review_unit_id": context["review_unit_id"],
                "reviewed_tuple_digest": context["reviewed_tuple_digest"],
            }
            review["meta"]["software_dependency_status"] = {**dependency, "status": "ready"}
            with page.expect_request("**/review-state?*"):
                ping.click()
            expect(approve).to_have_count(0)
            reviews[-1].fulfill(json=review)
            expect(approve).to_have_count(1)
            expect(approve).to_be_enabled()
            late_design, late_c4 = hold_tabs()
            check_work()
            expect(approve).to_be_enabled()
            with page.expect_response("**/design-inventory?*"):
                late_design.fulfill(status=503)
            late_c4.fulfill(status=503)
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
            check_work()
            expect(approve).to_be_enabled()
            page.route("**/review-state?*", lambda route: route.fulfill(status=409), times=1)
            with page.expect_request("**/approve_epic_plan") as approval:
                approve.click()
            assert approval.value.post_data_json == {"id": "epic_001", "review_context": context}
            expect(retry).to_be_visible()
            expect(approve).to_be_disabled()
            page.locator('[data-review-tab="c4"]').click()
            expect(page.locator("#architecture-status")).to_be_visible()
            diagrams[0].fulfill(status=503)
            architecture_retry = page.locator("#architecture-retry")
            expect(architecture_retry).to_be_visible()
            with page.expect_request("**/architecture/plan-preview"):
                architecture_retry.press("Enter")
            expect(page.locator("#architecture-status")).to_contain_text("Loading architecture")
            page.locator('[data-review-tab="work"]').click()
            assert len(diagrams) == 2
            diagrams[1].fulfill(status=503)
            expect(page.locator("#architecture-retry")).to_be_hidden()
            design = page.locator('[data-review-tab="design"]')
            with page.expect_request("**/design-inventory?*"):
                design.click()
            panel = page.locator(".review-design-panel")
            expect(panel).to_contain_text("Loading design")
            pair = {**identity, "comparison_id": "pair", "owner_work_id": "epic_001",
                    "current_revision": "b" * 40, "proposed_revision": "c" * 40}
            designs[0].fulfill(json={**pair, "state": "unavailable", "message": "Unavailable"})
            with page.expect_request("**/design-inventory?*") as request:
                panel.get_by_text("Retry inventory").press("Enter")
            assert request.value.url.endswith("&comparison_id=pair")
            files = []

            page.route("**/design-comparison?*", lambda route: files.append(route))

            def trigger(routes, action):
                # The request event can precede delivery to the route handler.
                count = len(routes)
                action()
                for _ in range(100):
                    if len(routes) > count:
                        return
                    page.wait_for_timeout(10)
                pytest.fail("No routed request")

            def select_file(control):
                trigger(files, lambda: control.press("Enter"))

            entries = [
                {"entry_id": key, "path": key + "/DESIGN.md", "status": "changed", "selectable": True}
                for key in ("模块" * 24, "core")
            ]
            inventory = {**pair, "state": "ready", "entries": entries,
                         "current_documentation_revision": "b" * 40,
                         "proposed_documentation_revision": "9" * 40}
            designs[-1].fulfill(json={**inventory, "proposed_revision": "d" * 40})
            expect(panel).to_contain_text("Reload the plan")
            trigger(designs, panel.get_by_text("Refresh designs").click)
            designs[-1].fulfill(json=inventory)
            expect(panel).to_contain_text("Select a design")
            page.screenshot(path=tmp_path / f"{theme}-inventory.png")
            assert not files
            assert "/api/doc/epic_001" not in reads
            assert "/api/architecture/design-diff" not in reads
            first, second = panel.locator(".review-design-tree button").all()
            select_file(first)
            expect(panel.get_by_role("status").filter(has_text="Loading comparison")).to_be_visible()
            page.screenshot(path=tmp_path / f"{theme}-loading.png")
            select_file(second)
            response = {**pair, "entry_id": "core", "newer_revision_available": True}
            files[1].fulfill(json={**response, "state": "oversized", "message": "Too large"})
            expect(panel).to_contain_text("Too large")
            page.screenshot(path=tmp_path / f"{theme}-file-error.png")
            select_file(panel.get_by_text("Retry comparison"))
            expect(second).to_be_focused()
            assert files[1].request.url == files[2].request.url
            files[2].fulfill(json={**response, "state": "ready", "current": "# Old",
                                   "proposed": "# New", "added_lines": [1], "removed_lines": [1]})
            expect(panel.locator(".review-change-added")).to_have_text("New")
            files[0].fulfill(json={**response, "entry_id": entries[0]["entry_id"],
                                   "state": "ready", "proposed": "Late"})
            panel.get_by_text("Show proposed only").click()
            expect(panel.locator(".review-rendered-before")).to_be_hidden()
            expect(panel).to_contain_text("Newer revision")
            added = panel.locator(".review-change-added")
            expect(added).to_have_css("border-left-width", "3px")
            panel.locator(".review-rendered-after").get_by_text("Next change").click()
            expect(added).to_be_focused()
            second.click()
            assert len(files) == 3
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=tmp_path / f"{theme}-design.png")
            select_file(first)
            files[-1].fulfill(json={**response, "entry_id": entries[0]["entry_id"],
                                    "state": "ready", "proposed": "# Another"})
            expect(panel.locator(".review-rendered-after")).to_contain_text("Another")
            select_file(second)
            assert files[-1].request.url == files[2].request.url
            files[-1].fulfill(json={**response, "state": "unavailable", "message": "Access refused"})
            expect(panel).to_contain_text("Access refused")
            select_file(first)
            files[-1].fulfill(json={**response, "entry_id": entries[0]["entry_id"],
                                    "state": "ready", "proposed": "# Authorized again"})
            expect(panel).to_contain_text("Authorized again")
            assert len(files) == 6
            select_file(second)
            stale_file = files[-1]
            trigger(designs, panel.get_by_text("Refresh designs").click)
            expect(panel).to_contain_text("Loading design inventory")
            held = designs[-1]
            page.route("**/design-inventory?*", lambda route: route.fulfill(
                json={**inventory, "comparison_id": "fresh", "entries": []}
            ), times=1)
            with page.expect_request("**/design-inventory?*") as fresh:
                panel.get_by_text("Refresh designs").click()
            assert "comparison_id" not in fresh.value.url
            expect(panel).to_contain_text("No design documents")
            with page.expect_response(lambda reply: reply.request == stale_file.request):
                stale_file.fulfill(json={**response, "state": "unavailable", "message": "Expired file"})
            page.screenshot(path=tmp_path / f"{theme}-empty.png")
            held.fulfill(json=inventory)
            expect(panel).to_contain_text("No design documents")
            expect(page.locator(".review-tabs")).to_have_count(1)
            assert len(briefs) == 2
            page.locator('[data-review-tab="work"]').click()
            expect(page.locator("#plan-body")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=tmp_path / f"{theme}-ready.png")
            trigger(diagrams, page.locator('[data-review-tab="design"]').click)
            diagrams[-1].fulfill(json={
                "owner_work_id": "epic_001", "resources": [],
                "documentation_context_url": "/api/architecture/reviews/epic_001/context",
                "views": [{"key": "overview", "level": "context", "proposed": {"targets": []}}],
            })
            expect(page.locator("#architecture-status")).to_be_hidden()
            page.locator('[data-review-tab="design"]').click()
            trigger(diagrams, panel.locator(".paired-c4-context-toggle").click)
            expect(panel).to_contain_text("Loading pinned context")
            page.locator('[data-review-tab="work"]').click()
            trigger(briefs, toggle.click)
            briefs[-1].fulfill(json={**identity, **comparison})
            expect(page.locator("#plan-comparison .review-rendered-before")).to_be_visible()
            page.locator('[data-review-tab="design"]').click()
            trigger(designs, panel.get_by_text("Refresh designs").click)
            fresh_pair = {**pair, "comparison_id": "next", "proposed_revision": "e" * 40}
            designs[-1].fulfill(json={**inventory, **fresh_pair})
            expect(panel).to_contain_text("Select a design")
            select_file(panel.locator(".review-design-tree button").last)
            files[-1].fulfill(json={**response, **fresh_pair, "state": "ready", "proposed": "# Still usable"})
            expect(panel).to_contain_text("Still usable")
            diagrams[-1].fulfill(status=503)
            expect(panel.locator(".paired-c4-context-error")).to_contain_text("503")
            expect(panel).to_contain_text("Still usable")

            select_file(panel.locator(".review-design-tree button").first)
            files[-1].fulfill(json={**fresh_pair, "entry_id": entries[0]["entry_id"],
                                    "state": "ready", "proposed": "# After context failure"})
            expect(panel).to_contain_text("After context failure")
            trigger(diagrams, panel.get_by_text("Retry context").click)
            assert "view=overview" in diagrams[-1].request.url
            diagrams[-1].fulfill(json={"view_links": []})
            expect(panel).to_contain_text("No verified documents are linked")
            page.locator('[data-review-tab="work"]').click()
            expect(page.locator("#plan-comparison .review-rendered-columns")).to_have_count(0)
            trigger(briefs, toggle.click)
            page.locator('[data-review-tab="design"]').click()
            trigger(designs, panel.get_by_text("Refresh designs").click)
            designs[-1].fulfill(json=inventory)
            expect(panel).to_contain_text("Select a design")
            briefs[-1].fulfill(json={**identity, **comparison, "proposed_revision": "e" * 40})
            page.locator('[data-review-tab="work"]').click()
            expect(toggle).to_be_enabled()
            expect(page.locator("#plan-comparison .review-rendered-columns")).to_have_count(0)
            expect(page.locator("#plan-body")).to_be_visible()

            trigger(briefs, toggle.click)
            page.locator('[data-review-tab="design"]').click()
            trigger(designs, panel.get_by_text("Refresh designs").click)
            with page.expect_request_finished(lambda request: request == briefs[-1].request):
                briefs[-1].fulfill(json={**identity, **comparison})
            expect(panel).to_contain_text("Loading design inventory")
            updated = {**pair, "comparison_id": "updated", "proposed_revision": "d" * 40}
            designs[-1].fulfill(json={**inventory, **updated})
            select_file(panel.locator(".review-design-tree button").last)
            assert "comparison_id=updated" in files[-1].request.url
            files[-1].fulfill(json={**updated, "entry_id": "core", "state": "ready",
                                    "proposed": "# Updated design"})
            expect(panel).to_contain_text("Updated design")
            page.locator('[data-review-tab="work"]').click()
            expect(page.locator("#plan-comparison .review-rendered-columns")).to_have_count(0)
            trigger(briefs, toggle.click)
            briefs[-1].fulfill(json={**identity, **comparison, "proposed_revision": "d" * 40})
            expect(page.locator("#plan-comparison .paired-c4-revision")).to_contain_text("d" * 40)

            page.reload(wait_until="domcontentloaded")
            trigger(designs, page.locator('[data-review-tab="design"]').click)
            designs[-1].fulfill(json={**inventory, "entries": []})
            expect(panel).to_contain_text("No design documents")
            page.locator('[data-review-tab="work"]').click()
            trigger(briefs, toggle.click)
            briefs[-1].fulfill(json={**identity, **comparison, "proposed_revision": "d" * 40})
            expect(page.locator("#plan-comparison")).to_contain_text("Reload the plan")
            assert not errors
        finally:
            browser.close()


@pytest.mark.parametrize("width,height,theme", [
    (1440, 900, "light"), (390, 844, "dark"),
    (1440, 900, "dark"), (390, 844, "light"),
])
def test_active_plan_anchor_across_commit(tmp_path, width, height, theme):
    """Real content and comment reads must finish even with readiness withheld."""
    playwright = pytest.importorskip("playwright.sync_api")
    root = make_repo(tmp_path)
    epic = add_doc(root, id="epic_001", title="Operator review", tier="epic", status="active")
    feature = add_doc(root, id="feat_001", title="Evidence " * 14, tier="feature",
                      parent="epic_001", status="active")
    commit_board(root)
    server = serve(root=root, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with playwright.sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            for doc in (epic, feature):
                page = browser.new_page(viewport={"width": width, "height": height},
                                        color_scheme=theme)
                page.set_default_timeout(4000)
                held = []
                reads = []
                page.route("**/review-state?*", lambda route: held.append(route))
                page.on("request", lambda request: reads.append(request.url))
                work = doc.meta.id
                for version in ("first", "second"):
                    body = doc.body + f"\n\n# {version} scope\n\n" + "Review the dependency revision. " * 200
                    doc = read_doc(work, root=root)
                    write_doc(replace(doc, body=body), root=root)
                    with page.expect_response("**/api/doc/*?view=content") as content:
                        with page.expect_response("**/api/comments/*") as comments:
                            if version == "first":
                                page.goto(f"{base}/plan/{work}#plan-comments", wait_until="domcontentloaded")
                            else:
                                page.reload(wait_until="domcontentloaded")
                            playwright.expect(page.locator("#plan-body")).to_contain_text(version)
                            markdown_ms = page.evaluate("performance.now()")
                    playwright.expect(page.locator("#plan-comments")).to_be_in_viewport()
                    playwright.expect(page.locator("#plan-comment-status")).to_have_text("")
                    print(work, width, theme, version, markdown_ms, page.evaluate("performance.now()"),
                          [len(response.body()) for response in (content.value, comments.value)])
                    assert not any("/architecture/" in url or "comparison?" in url
                                   or url.endswith("/doc/" + work) for url in reads)
                    assert not page.locator(".feature-plan-approval-button:enabled, "
                                            ".epic-plan-readiness-approve:enabled").count()
                assert len(held) == 2
                assert held[0].request.url != held[1].request.url
                composer = page.locator("#plan-comment-body")
                composer.fill("Retain this draft through retry")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                held[1].fulfill(status=503)
                playwright.expect(page.locator("#review-retry")).to_be_visible()
                with page.expect_request("**/review-state?*"):
                    page.locator("#review-retry").press("Enter")
                held[0].fulfill(status=500)
                playwright.expect(composer).to_have_value("Retain this draft through retry")
                playwright.expect(page.locator("#review-status")).to_contain_text("Checking")
                playwright.expect(page.locator("#plan-body")).to_contain_text("second scope")
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.mark.parametrize("width,height", [(390, 844), (1440, 900)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_selected_c4_resources(war_room_server, width, height, theme, tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    pins = {"current": "base", "proposed": "change"}
    level = "systemContextViews"
    views = [{"key": key, "level": level, "state": "changed",
              "current_state": "present", "proposed_state": "present"}
             for key in ["A", "B" * 80]]
    inventory = dict(owner_work_id="feat_001", project_comparison=True, draft=True,
                     approval_context=None, snapshot_ids=pins, state="ready",
                     newer_revision_available=True, views=views)
    requests = []

    def route_api(route):
        if route.request.url.endswith("?view=content"):
            route.fulfill(json={"meta": {"id": "feat_001", "tier": "feature", "title": "Scope"},
                                "sha": "a" * 40, "body": "# Work"})
        elif "/design-inventory?" in route.request.url:
            route.fulfill(json=dict(
                work_id="feat_001", document_sha="a" * 40, state="ready",
                owner_work_id="feat_001", comparison_id="design-pair", current_revision="design-base",
                proposed_revision="design-head", current_documentation_revision="design-base",
                proposed_documentation_revision="design-head", entries=[]))
        elif route.request.url.endswith("/plan-preview"):
            requests.append(route.request.post_data_json)
            if requests[-1]["resource"] == "inventory":
                if len(requests) == 1:
                    route.fulfill(json=dict(inventory, state="render_unavailable", views=[]))
                else:
                    route.fulfill(json=inventory)
            else:
                pending.append(route)
                page.evaluate("count => window.heldViews = count", len(requests))
        else:
            route.fulfill(status=503)

    pending = []
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(str(exc))
        page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=theme)
        page.set_default_timeout(4000)
        page.route("**/api/**", route_api)
        # Deliver obsolete replies even when the browser tries to abort them.
        page.add_init_script("""
          const original = window.fetch;
          window.fetch = (url, init) => {
            if (String(url).endsWith("/plan-preview")) delete init.signal;
            return original(url, init);
          };
        """)
        page.goto(war_room_server + "/plan/feat_001")
        page.locator("#plan-body").wait_for()
        assert not requests
        page.locator('[data-review-tab="c4"]').click()
        inventory_retry = page.get_by_role("button", name="Retry inventory")
        inventory_retry.focus()
        inventory_retry.press("Enter")
        select = page.locator(".paired-c4-view-select")
        select.wait_for()
        assert requests[1] == dict(requests[0], snapshot_ids=pins, retry=True)
        page.wait_for_function("window.heldViews === 3")
        assert requests[0] == {"work_id": "feat_001", "resource": "inventory"}
        assert [r.get("view_key") for r in requests[2:]] == ["A"]
        assert select.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        page.screenshot(path=tmp_path / "loading.png", full_page=True)
        select.focus()
        with page.expect_request("**/plan-preview"):
            select.press("ArrowDown")
        page.wait_for_function("window.heldViews === 4")
        playwright.expect(select).to_be_focused()
        pending.pop().fulfill(status=503, json={"error": "Interrupted"})
        retry = page.get_by_role("button", name="Retry diagram")
        retry.wait_for()
        page.screenshot(path=tmp_path / "retry.png", full_page=True)
        retry.focus()
        with page.expect_request("**/plan-preview"):
            retry.press("Enter")
        page.wait_for_function("window.heldViews === 5")
        assert requests[-1] == dict(requests[-2], retry=True)
        assert requests[-1]["snapshot_ids"] == pins
        assert requests[-1]["level"] == level
        assert requests[-1]["view_key"] == views[1]["key"]

        def finish(route):
            request = route.request.post_data_json
            route.fulfill(json=dict(inventory, snapshot_ids=request["snapshot_ids"],
                                    view_key=request["view_key"], level=level,
                                    views=[dict(key=request["view_key"], level=level,
                                                combined_empty=True)]))

        finish(pending.pop())
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        finish(pending.pop())
        playwright.expect(select).to_have_value(views[1]["key"] + "\0" + level)
        with page.expect_request("**/plan-preview"):
            select.select_option(index=0)
        page.wait_for_function("window.heldViews === 6")
        inventory["snapshot_ids"] = {"current": "next", "proposed": "new"}
        with page.expect_request(lambda r: r.url.endswith("/plan-preview") and
                                 r.post_data_json.get("snapshot_ids") == inventory["snapshot_ids"]):
            page.locator(".paired-c4-refresh-latest").click()
        page.wait_for_function("window.heldViews === 8")
        finish(pending.pop(0))
        status = page.locator('.paired-c4-status[role="status"]')
        playwright.expect(status).to_contain_text("Loading diagram A")
        finish(pending.pop())
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        page.screenshot(path=tmp_path / "ready.png", full_page=True)
        next_read = len(requests) + 1
        select.select_option(index=1)
        page.wait_for_function("count => window.heldViews === count", arg=next_read)
        finish(pending.pop())
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        count = len(requests)
        select.select_option(index=0)
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        assert len(requests) == count
        # The independent Design panel survives C4 renders and cached re-entry.
        page.locator('[data-review-tab="design"]').click()
        design = page.locator(".review-design-panel")
        playwright.expect(design).to_contain_text("design-base → Proposed design-head")
        playwright.expect(design).to_contain_text("No design documents.")
        page.locator('[data-review-tab="c4"]').click()
        page.locator(".paired-c4-side .paired-c4-empty").wait_for()
        assert len(requests) == count
        page.locator('[data-review-tab="design"]').click()
        playwright.expect(design).to_contain_text("No design documents.")
        page.locator('[data-review-tab="work"]').click()
        playwright.expect(page.locator("#plan-body")).to_be_visible()
        browser.close()


@pytest.mark.parametrize("removed", [False, True])
def test_direct_code_review(war_room_server, tmp_path, removed):
    from cascade.war_room.architecture_routes import _inventory_views
    from cascade.war_room.plan_comparison import _inventory_parents

    playwright = pytest.importorskip("playwright.sync_api")
    pins = {"current": "base", "proposed": "head"}
    parent = {"key": "components", "level": "componentViews"}
    workspace = {"model": {"id": "1", "properties": {"cascade.semanticId": "system"}},
                 "views": {"containerViews": [{"key": key, "softwareSystemId": "1"}
                                              for key in ("containers", "focused")],
                           "componentViews": [{"key": "components", "containerId": "2"}],
                           "customViews": [{"key": "implementation", "properties": {
                               "cascade.codeComponent": "component.worker"}}]}}
    workspace["model"]["containers"] = [{"id": "2", "properties": {"cascade.semanticId": "core"}}]
    levels = dict(context="systemContextViews", containers="containerViews", focused="containerViews",
                  components="componentViews", implementation="codeViews")
    ids = dict(context=["system", "sibling"], containers=["core", "extra"], focused=["core"],
               components=["component.worker"], implementation=["worker"])
    rows = {key: {"targets": [{"semantic_id": name} for name in names]} for key, names in ids.items()}
    projected = _inventory_views(workspace, rows, levels)
    index = {(v["key"], v["level"]): v for v in projected}
    proposed = dict(index)
    if removed:
        del proposed[("implementation", "codeViews")]
    sides = {"current": index, "proposed": proposed}
    views = [dict(key=key, level=level, state="unchanged", parents=_inventory_parents(sides, key, level),
                  current_members=item["members"], proposed_members=item["members"])
             for (key, level), item in index.items()]
    code = views[-1]
    if removed:
        del code["proposed_members"]
        code.update(state="removed", current_state="present", proposed_state="absent")
    else:
        del code["current_members"]
        code.update(state="added", current_state="absent", proposed_state="present")
    inventory = dict(owner_work_id="feat_001", project_comparison=True, draft=True,
                     approval_context=None, snapshot_ids=pins, state="ready", views=views)
    reads = []
    split = False
    publications = []

    def handle(route):
        if route.request.url.endswith("?view=content"):
            route.fulfill(json={"meta": {"id": "feat_001", "tier": "feature", "title": "Scope"},
                                "sha": "a" * 40, "body": "# Work"})
        elif split and route.request.url.endswith("/plan-preview"):
            route.fulfill(status=503, json={"error": "Draft diagrams require a published review for split architecture repositories"})
        elif split and "/api/architecture/reviews/" in route.request.url:
            publications.append(f"Published evidence {len(publications) + 1}")
            route.fulfill(json={"owner_work_id": "feat_001", "state": "ready", "views": [],
                                "resources": [], "summary": publications[-1]})
        elif "/api/architecture/resources/" in route.request.url:
            route.fulfill(content_type="text/plain", body=route.request.url.split("/")[-2])
        elif route.request.url.endswith("/plan-preview"):
            request = route.request.post_data_json
            reads.append(request)
            if request["resource"] == "inventory":
                route.fulfill(json=inventory)
                return
            key = request["view_key"]
            view = dict(key=key, level=request["level"], combined_empty=True)
            if key == "context":
                choices = [dict(view_key=name, level="containerViews", scope_id="system")
                           for name in ("containers", "focused")]
                targets = [dict(kind="element", semantic_id=name, label=name, state="unchanged",
                                selection_id=name, source_side="proposed",
                                drill_choices=choices if name == "system" else []) for name in ids[key]]
                view.update(proposed=dict(targets=targets), combined_empty=False,
                            combined=dict(svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"/>',
                                          targets=targets))
            if key == code["key"]:
                target = dict(kind="element", semantic_id="worker", source_path="worker.py",
                              source_symbol="run", label="Worker", state="removed" if removed else "changed")
                before = dict(target, source_url="/api/architecture/resources/base/old")
                after = dict(target, source_url="/api/architecture/resources/head/new")
                if removed:
                    after = None
                view.update(current=dict(targets=[before]), proposed=dict(targets=[after]) if after else None,
                            combined=dict(svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"/>',
                                          targets=[dict(after or before, before=before, after=after,
                                                        selection_id="worker", source_side="current" if removed else "proposed")]),
                            combined_empty=False)
            route.fulfill(json=dict(inventory, view_key=key, level=request["level"], views=[view]))
        else:
            route.fulfill(status=503)

    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(str(exc))
        page = browser.new_page()
        page.set_default_timeout(4000)
        page.context.route("**/api/**", handle)
        page.goto(war_room_server + "/plan/feat_001")
        page.locator('[data-review-tab="c4"]').click()
        page.locator(".semantic-c4-targets summary").click()
        buttons = page.locator(".semantic-c4-target-button")
        playwright.expect(buttons.first).to_contain_text("contains changes")
        playwright.expect(buttons.last).not_to_contain_text("contains changes")
        playwright.expect(page.locator(".paired-c4-view-select option").filter(has_text="changes below")).to_have_count(4)
        buttons.first.press("Enter")
        with page.expect_request("**/plan-preview") as drill:
            page.locator(".c4-explore-selection").press("Enter")
        assert drill.value.post_data_json["view_key"] == "containers"
        assert [r.get("view_key") for r in reads] == [None, "context", "containers"]
        page.goto(war_room_server + "/plan/feat_001")
        page.locator('[data-review-tab="c4"]').click()
        page.locator(".paired-c4-view-select").select_option(index=4)
        page.locator(".semantic-c4-targets summary").wait_for()
        reads.clear()
        page.reload()
        page.locator(".semantic-c4-targets summary").click()
        assert [r.get("view_key") for r in reads] == [None, "implementation"]
        assert all(r["snapshot_ids"] == pins for r in reads)
        page.locator(".semantic-c4-target-button").press("Enter")
        revisions = ["base"] if removed else ["base", "head"]
        playwright.expect(page.locator(".c4-change-detail a")).to_have_count(len(revisions))
        for index, revision in enumerate(revisions):
            with page.expect_popup() as popup:
                page.locator(".c4-change-detail a").nth(index).click()
            playwright.expect(popup.value.locator("body")).to_have_text(revision)
            popup.value.close()
        page.screenshot(path=tmp_path / "code.png", full_page=True)
        with page.expect_request("**/plan-preview") as up:
            page.locator(".paired-c4-up").click()
        assert up.value.post_data_json["view_key"] == parent["key"]
        split = True
        page.clock.install()
        page.goto(war_room_server + "/plan/feat_001")
        page.locator('[data-review-tab="c4"]').click()
        page.get_by_text("Showing the published review.", exact=False).wait_for()
        page.get_by_text("Published evidence 1").first.wait_for()
        page.clock.fast_forward(16000)
        page.get_by_text("Published evidence 2").first.wait_for()
        page.get_by_role("heading", name="Published architecture review").wait_for()
        page.get_by_text("Draft comparison is unavailable", exact=False).wait_for()
        browser.close()


@pytest.mark.parametrize("late_status", [200, 503])
def test_registered_design_race_with_comment(tmp_path, late_status):
    from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry
    from tests.war_room.test_plan_comparison import commit, git

    pw = pytest.importorskip("playwright.sync_api")
    root = make_repo(tmp_path)
    work = "epic_001"
    add_doc(root, id=work, title="Pinned review", tier="epic", status="active")
    for name in ("A", "B"):
        (root / name).mkdir()
        (root / name / "DESIGN.md").write_text("# Original " + name)
    base = commit(root, "base")
    save_registry(root, [IntegrationWorktree(
        "epic", work, git(root, "branch", "--show-current"), root, base
    )])
    for name in ("A", "B"):
        (root / name / "DESIGN.md").write_text("# Proposed " + name)
    tip = commit(root, "proposal")
    sha = read_doc(work, root=root).sha
    with serve(root=root, port=0) as server, pw.sync_playwright() as runtime:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = runtime.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(5000)
            expect = pw.expect
            page.goto(f"http://127.0.0.1:{server.server_port}/plan/{work}#plan-comments")
            expect(page.locator("#plan-comments")).to_be_in_viewport()
            expect(page.locator("#plan-comment-status")).to_have_text("")
            with page.expect_response("**/design-inventory?*") as inventory:
                page.locator('[data-review-tab="design"]').click()
            pair = inventory.value.json()
            assert pair["proposed_revision"] == tip
            a = page.locator('[data-design-path="A/DESIGN.md"]')
            b = page.locator('[data-design-path="B/DESIGN.md"]')
            held = []

            def delay(route):
                response = route.fetch()
                assert response.json()["proposed"] == "# Proposed A"
                held.append((route, response))
                page.evaluate("window.firstDesignHeld = true")

            if late_status == 503:
                page.route("**/design-comparison?*", lambda route: route.fulfill(status=503), times=1)
                a.click()
                a = page.get_by_text("Retry comparison")
            page.route("**/design-comparison?*", delay, times=1)
            a.click()
            expect(page.locator(".review-design-changes")).to_contain_text("Loading comparison")
            # The loading label precedes the server reply. Wait until A is
            # actually captured before changing selection can abort its fetch.
            page.wait_for_function("window.firstDesignHeld === true")
            with page.expect_response("**/design-comparison?*") as selection:
                b.click()
            result = selection.value.json()
            assert result["comparison_id"] == pair["comparison_id"]
            assert result["added_lines"] == result["removed_lines"] == [1]

            def pinned():
                expect(b).to_have_attribute("aria-pressed", "true")
                for side in ("removed", "added"):
                    expect(page.locator(".review-change-" + side)).to_have_attribute("data-src-line", "1")
                expect(page.locator(".review-change-removed")).to_have_text("Original B")
                expect(page.locator(".review-change-added")).to_have_text("Proposed B")
                expect(page.locator(".review-design-panel")).to_contain_text(tip)
                expect(page.get_by_text("Retry comparison")).to_have_count(0)

            pinned()
            (root / "B/DESIGN.md").write_text("# Advanced B")
            advanced = commit(root, "advance designs only")
            assert read_doc(work, root=root).sha == sha
            (route, response), = held
            route.fulfill(response=response, status=late_status)
            pinned()
            page.locator('[data-review-tab="work"]').click()
            expect(page.locator("#plan-body")).to_be_visible()
            page.locator("#plan-comment-body").fill("Check displayed scope")
            with page.expect_request(lambda req: req.method == "POST" and req.url.endswith("/api/comment")) as post:
                page.locator("#plan-comment-send").click()
            payload = post.value.post_data_json
            assert payload["doc_id"] == work and payload["doc_sha"] == sha
            assert payload["section"] == "general" and payload["anchor"] is None
            page.locator('[data-review-tab="design"]').click()
            pinned()
            with page.expect_response("**/design-inventory?*") as fresh:
                page.get_by_text("Refresh designs").click()
            assert fresh.value.json()["proposed_revision"] == advanced
            b.click()
            expect(page.locator(".review-change-added")).to_have_text("Advanced B")
            browser.close()
        finally:
            server.shutdown()
            thread.join()
