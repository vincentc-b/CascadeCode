"""Epic completion confirm (task_042)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import cascade.boss.epic_complete as epic_complete_module

from cascade.board.errors import GitError
from cascade.board.store import move_doc, read_doc, read_doc_in_worktree, write_doc
from cascade.boss.epic_complete import (
    confirm_epic_complete,
    confirm_epic_complete_result,
    epic_ready_to_close,
    on_feature_completed,
    reset_epic_close_prompt_surfaces,
    surface_epic_close_prompt,
)
from cascade.cancellation import cancel_work_item
from tests.test_cancellation_feedback import choose as choose_cancellation_disposition
from cascade.comments.store import comment
from cascade.review import (
    EpicReviewSnapshot,
    persist_epic_review_snapshot,
    reconcile_feature_review_completions,
)
from cascade.watchdog.events import read_events
from cascade.workspace.integration_worktree import ensure_integration_worktree, merged_board
from tests.support import add_doc, commit_board, make_repo


def _epic_board(tmp_path: Path, *, feat_two_completed: bool = True) -> Path:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active", children=["feat_001"])
    add_doc(
        root,
        id="feat_001",
        title="Feature one",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    if feat_two_completed:
        add_doc(
            root,
            id="feat_002",
            title="Feature two",
            tier="feature",
            status="completed",
            parent="epic_001",
        )
    else:
        add_doc(
            root,
            id="feat_002",
            title="Feature two",
            tier="feature",
            status="active",
            parent="epic_001",
        )
    return root


def _war_room_toasts(root: Path, *, kind: str | None = None) -> list[dict]:
    events, _ = read_events("war_room", 0, root=root)
    out: list[dict] = []
    for event in events:
        if event.type != "Toast":
            continue
        if kind is not None and event.payload.get("kind") != kind:
            continue
        out.append(event.payload)
    return out


def test_epic_ready_when_all_features_completed(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)
    assert epic_ready_to_close("epic_001", root=root) is True


def test_terminal_child_does_not_clear_unverified_repair(tmp_path: Path) -> None:
    import json

    root = _epic_board(tmp_path)
    ledger = root / ".cascade/executions.json"
    ledger.parent.mkdir(exist_ok=True)
    ledger.write_text(json.dumps({"actions": {"repair": {
        "kind": "feature_repair", "repair_route": "open_review",
        "feature_id": "feat_001", "generation": 3, "phase": "delivery_pending",
    }}}))
    assert not epic_ready_to_close("epic_001", root=root)
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "child_repair_verification_pending"
    assert result.blocker_ids == ("feat_001",)


def test_unexecuted_disposition_leaves_feature_review_as_epic_gate(tmp_path):
    import json
    from cascade.review import feature_review_pending

    root = _epic_board(tmp_path)
    state = root / ".cascade"
    state.mkdir(exist_ok=True)
    (state / "executions.json").write_text(json.dumps({"actions": {"repair": {
        "kind": "feature_repair", "repair_route": "open_review",
        "feature_id": "feat_001", "generation": 1, "phase": "superseded_unexecuted",
    }}}))
    for closed in (False, True):
        (state / "reviews.json").write_text(json.dumps({"feat_001": {
            "closed": closed, "source_branch": "feat/feat_001", "target_branch": "epic/epic_001",
        }}))
        assert feature_review_pending("feat_001", root=root) is (not closed)
        if closed:
            assert epic_ready_to_close("epic_001", root=root)


def test_epic_not_ready_when_child_feature_still_active(tmp_path: Path) -> None:
    root = _epic_board(tmp_path, feat_two_completed=False)
    assert epic_ready_to_close("epic_001", root=root) is False
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "child_features_incomplete"
    assert result.blocker_ids == ("feat_002",)


@pytest.mark.parametrize("disposition", [None, "replace_replan", "continue_reduced_scope"])
def test_epic_close_requires_explicit_reduced_scope_for_cancelled_feature(tmp_path, disposition):
    root = _epic_board(tmp_path, feat_two_completed=False)
    cancel_work_item("feat_002", "superseded by Feature one", root=root)
    if disposition is not None:
        choose_cancellation_disposition(root, "epic_001", "feat_002", disposition)

    assert epic_ready_to_close("epic_001", root=root) is (disposition == "continue_reduced_scope")
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    if disposition == "continue_reduced_scope":
        assert result.ok
        assert read_doc("epic_001", root=root).meta.status == "completed"
    else:
        assert not result.ok
        assert result.reason == "child_features_incomplete"
        assert result.blocker_ids == ("feat_002",)
    cancelled = read_doc("feat_002", root=root).meta
    assert cancelled.status == "cancelled"
    assert cancelled.cancellation_step == "complete"


@pytest.mark.parametrize("mismatch", ["cleanup", "reason", "time", "parent"])
def test_epic_close_refuses_unverified_cancellation(tmp_path, mismatch):
    from datetime import timedelta

    root = _epic_board(tmp_path, feat_two_completed=False)
    cancel_work_item("feat_002", "superseded", root=root)
    choose_cancellation_disposition(root, "epic_001", "feat_002", "continue_reduced_scope")
    if mismatch == "cleanup":
        child = read_doc("feat_002", root=root)
        child.meta.cancellation_step = "owned_artifact_teardown"
        child.meta.cancellation_error = "cleanup incomplete"
        write_doc(child, root=root)
    else:
        parent = read_doc("epic_001", root=root)
        feedback = parent.meta.cancellation_feedback[0]
        if mismatch == "reason":
            feedback.reason = "different cancellation"
        elif mismatch == "time":
            feedback.cancelled_at += timedelta(seconds=1)
        else:
            feedback.parent_id = "epic_002"
        write_doc(parent, root=root)
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "child_features_incomplete"
    assert result.blocker_ids == ("feat_002",)


def test_epic_close_waits_for_completed_feature_on_its_review_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active", children=["feat_001"])
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    commit_board(root)
    epic = ensure_integration_worktree(
        "epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root
    )
    feature = ensure_integration_worktree(
        "feature", "feat_001", branch="feat/feat_001", base_ref="HEAD", trunk=root
    )
    move_doc("feat_001", "completed", root=feature.path)
    assert merged_board(root).by_id["feat_001"].status == "completed"
    assert read_doc_in_worktree("feat_001", epic.path).meta.status == "backlog"

    assert epic_ready_to_close("epic_001", root=root) is False
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "child_features_incomplete"
    assert result.blocker_ids == ("feat_001",)

    state = root / ".cascade" / "reviews.json"
    state.write_text(
        json.dumps({"feat_001": {
            "url": "https://github.example/pull/1",
            "number": "1",
            "forge": "github",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "closed": True,
        }}),
        encoding="utf-8",
    )
    import cascade.review as review
    from tests.test_stacked_review_recovery import _accepted

    sha = review.head_sha(epic.path)
    row = review._update_record(root, "feat_001", {"source_head": sha})
    snapshot = _accepted(row, sha, sha)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: snapshot)
    monkeypatch.setattr(review, "_sync_merged_target", lambda *_args: review.head_sha(epic.path))
    monkeypatch.setattr(review, "push_branch", lambda *_args: None)

    snapshot["post_merge_ci"]["state"] = "pending"
    reconcile_feature_review_completions(root)
    assert read_doc_in_worktree("feat_001", epic.path).meta.status == "completed"
    assert epic_ready_to_close("epic_001", root=root)
    from cascade.war_room.serialize import board_view_from_index

    active = board_view_from_index(merged_board(root), root=root)["epics"]["2_active"]
    assert active[0]["team_phase"] == "preparing_pr"
    snapshot["post_merge_ci"]["state"] = "red"
    reconcile_feature_review_completions(root)
    assert read_doc_in_worktree("feat_001", epic.path).meta.status == "completed"
    assert epic_ready_to_close("epic_001", root=root) is True


def test_epic_without_minted_features_is_not_ready(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Empty epic", tier="epic", status="active")

    assert epic_ready_to_close("epic_001", root=root) is False
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "no_child_features"
    assert read_doc("epic_001", root=root).meta.status == "active"


def test_epic_not_ready_while_completed_feature_awaits_review(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)
    state = root / ".cascade" / "reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/pull/1",
                    "source_branch": "feat/feat_001",
                    "target_branch": "epic/epic_001",
                    "forge": "github",
                    "closed": False,
                }
            }
        ),
        encoding="utf-8",
    )

    assert epic_ready_to_close("epic_001", root=root) is False
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "pending_feature_review"


def test_human_confirm_moves_epic_and_emits_event(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)

    assert confirm_epic_complete("epic_001", "human", root=root) is True

    epic = read_doc("epic_001", root=root)
    assert epic.meta.status == "completed"
    assert epic.meta.path.parent.name == "3_completed"

    events, _ = read_events("war_room", 0, root=root)
    completed = [event for event in events if event.type == "EpicCompleted"]
    assert len(completed) == 1
    assert completed[0].payload == {"epic_id": "epic_001"}
    assert completed[0].dest == "war_room"


def test_boss_confirm_refused_epic_stays_active(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)

    assert confirm_epic_complete("epic_001", "boss", root=root) is False

    epic = read_doc("epic_001", root=root)
    assert epic.meta.status == "active"
    assert epic.meta.path.parent.name == "2_active"
    events, _ = read_events("war_room", 0, root=root)
    assert not any(event.type == "EpicCompleted" for event in events)


def test_human_confirm_idempotent_when_epic_already_completed(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)

    assert confirm_epic_complete("epic_001", "human", root=root) is True
    assert confirm_epic_complete("epic_001", "human", root=root) is True

    events, _ = read_events("war_room", 0, root=root)
    completed = [event for event in events if event.type == "EpicCompleted"]
    assert len(completed) == 1


def test_repeated_close_reuses_persisted_epic_review_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _epic_board(tmp_path)
    original = EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url="https://github.com/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="open",
    )
    persist_epic_review_snapshot("epic_001", original, root=root)
    monkeypatch.setattr("cascade.review.detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda *_args, **_kwargs: {"state": "open"},
    )
    monkeypatch.setattr(
        "cascade.review.ensure_epic_review",
        lambda *_args, **_kwargs: pytest.fail("must not create or find another review"),
    )

    result = confirm_epic_complete_result("epic_001", "human", root=root)

    assert not result.ok and result.reason == "pending_epic_review"
    assert result.review_url == original.review_url
    assert result.source_branch == original.source_branch
    assert result.target_branch == original.target_branch
    assert result.forge_state == "open"

    def fail_lookup(*_args, **_kwargs):
        raise GitError("offline")

    monkeypatch.setattr("cascade.review.merge_request_snapshot", fail_lookup)
    blocked = confirm_epic_complete_result("epic_001", "human", root=root)

    assert blocked.review_url == original.review_url
    assert blocked.close_stage == "blocked"
    assert blocked.blocker is not None
    assert blocked.blocker.code == "review_lookup_failed"
    assert blocked.blocker.retryable


def test_non_human_confirm_refused_even_when_epic_already_completed(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)
    assert confirm_epic_complete("epic_001", "human", root=root) is True

    assert confirm_epic_complete("epic_001", "feature_lead", root=root) is False

    events, _ = read_events("war_room", 0, root=root)
    assert len([e for e in events if e.type == "EpicCompleted"]) == 1


def test_open_human_comment_on_epic_blocks(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)
    comment_id = comment("epic_001", "Scope", "wait", author="human", root=root)

    assert epic_ready_to_close("epic_001", root=root) is False
    result = confirm_epic_complete_result("epic_001", "human", root=root)
    assert result.reason == "open_human_comments"
    assert result.blocker_ids == (comment_id,)
    assert read_doc("epic_001", root=root).meta.status == "active"


def test_on_feature_completed_surfaces_prompt_when_last_feature_done(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active", children=["feat_001"])
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    reset_epic_close_prompt_surfaces()
    on_feature_completed("feat_001", root=root)
    assert _war_room_toasts(root, kind="epic_ready_to_close") == []

    move_doc("feat_002", "completed", root=root)
    on_feature_completed("feat_002", root=root)
    toasts = _war_room_toasts(root, kind="epic_ready_to_close")
    assert len(toasts) == 1
    assert toasts[0]["epic_id"] == "epic_001"
    assert toasts[0]["kind"] == "epic_ready_to_close"
    assert toasts[0]["id"] == "epic_001"


def test_surface_prompt_idempotent_within_process(tmp_path: Path) -> None:
    root = _epic_board(tmp_path)
    reset_epic_close_prompt_surfaces()

    surface_epic_close_prompt("epic_001", root=root)
    surface_epic_close_prompt("epic_001", root=root)
    surface_epic_close_prompt("epic_001", root=root)

    assert len(_war_room_toasts(root, kind="epic_ready_to_close")) == 1


def test_close_prompt_retries_after_queue_append_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _epic_board(tmp_path)
    reset_epic_close_prompt_surfaces()
    real_append = epic_complete_module.append_event
    attempts = 0

    def append_once_failed(*args, **kwargs):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise OSError("queue unavailable")
        return real_append(*args, **kwargs)

    monkeypatch.setattr(epic_complete_module, "append_event", append_once_failed)
    with pytest.raises(OSError, match="queue unavailable"):
        surface_epic_close_prompt("epic_001", root=root)
    surface_epic_close_prompt("epic_001", root=root)
    surface_epic_close_prompt("epic_001", root=root)

    assert attempts == 2
    assert len(_war_room_toasts(root, kind="epic_ready_to_close")) == 1


def test_feature_linked_by_parent_not_in_epic_children(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active", children=[])
    add_doc(
        root,
        id="feat_001",
        title="Only feature",
        tier="feature",
        status="completed",
        parent="epic_001",
    )

    assert epic_ready_to_close("epic_001", root=root) is True
    assert confirm_epic_complete("epic_001", "human", root=root) is True


def test_epic_approval_updates_owner_without_changing_trunk_backlog(tmp_path):
    from cascade.approvals import _set_epic_plan_approved

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="backlog")
    commit_board(root)
    epic = ensure_integration_worktree(
        "epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root
    )
    move_doc("epic_001", "active", root=epic.path)
    assert _set_epic_plan_approved("epic_001", root=root)
    assert not _set_epic_plan_approved("epic_001", root=root)
    assert read_doc_in_worktree("epic_001", root).meta.plan_approved_at is None
    move_doc("epic_001", "completed", root=epic.path)
    assert read_doc_in_worktree("epic_001", epic.path).meta.plan_approved_at is not None


def test_authorized_close_request_replays_one_scope_after_restart(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    root = _epic_board(tmp_path, feat_two_completed=False)
    close = epic_complete_module.confirm_epic_complete_result
    assert not close("epic_001", "boss", root=root).ok
    request = epic_complete_module._close_request_path(root, "epic_001")
    assert not request.exists()
    with ThreadPoolExecutor(max_workers=2) as callers:
        results = list(callers.map(lambda _: close("epic_001", "human", root=root), range(2)))
    assert all(row.blocker_ids == ("feat_002",) for row in results)
    assert json.loads(request.read_text())["children"] == ["feat_001", "feat_002"]
    receipt = request.stat().st_ino
    assert not close("epic_001", "human", root=root).ok
    assert request.stat().st_ino == receipt

    move_doc("feat_002", "completed", root=root)
    epic_complete_module.reset_epic_close_prompt_surfaces()
    epic_complete_module.resume_requested_closeout("epic_001", root=root)
    epic_complete_module.resume_requested_closeout("epic_001", root=root)
    assert read_doc("epic_001", root=root).meta.status == "completed"
    events, _ = read_events("war_room", 0, root=root)
    assert sum(event.type == "EpicCompleted" for event in events) == 1
