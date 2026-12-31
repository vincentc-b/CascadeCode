"""Completion reconciliation rules (task_004)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import cascade.review as review

from cascade.board.store import list_board, move_doc, read_doc, write_doc
from cascade.board.errors import GitError
from cascade.boss.epic_complete import try_complete_epic
from cascade.boss.rollup import try_complete_feature, write_closeout
from cascade.completion_reconcile import reconcile_completion
from cascade.review import (
    EpicReviewSnapshot,
    epic_review_snapshot,
    persist_epic_review_snapshot,
)
from cascade.war_room.serialize import board_view_from_index
from cascade.watchdog.events import read_events
from tests.support import add_doc, commit_board, make_repo


def test_completion_failure_does_not_block_other_teams(tmp_path, monkeypatch, caplog):
    root = make_repo(tmp_path, git=False)
    for number in (1, 2):
        add_doc(root, id=f"epic_{number:03}", title="Epic", tier="epic", status="active")
        add_doc(root, id=f"feat_{number:03}", title="Feature", tier="feature",
                status="active", parent=f"epic_{number:03}")
    attempted = []

    def complete(work_id, **kwargs):
        attempted.append(work_id)
        if work_id.endswith("001"):
            raise GitError("publication temporarily unavailable")

    monkeypatch.setattr("cascade.completion_reconcile.try_complete_feature", complete)
    monkeypatch.setattr("cascade.completion_reconcile.try_complete_epic", complete)
    for _ in range(2):
        reconcile_completion(root)
    assert attempted == ["feat_001", "feat_002", "epic_001", "epic_002"] * 2
    assert "Feature completion failed for feat_001; will retry" in caplog.text
    assert "Epic completion failed for epic_001; will retry" in caplog.text


def _feature_with_tasks(root: Path) -> None:
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=["task_001"],
    )
    add_doc(
        root,
        id="task_001",
        title="Task",
        tier="task",
        status="completed",
        parent="feat_001",
    )


def test_open_merge_request_blocks_terminal_feature_completion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _feature_with_tasks(root)
    write_closeout("feat_001", "Done.", root=root)
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr("cascade.review.ensure_feature_review", lambda *_args, **_kwargs: None)

    reconcile_completion(root)

    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "active"
    assert feature.meta.path.parent.name == "2_active"
    epic_events, _ = read_events("epic_001", 0, root=root)
    assert not any(event.type == "FeatureCompleted" for event in epic_events)


def test_legacy_closed_review_without_exact_acceptance_stays_pending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _feature_with_tasks(root)
    state_path = root / ".cascade" / "reviews.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/o/r/pull/1",
                    "number": "1",
                    "forge": "github",
                    "source_branch": "feat/feat_001",
                    "target_branch": "epic/epic_001",
                    "draft": False,
                    "closed": True,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    move_doc("feat_001", "completed", root=root)

    first = reconcile_completion(root)
    assert first["features"] == []

    epic_events, _ = read_events("epic_001", 0, root=root)
    completed = [event for event in epic_events if event.type == "FeatureCompleted"]
    assert completed == []

    second = reconcile_completion(root)
    assert second["features"] == []
    epic_events, _ = read_events("epic_001", 0, root=root)
    assert not any(e.type == "FeatureCompleted" for e in epic_events)


def test_reconcile_completes_only_after_accepted_merge_reaches_epic_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _feature_with_tasks(root)
    move_doc("feat_001", "completed", root=root)
    commit_board(root, "target base")
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    (root / "delivery.txt").write_text("delivery\n", encoding="utf-8")
    commit_board(root, "accepted merge")
    accepted = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "branch", "feat/feat_001", accepted], cwd=root, check=True)
    from cascade.workspace.integration_worktree import create_integration_worktree

    epic = create_integration_worktree(
        "epic", "epic_001", branch="epic/epic_001", base_ref=base, trunk=root
    )
    record = review._store_review_generation(
        root,
        "feat_001",
        {
            "url": "https://example.test/pulls/2",
            "forge": "github",
            "number": "2",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "source_head": accepted,
            "target_head": base,
        },
        generation=1,
        action_id="repair:1",
    )
    heads = {"available": True, "source_head": accepted, "target_head": accepted}
    snapshot = {
        "state": "merged",
        "url": record["url"],
        "source_branch": record["source_branch"],
        "target_branch": record["target_branch"],
        "source_revision": accepted,
        "target_revision": accepted,
        "merge_sha": accepted,
        "post_merge_ci": {
            "state": "green",
            "merge_sha": accepted,
            "observed_target_sha": accepted,
            "required_check_policy": {**heads, "required": ["ci"]},
            "required_check_results": {
                **heads,
                "statuses": {"ci": "success"},
                "checks": {
                    "ci": {"status": "success", "source_head": accepted, "generation": 1}
                },
            },
        },
    }
    assert review._accept_current_review_generation("feat_001", record, snapshot, root=root)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda _root, _mr: snapshot)
    monkeypatch.setattr(review, "review_enabled", lambda _root: True)

    assert reconcile_completion(root)["features"] == []
    subprocess.run(
        ["git", "merge", "--ff-only", accepted], cwd=epic.path, check=True
    )
    assert reconcile_completion(root)["features"] == ["feat_001"]
    assert reconcile_completion(root)["features"] == []


def test_reconcile_completes_epic_when_all_persisted_children_done(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="One",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Two",
        tier="feature",
        status="completed",
        parent="epic_001",
    )

    result = reconcile_completion(root)

    assert result["epics"] == ["epic_001"]
    epic = read_doc("epic_001", root=root)
    assert epic.meta.status == "completed"
    war_events, _ = read_events("war_room", 0, root=root)
    assert len([e for e in war_events if e.type == "EpicCompleted"]) == 1


def test_reconcile_pulled_epic_only_after_its_review_merges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    review = EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url="https://github.example/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="open",
    )
    persist_epic_review_snapshot("epic_001", review, root=root)
    forge_state = "open"

    def refresh(_epic_id: str, *, root: Path, observation=None) -> EpicReviewSnapshot:
        return EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url=review.review_url,
            source_branch=review.source_branch,
            target_branch=review.target_branch,
            forge_state=forge_state,
        )

    monkeypatch.setattr("cascade.boss.epic_complete.refresh_epic_review_snapshot", refresh)
    assert reconcile_completion(root)["epics"] == []
    assert epic_review_snapshot("epic_001", root=root) == review
    board = board_view_from_index(list_board(root), root=root)
    assert [row["id"] for row in board["epics"]["2_active"]] == ["epic_001"]

    forge_state = "merged"
    # A forge merge alone cannot authorize completion. Replay the durable
    # receipt that survives retirement of the integration checkout.
    assert reconcile_completion(root)["epics"] == []
    from dataclasses import replace
    from tests.test_epic_review_state import _green_post_merge_ci

    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    persist_epic_review_snapshot(
        "epic_001",
        replace(
            review, stage="completed", forge_state="merged", verified_closure=True,
            generation=1, observation_identity="merged-17", board_fingerprint="board",
            accepted_merge_sha=sha, observed_target_sha=sha,
            post_merge_ci=_green_post_merge_ci(sha, sha),
            sync_receipt={"ok": True, "local_sha": sha, "remote_sha": sha,
                          "board_fingerprint": "board"},
        ),
        root=root,
    )
    assert reconcile_completion(root)["epics"] == ["epic_001"]
    assert epic_review_snapshot("epic_001", root=root).stage == "completed"
    board = board_view_from_index(list_board(root), root=root)
    assert [row["id"] for row in board["epics"]["3_completed"]] == ["epic_001"]
    assert reconcile_completion(root)["epics"] == []
    war_events, _ = read_events("war_room", 0, root=root)
    assert len([event for event in war_events if event.type == "EpicCompleted"]) == 1


def test_incomplete_persisted_follow_up_blocks_epic_completion(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Done",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Follow-up",
        tier="feature",
        status="active",
        parent="epic_001",
    )

    result = reconcile_completion(root)

    assert result["epics"] == []
    assert read_doc("epic_001", root=root).meta.status == "active"
    assert try_complete_epic("epic_001", root=root) is False


def test_unminted_follow_up_suggestion_does_not_block_epic(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Only child",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    epic = read_doc("epic_001", root=root)
    epic.body = (
        epic.body.rstrip()
        + "\n\n## Follow-up\n\nSuggested `feat_002` (not accepted or minted).\n"
    )
    write_doc(epic, root=root)

    assert reconcile_completion(root)["epics"] == ["epic_001"]


def test_non_review_feature_completes_on_reconcile(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _feature_with_tasks(root)
    write_closeout("feat_001", "Shipped.", root=root)

    result = reconcile_completion(root)

    assert result["features"] == ["feat_001"]
    assert read_doc("feat_001", root=root).meta.status == "completed"
    epic_events, _ = read_events("epic_001", 0, root=root)
    assert any(event.type == "FeatureCompleted" for event in epic_events)


def test_try_complete_feature_review_merged_is_idempotent(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _feature_with_tasks(root)
    move_doc("feat_001", "completed", root=root)

    assert try_complete_feature("feat_001", root=root, review_merged=True) is True
    assert try_complete_feature("feat_001", root=root, review_merged=True) is True

    epic_events, _ = read_events("epic_001", 0, root=root)
    assert len([e for e in epic_events if e.type == "FeatureCompleted"]) == 1


def test_sweep_skips_retired_reviews_and_task_hook_observes_only_owner(tmp_path, monkeypatch):
    from cascade.boss.rollup import on_task_merged

    root = make_repo(tmp_path, git=False)
    for number in (1, 2, 3):
        epic = f"epic_{number:03}"
        feature = f"feat_{number:03}"
        state = "completed" if number == 1 else "active"
        add_doc(root, id=epic, title="Epic", tier="epic", status=state)
        add_doc(root, id=feature, title="Feature", tier="feature", parent=epic, status=state)
        review._store_review_generation(root, feature, {
            "url": f"https://example.test/pulls/{number}",
            "source_branch": f"feat/{feature}", "target_branch": f"epic/{epic}",
            "closed": True,
        }, generation=1, action_id=None)
    add_doc(root, id="task_002", title="Task", tier="task", parent="feat_002", status="completed")
    seen = []
    monkeypatch.setattr(review, "_read_merge_observation",
                        lambda trunk, row: seen.append(row["source_branch"]))
    review.reconcile_feature_review_completions(root)
    assert sorted(seen) == ["feat/feat_002", "feat/feat_003"]
    seen.clear()
    on_task_merged("task_002", root=root)
    assert seen == ["feat/feat_002"]
    seen.clear()
    review.reconcile_feature_review_completions(root, feature_ids={"feat_001"})
    assert seen == ["feat/feat_001"]


def test_retained_checkout_only_skips_clean_terminal_background_reads(tmp_path, monkeypatch):
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    child = add_doc(root, id="feat_001", title="Feature", tier="feature",
                    parent="epic_001", status="completed")
    create_integration_worktree("feature", "feat_001", branch="feat/feat_001", base_ref="HEAD", trunk=root)
    review._store_review_generation(root, "feat_001", {
        "url": "https://example.test/pulls/1",
        "source_branch": "feat/feat_001", "target_branch": "epic/epic_001",
        "closed": True,
    }, generation=1, action_id=None)
    seen = []
    monkeypatch.setattr(review, "_read_merge_observation",
                        lambda trunk, row: seen.append(row["source_branch"]))
    review.reconcile_feature_review_completions(root)
    assert not seen
    review.reconcile_feature_review_completions(root, feature_ids={"feat_001"})
    assert seen == ["feat/feat_001"]
    with monkeypatch.context() as patch:
        patch.setattr("cascade.feature.repair.current_feature_repair_records",
                      lambda ids, **kwargs: {"feat_001": {"phase": "active"}})
        review.reconcile_feature_review_completions(root)
        assert len(seen) == 2
    with monkeypatch.context() as patch:
        from cascade.task.action_recovery import ActionRecoveryUnavailable

        def unreadable(*args, **kwargs):
            raise ActionRecoveryUnavailable("unreadable ledger")

        patch.setattr("cascade.feature.repair._read_payload", unreadable)
        review.reconcile_feature_review_completions(root)
        assert len(seen) == 3
    child.meta.path.write_text(child.meta.path.read_text() + "\nOperator edit\n")
    review.reconcile_feature_review_completions(root)
    assert len(seen) == 4
    subprocess.run(["git", "add", "--", str(child.meta.path)], cwd=root, check=True)
    original = subprocess.check_output(
        ["git", "show", f"HEAD:{child.meta.path.relative_to(root)}"], cwd=root,
    )
    child.meta.path.write_bytes(original)
    review.reconcile_feature_review_completions(root)
    assert len(seen) == 5
    subprocess.run(["git", "add", "--", str(child.meta.path)], cwd=root, check=True)
    add_doc(root, id="task_001", title="Outstanding", tier="task",
            parent="feat_001", status="active")
    monkeypatch.setattr(review, "merged_board", list_board)
    review.reconcile_feature_review_completions(root)
    assert len(seen) == 6
