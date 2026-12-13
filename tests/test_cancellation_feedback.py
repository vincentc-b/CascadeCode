"""Parent cancellation feedback persistence and dispatch-gate contract."""

from __future__ import annotations

from pathlib import Path

import pytest

from cascade.board import move_doc, read_doc, write_doc
from cascade.board.parse import parse_text, render_doc
from cascade.board.types import CancellationDisposition
from cascade.cancellation import cancel_work_item
from cascade.cancellation_feedback import (
    CANCELLATION_DISPOSITIONS,
    cancellation_dispatch_gated,
)
from cascade.feature.readiness import compute_feature_readiness
from cascade.watchdog.dispatch import dispatch_task
from tests.support import add_doc, configure_dispatch_provider, make_repo


def answer_cancellation(root, parent_id, child_id, choice, *, request=None):
    from cascade.epic.dependency_approvals import AuthenticatedHuman
    from cascade.task.operator_decisions import read_operator_decisions
    from cascade.workspace.operator_decisions import submit_operator_answer

    if request is None:
        request = next(
            view["request"] for view in read_operator_decisions(root=root, owner_id=parent_id)
            if view["request"]["affected_ids"] == [parent_id, child_id]
        )
    return submit_operator_answer(
        request["action_id"], request["request_id"], generation=request["generation"],
        evidence_ref=request["evidence_ref"], answer={"choice_id": choice},
        authenticated_human=AuthenticatedHuman("local:operator"), root=root,
    )


def choose(root, parent_id, child_id, disposition):
    result = answer_cancellation(root, parent_id, child_id, disposition)
    assert result["outcome"] == "disposition_applied", result
    from cascade.board.supersession import read_canonical_lifecycle_doc
    from cascade.board.work_ids import tier_of_work_id

    _, parent = read_canonical_lifecycle_doc(parent_id, root, tier=tier_of_work_id(parent_id))
    return next(
        item for item in parent.meta.cancellation_feedback
        if item.child_id == child_id
    )


def _task_board(tmp_path: Path) -> Path:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(
        root, id="feat_001", title="Feature", tier="feature", parent="epic_001"
    )
    add_doc(
        root, id="task_001", title="Cancelled", tier="task", parent="feat_001"
    )
    add_doc(
        root, id="task_002", title="Waiting", tier="task", parent="feat_001"
    )
    return root


def test_task_cancellation_persists_structured_feedback_and_gates_parent(
    tmp_path: Path,
) -> None:
    root = _task_board(tmp_path)

    cancelled = cancel_work_item("task_001", "scope is no longer required", root=root)

    parent = read_doc("feat_001", root=root)
    assert cancellation_dispatch_gated(parent.meta)
    assert len(parent.meta.cancellation_feedback) == 1
    feedback = parent.meta.cancellation_feedback[0]
    assert feedback.child_id == "task_001"
    assert feedback.child_tier == "task"
    assert feedback.parent_id == "feat_001"
    assert feedback.reason == cancelled.reason
    assert feedback.cancelled_at == cancelled.cancelled_at
    assert feedback.available_dispositions == list(CANCELLATION_DISPOSITIONS)
    assert feedback.disposition is None
    assert feedback.resolved_at is None

    reparsed = parse_text(render_doc(parent), parent.meta.path)
    assert reparsed.meta.cancellation_feedback == parent.meta.cancellation_feedback

    refused = dispatch_task("task_002", "human", root=root)
    assert not refused.ok
    assert refused.reason == "parent_cancellation_pending"


@pytest.mark.parametrize(
    "disposition", ["continue_reduced_scope", "replace_replan"]
)
def test_continuing_disposition_is_durable_and_scopes_release(
    tmp_path: Path, disposition: str, monkeypatch,
) -> None:
    root = _task_board(tmp_path)
    configure_dispatch_provider(monkeypatch, root)
    cancel_work_item("task_001", "superseded", root=root)

    chosen = choose(root, "feat_001", "task_001", disposition)
    again = choose(root, "feat_001", "task_001", disposition)

    parent = read_doc("feat_001", root=root)
    held = disposition == "replace_replan"
    assert cancellation_dispatch_gated(parent.meta) is held
    assert chosen.disposition == disposition
    assert chosen.resolved_at is not None
    assert again == chosen
    assert parent.body.count("Disposition for cancelled child task_001") == 1
    assert "· Human ·" in parent.body
    dispatched = dispatch_task("task_002", "human", root=root)
    if held:
        assert dispatched.reason == "parent_cancellation_pending"
    else:
        assert dispatched.ok, dispatched


def test_cancel_parent_applies_cancellation_and_keeps_child_dispatch_closed(
    tmp_path: Path,
) -> None:
    root = _task_board(tmp_path)
    cancel_work_item("task_001", "superseded", root=root)

    chosen = choose(root, "feat_001", "task_001", "cancel_parent")
    again = choose(root, "feat_001", "task_001", "cancel_parent")

    parent = read_doc("feat_001", root=root)
    epic = read_doc("epic_001", root=root)
    assert chosen.disposition == "cancel_parent"
    assert again == chosen
    assert parent.meta.status == "cancelled"
    assert cancellation_dispatch_gated(parent.meta)
    assert parent.body.count("Disposition for cancelled child task_001") == 1
    assert epic.meta.cancellation_feedback[0].child_id == "feat_001"
    refused = dispatch_task("task_002", "human", root=root)
    assert refused.reason == "parent_cancellation_pending"


@pytest.mark.parametrize("disposition", CANCELLATION_DISPOSITIONS)
def test_feedback_is_emitted_once_and_cannot_be_redecided(tmp_path: Path, disposition: str) -> None:
    root = _task_board(tmp_path)
    cancel_work_item("task_001", "superseded", root=root)
    cancel_work_item("task_001", "different reason", root=root)
    assert len(read_doc("feat_001", root=root).meta.cancellation_feedback) == 1

    chosen = choose(root, "feat_001", "task_001", disposition)
    conflict = next(choice for choice in CANCELLATION_DISPOSITIONS if choice != disposition)
    assert answer_cancellation(root, "feat_001", "task_001", conflict)["status"] == "conflicting_answer"
    assert read_doc("feat_001", root=root).meta.cancellation_feedback == [chosen]


def test_epic_cancellation_does_not_escalate(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")

    result = cancel_work_item("epic_001", "initiative withdrawn", root=root)

    assert result.complete
    epic = read_doc("epic_001", root=root)
    assert epic.meta.status == "cancelled"
    assert epic.meta.cancellation_feedback == []


def test_feature_cancellation_gates_epic_feature_dispatch(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    move_doc("epic_001", "active", root=root)
    add_doc(
        root, id="feat_001", title="Cancelled", tier="feature", parent="epic_001"
    )
    waiting = add_doc(
        root, id="feat_002", title="Waiting", tier="feature", parent="epic_001"
    )
    waiting.meta.approved_at = cancelled_at = cancel_work_item(
        "feat_001", "replace the approach", root=root
    ).cancelled_at
    write_doc(waiting, root=root)
    readiness = compute_feature_readiness("feat_002", root=root)

    assert cancelled_at is not None
    assert readiness is not None
    assert "parent_cancellation_pending" in readiness.blockers
    epic = read_doc("epic_001", root=root)
    assert epic.meta.cancellation_feedback[0].child_tier == "feature"


@pytest.mark.parametrize("disposition", CANCELLATION_DISPOSITIONS)
def test_feature_cancellation_replanning_workflow_records_choice_and_updates_gate(
    tmp_path: Path, disposition: CancellationDisposition
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    move_doc("epic_001", "active", root=root)
    add_doc(
        root, id="feat_001", title="Cancelled", tier="feature", parent="epic_001"
    )
    waiting = add_doc(
        root, id="feat_002", title="Waiting", tier="feature", parent="epic_001"
    )
    waiting.meta.approved_at = waiting.meta.created
    write_doc(waiting, root=root)

    cancel_work_item("feat_001", "customer need changed", root=root)
    gated = compute_feature_readiness("feat_002", root=root)
    assert gated is not None
    assert "parent_cancellation_pending" in gated.blockers

    chosen = choose(root, "epic_001", "feat_001", disposition)

    epic = read_doc("epic_001", root=root)
    feedback = epic.meta.cancellation_feedback[0]
    assert feedback.disposition == disposition
    assert feedback.resolved_at == chosen.resolved_at
    assert epic.body.count("Disposition for cancelled child feat_001") == 1
    if disposition == "cancel_parent":
        assert epic.meta.status == "cancelled"
        assert len(epic.meta.cancellation_feedback) == 1
        assert cancellation_dispatch_gated(epic.meta)
    else:
        replanned = compute_feature_readiness("feat_002", root=root)
        assert replanned is not None
        held = disposition == "replace_replan"
        assert ("parent_cancellation_pending" in replanned.blockers) is held
        assert cancellation_dispatch_gated(epic.meta) is held
