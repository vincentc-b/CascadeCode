"""Human dispatch POST routes on the War Room server."""

from __future__ import annotations

import json
import socket
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import subprocess
import threading
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from pathlib import Path
from unittest.mock import ANY, patch

import pytest

from cascade.board import move_doc, read_doc, write_doc
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from cascade.comments.store import comment
from cascade.boss.epic_complete import reset_epic_close_prompt_surfaces
from cascade.boss.epic_complete import EpicCompleteResult
from cascade.boss.rollup import write_closeout
from cascade.task.worktree import clear_task_runs, create_task_worktree, get_task_run
from cascade.war_room.server import serve
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task, read_events
from cascade.watchdog.hooks import clear_hooks
from cascade.board.parse import render_doc
from cascade.board.paths import column_dir, column_for_status, slugify
from cascade.board.types import WorkDoc, WorkMeta
from cascade.workspace.doc_root import read_doc_resolved
from tests.support import configure_dispatch_provider, FEATURE_BODY, add_doc, make_repo, approve_board_feature


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _post(url: str, payload: dict | None = None, *, raw: bytes | None = None) -> tuple[int, dict]:
    data = raw if raw is not None else json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        url,
        method="POST",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode())
        return resp.status, body


def _get(url: str) -> tuple[int, dict]:
    with urllib.request.urlopen(url) as resp:
        body = json.loads(resp.read().decode())
        return resp.status, body


def _post_expect_error(url: str, payload: dict | None = None, *, raw: bytes | None = None) -> tuple[int, dict]:
    try:
        _post(url, payload, raw=raw)
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())
    raise AssertionError("expected HTTP error")


@pytest.fixture
def dispatch_board(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=True, parallelism=4)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="feat_004", title="Open dep", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="feat_002",
        title="Blocked feature",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_004"],
    )
    add_doc(root, id="task_001", title="Task one", tier="task", parent="feat_001")
    add_doc(root, id="task_002", title="Task two", tier="task", parent="feat_001")
    _initial_commit(root)
    configure_dispatch_provider(monkeypatch, root)
    from cascade.agent.discovery.inventory import get_provider_inventory
    monkeypatch.setattr("cascade.war_room.server.get_provider_inventory", get_provider_inventory)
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
        clear_hooks()


def _activation_payload(root, work_id="epic_001"):
    from cascade.agent.activation_readiness import configuration_identity, inventory_identity
    from cascade.board.types import MODEL_PREFERENCE_ROLES
    from cascade.war_room.server import get_provider_inventory
    from cascade.watchdog.config import read_providers_config

    return {
        "work_id": work_id, "document_revision": read_doc_resolved(work_id, root=root).sha,
        "inventory_identity": inventory_identity(get_provider_inventory()),
        "configuration_identity": configuration_identity(read_providers_config(root)),
        "provider": "codex", "flex_mode": False,
        "models": {role: "accepted-model" for role in MODEL_PREFERENCE_ROLES},
        "reasoning": {role: "high" for role in MODEL_PREFERENCE_ROLES},
    }


def test_activate_epic_human_success(dispatch_board):
    base, root = dispatch_board
    payload = _activation_payload(root)
    status, body = _post(f"{base}/api/activate_epic", {**payload, "by": "boss"})
    assert status == HTTPStatus.OK
    assert body["ok"] is True
    assert body["reason"] is None
    assigned = read_doc_resolved("epic_001", root=root).meta
    assert assigned.provider == payload["provider"]
    assert assigned.models == payload["models"]
    assert assigned.reasoning == payload["reasoning"]
    assert assigned.flex_mode == payload["flex_mode"]
    assert body["event"]["type"] == "EpicActivated"
    assert body["event"]["payload"]["by"] == "human"
    assert "T" in body["event"]["ts"]
    assert read_doc("epic_001", root=root).meta.path.parent.name == "2_active"


def test_activation_schema_failure_is_a_json_conflict(dispatch_board, monkeypatch):
    from cascade.board.errors import SchemaError

    base, root = dispatch_board

    def fail(*args, **kwargs):
        raise SchemaError("Duplicate historical child document")

    monkeypatch.setattr("cascade.war_room.server.activate_epic", fail)
    with pytest.raises(urllib.error.HTTPError) as exc:
        _post(f"{base}/api/activate_epic", _activation_payload(root))
    assert exc.value.code == HTTPStatus.CONFLICT
    assert json.loads(exc.value.read())["error"] == "Duplicate historical child document"


def test_board_read_can_finish_after_generic_request_deadline(dispatch_board, monkeypatch):
    base, _root = dispatch_board
    from cascade.war_room.server import WarRoomRequestHandler

    def slow_board(handler):
        time.sleep(0.1)
        handler._json_response(HTTPStatus.OK, {"ok": True})

    monkeypatch.setattr("cascade.war_room.server.REQUEST_DEADLINE_S", 0.05)
    monkeypatch.setattr("cascade.war_room.server.BOARD_READ_DEADLINE_S", 0.5)
    monkeypatch.setattr(WarRoomRequestHandler, "_handle_board", slow_board)
    with urllib.request.urlopen(f"{base}/api/board", timeout=2) as response:
        assert json.load(response) == {"ok": True}


@pytest.mark.parametrize("route", [
    "/api/attach", "/api/detach", "/api/chat/epic_001",
    "/api/open-reviews/recheck", "/api/open-reviews/repair", "/api/open-reviews/resume",
])
def test_team_actions_can_acknowledge_after_default_deadline(dispatch_board, monkeypatch, route):
    base, _root = dispatch_board
    from cascade.war_room.server import WarRoomRequestHandler

    def slow_post(handler):
        time.sleep(0.1)
        handler._json_response(HTTPStatus.OK, {"ok": True})

    monkeypatch.setattr("cascade.war_room.server.REQUEST_DEADLINE_S", 0.05)
    monkeypatch.setattr("cascade.war_room.server.TEAM_ACTION_DEADLINE_S", 0.5)
    monkeypatch.setattr(WarRoomRequestHandler, "do_POST", slow_post)
    assert _post(base + route, {}) == (HTTPStatus.OK, {"ok": True})


def test_activation_api_can_finish_after_generic_request_deadline(dispatch_board, monkeypatch):
    from cascade.watchdog.types import DispatchResult

    base, root = dispatch_board

    def slow_activation(work_id, by, *, root, accepted_selection, expected_document_revision):
        time.sleep(0.1)
        move_doc(work_id, "active", root=root)
        return DispatchResult(ok=True, reason=None, event=None)

    monkeypatch.setattr("cascade.war_room.server.REQUEST_DEADLINE_S", 0.05)
    monkeypatch.setattr("cascade.war_room.server.ACTIVATION_DEADLINE_S", 0.5)
    with patch("cascade.war_room.server.activate_epic", side_effect=slow_activation) as activate:
        status, body = _post(f"{base}/api/activate_epic", _activation_payload(root))

    assert status == HTTPStatus.OK
    assert body["ok"] is True
    activate.assert_called_once_with("epic_001", "human", root=root, accepted_selection=ANY, expected_document_revision=ANY)
    assert read_doc("epic_001", root=root).meta.path.parent.name == "2_active"


def test_activate_epic_provider_refusal_returns_complete_safe_diagnostics(
    dispatch_board, monkeypatch
):
    base, root = dispatch_board
    epic = read_doc("epic_001", root=root)
    epic.meta.provider = "codex"
    epic.meta.models = {
        "epic_manager": "offered",
        "epic_architect": "future-architect",
        "feature_lead": "offered",
        "feature_architect": "offered",
        "swe": "future-swe",
    }
    write_doc(epic, root=root)
    payload = _activation_payload(root)
    payload["models"].update(epic_architect="future-architect", swe="future-swe")
    status, body = _post_expect_error(f"{base}/api/activate_epic", payload)
    assert status == HTTPStatus.CONFLICT
    assert body["ok"] is False
    refusal = body["refusal"]
    assert refusal["code"] == "selection_not_admitted"
    assert refusal["message"] == "The selected model is not offered"
    preflight = refusal["admission"]["result"]
    selections = refusal["admission"]["selections"]
    assert [
        check["role"]
        for check in preflight["checks"]
        if check["outcome"] != "supported"
    ] == ["epic_architect", "swe"]
    assert preflight["inventory_freshness"]["from_cache"] is False
    assert preflight["remedies"] == ["choose_configuration"]
    assert selections["work_id"] == "epic_001"
    assert all(
        role["document_path"] and role["document_revision"]
        for role in selections["roles"]
    )
    events, _ = read_events("epic_001", 0, root=root)
    assert not any(event.type == "EpicActivated" for event in events)
    assert read_doc("epic_001", root=root).meta.path.parent.name == "1_backlog"


def test_dispatch_feature_success(dispatch_board):
    base, root = dispatch_board
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    status, body = _post(f"{base}/api/dispatch_feature", {"id": "feat_001"})
    assert status == HTTPStatus.OK
    assert body["ok"] is True
    assert body["event"]["payload"]["by"] == "human"
    assert read_doc("feat_001", root=root).meta.status == "active"


def test_dispatch_feature_blocks_catalog_drift_after_epic_activation(
    dispatch_board, monkeypatch
):
    base, root = dispatch_board
    initial = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(
                    DiscoveredModel(id="reviewed-model", display_name="Reviewed"),
                ),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, 1.0, 20.0, 19.0),
    )
    epic = read_doc("epic_001", root=root)
    epic.meta.provider = "codex"
    epic.meta.models = {
        role: "reviewed-model"
        for role in (
            "epic_manager",
            "epic_architect",
            "feature_lead",
            "feature_architect",
            "swe",
        )
    }
    write_doc(epic, root=root)
    inventory = {"value": initial}
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory",
        lambda: inventory["value"],
    )
    monkeypatch.setattr(
        "cascade.approvals.get_provider_inventory", lambda: inventory["value"]
    )
    assert activate_epic("epic_001", "human", root=root).ok
    feature = read_doc("feat_001", root=root)
    feature.meta.provider = "codex"
    feature.meta.models = {
        "feature_lead": "reviewed-model",
        "feature_architect": "reviewed-model",
        "swe": "reviewed-model",
    }
    write_doc(feature, root=root)
    for task_id in ("task_001", "task_002"):
        task = read_doc(task_id, root=root)
        task.meta.provider = "codex"
        task.meta.models = {"swe": "reviewed-model"}
        write_doc(task, root=root)
    approve_board_feature(root, "feat_001")
    drifted = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(DiscoveredModel(id="replacement", display_name="Replacement"),),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, 10.0, 20.0, 10.0),
    )
    inventory["value"] = drifted

    status, body = _post(f"{base}/api/dispatch_feature", {"id": "feat_001"})

    assert status == HTTPStatus.OK
    assert body["ok"] is False
    assert body["code"] == "provider_preflight_blocked"
    assert body["preflight"]["action"] == "feature_dispatch"
    assert [
        check["role"]
        for check in body["preflight"]["checks"]
        if check["outcome"] != "supported"
    ] == ["feature_lead", "feature_architect", "swe"]
    assert body["preflight"]["remedies"] == ["choose_configuration"]
    assert read_doc("feat_001", root=root).meta.status == "backlog"
    events, _ = read_events("feat_001", 0, root=root)
    assert sum(event.type == "FeatureDispatched" for event in events) == 0


def test_dispatch_task_success_and_skills_unchanged_when_null(dispatch_board):
    base, root = dispatch_board
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    before = read_doc("task_001", root=root)
    status, body = _post(f"{base}/api/dispatch_task", {"id": "task_001", "skills": None})
    assert status == HTTPStatus.OK
    assert body["ok"] is True
    assert body["event"]["type"] == "TaskDispatched"
    assert body["event"]["payload"]["by"] == "human"
    after = read_doc("task_001", root=root)
    assert after.meta.path.parent.name == "2_active"
    assert after.meta.skills == before.meta.skills


def _board_task(board: dict, task_id: str) -> dict:
    return next(
        item
        for column in board["tasks"].values()
        for item in column
        if item["id"] == task_id
    )


@pytest.fixture
def retry_board(dispatch_board, monkeypatch):
    base, root = dispatch_board
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_task("task_001", "human", root=root).ok
    return base, root


def test_retry_task_resumes_only_retryable_terminal_blockers(retry_board):
    from cascade.task.failure import fail_task

    base, root = retry_board
    fail_task("task_001", "forge connection timeout", root=root)

    _status, board = _get(f"{base}/api/board")
    recovery = _board_task(board, "task_001")["recovery"]
    assert recovery["phase"] == "terminal"
    assert recovery["reason"] == "transient_forge_failure"
    assert recovery["attempt_count"] >= 1
    assert recovery["owner"] is None
    assert recovery["affected"]["branch"] == "task/task_001"
    assert recovery["next_safe_step"].startswith("Retry the original Task execution")
    assert recovery["terminal_blocker"] == {"retryable": True}
    assert recovery["action"] == "retry"

    status, body = _post(f"{base}/api/retry_task", {"id": "task_001"})

    assert status == HTTPStatus.OK
    assert body["ok"] is True
    assert body["task_id"] == "task_001"
    _status, board = _get(f"{base}/api/board")
    resumed = _board_task(board, "task_001")
    # A fast background turn can finish before the board read. The durable
    # dispatch and attempt count prove the original execution was resumed.
    events, _ = read_events("task_001", 0, root=root)
    assert sum(event.type == "TaskDispatched" for event in events) == 2
    assert resumed["recovery"]["attempt_count"] >= 2
    assert resumed["recovery"]["action"] == "none"


def test_retry_task_does_not_bypass_permission_blockers(retry_board):
    from cascade.task.failure import fail_task

    base, root = retry_board
    fail_task("task_001", "permission denied by forge", root=root)

    _status, board = _get(f"{base}/api/board")
    recovery = _board_task(board, "task_001")["recovery"]
    assert recovery["phase"] == "terminal"
    assert recovery["reason"] == "permission_refused"
    assert recovery["terminal_blocker"] == {"retryable": False}
    assert recovery["action"] == "permission"
    assert "retry cannot bypass" in recovery["next_safe_step"]

    status, body = _post(f"{base}/api/retry_task", {"id": "task_001"})

    assert status == HTTPStatus.OK
    assert body["ok"] is False
    assert body["reason"] == "not_retryable"
    assert body["recovery"]["next_safe_step"].startswith("Resolve the required permission")
    assert read_doc("task_001", root=root).meta.status == "blocked"


def test_concurrent_retry_requests_resume_once_and_board_converges(retry_board):
    from cascade.task.failure import fail_task

    base, root = retry_board
    fail_task("task_001", "forge unavailable", root=root)

    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(
                lambda _unused: _post(f"{base}/api/retry_task", {"id": "task_001"}),
                range(4),
            )
        )

    assert all(status == HTTPStatus.OK for status, _body in responses)
    assert sum(body["ok"] is True for _status, body in responses) == 1
    assert all(
        body["ok"] or body["reason"] == "not_retryable"
        for _status, body in responses
    )
    _status, board = _get(f"{base}/api/board")
    task = _board_task(board, "task_001")
    events, _ = read_events("task_001", 0, root=root)
    assert sum(event.type == "TaskDispatched" for event in events) == 2
    assert task["recovery"]["attempt_count"] >= 2
    assert task["recovery"]["action"] == "none"


def test_dispatch_refusal_unmet_deps_still_200(dispatch_board):
    base, root = dispatch_board
    approve_board_feature(root, "feat_002")
    status, body = _post(f"{base}/api/dispatch_feature", {"id": "feat_002"})
    assert status == HTTPStatus.OK
    assert body["ok"] is False
    assert body["reason"] == "dependency_unmet"
    assert body["event"] is None
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"


def test_dispatch_feature_refused_open_blocking_comment(dispatch_board):
    base, root = dispatch_board
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    cmt_id = comment(
        "epic_001",
        "Scope",
        "Block dispatch",
        blocking=True,
        author="human",
        blocks=["feat_001"],
        root=root,
    )
    status, body = _post(f"{base}/api/dispatch_feature", {"id": "feat_001"})
    assert status == HTTPStatus.OK
    assert body["ok"] is False
    assert cmt_id in body["reason"]
    assert "/plan/epic_001#plan-comments" in body["reason"]
    assert body["event"] is None
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"


def test_bad_request_invalid_json_and_missing_id(dispatch_board):
    base, _root = dispatch_board
    code, err = _post_expect_error(f"{base}/api/dispatch_task", raw=b"not-json")
    assert code == HTTPStatus.BAD_REQUEST
    assert "error" in err

    code, err = _post_expect_error(f"{base}/api/dispatch_task", {})
    assert code == HTTPStatus.BAD_REQUEST
    assert err["error"] == "missing id"


def _initial_commit(root: Path) -> None:
    subprocess.run(
        ["git", "config", "init.defaultBranch", "main"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    (root / "README.md").write_text("board\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)


def _commit_in_worktree(worktree: Path, rel: str, content: str, message: str) -> None:
    path = worktree / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", rel], cwd=worktree, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", message], cwd=worktree, check=True, capture_output=True)


@pytest.fixture
def merge_server(tmp_path):
    clear_hooks()
    clear_task_runs()
    root = make_repo(tmp_path, parallelism=4)
    _initial_commit(root)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="active", parent="epic_001")
    add_doc(root, id="task_001", title="Task one", tier="task", status="active", parent="feat_001")
    from cascade.workspace.integration_worktree import ensure_integration_worktree, integration_branch

    feat_branch = integration_branch("feature", "feat_001")
    ensure_integration_worktree(
        "feature", "feat_001", branch=feat_branch, base_ref="HEAD", trunk=root
    )
    run = create_task_worktree(
        "task_001", root=root, parent_rev=None, skills=[], base_ref=feat_branch
    )
    _commit_in_worktree(run.worktree, "feature.txt", "task work\n", "task commit")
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
        clear_hooks()
        clear_task_runs()


def test_merge_task_branch_refused_open_blocking_comment(merge_server):
    base, root = merge_server
    cmt_id = comment(
        "feat_001",
        "Scope",
        "Block merge",
        blocking=True,
        author="human",
        root=root,
    )
    code, body = _post_expect_error(f"{base}/api/merge_task_branch", {"id": "task_001"})
    assert code == HTTPStatus.BAD_REQUEST
    assert body["ok"] is False
    assert cmt_id in body["reason"]
    assert "/plan/feat_001#plan-comments" in body["reason"]
    assert read_doc("task_001", root=root).meta.status == "active"


def test_merge_task_branch_success_200(merge_server):
    base, root = merge_server
    status, body = _post(f"{base}/api/merge_task_branch", {"id": "task_001"})
    assert status == HTTPStatus.OK
    assert body["ok"] is True
    assert body["task_id"] == "task_001"
    assert body["branch"] == "task/task_001"
    assert body["merge_sha"]
    task = read_doc_resolved("task_001", root=root)
    assert task.meta.status == "completed"
    assert task.meta.path.parent.name == "3_completed"

    feature_events, _ = read_events("feat_001", 0, root=root)
    merged = [event for event in feature_events if event.type == "TaskMerged"]
    assert len(merged) == 1
    assert merged[0].payload == {
        "task_id": "task_001",
        "branch": "task/task_001",
        "merge_sha": body["merge_sha"],
        "target_branch": "feat/feat_001",
    }

    war_events, _ = read_events("war_room", 0, root=root)
    toasts = [
        event
        for event in war_events
        if event.type == "Toast" and event.payload.get("kind") == "task_merged"
    ]
    assert len(toasts) == 1
    assert toasts[0].payload["id"] == "task_001"


@pytest.fixture
def merge_rollup_server(tmp_path, monkeypatch):
    clear_hooks()
    clear_task_runs()
    root = make_repo(tmp_path, parallelism=4)
    _initial_commit(root)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="ready_to_plan")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
        children=["task_001"],
    )
    add_doc(root, id="task_001", title="Task one", tier="task", parent="feat_001")
    configure_dispatch_provider(monkeypatch, root)
    write_closeout("feat_001", "All tasks merged; feature complete.", root=root)
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_task("task_001", "human", root=root).ok
    run = create_task_worktree(
        "task_001", root=root, parent_rev=None, skills=[], base_ref="feat/feat_001"
    )
    _commit_in_worktree(run.worktree, "feature.txt", "task work\n", "task commit")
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
        clear_hooks()
        clear_task_runs()


def test_merge_task_branch_rollup_completes_feature_and_surfaces_epic_close(merge_rollup_server):
    base, root = merge_rollup_server
    reset_epic_close_prompt_surfaces()
    status, body = _post(f"{base}/api/merge_task_branch", {"id": "task_001"})
    assert status == HTTPStatus.OK
    assert body["ok"] is True

    feature = read_doc_resolved("feat_001", root=root)
    assert feature.meta.status == "completed"
    assert feature.meta.path.parent.name == "3_completed"

    from cascade.workspace.integration_worktree import get_integration_worktree, merged_board_readonly
    epic = get_integration_worktree(root, "epic", "epic_001")
    assert read_doc("feat_001", root=epic.path).meta.status == "completed"
    assert merged_board_readonly(root).by_id["feat_001"].status == "completed"

    epic_events, _ = read_events("epic_001", 0, root=root)
    assert any(event.type == "FeatureCompleted" for event in epic_events)

    war_events, _ = read_events("war_room", 0, root=root)
    epic_toasts = [
        event
        for event in war_events
        if event.type == "Toast" and event.payload.get("kind") == "epic_ready_to_close"
    ]
    assert len(epic_toasts) == 1
    assert epic_toasts[0].payload["epic_id"] == "epic_001"


def test_merge_task_branch_conflict_409_leaves_task_active(merge_server):
    base, root = merge_server
    run = get_task_run("task_001")
    assert run is not None
    rel = "conflict.txt"
    _commit_in_worktree(run.worktree, rel, "from task branch\n", "task side")

    from cascade.workspace.integration_worktree import integration_worktree_path

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    path = feat_wt / rel
    path.write_text("from feature line\n", encoding="utf-8")
    subprocess.run(["git", "add", rel], cwd=feat_wt, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "feature line change"],
        cwd=feat_wt,
        check=True,
        capture_output=True,
    )

    code, body = _post_expect_error(f"{base}/api/merge_task_branch", {"id": "task_001"})
    assert code == HTTPStatus.CONFLICT
    assert body["ok"] is False
    assert body["reason"] == "branch_conflict"

    task = read_doc("task_001", root=root)
    assert task.meta.status == "active"
    assert task.meta.path.parent.name == "2_active"

    feature_events, _ = read_events("feat_001", 0, root=root)
    assert not any(event.type == "TaskMerged" for event in feature_events)


def test_merge_task_branch_unknown_task_404(merge_server):
    base, _root = merge_server
    code, body = _post_expect_error(f"{base}/api/merge_task_branch", {"id": "task_nope"})
    assert code == HTTPStatus.NOT_FOUND
    assert body["ok"] is False
    assert body["reason"] == "task_not_found"


def test_merge_task_branch_missing_branch_400(tmp_path):
    root = make_repo(tmp_path / "no_branch", parallelism=4)
    _initial_commit(root)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="active", parent="epic_001")
    add_doc(root, id="task_099", title="No branch", tier="task", status="active", parent="feat_001")
    from cascade.workspace.integration_worktree import ensure_integration_worktree, integration_branch

    feat_branch = integration_branch("feature", "feat_001")
    ensure_integration_worktree(
        "feature", "feat_001", branch=feat_branch, base_ref="HEAD", trunk=root
    )
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        code, body = _post_expect_error(f"{base}/api/merge_task_branch", {"id": "task_099"})
        assert code == HTTPStatus.BAD_REQUEST
        assert body["ok"] is False
        assert body["reason"] == "branch_missing"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_confirm_epic_complete_success_and_refusal(dispatch_board, tmp_path):
    base, _root = dispatch_board
    ready_root = make_repo(tmp_path / "ready", git=False)
    add_doc(ready_root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        ready_root,
        id="feat_001",
        title="One",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        ready_root,
        id="feat_002",
        title="Two",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    port = _free_port()
    server = serve(root=ready_root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    ready_base = f"http://127.0.0.1:{port}"
    try:
        reset_epic_close_prompt_surfaces()
        code, body = _post(f"{ready_base}/api/confirm_epic_complete", {"id": "epic_002"})
        assert code == HTTPStatus.OK
        assert body["ok"] is False
        assert body["reason"] == "not_ready"

        status, ok_body = _post(
            f"{ready_base}/api/confirm_epic_complete",
            {"id": "epic_001", "by": "boss"},
        )
        assert status == HTTPStatus.OK
        assert ok_body.pop("delivery")["accepted_merge"]["state"] == "pending"
        assert ok_body == {
            "ok": True,
            "epic_id": "epic_001",
            "close_stage": "completed",
            "review_url": None,
            "source_branch": None,
            "target_branch": None,
            "forge_state": "unknown",
            "blocker": None,
        }
        assert read_doc("epic_001", root=ready_root).meta.status == "completed"

        war_events, _ = read_events("war_room", 0, root=ready_root)
        completed = [event for event in war_events if event.type == "EpicCompleted"]
        assert len(completed) == 1
        assert completed[0].payload == {"epic_id": "epic_001"}
        assert completed[0].dest == "war_room"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    code, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})
    assert code == HTTPStatus.OK
    assert body["ok"] is False
    assert body["reason"] == "child_features_incomplete"
    assert body["blocker_ids"] == ["feat_001", "feat_002", "feat_004"]


def test_confirm_epic_complete_reports_open_comment_blocker(dispatch_board):
    base, root = dispatch_board
    move_doc("feat_001", "completed", root=root)
    move_doc("feat_002", "completed", root=root)
    move_doc("feat_004", "completed", root=root)
    comment_id = comment(
        "epic_001", "Scope", "Please settle this first.", author="human", root=root
    )

    status, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})

    assert status == HTTPStatus.OK
    assert body == {
        "ok": False,
        "reason": "open_human_comments",
        "epic_id": "epic_001",
        "blocker_ids": [comment_id],
        "plan_url": "/plan/epic_001#plan-comments",
    }


def test_confirm_epic_complete_surfaces_single_attempt_failure(
    dispatch_board, monkeypatch
):
    base, root = dispatch_board

    def slow_failure(*_args, **_kwargs):
        time.sleep(0.1)
        return EpicCompleteResult(ok=False, reason="merge_conflict")

    monkeypatch.setattr("cascade.war_room.server.REQUEST_DEADLINE_S", 0.05)
    monkeypatch.setattr("cascade.war_room.server.EPIC_CLOSE_DEADLINE_S", 0.5)
    with patch(
        "cascade.war_room.server.confirm_epic_complete_result",
        side_effect=slow_failure,
    ) as complete:
        code, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})

    assert code == HTTPStatus.OK
    assert body == {
        "ok": False,
        "reason": "merge_conflict",
        "epic_id": "epic_001",
        "conflict_paths": [],
        "merge_aborted": True,
        "guidance": (
            "Resolve the listed conflicts between the epic branch and product trunk, "
            "then retry."
        ),
    }
    complete.assert_called_once_with("epic_001", "human", root=root)


def test_confirm_epic_complete_names_dirty_product_trunk(dispatch_board):
    base, root = dispatch_board
    with patch(
        "cascade.war_room.server.confirm_epic_complete_result",
        return_value=EpicCompleteResult(ok=False, reason="local_changes"),
    ):
        code, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})

    assert code == HTTPStatus.OK
    assert body["reason"] == "local_changes"
    assert body["guidance"] == (
        "Commit, stash, or remove local changes (including untracked files) "
        "in the product trunk checkout, then retry."
    )


def test_confirm_epic_complete_returns_closeout_review(dispatch_board):
    base, root = dispatch_board
    review_url = "https://github.example/pull/42"
    with patch(
        "cascade.war_room.server.confirm_epic_complete_result",
        return_value=EpicCompleteResult(
            ok=False, reason="pending_close_review", review_url=review_url
        ),
    ):
        code, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})

    assert code == HTTPStatus.OK
    assert body == {
        "ok": False,
        "reason": "pending_close_review",
        "epic_id": "epic_001",
        "review_url": review_url,
    }


def test_confirm_epic_complete_serializes_canonical_blocked_review(dispatch_board):
    from cascade.review import EpicCloseBlocker

    base, root = dispatch_board
    review_url = "https://github.example/pull/42"
    blocker = EpicCloseBlocker(
        code="review_lookup_failed",
        message="Retry after restoring forge connectivity.",
        retryable=True,
    )
    with patch(
        "cascade.war_room.server.confirm_epic_complete_result",
        return_value=EpicCompleteResult(
            ok=False,
            reason="pending_epic_review",
            review_url=review_url,
            close_stage="blocked",
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="unknown",
            blocker=blocker,
        ),
    ):
        code, body = _post(f"{base}/api/confirm_epic_complete", {"id": "epic_001"})

    assert code == HTTPStatus.OK
    assert body.pop("delivery")["accepted_merge"]["state"] == "pending"
    assert body == {
        "ok": False,
        "reason": "pending_epic_review",
        "epic_id": "epic_001",
        "close_stage": "blocked",
        "review_url": review_url,
        "source_branch": "epic/epic_001",
        "target_branch": "main",
        "forge_state": "unknown",
        "blocker": {
            "code": "review_lookup_failed",
            "message": "Retry after restoring forge connectivity.",
            "retryable": True,
        },
    }


def test_boss_drain_appends_without_dispatch(dispatch_board):
    base, root = dispatch_board
    with patch("cascade.boss.orders.dispatch_task") as mock_task:
        status, body = _post(f"{base}/api/boss_drain", {"feature_id": "feat_001"})
        assert status == HTTPStatus.ACCEPTED
        assert body["ok"] is True
        assert body["event"]["type"] == "BossDrainRequested"
        assert body["event"]["payload"] == {"feature_id": "feat_001", "by": "human"}
        mock_task.assert_not_called()
    queued, _offset = read_events("boss", 0, root=root)
    assert len(queued) == 1
    assert queued[0].type == "BossDrainRequested"


def test_get_boss_view_and_orphans(dispatch_board):
    base, root = dispatch_board
    approve_board_feature(root, "feat_001")
    status, body = _get(f"{base}/api/boss_view")
    assert status == HTTPStatus.OK
    assert "slots_free" in body
    assert "dispatchable_features" in body
    assert "dispatchable_tasks" in body
    assert "failed_tasks" in body
    assert "feat_001" in body["dispatchable_features"]
    assert "task_001" in body["dispatchable_tasks"]

    status, orphans_body = _get(f"{base}/api/orphans")
    assert status == HTTPStatus.OK
    assert orphans_body["orphans"] == []

    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_task("task_001", "human", root=root).ok
    blocked = read_doc("task_001", root=root)
    blocked.meta.status = "blocked"
    from cascade.board.store import write_doc

    write_doc(blocked, root=root)
    status, view = _get(f"{base}/api/boss_view")
    assert status == HTTPStatus.OK
    assert "task_001" in view["failed_tasks"]


def _write_unvalidated_orphan(root: Path, doc: WorkDoc) -> None:
    path = doc.meta.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_doc(doc), encoding="utf-8")


def test_orphans_lists_feature_without_parent(tmp_path):
    root = make_repo(tmp_path, git=False)
    column = column_for_status("active")
    orphan = WorkDoc(
        meta=WorkMeta(
            id="feat_099",
            title="Lonely feature",
            tier="feature",
            status="active",
            parent=None,
            children=[],
            depends_on=[],
            owners=["tester"],
            skills=[],
            parent_rev=None,
            created=date(2026, 10, 9),
            updated=date(2026, 10, 9),
            path=root / column_dir("feature", column) / f"feat_099_{slugify('Lonely feature')}.md",
        ),
        body=FEATURE_BODY,
    )
    _write_unvalidated_orphan(root, orphan)
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        status, body = _get(f"{base}/api/orphans")
        assert status == HTTPStatus.OK
        assert len(body["orphans"]) == 1
        record = body["orphans"][0]
        assert record["kind"] == "feature_without_parent"
        assert record["work_id"] == "feat_099"
        assert "feat_099" in record["message"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_ask_boss_dispatch_appends_event_without_move(dispatch_board):
    base, root = dispatch_board
    before = read_doc("feat_001", root=root)
    status, body = _post(
        f"{base}/api/ask_boss_dispatch",
        {"kind": "feature", "id": "feat_001", "by": "boss"},
    )
    assert status == HTTPStatus.ACCEPTED
    assert body["ok"] is True
    assert body["event"]["type"] == "BossDispatchRequested"
    assert body["event"]["dest"] == "boss"
    assert body["event"]["payload"] == {"kind": "feature", "id": "feat_001", "by": "human"}
    after = read_doc("feat_001", root=root)
    assert after.meta.path == before.meta.path
    queued, _offset = read_events("boss", 0, root=root)
    assert len(queued) == 1
    assert queued[0].type == "BossDispatchRequested"


def test_ask_boss_invalid_kind(dispatch_board):
    base, _root = dispatch_board
    code, err = _post_expect_error(
        f"{base}/api/ask_boss_dispatch",
        {"kind": "epic", "id": "epic_001"},
    )
    assert code == HTTPStatus.BAD_REQUEST
    assert err["error"] == "invalid kind"


def test_non_post_route_still_method_not_allowed(dispatch_board):
    base, _root = dispatch_board
    req = urllib.request.Request(f"{base}/api/board", method="POST", data=b"{}")
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(req)
    assert exc_info.value.code == HTTPStatus.METHOD_NOT_ALLOWED


def test_interrupted_local_feature_close_retries_terminal_delivery(merge_rollup_server, monkeypatch):
    from cascade.boss import merge
    from cascade.completion_reconcile import reconcile_completion_with_prompts
    from cascade.workspace.integration_worktree import merged_board_readonly

    base, root = merge_rollup_server
    original = merge.merge_feature_branch
    attempts = []

    def interrupt_second_merge(feature_id, *, root):
        attempts.append(feature_id)
        if len(attempts) == 2:
            return merge.MergeResult(ok=False, reason="busy")
        return original(feature_id, root=root)

    monkeypatch.setattr(merge, "merge_feature_branch", interrupt_second_merge)
    _, result = _post(base + "/api/merge_task_branch", {"id": "task_001"})
    assert result["ok"] and len(attempts) == 2
    assert not any(e.type == "FeatureCompleted" for e in read_events("epic_001", 0, root=root)[0])
    reconcile_completion_with_prompts(root=root)
    assert merged_board_readonly(root).by_id["feat_001"].status == "completed"
    assert sum(e.type == "FeatureCompleted" for e in read_events("epic_001", 0, root=root)[0]) == 1


def test_automated_tasks_cannot_be_merged_from_the_card(merge_server):
    from cascade.war_room.serialize import board_view_from_index
    from cascade.workspace.integration_worktree import merged_board

    base, root = merge_server
    with (root / "cascade.toml").open("a") as config:
        config.write("\n[automation]\nenabled = true\n")
    view = board_view_from_index(merged_board(root), root=root)
    assert view["tasks"]["2_active"][0]["automatic_delivery"]
    code, body = _post_expect_error(f"{base}/api/merge_task_branch", {"id": "task_001"})
    assert code == HTTPStatus.CONFLICT
    assert body["reason"] == "automatic_task_delivery"
    assert read_doc("task_001", root=root).meta.status == "active"
