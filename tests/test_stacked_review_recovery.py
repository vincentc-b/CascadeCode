"""Accepted stale stacked reviews are held for Epic Team reconciliation."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import cascade.review as review
from cascade.epic.recovery import reconcile_stacked_review_gap
from cascade.completion_reconcile import reconcile_completion
from cascade.feature.readiness import compute_feature_readiness
from cascade.stacked_review_recovery import (
    classify_stacked_review_integration_gap,
    persist_stacked_review_integration_gap,
)
from cascade.task.action_recovery import load_action
from cascade.tracking import MergeRequest
from cascade.workspace.integration_worktree import integration_branch
from tests.support import add_doc, make_repo


def _review(feature_id: str, target_branch: str, *, closed: bool = False) -> dict[str, object]:
    return {
        "url": f"https://github.example/o/r/pull/{feature_id}",
        "number": feature_id.removeprefix("feat_"),
        "forge": "github",
        "source_branch": integration_branch("feature", feature_id),
        "target_branch": target_branch,
        "draft": False,
        "closed": closed,
    }


def _accepted(record, source, merge):
    return {
        "state": "merged", "comments": [], "url": record["url"],
        "source_branch": record["source_branch"], "target_branch": record["target_branch"],
        "source_revision": source, "merge_sha": merge, "target_revision": merge,
        "post_merge_ci": {
            "state": "green", "merge_sha": merge, "observed_target_sha": merge,
            "required_check_policy": {
                "available": True, "source_head": merge, "target_head": merge,
                "required": ["Recovery contract"],
            },
            "required_check_results": {
                "available": True, "source_head": merge, "target_head": merge,
                "statuses": {"Recovery contract": "success"},
                "checks": {"Recovery contract": {
                    "status": "success", "generation": "run-1", "source_head": merge,
                }},
            },
        },
    }


def _stacked_board(root: Path) -> None:
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root, id="feat_001", title="Predecessor", tier="feature", status="completed", parent="epic_001"
    )
    add_doc(
        root,
        id="feat_002",
        title="Stacked child",
        tier="feature",
        status="active",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    (root / ".cascade").mkdir(exist_ok=True)
    (root / ".cascade" / "reviews.json").write_text(
        json.dumps(
            {
                "feat_001": _review("feat_001", "epic/epic_001", closed=True),
                "feat_002": _review("feat_002", "feat/feat_001"),
            }
        ),
        encoding="utf-8",
    )


def test_classifies_and_persists_accepted_review_gap_once(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    record = review.review_record_for_feature("feat_002", root=root)
    assert record is not None

    assert classify_stacked_review_integration_gap(
        "feat_002", record, root=root, accepted=False
    ) is None
    gap = classify_stacked_review_integration_gap("feat_002", record, root=root, accepted=True)
    assert gap is not None
    assert gap.predecessor_id == "feat_001"
    assert gap.expected_target_branch == "epic/epic_001"

    first = persist_stacked_review_integration_gap(gap, root=root)
    second = persist_stacked_review_integration_gap(gap, root=root)
    assert first == second
    action = load_action("feat_002:stacked_review_integration_gap", root=root)
    assert action is not None
    assert action["action_kind"] == "stacked_review_integration_gap"
    assert action["recovery_state"] == "awaiting_owner_decision"
    assert action["owner_decisions"][0]["owner"] == "epic_team"
    evidence = action["metadata"]
    assert evidence["accepted_review"] == {
        "url": "https://github.example/o/r/pull/feat_002",
        "number": "002",
        "forge": "github",
        "source_branch": "feat/feat_002",
        "target_branch": "feat/feat_001",
    }


def test_merged_stale_review_is_not_closed_or_completed(tmp_path: Path, monkeypatch) -> None:
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda *_args, **_kwargs: {"state": "merged", "comments": []},
    )

    review.poll_feature_reviews(root)

    records = json.loads((root / ".cascade" / "reviews.json").read_text(encoding="utf-8"))
    assert records["feat_002"].get("closed") is not True
    assert load_action("feat_002:stacked_review_integration_gap", root=root) is not None


def test_forge_retargeted_merged_review_reconciles_route_without_false_gap(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    child = review._update_record(root, "feat_002", {"source_head": "a" * 40})
    moved = _accepted({**child, "target_branch": "epic/epic_001"}, "a" * 40, "b" * 40)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_args, **_kwargs: moved)
    targets: list[str] = []

    def finalize(_feature_id, _record, mr, *, trunk, snapshot=None):
        targets.append(mr.target_branch)
        return True

    monkeypatch.setattr(review, "_finalize_merged_review_record", finalize)

    review.poll_feature_reviews(root)

    updated = review.review_record_for_feature("feat_002", root=root)
    assert updated is not None
    assert updated["target_branch"] == "epic/epic_001"
    # Route verification alone cannot finalize the local target.
    assert updated["closed"] is False
    assert targets == ["epic/epic_001"]

    assert load_action("feat_002:stacked_review_integration_gap", root=root) is None


def test_restart_reconcile_uses_forge_retargeted_base(tmp_path: Path, monkeypatch) -> None:
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    child = review._update_record(root, "feat_002", {"source_head": "a" * 40})
    moved = _accepted({**child, "target_branch": "epic/epic_001"}, "a" * 40, "b" * 40)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_args, **_kwargs: moved)
    targets: list[str] = []

    def finalize(_feature_id, _record, mr, *, trunk, snapshot=None):
        targets.append(mr.target_branch)
        return True

    monkeypatch.setattr(review, "_finalize_merged_review_record", finalize)

    review.reconcile_feature_review_completions(root)

    updated = review.review_record_for_feature("feat_002", root=root)
    assert updated is not None
    assert updated["target_branch"] == "epic/epic_001"
    # Route verification alone cannot finalize the local target.
    assert updated["closed"] is False
    assert targets == ["epic/epic_001"]



def test_epic_recovery_creates_one_epic_review_and_preserves_provenance(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    record = review.review_record_for_feature("feat_002", root=root)
    assert record is not None
    gap = classify_stacked_review_integration_gap("feat_002", record, root=root, accepted=True)
    assert gap is not None
    persist_stacked_review_integration_gap(gap, root=root)

    created: list[tuple[str, str]] = []
    follow_up = MergeRequest(
        url="https://github.example/o/r/pull/999",
        number="999",
        forge="github",
        source_branch="feat/feat_002",
        target_branch="epic/epic_001",
        draft=False,
    )
    monkeypatch.setattr(
        "cascade.epic.recovery.get_integration_worktree",
        lambda *_args: SimpleNamespace(path=root),
    )
    monkeypatch.setattr("cascade.epic.recovery.find_merge_request", lambda *_args, **_kwargs: None)

    def create(_root: Path, **kwargs) -> MergeRequest:
        created.append((kwargs["source_branch"], kwargs["target_branch"]))
        return follow_up

    monkeypatch.setattr("cascade.epic.recovery.create_merge_request", create)

    first = reconcile_stacked_review_gap(
        "feat_002:stacked_review_integration_gap", epic_id="epic_001", root=root
    )
    second = reconcile_stacked_review_gap(
        "feat_002:stacked_review_integration_gap", epic_id="epic_001", root=root
    )

    assert first["review_url"] == follow_up.url
    assert second == first
    assert created == [("feat/feat_002", "epic/epic_001")]
    action = load_action("feat_002:stacked_review_integration_gap", root=root)
    assert action is not None
    assert action["recovery_state"] == "retryable"
    assert action["metadata"]["reconciliation_review"]["url"] == follow_up.url
    assert action["owner_decisions"][0]["state"] == "resolved"
    updated = review.review_record_for_feature("feat_002", root=root)
    assert updated is not None
    assert updated["target_branch"] == "epic/epic_001"
    assert updated["closed"] is False
    assert updated["stacked_reconciliation"]["originating_review"] == gap.accepted_review


@pytest.mark.parametrize("manual", [False, True])
def test_reconciled_stacked_review_completes_and_releases_dependent_once(
    tmp_path: Path, monkeypatch, manual
) -> None:
    """The feat_029_002 race stays pending until its Epic review lands."""

    root = make_repo(tmp_path)
    _stacked_board(root)
    add_doc(
        root,
        id="feat_003",
        title="Dependent",
        tier="feature",
        status="backlog",
        parent="epic_001",
        depends_on=["feat_002"],
    )
    records_path = root / ".cascade" / "reviews.json"
    records = json.loads(records_path.read_text(encoding="utf-8"))
    records["feat_002"]["closed"] = True
    records_path.write_text(json.dumps(records), encoding="utf-8")

    # The accepted predecessor-targeted review is not delivery to the Epic.
    assert "feat_002" not in reconcile_completion(root)["features"]
    assert review.review_record_for_feature("feat_002", root=root)["closed"] is True
    readiness = compute_feature_readiness("feat_003", root=root)
    assert readiness is not None
    assert "unmet_deps:feat_002" in readiness.blockers

    follow_up = MergeRequest(
        url="https://github.example/o/r/pull/999",
        number="999",
        forge="github",
        source_branch="feat/feat_002",
        target_branch="epic/epic_001",
        draft=False,
    )
    monkeypatch.setattr(
        "cascade.epic.recovery.get_integration_worktree",
        lambda *_args: SimpleNamespace(path=root),
    )
    monkeypatch.setattr("cascade.epic.recovery.find_merge_request", lambda *_a, **_k: None)
    monkeypatch.setattr("cascade.epic.recovery.create_merge_request", lambda *_a, **_k: follow_up)
    reconcile_stacked_review_gap(
        "feat_002:stacked_review_integration_gap", epic_id="epic_001", root=root
    )

    monkeypatch.setattr(
        "cascade.review.get_integration_worktree", lambda *_args: SimpleNamespace(path=root)
    )
    monkeypatch.setattr("cascade.review._sync_merged_target", lambda *_a, **_k: review.head_sha(root))
    monkeypatch.setattr("cascade.review.push_branch", lambda *_a, **_k: None)
    import subprocess

    subprocess.run(["git", "add", "docs"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "accepted delivery"], cwd=root, check=True)
    merge = review.head_sha(root)
    record = review._update_record(root, "feat_002", {"source_head": merge})
    snapshot = _accepted(record, merge, merge)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_a, **_k: snapshot)

    from cascade.automation import wake_selected_review

    stale = {**record, "current_generation": -1}
    assert not wake_selected_review(root, "feat_002", stale, snapshot)["features"]
    assert not wake_selected_review(root, "feat_002", record, {**snapshot, "url": "other"})["features"]
    assert not review.feature_review_view("feat_002", root=root).get("closeout_step")
    if not manual:
        assert not wake_selected_review(root, "feat_002", record, {**snapshot, "state": "closed"})["features"]
    record = review.review_record_for_feature("feat_002", root=root)
    if manual:
        from cascade import automation, review_health

        add_doc(root, id="epic_002", title="Other", tier="epic", status="active")
        for fid in ("feat_004", "feat_005"):
            add_doc(root, id=fid, title=fid, tier="feature", status="active", parent="epic_002")
        review._update_record(root, "feat_004", _review("feat_004", "epic/epic_002"), create=True)
        reads = []
        dispatch = []

        def observe(_root, request):
            reads.append(request.url)
            assert request.url == record["url"]
            return snapshot

        monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
        monkeypatch.setattr(review_health, "merge_request_snapshot", observe)
        monkeypatch.setattr(review, "merge_request_snapshot", observe)
        monkeypatch.setattr("cascade.completion_reconcile.try_complete_feature",
                            lambda fid, **kw: pytest.fail(f"unexpected closeout {fid}"))
        monkeypatch.setattr(automation, "read_automation_config", lambda _: SimpleNamespace(enabled=True))
        monkeypatch.setattr(automation, "compute_boss_view", lambda **kw: SimpleNamespace(
            dispatchable_features=["feat_003", "feat_005"] if not dispatch else ["feat_005"],
        ))

        def start(fid, actor, **kw):
            dispatch.append(fid)
            return SimpleNamespace(ok=True)

        monkeypatch.setattr(automation, "dispatch_feature", start)
        result = review_health.reconcile_open_review_health(
            root, owner_id="feat_002", recheck_token=review.review_recheck_token(record),
        )
        assert reads == [record["url"]], result
        assert dispatch == ["feat_003"]
        automation.reset_automation_memory()
    else:
        assert wake_selected_review(root, "feat_002", record, snapshot)["features"] == ["feat_002"]
    receipt = review.review_record_for_feature("feat_002", root=root)["completion_receipt"]
    assert wake_selected_review(root, "feat_002", record, snapshot)["features"] == []
    assert review.review_record_for_feature("feat_002", root=root)["completion_receipt"] == receipt
    if manual:
        assert reads == [record["url"]], result
        assert dispatch == ["feat_003"]
    readiness = compute_feature_readiness("feat_003", root=root)
    assert readiness is not None
    assert "unmet_deps:feat_002" not in readiness.blockers

    from cascade.watchdog.events import read_events

    events, _ = read_events("epic_001", 0, root=root)
    assert len(
        [
            event
            for event in events
            if event.type == "FeatureCompleted" and event.payload.get("feature_id") == "feat_002"
        ]
    ) == 1


def test_accepted_on_open_stack_is_not_an_open_review_or_epic_completion(tmp_path, monkeypatch):
    import subprocess

    root = make_repo(tmp_path)
    _stacked_board(root)
    review._update_record(root, "feat_001", {"closed": False})
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    child = review._update_record(root, "feat_002", {"source_head": sha})
    monkeypatch.setattr(review, "get_integration_worktree", lambda *a: None)

    # Only the direct predecessor may be queried by the selected stack.
    def predecessor_only(_root, request):
        assert request.source_branch == "feat/feat_001"
        return {"state": "open", "comments": []}

    monkeypatch.setattr(review, "merge_request_snapshot", predecessor_only)
    from cascade import review_health

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    calls = []

    def externally_merged(_root, request):
        calls.append(request.url)
        return _accepted(child, sha, sha)

    monkeypatch.setattr(review_health, "merge_request_snapshot", externally_merged)
    review_health.reconcile_open_review_health(
        root, owner_id="feat_002", recheck_token=review.review_recheck_token(child),
    )
    assert calls == [child["url"]]
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: pytest.fail("card queried host"))
    row = review.feature_review_view("feat_002", root=root)
    assert row["state"] == "awaiting_integration"
    assert row["blocker_owner"] == "boss"
    assert row["closeout_step"]
    assert row["integration_feature_id"] == "feat_001"
    assert row["integration_review_url"].endswith("feat_001")
    review._update_record(root, "feat_001", {"draft": True})
    assert not review.feature_review_view("feat_002", root=root).get("integration_review_url")
    review._update_record(root, "feat_001", {"draft": False})
    assert review.feature_review_pending("feat_002", root=root)
    assert [r.id for r in review.list_open_reviews(root=root)] == ["feat_001"]
    assert not review.review_record_for_feature("feat_002", root=root)["closed"]
    assert load_action("feat_002:stacked_review_integration_gap", root=root) is None


def test_stacked_merge_carried_by_accepted_parent_squash_is_finalized(tmp_path, monkeypatch):
    import subprocess

    root = make_repo(tmp_path)
    _stacked_board(root)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    # An accepted child merge is in the parent's source, but a squash commit
    # subsequently carries the complete parent tree onto Epic without ancestry.
    base = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    child_merge = git("commit-tree", tree, "-p", base, "-m", "child accepted")
    parent_source = git("commit-tree", tree, "-p", child_merge, "-m", "parent source")
    epic_merge = git("commit-tree", tree, "-p", base, "-m", "parent squash")
    parent = review._update_record(root, "feat_001", {"source_head": parent_source})
    assert review._accept_current_review_generation(
        "feat_001", parent, _accepted(parent, parent_source, epic_merge), root=root
    )
    record = review._update_record(root, "feat_002", {"source_head": child_merge})
    snapshot = _accepted(record, child_merge, child_merge)
    monkeypatch.setattr(review, "get_integration_worktree", lambda *a: SimpleNamespace(path=root))
    monkeypatch.setattr(review, "head_sha", lambda *a: epic_merge)
    targets = []
    monkeypatch.setattr(review, "_finalize_merged_review_record",
                        lambda fid, rec, mr, **kw: targets.append(mr.target_branch) or True)
    assert review._reconcile_stacked_acceptance("feat_002", record, snapshot, trunk=root)
    updated = review.review_record_for_feature("feat_002", root=root)
    assert updated["closed"]
    assert updated["target_branch"] == "feat/feat_001"
    assert updated["integration_target_branch"] == "epic/epic_001"
    assert updated["stack_integration_sha"] == epic_merge
    assert targets == ["epic/epic_001"]

    # Restart after acceptance must not turn this into a direct Epic review.
    from cascade.boss.rollup import _emit_feature_completed, feature_completed_recorded
    from concurrent.futures import ThreadPoolExecutor

    assert review.stacked_release_current(updated, "epic_001", root)
    assert not review.stacked_release_current(updated, "epic_999", root)
    assert not review.stacked_release_current({**updated, "observed_target_sha": base}, "epic_001", root)
    assert not review.stacked_release_current({**updated, "current_generation": 99}, "epic_001", root)
    review._apply_review_observations(root, {"feat_002": updated}, {"feat_002": snapshot})
    held = review.review_record_for_feature("feat_002", root=root)
    assert held["acceptance_wait"] == "verify_stack_predecessor"
    assert not _emit_feature_completed("feat_002", "epic_001", root, updated)
    assert not feature_completed_recorded("feat_002", "epic_001", root=root)

    # A fresh pass obtains both observations. Race the final registry/event
    # boundary and then replay from durable state.
    assert review._reconcile_stacked_acceptance("feat_002", held, snapshot, trunk=root)
    refreshed = review.review_record_for_feature("feat_002", root=root)

    def release(_):
        return _emit_feature_completed("feat_002", "epic_001", root, refreshed)

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert all(pool.map(release, range(2)))
    assert release(None)
    events, _ = review.read_events("epic_001", 0, root=root)
    assert [e.payload["feature_id"] for e in events if e.type == "FeatureCompleted"] == ["feat_002"]


def test_merged_direct_review_pending_closeout_not_shown_as_open_review(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    _stacked_board(root)
    review._update_record(root, "feat_002", {"target_branch": "epic/epic_001"})
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *a: {
        "state": "merged", "comments": [], "merge_sha": "a" * 40,
        "source_revision": "b" * 40, "target_branch": "epic/epic_001",
    })
    monkeypatch.setattr(review, "_finalize_merged_review_record", lambda *a, **kw: False)
    review.poll_feature_reviews(root)
    row = review.feature_review_view("feat_002", root=root)
    assert row["state"] == "awaiting_closeout"
    assert review.feature_review_pending("feat_002", root=root)
    assert not review.list_open_reviews(root=root)
    assert not review.review_record_for_feature("feat_002", root=root)["closed"]


def test_owned_inventory_replays_open_and_closed_originals_under_contention(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    merge = review.head_sha(root)
    rows = {}
    for number in (352, 354, 357, 366):
        fid = f"feat_{number}"
        add_doc(root, id=fid, title=f"Child {number}", tier="feature",
                status="active", parent="epic_001")
        rows[fid] = {
            **_review(fid, "epic/epic_001", closed=number in (354, 366)),
            "url": f"https://github.example/o/r/pull/{number}", "source_head": merge,
        }
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(dict(reversed(list(rows.items())))), encoding="utf-8")
    reads = []
    lock = Lock()

    def observe(_repo, mr):
        fid = mr.source_branch.split("/")[-1]
        with lock:
            reads.append(fid)
        snapshot = _accepted(rows[fid], merge, merge)
        if fid == "feat_352":
            snapshot["target_branch"] = "epic/epic_999"
        elif fid == "feat_354":
            snapshot["source_revision"] = "a" * 40
        elif fid == "feat_357":
            snapshot["url"] = "other"
        else:
            snapshot["merge_sha"] = None
        return snapshot

    monkeypatch.setattr(review, "merge_request_snapshot", observe)
    with ThreadPoolExecutor(max_workers=2) as pool:
        passes = list(pool.map(lambda _: review.reconcile_feature_review_completions(root), range(2)))
    assert passes == [[], []]
    assert sorted(reads) == sorted(list(rows) * 2)
    for fid, original in rows.items():
        stored = review.review_record_for_feature(fid, root=root)
        assert stored["url"] == original["url"]
        assert stored["target_branch"] == original["target_branch"]
        assert stored["closed"] == original["closed"]
        assert not stored.get("accepted_merge_sha")
        assert not stored.get("completion_receipt")
        if original["closed"]:
            assert stored["acceptance_wait"] == "restore_exact_merge_evidence"


@pytest.mark.parametrize("local_move", [False, True])
def test_stack_remote_move_and_deleted_ref_replay(tmp_path, monkeypatch, local_move):
    import subprocess

    root = make_repo(tmp_path)
    _stacked_board(root)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    remote = tmp_path / "remote.git"
    git("init", "--bare", str(remote))
    git("remote", "add", "origin", str(remote))
    source = git("rev-parse", "HEAD")
    merge = git("commit-tree", "HEAD^{tree}", "-p", source, "-m", "merge")
    target = "feat/feat_001"
    git("push", "origin", f"{source}:refs/heads/{target}")
    review._update_record(root, "feat_001", {"closed": False})
    child = review._update_record(root, "feat_002", {"source_head": source})
    snapshot = _accepted(child, source, merge)

    def reconcile(observation):
        current = review.review_record_for_feature("feat_002", root=root)
        return review._reconcile_stacked_acceptance("feat_002", current, observation, trunk=root)

    assert not reconcile(snapshot)
    assert review.review_record_for_feature("feat_002", root=root)["acceptance_wait"] == "verify_stack_merge"
    git("push", "origin", f"{merge}:refs/heads/{target}")
    assert reconcile(snapshot)
    saved = review.review_record_for_feature("feat_002", root=root)["stacked_acceptance"]
    parent = review._update_record(root, "feat_001", {"source_head": merge})
    epic = "epic/epic_001"
    git("push", "origin", f"{merge}:refs/heads/{epic}")
    monkeypatch.setattr(review, "get_integration_worktree", lambda *args: SimpleNamespace(path=root))
    monkeypatch.setattr(review, "_sync_merged_target", lambda *args: merge)
    git("push", "origin", "--delete", target)
    assert reconcile(snapshot)
    assert reconcile({**snapshot, "post_merge_ci": None})
    for change in ({"state": "open"}, {"state": "closed"}, {"url": "other"},
                   {"target_branch": "main"}, {"source_revision": merge}, {"merge_sha": source},
                   {"target_revision": "f" * 40}):
        assert not reconcile({**snapshot, **change})
        blocked = review.review_record_for_feature("feat_002", root=root)
        assert blocked["acceptance_wait"] in {
            "verify_original_merge", "refresh_stack_identity", "verify_stack_merge",
        }
        assert blocked["stacked_acceptance"] == saved
        assert not blocked.get("completion_receipt")
    assert not git("ls-remote", "origin", f"refs/heads/{target}")
    assert not git("branch", "--list", target)

    # The parent forge receipt can arrive before local lifecycle closeout.
    assert review._accept_current_review_generation(
        "feat_001", parent, _accepted(parent, merge, merge), root=root
    )
    assert not review.review_record_for_feature("feat_001", root=root).get("completion_receipt")
    git("reset", "--soft", merge)
    assert reconcile(snapshot)
    held = review.review_record_for_feature("feat_002", root=root)
    assert held["acceptance_wait"] == "complete_canonical_feature"
    assert not review.stacked_release_current(held, "epic_001", root)

    if local_move:
        # The local completion move was made after the child PR was opened.
        # Only the exact move may be carried onto the Epic by reconciliation.
        feature = tmp_path / "child"
        git("worktree", "add", "--detach", str(feature), source)
        git("switch", "-c", epic)
        monkeypatch.setattr(review, "get_integration_worktree",
                            lambda repo, kind, fid: SimpleNamespace(path=feature if kind == "feature" else root))
        entry = SimpleNamespace(path=feature)
        with monkeypatch.context() as local:
            local.setattr(review, "get_integration_worktree", lambda *a: entry)
            review._close_merged_feature_on_target("feat_002", held, trunk=root)
    else:
        review._close_merged_feature_on_target("feat_002", held, trunk=root)
        git("push", "origin", f"HEAD:refs/heads/{epic}")
    assert reconcile(snapshot)
    assert git("ls-remote", "origin", f"refs/heads/{epic}").split()[0] == git("rev-parse", "HEAD")
    assert reconcile(snapshot)
    current = review.review_record_for_feature("feat_002", root=root)
    assert current["stacked_acceptance"] == saved
    assert current["completion_receipt"] == review._completion_identity(current)
    assert reconcile(snapshot)
    events, _ = review.read_events("epic_001", 0, root=root)
    assert [e.payload["feature_id"] for e in events if e.type == "FeatureCompleted"] == ["feat_002"]
    assert not git("ls-remote", "origin", f"refs/heads/{target}")


def test_independent_sibling_uses_published_route_after_target_deletion(tmp_path, monkeypatch):
    """The second ready sibling published to the first without a plan dependency."""
    import subprocess

    from cascade.stacked_dispatch import _set_dispatch_record

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    for fid in ("feat_001", "feat_002"):
        add_doc(root, id=fid, title=fid, tier="feature", status="completed", parent="epic_001")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    base = git("rev-parse", "HEAD")
    source = git("commit-tree", "HEAD^{tree}", "-p", base, "-m", "submit")
    merge = git("commit-tree", "HEAD^{tree}", "-p", base, "-p", source, "-m", "child")
    landed = git("commit-tree", "HEAD^{tree}", "-p", base, "-p", merge, "-m", "parent")
    parent = {**_review("feat_002", "epic/epic_001"), "source_head": merge}
    child = {**_review("feat_001", "feat/feat_002"), "source_head": source, "target_head": base}
    registry = root / ".cascade" / "reviews.json"
    registry.parent.mkdir(exist_ok=True)
    registry.write_text(json.dumps({"feat_001": child, "feat_002": parent}))
    snapshot = _accepted(child, source, merge)
    deleted = {
        **snapshot, "target_revision": None, "target_branch_missing": True,
        "accepted_merge_identity": {
            "available": False, "reason": "accepted_observed_target_head_unavailable",
        },
    }

    def reconcile(observation):
        row = review.review_record_for_feature("feat_001", root=root)
        return review._reconcile_stacked_acceptance("feat_001", row, observation, trunk=root)

    assert not reconcile(snapshot)
    selection = {"predecessor_id": "feat_002", "base_branch": "feat/feat_002",
                 "publication_base": base}
    for invalid in ({"publication_base": source}, {"base_branch": "feat/feat_999"},
                    {"predecessor_id": "feat_999"}):
        _set_dispatch_record(root, "feat_001", {**selection, **invalid})
        assert not reconcile(snapshot)
    _set_dispatch_record(root, "feat_001", selection)
    assert not reconcile(deleted)
    # Both PRs merged between polls. The parent's forge receipt can anchor
    # the child even while the parent's own acceptance is pending.
    review._record_forge_acceptance("feat_002", parent, _accepted(parent, merge, landed), root=root)
    parent = review.review_record_for_feature("feat_002", root=root)
    assert reconcile(deleted)
    held = review.review_record_for_feature("feat_001", root=root)
    assert held["acceptance_wait"] == "verify_stack_predecessor" and not held["closed"]
    assert review._accept_current_review_generation(
        "feat_002", parent, _accepted(parent, merge, landed), root=root,
    )
    monkeypatch.setattr(review, "get_integration_worktree", lambda *a: SimpleNamespace(path=root))
    monkeypatch.setattr(review, "head_sha", lambda *a: landed)
    finalized = []
    monkeypatch.setattr(review, "_finalize_merged_review_record",
                        lambda fid, rec, mr, **kw: finalized.append(mr.target_branch) or True)
    for invalid in ({"target_branch_missing": False}, {"merge_sha": base},
                    {"url": "different"}, {"target_revision": base}):
        assert not reconcile({**deleted, **invalid})
    assert not finalized
    assert reconcile(deleted)
    assert finalized == ["epic/epic_001"]
    assert review.review_record_for_feature("feat_001", root=root)["accepted_merge_sha"] == merge
    assert deleted["target_revision"] is None

def test_only_registered_unmodified_stack_merge_can_advance_parent(tmp_path):
    import subprocess

    root = make_repo(tmp_path)
    _stacked_board(root)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    base = git("rev-parse", "HEAD")
    source = git("commit-tree", "HEAD^{tree}", "-p", base, "-m", "child")
    parent = review._update_record(root, "feat_001", {"closed": False, "source_head": base})
    child = review._update_record(root, "feat_002", {"source_head": source, "target_head": base})
    feedback = {"review_feedback": {"operator_delivery_approval_allowed": True}}

    def allowed(tree, first, second, snapshot=feedback):
        merge = git("commit-tree", tree, "-p", first, "-p", second, "-m", "stack")
        receipt = {"generation": 0, "url": child["url"], "target_branch": child["target_branch"],
                   "source_revision": source, "merge_sha": merge}
        review._update_record(root, "feat_002", {"stacked_acceptance": receipt})
        accepted = {"source_revision": merge, "review_url": parent["url"],
                    "external_source_evidence_digest": "observed"}
        return review._external_review_approval_is_exact(parent, snapshot, accepted, "feat_001", root)

    assert allowed("HEAD^{tree}", base, source)
    assert not allowed("HEAD~1^{tree}", base, source)
    assert not allowed("HEAD^{tree}", source, base)
    assert not allowed("HEAD^{tree}", base, source, {"review_feedback": {"approval_state": "waiting"}})
