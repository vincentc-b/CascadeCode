"""Stored team obligations and operator trunk evidence through the real HTTP route."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import subprocess
import threading

import pytest

from cascade.review import EpicCloseBlocker, EpicReviewSnapshot, persist_epic_review_snapshot
from cascade.task.action_recovery import _path
from cascade.watchdog.team_delivery import reconcile_owner_delivery
from cascade.war_room.human_auth import LocalHumanIdentityVerifier
from cascade.war_room.server import serve
from cascade.workspace.branch_synchronization import inspect_operator_trunk
from tests.support import add_doc, commit_board, make_repo
from tests.watchdog.test_team_delivery_check import delivery
from tests.war_room.test_open_reviews_api import _free_port, _get_json, _post_json

AUTH = "team-recheck-session"


@contextmanager
def server_for(root):
    server = serve(root=root, host="127.0.0.1", port=_free_port(),
                   human_identity_verifier=LocalHumanIdentityVerifier("local:operator", AUTH))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


def _row(base, owner):
    data = _get_json(base + "/api/open-reviews")[1]
    assert not data["reviews"]
    return next(row for row in data["team_checks"] if row["id"] == owner)


def test_actual_owner_receipts_passive_and_independently_verified(delivery, monkeypatch):
    root, owner, tier, entry, state, consume = delivery
    from cascade.watchdog import team_delivery
    from cascade.watchdog.events import read_events
    from cascade.agent import adapter
    from cascade.workspace import kickoff
    (root / "cascade.toml").write_text("[automation]\nenabled = true\npoll_seconds = 37\n")
    # This test exercises actual action admission, queue consumption and the
    # independent postcheck receipt; only the architecture verifier is scripted.
    common = reconcile_owner_delivery(root, owner)
    assert common["outcome"] == "actionable_failure"
    ledger = _path(root)
    before = ledger.read_bytes()
    with server_for(root) as base:
        with monkeypatch.context() as guard:
            def forbidden(*args, **kwargs):
                pytest.fail("passive GET attempted observation, provider, dispatch or write")
            for module, name in ((team_delivery, "_observe"), (team_delivery, "_persist"),
                                 (kickoff, "_queue_offset"), (adapter, "probe_provider"),
                                 (kickoff, "graph_turn_owner_is_live"),
                                 (subprocess, "run"), (subprocess, "check_output")):
                guard.setattr(module, name, forbidden)
            for _ in range(3):
                check = _row(base, owner)["periodic_check"]
                assert check["material_generation"] == common["material_generation"]
                assert check["classification"] == "owner_failure"
                assert check["request"]["generation"] == common["material_generation"]
                assert check["restoration"]["state"] == "pending"
                assert check["cadence_seconds"] == 37
                assert check["schedule_enabled"] is True
            assert ledger.read_bytes() == before
        _, end = read_events(owner, 0, root=root)
        consume(end)
        state["receipt"] = True
        reconcile_owner_delivery(root, owner)
        check = _row(base, owner)["periodic_check"]
        assert check["outcome"] == "healthy"
        assert check["restoration"]["state"] == "restored"
        assert check["restoration"]["delivery_verified"] is False


def test_team_recheck_auth_and_concurrent_generation(delivery, monkeypatch):
    root, owner, _, _, _, _ = delivery
    from cascade.watchdog import team_delivery
    common = reconcile_owner_delivery(root, owner)
    assert common["outcome"] == "actionable_failure"
    real = team_delivery.reconcile_owner_delivery
    calls = []
    entered, release = threading.Event(), threading.Event()
    def reconcile(*args, **kwargs):
        calls.append(args[1])
        entered.set()
        assert release.wait(10)
        return real(*args, **kwargs)
    monkeypatch.setattr(team_delivery, "reconcile_owner_delivery", reconcile)
    with server_for(root) as base:
        url = base + "/api/open-reviews/recheck"
        token = _row(base, owner)["periodic_check"]["recheck_token"]
        body = {"work_id": owner, "recheck_token": token}
        assert _post_json(url, body)[0] == 401
        assert _post_json(url, {**body, "scope": "arbitrary"}, token=AUTH)[0] == 400
        assert _post_json(url, {**body, "recheck_token": "team:" + "f" * 64}, token=AUTH)[1]["outcome"] == "refused"
        assert _post_json(url, {**body, "work_id": "epic_999"}, token=AUTH)[1]["outcome"] == "refused"
        assert not calls
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(_post_json, url, body, token=AUTH)
            assert entered.wait(10)
            second = pool.submit(_post_json, url, body, token=AUTH)
            release.set()
            assert first.result()[1]["outcome"] == "actionable_failure"
            assert second.result()[1]["outcome"] == "refused"
        assert len(calls) == 1
        assert _row(base, owner)["periodic_check"]["recheck_token"] != token
        assert _post_json(url, body, token=AUTH)[1]["outcome"] == "refused"
        assert len(calls) == 1


def test_missing_expired_malformed_and_oversized(delivery):
    root, owner, *_ = delivery
    with server_for(root) as base:
        assert _row(base, owner)["periodic_check"]["outcome"] == "unavailable"
        reconcile_owner_delivery(root, owner)
        ledger = _path(root)
        good = json.loads(ledger.read_bytes())
        row = good["periodic_team_checks"][owner]
        observation = row["observation"]
        now = datetime.now(timezone.utc)
        observation.update(observed_at=(now - timedelta(minutes=4)).isoformat(),
                           next_check_at=(now - timedelta(minutes=3)).isoformat(),
                           fresh_until=(now - timedelta(minutes=3)).isoformat())
        ledger.write_text(json.dumps(good))
        assert _row(base, owner)["periodic_check"]["freshness"] == "stale"
        observation["fresh_until"] = "broken"
        ledger.write_text(json.dumps(good))
        check = _row(base, owner)["periodic_check"]
        assert check["outcome"] == "unavailable" and "recheck_token" not in check
        ledger.write_text(json.dumps({**good, "oversized": "x" * (1024 * 1024)}))
        check = _row(base, owner)["periodic_check"]
        assert check["outcome"] == "unavailable" and "recheck_token" not in check


def test_real_mixed_trunk_persisted_remote_acceptance_separate(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", tier="epic", title="Closing", status="active")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    commit_board(root)
    from cascade.workspace.integration_worktree import create_integration_worktree
    create_integration_worktree("epic", "epic_001", branch="epic/epic_001", base_ref="main", trunk=root)
    def git(cwd, *args):
        return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "--bare", str(remote))
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "origin", "main")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-b", "main", str(remote), str(clone))
    git(clone, "config", "user.name", "Test")
    git(clone, "config", "user.email", "test@example.test")
    (clone / "remote.txt").write_text("landed")
    git(clone, "add", "remote.txt")
    git(clone, "commit", "-m", "remote accepted")
    git(clone, "push", "origin", "main")
    accepted = git(clone, "rev-parse", "HEAD")
    (root / "local.txt").write_text("operator commit")
    git(root, "add", "local.txt")
    git(root, "commit", "-m", "local-only")
    for i in range(25):
        (root / f"dirty-{i:02}.txt").write_text("preserve")
    inspection = inspect_operator_trunk(root=root, accepted_sha=accepted)
    assert inspection.ownership == "unknown" and inspection.omitted_paths > 0
    assert persist_epic_review_snapshot("epic_001", EpicReviewSnapshot(
        stage="blocked", forge_state="merged", source_branch="epic/epic_001",
        target_branch="main", accepted_merge_sha=accepted, observed_target_sha=accepted,
        blocker=EpicCloseBlocker("trunk_sync_dirty_checkout", inspection.prerequisite,
                                 True, "operator", inspection.prerequisite),
        sync_receipt={"ok": False, "inspection": inspection.receipt(), "reason": inspection.reason},
    ), root=root)
    assert reconcile_owner_delivery(root, "epic_001")["reason"] == "operator_trunk_reconciliation_required"
    with server_for(root) as base:
        before = git(root, "status", "--porcelain")
        with monkeypatch.context() as guard:
            guard.setattr(subprocess, "run", lambda *a, **k: pytest.fail("GET called Git"))
            row = _row(base, "epic_001")
            assert row["periodic_check"]["classification"] == "operator_prerequisite"
            delivery = row["post_merge_delivery"]
        assert delivery["accepted_merge"]["state"] == "accepted"
        assert delivery["accepted_merge"]["merge_sha"] == accepted
        sync = delivery["trunk_sync"]
        assert sync["state"] == "failed"
        proof = sync["inspection"]
        assert proof["local_sha"] == inspection.local_sha and proof["remote_sha"] == accepted
        assert proof["ancestry"] == "diverged" and proof["ownership"] == "unknown"
        assert proof["current_branch"] == "main" and proof["owner"] == "operator"
        assert len(proof["paths"]) == 20 and proof["omitted_paths"] == inspection.omitted_paths
        assert proof["prerequisite"] == inspection.prerequisite
        assert git(root, "status", "--porcelain") == before
        from cascade.review import _state_path
        registry = _state_path(root)
        raw = json.loads(registry.read_bytes())
        raw["epic_001"]["sync_receipt"]["inspection"]["paths"] = [["??", "x" * (40 * 1024)]]
        registry.write_text(json.dumps(raw))
        delivery = _row(base, "epic_001")["post_merge_delivery"]
        assert delivery["accepted_merge"]["state"] == "accepted"
        assert delivery["trunk_sync"]["state"] == "unavailable"
        assert delivery["verified_closure"]["verified"] is False
        raw["epic_001"]["sync_receipt"]["inspection"] = {**inspection.receipt(), "remote_sha": "f" * 40}
        registry.write_text(json.dumps(raw))
        delivery = _row(base, "epic_001")["post_merge_delivery"]
        assert delivery["accepted_merge"]["state"] == "accepted"
        assert delivery["trunk_sync"]["state"] == "stale"
        assert delivery["trunk_sync"]["inspection"]["remote_sha"] == "f" * 40


def test_team_dashboard_source_contract():
    import ast
    from pathlib import Path
    from cascade.workspace.c4_source import validate_c4_workspace

    root = Path(__file__).resolve().parents[2]
    workspace = next((root / "architecture").glob("target-*"))
    contract = validate_c4_workspace(workspace)
    model = (workspace / "model.dsl").read_text()
    views = (workspace / "views.dsl").read_text()
    for key, symbol, filename, component in (
        ("code_http_team_recheck", "recheck_team_delivery", "team_checks.py", "war-room-http"),
        ("code_dashboard_team_checks", "team_delivery_views", "team_checks.py", "dashboard"),
        ("code_dashboard_team_projection", "_team_check", "team_checks.py", "dashboard"),
        ("code_dashboard_trunk_inspection", "trunk_inspection_projection", "serialize.py", "dashboard"),
        ("code_dashboard_team_check_ui", "renderTeamCheckCard", "static/open_reviews_pane.js", "dashboard"),
    ):
        assert key in {e.dsl_identifier for e in contract.elements}
        block = model.split(f"{key} = element ", 1)[1].split("\n}", 1)[0]
        assert f'"cascade.parent" "element.component.{component}"' in block
        assert f'"cascade.sourcePath" "cascade/war_room/{filename}"' in block
        assert f'"cascade.sourceSymbol" "{symbol}"' in block
        source = (root / "cascade/war_room" / filename).read_text()
        assert f"include {key}" in views.split(f'custom "cascade-{component}-code" {{', 1)[1].split("\n}", 1)[0]
        if filename.endswith(".py"):
            assert any(isinstance(node, ast.FunctionDef) and node.name == symbol for node in ast.parse(source).body)
        else:
            assert f"function {symbol}(" in source


def test_team_row_limit_and_unobserved_owners(tmp_path):
    root = make_repo(tmp_path, git=False)
    for index in range(1, 103):
        add_doc(root, id=f"epic_{index:03}", tier="epic", title="Active", status="active")
    with server_for(root) as base:
        payload = _get_json(base + "/api/open-reviews")[1]
        assert len(payload["team_checks"]) == 100
        assert payload["team_checks_omitted"] == 2
        assert [row["id"] for row in payload["team_checks"]] == [f"epic_{i:03}" for i in range(1, 101)]
        assert all(row["periodic_check"]["outcome"] == "unavailable" for row in payload["team_checks"])
