from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone
import subprocess

import pytest

from cascade.board.context import set_project_context
from cascade.board.store import read_doc
from cascade.epic.recovery import (
    reconcile_completion_rollup,
    restore_feature_dispatch,
)
from cascade.epic.registry import epic_tools
from cascade.epic.wiring import load_epic_tools
from cascade.watchdog.audit import project_audit_observation
from cascade.workspace.integration_worktree import (
    create_integration_worktree,
    doc_filesystem_root,
)
from tests.support import (
    add_doc,
)


@pytest.fixture(autouse=True)
def _reset_project_context() -> None:
    set_project_context(None)


def _dispatchable_epic(root: Path) -> None:
    add_doc(
        root,
        id="epic_001",
        title="Epic",
        tier="epic",
        status="ready_to_plan",
        children=["feat_001"],
    )
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
    )
    from tests.support import approve_board_feature
    approve_board_feature(root, "feat_001")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "planning board"], cwd=root, check=True)
    entry = create_integration_worktree(
        "epic",
        "epic_001",
        branch="epic/epic_001",
        base_ref="main",
        trunk=root,
    )
    from cascade.board.store import move_doc

    move_doc("epic_001", "active", root=entry.path)

    from cascade.board.store import write_doc

    epic_root = doc_filesystem_root("epic_001", trunk=root)
    epic = read_doc("epic_001", root=epic_root)
    epic.meta.plan_approved_at = datetime.now(timezone.utc)
    write_doc(epic, root=epic_root)


def test_registered_epic_adapter_dispatches_exact_direct_feature_once(
    tmp_path: Path, make_dispatch_repo,
) -> None:
    root = make_dispatch_repo(tmp_path, role_skills=True)
    _dispatchable_epic(root)
    observation = project_audit_observation("epic_001", root=root)
    action = observation.evidence.parent_action
    assert action is not None
    assert action.candidate_action == "restore_child_dispatch:feat_001"

    load_epic_tools()
    adapter = epic_tools()["restore_feature_dispatch"]
    result = adapter(
        "feat_001",
        epic_id="epic_001",
        root=root,
        expected_generation=str(observation.generation),
    )

    assert result["ok"] is True, result
    assert result["outcome"] == "pending_feature_result"
    assert result["durable_result"] is False
    feature_root = doc_filesystem_root("feat_001", trunk=root)
    assert read_doc("feat_001", root=feature_root).meta.status == "active"


def test_epic_adapter_refuses_changed_generation_and_preserves_gate(
    tmp_path: Path, make_dispatch_repo,
) -> None:
    root = make_dispatch_repo(tmp_path, role_skills=True)
    _dispatchable_epic(root)
    observation = project_audit_observation("epic_001", root=root)

    epic_root = doc_filesystem_root("epic_001", trunk=root)
    feature = read_doc("feat_001", root=epic_root)
    feature.meta.approved_at = None
    from cascade.board.store import write_doc

    write_doc(feature, root=epic_root)

    with pytest.raises(RuntimeError, match="generation changed"):
        restore_feature_dispatch(
            "feat_001",
            epic_id="epic_001",
            root=root,
            expected_generation=str(observation.generation),
        )
    assert read_doc("feat_001", root=root).meta.status == "backlog"


def test_epic_completion_adapter_reconciles_terminal_result_once(
    tmp_path: Path, make_dispatch_repo,
) -> None:
    root = make_dispatch_repo(tmp_path, role_skills=True)
    _dispatchable_epic(root)
    epic_root = doc_filesystem_root("epic_001", trunk=root)
    from cascade.board.store import move_doc

    move_doc("feat_001", "completed", root=epic_root)
    subprocess.run(["git", "branch", "feat/feat_001", "HEAD"], cwd=epic_root, check=True)
    observation = project_audit_observation("epic_001", root=root)
    action = observation.evidence.parent_action
    assert action is not None
    assert action.candidate_action == "reconcile_completion_rollup"

    first = reconcile_completion_rollup(
        epic_id="epic_001",
        root=root,
        expected_generation=str(observation.generation),
    )
    second = reconcile_completion_rollup(epic_id="epic_001", root=root)

    assert first["outcome"] == "completed"
    assert first["durable_result"] is True
    assert second["outcome"] == "completed"
    assert second["durable_result"] is True
    from cascade.watchdog.events import read_events

    events, _ = read_events("war_room", 0, root=root)
    assert len(
        [
            event
            for event in events
            if event.type == "EpicCompleted"
            and event.payload.get("epic_id") == "epic_001"
        ]
    ) == 1
