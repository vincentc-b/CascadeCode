"""Completion reconciliation wired into lifecycle hooks (task_005)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from cascade.automation import advance_work, poll_reviews, reset_automation_memory
from cascade.boss.rollup import on_task_merged, write_closeout
from cascade.board.store import read_doc
from tests.support import add_doc, make_repo


def _enable_automation(root: Path) -> None:
    root.joinpath("cascade.toml").write_text(
        "[automation]\nenabled = true\npoll_seconds = 1\n",
        encoding="utf-8",
    )


def _feature_ready_to_complete(root: Path) -> None:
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
    write_closeout("feat_001", "Done.", root=root)


def test_on_task_merged_runs_shared_reconciler(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _feature_ready_to_complete(root)
    calls: list[Path] = []
    real = __import__(
        "cascade.completion_reconcile", fromlist=["reconcile_completion_with_prompts"]
    ).reconcile_completion_with_prompts

    def _track(*, root: Path | None = None, owner_id: str | None = None):
        repo = root if root is not None else Path(".")
        calls.append(repo.resolve())
        assert owner_id == "feat_001"
        return real(root=root, owner_id=owner_id)

    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        _track,
    )

    on_task_merged("task_001", root=root)

    assert calls == [root.resolve()]
    assert read_doc("feat_001", root=root).meta.status == "completed"


def test_advance_work_includes_unpublished_feature_once_in_full_sweep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    reset_automation_memory()
    _feature_ready_to_complete(root)
    from cascade.completion_reconcile import reconcile_completion_with_prompts as real_reconcile
    from cascade.watchdog.events import read_events

    reconciled = []

    def _reconcile(*, root: Path, review_ids: set[str] | None = None):
        result = real_reconcile(root=root, review_ids=review_ids)
        reconciled.append((review_ids, result["features"]))
        return result

    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        _reconcile,
    )
    monkeypatch.setattr(
        "cascade.automation.reconcile_approval_dispatch",
        lambda _root: {"features": [], "tasks": []},
    )
    monkeypatch.setattr("cascade.task_rollup.retry_pending_task_merges", lambda _root: [])

    advance_work(root)

    assert reconciled == [(None, ["feat_001"])]
    events, _ = read_events("epic_001", 0, root=root)
    assert [event.payload["feature_id"] for event in events if event.type == "FeatureCompleted"] == ["feat_001"]


def test_poll_reviews_reconciles_after_review_poll(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    reset_automation_memory()
    order: list[str] = []

    monkeypatch.setattr(
        "cascade.review.poll_feature_reviews",
        lambda _root: order.append("poll"),
    )
    monkeypatch.setattr(
        "cascade.review_health.reconcile_open_review_health",
        lambda _root: order.append("review_health") or [],
    )
    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        lambda *, root=None: order.append("reconcile") or {"features": [], "epics": []},
    )

    poll_reviews(root)

    assert order == ["poll", "review_health", "reconcile"]


def test_github_review_budget_covers_closeout_and_retries_health(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cascade import automation
    from cascade.board.errors import GitError

    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    records = {str(i): {"forge": "github"} for i in range(3)}
    records["prior"] = {"forge": "github", "stage": "completed"}
    monkeypatch.setattr("cascade.review._load", lambda _: records)
    monkeypatch.setattr("cascade.watchdog.team_delivery.reconcile_team_delivery", lambda *a, **kw: None)
    calls = []

    def unavailable(_root, *_):
        raise GitError("forge unavailable")

    monkeypatch.setattr("cascade.review.poll_feature_reviews", unavailable)
    monkeypatch.setattr("cascade.review_health.reconcile_open_review_health",
                        lambda _, **kw: calls.append(("health", now)))
    monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts",
                        lambda **kw: calls.append(("closeout", now)))
    monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: now))
    for now in (0, 74, 75, 299, 300):
        poll_reviews(root)
    assert calls == [
        ("health", 0), ("closeout", 0),
        ("health", 300), ("closeout", 300),
    ]


def test_watchdog_startup_reconciles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    order: list[str] = []
    reconciled = MagicMock(
        side_effect=lambda *, root: order.append("completion")
        or {"features": [], "epics": []}
    )
    monkeypatch.setattr(
        "cascade.completion_reconcile.reconcile_completion_with_prompts",
        reconciled,
    )
    monkeypatch.setattr("cascade.task.wiring.restore_active_task_runs", lambda _root: [])
    monkeypatch.setattr(
        "cascade.automation.reconcile_approval_dispatch",
        lambda _root: order.append("dispatch") or {"features": [], "tasks": []},
    )
    monkeypatch.setattr("cascade.watchdog.loop.watchdog_tick", lambda *_args, **_kwargs: None)

    from cascade.watchdog.loop import run_watchdog

    run_watchdog(root=root, poll_interval=0.01, stop_when=lambda: True)

    reconciled.assert_called_once_with(root=root.resolve())
    assert order == ["dispatch", "completion", "dispatch"]


def test_epic_target_recheck_is_bounded_and_scoped(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cascade import automation

    root = make_repo(tmp_path, git=False)
    cfg = SimpleNamespace(remote="origin", poll_seconds=15)
    records = {
        "epic_001": dict(kind="epic_close", forge="github", source_branch="epic/epic_001",
                         target_branch="main", review_health={"state": "green"}),
        "feat_099": dict(forge="github", source_branch="feat/other", target_branch="epic/other"),
    }
    monkeypatch.setattr("cascade.review._load", lambda _: records)
    schedule = automation._ReviewSchedule()
    heads = None
    monkeypatch.setattr(automation, "_branch_heads", lambda *_: heads)

    def due(now):
        return automation._due_reviews(root, cfg, now, schedule)

    assert due(0) is None  # Startup observes all reviews despite an offline Git probe.
    heads = {"main": "a" * 40}
    assert due(15) == {"epic_001"}
    assert due(30) == set()
    heads["main"] = "b" * 40
    assert due(45) == {"epic_001"}
    assert due(46) == set()
    assert due(60) == {"epic_001"}
    assert due(75) == due(90) == set()


def test_sparse_last_feature_prepares_only_its_parent(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    _feature_ready_to_complete(root)
    add_doc(root, id="epic_002", title="Other", tier="epic", status="active")
    monkeypatch.setattr("cascade.automation._due_reviews", lambda *_: {"feat_001"})
    monkeypatch.setattr("cascade.watchdog.team_delivery.reconcile_team_delivery", lambda *a, **kw: None)
    prepared = []
    monkeypatch.setattr("cascade.completion_reconcile.try_complete_epic",
                        lambda epic, **kw: prepared.append(epic))

    poll_reviews(root)

    assert read_doc("feat_001", root=root).meta.status == "completed"
    assert prepared == ["epic_001"]


def test_idle_tick_dispatches_only_once(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    reset_automation_memory()
    monkeypatch.setattr("cascade.automation.time", MagicMock(monotonic=lambda: 1000))
    poll_reviews(root)
    dispatch = MagicMock(return_value={"features": [], "tasks": []})
    monkeypatch.setattr("cascade.automation.reconcile_approval_dispatch", dispatch)
    advance_work(root)
    dispatch.assert_called_once_with(root)


def test_partial_poll_keeps_local_work_out_of_forge_checks(tmp_path, monkeypatch):
    from cascade import automation

    root = make_repo(tmp_path, git=False)
    _enable_automation(root)
    reset_automation_memory()
    _feature_ready_to_complete(root)
    due = {"feat_002"}
    monkeypatch.setattr(automation, "_due_reviews", lambda *args: due)
    poll, health, complete = MagicMock(return_value={}), MagicMock(), MagicMock()
    monkeypatch.setattr("cascade.review.poll_feature_reviews", poll)
    monkeypatch.setattr("cascade.review_health.reconcile_open_review_health", health)
    monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts", complete)
    poll_reviews(root)
    poll.assert_called_once_with(root, {"feat_002"})
    health.assert_called_once_with(root, review_ids={"feat_002"})
    complete.assert_called_once_with(root=root, review_ids={"feat_001", "feat_002"})
