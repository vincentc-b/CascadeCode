"""End-to-end approval, dependency, merge-gate, and restart reconciliation."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cascade import review
from cascade.approvals import approve_feature, feature_approved
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from tests.support import approve_epic_plan_when_ready
from cascade.automation import advance_work, reconcile_approval_dispatch, reset_automation_memory
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.boss.view import compute_boss_view
from cascade.watchdog import activate_epic, dispatch_feature, read_events
from cascade.watchdog.events import append_event
from cascade.watchdog.types import Event
from cascade.war_room.serialize import board_view_from_index
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.workspace.integration_worktree import (
    doc_filesystem_root,
    get_integration_worktree,
    merged_board,
)
from tests.support import add_doc as _add_doc, commit_board, make_repo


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
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)


def add_doc(root: Path, **kwargs):
    doc = _add_doc(root, **kwargs)
    roles = {
        "epic": ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"),
        "feature": ("feature_lead", "feature_architect", "swe"),
    }.get(doc.meta.tier, ())
    if roles:
        doc.meta.provider = "codex"
        doc.meta.models = {role: "offered" for role in roles}
        write_doc(doc, root=root)
    return doc


def _enable_automation(root: Path, *, enabled: bool = True) -> None:
    root.joinpath("cascade.toml").write_text(
        f"[automation]\nenabled = {str(enabled).lower()}\n",
        encoding="utf-8",
    )


def _quiet_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args: None)


def _active_epic(root: Path, feature_ids: list[str] | None = None) -> None:
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for feature_id in feature_ids or ["feat_001"]:
        add_doc(
            root,
            id=feature_id,
            title=f"Feature {feature_id}",
            tier="feature",
            parent="epic_001",
        )
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok


def _ready_to_plan_events(feature_id: str, *, root: Path) -> list[object]:
    events, _ = read_events(feature_id, 0, root=root)
    return [event for event in events if event.type == "FeatureReadyToPlan"]


def _record_current_intended_target_delivery(feature_id: str, *, root: Path) -> None:
    """Record accepted evidence whose source is reachable from the Epic target."""

    epic = get_integration_worktree(root, "epic", "epic_001")
    assert epic is not None
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=epic.path, text=True
    ).strip()
    subprocess.run(
        ["git", "branch", "-f", f"feat/{feature_id}", head],
        cwd=root,
        check=True,
    )
    review._store_review_generation(
        root,
        feature_id,
        {
            "url": f"https://example.test/pulls/{feature_id}",
            "source_branch": f"feat/{feature_id}",
            "target_branch": "epic/epic_001",
            "source_head": head,
            "target_head": head,
            "closed": True,
        },
        generation=1,
        action_id="acceptance:1",
    )
    review._update_record(
        root,
        feature_id,
        {
            "accepted_merge_sha": head,
            "accepted_source_head": head,
            "accepted_target_head": head,
            "reconciliation_status": "accepted",
        },
    )
    append_event(
        "epic_001",
        Event(
            type="FeatureCompleted",
            ts=datetime.now(timezone.utc),
            payload={"feature_id": feature_id},
            dest="epic_001",
        ),
        root=root,
    )


def test_reconcile_dispatches_explicitly_approved_feature(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root)
    _active_epic(root)
    _quiet_dispatch(monkeypatch)

    approve_feature("feat_001", root=root)

    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"
    assert _ready_to_plan_events("feat_001", root=root)


def test_epic_approval_dispatches_current_children(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="One", tier="feature", parent="epic_001")
    add_doc(root, id="feat_002", title="Two", tier="feature", parent="epic_001")
    _quiet_dispatch(monkeypatch)

    approve_epic_plan_when_ready("epic_001", root=root)

    assert feature_approved("feat_001", root=root)
    assert feature_approved("feat_002", root=root)
    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"
    assert read_doc("feat_002", root=root).meta.path.parent.name == "2_active"


def test_git_worktree_copies_cannot_hide_epic_child_approvals(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="First", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="feat_002",
        title="Next",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok
    _quiet_dispatch(monkeypatch)

    approve_epic_plan_when_ready("epic_001", root=root)

    board = merged_board(root)
    assert board.by_id["feat_001"].path.parent.name == "2_active"
    assert board.by_id["feat_001"].approved_at is not None
    assert board.by_id["feat_002"].approved_at is not None
    assert feature_approved("feat_001", root=root)
    assert feature_approved("feat_002", root=root)
    assert "feat_002" not in compute_boss_view(root=root).dispatchable_features
    rows = board_view_from_index(board, root=root)["features"]
    waiting = next(row for row in rows["1_backlog"] if row["id"] == "feat_002")
    assert waiting["approved"] is True
    assert waiting["readiness"]["approved"] is True
    assert any(code.startswith("unmet_deps") for code in waiting["readiness"]["blockers"])
    assert "not_approved" not in waiting["readiness"]["blockers"]


def test_epic_approval_dispatch_does_not_wait_for_completion_maintenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Ready", tier="feature", parent="epic_001")
    _quiet_dispatch(monkeypatch)

    def slow_maintenance(*_args, **_kwargs):
        raise AssertionError("approval must not run completion maintenance")

    monkeypatch.setattr("cascade.task_rollup.retry_pending_task_merges", slow_maintenance)
    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        slow_maintenance,
    )

    approve_epic_plan_when_ready("epic_001", root=root)

    assert feature_approved("feat_001", root=root)
    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"


def test_epic_approval_reports_pending_when_dispatch_fails_then_retries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Ready", tier="feature", parent="epic_001")
    _quiet_dispatch(monkeypatch)

    def fail_dispatch(_root: Path, **_kwargs: object) -> None:
        raise RuntimeError("temporary dispatch failure")

    with monkeypatch.context() as patch:
        patch.setattr(
            "cascade.automation.reconcile_approval_dispatch",
            fail_dispatch,
        )
        result = approve_epic_plan_when_ready("epic_001", root=root)

    assert result["ok"] is True
    assert result["dispatch_pending"] is True
    assert result["dispatch_error"] == "temporary dispatch failure"
    assert feature_approved("feat_001", root=root)
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"

    assert reconcile_approval_dispatch(root)["features"] == ["feat_001"]
    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"


def test_advance_dispatches_before_maintenance_and_after_dependency_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    calls: list[str] = []

    def dispatch(_root: Path) -> dict[str, list[str]]:
        calls.append("dispatch")
        return {"features": ["feat_001"] if len(calls) == 1 else ["feat_002"], "tasks": []}

    monkeypatch.setattr("cascade.automation.reconcile_approval_dispatch", dispatch)
    monkeypatch.setattr(
        "cascade.task_rollup.retry_pending_task_merges",
        lambda _root: calls.append("merges"),
    )
    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        lambda *, root: calls.append("completion"),
    )

    result = advance_work(root)

    assert calls == ["dispatch", "merges", "completion", "dispatch"]
    assert result == {"features": ["feat_001", "feat_002"], "tasks": []}


def test_dependency_blocks_dispatch_until_completed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="First", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok
    _quiet_dispatch(monkeypatch)

    # Bulk epic-plan approval records both decisions, while dispatch still
    # rechecks each feature's own prerequisites.
    approve_epic_plan_when_ready("epic_001", root=root)

    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"

    move_doc("feat_001", "completed", root=root)
    released = reconcile_approval_dispatch(root)

    assert released["features"] == ["feat_002"]
    assert read_doc("feat_002", root=root).meta.path.parent.name == "2_active"


def test_individual_approval_waits_for_dependency_delivery_then_dispatches_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.feature.readiness_evidence import approval_evidence

    root = make_repo(tmp_path)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok
    epic = get_integration_worktree(root, "epic", "epic_001")
    assert epic is not None
    add_doc(
        epic.path,
        id="feat_001",
        title="Producer",
        tier="feature",
        parent="epic_001",
    )
    add_doc(
        epic.path,
        id="feat_002",
        title="Consumer",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    write_stacked_pr_enabled("epic_001", False, root=root)
    commit_board(epic.path)
    _quiet_dispatch(monkeypatch)

    result = approve_feature("feat_002", root=root)

    waiting = read_doc("feat_002", root=root)
    assert result["approval_result"] == "approved"
    assert result["execution_state"] == "waiting"
    assert approval_evidence(waiting.meta, root=root)[0] == "current"
    assert waiting.meta.path.parent.name == "1_backlog"
    assert get_integration_worktree(root, "feature", "feat_002") is None
    assert _ready_to_plan_events("feat_002", root=root) == []

    move_doc("feat_001", "completed", root=root)
    commit_board(epic.path)
    assert reconcile_approval_dispatch(root)["features"] == []
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"

    _record_current_intended_target_delivery("feat_001", root=root)
    assert reconcile_approval_dispatch(root, completed_feature="feat_999")["features"] == []
    assert reconcile_approval_dispatch(root, completed_feature="feat_001")["features"] == ["feat_002"]
    assert read_doc("feat_002", root=root).meta.path.parent.name == "2_active"
    assert len(_ready_to_plan_events("feat_002", root=root)) == 1
    assert reconcile_approval_dispatch(root)["features"] == []
    assert len(_ready_to_plan_events("feat_002", root=root)) == 1


def test_merge_gate_blocks_sibling_until_review_clears(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_002", title="Next", tier="feature", parent="epic_001")
    commit_board(root)
    assert activate_epic("epic_001", "human", root=root).ok
    add_doc(
        doc_filesystem_root("epic_001", trunk=root),
        id="feat_001",
        title="Under review",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    write_stacked_pr_enabled("epic_001", False, root=root)
    state = root / ".cascade" / "reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/pull/1",
                    "closed": False,
                }
            }
        ),
        encoding="utf-8",
    )
    _quiet_dispatch(monkeypatch)

    approve_feature("feat_002", root=root)

    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"

    state.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/pull/1",
                    "closed": True,
                }
            }
        ),
        encoding="utf-8",
    )
    released = reconcile_approval_dispatch(root)

    assert released["features"] == []
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"

    _record_current_intended_target_delivery("feat_001", root=root)
    released = reconcile_approval_dispatch(root)

    assert released["features"] == ["feat_002"]
    assert read_doc("feat_002", root=root).meta.path.parent.name == "2_active"


def test_restart_reconcile_neither_loses_nor_duplicates_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root, enabled=False)
    _active_epic(root)
    _quiet_dispatch(monkeypatch)

    approve_feature("feat_001", root=root)
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"
    approved_at = read_doc("feat_001", root=root).meta.approved_at

    _enable_automation(root)
    reset_automation_memory()
    first = reconcile_approval_dispatch(root)
    assert first["features"] == ["feat_001"]
    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"
    assert len(_ready_to_plan_events("feat_001", root=root)) == 1

    reset_automation_memory()
    second = reconcile_approval_dispatch(root)
    assert second["features"] == []
    assert len(_ready_to_plan_events("feat_001", root=root)) == 1
    assert read_doc("feat_001", root=root).meta.approved_at == approved_at


def test_idempotent_reapprove_triggers_reconcile_without_duplicate_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _enable_automation(root, enabled=False)
    _active_epic(root)
    _quiet_dispatch(monkeypatch)

    approve_feature("feat_001", root=root)
    approved_at = read_doc("feat_001", root=root).meta.approved_at

    _enable_automation(root)
    again = approve_feature("feat_001", root=root)
    assert again["newly_approved"] is False
    assert read_doc("feat_001", root=root).meta.approved_at == approved_at
    assert read_doc("feat_001", root=root).meta.path.parent.name == "2_active"
    assert len(_ready_to_plan_events("feat_001", root=root)) == 1


def test_child_added_after_epic_approval_stays_unapproved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="One", tier="feature", parent="epic_001")
    _quiet_dispatch(monkeypatch)

    approve_epic_plan_when_ready("epic_001", root=root)
    add_doc(root, id="feat_002", title="Later", tier="feature", parent="epic_001")

    reset_automation_memory()
    result = reconcile_approval_dispatch(root)

    assert result["features"] == []
    assert feature_approved("feat_001", root=root)
    assert not feature_approved("feat_002", root=root)
    assert dispatch_feature("feat_002", "human", root=root).reason == "not_approved"


def test_approved_waiting_feature_flows_after_handoff_and_dependency_completion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.feature.readiness_evidence import approval_evidence

    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    _quiet_dispatch(monkeypatch)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Producer", tier="feature", parent="epic_001")
    add_doc(root, id="feat_002", title="Consumer", tier="feature", parent="epic_001",
            depends_on=["feat_001"])
    approve_epic_plan_when_ready("epic_001", root=root)

    doc = read_doc("feat_002", root=root)
    accepted_at = doc.meta.approved_at
    doc.body = doc.body.replace("## API contracts", "## API contracts\n\nFrozen producer contract.")
    doc.body = doc.body.replace("## Risks & upward questions", "## Risks & upward questions\n\nAwait producer delivery.")
    write_doc(doc, root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "current"
    assert not reconcile_approval_dispatch(root)["features"]

    # A new corrective Feature is a real new child, never auto-approved.
    add_doc(root, id="feat_003", title="Correction", tier="feature", parent="epic_001",
            depends_on=["feat_001"])
    doc = read_doc("feat_002", root=root)
    doc.meta.depends_on.append("feat_003")
    write_doc(doc, root=root)
    move_doc("feat_001", "completed", root=root)
    assert not reconcile_approval_dispatch(root)["features"]
    assert read_doc("feat_003", root=root).meta.approved_at is None

    approve_feature("feat_003", root=root)
    assert read_doc("feat_003", root=root).meta.status == "active"
    move_doc("feat_003", "completed", root=root)
    assert reconcile_approval_dispatch(root)["features"] == []

    # The declaration changed after the original approval, so predecessor
    # completion cannot repair the receipt without another explicit approval.
    assert approval_evidence(read_doc("feat_002", root=root).meta, root=root)[0] == "stale"
    repaired = approve_feature("feat_002", root=root)
    assert repaired["newly_approved"] is True
    assert read_doc("feat_002", root=root).meta.path.parent.name == "2_active"
    assert read_doc("feat_002", root=root).meta.approved_at > accepted_at
    assert len(_ready_to_plan_events("feat_002", root=root)) == 1
    assert not reconcile_approval_dispatch(root)["features"]


def test_sibling_snapshot_cannot_reopen_approval_for_an_active_feature(tmp_path, monkeypatch):
    """Approve, fork a sibling, revise before launch, then plan and run a Task."""
    from cascade.approvals import canonical_feature_approval_state
    from cascade.task.execution import execution_view
    from cascade.workspace.integration_worktree import create_integration_worktree, merged_board_readonly

    root = make_repo(tmp_path)
    _quiet_dispatch(monkeypatch)
    _enable_automation(root, enabled=False)
    _active_epic(root, ["feat_001"])
    epic = get_integration_worktree(root, "epic", "epic_001")
    add_doc(epic.path, id="feat_002", title="Verify", tier="feature", parent="epic_001")
    approve_feature("feat_002", root=root)
    sibling = create_integration_worktree(
        "feature", "feat_001", branch="feat/feat_001", base_ref=epic.branch, trunk=root,
    )
    inherited = read_doc("feat_002", root=sibling.path)
    original = inherited.meta.path.read_bytes()
    current = read_doc("feat_002", root=epic.path)
    current.meta.title = "Verify integrated delivery"
    write_doc(current, root=epic.path)
    assert approve_feature("feat_002", root=root)["newly_approved"]
    approved_at = read_doc("feat_002", root=epic.path).meta.approved_at
    assert approved_at != inherited.meta.approved_at
    ledger = root / ".cascade/feature_approvals.json"
    approved_bytes = ledger.read_bytes()

    _enable_automation(root)
    assert reconcile_approval_dispatch(root)["features"] == ["feat_002"]
    owner = get_integration_worktree(root, "feature", "feat_002")
    feature = read_doc("feat_002", root=owner.path)
    feature.body += "\n## Acceptance\n\nVerify the integrated result under a second workload.\n"
    write_doc(feature, root=owner.path)
    task = add_doc(owner.path, id="task_001", title="Replay", tier="task", parent="feat_002")
    task.meta.provider = "codex"
    task.meta.models = {"swe": "offered"}
    write_doc(task, root=owner.path)
    reset_automation_memory()

    for scan in (merged_board, merged_board_readonly):
        selected = scan(root).by_id["feat_002"]
        assert selected.path == feature.meta.path
        assert selected.approved_at == approved_at
    assert canonical_feature_approval_state("feat_002", root=root) == "approved"
    rows = board_view_from_index(merged_board(root), root=root)["features"]["2_active"]
    assert next(row for row in rows if row["id"] == "feat_002")["readiness"]["approved"]
    assert reconcile_approval_dispatch(root)["tasks"] == ["task_001"]
    assert not reconcile_approval_dispatch(root)["tasks"]
    assert "dispatch_blocker" not in execution_view("task_001", root=root)
    assert sum(e.type == "TaskDispatched" for e in read_events("task_001", 0, root=root)[0]) == 1
    assert ledger.read_bytes() == approved_bytes
    assert inherited.meta.path.read_bytes() == original


def test_automatic_dispatch_leaves_orphans_until_the_feature_reopens(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    _enable_automation(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Closed", tier="feature", parent="epic_001", status="completed")
    add_doc(root, id="task_001", title="Retained", tier="task", parent="feat_001")
    commit_board(root)
    with monkeypatch.context() as check:
        check.setattr("cascade.automation.dispatch_task", lambda *a, **kw: pytest.fail("orphan dispatched"))
        reconcile_approval_dispatch(root)
    assert read_doc("task_001", root=root).meta.status == "backlog"

    move_doc("feat_001", "active", root=root)
    assert compute_boss_view(root=root).dispatchable_tasks == ["task_001"]
