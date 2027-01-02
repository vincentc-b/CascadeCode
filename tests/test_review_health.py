"""Production wiring for Epic 35 review-health recovery."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import cascade.review_health as review_health
import cascade.review_rebase as review_rebase
import cascade.tracking as tracking
from cascade.review import review_record_for_feature
from cascade.review_health import reconcile_open_review_health
from cascade.task.action_recovery import load_action
from cascade.task_rollup import queue_task_merge
from cascade.watchdog.events import read_events
from tests.test_review_rebase import _execution_ready_turn
from tests.test_tracking_find import _github_evidence_runner
from tests.support import add_doc


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _conflicting_snapshot(*_args: object, **_kwargs: object) -> dict[str, object]:
    return {"state": "open", "mergeability": "conflicting", "comments": []}


def test_completed_review_replay_authenticates_before_mutable_authority(tmp_path, monkeypatch):
    from cascade.task.action_recovery import create_or_load_action
    from cascade.team_review_recovery import publish_team_review_resolution
    from tests.support import make_repo

    root = make_repo(tmp_path)
    owner = {"kind": "feature_team", "work_id": "feat_001"}
    create_or_load_action("replay", "review_rebase", root=root, attempt_bound=1,
                          recovery_state="completed", owning_team=owner)
    create_or_load_action("wrong-kind", "queued_task_merge", root=root, attempt_bound=1,
                          recovery_state="completed", owning_team=owner)
    monkeypatch.setattr("cascade.team_review_recovery._authorization",
                        lambda *_a, **_kw: pytest.fail("historical replay must not use mutable authority"))
    assert publish_team_review_resolution("replay", root=root, team_kind="feature_team", team_id="feat_001")["replayed"]
    with pytest.raises(PermissionError):
        publish_team_review_resolution("replay", root=root, team_kind="feature_team", team_id="feat_002")
    with pytest.raises(PermissionError):
        publish_team_review_resolution("wrong-kind", root=root, team_kind="feature_team", team_id="feat_001")


def test_open_mergeable_github_review_reaches_healthy_path_with_supported_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: {
            "state": "open",
            "mergeability": "mergeable",
            "source_revision": turn.observed_source_sha,
            "target_revision": turn.observed_target_sha,
            "review_health": {"state": "green", "checks": []},
        },
    )

    assert reconcile_open_review_health(root) == [
        {"owner_id": "feat_035_001", "outcome": "healthy"}
    ]


def test_monitor_shares_open_snapshot_with_closeout_within_one_sweep(tmp_path, monkeypatch):
    from cascade import automation, review

    root, turn = _execution_ready_turn(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled=true\npoll_seconds=60\n")
    calls = []

    def snapshot(_repo, mr):
        calls.append(mr.url)
        return _green_check_snapshot(turn)

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    automation.poll_reviews(root)
    automation.poll_reviews(root)
    assert len(calls) == 1
    assert review_record_for_feature("feat_035_001", root=root)["review_health"]["state"] == "green"


def test_monitor_wakes_only_affected_reviews_on_push_and_merge(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cascade import automation, review

    root, turn = _execution_ready_turn(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled=true\npoll_seconds=15\n")
    path = root / ".cascade/reviews.json"
    rows = json.loads(path.read_text())
    original = rows["feat_035_001"]
    original.update(forge="github")
    rows["feat_099_001"] = {**original, "url": "https://forge.example/repo/pull/149",
                            "source_branch": "feat/other", "target_branch": "epic/other",
                            "review_health": {"state": "green"}}
    path.write_text(json.dumps(rows))
    monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: now))
    calls = []
    def snapshot(repo, mr):
        calls.append((now, mr.source_branch))
        return _green_check_snapshot(turn)

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    now = 0
    automation.poll_reviews(root)
    assert len(calls) == 2
    calls.clear()
    source = original["source_branch"]
    target = original["target_branch"]
    _git(root, "push", "origin", f"+{source}:{target}")
    for now in (15, 59, 60, 120):
        automation.poll_reviews(root)
    assert calls == [(60, source)]
    # A locally recorded merge wakes siblings immediately, even between probes.
    rows = json.loads(path.read_text())
    rows["feat_035_002"] = {**original, "source_branch": "feat/sibling"}
    path.write_text(json.dumps(rows))
    now = 121
    automation.poll_reviews(root)
    calls.clear()
    rows = json.loads(path.read_text())
    rows["feat_035_002"].update(closed=True, accepted_merge_sha="a" * 40)
    path.write_text(json.dumps(rows))
    for now in (122, 123, 422):
        automation.poll_reviews(root)
    assert calls == [(122, source)]
    # Pending CI gets the five minute fallback. A settled review stays quiet.
    rows = json.loads(path.read_text())
    rows["feat_035_001"]["review_health"] = {"state": "pending"}
    path.write_text(json.dumps(rows))
    now = 423
    automation.poll_reviews(root)
    assert calls == [(122, source), (423, source)]
    now = 723
    automation.poll_reviews(root)
    assert len(calls) == 2


@pytest.mark.parametrize("closed", [False, True])
def test_only_unfinished_feature_closeout_uses_pending_cadence(tmp_path, monkeypatch, closed):
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from cascade import automation, review

    root, turn = _execution_ready_turn(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled=true\npoll_seconds=15\n")
    path = root / ".cascade/reviews.json"
    feature = "feat_035_001"
    row = json.loads(path.read_text())[feature]
    row.update(forge="github", observed_review_state="merged", closed=closed)
    path.write_text(json.dumps({feature: row}))
    snapshot = _green_check_snapshot(turn)
    snapshot["required_check_policy"].update(project_policy="declared", project_required=["build"])
    snapshot.update(state="merged", review_health={"state": "terminal", "reason": "merged"},
                    post_merge_ci={"state": "pending", "merge_sha": turn.observed_target_sha,
                                   "observed_target_sha": turn.observed_target_sha})
    assert review.record_feature_review_evidence(feature, snapshot, root=root)
    current = review_record_for_feature(feature, root=root)
    check = current["periodic_check"]
    observed = datetime.fromisoformat(check["observed_at"])
    cadence = timedelta(minutes=30 if closed else 5)
    assert datetime.fromisoformat(check["next_check_at"]) == observed + cadence
    assert datetime.fromisoformat(check["fresh_until"]) == observed + 2 * cadence
    calls = []
    monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: now))
    def poll(repo, review_ids=None):
        if review_ids is None or feature in review_ids:
            calls.append(now)

    monkeypatch.setattr(review, "poll_feature_reviews", poll)
    monkeypatch.setattr(review_health, "reconcile_open_review_health", lambda *a, **kw: [])
    monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts", lambda **kw: None)
    monkeypatch.setattr("cascade.watchdog.team_delivery.reconcile_team_delivery", lambda *a, **kw: None)
    for now in (0, 60, 299, 300):
        automation.poll_reviews(root)
    expected = [0] if closed else [0, 300]
    assert calls == expected
    assert review.review_poll_state({**current, "kind": "epic_close"}) == "pending"
    if not closed:
        assert review.review_poll_state(current) == "pending"
    current["closed"] = True
    path.write_text(json.dumps({feature: current}))
    now = 600
    automation.poll_reviews(root)
    assert calls == expected


def _green_check_snapshot(
    turn: object, *, name: object = "build", generation: object = 0
) -> dict[str, object]:
    source_head = turn.observed_source_sha
    return {
        "state": "open",
        "mergeability": "mergeable",
        "source_revision": source_head,
        "target_revision": turn.observed_target_sha,
        "review_health": {"state": "green", "checks": [name]},
        "required_check_policy": {"available": True, "required": [name]},
        "required_check_results": {
            "available": True,
            "source_head": source_head,
            "generation": generation,
            "statuses": {name: "success"},
            "checks": {
                name: {
                    "status": "success",
                    "generation": generation,
                    "source_head": source_head,
                }
            },
        },
        "review_feedback": {"available": True, "actionable": False},
    }


@pytest.mark.parametrize("generation", [None, "", True])
def test_authoritative_health_refuses_missing_or_boolean_check_generation(
    generation: object,
) -> None:
    snapshot = {
        "state": "open",
        "url": "https://example.test/pull/1",
        "source_branch": "feat/feat_001",
        "target_branch": "epic/epic_001",
        "source_revision": "source-head",
        "target_revision": "target-head",
        "review_identity": {
            "url": "https://example.test/pull/1",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
        },
        "mergeability": "mergeable",
        "required_check_policy": {
            "available": True,
            "source_head": "source-head",
            "target_head": "target-head",
            "required": ["build"],
        },
        "required_check_results": {
            "available": True,
            "source_head": "source-head",
            "statuses": {"build": "success"},
            "checks": {
                "build": {
                    "status": "success",
                    "source_head": "source-head",
                    "generation": generation,
                }
            },
        },
        "review_feedback": {"available": True, "actionable": False},
    }

    assert tracking._review_health(snapshot) == {
        "state": "conflict_or_moving_target",
        "reason": "stale_check_generation",
    }


def test_review_evidence_preserves_exact_utf8_boundaries_and_zero_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    name = "é" * 128
    generation = "🧪" * 64
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: _green_check_snapshot(turn, name=name, generation=generation),
    )

    assert reconcile_open_review_health(root) == [
        {"owner_id": "feat_035_001", "outcome": "healthy"}
    ]
    record = review_record_for_feature("feat_035_001", root=root)
    assert record is not None
    results = record["required_check_results"]
    assert results["generation"] == generation
    assert results["checks"][name]["generation"] == generation

    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: _green_check_snapshot(turn, generation=0),
    )
    assert reconcile_open_review_health(root)[0]["outcome"] == "healthy"
    record = review_record_for_feature("feat_035_001", root=root)
    assert record["required_check_results"]["generation"] == 0
    assert record["required_check_results"]["checks"]["build"]["generation"] == 0


@pytest.mark.parametrize(
    ("name", "generation"),
    [
        ("é" * 129, 1),
        ("build", "🧪" * 65),
        ("build", 10**64),
        ("build", True),
    ],
)
def test_oversized_or_malformed_authoritative_evidence_is_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: object,
    generation: object,
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: _green_check_snapshot(turn, name=name, generation=generation),
    )

    assert reconcile_open_review_health(root) == [
        {
            "owner_id": "feat_035_001",
            "outcome": "waiting",
            "wait_type": "evidence_unavailable",
            "reason": "review_evidence_persistence_failed",
        }
    ]
    record = review_record_for_feature("feat_035_001", root=root)
    assert record is not None
    assert record["review_health"] == {
        "state": "unavailable",
        "reason": "review_evidence_out_of_bounds",
        "checks": [],
        "checks_omitted": 0,
    }


def test_review_evidence_write_refusal_blocks_green_classification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: _green_check_snapshot(turn),
    )
    monkeypatch.setattr(
        review_health, "record_feature_review_evidence", lambda *_args, **_kwargs: False
    )

    assert reconcile_open_review_health(root) == [
        {
            "owner_id": "feat_035_001",
            "outcome": "waiting",
            "wait_type": "evidence_unavailable",
            "reason": "review_evidence_persistence_failed",
        }
    ]


def test_normalized_review_observation_over_32_kib_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    names = ["🧪" * 63 + chr(ord("A") + index) for index in range(20)]
    snapshot = _green_check_snapshot(turn)
    snapshot["review_health"] = {
        "state": "green",
        "reason": "🧪" * 160,
        "checks": names,
    }
    snapshot["required_check_policy"] = {
        "available": True,
        "error": "🧪" * 160,
        "source_head": "🧪" * 80,
        "target_head": "🧪" * 80,
        "required": names,
    }
    snapshot["required_check_results"] = {
        "available": True,
        "error": "🧪" * 160,
        "source_head": "🧪" * 80,
        "generation": "🧪" * 64,
        "statuses": {name: "🧪" * 40 for name in names},
        "checks": {
            name: {
                "status": "🧪" * 40,
                "generation": "🧪" * 64,
                "source_head": "🧪" * 80,
                "observed_at": "🧪" * 64,
            }
            for name in names
        },
    }
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health, "merge_request_snapshot", lambda *_args: snapshot
    )

    result = reconcile_open_review_health(root)[0]

    assert result["outcome"] == "waiting"
    assert result["wait_type"] == "evidence_unavailable"
    record = review_record_for_feature("feat_035_001", root=root)
    assert record["review_health"]["state"] == "unavailable"


def test_monitor_publishes_an_already_resolved_owned_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    _git(root, "merge", "epic/epic_035", "--no-edit")
    resolved_head = _git(root, "rev-parse", "HEAD")
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", _conflicting_snapshot)
    monkeypatch.setattr(
        review_rebase, "validation_command", lambda root: (sys.executable, "-c", "")
    )

    result = reconcile_open_review_health(root)

    assert result == [
        {
            "owner_id": "feat_035_001",
            "action_id": turn.action_id,
            "outcome": "published",
        }
    ]
    remote_head = _git(
        root, "ls-remote", "origin", "refs/heads/feat/feat_035_001"
    ).split()[0]
    assert remote_head == resolved_head
    action = load_action(turn.action_id, root=root)
    assert action is not None and action["recovery_state"] == "completed"


def test_monitor_routes_an_unresolved_feature_review_once_to_its_feature_team(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", _conflicting_snapshot)

    first = reconcile_open_review_health(root)
    second = reconcile_open_review_health(root)

    assert first[0]["outcome"] == "routed"
    assert second[0]["outcome"] == "routed"
    action = load_action(turn.action_id, root=root)
    assert action is not None
    assert action["recovery"]["owning_team"] == {
        "kind": "feature_team",
        "work_id": "feat_035_001",
    }
    events, _ = read_events("feat_035_001", 0, root=root)
    requests = [
        event for event in events if event.type == "BranchActionRecoveryRequested"
    ]
    assert len(requests) == 1
    assert requests[0].payload["action_id"] == turn.action_id


def test_health_inquiry_is_executable_and_recurring_incidents_get_new_generation(
    tmp_path, monkeypatch
):
    from cascade.feature.review_recovery import publish_review_resolution
    from cascade.war_room.recovery_incident import recovery_incidents_by_work_id

    root, turn = _execution_ready_turn(tmp_path)
    (root / ".git/info/exclude").write_text(".cascade/\ndocs/_queue/\n")
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *a: {"state": "open", "mergeability": "unknown"},
    )
    incident = reconcile_open_review_health(root)[0]["action_id"]
    assert reconcile_open_review_health(root)[0]["action_id"] == incident
    with pytest.raises(PermissionError, match="different team"):
        publish_review_resolution(incident, feature_id="feat_999_001", root=root)
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *a: {"state": "open", "mergeability": "mergeable"},
    )
    healed = publish_review_resolution(incident, feature_id="feat_035_001", root=root)
    assert healed["recovery_state"] == "completed"
    assert healed["outcomes"][0]["outcome"] == "healthy"
    assert "feat_035_001" not in recovery_incidents_by_work_id(root=root)
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *a: {"state": "open", "mergeability": "unknown"},
    )
    renewed = reconcile_open_review_health(root)[0]["action_id"]
    assert renewed != incident
    assert (
        load_action(renewed, root=root)["recovery_state"] == "awaiting_owner_decision"
    )
    events, _ = read_events("feat_035_001", 0, root=root)
    assert len([e for e in events if e.type == "BranchActionRecoveryRequested"]) == 2


@pytest.mark.parametrize("failure", ["fetch", "worktree", "admission"])
def test_health_failure_rechecks_and_admits_actual_review_publication(
    tmp_path, monkeypatch, failure
):
    from cascade.feature.review_recovery import publish_review_resolution

    root, turn = _execution_ready_turn(tmp_path)
    (root / ".git/info/exclude").write_text(".cascade/\ndocs/_queue/\n")
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", _conflicting_snapshot)
    with monkeypatch.context() as broken:
        if failure == "fetch":
            broken.setattr(review_health, "_fetch_review_heads", lambda *a: None)
        elif failure == "worktree":
            broken.setattr(review_health, "get_integration_worktree", lambda *a: None)
        elif failure == "admission":
            # Move the target after the fixture's first admission so this
            # poll must admit a new exact-head action, then refuse dirty work.
            _git(root, "checkout", "epic/epic_035")
            (root / "next-target.txt").write_text("new target generation\n")
            _git(root, "add", "next-target.txt")
            _git(root, "commit", "-m", "Advance target after earlier admission")
            _git(root, "push", "origin", "epic/epic_035")
            _git(root, "checkout", "feat/feat_035_001")
            (root / "unfinished.txt").write_text("Preserve this owned work\n")
        incident = reconcile_open_review_health(root)[0]["action_id"]
        assert (
            publish_review_resolution(incident, feature_id="feat_035_001", root=root)[
                "recovery_state"
            ]
            != "completed"
        )
    if failure == "admission":
        _git(root, "add", "unfinished.txt")
        _git(root, "commit", "-m", "Preserve owned work before recovery")
    _git(root, "merge", "epic/epic_035", "--no-edit")
    monkeypatch.setattr(
        review_rebase, "validation_command", lambda root: (sys.executable, "-c", "")
    )
    result = publish_review_resolution(incident, feature_id="feat_035_001", root=root)
    assert result["recovery_state"] == "completed"
    assert result["outcomes"][0]["outcome"] == "published"
    published_id = result["outcomes"][0]["action_id"]
    assert load_action(published_id, root=root)["recovery_state"] == "completed"
    assert _git(root, "ls-remote", "origin", "refs/heads/feat/feat_035_001").split()[
        0
    ] == _git(root, "rev-parse", "HEAD")
    assert (
        publish_review_resolution(incident, feature_id="feat_035_001", root=root)[
            "outcomes"
        ][0]["outcome"]
        == "healthy"
    )


def test_validation_and_publication_failures_remain_owned_and_retryable(
    tmp_path, monkeypatch
):
    from cascade.feature.review_recovery import publish_review_resolution

    root, turn = _execution_ready_turn(tmp_path)
    (root / ".git/info/exclude").write_text(".cascade/\ndocs/_queue/\n")
    _git(root, "merge", "epic/epic_035", "--no-edit")
    monkeypatch.setattr(
        review_rebase,
        "validation_command",
        lambda root: (sys.executable, "-c", "raise SystemExit(1)"),
    )
    failed = publish_review_resolution(
        turn.action_id, feature_id="feat_035_001", root=root
    )
    assert failed["recovery_state"] == "awaiting_owner_decision"
    assert (
        load_action(turn.action_id, root=root)["recovery"]["owning_team"]["work_id"]
        == "feat_035_001"
    )
    assert (
        _git(root, "ls-remote", "origin", "refs/heads/feat/feat_035_001").split()[0]
        == turn.observed_source_sha
    )
    monkeypatch.setattr(
        review_rebase, "validation_command", lambda root: (sys.executable, "-c", "")
    )
    result = publish_review_resolution(
        turn.action_id, feature_id="feat_035_001", root=root
    )
    assert result["recovery_state"] == "completed"
    action = load_action(turn.action_id, root=root)
    assert action["attempt_count"] == 2
    assert action["attempts"][0]["outcome"] == "failed"
    assert (
        publish_review_resolution(turn.action_id, feature_id="feat_035_001", root=root)[
            "attempt_count"
        ]
        == 2
    )


@pytest.mark.parametrize(
    ("health", "wait_type"),
    [
        ({"state": "pending", "checks": ["build"]}, "pending"),
        ({"state": "missing", "checks": ["build"]}, "missing"),
        (
            {"state": "conflict_or_moving_target", "reason": "stale_check_generation"},
            "conflict_or_moving_target",
        ),
        (
            {"state": "approval_only_wait", "reason": "approval_pending"},
            "approval_only_wait",
        ),
        (
            {
                "state": "transient_outage",
                "reason": "required_check_policy_unavailable",
            },
            "transient_outage",
        ),
    ],
)
def test_normalized_non_actionable_health_is_a_typed_wait_without_recovery_event(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    health: dict[str, object],
    wait_type: str,
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    monkeypatch.setattr(
        review_health,
        "merge_request_snapshot",
        lambda *_args: {
            "state": "open",
            "mergeability": "mergeable",
            "source_revision": turn.observed_source_sha,
            "target_revision": turn.observed_target_sha,
            "review_health": health,
        },
    )
    before, _ = read_events("feat_035_001", 0, root=root)

    result = reconcile_open_review_health(root)

    assert result[0]["outcome"] == "waiting"
    assert result[0]["wait_type"] == wait_type
    after, _ = read_events("feat_035_001", 0, root=root)
    assert after == before


def test_snapshot_outage_is_a_transient_wait_without_an_action(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")

    def unavailable(*_args: object) -> dict[str, object]:
        raise OSError("forge unavailable")

    monkeypatch.setattr(review_health, "merge_request_snapshot", unavailable)

    assert reconcile_open_review_health(root) == [
        {
            "owner_id": "feat_035_001",
            "outcome": "waiting",
            "wait_type": "transient_outage",
            "reason": "review_snapshot_failed",
        }
    ]


def _register_health_checkouts(root: Path) -> None:
    """Give evidence routing the actual pair instead of a single-checkout rebase fixture."""
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, save_registry,
    )

    _git(root, "checkout", "--detach")
    entries = []
    for tier, identifier, branch in (
        ("epic", "epic_035", "epic/epic_035"),
        ("feature", "feat_035_001", "feat/feat_035_001"),
    ):
        path = integration_worktree_path(tier, identifier, trunk=root)
        path.parent.mkdir(parents=True, exist_ok=True)
        _git(root, "worktree", "add", str(path), branch)
        entries.append(IntegrationWorktree(tier, identifier, branch, path, _git(path, "rev-parse", "HEAD")))
    save_registry(root, entries)


def test_failed_check_reuses_material_repair_identity_and_changed_run_reevaluates_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.feature.repair as feature_repair
    import cascade.team_supervision as team_supervision

    root, turn = _execution_ready_turn(tmp_path)
    _register_health_checkouts(root)
    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")
    run = {"id": 41}

    def snapshot(*_args: object) -> dict[str, object]:
        check = {
            "status": "failure",
            "generation": run["id"],
            "source_head": turn.observed_source_sha,
        }
        return {
            "state": "open",
            "mergeability": "mergeable",
            "source_branch": "feat/feat_035_001",
            "target_branch": "epic/epic_035",
            "source_revision": turn.observed_source_sha,
            "target_revision": turn.observed_target_sha,
            "required_check_results": {
                "available": True,
                "source_head": turn.observed_source_sha,
                "statuses": {"build": "failure"},
                "checks": {"build": check},
            },
            "review_health": {"state": "failed", "checks": ["build"]},
        }

    admitted: list[dict[str, object]] = []
    durable_actions: list[dict[str, object]] = []

    def request(
        _feature_id: str, request_id: str, **kwargs: object
    ) -> dict[str, object]:
        admitted.append({"request_id": request_id, **kwargs})
        existing = next(
            (row for row in durable_actions if row["request_id"] == request_id), None
        )
        if existing is not None:
            return {
                "action_id": f"feature-repair-{existing['generation']}",
                "generation": existing["generation"],
                "admitted": True,
                "replayed": True,
            }
        if durable_actions:
            writer = durable_actions[-1]
            return {
                "action_id": f"feature-repair-{writer['generation']}",
                "generation": writer["generation"],
                "admitted": False,
                "replayed": True,
                "blocker": "repair_writer_active",
            }
        generation = len(durable_actions) + 1
        durable_actions.append(
            {
                "action_id": f"feature-repair-{generation}",
                "request_id": request_id,
                "generation": generation,
                "request_evidence": kwargs["evidence"],
            }
        )
        return {
            "action_id": f"feature-repair-{generation}",
            "generation": generation,
            "admitted": True,
            "replayed": False,
        }

    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(team_supervision, "request_feature_review_repair", request)
    monkeypatch.setattr(
        feature_repair,
        "feature_repair_actions",
        lambda *_args, **_kwargs: list(durable_actions),
    )

    first = reconcile_open_review_health(root)[0]
    replay = reconcile_open_review_health(root)[0]
    run["id"] = 42
    changed = reconcile_open_review_health(root)[0]

    assert first["outcome"] == "routed"
    assert replay["outcome"] == "waiting"
    assert replay["wait_type"] == "repair_generation_reused"
    assert changed["outcome"] == "waiting"
    assert changed["wait_type"] == "repair_writer_active"
    assert len(admitted) == 2
    assert admitted[1]["request_id"] != admitted[0]["request_id"]
    assert replay["repair_generation"] == 1
    assert changed["repair_generation"] == 1
    assert len(durable_actions) == 1
    assert first["material_identity"] == replay["material_identity"]
    assert changed["material_identity"] != replay["material_identity"]


def test_scripted_normalized_check_runs_update_downstream_fence_without_redispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Production normalization feeds one durable downstream evidence fence."""

    import cascade.feature.repair as feature_repair
    import cascade.team_supervision as team_supervision

    root, turn = _execution_ready_turn(tmp_path)
    _register_health_checkouts(root)
    review_path = root / ".cascade" / "reviews.json"
    review_rows = json.loads(review_path.read_text())
    review_rows["feat_035_001"].update(
        url="https://github.com/example/project/pull/35", number="35", forge="github"
    )
    review_path.write_text(json.dumps(review_rows), encoding="utf-8")
    add_doc(
        root,
        id="feat_035_002",
        title="Dependent Feature",
        tier="feature",
        status="active",
        parent="epic_035",
        depends_on=["feat_035_001"],
    )
    add_doc(
        root,
        id="task_035_002_999",
        title="Downstream delivery",
        tier="task",
        status="active",
        parent="feat_035_002",
    )
    add_doc(
        root,
        id="feat_035_003",
        title="Unrelated Feature",
        tier="feature",
        status="active",
        parent="epic_035",
    )
    add_doc(
        root,
        id="task_035_003_999",
        title="Unrelated delivery",
        tier="task",
        status="active",
        parent="feat_035_003",
    )
    queue_task_merge("task_035_002_999", root=root)
    queue_task_merge("task_035_003_999", root=root)
    material = {
        "run_id": 41,
        "observed_at": "2026-01-01T00:00:00Z",
        "source_head": turn.observed_source_sha,
        "target_head": turn.observed_target_sha,
    }

    monkeypatch.setattr(review_health, "detect_forge", lambda _root: "github")

    def normalized(root: Path, mr: tracking.MergeRequest) -> dict[str, object]:
        transport_mr = tracking.MergeRequest(
            "https://github.com/example/project/pull/35",
            "35",
            "github",
            "feat/feat_035_001",
            "epic/epic_035",
            False,
        )
        runner = _github_evidence_runner(
            transport_mr,
            policy={"contexts": ["build"]},
            checks=[
                {
                    "id": material["run_id"],
                    "name": "build",
                    "head_sha": material["source_head"],
                    "conclusion": "failure",
                    "completed_at": material["observed_at"],
                    "details_url": f"https://github.com/example/project/actions/runs/{material['run_id']}?diagnostic={material['observed_at']}",
                }
            ] + [
                {"id": 100 + i, "name": f"aaa_optional_{i:02d}",
                 "head_sha": material["source_head"], "conclusion": "failure"}
                for i in range(25)
            ],
            target_sha=material["target_head"], source_sha=material["source_head"],
        )

        def material_runner(
            args: list[str], runner_root: Path
        ) -> subprocess.CompletedProcess[str]:
            scripted_args = [
                arg.replace("epic%2Fepic_035", "epic/epic_035") for arg in args
            ]
            result = runner(scripted_args, runner_root)
            if args[:3] == ["gh", "pr", "view"] and result.returncode == 0:
                payload = json.loads(result.stdout)
                payload["commits"] = [{"oid": material["source_head"]}]
                return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
            return result

        return tracking.merge_request_snapshot(
            root,
            transport_mr,
            runner=material_runner,
        )

    durable_actions: list[dict[str, object]] = []

    def request(
        _feature_id: str, request_id: str, **kwargs: object
    ) -> dict[str, object]:
        if durable_actions:
            current = durable_actions[0]
            return {
                "action_id": current["action_id"],
                "generation": current["generation"],
                "admitted": False,
                "replayed": True,
                "blocker": "repair_writer_active",
            }
        current = {
            "action_id": "repair:feat_035_001",
            "request_id": request_id,
            "generation": 1,
            "request_evidence": kwargs["evidence"],
        }
        durable_actions.append(current)
        return {
            "action_id": current["action_id"],
            "generation": 1,
            "admitted": True,
            "replayed": False,
        }

    monkeypatch.setattr(review_health, "merge_request_snapshot", normalized)
    monkeypatch.setattr(team_supervision, "request_feature_review_repair", request)
    monkeypatch.setattr(
        feature_repair,
        "feature_repair_actions",
        lambda *_args, **_kwargs: list(durable_actions),
    )

    first = reconcile_open_review_health(root)[0]
    initial = json.loads(review_path.read_text())["feat_035_001"]
    material["observed_at"] = "2026-01-02T00:00:00Z"
    replay = reconcile_open_review_health(root)[0]
    replayed = json.loads(review_path.read_text())["feat_035_001"]
    assert initial["periodic_check"]["material_generation"] == replayed["periodic_check"]["material_generation"]
    assert replayed["periodic_check"]["outcome"] == "actionable_failure"
    from cascade.review import _review_evidence_projection
    projected = _review_evidence_projection(replayed, None)
    assert projected["common_outcome"] == "actionable_failure"
    assert projected["check_id"] == "open_review.delivery"
    malformed = {**replayed, "periodic_check": {**replayed["periodic_check"], "fresh_until": "invalid"}}
    assert _review_evidence_projection(malformed, None)["health_state"] == "unavailable"

    assert replayed["required_check_results"]["checks"]["build"]["details_url"].endswith("/41")
    assert replayed["required_check_results"]["checks_omitted"] == 6
    assert len(replayed["required_check_results"]["checks"]) == 20
    assert replayed["required_check_policy"]["forge_policy"] == "known_required"
    first_action = load_action("task_035_002_999:queued_merge", root=root)
    first_observation = first_action["metadata"]["upstream_review_observation"]
    material["run_id"] = 42
    changed = reconcile_open_review_health(root)[0]
    changed_action = load_action("task_035_002_999:queued_merge", root=root)
    changed_observation = changed_action["metadata"]["upstream_review_observation"]
    material["source_head"] = "a" * 40
    source_changed = reconcile_open_review_health(root)[0]
    source_observation = load_action("task_035_002_999:queued_merge", root=root)[
        "metadata"
    ]["upstream_review_observation"]
    material["source_head"] = turn.observed_source_sha
    material["target_head"] = "b" * 40
    target_changed = reconcile_open_review_health(root)[0]
    target_action = load_action("task_035_002_999:queued_merge", root=root)
    target_observation = target_action["metadata"]["upstream_review_observation"]
    unrelated_action = load_action("task_035_003_999:queued_merge", root=root)

    assert first["outcome"] == "routed"
    assert replay["wait_type"] == "repair_generation_reused"
    assert changed["wait_type"] == "repair_writer_active"
    assert source_changed["wait_type"] == "evidence_unavailable"
    assert target_changed["reason"] == "stale_target_head"
    assert (
        first_observation["blocker_identity"] == changed_observation["blocker_identity"]
    )
    assert (
        first_observation["evidence_generation"]
        != changed_observation["evidence_generation"]
    )
    assert source_observation == changed_observation
    assert target_observation == changed_observation
    persisted = json.loads(review_path.read_text())["feat_035_001"]
    assert persisted["target_head"] == turn.observed_target_sha
    assert persisted["periodic_check"]["outcome"] == "actionable_failure"
    assert reconcile_open_review_health(root)[0]["reason"] == "stale_target_head"
    assert target_action["attempt_count"] == 0
    assert first_observation["feature_id"] == "feat_035_001"
    assert first_observation["dependent_feature_id"] == "feat_035_002"
    assert first_observation["source_ref"] == "feat/feat_035_001"
    assert first_observation["target_ref"] == "epic/epic_035"
    assert "upstream_review_observation" not in unrelated_action["metadata"]


def test_accepted_feature_does_not_reopen_for_red_epic_push(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = {
        "url": "https://github.com/example/project/pull/35",
        "number": "35",
        "forge": "github",
        "source_branch": "feat/feat_035_001",
        "target_branch": "epic/epic_035",
        "closed": True,
        "accepted_merge_sha": "a" * 40,
    }
    snapshot = {
        "state": "merged",
        "accepted_merge_identity": {
            "available": True,
            "merge_sha": "a" * 40,
            "observed_target_head": "b" * 40,
        },
        "post_merge_ci": {
            "state": "red",
            "merge_sha": "a" * 40,
            "observed_target_sha": "b" * 40,
            "checks": ["boot"],
        },
    }
    monkeypatch.setattr(
        review_health, "merge_request_snapshot", lambda *_a, **_k: snapshot
    )
    monkeypatch.setattr(
        review_health, "record_feature_review_evidence", lambda *_a, **_k: True
    )
    monkeypatch.setattr(review_health, "_merged_health_outcome",
                        lambda fid, root: {"owner_id": fid, "outcome": "completed"})
    result = review_health._reconcile_accepted_review_health(
        "feat_035_001", tmp_path, record, forge="github", owner=None
    )
    assert result == {"owner_id": "feat_035_001", "outcome": "completed", "merge_sha": "a" * 40}
    # Product trunk still has its independent post-merge policy.
    result = review_health._reconcile_accepted_review_health(
        "epic_035", tmp_path, record, forge="github", owner=None
    )
    assert result["wait_type"] == "approval_required"
    assert result["original_lineage_preserved"] is True


def test_poll_rotates_completed_epic_history_after_live_reviews(tmp_path):
    from types import SimpleNamespace
    from cascade.review_health import _poll_order

    records = {
        **{f"closed_{i}": {"closed": True} for i in range(111)},
        "epic_old": {"stage": "completed"},
        "feat_old": {"closed": True, "accepted_merge_sha": "abc"},
        "feat_live": {},
        "feat_verifying": {"closed": True, "accepted_merge_sha": "def"},
        "feat_verifying_next": {"closed": True, "accepted_merge_sha": "ghi"},
    }
    board = SimpleNamespace(by_id={
        "feat_old": SimpleNamespace(parent="epic_old"),
        "feat_live": SimpleNamespace(parent="epic_live"),
        "feat_verifying": SimpleNamespace(parent="epic_live"),
    })
    for verifying, historical in (
        ("feat_verifying", "epic_old"),
        ("feat_verifying_next", "feat_old"),
        ("feat_verifying", "epic_old"),
    ):
        assert _poll_order(tmp_path, records, board) == ["feat_live", verifying, historical]


def test_restart_checks_pending_epic_ci_alongside_older_history(tmp_path):
    from types import SimpleNamespace

    records = {
        "epic_013": {"stage": "completed", "kind": "epic_close"},
        "epic_061": {"stage": "completed", "kind": "epic_close",
                     "closed": True, "post_merge_ci": {"state": "pending"}},
    }
    board = SimpleNamespace(by_id={})
    assert review_health._poll_order(tmp_path, records, board) == ["epic_061", "epic_013"]
    records["epic_061"]["post_merge_ci"]["state"] = "green"
    assert review_health._poll_order(tmp_path, records, board) == ["epic_061"]
    assert review_health._poll_order(tmp_path, records, board) == ["epic_013"]


def test_green_merge_keeps_feature_health_pending_until_team_retires(tmp_path, monkeypatch):
    from cascade.workspace import integration_worktree

    record = {"closed": False, "closeout_blocker": {"code": "approval_evidence_stale"}}
    monkeypatch.setattr(review_health, "review_record_for_feature", lambda *a, **kw: record)
    monkeypatch.setattr(review_health, "_reconcile_completed_review", lambda *a: None)
    monkeypatch.setattr(integration_worktree, "get_integration_worktree", lambda *a: object())
    pending = review_health._merged_health_outcome("feat_001", tmp_path)
    assert pending["outcome"] == "waiting"
    assert pending["reason"] == "approval_evidence_stale"
    record.update(closed=True, closeout_blocker=None)
    assert review_health._merged_health_outcome("feat_001", tmp_path)["outcome"] == "waiting"
    monkeypatch.setattr(integration_worktree, "get_integration_worktree", lambda *a: None)
    assert review_health._merged_health_outcome("feat_001", tmp_path)["outcome"] == "completed"


@pytest.mark.parametrize(("mandatory", "clean_advance", "stalled", "advance"), [
    (False, False, False, None), (False, True, False, None), (True, False, False, None),
    pytest.param(True, False, True, None, id="retired-feature-handoff"),
    *[pytest.param(True, False, False, case, id=case)
      for case in ("ci-target-advance", "ci-during-validation", "ci-before-push", "ci-repeated-advances")],
    *[pytest.param(False, False, False, case, id="advance-" + case)
      for case in ("clean", "semantic", "owner", "direct-git", "during-validation", "external")],
])
def test_normalized_epic_conflict_routes_once(tmp_path, monkeypatch, mandatory, clean_advance, stalled, advance):
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, save_registry,
    )
    from tests.support import make_repo

    root = make_repo(tmp_path, role_skills=mandatory)
    epic = "epic_035"
    source = f"epic/{epic}"
    from datetime import datetime, timezone
    from cascade.board import read_doc, write_doc

    add_doc(root, id=epic, title="Epic", tier="epic", status="active")
    add_doc(root, id="epic_036", title="Concurrent Epic", tier="epic", status="active")
    add_doc(root, id="feat_035_001", title="Retained Feature", tier="feature", status="completed", parent=epic)
    add_doc(root, id="task_035_001_001", title="Retained Task", tier="task",
            status="completed", parent="feat_035_001")
    doc = read_doc(epic, root=root)
    doc.meta.plan_approved_at = datetime.now(timezone.utc)
    if mandatory:
        doc.meta.provider = "codex"
        doc.meta.models = {role: "offered" for role in ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe")}
    write_doc(doc, root=root)
    (root / ".gitignore").write_text(".cascade/\n" + ("docs/_war_room/chat/*.jsonl\n" if stalled or (mandatory and advance) else ""))
    (root / "shared.txt").write_text("base")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "base")
    checkout = integration_worktree_path("epic", epic, trunk=root)
    _git(root, "branch", "-m", "release")
    _git(root, "worktree", "add", "-b", source, str(checkout))
    other = integration_worktree_path("epic", "epic_036", trunk=root)
    _git(root, "worktree", "add", "-b", "epic/epic_036", str(other))
    for path, content in ((other, "target"), (checkout, "source")):
        file = "target.txt" if clean_advance and content == "target" else "shared.txt"
        (path / file).write_text(content)
        _git(path, "add", file)
        _git(path, "commit", "-m", content)
    _git(root, "merge", "--no-ff", "epic/epic_036", "-m", "Accept concurrent Epic on configured trunk")
    if mandatory:
        # Cleanly integrate the target before the initial review; the failure
        # is a check, not a merge conflict.
        _git(checkout, "merge", "-s", "ours", "release", "-m", "integrate target")
    if mandatory or advance:
        # A real Epic PR already stages the completed document in its checkout.
        from cascade.board.store import move_doc
        save_registry(root, [IntegrationWorktree("epic", epic, source, checkout, _git(checkout, "rev-parse", "HEAD"))])
        move_doc(epic, "completed", root=checkout)
    source_sha = _git(checkout, "rev-parse", "HEAD")
    target_sha = _git(root, "rev-parse", "HEAD")
    remote = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True)
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", source, "release")
    save_registry(root, [IntegrationWorktree("epic", epic, source, checkout, source_sha)])
    record = {
        "url": "https://github.com/example/project/pull/147", "number": None if stalled else "147",
        "forge": "github", "kind": "epic_close", "stage": "implementation_review_pending", "verified_closure": False, "current_generation": 0, "source_branch": source, "target_branch": "release",
        "source_head": source_sha, "target_head": target_sha,
    }
    (root / ".cascade" / "reviews.json").write_text(json.dumps({epic: record}))
    check = ("assert open('shared.txt').read() == 'source' and open('target.txt').read() == 'target'"
             if clean_advance else "assert open('shared.txt').read() == 'source and target'")
    (root / "cascade.toml").write_text(
        ('[automation]\nenabled = true\nmandatory_review_checks = ["Recovery contract"]\n' if mandatory else '')
        + '[validation]\nreview_command = ' + json.dumps([sys.executable, "-c", check])
        + '\nreview_timeout_seconds = 10\n'
    )
    material = {"conflict": False, "policy_error": "offline", "conclusion": None, "run": 17, "approval": "APPROVED"}
    transport_calls = []

    # The failed job remains linked to the original PR source and base.
    check_base = target_sha

    def normalized(repo, mr):
        from dataclasses import replace

        extra = {}
        if mandatory and advance and material["run"] == 17:
            extra["pull_requests"] = [{
                "url": "https://api.github.com/repos/example/project/pulls/147", "number": 147,
                "head": {"ref": source, "sha": source_sha},
                "base": {"ref": "release", "sha": check_base},
            }]
        # The forge knows its own number even if Cascade stored only the URL.
        runner = _github_evidence_runner(
            replace(mr, number="147"), policy={"contexts": [] if mandatory else ["build"]},
            policy_error=material["policy_error"], target_sha=target_sha, source_sha=source_sha,
            review_decision=material["approval"],
            checks=[{**extra, "id": material["run"], "name": "Recovery contract" if mandatory else "build", "head_sha": source_sha,
                     "conclusion": material["conclusion"], "status": material.get("status", "completed")}],
        )

        def transport(args, runner_root):
            transport_calls.append(args)
            result = runner(args, runner_root)
            if args[:3] == ["gh", "pr", "view"]:
                payload = json.loads(result.stdout)
                payload["commits"] = [{"oid": source_sha}]
                if material["conflict"]:
                    payload.update(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
                return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
            return result

        return tracking.merge_request_snapshot(repo, mr, runner=transport)

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", normalized)
    assert reconcile_open_review_health(root)[0]["reason"] == "required_check_policy_unavailable"
    material["policy_error"] = None
    assert reconcile_open_review_health(root)[0]["outcome"] == "waiting"
    material["conclusion"] = "success"
    assert reconcile_open_review_health(root)[0]["outcome"] == "healthy"
    assert not read_events(epic, 0, root=root)[0]
    material["conflict"] = not mandatory
    if mandatory:
        material["conclusion"] = "failure"
        material["approval"] = "REVIEW_REQUIRED"

    (checkout / "dirty.txt").write_text("preserve")
    assert reconcile_open_review_health(root)[0]["reason"] == "repair_checkout_dirty_or_unreadable"
    (checkout / "dirty.txt").unlink()
    if not mandatory:
        # Forge target observation is stale relative to origin.
        _git(root, "commit", "--allow-empty", "-m", "advance target")
        _git(root, "push", "origin", "release")
        assert reconcile_open_review_health(root)[0]["reason"] == "review_remote_heads_changed_or_unavailable"
        target_sha = _git(root, "rev-parse", "HEAD")
    assert not read_events(epic, 0, root=root)[0]

    if clean_advance:
        published = reconcile_open_review_health(root)[0]
        assert published["outcome"] == "published", published
        candidate = _git(checkout, "rev-parse", "HEAD")
        assert _git(checkout, "show", "-s", "--format=%P", candidate).split() == [source_sha, target_sha]
        assert _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0] == candidate
        assert _git(root, "ls-remote", "origin", "refs/heads/release").split()[0] == target_sha
        assert not read_events(epic, 0, root=root)[0]
        return
    if mandatory:
        from cascade import automation
        monkeypatch.setattr("cascade.review.poll_feature_reviews", lambda *_: None)
        monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts", lambda **_: None)
        automation._last_review_poll.pop(str(root.resolve()), None)
        automation.poll_reviews(root)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: reconcile_open_review_health(root)[0], range(2)))
    first = next((row for row in outcomes if row["outcome"] == "routed"), outcomes[0])
    assert first["outcome"] == "routed", outcomes
    # Reload process-local module state; only persisted action identity matters.
    import importlib
    importlib.reload(review_health)
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", normalized)
    second = review_health.reconcile_open_review_health(root)[0]
    assert second["action_id"] == first["action_id"]
    action = load_action(first["action_id"], root=root)
    assert action["action_kind"] == "review_rebase"
    assert action["recovery"]["owning_team"] == {"kind": "epic_team", "work_id": epic}
    events, _ = read_events(epic, 0, root=root)
    assert len([event for event in events if event.type == "BranchActionRecoveryRequested"]) == 1

    # The same admitted action is consumed by the owner, not a fabricated
    # second resolution request. A semantic decision precedes publication.
    from cascade.epic.review_recovery import publish_review_resolution
    from cascade.task.incident_budget import read_incident_budget
    action_id = first["action_id"]
    from cascade.review import list_open_reviews
    from cascade.war_room.serialize import board_view_from_index, work_doc_to_dict
    from cascade.workspace.integration_worktree import merged_board_readonly

    if mandatory:
        assert action["recovery"]["evidence"]["check_request"]["mandatory_runs"]["Recovery contract"]["generation"] == 17
        assert read_incident_budget(action_id, root=root)["status"] == "active"
        from cascade.agent.graph_turn import _mandatory_repair_turn
        event = next(e for e in events if e.type == "BranchActionRecoveryRequested")
        turn, request = _mandatory_repair_turn(epic, {"kind": "event", "text": event.type + " " + json.dumps(event.payload)}, "epic_manager", root=root)
        assert turn.incident_id == action_id
        assert request["dedup_key"] == action["recovery"]["evidence"]["check_request"]["dedup_key"]
        assert request["policy"]["forge_policy"] == "known_empty"
        assert request["policy"]["project_required"] == ["Recovery contract"]
        assert request["objective"]
        assert publish_review_resolution(action_id, epic_id=epic, root=root)["reason"] == "local_resolution_not_ready"
        # Expiry is independent of the stable failure digest. The original
        # persisted queue event must not spend allowance until re-observed.
        from cascade.agent.errors import ProviderBudgetRefusedError
        from cascade import periodic_checks, automation
        from datetime import timedelta
        from tests.test_review_recovery_journey import _budget_clock
        latest = {"kind": "event", "text": event.type + " " + json.dumps(event.payload)}
        original_budget = read_incident_budget(action_id, root=root)
        expiry = datetime.fromisoformat(review_record_for_feature(epic, root=root)["periodic_check"]["fresh_until"])
        with monkeypatch.context() as expired:
            expired.setattr(periodic_checks, "datetime", _budget_clock(expiry + timedelta(seconds=1)))
            with pytest.raises(ProviderBudgetRefusedError, match="refresh_current_mandatory_check"):
                _mandatory_repair_turn(epic, latest, "epic_manager", root=root)
        assert read_incident_budget(action_id, root=root) == original_budget
        # Restart the periodic cadence; use the actual monitor entry point.
        # The unrelated merge-comment and completion paths are exercised by
        # their own integration tests, with no live forge transport here.
        automation._last_review_poll.pop(str(root.resolve()), None)
        automation.poll_reviews(root)
        resumed, refreshed = _mandatory_repair_turn(epic, latest, "epic_manager", root=root)
        assert resumed == turn
        assert refreshed["dedup_key"] == request["dedup_key"]
    else:
        assert read_incident_budget(action_id, root=root) is None
    reads_before = len(transport_calls)
    registry_before = (root / ".cascade/reviews.json").read_bytes()
    row = list_open_reviews(root=root)[0]
    assert row.context.feature_id is None
    assert row.details["repair"]["action_id"] == action_id
    board = board_view_from_index(merged_board_readonly(root), root=root)
    epic_row = next(row for rows in board["epics"].values() for row in rows if row["id"] == epic)
    room = work_doc_to_dict(read_doc(epic, root=root), root=root)
    assert epic_row["implementation_review"]["recovery"] == row.details
    assert room["meta"]["implementation_review"]["recovery"] == row.details
    assert (root / ".cascade/reviews.json").read_bytes() == registry_before
    assert len(transport_calls) == reads_before
    if advance == "direct-git":
        result = subprocess.run(["git", "merge", "--no-ff", "--no-edit", target_sha], cwd=checkout)
        assert result.returncode == 1
    elif not mandatory:
        assert publish_review_resolution(
            action_id, epic_id=epic, root=root, authorized_paths=["shared.txt"]
        )["reason"] == "semantic_conflict_requires_decision"
    def repair_owned_checkout():
        (checkout / "shared.txt").write_text("source and target")
        _git(checkout, "add", "shared.txt")
        _git(checkout, "commit", "-m", "semantic resolution")

    if mandatory:
        import asyncio
        from cascade.agent import adapter
        from cascade.agent.types import RoleResult
        from cascade.agent.providers import ProviderStatus
        from cascade.epic.graph import seed_epic_role_models, clear_epic_graph_sessions
        from cascade.watchdog.model_resolve import ResolvedBackend, ResolvedModel
        from cascade.workspace.kickoff import kickoff_graph_queue_event
        from cascade.agent.discovery.types import ProviderCompatibilityEvidence
        from tests.test_approval_selection_gate import _inventory
        from types import SimpleNamespace
        calls = []
        publication = []

        async def scripted_provider(role_turn, **kwargs):
            nonlocal target_sha
            calls.append(role_turn)
            if advance and len(calls) > 1:
                # The team has already committed the fix. Do not create a second fix.
                return RoleResult(text="Repair committed. Waiting for publication.", status="finished")
            assert role_turn.incident_turn.incident_id == action_id
            assert "You own this Epic PR's mandatory check repair" in role_turn.prompt
            if stalled and len(calls) <= 2:
                return RoleResult(text="Waiting on the retired Feature", status="finished")
            if stalled:
                assert role_turn.incident_turn.operation_id != resumed.operation_id
            else:
                assert role_turn.incident_turn == resumed
            assert "Recovery contract" in role_turn.prompt and request["objective"] in role_turn.prompt
            assert source_sha in role_turn.prompt and target_sha in role_turn.prompt
            assert json.dumps(request["mandatory_runs"], sort_keys=True) in role_turn.prompt
            repair_owned_checkout()
            advances = 0

            def move_base():
                nonlocal target_sha, advances
                advances += 1
                if advances > 1:
                    (root / f"peer-{advances}").write_text("more changes")
                    _git(root, "add", f"peer-{advances}")
                (root / "unrelated.txt").write_text("other Epic")
                _git(root, "add", "unrelated.txt")
                _git(root, "commit", "-m", "Integrate unrelated work during CI repair")
                _git(root, "push", "origin", "release")
                target_sha = _git(root, "rev-parse", "HEAD")
            with monkeypatch.context() as race:
                if advance == "ci-target-advance":
                    move_base()
                elif advance:
                    from cascade import team_review_recovery
                    module, name = ((review_rebase, "validate_exact_merge_candidate")
                                    if advance in {"ci-during-validation", "ci-repeated-advances"}
                                    else (team_review_recovery, "_fresh_review_snapshot"))
                    original = getattr(module, name)

                    def advance_after(*args, **kwargs):
                        result = original(*args, **kwargs)
                        if advances < (3 if advance == "ci-repeated-advances" else 1):
                            move_base()
                        return result

                    scope = monkeypatch if advance == "ci-repeated-advances" else race
                    scope.setattr(module, name, advance_after)
                publication.append(publish_review_resolution(action_id, epic_id=epic, root=root))
            return RoleResult(text="corrected original mandatory check", status="finished")

        monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", lambda: _inventory("offered"))
        monkeypatch.setattr("cascade.agent.selection_preflight.probe_provider_compatibility",
                            lambda _: ProviderCompatibilityEvidence(True, True, True))
        monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
        monkeypatch.setattr(adapter, "resolve_credential", lambda _: SimpleNamespace(token="scripted"))
        monkeypatch.setattr(adapter, "_dispatch_role", scripted_provider)
        clear_epic_graph_sessions()
        seed_epic_role_models(
            epic, root=root,
            manager=ResolvedBackend("codex", "document", ResolvedModel("epic_manager", "offered", "document-role"), flex_mode=False),
            architect=ResolvedBackend("codex", "document", ResolvedModel("epic_architect", "offered", "document-role"), flex_mode=False),
        )
        assert kickoff_graph_queue_event(epic, root=root)
        if advance:
            # A clean target advance must converge without a new team assignment.
            assert _git(checkout, "status", "--porcelain") == ""
            reasons = [publication[0].get("reason")]
            for _ in range(3):
                pushed = _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0]
                if pushed != source_sha:
                    break
                reasons.append(reconcile_open_review_health(root)[0].get("reason"))
            pushed = _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0]
            assert pushed != source_sha, reasons
            assert _git(checkout, "show", f"{pushed}:shared.txt") == "source and target"
            assert _git(checkout, "show", f"{pushed}:unrelated.txt") == "other Epic"
            assert _git(checkout, "merge-base", pushed, target_sha) == target_sha
            assert _git(checkout, "merge-base", pushed, source_sha) == source_sha
            assert load_action(action_id, root=root)["recovery_state"] == "completed"
            assert len(calls) == 1
        if stalled:
            assert len(calls) == 2 and not publication
            # The first manager and architect turns ended without delivery.
            # An ordinary poll cannot wake them again immediately.
            assert (outcome := reconcile_open_review_health(root)[0]).get("action_id") == action_id, outcome
            assert len(read_events(epic, 0, root=root)[0]) == 1
            later = datetime.now(timezone.utc) + timedelta(minutes=6)
            with monkeypatch.context() as idle:
                idle.setattr(review_health, "datetime", _budget_clock(later))
                with monkeypatch.context() as waiting:
                    waiting.setattr("cascade.task.operator_decisions.has_current_operator_request", lambda _: True)
                    reconcile_open_review_health(root)
                    assert len(read_events(epic, 0, root=root)[0]) == 1
                for _ in range(2):
                    assert (outcome := reconcile_open_review_health(root)[0]).get("action_id") == action_id, outcome
            events, _ = read_events(epic, 0, root=root)
            assert len(events) == 2
            assert events[-1].payload["owner_reminder"] is True
            assert events[-1].payload["settled_turns"] == 2
            assert events[-1].payload["action_id"] == action_id
            # A human decision can also arrive after the reminder was queued.
            reminder = {"kind": "event", "text": events[-1].type + " " + json.dumps(events[-1].payload)}
            with monkeypatch.context() as waiting:
                waiting.setattr("cascade.task.operator_decisions.has_current_operator_request", lambda _: True)
                with pytest.raises(ProviderBudgetRefusedError, match="repair_reminder_superseded"):
                    _mandatory_repair_turn(epic, reminder, "epic_manager", root=root)
            assert kickoff_graph_queue_event(epic, root=root)
        assert len(calls) == (3 if stalled else 1)
        published = load_action(action_id, root=root) if advance else publication[0]
        # Replaying the exact physical operation cannot spend again.
        with pytest.raises(ProviderBudgetRefusedError, match="operation_identity_replayed"):
            asyncio.run(adapter.run_role(calls[0]))
        assert len(calls) == (3 if stalled else 1)
    else:
        repair_owned_checkout()
        if advance:
            saved = _git(checkout, "rev-parse", "HEAD")

            def move_target():
                nonlocal target_sha
                path = "shared.txt" if advance == "semantic" else "new.txt"
                (root / path).write_text("new target")
                _git(root, "add", path)
                _git(root, "commit", "-m", "Merge another Epic")
                _git(root, "push", "origin", "release")
                target_sha = _git(root, "rev-parse", "HEAD")

            if advance == "during-validation":
                validate = review_rebase.validate_exact_merge_candidate

                def validate_then_advance(*args, **kwargs):
                    result = validate(*args, **kwargs)
                    if not (root / "new.txt").exists():
                        move_target()
                    return result

                with monkeypatch.context() as changing:
                    changing.setattr(review_rebase, "validate_exact_merge_candidate", validate_then_advance)
                    attempt = publish_review_resolution(action_id, epic_id=epic, root=root)
                assert attempt["recovery_state"] == "completed", attempt
            else:
                move_target()
            if advance == "external":
                _git(checkout, "merge", "--no-ff", "--no-edit", target_sha)
                _git(checkout, "push", "origin", source)
                source_sha = _git(checkout, "rev-parse", "HEAD")
                material.update(conflict=False, conclusion="failure")
                reconcile_open_review_health(root)
                stored = review_record_for_feature(epic, root=root)
                assert stored["source_head"] == source_sha
                assert stored["target_head"] == target_sha
                assert not stored.get("publication_action_id")
                return
            if advance == "semantic":
                from cascade.task.action_recovery import acknowledge_team_recovery
                acknowledge_team_recovery(epic, root=root)
            if advance in {"owner", "direct-git", "during-validation"}:
                published = publish_review_resolution(action_id, epic_id=epic, root=root)
            else:
                resumed = reconcile_open_review_health(root)[0]
                assert resumed.get("action_id") == action_id, resumed
                if advance == "semantic":
                    assert resumed["outcome"] == "routed"
                    assert reconcile_open_review_health(root)[0]["action_id"] == action_id
                    inquiries = [e.payload for e in read_events(epic, 0, root=root)[0]
                                 if e.type == "BranchActionRecoveryRequested"]
                    assert [e["action_id"] for e in inquiries] == [action_id, action_id]
                    assert inquiries[-1]["conflicting_paths"] == ["shared.txt"]
                    assert _git(checkout, "rev-parse", "HEAD") == saved
                    assert _git(checkout, "status", "--porcelain") == ""
                    decision = publish_review_resolution(
                        action_id, epic_id=epic, root=root, authorized_paths=["shared.txt"],
                    )
                    assert decision["reason"] == "semantic_conflict_requires_decision", decision
                    repair_owned_checkout()
                    published = publish_review_resolution(action_id, epic_id=epic, root=root)
                else:
                    assert resumed["outcome"] == "published", resumed
                    published = load_action(action_id, root=root)
            assert _git(checkout, "rev-parse", "HEAD^1") == saved
            assert _git(checkout, "rev-parse", "HEAD^2") == target_sha
            assert (checkout / "shared.txt").read_text() == "source and target"
        else:
            published = publish_review_resolution(action_id, epic_id=epic, root=root)
    resolved = _git(checkout, "rev-parse", "HEAD")
    assert published["recovery_state"] == "completed", published
    assert _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0] == resolved
    assert _git(root, "ls-remote", "origin", "refs/heads/release").split()[0] == target_sha
    budget = read_incident_budget(action_id, root=root)
    validations = {"during-validation": 2, "ci-during-validation": 2, "ci-before-push": 2, "ci-repeated-advances": 4}
    assert budget["charged"]["tool_attempts"] == validations.get(advance, 1)
    assert budget["charged"]["paid_turns"] == (3 if stalled else int(mandatory))
    assert publish_review_resolution(action_id, epic_id=epic, root=root)["replayed"]
    assert read_incident_budget(action_id, root=root) == budget

    if mandatory:
        source_sha = resolved
        material["conclusion"] = "success"
        # A stale run ID is not restoration even if stamped on the new head.
        reconcile_open_review_health(root)
        assert load_action(action_id, root=root)["check_restoration"]["restored"] is False
        from cascade.review import feature_review_view, _record_to_mr, _update_record
        for conclusion in ("skipped", "neutral", None, "cancelled", "success"):
            material.update(run=18, conclusion=conclusion,
                            status="in_progress" if conclusion == "success" else "completed")
            reconcile_open_review_health(root)
            assert load_action(action_id, root=root)["check_restoration"]["restored"] is False
            view = feature_review_view(epic, root=root)
            assert view["periodic_check"]["restoration"]["state"] != "restored"
        material.update(run=19, conclusion="success", status="completed")
        result = reconcile_open_review_health(root)[0]
        assert result["outcome"] == "waiting", result
        assert result["check_restoration"]["restored"] is True
        assert result["check_restoration"]["delivery_verified"] is False
        stored = review_record_for_feature(epic, root=root)
        assert stored["required_check_results"]["checks"]["Recovery contract"]["actual_pass"] is True
        assert load_action(action_id, root=root)["check_restoration"] == result["check_restoration"]
        projected = feature_review_view(epic, root=root)
        assert projected["periodic_check"]["restoration"]["state"] == "restored"
        from cascade.war_room.serialize import open_review_to_dict
        reloaded = open_review_to_dict(list_open_reviews(root=root)[0])
        assert reloaded["periodic_check"]["restoration"] == projected["periodic_check"]["restoration"]
        assert projected["periodic_check"]["outcome"] == "passive_wait"
        assert not projected["repair"]["verified"]
        from cascade.watchdog.incident_postcheck import record_mandatory_check_restoration
        proof = normalized(root, _record_to_mr(stored))
        assert record_mandatory_check_restoration(epic, stored, proof, root=root) == result["check_restoration"]
        from copy import deepcopy
        for change in ("other_producer", "missing", "malformed", "changed_policy", "moved"):
            altered = deepcopy(proof)
            checks = altered["required_check_results"]["checks"]
            if change == "other_producer":
                checks["Recovery contract"]["identity"]["producer_id"] += 1
            elif change == "missing":
                checks.clear()
            elif change == "malformed":
                checks["Recovery contract"] = ["success"]
            elif change == "changed_policy":
                altered["required_check_policy"]["project_config_identity"] = "changed"
            else:
                altered["target_revision"] = "c" * 40
            pending = record_mandatory_check_restoration(epic, stored, altered, root=root)
            assert pending["restored"] is False
        # Lose the ledger write after the registry is durable. Replay the same
        # observation under the publication and original generation fences.
        with monkeypatch.context() as interrupted:
            def unavailable(*_args, **_kwargs):
                raise OSError("interrupted receipt")
            interrupted.setattr("cascade.task.action_recovery._write_payload", unavailable)
            with pytest.raises(OSError, match="interrupted receipt"):
                record_mandatory_check_restoration(epic, stored, proof, root=root)
        assert not load_action(action_id, root=root)["check_restoration"]["restored"]
        assert record_mandatory_check_restoration(epic, stored, proof, root=root) == result["check_restoration"]
        # Simulate a registry-only restart with a legacy or malformed row.
        for marker in (None, "true", 1):
            legacy_results = deepcopy(stored["required_check_results"])
            row = legacy_results["checks"]["Recovery contract"]
            if marker is None:
                row.pop("actual_pass")
            else:
                row["actual_pass"] = marker
            _update_record(root, epic, {"required_check_results": legacy_results})
            legacy = review_record_for_feature(epic, root=root)
            assert record_mandatory_check_restoration(epic, stored, proof, root=root) is None
            receipt = record_mandatory_check_restoration(epic, legacy, proof, root=root)
            assert receipt["restored"] is False
        reconcile_open_review_health(root)
        assert load_action(action_id, root=root)["check_restoration"]["restored"] is True
        assert read_incident_budget(action_id, root=root) == budget
        inquiries = [e for e in read_events(epic, 0, root=root)[0] if e.type == "BranchActionRecoveryRequested"]
        if stalled or advance:
            # The later run 18 can produce a separate incident on the new head.
            assert sum(e.payload["action_id"] == action_id for e in inquiries) == (2 if stalled else 1)
        else:
            assert len(inquiries) == 1
        return

    # Forge acceptance is a distinct real commit on the configured target.
    from cascade import review
    from cascade.boss.epic_complete import try_complete_epic_result
    merger = tmp_path / "forge-merge"
    _git(tmp_path, "clone", "-b", "release", str(remote), str(merger))
    _git(merger, "config", "user.name", "Forge")
    _git(merger, "config", "user.email", "forge@example.test")
    _git(merger, "merge", "--no-ff", f"origin/{source}", "-m", "accept original review")
    merge_sha = _git(merger, "rev-parse", "HEAD")
    _git(merger, "push", "origin", "release")
    mr = tracking.MergeRequest(record["url"], "147", "github", source, "release", False)
    merge_conclusion = None

    def merged_snapshot(repo, original, **kwargs):
        def runner(args, runner_root):
            endpoint = args[-1]
            if args[:3] == ["gh", "pr", "view"]:
                payload = {
                    "state": "MERGED", "url": mr.url, "headRefName": source,
                    "baseRefName": "release", "commits": [{"oid": resolved}],
                    "mergeCommit": {"oid": merge_sha}, "mergeable": "MERGEABLE",
                    "mergeStateStatus": "CLEAN", "comments": [], "reviews": [],
                }
            elif endpoint.endswith("/branches/release"):
                payload = {"commit": {"sha": merge_sha}}
            elif endpoint.endswith("/protection/required_status_checks"):
                payload = {"contexts": ["build"]}
            elif "/check-runs" in endpoint:
                sha = merge_sha if merge_sha in endpoint else resolved
                payload = {"check_runs": [
                    {"id": 19 if sha == merge_sha else 18, "name": "build",
                     "head_sha": sha, "conclusion": merge_conclusion if sha == merge_sha else "success",
                     "status": "completed" if merge_conclusion or sha == resolved else "in_progress"}
                ]}
            elif "/status" in endpoint:
                payload = {"statuses": []}
            elif endpoint.endswith("/comments"):
                payload = []
            else:
                raise AssertionError(args)
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        return tracking.merge_request_snapshot(repo, original, runner=runner)

    monkeypatch.setattr(review, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review, "merge_request_snapshot", merged_snapshot)
    observed = review.refresh_epic_review_snapshot(epic, root=root)
    assert observed.accepted_merge_sha == merge_sha
    assert observed.post_merge_ci["state"] != "green"
    # Untracked operator work must not be discarded to make sync look green.
    (root / ".git/info/exclude").write_text("cascade.toml\ndocs/_queue/\n")
    (root / "operator-notes.txt").write_text("preserve")
    assert try_complete_epic_result(epic, root=root).ok
    blocked = review.epic_review_snapshot(epic, root=root)
    assert blocked.verified_closure and not blocked.blocker
    assert _git(root, "rev-parse", "HEAD") == target_sha
    board = board_view_from_index(merged_board_readonly(root), root=root)
    epic_row = next(row for rows in board["epics"].values() for row in rows if row["id"] == epic)
    delivery = epic_row["implementation_review"]["delivery"]
    assert delivery["merge_ci"]["state"] != "green"
    assert delivery["trunk_sync"]["state"] == "failed"
    assert delivery["verified_closure"]["verified"] is True
    assert (root / "operator-notes.txt").read_text() == "preserve"
    (root / "operator-notes.txt").unlink()
    assert try_complete_epic_result(epic, root=root).ok
    assert review.epic_review_snapshot(epic, root=root).verified_closure
    assert _git(root, "rev-parse", "HEAD") == merge_sha
    assert read_incident_budget(action_id, root=root) == budget


@pytest.mark.parametrize(("mandatory", "registry_regression"), [(False, False), (True, False), (True, True)])
def test_gitlab_feature_conflict_admits_one_original_review_generation(tmp_path, monkeypatch, mandatory, registry_regression):
    from datetime import datetime, timezone
    from cascade.board import read_doc, write_doc
    from cascade.feature.repair import feature_repair_actions
    from cascade.watchdog.incident_postcheck import reconcile_open_review_repair
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, save_registry,
    )
    from tests.support import make_repo

    root = make_repo(tmp_path)
    epic, feature = "epic_035", "feat_035_001"
    source, target = f"feat/{feature}", f"epic/{epic}"
    add_doc(root, id=epic, title="Epic", tier="epic", status="active")
    add_doc(root, id=feature, title="Feature", tier="feature", status="completed" if registry_regression else "active", parent=epic)
    doc = read_doc(feature, root=root)
    doc.meta.approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)
    (root / ".gitignore").write_text(".cascade/\n")
    (root / "shared.txt").write_text("base")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    entries = []
    for tier, owner, branch, content in (
        ("epic", epic, target, "target"), ("feature", feature, source, "source"),
    ):
        checkout = integration_worktree_path(tier, owner, trunk=root)
        checkout.parent.mkdir(parents=True, exist_ok=True)
        _git(root, "worktree", "add", "-b", branch, str(checkout), base)
        (checkout / "shared.txt").write_text(content)
        _git(checkout, "commit", "-am", content)
        entries.append(IntegrationWorktree(tier, owner, branch, checkout, base))
    source_sha = _git(entries[1].path, "rev-parse", "HEAD")
    target_sha = _git(entries[0].path, "rev-parse", "HEAD")
    remote = tmp_path / "origin.git"
    _git(tmp_path, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", source, target)
    save_registry(root, entries)
    url = "https://gitlab.example/group/project/-/merge_requests/4"
    (root / ".cascade" / "reviews.json").write_text(json.dumps({feature: {
        "url": url, "number": "4", "forge": "gitlab", "source_branch": source,
        "target_branch": target, "source_head": source_sha, "target_head": target_sha,
    }}))
    conflict = False
    pipeline_status = "success"
    pipeline_id = 10
    approval_wait = False
    if mandatory:
        (root / "cascade.toml").write_text(
            '[validation]\nreview_command = ["python3", "-c", "assert True"]\n'
            'review_timeout_seconds = 10\n'
        )

    def runner(args, repo):
        endpoint = args[-1]
        if args[:3] == ["glab", "mr", "view"]:
            payload = {
                "state": "opened", "web_url": url, "source_branch": source,
                "target_branch": target, "sha": source_sha, "notes": [],
                "merge_status": "cannot_be_merged" if conflict else "can_be_merged",
                "detailed_merge_status": "conflict" if conflict else "mergeable",
            }
        elif "/repository/branches/" in endpoint:
            payload = {"commit": {"sha": target_sha}}
        elif endpoint == "projects/group%2Fproject":
            payload = {"only_allow_merge_if_pipeline_succeeds": mandatory}
        elif endpoint.split("?")[0].endswith("/pipelines"):
            payload = [{"id": pipeline_id, "sha": source_sha, "status": pipeline_status}] if mandatory else []
        elif "/jobs" in endpoint:
            payload = []
        elif endpoint.endswith("/approval_state"):
            payload = {"rules": [{"approved": False}] if approval_wait else []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "gitlab")
    monkeypatch.setattr(review_health, "merge_request_snapshot",
                        lambda repo, mr: tracking.merge_request_snapshot(repo, mr, runner=runner))
    # Keep provider execution outside the fixture; admission and queue storage
    # are real, including the durable authorization event.
    wakeups = []
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_graph_queue_event",
                        lambda owner, **kw: wakeups.append(owner) or True)
    assert reconcile_open_review_health(root)[0]["outcome"] == "healthy"
    assert not feature_repair_actions(feature, root=root)
    assert not wakeups
    conflict = not mandatory
    pipeline_status = "failed"
    if registry_regression:
        from cascade.review import review_record_for_feature
        original = review_record_for_feature(feature, root=root)
        approved_at = read_doc(feature, root=entries[1].path).meta.approved_at
        # The real strict registry reader must yield a typed wait and leave
        # malformed evidence intact, even with a current mandatory red.
        registry = root / ".cascade/worktrees.json"
        before = registry.read_bytes()
        malformed = b"{invalid canonical registry"
        registry.write_bytes(malformed)
        try:
            unavailable = reconcile_open_review_health(root)[0]
            assert unavailable["outcome"] == "waiting"
            assert unavailable["reason"] == "review_checkout_registry_unavailable"
            assert registry.read_bytes() == malformed
            assert not feature_repair_actions(feature, root=root)
            assert not wakeups
            current = review_record_for_feature(feature, root=root)
            for field in ("url", "source_head", "target_head", "current_generation"):
                assert current.get(field) == original.get(field)
            assert read_doc(feature, root=entries[1].path).meta.approved_at == approved_at
            assert not read_events(feature, 0, root=root)[0]
        finally:
            registry.write_bytes(before)
        return
    if mandatory:
        import cascade.feature.repair as repair_module
        with monkeypatch.context() as live:
            live.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda _: True)
            assert reconcile_open_review_health(root)[0]["outcome"] == "waiting"
        assert not feature_repair_actions(feature, root=root)
        with monkeypatch.context() as crash:
            def interrupted(*args, **kwargs):
                raise OSError("simulated interruption before queue append")
            crash.setattr(repair_module, "append_event", interrupted)
            assert reconcile_open_review_health(root)[0]["outcome"] == "waiting"
        prepared = feature_repair_actions(feature, root=root)
        assert len(prepared) == 1 and prepared[0]["phase"] == "prepared"
        assert prepared[0]["incident_budget_id"]
    first = reconcile_open_review_health(root)[0]
    assert first["outcome"] == "routed", repr(first)
    admitted, = feature_repair_actions(feature, root=root)
    approved_before_replay = read_doc(feature, root=entries[1].path).meta.approved_at
    if mandatory:
        from cascade.task.incident_budget import read_incident_budget
        assert first["action_id"] == prepared[0]["action_id"]
        budget_before_replay = read_incident_budget(admitted["incident_budget_id"], root=root)
    # The owner has been scheduled but no provider has been invoked. Reload
    # the observer, then rejoin the persisted generation from two callers.
    import importlib
    from concurrent.futures import ThreadPoolExecutor
    importlib.reload(review_health)
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "gitlab")
    monkeypatch.setattr(review_health, "merge_request_snapshot",
                        lambda repo, mr: tracking.merge_request_snapshot(repo, mr, runner=runner))
    with ThreadPoolExecutor(max_workers=2) as pool:
        repeated = list(pool.map(lambda _: review_health.reconcile_open_review_health(root)[0], range(2)))
    for row in repeated:
        if "action_id" in row:
            assert row["action_id"] == first["action_id"]
        else:
            # Concurrent observation fencing may refuse one stale writer.
            assert row["reason"] == "review_evidence_persistence_failed", row
    second = review_health.reconcile_open_review_health(root)[0]
    assert second["action_id"] == first["action_id"]
    assert second["repair_generation"] == first["repair_generation"]
    assert wakeups == [feature]
    actions = feature_repair_actions(feature, root=root)
    assert len(actions) == 1
    for field in ("request_id", "request_digest", "generation", "approval_reference",
                  "scope_reference", "source_head", "target_head", "incident_budget_id"):
        assert actions[0].get(field) == admitted.get(field)
    assert read_doc(feature, root=entries[1].path).meta.approved_at == approved_before_replay
    if mandatory:
        assert read_incident_budget(actions[0]["incident_budget_id"], root=root) == budget_before_replay
        assert actions[0]["request_evidence"]["check_request"]["mandatory_runs"]["pipeline"]["generation"] == 10
        assert read_incident_budget(actions[0]["incident_budget_id"], root=root)["status"] == "active"
        from cascade.agent.graph_turn import _mandatory_repair_turn
        event = next(e for e in read_events(feature, 0, root=root)[0] if e.type == "FeatureRepairAuthorized")
        turn, _ = _mandatory_repair_turn(feature, {"kind": "event", "text": event.type + " " + json.dumps(event.payload)}, "feature_lead", root=root)
        assert turn.incident_id == actions[0]["incident_budget_id"]
    assert actions[0]["review_url"] == url
    assert actions[0]["source_head"] == source_sha
    assert actions[0]["target_head"] == target_sha
    events, _ = read_events(feature, 0, root=root)
    assert len([event for event in events if event.type == "FeatureRepairAuthorized"]) == 1
    pending = reconcile_open_review_repair(feature, root=root)
    assert pending["verified"] is False
    assert pending["next_prerequisite"]
    from cascade.review import list_open_reviews
    from cascade.war_room.serialize import board_view_from_index, work_doc_to_dict
    from cascade.workspace.integration_worktree import merged_board_readonly
    registry_before = (root / ".cascade/reviews.json").read_bytes()
    row = list_open_reviews(root=root)[0]
    assert row.context.feature_id == feature and row.context.epic_id == epic
    assert row.details["repair"]["action_id"] == first["action_id"]
    board = board_view_from_index(merged_board_readonly(root), root=root)
    feature_row = next(row for rows in board["features"].values() for row in rows if row["id"] == feature)
    assert feature_row["review"] == row.details
    room = work_doc_to_dict(read_doc(feature, root=entries[1].path), root=root)
    assert room["meta"]["review"] == row.details
    assert (root / ".cascade/reviews.json").read_bytes() == registry_before
    assert wakeups == [feature]
    assert _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0] == source_sha
    assert _git(root, "ls-remote", "origin", f"refs/heads/{target}").split()[0] == target_sha

    if mandatory:
        # Exercise the independent Feature restoration consumer with the real
        # scoped exact-candidate validation receipt and publication generation.
        # Child delivery is an existing gate tested separately by the full
        # Feature journey; synthesize its validated receipt at this boundary.
        from cascade import review
        from cascade.feature.repair import reserve_repair_child, mark_feature_repair_delivery_pending
        prior = review.review_record_for_feature(feature, root=root)
        checkout = entries[1].path
        _git(checkout, "merge", "-s", "ours", target, "-m", "integrate target")
        _git(checkout, "commit", "--allow-empty", "-m", "correct mandatory pipeline")
        corrected = _git(checkout, "rev-parse", "HEAD")
        action_id = first["action_id"]
        reserve_repair_child(action_id, task_id="task_035_001_001", spec_digest="test-spec",
                             request_digest="test-request", root=root)
        mark_feature_repair_delivery_pending("task_035_001_001", {"deliverable_sha": corrected}, root=root)
        action = feature_repair_actions(feature, root=root)[0]
        proof = review._scoped_repair_candidate_proof(feature, action, checkout, corrected, target_sha, root=root)
        _git(checkout, "push", "origin", source)
        review._store_review_generation(root, feature, {
            **prior, "source_head": corrected, "exact_candidate_proof": proof,
            "candidate_proof_required": True,
        }, generation=action["generation"], action_id=action_id, expected_record=prior)
        source_sha = corrected
        pipeline_status = "success"
        approval_wait = True
        stale = reconcile_open_review_health(root)[0]
        assert not stale["check_restoration"]["restored"]
        pipeline_id = 11
        fresh = reconcile_open_review_health(root)[0]
        assert fresh["outcome"] == "waiting"
        assert fresh["check_restoration"]["restored"]
        assert not fresh["check_restoration"]["delivery_verified"]
        assert feature_repair_actions(feature, root=root)[0]["phase"] != "verified"
        projected = review.feature_review_view(feature, root=root)
        assert projected["periodic_check"]["restoration"]["state"] == "restored"
        assert projected["periodic_check"]["outcome"] == "passive_wait"
        assert not projected["repair"]["verified"]


def test_merged_poll_cannot_overwrite_newer_stack_observation(tmp_path):
    import cascade.review as review

    root, _ = _execution_ready_turn(tmp_path)
    fid = "feat_035_001"
    polled = review.review_record_for_feature(fid, root=root)
    newer = review._update_record(root, fid, {
        "review_evidence_revision": int(polled.get("review_evidence_revision") or 0) + 1,
        "acceptance_wait": "refresh_stack_heads",
    })
    assert not review.record_feature_review_evidence(
        fid, {"state": "merged"}, root=root, expected_review=polled,
    )
    assert review.review_record_for_feature(fid, root=root) == newer


def test_operator_push_wakes_epic_review_without_replaying_unrelated_repairs(tmp_path, monkeypatch):
    from cascade import automation
    from cascade.workspace.integration_worktree import IntegrationWorktree, integration_worktree_path, save_registry
    from tests.support import make_repo

    root = make_repo(tmp_path)
    epic = "epic_035"
    source = f"epic/{epic}"
    add_doc(root, id=epic, title="Published Epic", tier="epic", status="completed")
    _git(root, "add", "docs")
    _git(root, "commit", "--allow-empty", "-m", "plan")
    old = _git(root, "rev-parse", "HEAD")
    checkout = integration_worktree_path("epic", epic, trunk=root)
    _git(root, "worktree", "add", "-b", source, str(checkout))
    save_registry(root, [IntegrationWorktree("epic", epic, source, checkout, old)])
    record = {
        "kind": "epic_close", "stage": "implementation_review_pending", "forge_state": "open",
        "forge": "github", "url": "https://github.com/example/repo/pull/395", "number": "395",
        "current_generation": 1, "source_branch": source, "target_branch": "main",
        "source_head": old, "target_head": old, "review_health": {"state": "green"},
    }
    (root / ".cascade/reviews.json").write_text(json.dumps({epic: record}))
    from types import SimpleNamespace
    cfg = SimpleNamespace(remote="origin", poll_seconds=15)
    schedule = automation._ReviewSchedule()
    heads = {source: old, "main": old}
    monkeypatch.setattr(automation, "_branch_heads", lambda *_: dict(heads))
    automation._due_reviews(root, cfg, 0, schedule)
    assert automation._due_reviews(root, cfg, 14, schedule) == set()
    _git(checkout, "commit", "--allow-empty", "-m", "targeted fix")
    new = heads[source] = _git(checkout, "rev-parse", "HEAD")
    assert automation._due_reviews(root, cfg, 15, schedule) is None  # all live reviews due
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr("cascade.task.action_recovery.recovery_actions", lambda **_: [
        {"action_kind": "review_rebase", "action_id": "other",
         "recovery": {"owning_team": {"kind": "epic_team", "work_id": "epic_099"}}},
    ])
    monkeypatch.setattr("cascade.team_review_recovery.reconcile_review_publication",
                        lambda *a, **kw: pytest.fail("retried a different Epic's repair"))
    snapshot = dict(state="open", source_revision=new, target_revision=old,
                    source_branch=source, target_branch="main", url=record["url"],
                    review_health={"state": "pending", "reason": "checks_running"})
    monkeypatch.setattr(review_health, "merge_request_snapshot", lambda *_: snapshot)
    reconcile_open_review_health(root, owner_id=epic)
    observed = review_record_for_feature(epic, root=root)
    assert observed["source_head"] == new
    assert observed["generations"]["1"]["source_head"] == old
    assert observed["review_health"]["state"] == "pending"
    snapshot["source_revision"] = old
    reconcile_open_review_health(root, owner_id=epic)
    assert review_record_for_feature(epic, root=root)["source_head"] == new
