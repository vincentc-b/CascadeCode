"""Server-rendered War Room home page (task_011)."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import threading
import urllib.parse
import urllib.request
from http import HTTPStatus
from pathlib import Path

import pytest

from cascade.board.store import list_board, move_doc
from cascade.war_room.serialize import board_view_from_index
from cascade.war_room.server import serve
from tests.support import add_doc, make_repo


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get_html(url: str) -> tuple[int, str, dict[str, str]]:
    with urllib.request.urlopen(url) as resp:
        raw = resp.read().decode()
        return resp.status, raw, dict(resp.headers)


@pytest.fixture
def ui_server(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="epic_002", title="Second epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_002")
    add_doc(root, id="task_001", title="Work item", tier="task", parent="feat_001", status="active")
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        yield base, root
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_get_home_is_server_rendered_html(ui_server):
    base, _root = ui_server
    for path in ("/", "/war-room"):
        status, html, headers = _get_html(f"{base}{path}")
        assert status == HTTPStatus.OK
        content_type = headers.get("Content-type", headers.get("Content-Type", ""))
        assert "text/html" in content_type
        assert 'id="war-room-board"' in html
        assert 'id="epic-war-room-chat"' in html
        assert 'id="recovery-current-summary"' in html
        assert 'id="toast-stream"' in html
        assert 'id="supervisor-status-banner"' in html
        assert "Loading board…" in html
        assert "Branch pattern: task/" in html
        assert 'id="branch-label-example">task_001<' in html
        assert "Timed out after 10s" in html
        assert "load-deadline-banner" in html
        # The shared page must load both audit and architecture dependencies
        # before starting the board; each script must execute only once.
        scripts = (
            "/static/audit_status_ui.js",
            "/static/vendor/marked.min.js",
            "/static/plan_viewer.js",
            "/static/architecture_tab.js",
            "/static/war_room.js",
        )
        for script in scripts:
            assert html.count('src="' + script) == 1
        assert [html.index(script) for script in scripts] == sorted(
            html.index(script) for script in scripts
        )


def test_default_epic_from_active_column(ui_server):
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'data-default-epic-graph-id="epic_002"' in html


def test_board_loads_task_details_and_optional_reviews_on_demand(ui_server):
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root = ui_server
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page()
            reads = []
            page.on("request", lambda request: reads.append(request.url))
            page.route("**/api/open-reviews", lambda route: route.fulfill(json={"reviews": []}))
            page.goto(base)
            feature = page.locator('.board-row[data-id="feat_001"]')
            playwright.expect(feature).to_be_visible(timeout=15000)
            assert not any("/api/open-reviews" in url or "/api/boss_view" in url or "/api/providers" in url for url in reads)
            assert any("view=focused" in url for url in reads)
            assert page.locator('.board-row[data-id="task_001"]').count() == 0
            feature.click(position={"x": 5, "y": 5})
            playwright.expect(page.locator('.board-row[data-id="task_001"]')).to_be_visible(timeout=15000)
            playwright.expect(page.locator("[data-task-cohort]")).to_contain_text(
                "No attempts are available for this Feature."
            )
            assert any("feature=feat_001" in url for url in reads)
            page.locator("#open-reviews-pane > summary").click()
            playwright.expect(page.locator("#open-reviews-status")).to_contain_text("0 open merge requests")
        finally:
            browser.close()


def test_features_lens_empty_marker_in_html(ui_server):
    """Features tier exposes stable epic-lens empty copy (task_054)."""
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert "data-board-features-lens-empty" in html
    assert "No epic is active or selected." in html


def test_completed_feature_awaiting_review_remains_in_active_lane(ui_server):
    base, root = ui_server
    move_doc("feat_001", "completed", root=root)
    state = root / ".cascade" / "reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/pull/4",
                    "number": "4",
                    "forge": "github",
                    "source_branch": "feat/feat_001",
                    "target_branch": "epic/epic_002",
                    "draft": False,
                    "closed": False,
                }
            }
        ),
        encoding="utf-8",
    )

    _status, raw, _headers = _get_html(f"{base}/api/board")
    board = json.loads(raw)

    active = {item["id"]: item for item in board["features"]["2_active"]}
    completed = {item["id"] for item in board["features"]["3_completed"]}
    review = active["feat_001"]["review"]
    assert {key: review[key] for key in ("state", "url", "number", "draft")} == {
        "state": "awaiting_review",
        "url": "https://github.example/pull/4",
        "number": "4",
        "draft": False,
    }
    assert review["implementation_complete"] is True
    assert review["delivery_status"] == "review_pending"
    assert review["repair"]["generation"] == 0
    assert "feat_001" not in completed


def test_completed_feature_with_merged_review_and_unverified_repair_is_merged(ui_server):
    base, root = ui_server
    move_doc("feat_001", "completed", root=root)
    state = root / ".cascade"
    state.mkdir(parents=True, exist_ok=True)
    url = "https://github.example/pull/4"
    (state / "reviews.json").write_text(json.dumps({"feat_001": {
        "url": url, "number": "4", "forge": "github",
        "source_branch": "feat/feat_001", "target_branch": "epic/epic_002",
        "closed": True, "current_generation": 0,
        "reconciliation_status": "accepted", "source_head": "a" * 40,
        "accepted_source_head": "b" * 40, "accepted_merge_sha": "c" * 40,
    }}), encoding="utf-8")
    (state / "executions.json").write_text(json.dumps({"actions": {"repair": {
        "kind": "feature_repair", "repair_route": "open_review",
        "feature_id": "feat_001", "action_id": "repair", "generation": 3,
        "phase": "delivery_pending",
    }}}), encoding="utf-8")

    status, raw, _headers = _get_html(f"{base}/api/board")
    assert status == HTTPStatus.OK
    board = json.loads(raw)["features"]
    merged = {item["id"]: item for item in board["3_completed"]}
    assert "feat_001" not in {item["id"] for item in board["2_active"]}
    item = merged["feat_001"]
    assert item["merged_attention"]
    assert item["status"] == "completed"
    review = item["review"]
    assert review["state"] == "awaiting_closeout"
    assert review["url"] == url
    assert review["delivery_status"] == "merge_verification_pending"
    assert review["closeout_blocker"]["code"] == "review_generation_changed"
    assert review["repair"]["verified"] is False
    assert review["next_prerequisite"] == "refresh_current_review_generation"


@pytest.mark.parametrize("accepted", [True, False])
def test_completed_feature_with_accepted_epic_merge_awaiting_closeout_is_merged(ui_server, accepted):
    base, root = ui_server
    move_doc("feat_001", "completed", root=root)
    state = root / ".cascade/reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    url = "https://github.example/pull/4"
    state.write_text(json.dumps({"feat_001": {
        "url": url, "number": "4", "forge": "github",
        "source_branch": "feat/feat_001", "target_branch": "epic/epic_002",
        "closed": False, "current_generation": 0,
        "observed_review_state": "merged",
        **({"forge_acceptance": {"url": url, "target_branch": "epic/epic_002",
                                 "generation": 0, "merge_sha": "c" * 40}} if accepted else {}),
        "closeout_blocker": {"code": "closeout_pending", "message": "Merged; lifecycle closeout pending"},
    }}), encoding="utf-8")
    status, raw, _headers = _get_html(f"{base}/api/board")
    assert status == HTTPStatus.OK
    board = json.loads(raw)["features"]
    merged = {item["id"]: item for item in board["3_completed"]}
    assert "feat_001" not in {item["id"] for item in board["2_active"]}
    assert merged["feat_001"]["merged_attention"]
    assert merged["feat_001"]["review"]["state"] == "awaiting_closeout"
    assert merged["feat_001"]["review"]["closeout_blocker"]["code"] == "closeout_pending"


def test_completed_feature_remains_active_while_team_turn_is_live(ui_server, monkeypatch):
    base, root = ui_server
    move_doc("feat_001", "completed", root=root)
    live = True
    monkeypatch.setattr(
        "cascade.workspace.kickoff.graph_turn_owner_is_live",
        lambda work_id: live and work_id == "feat_001",
    )
    _, raw, _ = _get_html(f"{base}/api/board")
    board = json.loads(raw)["features"]
    assert {row["id"]: row for row in board["2_active"]}["feat_001"]["team_turn_live"]
    assert "feat_001" not in {row["id"] for row in board["3_completed"]}

    live = False
    _, raw, _ = _get_html(f"{base}/api/board")
    board = json.loads(raw)["features"]
    assert not {row["id"]: row for row in board["3_completed"]}["feat_001"]["team_turn_live"]
    assert not {row["id"]: row for row in board["3_completed"]}["feat_001"]["merged_attention"]
    assert "feat_001" not in {row["id"] for row in board["2_active"]}


def test_completed_feature_merged_into_stack_predecessor_is_merged(ui_server):
    base, root = ui_server
    move_doc("feat_001", "completed", root=root)
    state = root / ".cascade/reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    url = "https://github.example/pull/4"
    state.write_text(json.dumps({"feat_001": {
        "url": url, "number": "4", "forge": "github",
        "source_branch": "feat/feat_001", "target_branch": "feat/feat_000",
        "closed": False, "current_generation": 0,
        "stacked_acceptance": {"url": url, "target_branch": "feat/feat_000",
                               "generation": 0, "merge_sha": "c" * 40},
    }}), encoding="utf-8")
    status, raw, _headers = _get_html(f"{base}/api/board")
    assert status == HTTPStatus.OK
    board = json.loads(raw)["features"]
    merged = {item["id"]: item for item in board["3_completed"]}
    assert merged["feat_001"]["review"]["state"] == "awaiting_integration"
    assert "feat_001" not in {item["id"] for item in board["2_active"]}


def test_tasks_lens_empty_marker_in_html(ui_server):
    """Tasks tier exposes stable feature-lens empty copy (task_055)."""
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert "data-board-tasks-lens-empty" in html
    assert "Select a feature" in html


def test_completed_column_collapse_controls_in_html(ui_server):
    """Completed columns expose stable collapse markers (task_053)."""
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert html.count("data-board-completed-collapse") == 3
    assert html.count("board-completed-collapse") >= 3
    for tier in ("epics", "features", "tasks"):
        assert f'data-board-tier="{tier}"' in html
    features_tier = html.split('data-tier="features"')[1].split('data-tier="tasks"')[0]
    assert '>Merged and closed</span>' in features_tier
    assert 'aria-expanded="false"' in features_tier
    epics_tier = html.split('data-tier="epics"')[1].split('data-tier="features"')[0]
    assert "data-board-completed-history" in epics_tier
    assert 'aria-expanded="false"' in epics_tier
    assert "Expand" in epics_tier
    assert "board-column-completed-collapsed" in epics_tier
    assert html.index("/static/board_focus.js") < html.index("/static/open_reviews_pane.js")
    assert html.index("/static/brief_defaults_ui.js") < html.index("/static/war_room.js")
    assert html.index("/static/open_reviews_pane.js") < html.index("/static/war_room.js")


def test_war_room_js_renders_completed_epics_history_link():
    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")
    assert "renderCompletedEpicsHistory" in source
    assert "completed_epics_history" in source
    assert "board-action-link-unavailable" in source
    assert "Repository history link unavailable." in source


def test_war_room_js_renders_toast_body():
    from pathlib import Path

    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")
    assert "toast.body" in source
    assert "toast.kind" in source
    assert "View plan" in source
    assert "/plan/" in source
    assert "Nothing in flight." in source
    assert "item.plan_approved" in source
    assert '"Approved"' in source
    assert 'approved.classList.add("approval-confirmed")' in source
    assert "EpicPlanReadinessUi" in source
    assert "appendPlanEntryStatusToRow" in source
    assert "approvePlanDisabledReason" in source
    assert '"Awaiting review"' in source
    assert 'item.review.state === "awaiting_integration"' in source
    assert 'item.review.state === "awaiting_closeout"' in source
    assert '"View merged review"' in source
    assert '"View closed review"' in source
    assert "EPIC_CLOSE_DEADLINE_MS = 60000" in source
    assert 'setCloseStatus("Closing " + epicId + "…", false)' in source
    assert '"Close outcome unconfirmed for "' in source


def test_feature_readiness_ui_cases():
    if shutil.which("node") is None:
        pytest.skip("node is required for browser-side UI contract tests")
    cases = Path(__file__).with_name("feature_readiness_ui_cases.mjs")
    result = subprocess.run(["node", str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_war_room_js_renders_canonical_recovery_incident_once_per_transition():
    source = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    ).read_text(encoding="utf-8")

    assert "appendRecoveryProgressSummary(" in source
    assert 'requested_queued: "Queued · not executing"' in source
    assert 'verification_pending: "Verification pending"' in source
    assert 'verified_complete: "Authoritatively verified"' in source
    assert 'appendRecoveryIncidentLine(block, "Prerequisite", entry.prerequisite)' in source
    assert 'appendRecoveryIncidentLine(block, "Next safe step", entry.next_step)' in source
    assert 'target.kind === "review" ? "Open recovery review" : "Open recovery action"' in source
    assert "RECOVERY_TOASTS_STORAGE_KEY" in source
    assert "recoveryIncidentTransitions[key] === incident.state" in source
    assert "if (!active[key]) delete recoveryIncidentTransitions[key]" in source


def test_recovery_incident_lifecycle_browser_cases():
    if shutil.which("node") is None:
        pytest.skip("node is required for browser-side UI contract tests")
    cases = Path(__file__).with_name("recovery_incident_lifecycle_cases.mjs")
    result = subprocess.run(["node", str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_recovery_progress_current_summary_browser_cases():
    if shutil.which("node") is None:
        pytest.skip("node is required for browser-side UI contract tests")
    cases = Path(__file__).with_name("recovery_progress_current_cases.mjs")
    result = subprocess.run(["node", str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_war_room_js_renders_and_submits_epic_return_control():
    source = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    ).read_text(encoding="utf-8")

    assert "appendEpicReturnFeedback(row, item.return_to_backlog)" in source
    assert 'actionButton("Return to backlog"' in source
    assert 'apiPost("/api/return_epic_to_backlog"' in source
    assert "epic_id: item.id" in source
    assert "request_id: returnRequestId()" in source
    assert "returnRefusalMessages(body.eligibility)" in source


def test_board_projects_safe_provider_recovery_for_active_work(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    add_doc(
        root,
        id="task_001",
        title="Task",
        tier="task",
        status="active",
        parent="feat_001",
    )
    (root / ".cascade").mkdir(exist_ok=True)
    (root / ".cascade" / "provider_blockers.json").write_text(
        json.dumps(
            {
                "version": 1,
                "blockers": {
                    "task_001": {
                        "work_id": "task_001",
                        "active": True,
                        "classification": "transient",
                        "reason_code": "provider_unavailable",
                        "message": "credential=do-not-expose",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "cascade.feature.recovery.recovery_status", lambda *_args, **_kwargs: None
    )

    task = board_view_from_index(list_board(root), root=root)["tasks"]["2_active"][0]
    recovery = task["provider_recovery"]

    assert recovery["reason"] == (
        "The selected provider is unavailable. Check provider setup or credentials, then retry."
    )
    assert "do-not-expose" not in repr(recovery)
    assert recovery["actions"]["change_provider"] == {"eligible": True}
    assert recovery["actions"]["retry"] == {"eligible": True}
    assert recovery["actions"]["provider_setup"] == {"eligible": True}
    assert recovery["actions"]["return_to_backlog"]["reason_code"] == "not_epic"


def test_war_room_js_renders_only_eligible_provider_recovery_controls():
    source = (
        Path(__file__).resolve().parents[2]
        / "cascade"
        / "war_room"
        / "static"
        / "war_room.js"
    ).read_text(encoding="utf-8")

    assert "appendProviderRecoveryFeedback(row, item.provider_recovery)" in source
    assert 'providerRecoveryAction(providerRecovery, "change_provider")' in source
    assert 'providerRecoveryAction(providerRecovery, "retry")' in source
    assert 'providerRecoveryAction(providerRecovery, "provider_setup")' in source
    assert 'providerRecoveryAction(providerRecovery, "continue_without_flex")' in source
    assert 'actionButton("Continue without Flex"' in source
    assert '"/api/provider-recovery/" + encodeURIComponent(item.id) + "/change"' in source
    assert '"/api/provider-recovery/" + encodeURIComponent(item.id) + "/retry"' in source
    assert '"/continue-without-flex"' in source
    assert "await refreshBoard();" in source


def test_war_room_js_explains_epic_close_comment_blockers():
    source = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    ).read_text(encoding="utf-8")

    assert 'body.reason === "open_human_comments"' in source
    assert 'body.plan_url || ("/plan/" + epicId + "#plan-comments")' in source


def test_epic_close_review_ui_browser_cases():
    if shutil.which("node") is None:
        pytest.skip("node is required for browser-side UI contract tests")
    case_file = Path(__file__).with_name("epic_close_review_ui_cases.mjs")
    subprocess.run(["node", str(case_file)], check=True)


def test_war_room_loads_durable_epic_close_review_ui():
    html = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "templates" / "war_room.html"
    ).read_text(encoding="utf-8")
    assert html.index("/static/epic_close_review_ui.js") < html.index("/static/war_room.js")

    source = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    ).read_text(encoding="utf-8")
    assert "item.implementation_review" in source
    assert 'actionButton("Close epic"' in source
    assert "await refreshBoard();" in source[source.index("async function confirmEpicComplete") :]


def test_epic_close_refusal_is_visible_on_board():
    if shutil.which("node") is None:
        pytest.skip("node is required for browser-side UI contract tests")
    root = Path(__file__).resolve().parents[2]
    html = (root / "cascade/war_room/templates/war_room.html").read_text(encoding="utf-8")
    assert html.index('id="war-room-board"') < html.index('id="epic-close-status"') < html.index('class="board-columns"')
    subprocess.run(["node", str(Path(__file__).with_name("epic_close_status_cases.mjs"))], check=True)


def test_supervisor_health_banner_polls_api_health():
    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")

    assert 'apiGet("/api/health", 10000)' in source
    assert "pollSupervisorHealth()" in source
    assert 'state !== "serving"' in source
    assert "trunk_lock_warning" in source
    assert "updateSupervisorBanner" in source
    assert 'upgrade.stage !== "admission_acknowledged"' in source
    assert "Starts remaining:" in source
    assert "transitionKnown && (transitionActive || evidenceUnavailable)" in source
    assert source.index('parts.push("Upgrade: "') < source.index(
        'parts.push("Upgrade evidence unavailable: "'
    )
    assert "deployment " in source
    assert "textContent = text" in source
    assert "supervisorHealthPollToken" in source
    assert "browser_observation_stale" in source
    assert "health_poll_failed" in source
    assert "tab_hidden" in source
    assert "awaiting_health_refresh" in source


def test_task_execution_controls_and_board_polling_are_load_safe():
    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")

    assert 'status.setAttribute("aria-label", "Execution status: " + execution.label)' in source
    assert 'label: "Running"' in source
    assert 'label: "Blocked"' in source
    assert 'execution.health || execution.phase' in source
    assert 'label: "No signal"' in source
    assert 'recovery.action === "retry"' in source
    assert '"/api/retry_task"' in source
    assert 'appendRecoveryFeedback(row, item.recovery)' in source
    assert "boardRefreshInFlight = Promise.all([" in source
    assert source.count('apiGet("/api/board') == 1
    assert "return refreshBoard({ refreshRelated: false, forceFresh: false })" in source
    assert "setInterval(pollBoard" not in source
    assert "scheduleBoardPoll(boardPollDelayMs)" in source
    assert "Math.min(BOARD_POLL_MAX_MS, boardPollDelayMs * 2)" in source
    assert 'document.addEventListener("visibilitychange", handleVisibilityChange)' in source
    bootstrap = source[source.index("async function bootstrapWarRoom()") :]
    assert bootstrap.index("Promise.allSettled([") < bootstrap.index(
        "scheduleBoardPoll(boardPollDelayMs)"
    )


def test_startup_does_not_duplicate_board_related_requests():
    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")

    bootstrap = source[source.index("async function bootstrapWarRoom()") :]
    assert bootstrap.count("await refreshBoard({ refreshRelated: false });") == 1
    assert "await Promise.allSettled" not in bootstrap
    assert bootstrap.count("refreshRelatedPanels(),") == 1
    assert "refreshFlightReport().catch" not in bootstrap
    assert "if (el.bossPane.open) refreshBossView();" in bootstrap
    assert "pollChatSidecar()," not in bootstrap
    assert "relatedRefreshInFlight" in source


def test_war_room_refresh_races():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("war_room_refresh_races.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_backlog_priority_browser_cases():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("backlog_priority_ui_cases.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_war_room_loads_backlog_priority_ui_before_board_script():
    html = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "templates" / "war_room.html"
    ).read_text(encoding="utf-8")
    assert html.index("/static/backlog_priority_ui.js") < html.index("/static/war_room.js")


def test_backlog_cancellation_row_behavior():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("brief_cancel_ui_cases.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_task_execution_status_styles_include_healthy_and_blocked_states():
    css_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.css"
    )
    source = css_path.read_text(encoding="utf-8")

    assert ".task-execution-status-running" in source
    assert ".task-execution-status-healthy" in source
    assert ".task-execution-status-blocked" in source
    assert ".task-execution-status-stuck" in source


def test_epic_chat_compose_markup_and_enter_to_send(ui_server):
    """Epic chat exposes compose ids; Enter sends, Shift+Enter newline (war_room.js)."""
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'id="chat-compose"' in html
    assert 'id="chat-body"' in html
    assert 'id="chat-send"' in html

    from pathlib import Path

    js_path = (
        Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static" / "war_room.js"
    )
    source = js_path.read_text(encoding="utf-8")
    assert "submitChatCompose" in source
    assert 'ev.key !== "Enter" || ev.shiftKey' in source
    assert "el.chatBody.value = \"\"" in source
    assert "const draft = body" in source


def test_war_room_html_loads_war_room_js(ui_server):
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert "/static/war_room.js" in html
    assert "/static/epic_plan_readiness_ui.js" in html
    assert "/static/dependency_review_ui.js" in html
    assert "/static/dependency_review.css" in html
    assert "/static/dependency_status_ui.js" in html
    assert 'id="dependency-current-summary"' in html
    assert "Historical transcript" in html


def test_epic_plan_readiness_ui_cases():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("epic_plan_readiness_ui_cases.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_dependency_status_ui_distinguishes_current_from_historical():
    """Current refreshes replace status without rewriting dated transcript history."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("dependency_status_ui_cases.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_epic_plan_readiness_integration():
    """Planning readiness UI: disabled reasons, ready transition, stale approval (task_015_002_002)."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("epic_plan_readiness_integration.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_feature_plan_approval_integration():
    """Feature plan approval preserves reviewed scope and canonical outcomes."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("feature_plan_approval_integration.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_plan_page_includes_epic_readiness_host(ui_server):
    base, _root = ui_server
    status, html, _headers = _get_html(f"{base}/plan/epic_001")
    assert status == HTTPStatus.OK
    assert 'id="epic-plan-readiness-host"' in html
    assert "/static/epic_plan_readiness_ui.js" in html
    assert 'id="dependency-review-host"' in html
    assert "/static/dependency_review_ui.js" in html


def test_plan_page_includes_comment_compose(ui_server):
    base, _root = ui_server
    status, html, _headers = _get_html(f"{base}/plan/epic_001")
    assert status == HTTPStatus.OK
    assert 'id="plan-comment-body"' in html
    assert 'id="plan-comment-compose"' in html
    assert "Comment on the whole plan" in html
    assert 'id="plan-comment-compose" class="plan-comment-compose" hidden' not in html


def test_providers_pane_markup_in_html(ui_server):
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'id="providers-pane"' in html
    assert 'id="providers-list"' in html
    assert "Providers" in html


def test_brief_and_sync_controls_in_html(ui_server):
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'id="btn-create-brief"' in html
    assert 'id="btn-pull-main"' in html
    assert "Refresh briefs" in html
    assert "app updates are handled separately" in html
    assert 'id="brief-form"' in html
    assert 'id="brief-role-selectors"' in html
    assert 'id="btn-brief-inventory-retry"' in html
    assert 'name="manager_model"' not in html
    assert "Create merge request" in html


def test_open_reviews_pane_markup_in_html(ui_server):
    """Open merge requests panel exposes stable ids (feat_005 / task_012)."""
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'id="open-reviews-pane"' in html
    assert 'id="open-reviews-list"' in html
    assert 'id="btn-refresh-open-reviews"' in html
    assert 'id="open-reviews-status"' in html
    assert "Open merge requests" in html


def test_health_audit_run_control_markup_in_html(ui_server):
    base, _root = ui_server
    _status, html, _headers = _get_html(f"{base}/")
    assert 'id="btn-run-health-audit"' in html
    assert 'id="audit-run-status"' in html
    assert "Run health audit now" in html


def test_open_reviews_js_queries_authoritative_api_only():
    static = Path(__file__).resolve().parents[2] / "cascade" / "war_room" / "static"
    pane_source = (static / "open_reviews_pane.js").read_text(encoding="utf-8")
    war_room_source = (static / "war_room.js").read_text(encoding="utf-8")
    assert 'apiGet("/api/open-reviews")' in pane_source
    assert "function refreshOpenReviews" in pane_source
    assert "function renderOpenReviews" in pane_source
    assert 'actionLink("Open review", review.url)' in pane_source
    assert "localStorage" not in pane_source
    assert "OpenReviewsPane" in war_room_source
    assert "createOpenReviewsPane" in war_room_source


def test_open_review_repair_journey_in_real_browser(ui_server):
    """The explicit action preserves typed stages while every refresh stays GET-only."""
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root = ui_server
    identity = {
        "review_url": "https://github.example/pull/4",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_002",
        "observed_source_head": "a" * 40,
        "observed_target_head": "b" * 40,
        "observed_review_generation": 4,
    }

    def review(health, delivery, prerequisite, repair=None):
        return {
            "id": "feat_001",
            "url": identity["review_url"],
            "state": "awaiting_review",
            "context": {
                "feature_id": "feat_001",
                "epic_id": "epic_002",
                "feature_title": "Feature one",
                "epic_title": "Epic two",
            },
            "accountable_feature_id": "feat_001",
            "implementation_complete": True,
            "implementation_status": "completed",
            "delivery_status": delivery,
            "evidence": {
                "health_state": health,
                "freshness": "current",
                "ci": {"policy_status": "available"},
                "feedback": {"approval_state": "waiting"},
            },
            "repair": repair or {"generation": 0},
            "repair_identity": identity,
            "next_prerequisite": prerequisite,
        }

    reads = [
        review("pending", "review_pending", "await_current_review_acceptance"),
        review("failed", "review_pending", "request_review_repair"),
    ]
    held_execution = []
    posts = []
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page()

            def next_held_review():
                # The action result renders before its follow-up GET is dispatched.
                # Let Playwright service the route callback before inspecting it.
                for _ in range(200):
                    if held_execution:
                        assert len(held_execution) == 1
                        return held_execution.pop()
                    page.wait_for_timeout(25)
                pytest.fail("Expected the next open-review refresh")

            def read_reviews(route):
                if reads:
                    route.fulfill(json={"reviews": [reads.pop(0)]})
                else:
                    held_execution.append(route)

            def post_repair(route):
                posts.append(route)

            page.route("**/api/open-reviews", read_reviews)
            page.route("**/api/open-reviews/repair", post_repair)
            page.goto(base)
            page.locator("#open-reviews-pane > summary").click()
            card = page.locator('.open-review-card[data-review-id="feat_001"]')
            playwright.expect(card).to_contain_text("CI: pending", timeout=15000)
            playwright.expect(card).to_contain_text("Route: feat/feat_001 → epic/epic_002")
            playwright.expect(card).to_contain_text("Source: " + "a" * 40)
            playwright.expect(card).to_contain_text("Verification: not verified")

            page.get_by_role("button", name="Refresh", exact=True).click()
            playwright.expect(card).to_contain_text("CI: failed")
            card.get_by_label("Stable repair request ID for feat_001").fill("review-fix:comment-7")
            card.get_by_label("Repair reason for feat_001").fill("Fix the failing check")
            card.get_by_role("button", name="Request repair").click()
            playwright.expect(card).to_contain_text("Submitting authenticated repair request")
            assert len(posts) == 1
            assert posts[0].request.method == "POST"
            posts[0].fulfill(json={
                "ok": True,
                "admitted": True,
                "acknowledged": True,
                "executing": False,
                "verified": False,
                "next_prerequisite": "feature_queue_checkpoint",
            })
            playwright.expect(card).to_contain_text("Admitted · Next: feature_queue_checkpoint")
            next_held_review().fulfill(json={"reviews": [review(
                "failed", "repair_in_progress", "await_repair_execution",
                {"generation": 1, "admitted": True, "executing": True},
            )]})
            playwright.expect(card).to_contain_text("Delivery: repair_in_progress")
            page.get_by_role("button", name="Refresh", exact=True).click()
            published = review(
                "green", "review_pending", "await_human_approval",
                {"generation": 1, "action_id": "repair:1", "phase": "integration_pending"},
            )
            published["recovery"] = {"operation": "independent_review_repair_postcheck_pending"}
            decision = {"action_id": "repair:1", "owner_id": "feat_001", "request_id": "choice",
                        "current": True, "saved": False, "queued": False}
            next_held_review().fulfill(json={"reviews": [published], "team_checks": [
                {"id": "feat_001", "operator_requests": [decision]},
            ]})
            playwright.expect(card).to_contain_text("Next: Independently verify the published repair")
            playwright.expect(card).to_contain_text("Implementation: complete")
            response = card.get_by_role("link", name="Review and respond")
            playwright.expect(response).to_have_attribute("href", "/plan/feat_001?action_id=repair%3A1&request_id=choice#operator-decision")
            page.get_by_role("button", name="Refresh", exact=True).click()
            next_held_review().fulfill(json={"reviews": [review(
                "green", "review_pending", "await_human_approval",
                {"generation": 1, "admitted": True, "waiting": True},
            )]})
            playwright.expect(card).to_contain_text("Next: await_human_approval")
            playwright.expect(response).to_have_count(0)
            page.get_by_role("button", name="Refresh", exact=True).click()
            next_held_review().fulfill(json={"reviews": [review(
                "green", "verified_integrated", "retirement_eligible",
                {"generation": 1, "verified": True},
            )]})
            playwright.expect(card).to_contain_text("verified_integrated")
            assert all(request.request.method == "POST" for request in posts)
        finally:
            browser.close()


def test_epic_lifecycle_buttons_reconcile_in_real_browser(ui_server):
    """Exercise actual board DOM with delayed writes and intervening poll responses."""
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root = ui_server
    with urllib.request.urlopen(base + "/api/board") as response:
        board = json.load(response)

    epic = next(row for row in board["epics"]["1_backlog"] if row["id"] == "epic_001")
    writes = []
    reads = []
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page()

            def read_board(route):
                reads.append(route.request.url)
                route.fulfill(json=board)

            def hold_write(route):
                writes.append(route)

            def wait_for_poll():
                previous = len(reads)
                for _ in range(60):
                    page.wait_for_timeout(200)
                    if len(reads) > previous:
                        # Allow the delivered response to reach the render callback.
                        page.wait_for_timeout(100)
                        return
                pytest.fail("no board poll completed")

            page.route("**/api/board?*", read_board)
            page.route("**/api/activate_epic", hold_write)
            page.route("**/api/approve_epic_plan", hold_write)
            page.goto(base)
            row = page.locator('.board-row[data-id="epic_001"]')
            activate = row.get_by_role("button", name="Activate team", exact=True)
            playwright.expect(activate).to_be_enabled(timeout=15000)

            # Activation now opens the capability review instead of issuing a
            # lifecycle write before explicit confirmation.
            activate.hover()
            page.mouse.down()
            wait_for_poll()
            page.mouse.up()
            dialog = page.get_by_role("dialog", name="Confirm Epic activation models")
            playwright.expect(dialog).to_be_visible()
            assert len(writes) == 0
            dialog.get_by_role("button", name="Cancel").click()
            board["epics"]["1_backlog"].remove(epic)
            epic.update(status="active", plan_readiness={"status": "ready_for_review", "can_approve_plan": True})
            board["epics"]["2_active"].append(epic)
            active_row = page.locator('[data-tier="epics"] [data-column="2_active"] .board-row[data-id="epic_001"]')
            approve = active_row.get_by_role("button", name="Approve plan", exact=True)
            playwright.expect(approve).to_be_enabled(timeout=15000)
            approve.click()
            playwright.expect(active_row.get_by_role("button", name="Approving…")).to_be_disabled()
            assert len(writes) == 1
            wait_for_poll()
            playwright.expect(active_row.get_by_role("button", name="Approving…")).to_be_disabled()
            assert len(writes) == 1
            writes[0].fulfill(json={"ok": True})
            playwright.expect(active_row.get_by_role("button", name="Approved — refreshing…")).to_be_disabled()
            epic["plan_approved"] = True
            playwright.expect(active_row.get_by_role("button", name="Approved", exact=True)).to_be_disabled(timeout=15000)
            assert len(writes) == 1
        finally:
            browser.close()


def test_periodic_review_recheck_in_real_browser(ui_server):
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root = ui_server
    token = "b" * 64
    review = {
        "id": "epic_001", "accountable_feature_id": None,
        "context": {"epic_id": "epic_001"}, "state": "awaiting_review",
        "periodic_check": {
            "check_id": "open_review.delivery", "work_id": "epic_001",
            "owner_id": "epic_001", "owner_tier": "epic", "outcome": "actionable_failure",
            "reason": "failed", "cadence_seconds": 37, "recheck_token": token,
            "checks": [{"name": "<img src=x onerror=alert(1)>", "status": "failure",
                        "generation": 7, "details_url": "javascript:alert(1)"}],
        },
    }
    posts = []
    reads = []
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page()

            def get(route):
                reads.append(route.request.method)
                route.fulfill(json={"reviews": [review]})

            page.route("**/api/open-reviews", get)
            page.route("**/api/open-reviews/recheck", lambda route: posts.append(route))
            page.goto(base)
            page.locator("#open-reviews-pane > summary").click()
            card = page.locator('.open-review-card[data-review-id="epic_001"]')
            playwright.expect(card).to_contain_text("actionable_failure", timeout=15000)
            playwright.expect(card).to_contain_text("<img src=x onerror=alert(1)>")
            assert card.locator("img").count() == 0
            assert card.get_by_text("Run evidence").count() == 0
            page.get_by_role("button", name="Refresh", exact=True).click()
            assert not posts
            card.get_by_role("button", name="Recheck now").click()
            playwright.expect(card.get_by_role("button", name="Rechecking…")).to_be_disabled()
            assert len(posts) == 1
            assert posts[0].request.post_data_json == {"work_id": "epic_001", "recheck_token": token}
            review["periodic_check"].update(outcome="passive_wait", reason="approval_pending",
                                            restoration={"state": "restored"})
            posts[0].fulfill(json={"outcome": "waiting", "reason": "approval_pending"})
            playwright.expect(card).to_contain_text("Independent check restoration: restored")
            playwright.expect(card).to_contain_text("Not delivery acceptance")
            playwright.expect(card).to_contain_text("Recheck: waiting")
            assert len(posts) == 1 and all(method == "GET" for method in reads)
        finally:
            browser.close()


def test_team_obligation_and_operator_sync_in_real_browser(ui_server):
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root = ui_server
    row = {
        "id": "epic_001",
        "periodic_check": {
            "check_id": "team-delivery:epic_001", "scope": "owned_delivery",
            "owner_tier": "epic", "owner_id": "epic_001", "outcome": "passive_wait",
            "classification": "operator_prerequisite", "reason": "operator_trunk_reconciliation_required",
            "recheck_token": "team:" + "c" * 64, "restoration": {"state": "pending"},
        },
        "post_merge_delivery": {
            "accepted_merge": {"state": "accepted", "merge_sha": "a" * 40},
            "trunk_sync": {"state": "failed", "local_sha": "b" * 40, "remote_sha": "a" * 40,
                           "inspection": {"state": "blocked", "ownership": "unknown", "owner": "operator",
                                          "current_branch": "main", "ancestry": "diverged", "ahead": 1, "behind": 1,
                                          "paths": [["??", "<img src=x>"]], "omitted_paths": 4,
                                          "prerequisite": "Preserve both heads and reconcile through a reviewed branch"}},
        },
    }
    posts = []
    with playwright.sync_playwright() as runtime:
        browser = runtime.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.route("**/api/open-reviews", lambda r: r.fulfill(json={"reviews": [], "team_checks": [row]}))
            page.route("**/api/open-reviews/recheck", lambda r: posts.append(r))
            page.goto(base)
            page.locator("#open-reviews-pane > summary").click()
            card = page.locator('[data-team-check-id="epic_001"]')
            playwright.expect(card).to_contain_text("Remote acceptance: accepted")
            playwright.expect(card).to_contain_text("Operator-local synchronization: failed")
            playwright.expect(card).to_contain_text("4 paths omitted")
            playwright.expect(card).to_contain_text("<img src=x>")
            assert card.locator("img").count() == 0
            assert card.get_by_role("button", name="Request repair").count() == 0
            page.get_by_role("button", name="Refresh", exact=True).click()
            assert not posts
            card.get_by_role("button", name="Recheck now").click()
            playwright.expect(card.get_by_role("button", name="Rechecking…")).to_be_disabled()
            assert posts[0].request.post_data_json == {"work_id": "epic_001", "recheck_token": "team:" + "c" * 64}
            row["periodic_check"].update(outcome="healthy", classification="healthy", restoration={"state": "restored"})
            posts[0].fulfill(json={"outcome": "healthy"})
            playwright.expect(card).to_contain_text("Independent check restoration: restored")
            playwright.expect(card).to_contain_text("Not delivery acceptance")
            assert len(posts) == 1
        finally:
            browser.close()


def test_live_task_progress_in_real_browser(ui_server):
    """A local lifecycle write updates the selected task without a page reload."""
    playwright = pytest.importorskip("playwright.sync_api")
    from cascade.task.execution import mark_running, validation_activity, mark_awaiting_merge, mark_terminal

    from datetime import datetime, timedelta, timezone
    from cascade.task.execution import mark_queued

    base, root = ui_server
    started = datetime.now(timezone.utc) - timedelta(minutes=5)
    for task_id, seconds in (("task_002", 10), ("task_003", 30), ("task_004", None)):
        add_doc(root, id=task_id, title="Delivered", tier="task", parent="feat_001", status="completed")
        if seconds:
            mark_queued(task_id, root=root, now=started)
            mark_terminal(task_id, "succeeded", root=root, now=started + timedelta(seconds=seconds))
    mark_queued("task_001", root=root, now=started)
    mark_terminal("task_001", "failed", root=root, now=started + timedelta(seconds=15))
    mark_queued("task_001", root=root, now=started + timedelta(seconds=20))
    mark_terminal("task_001", "failed", root=root, now=started + timedelta(seconds=35))
    mark_queued("task_001", root=root, now=started + timedelta(seconds=40))
    mark_running("task_001", root=root)

    execution_path = root / ".cascade/executions.json"
    execution_state = json.loads(execution_path.read_text(encoding="utf-8"))
    records = execution_state["executions"]
    for task_id in ("task_002", "task_003"):
        record = records[task_id]
        record.update(
            comparable=True,
            comparison_fingerprint="matched-short-clean",
            comparison_fingerprint_source="matched_scenario_v1",
        )
        record["stage_observations"] = [{
            "stage": "validation",
            "source": "test.fixture",
            "quality": "measured" if task_id == "task_002" else "estimated",
            "overlap_group": "task_elapsed",
            "elapsed_seconds": 6 if task_id == "task_002" else 18,
            "reason": "checks_complete",
            "owner": "swe",
            "next_action": "merge",
            "attempt": record["attempt"],
            "attempt_id": record["attempt_id"],
        }]
    current = records["task_001"]
    current["stage_observations"] = [{
        "stage": "provider_wait",
        "source": "test.fixture",
        "quality": "unknown",
        "overlap_group": "task_elapsed",
        "elapsed_seconds": None,
        "reason": "provider_endpoint_missing",
        "owner": "swe",
        "next_action": "inspect_provider",
        "attempt": current["attempt"],
        "attempt_id": current["attempt_id"],
    }]
    for prior in current["attempt_history"]:
        prior["stage_observations"] = [{
            "stage": "validation",
            "source": "test.fixture",
            "quality": "measured",
            "overlap_group": "task_elapsed",
            "elapsed_seconds": 8,
            "reason": "checks_failed",
            "owner": "swe",
            "next_action": "repair_failure",
            "attempt": prior["attempt"],
            "attempt_id": prior["attempt_id"],
        }]
    execution_path.write_text(json.dumps(execution_state), encoding="utf-8")
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            reads = []
            held_detail = []
            detail_attempts = []
            page.on("request", lambda req: reads.append(req.url))
            page.route("**/api/health", lambda route: route.fulfill(json={
                "state": "serving", "automation": {"ready": True, "degraded_reasons": []},
                "admission": {"work_admitted": True, "host_observed": True,
                              "deployment_verified": False, "transport_ready": True},
                "operator_upgrade": {"state": "unavailable", "stage": "unavailable",
                                     "reason": "no_transition", "safe_next_step": "prepare_candidate"},
            }))
            def attempt_detail(route):
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(route.request.url).query)
                attempt = query.get("attempt", [""])[0]
                detail_attempts.append(attempt)
                if attempt == "2":
                    route.fulfill(json={
                        "state": "stale", "reason": "attempt_identity_mismatch",
                    })
                elif attempt == "1":
                    route.fulfill(status=503, json={"error": "evidence offline"})
                elif attempt == "3":
                    held_detail.append(route)
                else:
                    route.continue_()

            page.route("**/api/task-attempt-evidence?*", attempt_detail)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base)
            playwright.expect(page.locator("#supervisor-detail")).to_contain_text("accepting work")
            playwright.expect(page.locator("#supervisor-status-banner")).to_be_hidden()
            page.get_by_role("button", name="Show features for epic_002").click(timeout=15000)
            page.get_by_role("button", name="Show tasks for feat_001").click(timeout=15000)
            task = page.locator('.board-row[data-id="task_001"]')
            playwright.expect(task).to_contain_text("Running", timeout=15000)
            cohort = page.locator("[data-task-cohort]")
            playwright.expect(cohort).to_be_visible()
            playwright.expect(cohort).to_contain_text("Selected Feature feat_001")
            playwright.expect(cohort).to_contain_text("Included 2")
            playwright.expect(cohort).to_contain_text("Incomplete 3")
            playwright.expect(cohort).to_contain_text("Median 20s")
            playwright.expect(cohort).to_contain_text("Nearest-rank p95 30s")
            playwright.expect(cohort).to_contain_text("Validation · Median 12s")
            playwright.expect(cohort).to_contain_text("Estimated, Measured")
            playwright.expect(cohort).to_contain_text("do not add")
            with validation_activity("task_001", root=root):
                playwright.expect(task).to_contain_text("Validating", timeout=6000)
                playwright.expect(task).to_contain_text("repository checks")
                playwright.expect(task).to_contain_text("Heartbeat")

            timing = task.locator(".task-timing")
            timing.locator("summary").focus()
            page.keyboard.press("Enter")
            playwright.expect(timing).to_contain_text("Check setup")
            playwright.expect(timing).to_contain_text("Attempt 3 · Running")
            playwright.expect(timing).to_contain_text("Attempt 2 · Failed")
            playwright.expect(timing).to_contain_text("Attempt 1 · Failed")
            playwright.expect(timing).to_contain_text("Unknown")
            playwright.expect(timing).to_contain_text("Stage spans may overlap and are not added together")

            evidence_button = timing.get_by_role("button", name="Inspect reason, owner and next action").first
            evidence_button.focus()
            page.keyboard.press("Enter")
            evidence = timing.locator(".task-attempt-evidence").first
            playwright.expect(evidence).to_contain_text("Loading evidence…")
            playwright.expect(evidence_button).to_be_focused()
            playwright.expect(evidence_button).to_have_attribute("aria-busy", "true")
            assert len(held_detail) == 1

            mark_awaiting_merge("task_001", root=root)
            playwright.expect(task).to_contain_text("Awaiting merge", timeout=6000)
            playwright.expect(timing.locator(".task-attempt").first).to_be_visible()
            playwright.expect(evidence).to_contain_text("Loading evidence…")
            playwright.expect(evidence_button).to_be_focused()
            playwright.expect(evidence_button).to_have_attribute("aria-busy", "true")
            assert detail_attempts.count("3") == 1

            held_detail.pop().fulfill(json={
                "state": "available",
                "evidence": {
                    "dispatch_observations": [],
                    "stage_observations": current["stage_observations"],
                },
            })
            playwright.expect(evidence).to_contain_text("Reason: Provider Endpoint Missing")
            playwright.expect(evidence).to_contain_text("Owner: SWE")
            playwright.expect(evidence).to_contain_text("Next action: Inspect Provider")
            assert evidence_button.get_attribute("aria-expanded") == "true"
            playwright.expect(evidence_button).to_have_attribute("aria-busy", "false")
            assert detail_attempts.count("3") == 1

            stale_button = timing.get_by_role("button", name="Inspect reason, owner and next action").nth(1)
            stale_button.click()
            playwright.expect(timing.locator(".task-attempt-evidence").nth(1)).to_contain_text(
                "Stale evidence · Attempt Identity Mismatch"
            )
            error_button = timing.get_by_role("button", name="Inspect reason, owner and next action").nth(2)
            error_button.click()
            playwright.expect(timing.locator(".task-attempt-evidence").nth(2)).to_contain_text(
                "Error evidence · Evidence Offline"
            )

            playwright.expect(timing.locator(".task-attempt-evidence").first).to_contain_text("Inspect Provider")
            from cascade.board.store import read_doc, write_doc

            doc = read_doc("task_001", root=root)
            doc.meta.status = "blocked"
            write_doc(doc, root=root)
            mark_terminal("task_001", "failed", root=root,
                          error="accepted_selection_invalid:swe: inventory fingerprint drift")
            playwright.expect(task).to_contain_text("available models changed", timeout=6000)
            playwright.expect(task.get_by_text("Draft request to Feature team")).to_be_visible()
            page.set_viewport_size({"width": 768, "height": 900})
            assert task.evaluate("(node) => node.scrollWidth <= node.clientWidth + 1")
            page.set_viewport_size({"width": 390, "height": 844})
            assert task.evaluate("(node) => node.scrollWidth <= node.clientWidth + 1")
            assert cohort.evaluate("(node) => node.scrollWidth <= node.clientWidth + 1")
            playwright.expect(page.locator("body")).not_to_contain_text("[object Object]")
            assert any(url.endswith("/api/board-events") for url in reads)
            assert not any(url.endswith("/api/local-changes") for url in reads)
            assert not errors
        finally:
            browser.close()
