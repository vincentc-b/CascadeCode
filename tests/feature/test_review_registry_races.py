"""Concurrent review polling must preserve durable lifecycle decisions."""

from __future__ import annotations

import json
import threading
from pathlib import Path

import cascade.review as review
from tests.support import make_repo


def _record(feature_id: str) -> dict[str, object]:
    return {
        "url": f"https://github.example/org/repo/pull/{feature_id}",
        "number": "1",
        "forge": "github",
        "source_branch": f"feat/{feature_id}",
        "target_branch": "epic/epic_001",
        "draft": False,
        "seen_comments": [],
        "toast_notified": True,
    }


def test_stale_review_poll_preserves_parallel_close_retarget_and_new_review(
    tmp_path: Path, monkeypatch
) -> None:
    root = make_repo(tmp_path, git=False)
    state_path = root / ".cascade" / "reviews.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({"feat_001": _record("feat_001")}), encoding="utf-8")
    monkeypatch.setattr(review, "locate_trunk", lambda value: Path(value))
    monkeypatch.setattr(review, "get_integration_worktree", lambda *_args: None)

    polling = threading.Event()
    release = threading.Event()
    errors: list[BaseException] = []

    def snapshot(_root, _mr):
        if threading.current_thread().name == "stale-review-poll":
            polling.set()
            assert release.wait(5)
            return {"state": "open", "comments": [{"id": "comment-1", "body": "Please check this."}]}
        raise AssertionError("only the stale poll should query the forge")

    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)

    def poll() -> None:
        try:
            review.poll_feature_reviews(root)
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=poll, name="stale-review-poll")
    thread.start()
    try:
        assert polling.wait(5)
        assert review._update_record(root, "feat_001", {"target_branch": "epic/epic_002"})
        # Establish the competing durable writes through the real registry
        # lock. This race exercises persistence, independent of the full
        # accepted-merge proof and closeout workflow.
        assert review._update_record(root, "feat_001", {"closed": True})
        assert review._update_record(root, "feat_002", _record("feat_002"), create=True)
    finally:
        release.set()
        thread.join(timeout=5)

    assert not thread.is_alive()
    assert errors == []
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["feat_001"]["closed"] is True
    assert state["feat_001"]["target_branch"] == "epic/epic_002"
    assert state["feat_001"]["seen_comments"] == ["comment-1"]
    assert "feat_002" in state


def test_poll_projects_forge_disposition_when_review_head_changed(tmp_path, monkeypatch):
    root = make_repo(tmp_path, git=False)
    feature_id = "feat_001"
    record = {**_record(feature_id), "source_head": "a" * 40, "closed": False}
    state_path = root / ".cascade" / "reviews.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps({feature_id: record}), encoding="utf-8")
    snapshot = {
        **{k: record[k] for k in ("url", "source_branch", "target_branch")},
        "source_revision": "b" * 40,
        "merge_sha": "c" * 40,
        "state": "merged",
    }
    monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: snapshot)
    monkeypatch.setattr(review, "get_integration_worktree", lambda *_: None)
    review.poll_feature_reviews(root)
    view = review.feature_review_view(feature_id, root=root)
    assert view["state"] == "awaiting_closeout"
    assert view["delivery_status"] == "merge_verification_pending"
    assert not review.feature_delivery_satisfies_integration(view["delivery"])
    assert review.list_open_reviews(root=root) == []
    stored = review.review_record_for_feature(feature_id, root=root)
    assert stored["source_head"] == record["source_head"]
    assert not stored["closed"]
    assert not stored.get("forge_acceptance")

    for remote_state, expected_view in (("closed", "closed_unmerged"), ("open", "awaiting_review")):
        snapshot["state"] = remote_state
        review.poll_feature_reviews(root)
        assert review.feature_review_view(feature_id, root=root)["state"] == expected_view
        assert bool(review.list_open_reviews(root=root)) == (remote_state == "open")
