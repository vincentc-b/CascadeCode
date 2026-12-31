"""War Room loopback HTTP read API."""

from __future__ import annotations

import http.client
import json
import re
import socket
import threading
import time
import urllib.error
import urllib.request
from http import HTTPStatus

import pytest

from cascade.war_room.server import (
    WarRoomHTTPServer,
    WarRoomRequestHandler,
    assert_loopback_host,
    serve,
)
from tests.support import add_doc, make_repo


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get(url: str) -> tuple[int, dict | str, dict[str, str]]:
    with urllib.request.urlopen(url) as resp:
        raw = resp.read()
        headers = dict(resp.headers)
        if resp.headers.get_content_type() == "application/json":
            return resp.status, json.loads(raw.decode()), headers
        return resp.status, raw.decode(), headers


def _get_expect_error(url: str) -> tuple[int, dict]:
    try:
        _get(url)
    except urllib.error.HTTPError as exc:
        body = json.loads(exc.read().decode())
        return exc.code, body
    raise AssertionError("expected HTTP error")


@pytest.fixture
def war_room_server(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_001", title="Beta", tier="feature", parent="epic_001", status="backlog")
    add_doc(root, id="task_001", title="Alpha", tier="task", parent="feat_001", status="active")
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        yield base, root, server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_assert_loopback_rejects_public_bind(tmp_path):
    with pytest.raises(ValueError, match="loopback"):
        assert_loopback_host("0.0.0.0")
    with pytest.raises(ValueError, match="loopback"):
        assert_loopback_host("localhost")
    with pytest.raises(ValueError, match="loopback"):
        assert_loopback_host("::1")
    from http.server import BaseHTTPRequestHandler

    with pytest.raises(ValueError, match="loopback"):
        WarRoomHTTPServer(
            ("0.0.0.0", 0),
            BaseHTTPRequestHandler,
            root=make_repo(tmp_path, git=False),
        )


def test_server_binds_loopback(war_room_server):
    _base, _root, server = war_room_server
    host, _port = server.server_address
    assert host == "127.0.0.1"


def test_inherited_listener_exposes_standard_http_server_identity(tmp_path):
    root = make_repo(tmp_path, git=False)
    listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listen_socket.bind(("127.0.0.1", 0))
    listen_socket.listen()
    expected_host, expected_port = listen_socket.getsockname()[:2]

    server = serve(root=root, listen_socket=listen_socket)
    try:
        assert server.server_name == socket.getfqdn(expected_host)
        assert server.server_port == expected_port
    finally:
        server.server_close()


def test_war_room_scripts_are_not_cached_after_restart(war_room_server):
    base, _root, _server = war_room_server
    status, html, _ = _get(base + "/")
    assert status == HTTPStatus.OK
    script_src = re.search(r'src="(/static/war_room\.js\?v=[^"]+)"', html)
    assert script_src is not None
    status, script, headers = _get(base + script_src.group(1))
    assert status == HTTPStatus.OK
    assert headers["Cache-Control"] == "no-store"
    assert 'actionButton("Cancel"' in script


def test_http_listener_starts_without_completion_reconciliation(
    tmp_path, monkeypatch
):
    root = make_repo(tmp_path, git=False)

    def blocked_reconciliation(*_args, **_kwargs):
        raise AssertionError("HTTP startup must not run completion reconciliation")

    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        blocked_reconciliation,
    )
    server = serve(root=root, host="127.0.0.1", port=_free_port())
    server.server_close()


def test_get_board_shape(war_room_server):
    base, _root, _server = war_room_server
    status, payload, _headers = _get(f"{base}/api/board")
    assert status == HTTPStatus.OK
    assert set(payload) == {
        "epics",
        "features",
        "tasks",
        "board",
        "backlog_feature_priorities",
        "backlog_epic_priority",
        "feature_attention",
        "task_cohorts",
    }
    assert payload["board"]["completed_epic_display_limit"] == 10
    for tier in ("epics", "features", "tasks"):
        assert set(payload[tier]) == {"1_backlog", "2_active", "3_completed"}
    tasks_active = payload["tasks"]["2_active"]
    assert len(tasks_active) == 1
    assert tasks_active[0]["id"] == "task_001"
    assert tasks_active[0]["created"] == "2026-10-09"
    assert "path" in tasks_active[0]


def test_focused_board_supports_gzip_and_leaves_hidden_tasks_out(war_room_server):
    import gzip

    base, root, _server = war_room_server
    for i in range(2, 15):
        add_doc(root, id=f"task_{i:03d}", title="Large historical work item " * 3,
                tier="task", parent="feat_001", status="completed")
    request = urllib.request.Request(base + "/api/board?view=focused&epic=epic_001&feature=feat_001",
                                     headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request) as response:
        assert response.headers["Content-Encoding"] == "gzip"
        encoded = response.read()
    body = gzip.decompress(encoded)
    assert len(encoded) < len(body) / 2
    assert len(json.loads(body)["tasks"]["3_completed"]) == 13
    _, initial, _ = _get(base + "/api/board?view=focused&epic=epic_001")
    assert all(not rows for rows in initial["tasks"].values())


def test_recent_toast_history_preserves_live_cursor(war_room_server):
    from datetime import datetime, timezone
    from cascade.watchdog import Event, append_event

    base, root, _server = war_room_server
    for i in range(105):
        append_event("war_room", Event(type="Toast", ts=datetime.now(timezone.utc),
                     payload={"kind": "comment", "message": str(i)}, dest="war_room"), root=root)
    _, recent, _ = _get(f"{base}/api/toasts?after=0&recent=1")
    assert len(recent["toasts"]) == 100
    assert recent["toasts"][0]["body"] == "5"
    assert recent["toasts"][-1]["body"] == "104"
    _, tail, _ = _get(f"{base}/api/toasts?after={recent['offset']}")
    assert tail["toasts"] == []


def test_recovery_progress_route_returns_pending_and_published_evidence(war_room_server):
    base, root, _server = war_room_server
    status, pending, _headers = _get(f"{base}/api/recovery/progress?work_id=task_001")
    assert status == HTTPStatus.OK
    assert pending["error"]["code"] == "evidence_missing"

    from cascade.recovery_progress.publisher import drain_recovery_progress
    from cascade.task.action_recovery import create_or_load_action

    # The fast publisher may defer under load. Exercise the same durable
    # replay path as the watchdog before asserting the published projection.
    create_or_load_action(
        "task_001:delivery", "queued_delivery", root=root,
        attempt_bound=1, metadata={"task_id": "task_001"},
    )
    drain_recovery_progress(root)
    status, progress, _headers = _get(f"{base}/api/recovery/progress?work_id=task_001")
    assert status == HTTPStatus.OK
    assert progress["work_id"] == "task_001"
    assert progress["primary"]["action_id"] == "task_001:delivery"

    status, invalid = _get_expect_error(
        f"{base}/api/recovery/progress?work_id=task_001&cursor=not-a-cursor"
    )
    assert status == HTTPStatus.BAD_REQUEST
    assert invalid["error"]["code"] == "invalid_request"


def test_board_schema_error_returns_json_and_server_stays_available(war_room_server):
    base, root, _server = war_room_server
    from cascade.workspace.integration_worktree import invalidate_merged_board

    source = next((root / "docs/epics/1_backlog").glob("epic_001*.md"))
    duplicate = root / "docs/epics/2_active" / source.name
    duplicate.write_bytes(source.read_bytes())
    invalidate_merged_board(root)

    status, body = _get_expect_error(f"{base}/api/board")
    assert status == HTTPStatus.SERVICE_UNAVAILABLE
    assert "duplicate id epic_001" in body["error"]

    duplicate.unlink()
    invalidate_merged_board(root)
    status, payload, _headers = _get(f"{base}/api/board")
    assert status == HTTPStatus.OK
    assert payload["epics"]["1_backlog"][0]["id"] == "epic_001"


def test_get_board_marks_approved_epic(war_room_server):
    base, root, _server = war_room_server
    from cascade.board.store import read_doc, write_doc
    from datetime import datetime, timezone

    doc = read_doc("epic_001", root=root)
    doc.meta.plan_approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)

    status, payload, _headers = _get(f"{base}/api/board")

    assert status == HTTPStatus.OK
    epic = payload["epics"]["1_backlog"][0]
    assert epic["id"] == "epic_001"
    assert epic["plan_approved"] is True


def test_plan_content_is_independent(war_room_server, monkeypatch):
    base, _, _ = war_room_server

    def forbidden(*args, **kwargs):
        pytest.fail("expensive projection during content read")

    for target in (
        "server.work_doc_to_dict", "serialize.work_meta_to_dict",
        "team_checks.work_delivery_views", "architecture_routes.review_envelope",
        "plan_comparison.plan_comparison", "plan_comparison._blob",
        "plan_comparison.compare_document", "plan_comparison.draft_diagrams",
    ):
        monkeypatch.setattr(f"cascade.war_room.{target}", forbidden)
    for tier in ("epic", "feat", "task"):
        work_id = f"{tier}_001"
        _, content, _ = _get(f"{base}/api/doc/{work_id}?view=content")
        assert set(content) == {"meta", "body", "sha"}
        assert content["meta"]["id"] == work_id
        assert content["body"]
        assert "readiness" not in content["meta"]
    assert _get_expect_error(f"{base}/api/doc/task_999?view=content")[0] == 404
    assert _get_expect_error(f"{base}/api/doc/task_001?view=content&view=full")[0] == 400
    assert _get_expect_error(f"{base}/api/plan/task_001/review-state?document_sha=x")[0] == 400


def test_initial_work_reads_skip_design_and_render(tmp_path):
    from pkgutil import resolve_name
    from unittest.mock import patch
    from contextlib import ExitStack
    from cascade.board.store import read_doc, write_doc
    from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry
    from tests.war_room.test_plan_comparison import commit, git

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Review", tier="epic", status="active")
    design = root / "DESIGN.md"
    design.write_text("# Baseline")
    baseline = commit(root, "baseline")
    save_registry(root, [IntegrationWorktree(
        "epic", "epic_001", git(root, "branch", "--show-current"), root, baseline
    )])
    doc = read_doc("epic_001", root=root)
    doc.body += "\n## Proposed scope\n"
    write_doc(doc, root=root)
    design.write_text("# Proposed")
    commit(root, "proposal")
    server = serve(root=root, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        api = f"http://127.0.0.1:{server.server_port}/api"
        with ExitStack() as stack:
            probes = {}
            for target in (
                "war_room.plan_comparison._blob", "war_room.plan_comparison.compare_document",
                "war_room.plan_comparison.draft_diagrams", "war_room.architecture_routes._sanitize_svg",
                "workspace.c4_review._semantic_svg", "workspace.c4_render.C4ArtifactRenderer._render",
            ):
                probes[target] = stack.enter_context(patch("cascade." + target, wraps=resolve_name("cascade." + target)))
            from time import perf_counter
            from cascade.war_room import plan_comparison

            bounded = stack.enter_context(patch.object(
                plan_comparison, "_bounded_git", wraps=plan_comparison._bounded_git
            ))

            def measure(url):
                bounded.reset_mock()
                start = perf_counter()
                status, payload, headers = _get(url)
                commands = [call.args[1] for call in bounded.call_args_list]
                print(url.split("?")[0], round((perf_counter() - start) * 1000, 2),
                      headers.get("Content-Length"), commands)
                return payload, commands

            content, commands = measure(api + "/doc/epic_001?view=content")
            assert not commands
            assert "Proposed scope" in content["body"]
            assert _get(api + "/comments/epic_001")[1]["comments"] == []
            _, review, _ = _get(api + "/plan/epic_001/review-state?document_sha=" + content["sha"])
            assert review["document_sha"] == content["sha"]
            assert "plan_readiness" in review
            counts = {name: probe.call_count for name, probe in probes.items()}
            print("Initial Work", counts)
            assert not any(counts.values())
            plan = api + "/plan/epic_001/"
            query = "?document_sha=" + content["sha"]
            for _ in range(2):
                inventory, metadata = measure(plan + "design-inventory" + query)
                assert metadata == ["rev-parse"] * 3 + ["ls-tree"] * 2
            assert inventory["state"] == "ready"
            assert not any(probe.called for probe in probes.values())
            selected = (plan + "design-comparison" + query + "&comparison_id=" +
                        inventory["comparison_id"] + "&entry_id=" + inventory["entries"][0]["entry_id"])
            result, cold = measure(selected)
            assert cold == metadata + ["cat-file", "cat-file", "diff"]
            warm, repeated = measure(selected)
            assert warm == result and repeated == metadata
            assert not any(probe.called for probe in probes.values())
            assert result["current"] == "# Baseline"
            assert result["proposed"] == "# Proposed"
            assert result["added_lines"] == result["removed_lines"] == [1]
            unified, _ = measure(selected + "&format=unified")
            assert "-# Baseline" in unified["patch"] and "+# Proposed" in unified["patch"]
            assert "current" not in unified and "proposed" not in unified
            assert _get_expect_error(selected + "&path=private")[0] == 400
            comparison = _get(api + "/doc/epic_001")[1]["comparison"]
            assert comparison["designs"][0]["path"] == "DESIGN.md"
            assert probes["war_room.plan_comparison._blob"].called
            assert probes["war_room.plan_comparison.compare_document"].called
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_plan_secondary_reads_fence_revision(tmp_path, monkeypatch):
    from cascade.board.store import read_doc, write_doc

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_001_001", title="Feature", tier="feature", parent="epic_001")
    server = serve(root=root, host="127.0.0.1", port=_free_port())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}/api"
        _, legacy, _ = _get(f"{base}/doc/feat_001_001")
        _, feature, _ = _get(
            f"{base}/plan/feat_001_001/review-state?document_sha={legacy['sha']}"
        )
        for field in ("approval", "blockers"):
            assert feature["feature_readiness"][field] == legacy["feature_readiness"][field]
        assert feature["paired_review"] == legacy["paired_review"]
        _, content, _ = _get(f"{base}/doc/epic_001?view=content")
        query = "?document_sha=" + content["sha"]
        plan = f"{base}/plan/epic_001/"
        _, brief, _ = _get(plan + "brief-comparison" + query)
        assert brief["state"] == "unavailable"
        assert "designs" not in brief
        review = plan + "review-state" + query
        _, evidence, _ = _get(review)
        assert evidence["document_sha"] == content["sha"]
        assert evidence["work_id"] == "epic_001"
        assert "paired_review" in evidence and "comparison" not in evidence

        # An edit completed before the next request escapes a request-local fence.
        from cascade.board.gitutil import commit_paths

        path = read_doc("epic_001", root=root).meta.path
        content_url = f"{base}/doc/epic_001?view=content"
        path.write_text(path.read_text().replace("Root epic", "Edited epic"))
        assert _get(content_url)[1] == content
        status, stale = _get_expect_error(review)
        assert status == 409
        assert stale == {
            "state": "stale", "work_id": "epic_001", "document_sha": content["sha"],
        }
        path.write_text(path.read_text() + "\nDraft line\n")
        assert _get(content_url)[1] == content
        status, stale = _get_expect_error(review)
        assert status == 409 and stale["state"] == "stale"
        assert "paired_review" not in stale
        assert _get(plan + "brief-comparison" + query)[1] == brief

        commit_paths(root, [path], "Update plan")
        _, refreshed, _ = _get(content_url)
        assert refreshed["sha"] != content["sha"]
        assert refreshed["meta"]["title"] == "Edited epic"
        assert "Draft line" in refreshed["body"]
        assert _get_expect_error(review)[0] == 409
        query = "?document_sha=" + refreshed["sha"]
        review = plan + "review-state" + query
        _, recovered, _ = _get(review)
        assert recovered["document_sha"] == refreshed["sha"]
        assert "paired_review" in recovered

        original = WarRoomRequestHandler._review_state

        def advance(handler, doc, board):
            result = original(handler, doc, board)
            changed = read_doc("epic_001", root=root)
            changed.body += "\nNew plan\n"
            write_doc(changed, root=root)
            return result

        monkeypatch.setattr(WarRoomRequestHandler, "_review_state", advance)
        for url in (review, plan + "brief-comparison" + query):
            status, stale = _get_expect_error(url)
            assert status == 409 and stale["state"] == "stale"
            assert "paired_review" not in stale
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_get_doc_and_missing(war_room_server):
    base, _root, _server = war_room_server
    status, doc, _ = _get(f"{base}/api/doc/task_001")
    assert status == HTTPStatus.OK
    assert doc["meta"]["id"] == "task_001"
    assert "body" in doc
    assert "## Acceptance criteria" in doc["body"]

    code, err = _get_expect_error(f"{base}/api/doc/task_999")
    assert code == HTTPStatus.NOT_FOUND
    assert "error" in err


def test_get_api_health_reads_supervisor_status(war_room_server):
    base, root, _server = war_room_server
    from cascade.workspace.supervisor_status import utc_now_iso, write_supervisor_status

    now = utc_now_iso()
    write_supervisor_status(
        root,
        {
            "state": "update_blocked",
            "worker_pid": 4242,
            "restart_count": 0,
            "last_error": {"message": "preflight failed"},
            "next_action": "Fix the syntax error and save again.",
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
        },
    )
    status, payload, _ = _get(f"{base}/api/health")
    assert status == HTTPStatus.OK
    assert payload["state"] == "update_blocked"
    assert payload["last_error"]["message"] == "preflight failed"
    assert payload["next_action"] == "Fix the syntax error and save again."
    assert payload["http"]["live"] is True
    assert payload["automation"]["ready"] is False


def test_get_api_health_null_when_status_file_missing(war_room_server):
    base, _root, _server = war_room_server
    status, payload, _ = _get(f"{base}/api/health")
    assert status == HTTPStatus.OK
    assert payload is not None
    assert payload["http"]["live"] is True
    assert payload["automation"]["ready"] is False


def test_get_api_health_exposes_readiness_projection_shape(war_room_server):
    from cascade.workspace.supervisor_readiness import record_loop_success

    base, _root, _server = war_room_server
    record_loop_success("watchdog", at="2026-01-01T00:00:01+00:00")
    status, payload, _ = _get(f"{base}/api/health")
    assert status == HTTPStatus.OK
    assert set(payload.keys()) >= {"http", "automation", "loops", "recovery"}
    assert payload["loops"]["watchdog"]["last_success_at"] == "2026-01-01T00:00:01+00:00"
    assert "phase" in payload["automation"]
    assert "degraded_reasons" in payload["automation"]


def test_get_api_health_served_while_draining(war_room_server):
    base, root, server = war_room_server
    from cascade.workspace.drain import reset_drain_for_tests
    from cascade.workspace.supervisor_status import utc_now_iso, write_supervisor_status

    now = utc_now_iso()
    write_supervisor_status(
        root,
        {
            "state": "draining",
            "worker_pid": 1,
            "restart_count": 0,
            "last_error": None,
            "next_action": None,
            "trunk_lock_warning": None,
            "since": now,
            "updated_at": now,
        },
    )
    server._draining.set()
    try:
        status, payload, _ = _get(f"{base}/api/health")
        assert status == HTTPStatus.OK
        assert payload["state"] == "draining"
        req = urllib.request.Request(
            f"{base}/api/comment",
            method="POST",
            data=b'{"id":"epic_001","body":"probe"}',
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(req)
        assert exc_info.value.code == HTTPStatus.SERVICE_UNAVAILABLE
        assert json.loads(exc_info.value.read().decode())["error"] == "updating"
    finally:
        server._draining.clear()
        reset_drain_for_tests()


def test_get_brief_template(war_room_server, monkeypatch):
    from cascade.agent.discovery.inventory import refresh_provider_inventory
    from tests.agent.test_provider_inventory import _available, _fake_discover, _unavailable

    mapping = {
        "cursor": _available("cursor", "composer-2.5"),
        "claude": _unavailable("claude", failure="not_installed"),
        "codex": _unavailable("codex", failure="not_authenticated"),
    }

    def _get_inventory(**kwargs: object) -> object:
        return refresh_provider_inventory(
            discover=_fake_discover(mapping),
            ttl_seconds=60.0,
            now=10.0,
        )

    monkeypatch.setattr("cascade.briefs.get_provider_inventory", _get_inventory)

    base, _root, _server = war_room_server
    status, payload, _ = _get(f"{base}/api/brief/template")
    assert status == HTTPStatus.OK
    assert "provider" not in payload
    assert "providers" not in payload
    assert set(payload["model_preferences"]) == {
        "epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"
    }
    assert payload["flex_preference"] is True
    assert set(payload["suggestions"]) == {
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    }


def test_get_index_shell(war_room_server):
    base, _root, _server = war_room_server
    status, html, headers = _get(f"{base}/")
    assert status == HTTPStatus.OK
    assert "text/html" in headers.get("Content-type", headers.get("Content-Type", ""))
    assert headers.get("Connection", headers.get("connection", "")).lower() == "close"
    assert "War Room" in html


def test_unknown_route_and_method(war_room_server):
    base, _root, _server = war_room_server
    code, err = _get_expect_error(f"{base}/api/nope")
    assert code == HTTPStatus.NOT_FOUND

    req = urllib.request.Request(
        f"{base}/api/nope",
        method="POST",
        data=b"{}",
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(req)
    assert exc_info.value.code == HTTPStatus.NOT_FOUND
    assert json.loads(exc_info.value.read().decode())["error"] == "not found"

    req = urllib.request.Request(f"{base}/api/board", method="POST", data=b"{}")
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(req)
    assert exc_info.value.code == HTTPStatus.METHOD_NOT_ALLOWED


def test_slow_request_is_interrupted_within_deadline(tmp_path):
    def _slow(handler: WarRoomRequestHandler) -> None:
        time.sleep(30)
        handler._json_response(HTTPStatus.OK, {"ok": True})

    WarRoomRequestHandler.register_get_route("/api/slow-deadline", _slow)
    root = make_repo(tmp_path)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        with pytest.raises((urllib.error.URLError, http.client.RemoteDisconnected, ConnectionError)):
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/slow-deadline", timeout=15)
        elapsed = time.monotonic() - started
        assert elapsed < 12
    finally:
        WarRoomRequestHandler._extra_get_routes.pop("/api/slow-deadline", None)
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_server_rejects_work_beyond_handler_limit(tmp_path):
    entered = threading.Event()
    release = threading.Event()

    def _occupied(handler: WarRoomRequestHandler) -> None:
        entered.set()
        release.wait(timeout=5)
        handler._json_response(HTTPStatus.OK, {"ok": True})

    WarRoomRequestHandler.register_get_route("/api/occupied", _occupied)
    root = make_repo(tmp_path)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    server._request_slots = threading.BoundedSemaphore(1)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    first_error: list[Exception] = []

    def first_request() -> None:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/occupied").read()
        except Exception as exc:  # pragma: no cover - diagnostic for assertion below
            first_error.append(exc)

    first = threading.Thread(target=first_request, daemon=True)
    first.start()
    try:
        assert entered.wait(timeout=2)
        code, body = _get_expect_error(f"http://127.0.0.1:{port}/api/board")
        assert code == HTTPStatus.SERVICE_UNAVAILABLE
        assert body == {"error": "server busy"}
    finally:
        release.set()
        first.join(timeout=2)
        WarRoomRequestHandler._extra_get_routes.pop("/api/occupied", None)
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert not first_error


def test_board_retry_does_not_duplicate_timed_out_projection(war_room_server, monkeypatch):
    base, _root, server = war_room_server
    entered = threading.Event()
    release = threading.Event()
    calls = []

    def slow_board(handler):
        calls.append(handler)
        entered.set()
        release.wait(timeout=5)
        handler._json_response(HTTPStatus.OK, {"ok": True})

    monkeypatch.setattr(WarRoomRequestHandler, "_build_board_response", slow_board)
    monkeypatch.setattr("cascade.war_room.server.REQUEST_DEADLINE_S", 0.1)
    monkeypatch.setattr("cascade.war_room.server.BOARD_READ_DEADLINE_S", 0.2)
    try:
        with pytest.raises((urllib.error.URLError, http.client.RemoteDisconnected, ConnectionError)):
            urllib.request.urlopen(base + "/api/board", timeout=2)
        assert entered.is_set()
        code, body = _get_expect_error(base + "/api/board")
        assert code == HTTPStatus.SERVICE_UNAVAILABLE
        assert body == {"error": "Board refresh already in progress"}
        assert len(calls) == 1
    finally:
        release.set()
        assert not server.join_handler_threads(server.snapshot_handler_threads(), timeout=2)

    assert _get(base + "/api/board")[1] == {"ok": True}
    assert len(calls) == 2


def test_background_close_joins_and_local_changes_remain_readable(war_room_server, monkeypatch):
    from cascade.boss.epic_complete import EpicCompleteResult
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    base, root, server = war_room_server
    entered = threading.Event()
    release = threading.Event()
    calls = []

    def close(epic, by, *, root):
        with task_lifecycle_lock(root=root):
            calls.append((epic, by))
            entered.set()
            assert release.wait(8)
            return EpicCompleteResult(ok=False, reason="child_features_incomplete",
                                      blocker_ids=("feat_001",))

    def submit(epic):
        req = urllib.request.Request(
            base + "/api/confirm_epic_complete",
            data=json.dumps({"id": epic, "background": True}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=3) as response:
            return response.status, json.load(response)

    monkeypatch.setattr("cascade.war_room.server.confirm_epic_complete_result", close)
    try:
        status, receipt = submit("epic_001")
        assert status == 202 and entered.wait(2)
        assert submit("epic_001") == (202, receipt)
        assert submit("epic_002")[1]["reason"] == "close_busy"
        assert any(t.name == "war-room-close" for t in server.snapshot_handler_threads())
        hint = _get(base + "/api/local-changes")[1]
        assert hint["close"] == receipt
        assert _get_expect_error(base + "/api/board")[0] == 503
        (root / ".cascade" / "reviews.json").write_text("{}")
        assert _get(base + "/api/local-changes")[1]["revision"] != hint["revision"]
    finally:
        release.set()
    for _ in range(100):
        result = _get(base + "/api/local-changes?close=" + receipt["job"])[1]
        if not result.get("running"):
            break
        time.sleep(0.01)
    assert result["blocker_ids"] == ["feat_001"]
    assert calls == [("epic_001", "human")]
    assert _get(base + "/api/local-changes")[1]["close"] is None


def test_board_revision_tracks_local_owner_without_a_ledger_write(tmp_path):
    from cascade.war_room.local_changes import board_revision
    from cascade.workspace.kickoff import _graph_lock

    before = board_revision(tmp_path)
    running = threading.Event()
    release = threading.Event()

    def turn():
        with _graph_lock("feat_123"):
            running.set()
            release.wait(5)

    worker = threading.Thread(target=turn)
    worker.start()
    try:
        assert running.wait(2)
        assert board_revision(tmp_path) != before
    finally:
        release.set()
        worker.join(2)
    assert board_revision(tmp_path) == before


def test_board_events_push_changes_and_reserve_request_capacity(war_room_server):
    from contextlib import ExitStack
    from cascade.board.store import read_doc, write_doc
    from cascade.task.execution import mark_running, mark_terminal

    base, root, _ = war_room_server
    url = base + "/api/board-events"

    def event(stream):
        line = stream.readline()
        assert line.startswith(b"data: ")
        assert stream.readline() == b"\n"
        return json.loads(line[6:])

    with ExitStack() as stack:
        streams = [stack.enter_context(urllib.request.urlopen(url, timeout=2)) for _ in range(4)]
        assert all(s.headers.get_content_type() == "text/event-stream" for s in streams)
        initial = [event(s) for s in streams]
        assert _get_expect_error(url)[0] == 503
        assert _get(base + "/api/local-changes")[0] == 200
        mark_running("task_001", root=root)
        for stream, first in zip(streams, initial):
            assert event(stream)["revision"] != first["revision"]
        mark_terminal("task_001", "succeeded", root=root)
        terminal = event(streams[0])
        doc = read_doc("feat_001", root=root)
        doc.meta.title = "Changed in another turn"
        write_doc(doc, root=root)
        assert event(streams[0])["revision"] != terminal["revision"]


@pytest.mark.parametrize("stage", ["execution", "priority", "events", "comments", "provider", "ledger"])
def test_writer_after_board_admission_cannot_strand_refresh(war_room_server, monkeypatch, stage):
    from cascade.task.execution import execution_views
    from cascade.task.lifecycle_lock import task_lifecycle_lock
    from cascade.war_room import server as routes

    base, root, _server = war_room_server
    start = threading.Event()
    held = threading.Event()
    release = threading.Event()

    def writer():
        if start.wait(8):
            with task_lifecycle_lock(root=root):
                held.set()
                release.wait(8)

    def project(*args, **kwargs):
        start.set()
        assert held.wait(3)
        if stage == "execution":
            execution_views(["task_001"], root=root)
        elif stage == "events":
            from cascade.watchdog.events import read_events
            read_events("feat_001", 0, root=root)
        elif stage == "comments":
            from cascade.comments.store import read_comments
            read_comments("feat_001", root=root)
        elif stage == "provider":
            from cascade.agent.execution_preflight import provider_blocker
            provider_blocker("feat_001", root=root)
        elif stage == "ledger":
            from cascade.provider_recovery_ledger_lock import recovery_ledger_lock
            with recovery_ledger_lock(root):
                pass
        return {"features": {"1_backlog": []}, "epics": {"1_backlog": []}}

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        with monkeypatch.context() as patch:
            patch.setattr(routes, "board_view_from_index", project)
            with pytest.raises(urllib.error.HTTPError) as busy:
                urllib.request.urlopen(base + "/api/board", timeout=4)
            assert busy.value.code == 503
            assert busy.value.headers["Retry-After"] == "3"
            assert "updating" in json.load(busy.value)["error"]
    finally:
        release.set()
        thread.join(timeout=9)
    assert _get(base + "/api/board")[0] == 200


def test_board_rescans_once_if_card_moves_during_projection(war_room_server, monkeypatch):
    from cascade.war_room import server as routes

    base, root, _server = war_room_server
    card = add_doc(root, id="epic_991", tier="epic", title="Moves", status="backlog")
    original = routes.board_view_from_index
    paths = []

    def project(board, **kwargs):
        path = board.by_id[card.meta.id].path
        paths.append(path)
        if len(paths) == 1:
            path.rename(path.with_name("epic_991_renamed.md"))
        path.read_bytes()
        return original(board, **kwargs)

    monkeypatch.setattr(routes, "board_view_from_index", project)
    assert _get(base + "/api/board?view=focused")[0] == 200
    assert len(paths) == 2 and paths[1].name == "epic_991_renamed.md"


def test_busy_board_retries_after_server_delay_without_operator_input(war_room_server):
    playwright = pytest.importorskip("playwright.sync_api")
    base, _root, _server = war_room_server
    reads = []

    def board(route):
        reads.append(time.monotonic())
        if len(reads) == 1:
            route.fulfill(status=503, headers={"Retry-After": "1"},
                          json={"error": "Board refresh already in progress"})
        else:
            route.continue_()

    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"chromium unavailable: {exc}")
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.route("**/api/board?*", board)
            page.goto(base, wait_until="domcontentloaded")
            status = page.locator("#board-load-status")
            playwright.expect(status).to_contain_text("Retrying in 1 second.")
            assert status.evaluate("el => el.scrollWidth <= el.clientWidth")
            playwright.expect(page.locator('.board-row[data-id="epic_001"]')).to_be_visible(timeout=6000)
            assert 0.9 <= reads[1] - reads[0] < 5
            playwright.expect(page.locator("#btn-retry-board")).to_be_hidden()
        finally:
            browser.close()


def test_board_remains_readable_during_recovery_replay(war_room_server, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from cascade.recovery_progress import publisher
    from cascade.task.action_recovery import create_or_load_action

    base, root, _ = war_room_server
    create_or_load_action(
        "task_001:delivery", "queued_delivery", root=root,
        attempt_bound=1, metadata={"task_id": "task_001"},
    )
    entered = threading.Event()
    release = threading.Event()
    original = publisher._snapshot_receipts

    def paused(snapshot):
        entered.set()
        assert release.wait(10)
        return original(snapshot)

    monkeypatch.setattr(publisher, "_snapshot_receipts", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        replay = pool.submit(publisher.drain_recovery_progress, root)
        try:
            assert entered.wait(5)
            assert _get(base + "/api/board?view=focused")[0] == HTTPStatus.OK
        finally:
            release.set()
        replay.result(timeout=5)
