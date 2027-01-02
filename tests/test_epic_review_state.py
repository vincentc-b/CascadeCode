"""Typed persistence for the epic implementation-review close stage."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest


from cascade.board.errors import GitError, NotFound
from cascade.board.store import list_board, read_doc
from cascade.review import (
    EpicCloseBlocker,
    EpicReviewSnapshot,
    epic_review_snapshot,
    persist_epic_review_snapshot,
    poll_feature_reviews,
    reconcile_feature_review_completions,
    record_feature_review_evidence,
    refresh_epic_review_snapshot,
)
from cascade.tracking import ReviewNotFound
from cascade.war_room.serialize import (
    board_view_from_index,
    epic_review_snapshot_to_dict,
    work_doc_to_dict,
)
from tests.support import add_doc, make_repo


def _green_post_merge_ci(merge_sha: str, target_sha: str) -> dict[str, object]:
    return {
        "state": "green",
        "merge_sha": merge_sha,
        "observed_target_sha": target_sha,
        "required_check_policy": {
            "available": True,
            "source_head": merge_sha,
            "target_head": target_sha,
            "required": ["tests"],
        },
        "required_check_results": {
            "available": True,
            "source_head": merge_sha,
            "target_head": target_sha,
            "statuses": {"tests": "success"},
            "checks": {
                "tests": {
                    "status": "success",
                    "source_head": merge_sha,
                    "generation": 1,
                }
            },
        },
    }


def _observed_epic_snapshot(generation: int) -> EpicReviewSnapshot:
    merge_sha = str(generation) * 40
    target_sha = chr(ord("a") + generation) * 40
    return EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url="https://github.example/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="merged",
        generation=generation,
        observation_identity=f"observation-{generation}",
        accepted_merge_sha=merge_sha,
        observed_target_sha=target_sha,
        post_merge_ci=_green_post_merge_ci(merge_sha, target_sha),
    )


def test_epic_review_snapshot_round_trips_all_close_fields(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    snapshot = EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url="https://github.example/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="open",
    )

    persist_epic_review_snapshot("epic_001", snapshot, root=root)

    assert epic_review_snapshot("epic_001", root=root) == snapshot
    record = json.loads((root / ".cascade" / "reviews.json").read_text())["epic_001"]
    assert record["kind"] == "epic_close"
    assert record["review_url"] == snapshot.review_url


def test_verified_epic_snapshot_keeps_independent_closure_receipts(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    snapshot = EpicReviewSnapshot(
        stage="completed",
        review_url="https://github.example/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="merged",
        generation=3,
        observation_identity="observation-3",
        accepted_merge_sha="a" * 40,
        observed_target_sha="b" * 40,
        post_merge_ci=_green_post_merge_ci("a" * 40, "b" * 40),
        board_fingerprint="board-proof",
        sync_receipt={
            "ok": True,
            "local_sha": "b" * 40,
            "remote_sha": "b" * 40,
            "sync_result": "current",
            "board_fingerprint": "sync-board-proof",
        },
        verified_closure=True,
    )

    deferred = replace(snapshot, sync_receipt={
        **snapshot.sync_receipt, "retirement_pending": True, "reason": "checkout dirty",
        "prerequisite": "Save local changes",
    })
    delivery = epic_review_snapshot_to_dict(deferred)["delivery"]
    assert delivery["trunk_sync"]["retirement_pending"]
    assert delivery["trunk_sync"]["prerequisite"] == "Save local changes"
    assert delivery["verified_closure"]["verified"] and not delivery["next_prerequisite"]
    pending = replace(snapshot, stage="implementation_review_pending", verified_closure=False)
    assert persist_epic_review_snapshot("epic_001", pending, root=root)
    assert persist_epic_review_snapshot("epic_001", snapshot, root=root, expected=pending)
    assert not persist_epic_review_snapshot("epic_001", pending, root=root, expected=pending)
    assert not persist_epic_review_snapshot("epic_001", pending, root=root)
    assert refresh_epic_review_snapshot("epic_001", root=root) == snapshot

    assert epic_review_snapshot("epic_001", root=root) == snapshot
    assert epic_review_snapshot_to_dict(snapshot)["delivery"]["verified_closure"] == {
        "state": "verified",
        "verified": True,
    }


def test_verified_merge_survives_incomplete_checkout_and_ci_diagnostics(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "epic_001": {
                    "kind": "epic_close",
                    "stage": "completed",
                    "review_url": "https://github.example/acme/project/pull/17",
                    "source_branch": "epic/epic_001",
                    "target_branch": "main",
                    "forge_state": "merged",
                    "accepted_merge_sha": "a" * 40,
                    "observed_target_sha": "b" * 40,
                    "post_merge_ci": {"state": "green"},
                    "board_fingerprint": "board-proof",
                    "sync_receipt": {"ok": True, "remote_sha": "b" * 40},
                    "verified_closure": True,
                }
            }
        ),
        encoding="utf-8",
    )

    loaded = epic_review_snapshot("epic_001", root=root)

    assert loaded is not None
    assert loaded.verified_closure
    assert persist_epic_review_snapshot("epic_001", loaded, root=root, expected=loaded)
    delivery = epic_review_snapshot_to_dict(loaded)["delivery"]
    assert delivery["merge_ci"]["state"] == "unavailable"
    assert delivery["trunk_sync"]["state"] == "unavailable"
    assert delivery["verified_closure"] == {"state": "verified", "verified": True}
    assert delivery["next_prerequisite"] is None


def test_health_poll_preserves_exact_epic_close_evidence(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    observed = _observed_epic_snapshot(3)
    snapshot = replace(
        observed, stage="completed",
        post_merge_ci={
            **observed.post_merge_ci,
            "required_check_policy": {
                "available": True,
                "source_head": observed.accepted_merge_sha,
                "target_head": observed.observed_target_sha,
                "required": [],
                "confirmed_empty": True,
            },
        },
        board_fingerprint="board-proof",
        sync_receipt={
            "ok": True,
            "local_sha": observed.observed_target_sha,
            "remote_sha": observed.observed_target_sha,
            "board_fingerprint": "sync-board-proof",
        },
        verified_closure=True,
    )
    assert persist_epic_review_snapshot("epic_001", snapshot, root=root)

    health = {
        "target_revision": "a" * 40,
        "post_merge_ci": snapshot.post_merge_ci,
        "review_health": {"state": "green"},
    }
    assert record_feature_review_evidence("epic_001", health, root=root)
    assert epic_review_snapshot("epic_001", root=root) == snapshot
    assert not record_feature_review_evidence(
        "epic_001", {**health, "review_health": {"checks": "invalid"}}, root=root,
    )
    assert epic_review_snapshot("epic_001", root=root) == snapshot


@pytest.mark.parametrize("missing", [
    {"forge_state": "closed"}, {"review_url": None},
    {"target_branch": None}, {"source_branch": None},
])
def test_verified_epic_snapshot_requires_observed_merge(missing) -> None:
    with pytest.raises(ValueError, match="merged review observation"):
        replace(_observed_epic_snapshot(3), stage="completed", verified_closure=True, **missing)


def test_epic_close_writers_reject_intervening_observation_generation(
    tmp_path: Path,
) -> None:
    """A stale close cannot replace a newer observation."""

    root = make_repo(tmp_path)
    observed = _observed_epic_snapshot(3)
    advanced = _observed_epic_snapshot(4)
    persist_epic_review_snapshot("epic_001", observed, root=root)
    persist_epic_review_snapshot("epic_001", advanced, root=root)

    assert not persist_epic_review_snapshot(
        "epic_001",
        replace(
            advanced,
            stage="completed",
            board_fingerprint="board-3",
            sync_receipt={
                "ok": True,
                "local_sha": advanced.observed_target_sha,
                "remote_sha": advanced.observed_target_sha,
                "board_fingerprint": "sync-board-3",
            },
            verified_closure=True,
        ),
        root=root,
        expected=observed,
    )

    current = epic_review_snapshot("epic_001", root=root)
    assert current == advanced
    assert current.verified_closure is False


def test_feature_review_maintenance_ignores_epic_close_record(tmp_path: Path, monkeypatch) -> None:
    root = make_repo(tmp_path)
    persist_epic_review_snapshot(
        "epic_001",
        EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url="https://github.example/acme/project/pull/17",
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="merged",
        ),
        root=root,
    )

    def reject_feature_lookup(*_args, **_kwargs):
        pytest.fail("Epic close records belong to Epic completion")

    monkeypatch.setattr("cascade.review.merge_request_snapshot", reject_feature_lookup)
    poll_feature_reviews(root)
    assert reconcile_feature_review_completions(root) == []


def test_epic_review_snapshot_loads_legacy_merge_request_record(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "epic_001": {
                    "url": "https://gitlab.example/acme/project/-/merge_requests/3",
                    "source_branch": "epic/epic_001",
                    "target_branch": "main",
                    "closed": False,
                }
            }
        ),
        encoding="utf-8",
    )

    loaded = epic_review_snapshot("epic_001", root=root)

    assert loaded is not None
    assert loaded.stage == "implementation_review_pending"
    assert loaded.forge_state == "open"


@pytest.mark.parametrize(
    "url", ["javascript:alert(1)", "/pull/1", "https://u:p@example/pull/1"]
)
def test_epic_review_snapshot_rejects_unsafe_review_urls(url: str) -> None:
    with pytest.raises(ValueError, match="review URL"):
        EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url=url,
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="open",
        )


def test_blocked_snapshot_requires_structured_actionable_details() -> None:
    with pytest.raises(ValueError, match="actionable blocker"):
        EpicReviewSnapshot(stage="blocked")

    snapshot = EpicReviewSnapshot(
        stage="blocked",
        forge_state="unknown",
        blocker=EpicCloseBlocker(
            code="review_lookup_failed",
            message="Retry after restoring forge connectivity.",
            retryable=True,
        ),
    )
    assert snapshot.blocker is not None and snapshot.blocker.retryable


@pytest.mark.parametrize(
    "snapshot",
    [
        EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url="https://github.example/acme/project/pull/17",
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="open",
        ),
        EpicReviewSnapshot(
            stage="blocked",
            review_url="https://github.example/acme/project/pull/17",
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="unknown",
            blocker=EpicCloseBlocker(
                code="review_lookup_failed",
                message="Retry after restoring forge connectivity.",
                retryable=True,
            ),
        ),
    ],
)
def test_board_and_doc_serialize_the_same_epic_review_state(
    tmp_path: Path, snapshot: EpicReviewSnapshot
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    persist_epic_review_snapshot("epic_001", snapshot, root=root)

    board = board_view_from_index(list_board(root), root=root)
    doc = work_doc_to_dict(read_doc("epic_001", root=root), root=root)

    board_state = board["epics"]["1_backlog"][0]["implementation_review"]
    assert board_state == doc["meta"]["implementation_review"]
    assert {
        key: board_state[key]
        for key in (
            "close_stage",
            "review_url",
            "source_branch",
            "target_branch",
            "forge_state",
            "blocker",
        )
    } == {
        "close_stage": snapshot.stage,
        "review_url": snapshot.review_url,
        "source_branch": snapshot.source_branch,
        "target_branch": snapshot.target_branch,
        "forge_state": snapshot.forge_state,
        "blocker": (
            {
                "code": snapshot.blocker.code,
                "message": snapshot.blocker.message,
                "retryable": snapshot.blocker.retryable,
            }
            if snapshot.blocker
            else None
        ),
    }
    assert board_state["delivery"]["generation"] == snapshot.generation
    assert board_state["delivery"]["verified_closure"]["verified"] is False


@pytest.mark.parametrize("stage", ["implementation_review_pending", "blocked"])
def test_epic_with_unresolved_close_review_stays_in_active_board_column(
    tmp_path: Path, stage: str
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="completed")
    blocker = (
        EpicCloseBlocker(
            code="review_lookup_failed", message="Retry review lookup.", retryable=True
        )
        if stage == "blocked"
        else None
    )
    persist_epic_review_snapshot(
        "epic_001",
        EpicReviewSnapshot(
            stage=stage,
            review_url="https://github.example/acme/project/pull/17",
            source_branch="epic/epic_001",
            target_branch="main",
            forge_state="open" if blocker is None else "unknown",
            blocker=blocker,
        ),
        root=root,
    )

    board = board_view_from_index(list_board(root), root=root)

    assert [row["id"] for row in board["epics"]["2_active"]] == ["epic_001"]
    assert board["epics"]["3_completed"] == []
    assert (
        board["epics"]["2_active"][0]["implementation_review"]["close_stage"] == stage
    )


def test_epic_moves_to_completed_column_after_review_close_reconciles(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Root epic", tier="epic", status="completed")
    persist_epic_review_snapshot(
        "epic_001",
        EpicReviewSnapshot(stage="completed", forge_state="merged"),
        root=root,
    )

    board = board_view_from_index(list_board(root), root=root)

    assert board["epics"]["2_active"] == []
    assert [row["id"] for row in board["epics"]["3_completed"]] == ["epic_001"]


def test_refresh_reconstructs_pending_review_and_persists_forge_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    original = EpicReviewSnapshot(
        stage="blocked",
        review_url="https://github.com/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        blocker=EpicCloseBlocker(
            code="review_lookup_failed", message="Retry forge lookup.", retryable=True
        ),
    )
    persist_epic_review_snapshot("epic_001", original, root=root)
    monkeypatch.setattr("cascade.review.detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda _root, review, **kw: {"state": "OPEN", "url": review.url},
    )

    refreshed = refresh_epic_review_snapshot("epic_001", root=root)

    assert refreshed == EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url=original.review_url,
        source_branch=original.source_branch,
        target_branch=original.target_branch,
        forge_state="open",
    )
    assert epic_review_snapshot("epic_001", root=root) == refreshed

    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda _root, review, **kw: dict(state="merged", url=review.url,
                                          source_branch=review.source_branch, target_branch=review.target_branch),
    )
    merged = refresh_epic_review_snapshot("epic_001", root=root)
    assert merged is not None
    assert merged.stage == "completed" and merged.verified_closure
    assert merged.forge_state == "merged"


@pytest.mark.parametrize(
    ("error", "code", "retryable"),
    [
        (ReviewNotFound("gone"), "review_missing", False),
        (NotFound("gone"), "review_missing", False),
        (GitError("offline"), "review_lookup_failed", True),
    ],
)
def test_refresh_persists_actionable_lookup_blocker_without_replacing_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    code: str,
    retryable: bool,
) -> None:
    root = make_repo(tmp_path)
    original = EpicReviewSnapshot(
        stage="implementation_review_pending",
        review_url="https://github.com/acme/project/pull/17",
        source_branch="epic/epic_001",
        target_branch="main",
        forge_state="open",
    )
    persist_epic_review_snapshot("epic_001", original, root=root)
    monkeypatch.setattr("cascade.review.detect_forge", lambda _root: "github")

    def fail_lookup(_root: Path, _review: object, **kwargs) -> dict[str, object]:
        raise error

    monkeypatch.setattr("cascade.review.merge_request_snapshot", fail_lookup)

    refreshed = refresh_epic_review_snapshot("epic_001", root=root)

    assert refreshed is not None and refreshed.stage == "blocked"
    assert refreshed.review_url == original.review_url
    assert refreshed.source_branch == original.source_branch
    assert refreshed.target_branch == original.target_branch
    assert refreshed.blocker is not None
    assert (refreshed.blocker.code, refreshed.blocker.retryable) == (code, retryable)


@pytest.mark.parametrize("change", [
    {"url": "https://github.example/other/project/pull/17"}, {"url": None},
    {"target_branch": "other"}, {"target_branch": None}, {"source_branch": "epic/epic_002"},
    {"state": "closed"}, {"state": "unknown"}, {"state": "open"},
])
def test_only_original_merged_review_closes(tmp_path, monkeypatch, change):
    from cascade.boss.epic_complete import epic_completed_recorded, try_complete_epic_result

    root = make_repo(tmp_path)
    pending = replace(_observed_epic_snapshot(1), forge_state="open")
    persist_epic_review_snapshot("epic_001", pending, root=root)
    live = dict(state="merged", url=pending.review_url, source_branch=pending.source_branch, target_branch="main")
    monkeypatch.setattr("cascade.review.detect_forge", lambda _: "github")
    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *a, **kw: {**live, **change})
    assert not try_complete_epic_result("epic_001", root=root).ok
    assert not epic_completed_recorded("epic_001", root=root)
    assert not epic_review_snapshot("epic_001", root=root).verified_closure


@pytest.mark.parametrize("ci", [None, "pending", "red"])
def test_published_epic_ignores_child_state_and_cleanup_failure(tmp_path, monkeypatch, ci):
    from cascade.boss import epic_complete
    from cascade.watchdog.events import read_events

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Stale local plan", tier="epic", status="active")
    pending = EpicReviewSnapshot(
        stage="implementation_review_pending", review_url="https://github.com/o/r/pull/17",
        source_branch="epic/epic_001", target_branch="main", forge_state="open",
    )
    persist_epic_review_snapshot("epic_001", pending, root=root)
    live = dict(state="merged", url=pending.review_url, source_branch=pending.source_branch, target_branch="main")
    if ci:
        live.update(merge_sha="a" * 40, post_merge_ci={"state": ci, "merge_sha": "a" * 40})

    def fail(*a, **kw):
        pytest.fail("must not inspect children or rebuild the board after publication")

    def cleanup(*a):
        assert epic_complete.epic_completed_recorded("epic_001", root=root)
        raise OSError("checkout is busy")

    monkeypatch.setattr("cascade.review.detect_forge", lambda _: "github")
    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *a, **kw: live)
    monkeypatch.setattr(epic_complete, "_epic_close_blocker", fail)
    monkeypatch.setattr("cascade.review.reconcile_feature_review_completions", fail)
    monkeypatch.setattr("cascade.workspace.integration_worktree.refresh_merged_board", fail)
    monkeypatch.setattr(epic_complete, "_finish_epic_retirement", cleanup)
    assert epic_complete.confirm_epic_complete_result("epic_001", "human", root=root).ok
    monkeypatch.setattr("cascade.review.merge_request_snapshot", fail)
    assert epic_complete.try_complete_epic_result("epic_001", root=root).ok
    assert sum(e.type == "EpicCompleted" for e in read_events("war_room", 0, root=root)[0]) == 1
    for focused in (True, False):
        board = board_view_from_index(list_board(root), root=root, focused=focused)
        assert not board["epics"]["2_active"]
        row, = board["epics"]["3_completed"]
        assert row["team_phase"] == "closed" and row["status"] == "completed"
        assert row["implementation_review"]["delivery"]["verified_closure"]["verified"]


def test_remote_completion_survives_later_check_results_and_stale_polls(tmp_path):
    root = make_repo(tmp_path)
    observed = _observed_epic_snapshot(1)
    ci = observed.post_merge_ci
    delivered = replace(
        observed, stage="completed", landed_source_sha="e" * 40,
        board_fingerprint="verified-board", post_merge_ci={**ci, "state": "pending"},
        verified_closure=True,
    )
    assert persist_epic_review_snapshot("epic_001", delivered, root=root)

    def observe(check):
        return record_feature_review_evidence("epic_001", {
            "state": "merged", "url": delivered.review_url, "source_branch": delivered.source_branch,
            "target_branch": delivered.target_branch, "source_revision": delivered.landed_source_sha,
            "target_revision": delivered.observed_target_sha, "merge_sha": check["merge_sha"],
            "post_merge_ci": check,
        }, root=root)

    assert observe({**ci, "state": "red"})
    current = epic_review_snapshot("epic_001", root=root)
    assert current.stage == "completed" and current.verified_closure
    assert current.post_merge_ci["state"] == "red"
    observe({**ci, "merge_sha": "d" * 40})
    assert epic_review_snapshot("epic_001", root=root).post_merge_ci["state"] == "red"
    assert observe(ci)
    current = epic_review_snapshot("epic_001", root=root)
    assert current.post_merge_ci["state"] == "green" and current.verified_closure
    assert current.sync_receipt == {}
