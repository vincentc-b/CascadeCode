"""Generation-fenced Feature repair admission and watchdog replay."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pytest

import cascade.feature.repair as repair
import cascade.review as review
from cascade.board.store import read_doc, write_doc
from cascade.comments.store import comment, resolve_comment
from cascade.feature.repair import (
    FeatureRepairError,
    admit_feature_repair,
    admit_open_review_repair,
    repair_event_authorizes,
)
from cascade.team_supervision import dispose_unexecuted_feature_review_repair
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.loop import _authorized
from cascade.watchdog.types import Event
from tests.support import add_doc, commit_board, make_repo


def _completed_feature(root: Path) -> None:
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    feature = read_doc("feat_001", root=root)
    feature.meta.approved_at = datetime.now(timezone.utc)
    write_doc(feature, root=root)
    commit_board(root)


def _open_review_request(root: Path, request_id: str = "review-fix:comment-7", *, record_target="epic/epic_001", **changes):
    head = repair.head_sha(root)
    assert head is not None
    review._update_record(
        root,
        "feat_001",
        {
            "url": "https://example.test/pulls/7",
            "forge": "github",
            "source_branch": "feat/feat_001",
            "target_branch": record_target,
            "source_head": head,
            "target_head": head,
            "current_generation": 3,
            "closed": False,
            "state": "open",
        },
        create=True,
    )
    kwargs = {
        "reason": "Address the scoped review finding",
        "evidence": {"comment_id": "comment-7", "finding": "edge case"},
        "requesting_parent_id": "epic_001",
        "approval_reference": "feature-approval:1",
        "scope_reference": "review-comment:comment-7",
        "review_url": "https://example.test/pulls/7",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "observed_source_head": head,
        "observed_target_head": head,
        "observed_review_generation": 3,
    }
    kwargs.update(changes)
    return admit_open_review_repair("feat_001", request_id, root=root, **kwargs)


def test_admission_persists_exact_generation_before_active_introduction(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)

    result = admit_feature_repair(
        "feat_001",
        "delivery:task_001",
        approval_reference="approval-1",
        scope_reference="scope-1",
        root=root,
    )

    assert result["ok"] is True
    assert result["generation"] == 1
    assert result["phase"] == "parent_enabled"
    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "active"
    assert "cascade-feature-repair:" in feature.body
    assert _authorized(root, feature.meta)
    events, _ = read_events("feat_001", 0, root=root)
    assert [event.type for event in events] == ["FeatureRepairAuthorized"]

    ledger = json.loads((root / ".cascade/executions.json").read_text())
    action = ledger["actions"][result["action_id"]]
    assert action["authority_event_id"] == events[0].payload["event_id"]
    assert action["introduction_commit"]
    assert action["introduction_blob"] == action["intended_document_digest"]


def test_replay_is_idempotent_and_changed_approval_is_refused(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    first = admit_feature_repair(
        "feat_001", "delivery:task_001", approval_reference="approval-1", root=root
    )
    replay = admit_feature_repair(
        "feat_001", "delivery:task_001", approval_reference="approval-1", root=root
    )
    assert replay["action_id"] == first["action_id"]
    assert replay["replayed"] is True
    events, _ = read_events("feat_001", 0, root=root)
    assert len(events) == 1

    with pytest.raises(FeatureRepairError, match="approval_reference changed"):
        admit_feature_repair(
            "feat_001", "delivery:task_001", approval_reference="approval-2", root=root
        )


def test_restart_after_authority_append_reuses_one_event_and_action(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    real_write = repair._write_payload
    calls = 0

    def interrupt_after_event(repo: Path, payload: dict) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("injected authority checkpoint interruption")
        real_write(repo, payload)

    monkeypatch.setattr(repair, "_write_payload", interrupt_after_event)
    with pytest.raises(OSError, match="checkpoint interruption"):
        admit_feature_repair("feat_001", "delivery:task_001", root=root)

    monkeypatch.setattr(repair, "_write_payload", real_write)
    resumed = admit_feature_repair("feat_001", "delivery:task_001", root=root)
    replay = admit_feature_repair("feat_001", "delivery:task_001", root=root)

    assert replay["action_id"] == resumed["action_id"]
    assert replay["generation"] == resumed["generation"] == 1
    events, _ = read_events("feat_001", 0, root=root)
    authority = [event for event in events if event.type == "FeatureRepairAuthorized"]
    assert len(authority) == 1
    assert authority[0].payload["action_id"] == resumed["action_id"]


def test_watchdog_rejects_event_whose_generation_does_not_match_action(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    result = admit_feature_repair("feat_001", "delivery:task_001", root=root)
    feature = read_doc("feat_001", root=root)
    action = json.loads((root / ".cascade/executions.json").read_text())["actions"][
        result["action_id"]
    ]
    (root / "docs/_queue/feat_001.jsonl").unlink()
    append_event(
        "feat_001",
        Event(
            type="FeatureRepairAuthorized",
            ts=datetime.now(timezone.utc),
            payload={
                "id": "feat_001",
                "feature_id": "feat_001",
                "epic_id": "epic_001",
                "action_id": result["action_id"],
                "generation": 2,
                "event_id": action["authority_event_id"],
                "owner_fingerprint": action["owner_fingerprint"],
                "source_ref": action["source_ref"],
                "target_ref": action["target_ref"],
                "intended_active_path": action["intended_active_path"],
                "document_digest": action["intended_document_digest"],
            },
            dest="feat_001",
        ),
        root=root,
    )
    assert not _authorized(root, feature.meta)


def test_watchdog_binds_introduction_but_allows_later_marked_feature_edit(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    admit_feature_repair("feat_001", "delivery:task_001", root=root)
    feature = read_doc("feat_001", root=root)
    feature.body += "\nA later scoped planning note.\n"
    write_doc(feature, root=root)
    assert _authorized(root, read_doc("feat_001", root=root).meta)

    feature = read_doc("feat_001", root=root)
    feature.body = "\n".join(
        line
        for line in feature.body.splitlines()
        if "cascade-feature-repair:" not in line
    )
    write_doc(feature, root=root)
    assert not _authorized(root, read_doc("feat_001", root=root).meta)


def test_watchdog_rejects_stale_event_after_newer_generation_is_current(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    first = admit_feature_repair("feat_001", "delivery:task_001", root=root)
    feature = read_doc("feat_001", root=root)
    payload = json.loads((root / ".cascade/executions.json").read_text())
    newer = dict(payload["actions"][first["action_id"]])
    newer.update(
        action_id="feature_repair:feat_001:newer",
        request_id="delivery:task_002",
        generation=2,
    )
    payload["actions"][newer["action_id"]] = newer
    (root / ".cascade/executions.json").write_text(json.dumps(payload))

    assert not _authorized(root, feature.meta)


@pytest.mark.parametrize(
    ("field", "changed"),
    [
        ("generation", 99),
        ("owner_fingerprint", "changed-owner"),
        ("source_head", "changed-source-head"),
        ("target_head", "changed-target-head"),
        ("review_url", "https://example.test/pulls/changed"),
    ],
)
def test_watchdog_rejects_changed_exact_event_binding(
    tmp_path: Path, field: str, changed: object
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    _open_review_request(root)
    feature = read_doc("feat_001", root=root)
    events, _ = read_events("feat_001", 0, root=root)
    event = events[0]
    assert repair_event_authorizes(feature.meta, event, root=root)

    stale = Event(
        type=event.type,
        ts=event.ts,
        payload={**event.payload, field: changed},
        dest=event.dest,
    )
    assert not repair_event_authorizes(feature.meta, stale, root=root)


def test_admission_refuses_missing_approval_without_moving_feature(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    commit_board(root)
    with pytest.raises(FeatureRepairError, match="approval is missing"):
        admit_feature_repair("feat_001", "delivery:task_001", root=root)
    assert read_doc("feat_001", root=root).meta.status == "completed"


def test_open_review_request_persists_original_route_and_content_before_authority(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)

    result = _open_review_request(root, approval_reference="local:operator:feat_001")

    assert result["admitted"] is True
    assert result["verification_pending"] is True
    assert result["phase"] == "parent_enabled"
    ledger = json.loads((root / ".cascade/executions.json").read_text())
    action = ledger["actions"][result["action_id"]]
    assert action["approval_reference"] == "local:operator:feat_001"
    assert action["repair_route"] == "open_review"
    assert action["task_id"] is None
    assert action["accountable_feature_id"] == "feat_001"
    assert action["request_digest"]
    assert action["request_authority"] == {"kind": "parent", "id": "epic_001"}
    assert action["review_url"] == "https://example.test/pulls/7"
    assert action["review_generation"] == 3
    assert action["source_ref"] == "feat/feat_001"
    assert action["target_ref"] == "epic/epic_001"
    feature = read_doc("feat_001", root=root)
    assert _authorized(root, feature.meta)
    events, _ = read_events("feat_001", 0, root=root)
    assert events[0].payload["request_digest"] == action["request_digest"]
    assert events[0].payload["review_generation"] == 3


def test_open_review_same_id_changed_content_is_typed_refusal(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    admitted = _open_review_request(root)

    refused = _open_review_request(root, reason="A different repair request")

    assert refused["action_id"] == admitted["action_id"]
    assert refused["refused"] is True
    assert refused["blocker"] == "request_content_changed"
    assert refused["next_prerequisite"] == "submit_a_new_request_id"


def test_open_review_stale_observation_waits_without_queue_authority(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)

    waiting = _open_review_request(root, observed_source_head="stale-source")

    assert waiting["waiting"] is True
    assert waiting["admitted"] is False
    assert waiting["blocker"] == "stale_review_evidence"
    events, _ = read_events("feat_001", 0, root=root)
    assert events == []
    assert read_doc("feat_001", root=root).meta.status == "completed"


def test_unexecuted_disposition_is_terminal_idempotent_and_grants_no_authority(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    waiting = _open_review_request(root, observed_source_head="stale-source")
    ledger_path = root / ".cascade/executions.json"
    action = json.loads(ledger_path.read_text())["actions"][waiting["action_id"]]

    def dispose() -> dict:
        return dispose_unexecuted_feature_review_repair(
            "feat_001",
            waiting["action_id"],
            waiting["generation"],
            expected_action=action,
            evidence_references={
                "accepted_work": "feat_001",
                "original_review": "https://example.test/pulls/7",
            },
            requesting_parent_id="epic_001",
            root=root,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: dispose(), range(2)))
    assert all(result["ok"] for result in results)
    assert {result["phase"] for result in results} == {"superseded_unexecuted"}
    assert any(result["replayed"] for result in results)
    stored = json.loads(ledger_path.read_text())["actions"][waiting["action_id"]]
    assert stored["request_digest"] == action["request_digest"]
    assert stored["source_head"] == action["source_head"]
    assert stored["target_head"] == action["target_head"]
    assert stored["unexecuted_disposition"]["admitted"] is False
    assert stored["unexecuted_disposition"]["executed"] is False
    assert stored["unexecuted_disposition"]["verified"] is False
    assert not stored.get("authority_event_id")
    review._update_record(root, "feat_001", {"closed": True, "observed_review_state": "merged"})
    view = review.feature_review_view("feat_001", root=root)
    assert view["state"] == "merged"
    assert view["delivery"] == review.feature_delivery_view("feat_001", root=root)
    assert view["repair"]["phase"] == "superseded_unexecuted"
    assert view["repair"]["admitted"] is False
    assert view["repair"]["next_prerequisite"] is None
    events, _ = read_events("feat_001", 0, root=root)
    assert events == []
    assert read_doc("feat_001", root=root).meta.status == "completed"


@pytest.mark.parametrize("merged", [False, True])
def test_unexecuted_disposition_accepts_verified_native_epic_retarget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, merged: bool,
) -> None:
    import subprocess
    import cascade.tracking as tracking

    root = make_repo(tmp_path)
    _completed_feature(root)
    source = repair.head_sha(root)
    waiting = _open_review_request(
        root, record_target="feat/feat_000", target_ref="feat/feat_000",
        observed_source_head="stale-source",
    )
    assert waiting["waiting"] and not waiting["admitted"]
    ledger = root / ".cascade/executions.json"
    action = json.loads(ledger.read_text())["actions"][waiting["action_id"]]
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=root, text=True).strip()
    first_parent = subprocess.check_output(
        ["git", "commit-tree", tree, "-p", source, "-m", "Target"], cwd=root, text=True,
    ).strip()
    merge = subprocess.check_output(
        ["git", "commit-tree", tree, "-p", first_parent, "-p", source, "-m", "Merge"],
        cwd=root, text=True,
    ).strip()
    subprocess.run(["git", "branch", "epic/epic_001", merge], cwd=root, check=True)
    review._update_record(root, "feat_001", {"target_branch": "epic/epic_001"})

    def checks(head):
        return {
            "required_check_policy": {"available": True, "source_head": head,
                "target_head": merge, "required": [], "confirmed_empty": True},
            "required_check_results": {"available": True, "source_head": head,
                "target_head": merge, "statuses": {}, "checks": {}},
        }

    snapshot = {
        "state": "merged" if merged else "open", "url": action["review_url"],
        "source_branch": "feat/feat_001", "target_branch": "epic/epic_001",
        "source_revision": source, "merge_sha": merge, "target_revision": merge,
        **checks(source),
        "post_merge_ci": {"state": "green", "merge_sha": merge,
                          "observed_target_sha": merge, **checks(merge)},
    }
    monkeypatch.setattr(tracking, "merge_request_snapshot", lambda *_a, **_k: snapshot)
    if merged:
        row = review.review_record_for_feature("feat_001", root=root)
        repair.retire_obsolete_review_request("feat_001", row, snapshot, root=root)
        repair.retire_obsolete_review_request("feat_001", row, snapshot, root=root)
        result = repair.latest_feature_repair_records(["feat_001"], root=root)["feat_001"]
    else:
        result = dispose_unexecuted_feature_review_repair(
            "feat_001", waiting["action_id"], waiting["generation"],
            expected_action=action,
            evidence_references={"original_review": action["review_url"]},
            requesting_parent_id="epic_001", root=root,
        )
    stored = json.loads(ledger.read_text())["actions"][waiting["action_id"]]
    if merged:
        assert result["phase"] == "superseded_unexecuted"
        assert stored["target_ref"] == "feat/feat_000"
        assert not stored.get("authority_event_id")
    else:
        assert result["blocker"] == "original_review_changed"
        assert stored == action


def test_unexecuted_disposition_accepts_bound_epic_tool_scope(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    waiting = _open_review_request(root, observed_source_head="stale-source")
    action = json.loads((root / ".cascade/executions.json").read_text())["actions"][
        waiting["action_id"]
    ]

    result = dispose_unexecuted_feature_review_repair(
        "feat_001",
        waiting["action_id"],
        waiting["generation"],
        expected_action=action,
        evidence_references={"original_review": "https://example.test/pulls/7"},
        epic_id="epic_001",
        root=root,
    )

    assert result["phase"] == "superseded_unexecuted"
    assert result["selected_operation"] == "feature_repair.supersede_unexecuted"


@pytest.mark.parametrize("attempt", ["malformed", {}, {"outcome": {"status": "unknown"}}])
def test_unexecuted_disposition_refuses_unknown_attempt(tmp_path: Path, attempt) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    waiting = _open_review_request(root, observed_source_head="stale-source")
    ledger_path = root / ".cascade/executions.json"
    ledger = json.loads(ledger_path.read_text())
    action = ledger["actions"][waiting["action_id"]]
    action["attempts"] = [attempt]
    ledger_path.write_text(json.dumps(ledger))

    refused = dispose_unexecuted_feature_review_repair(
        "feat_001",
        waiting["action_id"],
        waiting["generation"],
        expected_action=action,
        evidence_references={"original_review": "https://example.test/pulls/7"},
        requesting_parent_id="epic_001",
        root=root,
    )

    assert refused["blocker"] == "repair_execution_evidence_unknown"
    assert json.loads(ledger_path.read_text()) == ledger


def test_unexecuted_disposition_refuses_authority_evidence_without_mutation(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    waiting = _open_review_request(root, observed_source_head="stale-source")
    ledger_path = root / ".cascade/executions.json"
    action = json.loads(ledger_path.read_text())["actions"][waiting["action_id"]]
    append_event(
        "feat_001",
        Event(
            type="FeatureRepairAuthorized",
            ts=datetime.now(timezone.utc),
            payload={
                "feature_id": "feat_001",
                "action_id": waiting["action_id"],
                "generation": waiting["generation"],
            },
            dest="feat_001",
        ),
        root=root,
    )

    refused = dispose_unexecuted_feature_review_repair(
        "feat_001",
        waiting["action_id"],
        waiting["generation"],
        expected_action=action,
        evidence_references={"original_review": "https://example.test/pulls/7"},
        requesting_parent_id="epic_001",
        root=root,
    )

    assert refused["refused"] is True
    assert refused["blocker"] == "repair_authority_event_present"
    stored = json.loads(ledger_path.read_text())["actions"][waiting["action_id"]]
    assert stored == action


def test_retargeted_conflict_replaces_waiting_observation_and_pins_local_heads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import cascade.review_health as health
    import cascade.workspace.kickoff as kickoff

    root = make_repo(tmp_path)
    _completed_feature(root)
    remote_head = repair.head_sha(root)
    waiting = _open_review_request(root, observed_target_head="stale-target")
    assert waiting["waiting"] and not waiting["admitted"]
    old_id = waiting["action_id"]
    review._update_record(root, "feat_001", {
        "target_branch": "feat/feat_000", "target_head": "0" * 40,
    })
    # A local owner commit must be preserved, but is not a new remote review SHA.
    subprocess.run(["git", "commit", "--allow-empty", "-m", "local owner evidence"], cwd=root, check=True)
    local_head = repair.head_sha(root)
    monkeypatch.setattr(health, "detect_forge", lambda *_: "github")
    monkeypatch.setattr(health, "merge_request_snapshot", lambda *_: {
        "state": "open", "mergeability": "conflicting",
        "source_branch": "feat/feat_001", "target_branch": "epic/epic_001",
        "source_revision": remote_head, "target_revision": remote_head,
        "review_health": {"state": "conflict_or_moving_target", "reason": "merge_conflict"},
    })
    monkeypatch.setattr(kickoff, "kickoff_graph_queue_event", lambda *_a, **_kw: True)
    result = health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert result["outcome"] == "routed", result
    assert result["repair_generation"] == 2
    ledger = json.loads((root / ".cascade/executions.json").read_text())["actions"]
    action = ledger[result["action_id"]]
    assert action["source_head"] == action["target_head"] == remote_head
    assert action["local_source_head"] == action["local_target_head"] == local_head
    assert ledger[old_id]["phase"] == "waiting"
    assert action["phase"] == "parent_enabled"
    assert review.review_record_for_feature("feat_001", root=root)["target_head"] == remote_head
    health.reconcile_open_review_health(root, owner_id="feat_001")
    events, _ = read_events("feat_001", 0, root=root)
    assert not [event for event in events if event.type == "FeatureRepairAuthorized"]
    assert action["classification"]["reason"] == "equivalent_trees"
    assert read_doc("feat_001", root=root).meta.status == "completed"


def test_open_target_refresh_refuses_concurrent_generation_and_unrelated_target(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    head = repair.head_sha(root)
    _open_review_request(root, observed_target_head="stale")
    original = review.review_record_for_feature("feat_001", root=root)
    snapshot = {
        "state": "open", "source_branch": "feat/feat_001", "source_revision": head,
        "target_branch": "epic/unrelated", "target_revision": "a" * 40,
    }
    assert not review.record_feature_review_evidence(
        "feat_001", snapshot, root=root, expected_review=original, intended_target="epic/epic_001"
    )
    assert review.review_record_for_feature("feat_001", root=root)["target_head"] == head
    review._update_record(root, "feat_001", {"current_generation": 4})
    snapshot["target_branch"] = "epic/epic_001"
    assert not review.record_feature_review_evidence(
        "feat_001", snapshot, root=root, expected_review=original, intended_target="epic/epic_001"
    )
    assert review.review_record_for_feature("feat_001", root=root)["target_head"] == head


def test_scoped_publication_proof_is_bounded_and_replayed(tmp_path: Path) -> None:
    import subprocess
    from cascade.task.incident_budget import read_incident_budget

    root = make_repo(tmp_path)
    _completed_feature(root)
    from cascade.board.store import move_doc

    move_doc("feat_001", "active", root=root)
    target = repair.head_sha(root)
    move_doc("feat_001", "completed", root=root)
    admitted = _open_review_request(root)
    current = repair.current_feature_repair_record("feat_001", root=root)
    assert current is not None
    (root / "test_product.py").write_text("def test_product():\n    assert True\n")
    subprocess.run(["git", "add", "test_product.py"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "repair test"], cwd=root, check=True)
    source = repair.head_sha(root)
    current.update(target_head=target, reserved_task_id="task_001", final_validation={"deliverable_sha": source})
    proof = review._scoped_repair_candidate_proof("feat_001", current, root, source, target, root=root)
    assert proof["identity"]["candidate"]["source_sha"] == source
    assert proof["identity"]["candidate"]["target_sha"] == target
    assert proof["identity"]["review"]["action_id"] == admitted["action_id"]
    assert review._scoped_repair_candidate_proof("feat_001", current, root, source, target, root=root) == proof
    assert len(read_incident_budget(proof["incident_id"], root=root)["operations"]) == 1


def test_review_poll_routes_scoped_repair_without_generic_push(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    admitted = _open_review_request(root)
    assert admitted["admitted"]
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: {"state": "open", "comments": []})
    calls = []
    monkeypatch.setattr(review, "ensure_feature_review", lambda feature_id, **_: calls.append(feature_id))
    monkeypatch.setattr(review, "push_branch", lambda *_a, **_kw: pytest.fail("generic repair push"))
    review.poll_feature_reviews(root)
    assert calls == []
    ledger = root / ".cascade/executions.json"
    payload = json.loads(ledger.read_text())
    payload["actions"][admitted["action_id"]].update(
        reserved_task_id="task_001", final_validation={"deliverable_sha": repair.head_sha(root)}
    )
    ledger.write_text(json.dumps(payload))
    review.poll_feature_reviews(root)
    assert calls == []
    # Generation binding and a queued pair still cannot authorize publication.
    original = review.review_record_for_feature("feat_001", root=root)
    generation = original["current_generation"] + 1
    payload["actions"][admitted["action_id"]]["generation"] = generation
    ledger.write_text(json.dumps(payload))
    review._store_review_generation(
        root, "feat_001", review._generation_projection(original),
        generation=generation, action_id=admitted["action_id"],
    )
    review.poll_feature_reviews(root)
    assert calls == []


def test_merged_callback_cannot_close_under_old_generation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    _open_review_request(root)
    record = review.review_record_for_feature("feat_001", root=root)
    mr = review._record_to_mr(record)
    assert not review.review_callback_is_current("feat_001", record, root=root, snapshot={"state": "merged"})
    monkeypatch.setattr(review, "_sync_merged_target", lambda *_: None)
    monkeypatch.setattr(review, "_close_merged_feature_on_target", lambda *_a, **_kw: pytest.fail("unverified physical closeout"))
    assert not review._finalize_merged_review_record("feat_001", record, mr, trunk=root)
    assert review.review_record_for_feature("feat_001", root=root)["closeout_blocker"]["code"] == "review_generation_changed"
    review._update_record(root, "feat_001", {"closed": True, "reconciliation_status": "accepted"})
    delivery = review.feature_delivery_view("feat_001", root=root)
    assert delivery["phase"] == "merge_verification_pending"
    assert delivery["blocker"] == "review_generation_changed"
    view = review.feature_review_view("feat_001", root=root)
    assert view["state"] == "awaiting_closeout"
    assert view["next_prerequisite"] == "refresh_current_review_generation"


def test_open_review_exempts_only_its_exact_comment_thread(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    own_comment = comment(
        "feat_001",
        "Scope",
        "Fix this review finding",
        blocking=True,
        author="human",
        root=root,
    )
    unrelated_comment = comment(
        "feat_001",
        "Scope",
        "Resolve this separate concern too",
        blocking=True,
        author="human",
        root=root,
    )

    waiting = _open_review_request(
        root,
        request_id=f"review-fix:{own_comment}",
        evidence={
            "comment_id": own_comment,
            "comment_ids": [own_comment, unrelated_comment],
            "finding": "edge case",
        },
        scope_reference=f"review-comment:{own_comment}",
    )

    assert waiting["waiting"] is True
    assert waiting["admitted"] is False
    assert waiting["blocker"] == "governing_comments_changed"
    assert waiting["next_prerequisite"] == "resolve_or_refresh_governing_comments"
    assert read_doc("feat_001", root=root).meta.status == "completed"

    resolve_comment("feat_001", unrelated_comment, author="human", root=root)
    admitted = _open_review_request(
        root,
        request_id=f"review-fix:{own_comment}",
        evidence={
            "comment_id": own_comment,
            "comment_ids": [own_comment, unrelated_comment],
            "finding": "edge case",
        },
        scope_reference=f"review-comment:{own_comment}",
    )

    assert admitted["admitted"] is True
    events, _ = read_events("feat_001", 0, root=root)
    assert sum(event.type == "FeatureRepairAuthorized" for event in events) == 1


def test_open_review_crash_after_authority_append_replays_exact_action(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    real_append = repair.append_event
    interrupted = False

    def append_then_interrupt(*args, **kwargs):
        nonlocal interrupted
        result = real_append(*args, **kwargs)
        if not interrupted:
            interrupted = True
            raise OSError("injected open-review authority interruption")
        return result

    monkeypatch.setattr(repair, "append_event", append_then_interrupt)
    with pytest.raises(OSError, match="authority interruption"):
        _open_review_request(root)

    monkeypatch.setattr(repair, "append_event", real_append)
    resumed = _open_review_request(root)

    assert resumed["generation"] == 1
    assert resumed["phase"] == "parent_enabled"
    events, _ = read_events("feat_001", 0, root=root)
    assert len(events) == 1
    ledger = json.loads((root / ".cascade/executions.json").read_text())
    assert list(ledger["actions"]) == [resumed["action_id"]]


def test_concurrent_open_review_replays_one_writer_and_one_event(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _completed_feature(root)
    head = repair.head_sha(root)
    assert head is not None
    review._update_record(
        root,
        "feat_001",
        {
            "url": "https://example.test/pulls/7",
            "forge": "github",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "source_head": head,
            "target_head": head,
            "current_generation": 3,
            "closed": False,
            "state": "open",
        },
        create=True,
    )
    kwargs = {
        "reason": "Address the scoped review finding",
        "evidence": {"comment_id": "comment-7"},
        "requesting_parent_id": "epic_001",
        "approval_reference": "feature-approval:1",
        "scope_reference": "review-comment:comment-7",
        "review_url": "https://example.test/pulls/7",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "observed_source_head": head,
        "observed_target_head": head,
        "observed_review_generation": 3,
    }

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: admit_open_review_repair(
                    "feat_001", "review-fix:comment-7", root=root, **kwargs
                ),
                range(2),
            )
        )

    assert {row["action_id"] for row in results} == {results[0]["action_id"]}
    assert {row["generation"] for row in results} == {1}
    events, _ = read_events("feat_001", 0, root=root)
    assert [event.type for event in events] == ["FeatureRepairAuthorized"]


def test_current_feature_repair_records_batch_preserves_highest_live_generation(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    actions = {
        'a': {'kind': 'feature_repair', 'feature_id': 'feat_001', 'generation': 1, 'phase': 'delivery_pending'},
        'b': {'kind': 'feature_repair', 'feature_id': 'feat_001', 'generation': 2, 'phase': 'authority_recorded'},
        'c': {'kind': 'feature_repair', 'feature_id': 'feat_001', 'generation': 3, 'phase': 'verified'},
        'd': {'kind': 'feature_repair', 'feature_id': 'feat_002', 'generation': 1, 'phase': 'parent_enabled'},
        'e': {'kind': 'feature_repair', 'feature_id': 'feat_003', 'generation': 9, 'phase': 'delivery_pending'},
    }
    calls = []
    def read(_root):
        calls.append(_root)
        return {'actions': actions}
    monkeypatch.setattr(repair, '_read_payload', read)
    result = repair.current_feature_repair_records({'feat_001', 'feat_002'}, root=root)
    assert len(calls) == 1
    assert result == {'feat_001': actions['b'], 'feat_002': actions['d']}

    calls.clear()
    assert repair.reconcile_feature_repair_delivery('feat_001', root=root) == actions['b']
    assert len(calls) == 1


def test_normalized_feedback_poll_reuses_durable_repair_generation(tmp_path, monkeypatch):
    import cascade.review_health as health
    import cascade.workspace.kickoff as kickoff

    root = make_repo(tmp_path)
    _completed_feature(root)
    head = repair.head_sha(root)
    route = {
        "url": "https://example.test/pulls/7",
        "source_branch": "feat/feat_001",
        "target_branch": "epic/epic_001",
    }
    review._update_record(root, "feat_001", {
        **route, "forge": "github", "source_head": head, "target_head": head,
        "current_generation": 3, "closed": False, "state": "open",
    }, create=True)
    snapshot = {
        **route, "state": "open", "mergeability": "mergeable",
        "source_revision": head, "target_revision": head,
        "review_feedback": {"available": True, "actionable": True,
                            "actionable_reviewers": ["reviewer"]},
        "review_health": {"state": "actionable_human_feedback", "reason": "changes_requested"},
    }
    monkeypatch.setattr(health, "detect_forge", lambda *_: "github")
    monkeypatch.setattr(health, "merge_request_snapshot", lambda *_: snapshot)
    monkeypatch.setattr(kickoff, "kickoff_graph_queue_event", lambda *_a, **_kw: True)
    first = health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert first["outcome"] == "routed", first
    replay = health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert replay["action_id"] == first["action_id"]
    assert replay["repair_generation"] == first["repair_generation"] == 1
    action, = repair.feature_repair_actions("feat_001", root=root)
    assert action["review_generation"] == 3
    assert action["review_url"] == route["url"]
    assert action["source_ref"] == route["source_branch"]
    assert action["target_ref"] == route["target_branch"]
    assert action["source_head"] == action["target_head"] == head
    events, _ = read_events("feat_001", 0, root=root)
    assert [event.type for event in events] == ["FeatureRepairAuthorized"]


def test_exact_repair_approval_accounts_only_for_introduction_marker(tmp_path: Path) -> None:
    from dataclasses import replace
    from cascade.feature.readiness_evidence import _revision, repair_scope_approved

    root = make_repo(tmp_path)
    _completed_feature(root)
    prior = read_doc("feat_001", root=root)
    prior.body += "\n"
    receipt = {"approval_mode": "exact", "approved_at": prior.meta.approved_at.isoformat(),
               "revision": _revision(prior)}
    path = root / ".cascade/feature_approvals.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"version": 1, "features": {prior.meta.id: receipt}}))
    marker = "<!-- cascade-feature-repair: action_id=example generation=1 -->"
    current = replace(prior, body=prior.body.rstrip() + "\n\n" + marker + "\n")
    assert repair_scope_approved(prior, current, marker=marker, root=root)
    assert not repair_scope_approved(prior, replace(current, body=current.body + "\nNew requirement\n"), marker=marker, root=root)
    assert not repair_scope_approved(prior, replace(current, body=current.body.replace(marker, "")), marker=marker, root=root)


def test_open_review_repair_mint_mcp_refuses_unproven_verifier(tmp_path: Path) -> None:
    import os
    import subprocess

    from cascade.agent.mcp_wrappers import build_planning_mcp_servers
    from cascade.agent.planning_sandbox import PlanningSandbox
    from cascade.board.store import move_doc

    root = make_repo(tmp_path)
    _completed_feature(root)
    _open_review_request(root)
    server = build_planning_mcp_servers(PlanningSandbox(
        scratch_dir=tmp_path, repo_root=root, tier="feature", scope_id="feat_001",
        role="feature_lead", workspace_dir=root,
    ))["cascade"]

    def invoke(method, params):
        result = subprocess.run(
            [server["command"], *server["args"]],
            input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n",
            cwd=server["cwd"], text=True, capture_output=True, check=True, timeout=30,
            env={**os.environ, **server["env"], "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
        )
        return json.loads(result.stdout)["result"]

    catalog = invoke("tools/list", {})["tools"]
    names = {tool["name"] for tool in catalog}
    assert {"mint_task", "publish_review_resolution", "read_historical_evidence"} <= names
    assert "dispatch_task" not in names
    schema = next(tool["inputSchema"] for tool in catalog if tool["name"] == "mint_task")
    assert schema["properties"]["repair_request_id"]["type"] == "string"
    assert schema["properties"]["repair_verifier"]["type"] == "boolean"
    request_id = "review-fix:comment-7"

    def mint(**args):
        return invoke("tools/call", {"name": "mint_task", "arguments": args})

    assert mint(title="Repair", repair_request_id=request_id, feature_id="feat_999")["isError"]
    config_path = Path(server["env"]["CASCADE_MCP_CONFIG"])
    feature_config = config_path.read_text()
    unauthorized = json.loads(feature_config)
    unauthorized["role"] = "epic_manager"
    config_path.write_text(json.dumps(unauthorized))
    try:
        assert mint(title="Repair", repair_request_id=request_id)["isError"]
    finally:
        config_path.write_text(feature_config)
    result = mint(title="Repair", repair_request_id=request_id)
    assert not result["isError"], result
    primary = json.loads(result["content"][0]["text"])
    assert json.loads(mint(title="Repair", repair_request_id=request_id)["content"][0]["text"]) == primary
    verifier_args = dict(title="Verify", repair_request_id=request_id, repair_verifier=True,
                         depends_on=[primary], skills=["skills/ui-design/SKILL.md"])
    assert "validated completed repair" in mint(**verifier_args)["content"][0]["text"]
    evidence = {"task_id": primary, "deliverable_sha": "repair", "feature_base_sha": "base"}
    repair.mark_feature_repair_delivery_pending(primary, evidence, root=root)
    move_doc(primary, "completed", root=root)
    append_event("feat_001", Event(
        type="TaskMerged", ts=datetime.now(timezone.utc),
        payload={"task_id": primary, "merge_sha": "merged"}, dest="feat_001",
    ), root=root)
    refused = mint(**verifier_args)
    assert refused["isError"] and "exact delivered implementation candidate" in refused["content"][0]["text"]
    action = repair.current_feature_repair_record("feat_001", root=root)
    assert action["reserved_task_id"] == primary
    assert action["final_validation"] == evidence
    assert not action.get("reserved_verifier_task_id")


def test_registered_open_chain_refreshes_coordination_descendants_and_recovers_completed_feature(tmp_path, monkeypatch):
    """Three real stacked worktrees, inherited playbooks, and exact fresh runs."""
    import subprocess
    from cascade import review_health
    from cascade.epic.recovery import recover_feature
    from cascade.stacked_dispatch import FeatureDispatchSelection, persist_feature_dispatch_selection
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, save_registry,
    )
    from tests.war_room.test_open_reviews_api import _periodic_snapshot

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    feature_ids = ["feat_001", "feat_002", "feat_003"]
    for feature in feature_ids:
        add_doc(root, id=feature, title="Feature", tier="feature", status="active", parent="epic_001")
        doc = read_doc(feature, root=root)
        doc.meta.approved_at = datetime.now(timezone.utc)
        write_doc(doc, root=root)
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    commit_board(root)

    def git(checkout, *args):
        return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()

    entries = []
    def checkout(tier, identifier, base):
        branch = f"{'feat' if tier == 'feature' else 'epic'}/{identifier}"
        path = integration_worktree_path(tier, identifier, trunk=root)
        path.parent.mkdir(parents=True, exist_ok=True)
        git(root, "worktree", "add", "-b", branch, str(path), base)
        entries.append(IntegrationWorktree(tier, identifier, branch, path, base))
        return path, branch

    base = repair.head_sha(root)
    epic_checkout, target_ref = checkout("epic", "epic_001", base)
    skill = epic_checkout / "skills/roles/software_developer/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# Owner policy\n")
    git(epic_checkout, "add", ".")
    git(epic_checkout, "commit", "-m", "role policy before child checkout")
    target_head = repair.head_sha(epic_checkout)
    target_old = base
    snapshots, original = {}, {}
    predecessor = None
    for feature in feature_ids:
        source_checkout, source_ref = checkout("feature", feature, target_head)
        git(source_checkout, "commit", "--allow-empty", "-m", "original review")
        source_old = repair.head_sha(source_checkout)
        source_path = next((source_checkout / "docs/features/2_active").glob(f"{feature}_*.md"))
        completed = source_checkout / "docs/features/3_completed" / source_path.name
        completed.parent.mkdir(exist_ok=True)
        completed.write_text(source_path.read_text().replace("\nstatus: active\n", "\nstatus: completed\n"))
        source_path.unlink()
        git(source_checkout, "add", "-A")
        git(source_checkout, "commit", "-m", "complete feature")
        source_head = repair.head_sha(source_checkout)
        record = {
            "url": f"https://example.test/pulls/{feature[-1]}", "number": feature[-1],
            "forge": "github", "source_branch": source_ref, "target_branch": target_ref,
            "source_head": source_old, "target_head": target_old, "current_generation": 0,
        }
        assert review._update_record(root, feature, record, create=True)
        original[feature] = record
        snapshot = _periodic_snapshot({**record, "source_head": source_head, "target_head": target_head}, approval="approved")
        snapshot["review_identity"].update(forge="github", number=record["number"])
        snapshots[record["url"]] = snapshot
        persist_feature_dispatch_selection(FeatureDispatchSelection(feature, target_ref, predecessor), root=root)
        target_ref, target_old, target_head, predecessor = source_ref, source_old, source_head, feature
    save_registry(root, entries)
    remote = tmp_path / "stacked-forge.git"
    git(tmp_path, "init", "--bare", str(remote))
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "origin", *(entry.branch for entry in entries))

    for row in snapshots.values():
        for branch, head in (("source_branch", "source_revision"), ("target_branch", "target_revision")):
            assert row[head] == git(root, "ls-remote", "origin", f"refs/heads/{row[branch]}").split()[0]

    monkeypatch.setattr(review_health, "detect_forge", lambda *_: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", lambda _root, mr: snapshots[mr.url])

    # Two earlier unadmitted repairs preserve the original remote pins and
    # outdated local pairs. Passive green refresh may dispose of each exact
    # generation using the existing absence proof.
    waiting_actions = {}
    for feature in feature_ids[:2]:
        prior = original[feature]
        waiting = admit_open_review_repair(
            feature, "review-health:prior-observation", root=root,
            reason="merge_conflict", requesting_parent_id="epic_001",
            evidence={"review_health": {"observation": {
                "local_source_head": prior["source_head"], "local_target_head": prior["target_head"]
            }}},
            approval_reference="review-health:prior", scope_reference="review-health:prior",
            review_url=prior["url"], review_forge=prior["forge"],
            source_ref=prior["source_branch"], target_ref=prior["target_branch"],
            observed_source_head=prior["source_head"], observed_target_head=prior["target_head"],
            observed_review_generation=0,
        )
        assert waiting["waiting"] and not waiting["admitted"], waiting
        waiting_actions[feature], = repair.feature_repair_actions(feature, root=root)

    # Dirty material blocks the observation before the registry pin changes.
    dirty = entries[-1].path / "untracked.txt"
    dirty.write_text("preserve")
    dirty_result = review_health.reconcile_open_review_health(root, owner_id=feature_ids[-1])[0]
    assert dirty_result["reason"] == "repair_checkout_dirty_or_unreadable"
    assert review.review_record_for_feature(feature_ids[-1], root=root)["source_head"] == original[feature_ids[-1]]["source_head"]
    dirty.unlink()

    # A green run bound to the old source cannot refresh the advanced source.
    last = snapshots[original[feature_ids[-1]]["url"]]
    results = last["required_check_results"]
    current = results["source_head"]
    results["source_head"] = original[feature_ids[-1]]["source_head"]
    assert review_health.reconcile_open_review_health(root, owner_id=feature_ids[-1])[0]["outcome"] == "waiting"
    results["source_head"] = current

    for _ in range(2):
        outcomes = review_health.reconcile_open_review_health(root)
        assert len(outcomes) == 3 and all(row["outcome"] == "healthy" for row in outcomes), outcomes
    for feature in feature_ids:
        record = review.review_record_for_feature(feature, root=root)
        assert record["source_head"] == snapshots[record["url"]]["source_revision"]
        assert record["original_open_source_head"] == original[feature]["source_head"]
        actions = repair.feature_repair_actions(feature, root=root)
        if feature in waiting_actions:
            disposed, = actions
            assert disposed["phase"] == "superseded_unexecuted"
            for field in ("action_id", "generation", "request_digest", "request_id", "source_head",
                          "target_head", "approval_reference", "approved_at"):
                assert disposed[field] == waiting_actions[feature][field]
            assert not disposed.get("reserved_task_id")
            assert not disposed.get("incident_budget_id")
        else:
            assert actions == []

    # Mirror a native base retarget after a predecessor has really landed on
    # the registered Epic. The predecessor's accepted registry row is input
    # evidence; the retarget and fresh open observation use production tools.
    from cascade.stacked_dispatch import (
        read_feature_dispatch_selection, reconcile_stacked_native_retargeting,
    )
    first_feature, second_feature, _ = feature_ids
    first_record = review.review_record_for_feature(first_feature, root=root)
    git(epic_checkout, "merge", "--no-ff", entries[1].branch, "-m", "land predecessor")
    epic_head = repair.head_sha(epic_checkout)
    git(root, "push", "origin", entries[0].branch)
    review._update_record(root, first_feature, {
        "closed": True, "state": "merged", "accepted_merge_sha": epic_head,
        "accepted_source_head": first_record["source_head"],
        "accepted_target_head": first_record["target_head"],
    })
    second_record = review.review_record_for_feature(second_feature, root=root)
    retargeted = _periodic_snapshot({
        **second_record, "target_branch": entries[0].branch, "target_head": epic_head,
    }, approval="approved")
    retargeted["review_identity"].update(forge="github", number=second_record["number"])
    snapshots[second_record["url"]] = retargeted
    monkeypatch.setattr(review, "merge_request_snapshot", lambda _root, mr: snapshots[mr.url])
    assert reconcile_stacked_native_retargeting(root)["reconciled"] == [second_feature]
    selection = read_feature_dispatch_selection(second_feature, root=root)
    assert selection.predecessor_id is None and selection.base_branch == entries[0].branch
    retarget_result = review_health.reconcile_open_review_health(root, owner_id=second_feature)[0]
    assert retarget_result["outcome"] == "waiting", retarget_result
    assert retarget_result["reason"] == "current_candidate_pair_unproven"
    # The previous source-bound run cannot verify the retargeted pair. A new
    # published coordination commit and fresh run establish the exact pair.
    git(entries[2].path, "commit", "--allow-empty", "-m", "refresh retargeted source")
    git(root, "push", "origin", entries[2].branch)
    current_second = review.review_record_for_feature(second_feature, root=root)
    fresh = _periodic_snapshot({
        **current_second, "source_head": repair.head_sha(entries[2].path),
        "target_head": epic_head,
    }, approval="approved")
    fresh["review_identity"].update(forge="github", number=second_record["number"])
    check = fresh["required_check_results"]["checks"]["Recovery contract"]
    check["generation"] = check["identity"]["run_id"] = 42
    snapshots[second_record["url"]] = fresh
    retarget_result = review_health.reconcile_open_review_health(root, owner_id=second_feature)[0]
    assert retarget_result["outcome"] == "healthy", retarget_result
    current_second = review.review_record_for_feature(second_feature, root=root)
    assert current_second["target_head"] == epic_head
    assert current_second["url"] == second_record["url"]
    assert current_second["original_open_target_head"] == original[second_feature]["target_head"]
    assert not current_second.get("closed")
    retained, = repair.feature_repair_actions(second_feature, root=root)
    assert retained["phase"] == "superseded_unexecuted"
    assert retained["request_digest"] == waiting_actions[second_feature]["request_digest"]

    # Ordinary direct-parent recovery can admit a mandatory failure against
    # the registered predecessor while preserving the completed work receipt.
    feature = feature_ids[-1]
    record = review.review_record_for_feature(feature, root=root)
    failed = _periodic_snapshot(record, status="failure", approval="approved")
    failed["review_identity"].update(forge="github", number=record["number"])
    snapshots[record["url"]] = failed
    stale = dict(record)
    stale["review_evidence_revision"] -= 1
    assert not review.record_feature_review_evidence(feature, failed, root=root, expected_review=stale)

    # Unique material changes and unrelated Git ancestry cannot reuse the
    # original approval or acquire an owner action.
    source_checkout = entries[-1].path
    (source_checkout / "new-product.txt").write_text("material")
    git(source_checkout, "add", ".")
    git(source_checkout, "commit", "-m", "material change")
    material = _periodic_snapshot({**record, "source_head": repair.head_sha(source_checkout)}, approval="approved")
    material["review_identity"].update(forge="github", number=record["number"])
    snapshots[record["url"]] = material
    refused = review_health.reconcile_open_review_health(root, owner_id=feature)[0]
    assert refused["reason"] == "material_source_change", refused
    git(source_checkout, "reset", "--hard", record["source_head"])
    unrelated = git(source_checkout, "commit-tree", "HEAD^{tree}", "-m", "unrelated")
    git(source_checkout, "reset", "--hard", unrelated)
    snapshots[record["url"]] = failed
    refused = review_health.reconcile_open_review_health(root, owner_id=feature)[0]
    assert refused["reason"] == "stale_source_head", refused
    git(source_checkout, "reset", "--hard", record["source_head"])
    assert repair.feature_repair_actions(feature, root=root) == []

    # The predecessor may advance locally by an empty coordination commit
    # while the forge still reports its earlier target pin.
    git(entries[-2].path, "commit", "--allow-empty", "-m", "local coordination checkpoint")
    result = recover_feature(feature, epic_id="epic_001", root=root)
    assert result["outcome"] == "routed", result
    action, = repair.feature_repair_actions(feature, root=root)
    assert action["target_ref"] == "feat/feat_002"
    assert action["local_target_head"] == repair.head_sha(entries[-2].path)
    assert action["local_source_head"] == record["source_head"]
    again = review_health.reconcile_open_review_health(root, owner_id=feature)[0]
    assert again["action_id"] == action["action_id"]
    events, _ = read_events(feature, 0, root=root)
    assert len([event for event in events if event.type == "FeatureRepairAuthorized"]) == 1


@pytest.mark.parametrize(("mode", "lane", "reason"), [
    ("clean", "mechanical", "clean_merge"),
    ("equivalent", "mechanical", "equivalent_trees"),
    ("ambiguous", "bounded_semantic", "conflict_scope_or_proof_requires_owner"),
    ("bounded", "bounded_semantic", "authorized_conflict_paths"),
    ("substantial", "substantial_task", "independent_acceptance_required"),
    ("approval", "material_approval", "approved_scope_change_required"),
    ("dirty", None, "repair_checkout_dirty_or_unreadable"),
    ("unrelated", None, "stale_source_head"),
    ("stale_parent", None, "parent_authority_changed"),
    ("wrong_review", None, "stale_review_evidence"),
    ("wrong_target", None, "stale_review_evidence"),
    ("missing_target", None, "review_checkout_missing"),
    ("approval_lost", None, "feature_approval_changed"),
])
def test_registered_repair_classification_reserves_one_lane(tmp_path, monkeypatch, mode, lane, reason):
    import subprocess
    from cascade.team_supervision import request_feature_review_repair
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, save_registry,
    )

    def git(checkout, *args):
        return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()

    root = make_repo(tmp_path)
    _completed_feature(root)
    if mode == "bounded":
        from cascade.board.store import move_doc
        from cascade.feature.readiness_evidence import write_approval_evidence

        write_approval_evidence(read_doc("feat_001", root=root).meta, root=root)
        move_doc("feat_001", "active", root=root)
    (root / "shared.txt").write_text("base\n")
    if mode == "bounded":
        (root / "test_product.py").write_text("def test_resolution():\n    assert True\n")
        git(root, "add", "test_product.py")
    git(root, "add", "shared.txt")
    git(root, "commit", "-m", "base")
    base = git(root, "rev-parse", "HEAD")
    entries = []
    for tier, owner, branch in (("epic", "epic_001", "epic/epic_001"),
                                ("feature", "feat_001", "feat/feat_001")):
        checkout = integration_worktree_path(tier, owner, trunk=root)
        checkout.parent.mkdir(parents=True, exist_ok=True)
        git(root, "worktree", "add", "-b", branch, str(checkout), base)
        if mode == "bounded" and tier == "feature":
            move_doc("feat_001", "completed", root=checkout)
        path = checkout / (f"{tier}.txt" if mode == "clean" else "shared.txt")
        path.write_text("same\n" if mode == "equivalent" else tier + "\n")
        git(checkout, "add", path.name)
        git(checkout, "commit", "-m", tier)
        entries.append(IntegrationWorktree(tier, owner, branch, checkout, base))
    save_registry(root, entries)
    target, source = entries
    source_head, target_head = (git(entry.path, "rev-parse", "HEAD") for entry in (source, target))
    record = {"url": "https://example.test/pulls/8", "forge": "github", "number": "8",
              "source_branch": source.branch, "target_branch": target.branch,
              "source_head": source_head, "target_head": target_head, "current_generation": 0}
    review._update_record(root, "feat_001", record, create=True)
    scope = {}
    if mode in {"bounded", "substantial", "approval"}:
        scope["authorized_paths"] = ["other.txt" if mode == "approval" else "shared.txt"]
    if mode == "substantial":
        scope["independent_task_acceptance"] = True
    request = dict(reason="merge_conflict", evidence={"repair_scope": scope},
                   requesting_parent_id="epic_001", approval_reference="approved-plan",
                   scope_reference="approved-review-repair", review_url=record["url"], review_forge="github",
                   source_ref=source.branch, target_ref=target.branch,
                   observed_source_head=source_head, observed_target_head=target_head,
                   observed_review_generation=0)
    if mode == "dirty":
        (source.path / "pending.txt").write_text("uncommitted owner work")
    elif mode == "unrelated":
        tree = git(source.path, "rev-parse", "HEAD^{tree}")
        unrelated = git(source.path, "commit-tree", tree, "-m", "unrelated history")
        git(source.path, "reset", "--hard", unrelated)
    elif mode == "stale_parent":
        request["requesting_parent_id"] = "epic_999"
    elif mode == "wrong_review":
        request["review_url"] = "https://example.test/pulls/9"
    elif mode == "wrong_target":
        request["target_ref"] = "feat/feat_999"
    elif mode == "missing_target":
        save_registry(root, [source])
    elif mode == "approval_lost":
        doc = read_doc("feat_001", root=source.path)
        doc.meta.approved_at = None
        write_doc(doc, root=source.path)
    wakeups = []
    monkeypatch.setattr("cascade.workspace.kickoff.graph_turn_owner_is_live", lambda _: False)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_graph_queue_event", lambda owner, **kw: wakeups.append(owner) or True)
    approved = read_doc("feat_001", root=source.path).meta.approved_at
    inspected = repair.inspect_open_review_repair("feat_001", "repair-8", root=root, **request)
    if lane is None:
        assert inspected["blocker"] == reason
        assert not repair.feature_repair_actions("feat_001", root=root)
        refused = admit_open_review_repair("feat_001", "repair-8", root=root, **request)
        assert refused["blocker"] == reason
        assert not refused["admitted"] and not refused["classification"]
        assert not read_events("feat_001", 0, root=root)[0]
        assert not wakeups
        assert read_doc("feat_001", root=source.path).meta.approved_at == approved
        assert review.review_record_for_feature("feat_001", root=root)["source_head"] == source_head
        if mode == "dirty":
            assert (source.path / "pending.txt").read_text() == "uncommitted owner work"
        return
    if lane == "material_approval":
        assert inspected["blocker"] == reason
    else:
        assert inspected["classification"]["lane"] == lane
    assert not repair.feature_repair_actions("feat_001", root=root)
    first = request_feature_review_repair("feat_001", "repair-8", root=root, **request)
    assert first["classification"]["lane"] == lane, first
    assert first["classification"]["reason"] == reason
    action, = repair.feature_repair_actions("feat_001", root=root)
    material = action["classification"]["material"]
    assert material["merge_bases"] == [base]
    assert material["source_tree"] == git(root, "rev-parse", f"{source_head}^{{tree}}")
    assert material["target_tree"] == git(root, "rev-parse", f"{target_head}^{{tree}}")
    if lane == "mechanical":
        # Independently calculate the merge tree in the fixture repository
        # and inspect both branches' contributions.
        import os

        env = {**os.environ, "GIT_INDEX_FILE": str(tmp_path / "independent-merge-index")}
        subprocess.run(["git", "read-tree", "-i", "-m", base, source_head, target_head],
                       cwd=root, env=env, check=True, capture_output=True)
        merged_tree = subprocess.check_output(["git", "write-tree"], cwd=root, env=env, text=True).strip()
        assert material["merged_tree"] == merged_tree
        assert not material["conflict_paths"]
        if mode == "clean":
            assert git(root, "show", f"{merged_tree}:epic.txt") == "epic"
            assert git(root, "show", f"{merged_tree}:feature.txt") == "feature"
        else:
            assert git(root, "show", f"{merged_tree}:shared.txt") == "same"
    else:
        assert material["conflict_paths"] == ["shared.txt"]
        assert material["merged_tree"] is None
    assert action["source_head"] == source_head and action["target_head"] == target_head
    assert action["approval_reference"] == "approved-plan"
    replay = admit_open_review_repair("feat_001", "repair-8", root=root, **request)
    assert replay["action_id"] == first["action_id"]
    assert replay["classification"] == first["classification"]
    assert read_doc("feat_001", root=source.path).meta.approved_at == approved
    if lane == "material_approval":
        assert first["waiting"] and not first["admitted"]
    else:
        assert first["admitted"]
        competing = admit_open_review_repair("feat_001", "competing", root=root, **request)
        assert competing["blocker"] == "repair_writer_active"
    events, _ = read_events("feat_001", 0, root=root)
    assert len([event for event in events if event.type == "FeatureRepairAuthorized"]) == int(lane in {"bounded_semantic", "substantial_task"})
    assert len(wakeups) == int(lane in {"bounded_semantic", "substantial_task"})
    assert not action.get("reserved_task_id")
    if lane in {"mechanical", "material_approval"}:
        assert git(source.path, "rev-parse", "HEAD") == source_head
    if lane in {"mechanical", "bounded_semantic"}:
        with pytest.raises(FeatureRepairError, match="cannot reserve"):
            repair.reserve_repair_child(action["action_id"], task_id="task_001", spec_digest="spec", request_digest="request", root=root)
    if mode == "bounded":
        from cascade.feature import invoke_tool, load_feature_tools

        remote = tmp_path / "owner-review.git"
        git(root, "init", "--bare", str(remote))
        git(root, "remote", "add", "origin", str(remote))
        git(root, "push", "origin", f"{source_head}:refs/heads/{source.branch}",
            f"{target_head}:refs/heads/{target.branch}")
        load_feature_tools()
        started = invoke_tool("feat_001", "publish_review_resolution", {
            "action_id": action["action_id"], "authorized_paths": ["shared.txt"],
        }, root=root)
        assert started["reason"] == "semantic_conflict_requires_decision", started
        (source.path / "shared.txt").write_text("resolved\n")
        git(source.path, "add", "shared.txt")
        git(source.path, "commit", "-m", "Resolve admitted conflict")
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows = list(pool.map(
                lambda _: repair.reconcile_feature_repair_delivery("feat_001", root=root),
                range(2),
            ))
        assert rows[0] == rows[1]
        assert rows[0]["phase"] == "review_pending"
        assert rows[0]["stage_receipts"][-1]["result"] == "owner_resolution_committed"
        assert rows[0]["owner_delivery_receipt"]["material"]["source_head"] == git(source.path, "rev-parse", "HEAD")
        assert rows[0]["action_id"] == action["action_id"]
        assert not rows[0].get("reserved_task_id")
        (source.path / "shared.txt").write_text("later edit\n")
        refused = repair.reconcile_feature_repair_delivery("feat_001", root=root)
        assert refused["delivery_prerequisite"] == "exact_bounded_owner_delivery"
        assert repair.current_feature_repair_record("feat_001", root=root) == rows[0]
        git(source.path, "restore", "shared.txt")
        monkeypatch.setattr(review, "review_enabled", lambda _: True)

        def snapshot(_root, mr):
            return {"state": "open", "url": mr.url, "source_branch": source.branch,
                    "target_branch": target.branch,
                    "source_revision": git(root, "ls-remote", "origin", f"refs/heads/{source.branch}").split()[0],
                    "target_revision": target_head, "comments": []}

        monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
        review.poll_feature_reviews(root)
        published = review.review_record_for_feature("feat_001", root=root)
        assert published["exact_candidate_proof"]["identity"]["candidate"]["source_sha"] == git(source.path, "rev-parse", "HEAD")
        resumed = repair.current_feature_repair_record("feat_001", root=root)
        assert resumed["phase"] == "integration_pending"
        assert resumed["stage_receipts"][-1]["result"] == "candidate_published"
        assert resumed["action_id"] == action["action_id"]
        review.poll_feature_reviews(root)
        assert repair.current_feature_repair_record("feat_001", root=root) == resumed


def test_stacked_repair_pins_allow_completion_and_verified_predecessor_notes(tmp_path, monkeypatch):
    import subprocess
    from cascade.board.errors import GitError
    from cascade.board.store import move_doc

    target = make_repo(tmp_path)
    add_doc(target, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(target, id="feat_001", title="First", tier="feature", status="active", parent="epic_001")
    first = read_doc("feat_001", root=target)
    first.body += "\n## Closeout\n\nPending.\n"
    write_doc(first, root=target)
    commit_board(target)
    target_head = repair.head_sha(target)
    move_doc("feat_001", "completed", root=target)
    source = tmp_path / "dependent"
    subprocess.run(["git", "worktree", "add", "-b", "dependent", str(source)], cwd=target, check=True)
    add_doc(source, id="feat_002", title="Second", tier="feature", status="active", parent="epic_001")
    source_head = repair.head_sha(source)
    move_doc("feat_002", "completed", root=source)
    prior = read_doc("feat_001", root=target)
    prior.body += "\nVerified independently.\n"
    write_doc(prior, root=target)
    monkeypatch.setattr(review, "registered_review_checkouts", lambda *a, **kw: (source, target))
    route = {"target_branch": "feat/feat_001", "target_head": target_head, "source_head": source_head}
    assert review.clean_review_pins("feat_002", route, root=target) == {
        "local_source_head": repair.head_sha(source), "local_target_head": repair.head_sha(target),
    }
    prior.body += "\n## Scope\n\nRequire new behavior.\n"
    write_doc(prior, root=target)
    with pytest.raises(GitError, match="material_target_change"):
        review.clean_review_pins("feat_002", route, root=target)


def test_merge_before_repair_publication_hands_unpublished_work_to_epic_once(tmp_path, monkeypatch):
    from tests.test_stacked_review_recovery import _accepted

    root = make_repo(tmp_path)
    _completed_feature(root)
    admitted = _open_review_request(root)
    record = review.review_record_for_feature("feat_001", root=root)
    snapshot = _accepted(record, record["source_head"], "c" * 40)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: snapshot)
    monkeypatch.setattr(review, "_sync_merged_target", lambda *_: "c" * 40)

    snapshot["post_merge_ci"]["state"] = "red"
    review.poll_feature_reviews(root)
    assert repair.current_feature_repair_record("feat_001", root=root) is None
    snapshot.pop("post_merge_ci")
    review.poll_feature_reviews(root)
    review.poll_feature_reviews(root)
    assert repair.current_feature_repair_record("feat_001", root=root) is None
    action = repair.feature_repair_actions("feat_001", root=root)[0]
    assert action["phase"] == "superseded"
    assert action["superseded_by_merge"] == snapshot["merge_sha"]
    assert not action.get("verification_postcheck")
    view = review.feature_review_view("feat_001", root=root)
    assert view["repair"]["phase"] == "superseded"
    assert view["delivery"] == review.feature_delivery_view("feat_001", root=root)
    events, _ = read_events("epic_001", 0, root=root)
    messages = [event.payload for event in events if event.type == "TeamMessage"]
    assert len(messages) == 1
    assert admitted["action_id"] in messages[0]["request_id"]
    assert record["source_branch"] in messages[0]["body"]


def test_passive_request_cannot_hold_a_green_direct_merge(tmp_path):
    from tests.test_stacked_review_recovery import _accepted

    root = make_repo(tmp_path)
    _completed_feature(root)
    waiting = _open_review_request(root, observed_source_head="stale-source")
    assert waiting["waiting"]
    record = review.review_record_for_feature("feat_001", root=root)
    snapshot = _accepted(record, record["source_head"], "d" * 40)
    repair.retire_obsolete_review_request("feat_001", record, snapshot, root=root)
    assert repair.feature_repair_actions("feat_001", root=root)[0]["phase"] == "superseded_unexecuted"
    assert not read_events("epic_001", 0, root=root)[0]


def test_feature_review_replaces_repair_child_without_losing_action(tmp_path, monkeypatch):
    from cascade.board.store import move_doc
    from cascade.feature.mint import mint_task
    from cascade.feature.task_review import request_task_review, review_task
    from cascade.task.execution import execution_view
    from cascade.watchdog.config import AutomationConfig

    root = make_repo(tmp_path)
    _completed_feature(root)
    _open_review_request(root)
    child = mint_task("Fix", repair_request_id="review-fix:comment-7", feature_id="feat_001", root=root)
    move_doc(child, "active", root=root)
    before = repair.current_feature_repair_record("feat_001", root=root)
    monkeypatch.setattr("cascade.feature.task_review.read_automation_config",
                        lambda _: AutomationConfig(task_review_rounds=0))
    assert request_task_review(child, failure="tests_red", root=root)
    pending = execution_view(child, root=root)["task_review"]
    result = review_task(child, pending["review_id"], "request_changes", "Use the corrected fixture",
                         feature_id="feat_001", root=root)
    after = repair.current_feature_repair_record("feat_001", root=root)
    assert after["action_id"] == before["action_id"]
    assert after["reserved_task_id"] == result["replacement_id"] != child
    assert after["child_persisted"] and not after.get("final_validation")


def test_scan_between_repair_verification_and_close_preserves_active_owner(tmp_path):
    from cascade.board.store import move_doc
    from cascade.watchdog.loop import _tick_scan_active

    root = make_repo(tmp_path)
    _completed_feature(root)
    action = _open_review_request(root)
    record = review.review_record_for_feature("feat_001", root=root)
    event = read_events("feat_001", 0, root=root)[0][0]
    assert repair.mark_feature_repair_verified("feat_001", action["generation"], root=root, postcheck={
        "verified": True, "repair_action_id": action["action_id"],
        "repair_generation": action["generation"],
        "source_head": record["source_head"], "checked_source_head": record["source_head"],
        "accepted_merge_sha": "a" * 40, "target_head": "b" * 40,
        "required_check_policy": {}, "required_check_results": {},
    })
    _tick_scan_active(root)
    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "active"
    assert not repair_event_authorizes(feature.meta, event, root=root)
    move_doc("feat_001", "completed", root=root)
    # An unauthorized reactivation cannot reuse the old repair marker.
    move_doc("feat_001", "active", root=root)
    _tick_scan_active(root)
    assert read_doc("feat_001", root=root).meta.status == "backlog"
