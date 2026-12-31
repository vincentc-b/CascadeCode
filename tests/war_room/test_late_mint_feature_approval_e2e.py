"""Real-browser proof for receipt-backed, deferred Feature dispatch."""

from __future__ import annotations

import json
import subprocess
import threading
import time
from http import HTTPStatus
from pathlib import Path

import pytest

from cascade.approvals import canonical_feature_approval_state, feature_approved
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from tests.support import approve_epic_plan_when_ready
from cascade.automation import reconcile_approval_dispatch, reset_automation_memory
from cascade.board.store import move_doc, read_doc
from cascade.epic.checkout import epic_checkout_root
from cascade.task.execution import execution_view
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.war_room.server import serve
from cascade.watchdog import activate_epic, dispatch_feature, read_events
from cascade.workspace.integration_worktree import get_integration_worktree
from cascade.workspace.kickoff import install_kickoff, wait_for_background_kickoffs
from tests.support import add_doc, commit_board, make_repo
from tests.war_room.test_board_feature_readiness import _feature_row, _has_blocker
from tests.war_room.test_dispatch_routes import _get, _post
from tests.war_room.test_http_read import _free_port


@pytest.fixture(autouse=True)
def supported_inventory(compatible_provider_cli, monkeypatch: pytest.MonkeyPatch) -> None:
    now = time.time()
    inventory = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(DiscoveredModel(id="offered", display_name="Offered"),),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 300, 300),
    )
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory
    )


def _select_supported(root: Path, work_id: str) -> None:
    doc = read_doc(work_id, root=root)
    roles = {
        "epic": (
            "epic_manager",
            "epic_architect",
            "feature_lead",
            "feature_architect",
            "swe",
        ),
        "feature": ("feature_lead", "feature_architect", "swe"),
        "task": ("swe",),
    }[doc.meta.tier]
    doc.meta.provider = "codex"
    doc.meta.models = {role: "offered" for role in roles}
    from cascade.board.store import write_doc

    write_doc(doc, root=root)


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


def _enable_automation(root: Path) -> None:
    root.joinpath("cascade.toml").write_text(
        "[automation]\nenabled = true\n",
        encoding="utf-8",
    )


def _ready_to_plan_events(feature_id: str, *, root: Path) -> list[object]:
    events, _ = read_events(feature_id, 0, root=root)
    return [event for event in events if event.type == "FeatureReadyToPlan"]


def _task_dispatch_events(task_id: str, *, root: Path) -> list[object]:
    events, _ = read_events(task_id, 0, root=root)
    return [event for event in events if event.type == "TaskDispatched"]


def _approve_initial_epic_plan(
    root: Path,
    *,
    epic_id: str = "epic_001",
    feature_id: str = "feat_001",
) -> None:
    add_doc(root, id=epic_id, title="Active epic", tier="epic", status="ready_to_plan")
    add_doc(root, id=feature_id, title="Initial child", tier="feature", parent=epic_id)
    _select_supported(root, epic_id)
    _select_supported(root, feature_id)
    commit_board(root)
    assert activate_epic(epic_id, "human", root=root).ok
    approve_epic_plan_when_ready(epic_id, root=root)
    assert feature_approved(feature_id, root=root)
    reset_automation_memory()


def _start_war_room(root: Path) -> tuple[str, object, threading.Thread]:
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return f"http://127.0.0.1:{port}", server, thread


def _shutdown(server, thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_late_minted_feature_approval_and_single_dispatch_e2e(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    playwright = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)

    kickoff_work_ids: list[str] = []

    def stub_run_kickoff(reason, repo):  # type: ignore[no-untyped-def]
        kickoff_work_ids.append(reason.work_id)

    monkeypatch.setattr("cascade.workspace.kickoff._run_kickoff", stub_run_kickoff)

    late_ok_dispatches: list[str] = []
    real_dispatch = dispatch_feature

    def counting_dispatch(work_id: str, by: str, *, root=None):  # type: ignore[no-untyped-def]
        result = real_dispatch(work_id, by, root=root)
        if work_id == "feat_051_006" and result.ok:
            late_ok_dispatches.append(by)
        return result

    monkeypatch.setattr("cascade.automation.dispatch_feature", counting_dispatch)

    root = make_repo(tmp_path, git=True)
    _enable_automation(root)
    _initial_commit(root)
    _approve_initial_epic_plan(
        root, epic_id="epic_051", feature_id="feat_051_005"
    )
    assert read_doc("feat_051_005", root=root).meta.path.parent.name == "2_active"
    # Match mint_feature, which adds new scope to the live Epic checkout.
    checkout = epic_checkout_root("epic_051", trunk=root)
    add_doc(
        checkout,
        id="feat_051_006",
        title="Approved but deferred child",
        tier="feature",
        parent="epic_051",
        depends_on=["feat_051_005"],
        children=["task_051_006_001"],
    )
    add_doc(
        checkout,
        id="task_051_006_001",
        title="Must not start before the Feature",
        tier="task",
        parent="feat_051_006",
    )
    _select_supported(root, "feat_051_006")
    _select_supported(root, "task_051_006_001")
    commit_board(checkout)
    assert not feature_approved("feat_051_006", root=root)

    def task_phase():
        # Refused dispatches can leave diagnostics before a Task starts.
        return (execution_view("task_051_006_001", root=root) or {}).get("phase")

    review_context = {
        "owner_work_id": "feat_051_006",
        "target_repository_key": "target-fixture",
        "plan_revision": "a" * 40,
        "review_unit_id": "review-feat-051-006",
        "reviewed_tuple_digest": "b" * 64,
        "accepted_baseline_generation": 1,
    }

    def review_projection(_root, work_id, **_kwargs):  # type: ignore[no-untyped-def]
        return {
            "owner_work_id": work_id,
            "state": "ready",
            "approval_context": {**review_context, "owner_work_id": work_id},
            "views": [],
            "pagination": {"cursor": 0, "limit": 1, "total": 0, "next_cursor": None},
        }

    monkeypatch.setattr(
        "cascade.war_room.architecture_routes.review_projection", review_projection
    )

    base, server, thread = _start_war_room(root)
    install_kickoff(root)
    kickoff_work_ids.clear()
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            _shutdown(server, thread)
            pytest.skip(f"chromium is unavailable: {exc}")
        page = browser.new_page()
        approval_requests: list[str] = []
        page.on(
            "request",
            lambda request: approval_requests.append(request.url)
            if "/api/approve_feature" in request.url
            else None,
        )
        try:
            page.goto(base, wait_until="domcontentloaded")
            row = page.locator('.board-row[data-id="feat_051_006"]')
            row.wait_for(state="visible")
            row.get_by_role("button", name="Check approval readiness").click()
            approve = row.get_by_role("button", name="Approve feature")
            approve.wait_for()
            assert review_context["reviewed_tuple_digest"] in row.locator(
                ".feature-approval-scope"
            ).inner_text()
            approve.click()
            page.wait_for_function(
                """() => document.querySelector('.board-row[data-id="feat_051_006"] .feature-approval-feedback')
                  ?.textContent.includes('Approval approved')"""
            )
            assert len(approval_requests) == 1

            assert canonical_feature_approval_state(
                "feat_051_006", root=root
            ) == "approved"
            assert read_doc("feat_051_006", root=root).meta.path.parent.name == "1_backlog"
            assert len(_ready_to_plan_events("feat_051_006", root=root)) == 0
            assert len(_task_dispatch_events("task_051_006_001", root=root)) == 0
            assert task_phase() is None

            page.reload(wait_until="domcontentloaded")
            assert page.locator(
                '.board-row[data-id="feat_051_006"] button', has_text="Approve feature"
            ).count() == 0
            assert len(approval_requests) == 1

            _shutdown(server, thread)
            base, server, thread = _start_war_room(root)
            page.goto(base, wait_until="domcontentloaded")
            restarted = page.locator('.board-row[data-id="feat_051_006"]')
            restarted.wait_for(state="visible")
            assert restarted.locator(
                'button[data-feature-approval-action="feat_051_006"]'
            ).count() == 0
            _status, restarted_board = _get(f"{base}/api/board")
            assert _feature_row(restarted_board, "feat_051_006")["readiness"][
                "approval"
            ]["state"] == "approved"
            assert canonical_feature_approval_state(
                "feat_051_006", root=root
            ) == "approved"
            assert len(_ready_to_plan_events("feat_051_006", root=root)) == 0
            assert len(_task_dispatch_events("task_051_006_001", root=root)) == 0
            assert task_phase() is None

            move_doc("feat_051_005", "completed", root=root)
            commit_board(root, "complete and verify predecessor")
            outcomes = reconcile_approval_dispatch(root)
            assert outcomes["features"] == ["feat_051_006"], outcomes
            assert wait_for_background_kickoffs(timeout=15)

            assert len(approval_requests) == 1
            assert len(late_ok_dispatches) == 1
            assert len(_ready_to_plan_events("feat_051_006", root=root)) == 1
            assert len(_task_dispatch_events("task_051_006_001", root=root)) == 1
            assert task_phase() in {"queued", "running"}
            assert read_doc("feat_051_006", root=root).meta.path.parent.name == "2_active"
            assert get_integration_worktree(
                root, "feature", "feat_051_006"
            ) is not None

            repeated = reconcile_approval_dispatch(root)
            assert repeated == {"features": [], "tasks": []}
            assert len(late_ok_dispatches) == 1
            assert len(_ready_to_plan_events("feat_051_006", root=root)) == 1
            assert len(_task_dispatch_events("task_051_006_001", root=root)) == 1
            assert task_phase() in {"queued", "running"}
        finally:
            browser.close()
            _shutdown(server, thread)


def test_late_mint_approval_blocked_by_unmerged_dependency_sibling(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    playwright = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args: None)

    root = make_repo(tmp_path, git=True)
    _enable_automation(root)
    _initial_commit(root)
    _approve_initial_epic_plan(root)
    write_stacked_pr_enabled("epic_001", False, root=root)
    checkout = epic_checkout_root("epic_001", trunk=root)
    add_doc(
        checkout,
        id="feat_003",
        title="Open sibling",
        tier="feature",
        parent="epic_001",
    )
    commit_board(checkout, "mint predecessor")
    add_doc(
        checkout,
        id="feat_002",
        title="Late mint",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_003"],
    )
    _select_supported(root, "feat_002")
    commit_board(checkout)

    base, server, thread = _start_war_room(root)
    try:
        _status, board = _get(f"{base}/api/board")
        late_row = _feature_row(board, "feat_002")
        assert late_row["readiness"]["approved"] is False
        assert late_row["readiness"]["approval"]["state"] == "unapproved"
        assert late_row["readiness"]["approval"]["result"] == "approval_required"
        assert late_row["readiness"]["approval"]["eligibility"] == "eligible_waiting"
        assert late_row["readiness"]["approval"]["eligible"] is True
        assert late_row["readiness"]["approval"]["affected_work_ids"] == ["feat_003"]

        status, body = _post(f"{base}/api/approve_feature", {"id": "feat_002"})
        assert status == HTTPStatus.OK
        assert body["newly_approved"] is True
        assert body["approval_result"] == "approved"
        assert body["approval_state"] == "approved"
        assert body["execution_state"] == "waiting"
        assert body["dispatch_pending"] is True
        assert body["approval_explanation"]["code"] == "approval_saved_waiting"
        assert set(body["affected_work_ids"]) == {"feat_001", "feat_002", "feat_003"}
        assert feature_approved("feat_002", root=root)
        assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"
        assert len(_ready_to_plan_events("feat_002", root=root)) == 0

        _status, board = _get(f"{base}/api/board")
        late_row = _feature_row(board, "feat_002")
        blockers = late_row["readiness"]["blockers"]
        assert late_row["readiness"]["approval"]["state"] == "approved"
        assert late_row["readiness"]["approval"]["result"] == "approved"
        assert late_row["readiness"]["approval"]["eligibility"] == "eligible_waiting"
        assert _has_blocker(blockers, "unmet_deps")
        assert any(item.startswith("unmet_deps:feat_003") for item in blockers)

        # Lifecycle completion clears the declared predecessor but cannot erase
        # the independent active-sibling and intended-target integration gates.
        move_doc("feat_003", "completed", root=root)
        _status, board = _get(f"{base}/api/board")
        late_row = _feature_row(board, "feat_002")
        blockers = late_row["readiness"]["blockers"]
        assert not _has_blocker(blockers, "unmet_deps")
        assert _has_blocker(blockers, "sibling_blocked")
        assert len(_ready_to_plan_events("feat_002", root=root)) == 0

        # A review for the wrong source branch is evidence of a review wait,
        # never proof that the intended Feature source was integrated.
        review_state = root / ".cascade" / "reviews.json"
        review_state.parent.mkdir(parents=True, exist_ok=True)
        review_state.write_text(
            json.dumps(
                {
                    "feat_003": {
                        "url": "https://github.example/pull/51",
                        "closed": False,
                        "source_branch": "feat/feat_051_mismatched",
                        "target_branch": "epic/epic_001",
                    }
                }
            ),
            encoding="utf-8",
        )
        _status, board = _get(f"{base}/api/board")
        blockers = _feature_row(board, "feat_002")["readiness"]["blockers"]
        assert _has_blocker(blockers, "feature_awaiting_merge")
        assert len(_ready_to_plan_events("feat_002", root=root)) == 0

        with playwright.sync_playwright() as runtime:
            try:
                browser = runtime.chromium.launch(headless=True)
            except playwright.Error as exc:
                pytest.skip(f"chromium is unavailable: {exc}")
            page = browser.new_page()
            try:
                page.goto(base, wait_until="domcontentloaded")
                row = page.locator('.board-row[data-id="feat_002"]')
                row.wait_for(state="visible")
                row.locator(".board-card-details > summary").click()
                row.locator(".feature-readiness summary").click()
                text = row.locator(".feature-readiness").inner_text()
                assert "Another feature in this Epic is actively executing." in text
                assert "Feature work is waiting for required merge or review." in text
                assert "feat_001" in text
                assert "feat_003" in text
            finally:
                browser.close()
    finally:
        _shutdown(server, thread)


def test_late_mint_approval_blocked_when_dependency_sibling_in_review(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args: None)

    root = make_repo(tmp_path, git=True)
    _enable_automation(root)
    _initial_commit(root)
    _approve_initial_epic_plan(root)
    write_stacked_pr_enabled("epic_001", False, root=root)
    checkout = epic_checkout_root("epic_001", trunk=root)
    add_doc(
        checkout,
        id="feat_003",
        title="Sibling in review",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    state = root / ".cascade" / "reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps(
            {
                "feat_003": {
                    "url": "https://github.example/pull/9",
                    "closed": False,
                }
            }
        ),
        encoding="utf-8",
    )
    add_doc(
        checkout,
        id="feat_002",
        title="Late mint",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_003"],
    )
    _select_supported(root, "feat_002")
    commit_board(checkout)

    base, server, thread = _start_war_room(root)
    try:
        status, body = _post(f"{base}/api/approve_feature", {"id": "feat_002"})
        assert status == HTTPStatus.OK
        assert body["newly_approved"] is True
        assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"

        _status, board = _get(f"{base}/api/board")
        blockers = _feature_row(board, "feat_002")["readiness"]["blockers"]
        assert _has_blocker(blockers, "feature_awaiting_merge") or _has_blocker(
            blockers, "sibling_blocked"
        )
    finally:
        _shutdown(server, thread)


@pytest.mark.parametrize("path", ("failed_dispatch", "before_dispatch"))
def test_backlog_provider_change_then_reapproval_and_dispatch_e2e(tmp_path, monkeypatch, path):
    """Exercise both ways to change a real backlog Feature in the Epic checkout."""
    from cascade.agent.activation_readiness import ActivationSelection
    from cascade.agent.execution_preflight import provider_blocker
    from cascade.board.store import write_doc
    from cascade.watchdog.dispatch import _meta_with_activation_selection
    from cascade.watchdog.model_resolve import resolve_accepted_backend

    playwright = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    root = make_repo(tmp_path)
    _initial_commit(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    _select_supported(root, "epic_001")
    assert activate_epic("epic_001", "human", root=root).ok
    owner = epic_checkout_root("epic_001", trunk=root)
    feature = "feat_001_005"
    doc = add_doc(owner, id=feature, title="Last Feature", tier="feature", parent="epic_001")
    models = {"feature_lead": "offered", "feature_architect": "offered", "swe": "retired"}
    doc.meta = _meta_with_activation_selection(doc.meta, ActivationSelection(
        provider="codex", models=models, reasoning={}, flex_mode=False,
        inventory_identity="previous", configuration_identity="previous",
    ))
    write_doc(doc, root=owner)

    def catalog(*ids):
        now = time.time()
        return ProviderInventoryResult(
            providers=(ProviderInventoryItem("codex", "Codex", tuple(
                DiscoveredModel(id=name, display_name=name) for name in ids
            )),),
            failures=(), freshness=InventoryFreshness(False, now, now + 300, 300),
        )

    with monkeypatch.context() as previous:
        previous.setattr("cascade.approvals.get_provider_inventory", lambda: catalog("offered", "retired"))
        approve_epic_plan_when_ready("epic_001", root=root)
    assert feature_approved(feature, root=root)
    current = catalog("offered")
    for module in ("cascade.war_room.serialize", "cascade.briefs", "cascade.agent.discovery.inventory"):
        monkeypatch.setattr(module + ".get_provider_inventory", lambda **kwargs: current)
    monkeypatch.setattr("cascade.provider_recovery_command.get_provider_inventory", lambda **kwargs: current)
    if path == "failed_dispatch":
        assert dispatch_feature(feature, "boss", root=root).reason == "provider_preflight_blocked"
        assert provider_blocker(feature, root=root)["reason_code"] == "model_not_offered"
    else:
        assert provider_blocker(feature, root=root) is None

    base, server, thread = _start_war_room(root)
    try:
        with playwright.sync_playwright() as runtime:
            browser = runtime.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_default_timeout(12000)
            page.goto(base, wait_until="domcontentloaded")
            row = page.locator(f'.board-row[data-id="{feature}"]')
            dialog = page.locator("#provider-recovery-dialog")
            change = row.get_by_role("button", name="Change provider")
            change.click()
            swe = dialog.locator('select[data-kind="model"][data-role="swe"]')
            playwright.expect(swe).to_have_value("retired")
            submit = dialog.get_by_role("button", name="Change provider")
            playwright.expect(submit).to_be_disabled()
            if path == "failed_dispatch":
                dialog.get_by_role("button", name="Use Epic settings").click()
            else:
                # An edit in another session must survive a stale dialog.
                swe.select_option("offered")
                other = read_doc(feature, root=owner)
                other.body += "\nUpdated by the Epic team.\n"
                write_doc(other, root=owner)
                with page.expect_response(f"**/api/provider-recovery/{feature}/configure") as stale:
                    submit.click()
                assert stale.value.status == HTTPStatus.CONFLICT
                playwright.expect(dialog).to_contain_text("Refresh and retry")
                page.reload(wait_until="domcontentloaded")
                change.click()
                swe.select_option("offered")
            playwright.expect(swe).to_have_value("offered")
            assert read_doc(feature, root=owner).meta.models == models
            with page.expect_response(f"**/api/provider-recovery/{feature}/configure") as response:
                submit.click()
            assert response.value.ok, response.value.text()
            playwright.expect(dialog).to_be_hidden()
            playwright.expect(row.locator(".team-activity")).to_contain_text("Awaiting approval")
            saved = read_doc(feature, root=owner).meta
            assert saved.status == "backlog"
            if path == "before_dispatch":
                assert "Updated by the Epic team." in read_doc(feature, root=owner).body
            assert saved.models == {**models, "swe": "offered"}
            assert resolve_accepted_backend("swe", saved, root=root).model.model_id == "offered"
            assert canonical_feature_approval_state(feature, root=root) == "stale"
            assert not _ready_to_plan_events(feature, root=root)
            assert get_integration_worktree(root, "feature", feature) is None

            page.reload(wait_until="domcontentloaded")
            change.click()
            playwright.expect(swe).to_have_value("offered")
            dialog.get_by_role("button", name="Cancel").click()
            row.get_by_role("button", name="Check approval readiness").click()
            _enable_automation(root)
            with page.expect_response("**/api/approve_feature") as approval:
                row.get_by_role("button", name="Approve feature").click()
            assert approval.value.ok, approval.value.text()
            assert canonical_feature_approval_state(feature, root=root) == "approved"
            assert read_doc(feature, root=root).meta.status == "active"
            assert len(_ready_to_plan_events(feature, root=root)) == 1
            browser.close()
    finally:
        _shutdown(server, thread)


def test_stacked_parallel_reviews_release_queued_approval_in_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A late Feature starts on one approval once the published refs are available."""
    from cascade.feature.readiness_evidence import read_dispatch_attempt
    from tests.test_stacked_dispatch_integration import _seed_predecessor_review

    kickoffs = []
    monkeypatch.setattr(
        "cascade.workspace.kickoff._run_kickoff",
        lambda reason, repo: kickoffs.append(reason.work_id),
    )
    playwright = pytest.importorskip("playwright.sync_api")
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    root = make_repo(tmp_path)
    _initial_commit(root)
    _enable_automation(root)
    _approve_initial_epic_plan(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    owner = epic_checkout_root("epic_001", trunk=root)
    move_doc("feat_001", "completed", root=root)
    deps = ["feat_002", "feat_003", "feat_004"]
    for pred in deps:
        add_doc(owner, id=pred, title=pred, tier="feature", parent="epic_001", status="completed")
    feature = "feat_005"
    add_doc(owner, id=feature, title="Verify stack", tier="feature", parent="epic_001",
            depends_on=deps)
    _select_supported(root, feature)
    commit_board(owner)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    for pred in deps:
        _seed_predecessor_review(root, pred)
    registry = root / ".cascade" / "reviews.json"
    reviews = json.loads(registry.read_text())
    fork = git("rev-parse", "epic/epic_001")
    for pred in deps:
        sha = git("commit-tree", f"{fork}^{{tree}}", "-p", fork, "-m", pred)
        git("branch", reviews[pred]["source_branch"], sha)
        reviews[pred]["source_head"] = sha

    base, server, thread = _start_war_room(root)
    try:
        with playwright.sync_playwright() as runtime:
            browser = runtime.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(base, wait_until="domcontentloaded")
            row = page.locator(f'.board-row[data-id="{feature}"]')
            row.get_by_role("button", name="Check approval readiness").click()
            with page.expect_response("**/api/approve_feature") as response:
                row.get_by_role("button", name="Approve feature").click()
            assert response.value.ok, response.value.text()
            assert feature_approved(feature, root=root)
            assert not reconcile_approval_dispatch(root)["features"]
            assert read_dispatch_attempt(feature, root=root)["reason_code"] == "unsupported_topology"
            assert not _ready_to_plan_events(feature, root=root)
            assert read_doc(feature, root=root).meta.status == "backlog"

            registry.write_text(json.dumps(reviews))
            assert reconcile_approval_dispatch(root)["features"] == [feature], read_dispatch_attempt(
                feature, root=root
            )
            assert not reconcile_approval_dispatch(root)["features"]
            page.reload(wait_until="domcontentloaded")
            row.wait_for(state="visible")
            assert row.get_by_role("button", name="Approve feature").count() == 0
            _, board = _get(f"{base}/api/board")
            active = next(item for item in board["features"]["2_active"] if item["id"] == feature)
            pins = dict(active["stacked_dispatch"]["stack_heads"])
            entry = get_integration_worktree(root, "feature", feature)
            for pred in deps:
                sha = reviews[pred]["source_head"]
                assert pins[reviews[pred]["source_branch"]] == sha
                git("merge-base", "--is-ancestor", sha, entry.base_sha)
            assert len(_ready_to_plan_events(feature, root=root)) == 1
            assert kickoffs.count(feature) == 1
            assert json.loads(registry.read_text()) == reviews

            # The Lead revises acceptance after launch. The operator sees
            # the original decision on both surfaces and the next Task runs.
            from cascade.board.store import write_doc

            receipt = root / ".cascade/feature_approvals.json"
            original = receipt.read_bytes()
            plan = read_doc(feature, root=entry.path)
            plan.body += "\n## Acceptance\n\nReplay the integrated result with all three inputs.\n"
            write_doc(plan, root=entry.path)
            add_doc(entry.path, id="task_001", title="Replay stack", tier="task", parent=feature)
            _select_supported(entry.path, "task_001")
            message = "Review plan changes in the Feature PR."
            playwright.expect(row).to_contain_text(message)
            page.goto(f"{base}/plan/{feature}", wait_until="domcontentloaded")
            host = page.locator("#epic-plan-readiness-host")
            playwright.expect(host).to_contain_text(message, timeout=15000)
            assert host.get_by_role("button").count() == 0
            assert reconcile_approval_dispatch(root)["tasks"] == ["task_001"]
            assert not reconcile_approval_dispatch(root)["tasks"]
            assert kickoffs.count("task_001") == 1
            assert receipt.read_bytes() == original
            browser.close()
    finally:
        _shutdown(server, thread)
