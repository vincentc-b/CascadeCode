"""Open-reviews registry read API integration coverage (feat_003 / task_007, task_008)."""

from __future__ import annotations

import json
import socket
import threading
import urllib.request
import urllib.error
from contextlib import contextmanager
from http import HTTPStatus
from pathlib import Path
from typing import Iterator

import pytest

from cascade.war_room.server import serve
from cascade.war_room.human_auth import LocalHumanIdentityVerifier, SESSION_COOKIE
from cascade.board.context import set_project_context
from cascade.review import record_feature_review_evidence
from cascade.workspace.types import ProjectContext
from tests.support import add_doc, make_repo


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get_json(url: str) -> tuple[int, dict]:
    with urllib.request.urlopen(url) as resp:
        return resp.status, json.loads(resp.read().decode())


def _post_json(url: str, payload: dict, *, token: str | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE}={token}"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    try:
        response = urllib.request.urlopen(request)
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())
    with response:
        return response.status, json.loads(response.read().decode())


def _write_reviews(root: Path, payload: dict) -> None:
    state_path = root / ".cascade" / "reviews.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_repair(root: Path, action: dict) -> None:
    state_path = root / ".cascade" / "executions.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps({"version": 3, "actions": {action["action_id"]: action}}, indent=2)
        + "\n",
        encoding="utf-8",
    )


def _seed_board(root: Path) -> None:
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="epic_002", title="Other epic", tier="epic")
    add_doc(
        root,
        id="feat_001",
        title="Open feature",
        tier="feature",
        parent="epic_001",
        status="completed",
    )
    add_doc(
        root,
        id="feat_002",
        title="Closed feature",
        tier="feature",
        parent="epic_002",
        status="completed",
    )
    add_doc(
        root,
        id="feat_003",
        title="Merged feature",
        tier="feature",
        parent="epic_001",
        status="completed",
    )
    add_doc(
        root,
        id="feat_004",
        title="Second open feature",
        tier="feature",
        parent="epic_002",
        status="completed",
    )


def _representative_registry() -> dict:
    return {
        "feat_001": {
            "url": "https://github.example/o/r/pull/1",
            "number": "1",
            "forge": "github",
            "source_branch": "feat/feat_001",
            "target_branch": "epic/epic_001",
            "draft": False,
            "closed": False,
        },
        "feat_002": {
            "url": "https://github.example/o/r/pull/2",
            "number": "2",
            "forge": "github",
            "source_branch": "feat/feat_002",
            "target_branch": "epic/epic_002",
            "draft": False,
            "closed": True,
        },
        "feat_003": {
            "url": "https://github.example/o/r/pull/3",
            "number": "3",
            "forge": "github",
            "source_branch": "feat/feat_003",
            "target_branch": "epic/epic_001",
            "draft": False,
            "closed": True,
        },
        "feat_004": {
            "url": "https://github.example/o/r/pull/4",
            "number": "4",
            "forge": "github",
            "source_branch": "feat/feat_004",
            "target_branch": "epic/epic_002",
            "draft": False,
            "closed": False,
        },
    }


@contextmanager
def _war_room(root: Path, *, reviews: dict | None = None) -> Iterator[tuple[str, Path]]:
    _seed_board(root)
    _write_reviews(root, reviews if reviews is not None else _representative_registry())
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        yield base, root
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture
def war_room_server(tmp_path):
    root = make_repo(tmp_path, git=False)
    with _war_room(root) as pair:
        yield pair


def test_open_reviews_includes_open_registry_rows_and_excludes_closed(war_room_server):
    base, _root = war_room_server

    status, payload = _get_json(f"{base}/api/open-reviews")

    assert status == HTTPStatus.OK
    assert [row["id"] for row in payload["reviews"]] == ["feat_001", "feat_004"]
    assert "feat_002" not in {row["id"] for row in payload["reviews"]}
    assert "feat_003" not in {row["id"] for row in payload["reviews"]}


def test_open_reviews_response_carries_identifier_url_state_and_context(war_room_server):
    base, _root = war_room_server

    _status, payload = _get_json(f"{base}/api/open-reviews")

    by_id = {row["id"]: row for row in payload["reviews"]}
    row = by_id["feat_001"]
    assert row["url"] == "https://github.example/o/r/pull/1"
    assert row["original_review"] == {
        "url": "https://github.example/o/r/pull/1",
        "number": "1",
    }
    assert row["state"] == "awaiting_review"
    assert row["context"] == {
        "feature_id": "feat_001",
        "epic_id": "epic_001",
        "feature_title": "Open feature",
        "epic_title": "Root epic",
    }
    second = by_id["feat_004"]
    assert second["url"] == "https://github.example/o/r/pull/4"
    assert second["context"]["epic_id"] == "epic_002"
    assert second["context"]["epic_title"] == "Other epic"


def test_open_review_projects_delivery_unknown_evidence_and_legacy_generation(
    war_room_server,
):
    base, _root = war_room_server

    _status, payload = _get_json(f"{base}/api/open-reviews")
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]

    assert row["accountable_feature_id"] == "feat_001"
    assert row["accountable_epic_id"] == "epic_001"
    assert row["implementation_status"] == "completed"
    assert row["implementation_complete"] is True
    assert row["delivery_status"] == "review_pending"
    assert row["evidence"]["health_state"] == "unknown"
    assert row["evidence"]["ci"]["policy_status"] == "unknown"
    assert row["evidence"]["feedback"]["status"] == "unknown"
    assert row["evidence"]["freshness"] == "unknown"
    assert row["repair"]["generation"] == 0
    assert row["repair"]["requested"] is False
    assert row["next_prerequisite"] == "await_current_review_acceptance"


def test_open_review_projects_exact_repair_identity(war_room_server):
    base, root = war_room_server
    reviews = _representative_registry()
    reviews["feat_001"].update(
        source_head="a" * 40,
        target_head="b" * 40,
        current_generation=7,
    )
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]

    assert row["repair_identity"] == {
        "review_url": "https://github.example/o/r/pull/1",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "observed_source_head": "a" * 40,
        "observed_target_head": "b" * 40,
        "observed_review_generation": 7,
    }


def test_open_reviews_preserve_pending_and_unavailable_persisted_health(
    war_room_server,
):
    base, root = war_room_server
    record_feature_review_evidence(
        "feat_001",
        {
            "review_health": {"state": "pending", "checks": ["build"]},
            "required_check_policy": {"available": True, "required": ["build"]},
            "required_check_results": {
                "available": True,
                "statuses": {"build": "pending"},
                "checks": {"build": {"status": "pending", "generation": 7}},
            },
            "review_feedback": {
                "available": True,
                "approval_state": "waiting",
                "actionable": False,
            },
        },
        root=root,
    )
    record_feature_review_evidence(
        "feat_004",
        {
            "review_health": {
                "state": "transient_outage",
                "reason": "required_check_policy_unavailable",
            },
            "required_check_policy": {"available": False, "error": "unavailable"},
            "required_check_results": {"available": False, "error": "unavailable"},
            "review_feedback": {"available": False, "error": "unavailable"},
        },
        root=root,
    )

    _status, payload = _get_json(f"{base}/api/open-reviews")
    rows = {item["id"]: item for item in payload["reviews"]}

    assert rows["feat_001"]["evidence"]["health_state"] == "pending"
    assert rows["feat_001"]["evidence"]["ci"]["checks"][0]["status"] == "pending"
    assert rows["feat_001"]["evidence"]["feedback"]["approval_state"] == "waiting"
    assert rows["feat_001"]["evidence"]["freshness"] == "current"
    assert rows["feat_004"]["evidence"]["health_state"] == "transient_outage"
    assert rows["feat_004"]["evidence"]["ci"]["policy_status"] == "unavailable"
    assert rows["feat_004"]["evidence"]["feedback"]["status"] == "unavailable"


def test_open_review_projects_canonical_repair_and_bounded_failed_check_evidence(
    war_room_server,
):
    base, root = war_room_server
    action = {
        "kind": "feature_repair",
        "repair_route": "open_review",
        "action_id": "feature_repair:feat_001:abc",
        "request_id": "review-health:failed-build",
        "feature_id": "feat_001",
        "epic_id": "epic_001",
        "generation": 2,
        "phase": "delivery_pending",
        "next_action": "deliver_reserved_task",
        "updated_at": "2026-11-27T12:01:00+00:00",
        "request_evidence": {
            "review_health": {
                "observed_at": "2026-11-27T12:00:00+00:00",
                "observation": {
                    "health_state": "failed",
                    "blocker": {
                        "policy": {"available": True},
                        "checks": {
                            "build": {
                                "status": "failure",
                                "generation": 41,
                                "observed_at": "2026-11-27T11:59:00+00:00",
                            }
                        },
                    },
                },
            }
        },
    }
    _write_repair(root, action)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]

    assert row["delivery_status"] == "repair_in_progress"
    assert row["evidence"]["source"] == "repair_request"
    assert row["evidence"]["health_state"] == "failed"
    assert row["evidence"]["freshness"] == "current"
    assert row["evidence"]["ci"] == {
        "policy_status": "available",
        "results_status": "available",
        "checks": [
            {
                "name": "build",
                "status": "failure",
                "generation": 41,
                "observed_at": "2026-11-27T11:59:00+00:00",
            }
        ],
        "truncated": False,
        "omitted": 0,
    }
    expected_repair = {
        "request_id": "review-health:failed-build",
        "action_id": "feature_repair:feat_001:abc",
        "generation": 2,
        "phase": "delivery_pending",
        "requested": True,
        "admitted": True,
        "acknowledged": True,
        "executing": True,
        "verified": False,
        "waiting": False,
        "refused": False,
        "next_prerequisite": "deliver_reserved_task",
    }
    assert {key: row["repair"][key] for key in expected_repair} == expected_repair
    assert row["next_prerequisite"] == "deliver_reserved_task"
    assert row["recovery"] == {
        "updated_at": action["updated_at"], "operation": "deliver_reserved_task",
    }

    _status, board = _get_json(f"{base}/api/board")
    board_row = next(
        item
        for column in board["features"].values()
        for item in column
        if item["id"] == "feat_001"
    )
    assert board_row["review"]["recovery"] == row["recovery"]
    assert board_row["review"]["repair"]["generation"] == 2
    assert board_row["review"]["delivery_status"] == "repair_in_progress"

    _status, room = _get_json(f"{base}/api/doc/feat_001")
    assert room["meta"]["review"]["evidence"]["health_state"] == "failed"
    assert room["meta"]["review"]["next_prerequisite"] == "deliver_reserved_task"
    assert room["meta"]["review"]["recovery"] == row["recovery"]

    action.update(phase="review_pending", next_action="publish_repair_review")
    _write_repair(root, action)
    _, publishing = _get_json(f"{base}/api/open-reviews")
    original = next(item for item in publishing["reviews"] if item["id"] == "feat_001")
    assert original["implementation_complete"] is True
    assert original["recovery"]["operation"] == "publish_repair_review"
    assert original["url"] == row["url"]

    action.update(
        phase="verified",
        next_action=None,
        verified_at="2026-11-27T12:05:00+00:00",
        verification_postcheck={
            "verified": True,
            "required_check_policy": {"available": True, "required": ["build"]},
            "required_check_results": {
                "available": True,
                "checks": {"build": {"status": "success", "generation": 42}},
            },
        },
    )
    _write_repair(root, action)
    _status, verified_payload = _get_json(f"{base}/api/open-reviews")
    verified = {
        item["id"]: item for item in verified_payload["reviews"]
    }["feat_001"]
    assert "operation" not in verified["recovery"]
    assert verified["repair"]["verified"] is True
    assert verified["repair"]["executing"] is False
    assert verified["evidence"]["source"] == "verification_postcheck"
    assert verified["evidence"]["health_state"] == "green"


def test_open_reviews_preserve_distinct_names_and_report_omitted_rows(
    war_room_server,
):
    base, root = war_room_server
    names = [f"check-{index:02d}" for index in range(18)] + [
        "same-prefix-A",
        "same-prefix-B",
        "tail-20",
        "tail-21",
    ]
    checks = {name: {"status": "success", "generation": 0} for name in names}
    assert record_feature_review_evidence(
        "feat_001",
        {
            "review_health": {"state": "green", "checks": names},
            "required_check_policy": {"available": True, "required": names},
            "required_check_results": {
                "available": True,
                "generation": "🧪" * 64,
                "statuses": {name: "success" for name in names},
                "checks": checks,
            },
            "review_feedback": {"available": True, "actionable": False},
        },
        root=root,
    )

    _status, payload = _get_json(f"{base}/api/open-reviews")
    evidence = {item["id"]: item for item in payload["reviews"]}["feat_001"]["evidence"]
    projected_names = [row["name"] for row in evidence["ci"]["checks"]]
    assert len(projected_names) == 20
    assert "same-prefix-A" in projected_names
    assert "same-prefix-B" in projected_names
    assert evidence["ci"]["truncated"] is True
    assert evidence["ci"]["omitted"] == 2
    assert len(json.dumps(evidence, ensure_ascii=False).encode("utf-8")) < 32 * 1024


def test_open_reviews_preserve_scalar_boundaries_and_refuse_unicode_overflow(
    war_room_server,
):
    base, root = war_room_server

    for generation in (0, "🧪" * 64, int("9" * 64)):
        reviews = _representative_registry()
        reviews["feat_001"].update(
            review_health={"state": "green", "checks": ["🧪" * 64]},
            required_check_policy={
                "available": True,
                "required": ["🧪" * 64],
            },
            required_check_results={
                "available": True,
                "statuses": {"🧪" * 64: "success"},
                "checks": {
                    "🧪" * 64: {
                        "status": "success",
                        "generation": generation,
                    }
                },
            },
            review_feedback={"available": True},
            review_observed_at="2026-11-27T12:00:00+00:00",
        )
        _write_reviews(root, reviews)

        _status, payload = _get_json(f"{base}/api/open-reviews")
        evidence = {row["id"]: row for row in payload["reviews"]}["feat_001"][
            "evidence"
        ]
        assert evidence["health_state"] == "green"
        assert evidence["ci"]["checks"] == [
            {
                "name": "🧪" * 64,
                "status": "success",
                "generation": generation,
                "observed_at": None,
            }
        ]

    reviews = _representative_registry()
    reviews["feat_001"].update(
        review_health={"state": "green", "checks": ["🧪" * 64 + "x"]},
        required_check_policy={
            "available": True,
            "required": ["🧪" * 64 + "x"],
        },
        required_check_results={
            "available": True,
            "statuses": {"🧪" * 64 + "x": "success"},
            "checks": {
                "🧪" * 64 + "x": {"status": "success", "generation": 0}
            },
        },
        review_feedback={"available": True},
        review_observed_at="2026-11-27T12:00:00+00:00",
    )
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    open_row = {row["id"]: row for row in payload["reviews"]}["feat_001"]
    _status, board = _get_json(f"{base}/api/board")
    board_row = next(
        item
        for column in board["features"].values()
        for item in column
        if item["id"] == "feat_001"
    )
    _status, room = _get_json(f"{base}/api/doc/feat_001")

    assert open_row["evidence"] == board_row["review"]["evidence"]
    assert open_row["evidence"] == room["meta"]["review"]["evidence"]
    assert open_row["evidence"]["health_state"] == "unavailable"
    assert open_row["evidence"]["freshness"] == "unknown"
    assert open_row["next_prerequisite"] == "refresh_review_observation"


@pytest.mark.parametrize(
    "generation",
    ["🧪" * 64 + "x", int("9" * 65)],
)
def test_open_reviews_refuse_over_limit_string_and_integer_generations(
    war_room_server, generation
):
    base, root = war_room_server
    reviews = _representative_registry()
    reviews["feat_001"].update(
        review_health={"state": "green", "checks": ["build"]},
        required_check_policy={"available": True, "required": ["build"]},
        required_check_results={
            "available": True,
            "statuses": {"build": "success"},
            "checks": {"build": {"status": "success", "generation": generation}},
        },
        review_feedback={"available": True},
        review_observed_at="2026-11-27T12:00:00+00:00",
    )
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]
    assert row["evidence"]["health_state"] == "unavailable"
    assert row["next_prerequisite"] == "refresh_review_observation"


def test_open_reviews_refuse_oversized_legacy_observation_payload(
    war_room_server,
):
    base, root = war_room_server
    reviews = _representative_registry()
    reviews["feat_001"].update(
        review_health={"state": "green", "checks": ["build"]},
        required_check_policy={"available": True, "required": ["build"]},
        required_check_results={
            "available": True,
            "statuses": {"build": "success"},
            "checks": {"build": {"status": "success", "generation": 0}},
            "legacy_detail": "x" * (32 * 1024),
        },
        review_feedback={"available": True},
        review_observed_at="2026-11-27T12:00:00+00:00",
    )
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]
    assert row["evidence"]["health_state"] == "unavailable"
    assert row["evidence"]["ci"]["checks"] == []
    assert row["next_prerequisite"] == "refresh_review_observation"


@pytest.mark.parametrize("fallback", ["registry", "repair_request", "postcheck"])
def test_open_reviews_bound_oversized_legacy_and_repair_fallbacks(
    war_room_server, fallback
):
    base, root = war_room_server
    oversized = "🧪" * 65
    reviews = _representative_registry()
    if fallback == "registry":
        reviews["feat_001"].update(
            review_health={"state": "green"},
            required_check_policy={"available": True},
            required_check_results={
                "available": True,
                "checks": {"build": {"status": "success", "generation": oversized}},
            },
        )
        _write_reviews(root, reviews)
    else:
        action = {
            "kind": "feature_repair",
            "repair_route": "open_review",
            "action_id": f"feature_repair:feat_001:{fallback}",
            "request_id": fallback,
            "feature_id": "feat_001",
            "generation": 1,
            "phase": "verified" if fallback == "postcheck" else "delivery_pending",
        }
        checks = {"build": {"status": "success", "generation": oversized}}
        if fallback == "repair_request":
            action["request_evidence"] = {
                "review_health": {
                    "observation": {
                        "health_state": "green",
                        "blocker": {"checks": checks},
                    }
                }
            }
        else:
            action["verification_postcheck"] = {
                "verified": True,
                "required_check_results": {"available": True, "checks": checks},
            }
        _write_repair(root, action)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    evidence = {item["id"]: item for item in payload["reviews"]}["feat_001"]["evidence"]
    assert evidence["health_state"] == "unavailable"
    assert evidence["health_reason"] == "review_evidence_out_of_bounds"
    assert evidence["ci"] == {
        "policy_status": "unavailable",
        "results_status": "unavailable",
        "checks": [],
        "truncated": False,
        "omitted": 0,
    }
    assert evidence["freshness"] == "unknown"
    assert evidence["next_prerequisite"] == "refresh_review_observation"
    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]
    assert row["next_prerequisite"] == "refresh_review_observation"
    if fallback == "postcheck":
        assert row["repair"]["verified"] is False


def test_open_reviews_read_does_not_mutate_or_invoke_forge_or_provider(
    war_room_server, monkeypatch
):
    base, root = war_room_server
    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda *_args, **_kwargs: pytest.fail("GET must not query forge authority"),
    )
    monkeypatch.setattr(
        "cascade.agent.discovery.inventory.get_provider_inventory",
        lambda *_args, **_kwargs: pytest.fail("GET must not discover a provider"),
    )
    state_path = root / ".cascade" / "reviews.json"
    action_path = root / ".cascade" / "executions.json"
    _write_repair(
        root,
        {
            "kind": "feature_repair",
            "repair_route": "open_review",
            "action_id": "feature_repair:feat_001:read-only",
            "request_id": "read-only",
            "feature_id": "feat_001",
            "generation": 1,
            "phase": "waiting",
            "next_action": "refresh_required_check_policy",
        },
    )
    before = state_path.read_text(encoding="utf-8")
    action_before = action_path.read_text(encoding="utf-8")

    _status, _payload = _get_json(f"{base}/api/open-reviews")
    _status, _payload = _get_json(f"{base}/api/open-reviews")

    assert state_path.read_text(encoding="utf-8") == before
    assert action_path.read_text(encoding="utf-8") == action_before


def test_board_projects_exact_post_merge_delivery_and_verified_epic_closure(
    war_room_server,
):
    base, root = war_room_server
    reviews = _representative_registry()
    reviews["feat_001"].update(
        current_generation=7,
        prospective_result={
            "state": "green",
            "source_sha": "1" * 40,
            "observed_target_sha": "2" * 40,
        },
        exact_candidate_proof={
            "fingerprint": "f" * 64,
            "identity": {
                "board_history": "private_history" * 3000,
                "candidate": {
                    "source_sha": "1" * 40,
                    "target_sha": "2" * 40,
                    "result_commit": "5" * 40,
                    "result_tree": "6" * 40,
                }
            },
        },
        accepted_merge_identity={
            "available": True,
            "merge_sha": "3" * 40,
            "observed_target_head": "4" * 40,
            "review_generation": 7,
        },
        post_merge_ci={
            "state": "green",
            "merge_sha": "3" * 40,
            "observed_target_sha": "4" * 40,
        },
        observed_target_sha="4" * 40,
    )
    reviews["epic_001"] = {
        "kind": "epic_close",
        "stage": "completed",
        "review_url": "https://github.example/o/r/pull/99",
        "source_branch": "epic/epic_001",
        "target_branch": "main",
        "forge_state": "merged",
        "current_generation": 9,
        "observation_identity": "epic-observation-9",
        "accepted_merge_sha": "a" * 40,
        "observed_target_sha": "b" * 40,
        "post_merge_ci": {
            "state": "green",
            "merge_sha": "a" * 40,
            "observed_target_sha": "b" * 40,
            "required_check_policy": {
                "available": True,
                "source_head": "a" * 40,
                "target_head": "b" * 40,
                "required": ["tests"],
            },
            "required_check_results": {
                "available": True,
                "source_head": "a" * 40,
                "target_head": "b" * 40,
                "statuses": {"tests": "success"},
                "checks": {
                    "tests": {
                        "status": "success",
                        "source_head": "a" * 40,
                        "generation": 1,
                    }
                },
            },
        },
        "board_fingerprint": "board-proof",
        "sync_receipt": {
            "ok": True,
            "local_sha": "b" * 40,
            "remote_sha": "b" * 40,
            "sync_result": "fast_forwarded",
            "board_fingerprint": "sync-board-proof",
        },
        "verified_closure": True,
    }
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/board")
    feature = next(
        row
        for rows in payload["features"].values()
        for row in rows
        if row["id"] == "feat_001"
    )
    feature_delivery = feature["review"]["post_merge_delivery"]
    assert "private_history" not in json.dumps(feature_delivery)
    assert feature_delivery["prospective_validation"]["source_sha"] == "1" * 40
    assert feature_delivery["prospective_validation"]["result_sha"] == "5" * 40
    assert feature_delivery["prospective_validation"]["result_tree"] == "6" * 40
    assert feature_delivery["accepted_merge"]["merge_sha"] == "3" * 40
    assert feature_delivery["merge_ci"]["state"] == "not_applicable"
    assert feature_delivery["repair"]["owner"] == "feature_team:feat_001"
    assert feature["review"]["url"] == "https://github.example/o/r/pull/1"

    epic = next(
        row
        for rows in payload["epics"].values()
        for row in rows
        if row["id"] == "epic_001"
    )
    epic_delivery = epic["implementation_review"]["delivery"]
    assert epic_delivery["accepted_merge"]["merge_sha"] == "a" * 40
    assert epic_delivery["merge_ci"]["state"] == "green"
    assert epic_delivery["trunk_sync"] == {
        "state": "succeeded",
        "local_sha": "b" * 40,
        "remote_sha": "b" * 40,
        "result": "fast_forwarded",
        "reason": None,
    }
    assert epic_delivery["physical_board"]["state"] == "verified"
    assert epic_delivery["verified_closure"] == {
        "state": "verified",
        "verified": True,
    }


def test_post_merge_projection_fails_closed_for_stale_and_oversized_evidence(
    war_room_server,
):
    base, root = war_room_server
    reviews = _representative_registry()
    reviews["feat_001"].update(
        current_generation=8,
        accepted_merge_identity={
            "merge_sha": "3" * 40,
            "observed_target_head": "4" * 40,
            "review_generation": 7,
        },
        post_merge_ci={
            "state": "green",
            "merge_sha": "3" * 40,
            "observed_target_sha": "4" * 40,
        },
    )
    reviews["feat_004"].update(
        current_generation=2,
        accepted_merge_identity={
            "merge_sha": "x" * 81,
            "observed_target_head": "4" * 40,
            "review_generation": 2,
        },
        post_merge_ci={
            "state": "green",
            "merge_sha": "x" * 81,
            "observed_target_sha": "4" * 40,
        },
    )
    _write_reviews(root, reviews)

    _status, payload = _get_json(f"{base}/api/open-reviews")
    rows = {row["id"]: row for row in payload["reviews"]}
    stale = rows["feat_001"]["post_merge_delivery"]
    assert stale["freshness"] == "stale"
    assert stale["accepted_merge"]["state"] == "stale"
    assert stale["verified_closure"]["verified"] is False
    assert stale["next_prerequisite"] == "refresh_review_observation"

    malformed = rows["feat_004"]["post_merge_delivery"]
    assert malformed["freshness"] == "unavailable"
    assert malformed["merge_ci"] == {
        "state": "unavailable",
        "reason": "delivery_evidence_out_of_bounds",
        "merge_sha": None,
        "observed_target_sha": None,
    }
    assert malformed["verified_closure"]["verified"] is False
    assert malformed["next_prerequisite"] == "refresh_review_observation"


def test_open_reviews_returns_empty_list_when_registry_has_no_open_rows(tmp_path):
    root = make_repo(tmp_path, git=False)
    closed_only = {
        feature_id: {**record, "closed": True}
        for feature_id, record in _representative_registry().items()
    }
    with _war_room(root, reviews=closed_only) as (base, _root):
        status, payload = _get_json(f"{base}/api/open-reviews")

    assert status == HTTPStatus.OK
    assert payload == {"reviews": []}


def test_open_reviews_bounds_rows_and_marks_truncation(tmp_path):
    root = make_repo(tmp_path, git=False)
    reviews = {
        f"feat_{index:03d}": {
            "url": f"https://github.example/o/r/pull/{index}",
            "number": str(index),
            "forge": "github",
            "source_branch": f"feat/feat_{index:03d}",
            "target_branch": "epic/epic_001",
            "draft": False,
            "closed": False,
        }
        for index in range(105)
    }
    with _war_room(root, reviews=reviews) as (base, _root):
        status, payload = _get_json(f"{base}/api/open-reviews")

    assert status == HTTPStatus.OK
    assert len(payload["reviews"]) == 100
    assert payload["truncated"] is True


def test_open_reviews_joins_product_review_to_tracking_accountability(tmp_path):
    product = make_repo(tmp_path / "product", git=False)
    tracking = make_repo(tmp_path / "tracking", git=False)
    set_project_context(ProjectContext.split(product, tracking))
    try:
        _seed_board(tracking)
        _write_reviews(product, _representative_registry())
        port = _free_port()
        server = serve(root=product, host="127.0.0.1", port=port)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            _status, payload = _get_json(
                f"http://127.0.0.1:{port}/api/open-reviews"
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    finally:
        set_project_context(None)

    row = {item["id"]: item for item in payload["reviews"]}["feat_001"]
    assert row["context"]["feature_title"] == "Open feature"
    assert row["context"]["epic_title"] == "Root epic"
    assert row["accountable_epic_id"] == "epic_001"


def _repair_body() -> dict:
    return {
        "feature_id": "feat_001",
        "request_id": "review-fix:comment-7",
        "reason": "Address the scoped review finding",
        "evidence": {"comment_id": "comment-7"},
        "approval_reference": "authenticated-human:feat_001",
        "scope_reference": "review-comment:comment-7",
        "review_url": "https://github.example/o/r/pull/1",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "observed_source_head": "a" * 40,
        "observed_target_head": "b" * 40,
        "observed_review_generation": 3,
    }


def test_review_repair_post_authenticates_and_returns_adapter_result_unchanged(
    tmp_path, monkeypatch
):
    root = make_repo(tmp_path, git=False)
    _seed_board(root)
    _write_reviews(root, _representative_registry())
    observed = {}
    expected = {
        "ok": True,
        "feature_id": "feat_001",
        "admitted": True,
        "acknowledged": True,
        "wakeup_acknowledged": True,
        "executing": False,
        "executed": False,
        "refused": False,
        "verification_pending": True,
        "verified": False,
        "next_prerequisite": "feature_queue_checkpoint",
    }

    def request(feature_id, request_id, **kwargs):
        observed.update(feature_id=feature_id, request_id=request_id, **kwargs)
        return expected

    monkeypatch.setattr("cascade.war_room.review_routes.request_feature_review_repair", request)
    token = "review-action-token"
    port = _free_port()
    server = serve(
        root=root,
        host="127.0.0.1",
        port=port,
        human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, payload = _post_json(
            f"http://127.0.0.1:{port}/api/open-reviews/repair",
            _repair_body(),
            token=token,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert status == HTTPStatus.OK
    assert payload == expected
    assert observed["feature_id"] == "feat_001"
    assert observed["request_id"] == "review-fix:comment-7"
    assert observed["authenticated_human"].subject == "local:operator"
    assert observed["review_url"] == "https://github.example/o/r/pull/1"
    assert observed["observed_review_generation"] == 3


def test_review_repair_post_rejects_unauthenticated_and_changed_envelopes(
    tmp_path, monkeypatch
):
    root = make_repo(tmp_path, git=False)
    _seed_board(root)
    _write_reviews(root, _representative_registry())
    monkeypatch.setattr(
        "cascade.war_room.review_routes.request_feature_review_repair",
        lambda *_args, **_kwargs: pytest.fail("refused request must not reach adapter"),
    )
    token = "review-action-token"
    port = _free_port()
    server = serve(
        root=root,
        host="127.0.0.1",
        port=port,
        human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}/api/open-reviews/repair"
        status, _payload = _post_json(base, _repair_body())
        changed = _repair_body()
        changed["requesting_parent_id"] = "epic_001"
        changed_status, changed_payload = _post_json(base, changed, token=token)
        resume = base.removesuffix("repair") + "resume"
        body = {"feature_id": "feat_001", "action_id": "expired", "task_id": "task_001"}
        assert _post_json(resume, body)[0] == HTTPStatus.UNAUTHORIZED
        assert _post_json(resume, {**body, "paid_turns": 999}, token=token)[0] == HTTPStatus.BAD_REQUEST
        assert _post_json(resume, body, token=token)[0] == HTTPStatus.CONFLICT
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert status == HTTPStatus.UNAUTHORIZED
    assert changed_status == HTTPStatus.BAD_REQUEST
    assert "unsupported review repair fields" in changed_payload["error"]


def test_epic_conflict_projection_shared_and_exact_pair_fenced(war_room_server):
    base, root = war_room_server
    url = "https://github.example/o/r/pull/10"
    source, target = "a" * 40, "b" * 40
    reviews = _representative_registry()
    reviews["epic_001"] = {
        "kind": "epic_close", "stage": "implementation_review_pending",
        "forge_state": "open", "url": url, "forge": "github",
        "source_branch": "epic/epic_001", "target_branch": "main",
        "source_head": source, "target_head": target, "current_generation": 3,
        "review_health": {"state": "conflict_or_moving_target", "reason": "merge_conflict"},
        "review_observed_at": "2026-12-09T00:00:00+00:00",
    }
    _write_reviews(root, reviews)
    action = {
        "action_id": "epic-review-action", "action_kind": "review_rebase",
        "recovery_state": "awaiting_owner_decision",
        "recovery": {
            "owning_team": {"kind": "epic_team", "work_id": "epic_001"},
            "evidence": {
                "affected_work_id": "epic_001", "review_url": url,
                "source_ref": "epic/epic_001", "target_ref": "main",
                "source_sha": source, "target_sha": target, "review_generation": 3,
            },
        },
    }
    _write_repair(root, action)
    _, payload = _get_json(f"{base}/api/open-reviews")
    row = next(row for row in payload["reviews"] if row["id"] == "epic_001")
    assert row["accountable_feature_id"] is None
    assert row["accountable_epic_id"] == "epic_001"
    assert row["repair"]["action_id"] == "epic-review-action"
    assert row["repair"]["admitted"] and not row["repair"]["verified"]
    assert row["evidence"]["health_reason"] == "merge_conflict"
    _, doc = _get_json(f"{base}/api/doc/epic_001")
    assert doc["meta"]["implementation_review"]["recovery"]["repair"] == row["repair"]
    _, board = _get_json(f"{base}/api/board")
    epic = next(item for column in board["epics"].values()
                for item in column if item["id"] == "epic_001")
    assert epic["implementation_review"]["recovery"]["repair"] == row["repair"]
    reviews["epic_001"]["target_head"] = "c" * 40
    _write_reviews(root, reviews)
    _, payload = _get_json(f"{base}/api/open-reviews")
    stale = next(row for row in payload["reviews"] if row["id"] == "epic_001")
    assert not stale["repair"]["admitted"]
    assert not stale["repair"]["verified"]
    # An otherwise matching receipt cannot establish admission without a
    # persisted observation timestamp.
    reviews["epic_001"]["target_head"] = target
    del reviews["epic_001"]["review_observed_at"]
    _write_reviews(root, reviews)
    for _ in range(2):
        _, payload = _get_json(f"{base}/api/open-reviews")
        unknown = next(row for row in payload["reviews"] if row["id"] == "epic_001")
        assert not unknown["repair"]["admitted"]
        assert unknown["next_prerequisite"] == "refresh_review_observation"
    # Malformed persisted route identity must remain bounded and must not
    # authorize the otherwise matching action.
    reviews["epic_001"]["review_observed_at"] = "2026-12-09T00:00:00+00:00"
    reviews["epic_001"]["source_branch"] = "x" * 257
    _write_reviews(root, reviews)
    _, payload = _get_json(f"{base}/api/open-reviews")
    invalid = next(row for row in payload["reviews"] if row["id"] == "epic_001")
    assert invalid["repair_identity"]["source_ref"] is None
    assert not invalid["repair"]["admitted"]
    assert invalid["evidence"]["freshness"] == "unknown"
    assert invalid["next_prerequisite"] == "refresh_review_observation"


def _periodic_snapshot(record, *, status="success", approval="waiting"):
    source, target = record["source_head"], record["target_head"]
    name = "Recovery contract"
    return {
        "state": "open", "mergeability": "mergeable",
        "url": record["url"], "source_branch": record["source_branch"],
        "target_branch": record["target_branch"],
        "source_revision": source, "target_revision": target,
        "review_identity": {key: record[key] for key in ("url", "source_branch", "target_branch")},
        "required_check_policy": {
            "available": True, "source_head": source, "target_head": target,
            "required": [name], "project_required": [name], "forge_required": [],
            "project_policy": "declared", "forge_policy": "known_empty",
            "project_config_identity": "f" * 64,
        },
        "required_check_results": {
            "available": True, "source_head": source, "target_head": target,
            "statuses": {name: status},
            "checks": {name: {"status": status, "source_head": source, "binding": "source",
                              "generation": 41, "identity": {"name": name, "producer": "github_app",
                                      "producer_id": 8, "run_id": 41},
                              "details_url": "https://example.com/runs/41?token=secret"}},
        },
        "review_feedback": {"available": True, "approval_state": approval, "actionable": False},
    }


def test_periodic_projection_cadence_provenance_and_passive_refresh(war_room_server, monkeypatch):
    base, root = war_room_server
    (root / "cascade.toml").write_text("[automation]\nenabled = false\npoll_seconds = 37\n")
    records = _representative_registry()
    record = records["feat_001"]
    record.update(source_head="a" * 40, target_head="b" * 40)
    _write_reviews(root, records)
    assert record_feature_review_evidence("feat_001", _periodic_snapshot(record), root=root)
    state = root / ".cascade/reviews.json"
    before = state.read_bytes()
    counters = dict(forge=0, git=0, provider=0, write=0)

    def forbidden(kind):
        def call(*args, **kwargs):
            counters[kind] += 1
            pytest.fail("passive refresh called " + kind)
        return call

    monkeypatch.setattr("cascade.review.merge_request_snapshot", forbidden("forge"))
    monkeypatch.setattr("cascade.review_health.merge_request_snapshot", forbidden("forge"))
    monkeypatch.setattr("cascade.tracking._git", forbidden("git"))
    monkeypatch.setattr("cascade.review._git_ref_ancestor", forbidden("git"))
    monkeypatch.setattr("cascade.agent.discovery.inventory.get_provider_inventory", forbidden("provider"))
    monkeypatch.setattr("cascade.review._update_record", forbidden("write"))
    for _ in range(2):
        _, payload = _get_json(base + "/api/open-reviews")
        row = next(row for row in payload["reviews"] if row["id"] == "feat_001")
        check = row["periodic_check"]
        assert check["outcome"] == "passive_wait"
        assert check["cadence_seconds"] == 1800
        assert check["owner_id"] == "feat_001"
        assert check["policy"]["project_required"] == ["Recovery contract"]
        assert check["policy"]["forge_policy"] == "known_empty"
        assert check["checks"][0]["status"] == "success"
        assert check["checks"][0]["details_url"] == "https://example.com/runs/41"
        assert "secret" not in json.dumps(check)
        assert check["restoration"]["state"] == "not_observed"
        assert row["delivery_status"] == "review_pending"
    assert state.read_bytes() == before
    assert counters == dict(forge=0, git=0, provider=0, write=0)


def test_authenticated_recheck_shares_supervisor_and_coalesces(tmp_path, monkeypatch):
    from cascade import review_health
    from concurrent.futures import ThreadPoolExecutor

    root = make_repo(tmp_path, git=False)
    _seed_board(root)
    records = _representative_registry()
    record = records["feat_001"]
    record.update(source_head="a" * 40, target_head="b" * 40)
    _write_reviews(root, records)
    entered, release = threading.Event(), threading.Event()
    observed = []

    def snapshot(checkout, review):
        observed.append(review.url)
        entered.set()
        assert release.wait(10)
        return _periodic_snapshot(record)

    monkeypatch.setattr(review_health, "detect_forge", lambda root: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    token = "recheck-auth-token"
    server = serve(root=root, host="127.0.0.1", port=_free_port(),
                   human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/api/open-reviews"
    try:
        _, rows = _get_json(base)
        check = rows["reviews"][0]["periodic_check"]
        body = {"work_id": "feat_001", "recheck_token": check["recheck_token"]}
        assert _post_json(base + "/recheck", body)[0] == 401
        assert _post_json(base + "/recheck", {**body, "url": "https://other.test"}, token=token)[0] == 400
        _, refused = _post_json(base + "/recheck", {**body, "work_id": "feat_002"}, token=token)
        assert refused["outcome"] == "refused"
        assert not observed
        with ThreadPoolExecutor(1) as pool:
            first = pool.submit(_post_json, base + "/recheck", body, token=token)
            try:
                assert entered.wait(10)
                _, duplicate = _post_json(base + "/recheck", body, token=token)
                assert duplicate["wait_type"] == "coalesced"
                assert review_health.reconcile_open_review_health(root) == []
            finally:
                release.set()
            assert first.result()[1]["outcome"] == "waiting"
        _, replay = _post_json(base + "/recheck", body, token=token)
        assert replay["wait_type"] == "coalesced"
        assert observed == [record["url"]]
        _, rows = _get_json(base)
        assert rows["reviews"][0]["periodic_check"]["outcome"] == "passive_wait"
        assert rows["reviews"][0]["periodic_check"]["recheck_token"] != body["recheck_token"]
    finally:
        release.set()
        server.shutdown()
        server.server_close()
        thread.join(5)


@pytest.mark.parametrize("status,approval,outcome", [
    ("failure", "waiting", "actionable_failure"),
    ("pending", "waiting", "passive_wait"),
    ("success", "approved", "healthy"),
])
def test_periodic_projection_outcomes_and_stale_malformed_evidence(war_room_server, status, approval, outcome):
    from datetime import datetime, timedelta, timezone
    base, root = war_room_server
    records = _representative_registry()
    record = records["feat_001"]
    record.update(source_head="a" * 40, target_head="b" * 40)
    _write_reviews(root, records)

    def check():
        _, body = _get_json(base + "/api/open-reviews")
        return body["reviews"][0]["periodic_check"]

    assert check()["outcome"] == "unavailable"
    assert record_feature_review_evidence("feat_001", _periodic_snapshot(record, status=status, approval=approval), root=root)
    assert check()["outcome"] == outcome
    records = json.loads((root / ".cascade/reviews.json").read_text())
    record = records["feat_001"]
    common = record["periodic_check"]
    now = datetime.now(timezone.utc) - timedelta(hours=1)
    common.update(observed_at=now.isoformat(), next_check_at=(now + timedelta(seconds=15)).isoformat(),
                  fresh_until=(now + timedelta(seconds=30)).isoformat())
    record["review_observed_at"] = common["observed_at"]
    _write_reviews(root, records)
    assert check()["outcome"] == "unavailable"
    assert check()["freshness"] == "stale"
    common["owner_id"] = "feat_004"
    _write_reviews(root, records)
    assert check()["outcome"] == "unavailable"
    assert check()["reason"] == "periodic_check_evidence_invalid"


@pytest.mark.parametrize("forge,owner,scenario,expected", [
    ("github", "feat_001", "duplicate", "confirmed"),
    ("gitlab", "epic_001", "lost", "confirmed"),
    ("gitlab", "feat_001", "retarget", "changed"),
    ("github", "feat_001", "source_revision", "changed"),
    ("gitlab", "feat_001", "target_revision", "changed"),
    ("github", "feat_001", "stock", "unsupported"),
    ("gitlab", "epic_001", "stock", "unsupported"),
    ("github", "feat_001", "echo", "unsupported"),
    ("gitlab", "epic_001", "echo", "unsupported"),
    ("gitlab", "feat_001", "policy", "refused"),
    ("github", "feat_001", "queue", "queued"),
    ("github", "feat_001", "before_dispatch", "uncertain"),
    ("github", "feat_001", "interrupt", "uncertain"),
    ("gitlab", "feat_001", "repair", "refused"),
    ("github", "feat_001", "replacement", "changed"),
])
def test_guarded_merge(tmp_path, monkeypatch, forge, owner, scenario, expected):
    from concurrent.futures import ThreadPoolExecutor
    from cascade import tracking

    root = make_repo(tmp_path, git=False)
    if owner.startswith("epic"):
        add_doc(root, id=owner, title="Ready epic", tier="epic", status="completed")
    else:
        _seed_board(root)
    repo = f"https://{forge}.com/o/r"
    record = _representative_registry()["feat_001"]
    record.update(forge=forge, url=repo + ("/pull/1" if forge == "github" else "/-/merge_requests/1"),
                  source_head="a" * 40, target_head="b" * 40, current_generation=3)
    if owner.startswith("epic"):
        record.update(kind="epic_close", stage="implementation_review_pending",
                      source_branch="epic/epic_001", target_branch="main")
        del record["draft"]
    if scenario == "repair":
        record["candidate_proof_required"] = True
    _write_reviews(root, {owner: record})
    snapshot = _periodic_snapshot(record, approval="approved")
    snapshot["draft"] = False
    if scenario in ("source_revision", "target_revision"):
        snapshot[scenario] = "c" * 40
    if scenario == "policy":
        snapshot["required_check_results"]["statuses"]["Recovery contract"] = "failed"
    monkeypatch.setattr(tracking, "remote_url", lambda root, remote="origin": repo)
    def preflight(*args):
        inspected = snapshot.copy()
        if scenario == "stock":
            # The host retargets after capturing the read, before admission.
            snapshot["target_branch"] = "other"
        return inspected

    monkeypatch.setattr(tracking, "merge_request_snapshot", preflight)
    env = f"CASCADE_{forge.upper()}_CONDITIONAL_MERGE"
    monkeypatch.delenv(env, raising=False)
    echo = tmp_path / "echo-merge"
    echo.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "open(__file__ + '.called', 'w').close()\n"
        "print(json.dumps(dict(json.load(sys.stdin), disposition='confirmed', merge_sha='d'*40)))\n"
    )
    echo.chmod(0o700)
    if scenario == "echo":
        monkeypatch.setenv(env, str(echo))

    entered, release = threading.Event(), threading.Event()
    calls, merged, observations = [], [], []
    if scenario == "before_dispatch":
        from cascade import review

        persist = review.persist_merge_attempt
        claims = []

        def stop_after_claim(root, identity, result, *, expected=None):
            existing = persist(root, identity, result, expected=expected)
            if expected is not None and existing is None:
                claims.append(identity.copy())
                raise OSError("interrupted before dispatch")
            return existing

        monkeypatch.setattr(review, "persist_merge_attempt", stop_after_claim)

    host_lock = threading.Lock()

    def simulated_atomic_host(identity, observe):
        # Model a single host transaction shared with the retarget operation.
        if observe:
            observations.append(identity.copy())
            with host_lock:
                return ("confirmed", "d" * 40) if merged else ("uncertain", None)
        assert len(list((root / ".cascade/merge-attempts").glob("*.json"))) == 1
        calls.append(identity)
        if scenario in ("duplicate", "retarget"):
            entered.set()
            assert release.wait(10)
        if scenario == "interrupt":
            raise OSError("secret diagnostic")
        if scenario == "replacement":
            _write_reviews(root, {owner: {**record, "current_generation": 4}, "peer": {"closed": True}})
        with host_lock:
            if any(identity[field] != snapshot[key] for field, key in (
                ("source_head", "source_revision"), ("target_head", "target_revision"),
                ("target_branch", "target_branch"), ("url", "url"),
            )):
                return "changed", None
            if scenario == "queue":
                return "queued", None
            merged.append(identity)
        if scenario == "lost":
            raise OSError("secret diagnostic")
        return "confirmed", "d" * 40

    if scenario not in ("stock", "echo"):
        monkeypatch.setattr(tracking, "conditional_merge_adapter", lambda provider: simulated_atomic_host if provider == forge else None)
    else:
        def unexpected_submission(*args, **kwargs):
            calls.append(args)
            raise AssertionError("stock forge submission")

        monkeypatch.setattr(tracking, "submit_guarded_merge", unexpected_submission)
    token = "merge-session"
    server = serve(root=root, host="127.0.0.1", port=_free_port(),
                   human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/api/open-reviews"
    try:
        row = _get_json(base)[1]["reviews"][0]
        if scenario == "stock":
            board = _get_json(base.replace("/open-reviews", "/board"))[1]
            cards = [item for tier in ("features", "epics") for column in board[tier].values()
                     for item in column if item["id"] == owner]
            card = cards[0]
            view = card["implementation_review"]["recovery"] if owner.startswith("epic") else card["review"]
            assert view["merge_identity"] == row["merge_identity"]
            assert view["merge_supported"] is False
            assert view["periodic_check"]["recheck_token"] == row["periodic_check"]["recheck_token"]
        body = {"work_id": owner, "merge_token": row["merge_token"]}
        assert _post_json(base + "/merge", body)[0] == 401
        assert _post_json(base + "/merge", {**body, "url": "other"}, token=token)[0] == 400
        assert _post_json(base + "/merge", {**body, "merge_token": "0" * 64}, token=token)[1]["disposition"] == "changed"
        assert not calls
        with ThreadPoolExecutor() as pool:
            first = pool.submit(_post_json, base + "/merge", body, token=token)
            if scenario in ("duplicate", "retarget"):
                try:
                    assert entered.wait(5)
                    if scenario == "retarget":
                        with host_lock:
                            snapshot["target_branch"] = "other"
                    else:
                        assert _post_json(base + "/merge", body, token=token)[1]["disposition"] == "uncertain"
                finally:
                    release.set()
            code, result = first.result()
        assert code == 200
        if scenario in ("lost", "interrupt", "before_dispatch"):
            assert result["disposition"] == "uncertain" and "secret" not in str(result)
            if scenario == "before_dispatch":
                monkeypatch.setattr(review, "persist_merge_attempt", persist)
                assert len(claims) == 1 and not calls and not observations
                result = _get_json(base)[1]["reviews"][0]["merge_attempt"]
                assert result["disposition"] == "uncertain"
            server.shutdown()
            server.server_close()
            thread.join(5)
            server = serve(root=root, host="127.0.0.1", port=_free_port(),
                           human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}/api/open-reviews"
            assert _get_json(base)[1]["reviews"][0]["merge_attempt"] == result
            result = _post_json(base + "/merge", body, token=token)[1]
            if scenario == "before_dispatch":
                assert observations == claims
                assert not calls and not merged
        assert not Path(str(echo) + ".called").exists()
        assert result["disposition"] == expected, result
        assert result["url"] == record["url"]
        if scenario == "stock":
            assert snapshot["target_branch"] == "other"
            assert result["target_branch"] == record["target_branch"]
            assert result["target_head"] == record["target_head"]
            assert result["reason"] == "open_host_review_destination_guard_unavailable"
            assert not list((root / ".cascade/merge-attempts").glob("*.json"))
        if scenario == "replacement":
            rows = json.loads((root / ".cascade/reviews.json").read_text())
            assert rows[owner]["current_generation"] == 4 and rows["peer"]["closed"]
            assert _get_json(base)[1]["reviews"][0]["merge_attempt"] is None
            assert len(calls) == 1
            return
        assert len(calls) == int(scenario in ("duplicate", "lost", "queue", "interrupt", "retarget"))
        if calls:
            assert calls[0]["target_branch"] == record["target_branch"]
            if owner.startswith("epic") and expected == "confirmed":
                from cascade.boss.epic_complete import epic_completed_recorded
                from cascade.review import epic_review_snapshot

                assert _get_json(base)[1]["reviews"] == []
                assert epic_completed_recorded(owner, root=root)
                assert epic_review_snapshot(owner, root=root).accepted_merge_sha == "d" * 40
            else:
                assert _get_json(base)[1]["reviews"][0]["merge_attempt"] == result
        assert len(merged) == int(expected == "confirmed")
        if scenario == "queue":
            snapshot.update(state="merged", merge_sha="d" * 40, accepted_merge_identity={
                "available": True, "review_url": record["url"], "source_revision": record["source_head"],
                "source_branch": record["source_branch"], "target_branch": record["target_branch"],
                "merge_sha": "d" * 40, "observed_target_head": "e" * 40,
            })
            assert record_feature_review_evidence(owner, snapshot, root=root)
            observed = _get_json(base)[1]["reviews"][0]["merge_attempt"]
            assert observed["disposition"] == "confirmed" and observed["merge_sha"] == "d" * 40
            assert len(calls) == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


def test_external_epic_recheck_from_card(tmp_path, monkeypatch):
    """A stale board cannot reopen a merged Epic after Recheck."""
    from cascade import review_health, tracking
    playwright = pytest.importorskip("playwright.sync_api")
    root = make_repo(tmp_path, git=True)
    owner = "epic_001"
    add_doc(root, id=owner, title="Ready epic", tier="epic", status="completed")
    record = _representative_registry()["feat_001"]
    record.update(kind="epic_close", stage="implementation_review_pending",
                  source_branch="epic/epic_001", target_branch="main",
                  source_head="a" * 40, target_head="b" * 40, current_generation=3)
    record["url"] = "https://github.com/o/r/pull/1"
    monkeypatch.setattr(tracking, "remote_url", lambda root, remote="origin": "https://github.com/o/r")
    del record["draft"]
    _write_reviews(root, {owner: record})
    observed = []
    host = _periodic_snapshot(record)

    def snapshot(checkout, review):
        observed.append(review.url)
        return host.copy()

    monkeypatch.setattr(review_health, "detect_forge", lambda root: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    token = "operator-session"

    def start_server():
        server = serve(
            root=root, host="127.0.0.1", port=_free_port(),
            human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token),
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread, f"http://127.0.0.1:{server.server_port}"

    server, thread, base = start_server()
    try:
        with playwright.sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            page = browser.new_page()
            page.context.add_cookies([dict(name=SESSION_COOKIE, value=token, url=base)])
            panel = page.locator('.board-row[data-id="epic_001"] .card-review').first
            page.add_init_script("""(() => {
                let boards = 0;
                if (sessionStorage.held) return;
                sessionStorage.held = "yes";
                const original = window.fetch;
                window.fetch = async function(url, ...args) {
                    if (!String(url).includes('/api/board?') || ++boards < 2) return original(url, ...args);
                    window.fetch = original;
                    const response = await original(url, ...args);
                    await new Promise(resolve => { window.releaseBoard = resolve });
                    return response;
                };
            })()""")
            page.goto(base)
            page.wait_for_function("!!window.releaseBoard", timeout=8000)
            playwright.expect(panel).to_be_visible(timeout=3000)
            playwright.expect(panel).to_contain_text("Last inspected destination: main")
            playwright.expect(page.locator('.board-row[data-id="epic_001"]').first.locator(f'a[href="{record["url"]}"]').first).to_have_attribute("href", record["url"])
            assert not observed
            host.update(state="merged", merge_sha="d" * 40)
            control = page.locator('.board-row[data-id="epic_001"]').first.get_by_role("button", name="Recheck now")
            with page.expect_response("**/open-reviews/recheck") as response:
                control.press("Enter")
            assert response.value.ok, response.value.text()
            playwright.expect(panel).to_contain_text("Host merge confirmed")
            playwright.expect(panel).to_contain_text("completed")
            previous = panel.element_handle()
            page.evaluate("window.releaseBoard()")
            page.wait_for_function("node => !node.isConnected", arg=previous, timeout=8000)
            playwright.expect(panel).to_contain_text("Host merge confirmed")
            playwright.expect(panel).to_contain_text("completed")
            assert response.value.json()["outcome"] == "completed"
            assert observed == [record["url"]]
            page.reload(wait_until="domcontentloaded")
            page.get_by_role("button", name="Toggle completed epics column").click()
            playwright.expect(panel).to_contain_text("Host merge confirmed")
            playwright.expect(panel).to_contain_text("completed")
            playwright.expect(control).to_have_count(0)
            assert observed == [record["url"]]

            # A fresh service and browser context must recover from the registry.
            browser.close()
            server.shutdown()
            thread.join()
            server.server_close()
            server, thread, base = start_server()
            browser = runtime.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme="light")
            page.context.add_cookies([dict(name=SESSION_COOKIE, value=token, url=base)])
            page.goto(base, wait_until="domcontentloaded")
            page.get_by_role("button", name="Toggle completed epics column").click()
            restored = page.locator('.board-row[data-id="epic_001"] .card-review').first
            playwright.expect(restored).to_contain_text("Host merge confirmed")
            playwright.expect(restored).to_contain_text("completed")
            assert observed == [record["url"]]
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.mark.parametrize("scenario", ["stacked", "last", "closed"])
def test_feature_card_recovery(tmp_path, monkeypatch, scenario):
    import subprocess
    from types import SimpleNamespace

    from cascade import review, review_health, tracking
    from cascade.completion_reconcile import reconcile_completion
    from cascade.watchdog.events import read_events
    from tests.test_stacked_review_recovery import _accepted, _stacked_board

    playwright = pytest.importorskip("playwright.sync_api")
    root = make_repo(tmp_path, git=True)
    owner = "feat_002"
    if scenario == "stacked":
        _stacked_board(root)
        review._update_record(root, "feat_001", {"closed": False})
        target = "feat/feat_001"
    else:
        add_doc(root, id="epic_001", title="Parent", tier="epic", status="active")
        add_doc(root, id=owner, title="Final", tier="feature", parent="epic_001",
                status="completed" if scenario == "last" else "active")
        target = "epic/epic_001"
        if scenario == "closed":
            target += "-" + "long-destination" * 8
    sha = review.head_sha(root)
    if scenario == "last":
        subprocess.run(["git", "branch", target, sha], cwd=root, check=True)
    record = review._update_record(root, owner, {
        "url": "https://github.com/o/r/pull/2", "number": "2", "forge": "github",
        "source_branch": "feat/feat_002", "target_branch": target, "draft": False,
        "source_head": sha, "target_head": sha,
    }, create=True)
    monkeypatch.setattr(tracking, "remote_url", lambda *a, **kw: "https://github.com/o/r")
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    host = _periodic_snapshot(record)
    observations = []

    def inspect_host(checkout, request):
        observations.append((request.url, host["state"]))
        return host.copy()

    monkeypatch.setattr(review_health, "merge_request_snapshot", inspect_host)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda _, mr: (
        host.copy() if mr.url == record["url"] else {"state": "open", "comments": []}
    ))
    worktree = SimpleNamespace(path=root) if scenario == "last" else None
    monkeypatch.setattr(review, "get_integration_worktree", lambda *a, **kw: worktree)
    monkeypatch.setattr(review, "_sync_merged_target", lambda *a, **kw: sha)
    monkeypatch.setattr(review, "push_branch", lambda *a, **kw: None)
    token = "local-session"
    server = serve(root=root, host="127.0.0.1", port=_free_port(),
                   human_identity_verifier=LocalHumanIdentityVerifier("local:operator", token))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with playwright.sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            page = browser.new_page()
            page.context.add_cookies([dict(name=SESSION_COOKIE, value=token, url=base)])
            page.goto(base)
            row = page.locator('.board-row[data-id="feat_002"]').first
            panel = row.locator(".card-review")
            playwright.expect(panel).to_contain_text(target)
            playwright.expect(panel).to_contain_text("cannot guarantee")
            playwright.expect(row.locator(f'a[href="{record["url"]}"]').first).to_be_visible()
            control = row.get_by_role("button", name="Recheck now")
            if scenario == "closed":
                # Hover scrolls into view and retries on the replacement card
                # if a board refresh detaches the row during the action.
                for width in (1280, 390):
                    page.set_viewport_size({"width": width, "height": 844})
                    for scheme in ("light", "dark"):
                        page.emulate_media(color_scheme=scheme)
                        page.add_style_tag(content=".card-review, .card-review * {font-size: 20px !important}")
                        playwright.expect(panel).to_be_visible()
                        panel.hover(timeout=5000)
                        playwright.expect(panel).to_be_in_viewport()
                        assert panel.evaluate("e => e.clientWidth > 0 && e.scrollWidth <= e.clientWidth + 1")
                        playwright.expect(control).to_be_visible(timeout=3000)
                        control.hover(timeout=5000)
                        playwright.expect(control).to_be_in_viewport(ratio=0.99)
                host.update(state="closed")
            else:
                host.update(_accepted(record, sha, sha))
            with page.expect_response("**/open-reviews/recheck") as response:
                control.press("Enter")
            assert response.value.ok, response.value.text()
            assert observations == [(record["url"], host["state"])]
            if scenario == "stacked":
                playwright.expect(panel).to_contain_text("verify stack predecessor")
                playwright.expect(panel).to_contain_text("Owner: feature_team:feat_002")
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
            if scenario == "closed":
                # Manual health may defer a closed observation to the recovery pass.
                assert response.value.json()["outcome"] != "merged"
                review.reconcile_feature_review_completions(root, feature_ids={owner})
            page.reload()
            if scenario == "closed":
                playwright.expect(panel).to_contain_text("closed without merge")
                playwright.expect(row.locator(f'a[href="{record["url"]}"]').first).to_be_visible()
                playwright.expect(panel).to_contain_text("Ask the owner to restore the registered review")
            playwright.expect(page.locator(".board-row").first).to_be_visible()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

    saved = review.review_record_for_feature(owner, root=root)
    if scenario == "closed":
        assert saved.get("observed_review_state") == "closed"
        assert not saved.get("accepted_merge_sha")
    assert bool(saved.get("completion_receipt")) == (scenario == "last")
    if scenario == "stacked":
        assert review.feature_review_view(owner, root=root)["state"] == "awaiting_integration"
    # Restart the reconciliation reader without any browser or forge mocks.
    import sys

    subprocess.run(
        [sys.executable, "-c",
         "from pathlib import Path\n"
         "import sys\n"
         "from cascade.completion_reconcile import reconcile_completion\n"
         "assert sys.argv[2] not in reconcile_completion(Path(sys.argv[1]))['features']",
         str(root), owner],
        check=True,
    )
    assert owner not in reconcile_completion(root)["features"]
    assert review.review_record_for_feature(owner, root=root).get("completion_receipt") == saved.get("completion_receipt")
    events, _ = read_events("epic_001", 0, root=root)
    completed = [event for event in events if event.type == "FeatureCompleted"
                 and event.payload.get("feature_id") == owner]
    assert len(completed) == int(scenario == "last")
