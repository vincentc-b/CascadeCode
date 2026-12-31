from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import cascade.review as review_module
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from cascade.automation import advance_work, reconcile_approval_dispatch
from cascade.board.store import move_doc, read_doc
from cascade.boss.rollup import on_task_merged, try_complete_feature
from cascade.review import ensure_feature_review
from cascade.tracking import MergeRequest
from cascade.watchdog.events import read_events
from cascade.watchdog.dispatch import activate_epic
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.workspace.integration_worktree import (
    get_integration_worktree,
    refresh_merged_board,
)
from tests.support import add_doc, approve_epic_plan_when_ready, make_repo


def _completed_feature_board(root: Path, *, sibling: bool = False) -> None:
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="First feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=["task_001"],
    )
    add_doc(
        root,
        id="task_001",
        title="Finished task",
        tier="task",
        status="completed",
        parent="feat_001",
    )
    if sibling:
        add_doc(
            root,
            id="feat_002",
            title="Next feature",
            tier="feature",
            parent="epic_001",
            depends_on=["feat_001"],
        )


def test_final_task_merge_synthesizes_closeout_and_opens_review(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _completed_feature_board(root)
    opened: list[str] = []
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    def _open_review(feature_id: str, *, root: Path):
        opened.append(feature_id)
        state_path = root / ".cascade" / "reviews.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            json.dumps(
                {
                    feature_id: {
                        "url": f"https://github.example/o/r/pull/{feature_id}",
                        "number": "1",
                        "forge": "github",
                        "source_branch": "feat/feat_001",
                        "target_branch": "epic/epic_001",
                        "draft": False,
                    }
                }
            )
            + "\n",
            encoding="utf-8",
        )
        return None

    monkeypatch.setattr("cascade.review.ensure_feature_review", _open_review)

    on_task_merged("task_001", root=root)

    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "completed"
    assert feature.meta.path.parent.name == "3_completed"
    assert "Completed child work: `task_001` (Finished task)." in feature.body
    assert opened == ["feat_001"]


def test_review_open_toast_is_linked_idempotent_and_restart_safe(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _completed_feature_board(root)
    mr = MergeRequest(
        url="https://github.example/o/r/pull/17",
        number="17",
        forge="github",
        source_branch="feature/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )
    monkeypatch.setattr("cascade.review.locate_trunk", lambda value: Path(value))
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr(
        "cascade.review.get_integration_worktree",
        lambda _root, _tier, _id: SimpleNamespace(path=root),
    )
    publication_order: list[str] = []
    monkeypatch.setattr(
        "cascade.review.push_branch", lambda *_args: publication_order.append("push")
    )
    monkeypatch.setattr(
        "cascade.feature.publication.prepare_feature_publication",
        lambda *_args, **_kwargs: publication_order.append("prepare"),
    )
    monkeypatch.setattr(
        "cascade.review.find_merge_request", lambda *_args, **_kwargs: None
    )
    from cascade.boss.rollup import write_closeout

    write_closeout("feat_001", "Done.", root=root)
    create_kwargs: list[dict[str, object]] = []

    def create(*_args, **kwargs) -> MergeRequest:
        publication_order.append("create")
        create_kwargs.append(kwargs)
        return mr

    monkeypatch.setattr("cascade.review.create_merge_request", create)

    assert ensure_feature_review("feat_001", root=root) == mr
    from cascade.board.store import move_doc

    move_doc("feat_001", "completed", root=root)
    assert ensure_feature_review("feat_001", root=root).url == mr.url
    assert len(create_kwargs) == 1
    body = create_kwargs[0]["body"]
    assert "Implements `feat_001` for `epic_001`" in body
    assert "managed by Cascade" in body
    assert "review comments" in body.lower() and "Feature Team" in body
    assert create_kwargs == [
        {
            "title": "feat_001: First feature",
            "body": body,
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "draft": False,
        }
    ]
    assert publication_order[:4] == ["prepare", "push", "push", "create"]

    events, _ = read_events("war_room", 0, root=root)
    opened = [event for event in events if event.payload.get("kind") == "feature_review_opened"]
    assert len(opened) == 1
    assert opened[0].payload["url"] == mr.url
    state = json.loads((root / ".cascade" / "reviews.json").read_text(encoding="utf-8"))
    assert state["feat_001"]["toast_notified"] is True


def test_saved_review_retries_linked_toast_after_append_failure(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _completed_feature_board(root)
    mr = MergeRequest(
        url="https://github.example/o/r/pull/18",
        number="18",
        forge="github",
        source_branch="feat/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )
    creates: list[str] = []
    monkeypatch.setattr("cascade.review.locate_trunk", lambda value: Path(value))
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr(
        "cascade.review.get_integration_worktree",
        lambda _root, _tier, _id: SimpleNamespace(path=root),
    )
    monkeypatch.setattr("cascade.review.push_branch", lambda *_args: None)
    monkeypatch.setattr(
        "cascade.feature.publication.prepare_feature_publication",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        "cascade.review.find_merge_request", lambda *_args, **_kwargs: None
    )
    from cascade.boss.rollup import write_closeout

    write_closeout("feat_001", "Done.", root=root)

    def create(*_args, **_kwargs) -> MergeRequest:
        creates.append("created")
        return mr

    monkeypatch.setattr("cascade.review.create_merge_request", create)
    real_append = review_module.append_event
    monkeypatch.setattr(
        "cascade.review.append_event",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("queue unavailable")),
    )

    with pytest.raises(OSError, match="queue unavailable"):
        ensure_feature_review("feat_001", root=root)

    state_path = root / ".cascade" / "reviews.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["feat_001"]["toast_notified"] is False
    monkeypatch.setattr("cascade.review.append_event", real_append)

    recovered = ensure_feature_review("feat_001", root=root)

    assert recovered is not None and recovered.url == mr.url
    assert creates == ["created"]
    events, _ = read_events("war_room", 0, root=root)
    assert len(events) == 1
    assert events[0].payload["url"] == mr.url
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["feat_001"]["toast_notified"] is True


def test_merged_review_releases_next_dependent_feature_on_next_pass(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, models=True)
    with (root / "cascade.toml").open("a", encoding="utf-8") as config:
        config.write("\n[automation]\nenabled = true\n")
    observed_at = time.time()
    provider_inventory = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="cursor",
                display_name="Cursor",
                models=tuple(
                    DiscoveredModel(id=model_id, display_name=model_id)
                    for model_id in ("proj-epic", "proj-feature", "proj-task")
                ),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, observed_at, observed_at + 300, 300),
    )
    # Scripted seam: provider discovery only. Approval still evaluates the
    # configured Feature and Task selections through its normal preflight.
    monkeypatch.setattr(
        "cascade.approvals.get_provider_inventory", lambda: provider_inventory
    )
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory", lambda: provider_inventory
    )
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-m", "upstream target base"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    assert activate_epic("epic_001", "human", root=root).ok
    epic_worktree = get_integration_worktree(root, "epic", "epic_001")
    assert epic_worktree is not None
    epic_root = epic_worktree.path
    add_doc(
        epic_root,
        id="feat_001",
        title="First feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=["task_001"],
    )
    add_doc(
        epic_root,
        id="task_001",
        title="Finished task",
        tier="task",
        status="completed",
        parent="feat_001",
    )
    add_doc(
        epic_root,
        id="feat_002",
        title="Next feature",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    from cascade.boss.rollup import write_closeout

    write_closeout("feat_001", "Done.", root=root)
    move_doc("feat_001", "completed", root=epic_root)
    (epic_root / "delivery.txt").write_text(
        "accepted upstream delivery\n", encoding="utf-8"
    )
    subprocess.run(["git", "add", "-A"], cwd=epic_root, check=True)
    subprocess.run(
        ["git", "commit", "-m", "upstream delivery"],
        cwd=epic_root,
        check=True,
        capture_output=True,
    )
    accepted = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=epic_root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    subprocess.run(["git", "branch", "feat/feat_001", accepted], cwd=root, check=True)
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    review_module._store_review_generation(
        root,
        "feat_001",
        {
            "url": "https://github.example/o/r/pull/1",
            "number": "1",
            "forge": "github",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "source_head": accepted,
            "target_head": accepted,
            "draft": False,
            "closed": False,
        },
        generation=1,
        action_id="repair:1",
    )
    # Scripted seam: provider turn transport. The lifecycle dispatch below
    # remains real, while no external planning model is launched by this test.
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args: None)
    write_stacked_pr_enabled("epic_001", False, root=root)
    approve_epic_plan_when_ready("epic_001", root=root)

    first = advance_work(root)
    assert first["features"] == []
    assert read_doc("feat_001", root=root).meta.status == "completed"
    assert read_doc("feat_002", root=root).meta.status == "backlog"

    review_module._update_record(
        root,
        "feat_001",
        {
            "closed": True,
            "accepted_merge_sha": accepted,
            "accepted_source_head": accepted,
            "accepted_target_head": accepted,
            "reconciliation_status": "accepted",
        },
    )
    assert try_complete_feature("feat_001", root=root, review_merged=True) is True
    delivery = review_module.feature_delivery_view("feat_001", root=root)
    assert delivery["phase"] == "verified_integrated", delivery
    from cascade.boss.view import compute_boss_view
    from cascade.feature.readiness import compute_feature_readiness

    assert "feat_002" in compute_boss_view(root=root).dispatchable_features
    readiness = compute_feature_readiness("feat_002", root=root)
    assert readiness is not None and not readiness.blockers, readiness
    released = reconcile_approval_dispatch(root)

    assert read_doc("feat_001", root=root).meta.status == "completed"
    assert refresh_merged_board(root).by_id["feat_002"].status == "active"
    assert released["features"] == ["feat_002"]
    planning_events = [
        event
        for event in read_events("epic_001", 0, root=root)[0]
        if event.type == "FeaturePlanningStarted"
        and event.payload.get("feature_id") == "feat_002"
    ]
    assert len(planning_events) == 1
    assert reconcile_approval_dispatch(root)["features"] == []
    assert len(
        [
            event
            for event in read_events("epic_001", 0, root=root)[0]
            if event.type == "FeaturePlanningStarted"
            and event.payload.get("feature_id") == "feat_002"
        ]
    ) == 1


@pytest.mark.parametrize("interrupted", [False, True])
def test_accepted_merge_completes_on_epic_and_retries_failed_push(tmp_path, monkeypatch, interrupted):
    """A local terminal move cannot substitute for delivery on the Epic branch."""
    from cascade.board.errors import GitError
    from tests.support import commit_board
    from tests.test_stacked_review_recovery import _accepted

    root = make_repo(tmp_path)
    target = "epic/epic_001"
    source = "feat/feat_001"
    remote = tmp_path / "origin.git"

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    _completed_feature_board(root)
    commit_board(root)
    git("switch", "-c", target)
    git("branch", source)
    git("init", "--bare", str(remote))
    git("remote", "add", "origin", str(remote))
    git("push", "origin", target)
    head = git("rev-parse", "HEAD")
    record = review_module._store_review_generation(
        root, "feat_001", {
            "url": "https://github.example/o/r/pull/20", "number": "20", "forge": "github",
            "source_branch": source, "target_branch": target, "source_head": head,
            "target_head": head, "closed": False, "draft": False,
        }, generation=0, action_id=None,
    )
    monkeypatch.setattr(review_module, "review_enabled", lambda _: True)
    monkeypatch.setattr(review_module, "get_integration_worktree", lambda *_: SimpleNamespace(path=root))
    snapshot = _accepted(record, head, head)
    monkeypatch.setattr(review_module, "merge_request_snapshot", lambda *_: snapshot)
    real_push = review_module.push_branch
    pushes = []

    def push(checkout, branch):
        pushes.append(branch)
        if interrupted and len(pushes) == 1:
            raise GitError("temporary push failure")
        real_push(checkout, branch)

    monkeypatch.setattr(review_module, "push_branch", push)
    review_module.poll_feature_reviews(root)
    assert read_doc("feat_001", root=root).meta.status == "completed"
    if interrupted:
        assert git("rev-parse", f"origin/{target}") == head
        assert not any(e.type == "FeatureCompleted" for e in read_events("epic_001", 0, root=root)[0])
    for _ in range(2):
        review_module.reconcile_feature_review_completions(root)
    assert git("rev-parse", source) == head
    assert git("rev-parse", f"origin/{target}") == git("rev-parse", target) != head
    assert pushes == [target] * (2 if interrupted else 1)
    events, _ = read_events("epic_001", 0, root=root)
    assert [e.payload["feature_id"] for e in events if e.type == "FeatureCompleted"] == ["feat_001"]
    assert review_module.feature_delivery_view("feat_001", root=root)["phase"] == "verified_integrated"
    assert review_module.review_record_for_feature("feat_001", root=root)["completion_receipt"]

    # A later merge restores a stale active target after completion. The
    # durable event must not suppress target repair or be emitted twice.
    move_doc("feat_001", "active", root=root)
    review_module.reconcile_feature_review_completions(root)
    assert read_doc("feat_001", root=root).meta.status == "completed"
    assert git("rev-parse", f"origin/{target}") == git("rev-parse", target)
    events, _ = read_events("epic_001", 0, root=root)
    assert [e.payload["feature_id"] for e in events if e.type == "FeatureCompleted"] == ["feat_001"]


@pytest.mark.parametrize("stacked", [False, True])
def test_retired_history_never_repolls_or_reopens_completed_work(tmp_path, monkeypatch, stacked):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="completed", parent="epic_001")
    branch = "epic/epic_001"
    record = {
        "url": "https://github.example/o/r/pull/20", "forge": "github",
        "source_branch": "feat/feat_001", "target_branch": branch, "closed": True,
    }
    if stacked:
        record.update(target_branch="feat/feat_000", integration_target_branch=branch)
    review_module._update_record(root, "feat_001", record, create=True)
    calls = []
    monkeypatch.setattr(review_module, "merge_request_snapshot", lambda *_: calls.append("polled"))
    assert review_module.reconcile_feature_review_completions(root) == []
    assert not calls
    assert not (root / "docs/_queue/epic_001.jsonl").exists()

    # An active parent still needs an observation. A forge outage must never
    # invent acceptance from a legacy "closed" flag or a pruned event feed.
    move_doc("epic_001", "active", root=root)
    assert review_module.reconcile_feature_review_completions(root) == []
    assert calls == ["polled"]
    assert not (root / "docs/_queue/epic_001.jsonl").exists()


@pytest.mark.parametrize("change", ["active_child", "other_parent", "pointer", "retained_child", "retained_parent"])
def test_pruned_feed_needs_both_terminal_records_on_trunk(tmp_path, change):
    from cascade.board.store import list_board

    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="completed")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="completed", parent="epic_001")
    board = list_board(root)
    feature = board.by_id["feat_001"]
    epic = board.by_id["epic_001"]
    record = {"closed": True, "source_branch": "feat/feat_001", "target_branch": "epic/epic_001"}
    if change == "active_child":
        feature.status = "active"
    elif change == "other_parent":
        feature.parent = "epic_002"
    elif change == "pointer":
        epic.integration_branch = "epic/epic_001"
    elif change == "retained_child":
        feature.path = root / ".cascade/worktrees/source" / feature.path.relative_to(root)
    else:
        epic.path = root / ".cascade/worktrees/parent" / epic.path.relative_to(root)
    assert not review_module._retired_feature_review(root, board, set(), feature.id, record)
