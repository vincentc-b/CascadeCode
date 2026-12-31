"""Provider capability gates at the lifecycle dispatch boundaries."""

from __future__ import annotations

import pytest
import time
from pathlib import Path

from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryFailure,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel, ProviderCompatibilityEvidence
from cascade.agent.execution_preflight import provider_blocker
from cascade.approvals import canonical_feature_approval_state
from cascade.feature.checkpoint import checkpoint_path as feature_checkpoint_path
from cascade.task.checkpoint import checkpoint_path as task_checkpoint_path
from cascade.task.worktree import get_task_run
from cascade.epic.checkpoint import checkpoint_path
from cascade.provider_recovery_command import continue_without_flex_eligibility_command
from cascade.board.store import read_doc, write_doc
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task, read_events
from cascade.workspace.integration_worktree import get_integration_worktree
from tests.support import add_doc, approve_board_feature, commit_board, make_repo


def _inventory(model_id: str = "offered") -> ProviderInventoryResult:
    return ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(DiscoveredModel(id=model_id, display_name=model_id.capitalize()),),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, 1.0, 2.0, 1.0),
    )


def _unavailable_inventory() -> ProviderInventoryResult:
    return ProviderInventoryResult(
        providers=(),
        failures=(
            ProviderInventoryFailure(
                provider_id="codex",
                reason="not_authenticated",
                message="sign in required",
            ),
        ),
        freshness=InventoryFreshness(False, 1.0, 2.0, 1.0),
    )


def _flex_rejected_inventory() -> ProviderInventoryResult:
    now = time.time()
    return ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(
                    DiscoveredModel(
                        id="offered",
                        display_name="Offered",
                        supports_flex_mode=False,
                    ),
                ),
                supports_flex_mode=False,
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 300.0, 300.0),
    )


def _pin_model(root: Path, work_id: str, role: str, model_id: str) -> None:
    doc = read_doc(work_id, root=root)
    doc.meta.provider = "codex"
    doc.meta.models = {**(doc.meta.models or {}), role: model_id}
    write_doc(doc, root=root)


def test_epic_activation_rejects_unsupported_roles_before_state_change(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    _pin_model(root, "epic_001", "epic_manager", "missing")
    _pin_model(root, "epic_001", "epic_architect", "missing")
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)

    result = activate_epic("epic_001", "human", root=root)

    assert not result.ok
    assert result.reason == "provider_preflight_blocked"
    assert result.preflight is not None
    assert result.preflight.outcome == "blocked"
    assert tuple(item.role for item in result.preflight.checks) == (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    )
    assert read_doc("epic_001", root=root).meta.status == "ready_to_plan"


@pytest.mark.usefixtures("compatible_provider_cli")
def test_epic_activation_checks_future_feature_and_swe_roles_before_side_effects(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for role in ("epic_manager", "epic_architect"):
        _pin_model(root, "epic_001", role, "offered")
    for role in ("feature_lead", "feature_architect", "swe"):
        _pin_model(root, "epic_001", role, "future-model")
    commit_board(root)
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)

    result = activate_epic("epic_001", "human", root=root)

    assert result.reason == "provider_preflight_blocked"
    assert result.preflight is not None
    assert result.preflight.affected_roles == (
        "feature_lead",
        "feature_architect",
        "swe",
    )
    assert read_doc("epic_001", root=root).meta.status == "ready_to_plan"
    assert get_integration_worktree(root, "epic", "epic_001") is None
    assert not checkpoint_path("epic_001", root=root).exists()
    events, _ = read_events("epic_001", 0, root=root)
    assert events == []


def test_failed_epic_preflight_creates_no_worktree_checkpoint_or_event(
    tmp_path: Path, monkeypatch
) -> None:
    """The first durable activation action remains after provider preflight."""

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for role in ("epic_manager", "epic_architect"):
        _pin_model(root, "epic_001", role, "missing")
    commit_board(root)
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)

    result = activate_epic("epic_001", "human", root=root)

    assert result.reason == "provider_preflight_blocked"
    assert read_doc("epic_001", root=root).meta.status == "ready_to_plan"
    assert get_integration_worktree(root, "epic", "epic_001") is None
    assert not checkpoint_path("epic_001", root=root).exists()
    events, _ = read_events("epic_001", 0, root=root)
    assert events == []


def test_flex_failure_records_concrete_action_for_fresh_human_eligibility(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for role in (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    ):
        _pin_model(root, "epic_001", role, "offered")
    doc = read_doc("epic_001", root=root)
    doc.meta.flex_mode = True
    write_doc(doc, root=root)
    inventory = _flex_rejected_inventory()
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory
    )
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )

    refusal = activate_epic("epic_001", "human", root=root)
    blocker = provider_blocker("epic_001", root=root)
    eligibility = continue_without_flex_eligibility_command(
        "epic_001", actor="human", root=root, inventory=inventory
    )

    assert refusal.reason == "provider_preflight_blocked"
    assert blocker is not None
    assert blocker["failed_action"]["action_kind"] == "epic_activation"
    assert blocker["failed_preflight"]["reason_code"] == "flex_mode_not_supported"
    assert eligibility.eligible
    assert eligibility.action_id == blocker["failed_action"]["action_id"]


def test_activation_rejects_stale_owning_document_before_side_effects(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for role in (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    ):
        _pin_model(root, "epic_001", role, "offered")
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.parse_doc",
        lambda _path: (_ for _ in ()).throw(OSError("unsafe raw detail")),
    )

    result = activate_epic("epic_001", "human", root=root)

    assert result.reason == "provider_preflight_blocked"
    assert result.preflight is not None
    assert result.preflight.action == "epic_activation"
    assert result.preflight.reason_code == "stale_selection"
    assert result.preflight.affected_roles == (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    )
    assert "unsafe raw detail" not in result.preflight.message
    assert read_doc("epic_001", root=root).meta.status == "ready_to_plan"
    events, _ = read_events("epic_001", 0, root=root)
    assert events == []


@pytest.mark.usefixtures("compatible_provider_cli")
def test_transient_preflight_preserves_state_and_can_be_retried(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    for role in (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    ):
        _pin_model(root, "epic_001", role, "offered")
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory", _unavailable_inventory
    )

    unavailable = activate_epic("epic_001", "human", root=root)

    assert unavailable.reason == "provider_preflight_unavailable"
    assert unavailable.preflight is not None
    assert unavailable.preflight.outcome == "transient"
    assert read_doc("epic_001", root=root).meta.status == "ready_to_plan"

    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)
    assert activate_epic("epic_001", "human", root=root).ok


def test_feature_and_task_dispatch_reject_before_transition(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001")
    for role in (
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    ):
        _pin_model(root, "epic_001", role, "offered")
    for role in ("feature_lead", "feature_architect", "swe"):
        _pin_model(root, "feat_001", role, "offered")
    _pin_model(root, "task_001", "swe", "offered")
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", _inventory)

    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert canonical_feature_approval_state("feat_001", root=root) == "approved"

    def lifecycle_events():
        return {
            work_id: read_events(work_id, 0, root=root)
            for work_id in ("epic_001", "feat_001", "task_001")
        }

    before = lifecycle_events()

    def assert_feature_untouched():
        assert read_doc("feat_001", root=root).meta.status == "backlog"
        assert lifecycle_events() == before
        assert get_integration_worktree(root, "feature", "feat_001") is None
        assert not feature_checkpoint_path("feat_001", root=root).exists()

    # Changing the approved selection invalidates scope before preflight.
    for role in ("feature_lead", "feature_architect", "swe"):
        _pin_model(root, "feat_001", role, "missing")
    assert canonical_feature_approval_state("feat_001", root=root) == "stale"
    for actor in ("human", "boss"):
        stale = dispatch_feature("feat_001", actor, root=root)
        assert not stale.ok
        assert stale.reason == "not_approved"
        assert stale.preflight is None
        assert_feature_untouched()

    # Restore approval, then withdraw the approved model from discovery.
    for role in ("feature_lead", "feature_architect", "swe"):
        _pin_model(root, "feat_001", role, "offered")
    approve_board_feature(root, "feat_001")
    assert canonical_feature_approval_state("feat_001", root=root) == "approved"
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory",
        lambda: _inventory("replacement"),
    )
    feature = dispatch_feature("feat_001", "human", root=root)

    assert feature.reason == "provider_preflight_blocked"
    assert feature.preflight is not None
    assert feature.preflight.action == "feature_dispatch"
    assert tuple(check.role for check in feature.preflight.checks) == (
        "feature_lead",
        "feature_architect",
        "swe",
    )
    assert not feature.ok
    assert feature.preflight.work_id == "feat_001"
    assert feature.preflight.reason_code == "model_not_offered"
    assert all(
        check.result.provider == "codex"
        and check.result.model_id == "offered"
        and check.result.reason_code == "model_not_offered"
        for check in feature.preflight.checks
    )
    assert_feature_untouched()
    automatic = dispatch_feature("feat_001", "boss", root=root)
    assert automatic.reason == feature.reason
    assert automatic.preflight is not None
    assert automatic.preflight.affected_roles == feature.preflight.affected_roles
    assert (
        automatic.preflight.selection_fingerprint
        == feature.preflight.selection_fingerprint
    )
    assert not automatic.ok
    assert automatic.preflight.reason_code == feature.preflight.reason_code
    assert tuple(check.role for check in automatic.preflight.checks) == (
        "feature_lead", "feature_architect", "swe",
    )
    assert all(
        check.result.provider == "codex"
        and check.result.model_id == "offered"
        and check.result.reason_code == "model_not_offered"
        for check in automatic.preflight.checks
    )
    assert_feature_untouched()

    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)
    assert canonical_feature_approval_state("feat_001", root=root) == "approved"
    assert dispatch_feature("feat_001", "human", root=root).ok
    _pin_model(root, "task_001", "swe", "missing")

    before = lifecycle_events()
    task = dispatch_task("task_001", "human", root=root)

    assert task.reason == "provider_preflight_blocked"
    assert task.preflight is not None
    assert task.preflight.action == "task_dispatch"
    assert task.preflight.checks[0].role == "swe"
    assert not task.ok
    assert task.preflight.work_id == "task_001"
    assert task.preflight.reason_code == "model_not_offered"
    assert task.preflight.checks[0].result.model_id == "missing"
    assert lifecycle_events() == before
    assert get_task_run("task_001") is None
    assert not task_checkpoint_path("task_001", root=root).exists()
    assert read_doc("task_001", root=root).meta.status == "backlog"
    automatic_task = dispatch_task("task_001", "boss", root=root)
    assert automatic_task.reason == task.reason
    assert automatic_task.preflight is not None
    assert automatic_task.preflight.affected_roles == task.preflight.affected_roles
    assert (
        automatic_task.preflight.selection_fingerprint
        == task.preflight.selection_fingerprint
    )
    assert not automatic_task.ok
    assert automatic_task.preflight.reason_code == task.preflight.reason_code
    assert automatic_task.preflight.checks[0].role == "swe"
    assert automatic_task.preflight.checks[0].result.model_id == "missing"
    assert read_doc("task_001", root=root).meta.status == "backlog"
    assert lifecycle_events() == before
    assert get_task_run("task_001") is None
    assert not task_checkpoint_path("task_001", root=root).exists()
    events, _ = read_events("task_001", 0, root=root)
    assert events == []
