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
from tests.support import add_doc, make_repo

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


def test_get_plan_task_tier_hides_comment_panel(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="task_001", title="Sample task", tier="task", parent="epic_001")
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
        _status, plan_js, _headers = _get_html(f"{base}/static/plan_viewer.js")
        assert "initPlanComments(workId, meta.tier," in plan_js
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
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Active epic", tier="epic", status="active")
    add_doc(root, id="epic_002", title="Backlog epic", tier="epic")
    entry, _scope = _prepare(root)

    with _server(root) as base, playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page(
                viewport={"width": width, "height": 900}, color_scheme=theme
            )
            with page.expect_response(base + "/api/doc/epic_001") as response:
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
            with page.expect_response(base + "/api/doc/epic_002") as absent:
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
    original = WarRoomRequestHandler._handle_doc_with_snapshot

    def slow_read(handler, work_id, board):
        time.sleep(10.25)
        original(handler, work_id, board)

    monkeypatch.setattr(WarRoomRequestHandler, "_handle_doc_with_snapshot", slow_read)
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
