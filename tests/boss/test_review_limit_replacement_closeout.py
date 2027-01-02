from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cascade.board.errors import GitError
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.boss.rollup import _all_child_tasks_completed, try_complete_feature
from cascade.cancellation import cancel_work_item
from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication
from cascade.watchdog.events import append_event
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import (
    IntegrationWorktree,
    refresh_merged_board,
    save_registry,
)
from tests.support import add_doc, commit_board, make_repo
from tests.test_cancellation_feedback import choose


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()


def _event(root: Path, type_: str, payload: dict[str, object]) -> None:
    append_event(
        "feat_001",
        Event(
            type=type_,
            ts=datetime.now(timezone.utc),
            payload=payload,
            dest="feat_001",
        ),
        root=root,
    )


def _review_limit_feature(
    tmp_path: Path,
    *,
    missing: bool = False,
    mismatched: bool = False,
    incomplete: bool = False,
    forged: bool = False,
    operator_retirement: bool = False,
    invalid_operator_feedback: bool = False,
    normalized_history: str | None = None,
) -> Path:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=[
            "task_001",
            "task_002",
            *(["task_004"] if operator_retirement else []),
        ],
    )
    child = add_doc(
        root,
        id="task_001",
        title="Original",
        tier="task",
        status="cancelled",
        parent="feat_001",
    )
    replacement_id = "task_003" if mismatched else "task_002"
    child.meta.cancellation_reason = (
        f"Feature requested replacement by {replacement_id}. Review feedback."
    )
    child.meta.cancelled_at = datetime.now(timezone.utc)
    child.meta.cancellation_request_id = f"task-review:{replacement_id}"
    child.meta.cancellation_step = "complete"
    write_doc(child, root=root)
    add_doc(
        root,
        id="task_002",
        title="Replacement",
        tier="task",
        status="active",
        parent="feat_001",
    )
    if operator_retirement:
        add_doc(
            root,
            id="task_004",
            title="Operator retired",
            tier="task",
            status="active",
            parent="feat_001",
        )
    commit_board(root, "review replacement base")

    branch = _git(root, "branch", "--show-current")
    base = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-b", "task/task_002")
    root.joinpath("replacement.txt").write_text("delivered\n", encoding="utf-8")
    _git(root, "add", "replacement.txt")
    _git(root, "commit", "-m", "replacement delivery")
    source = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", branch)
    _git(root, "merge", "--no-ff", "task/task_002", "-m", "merge replacement")
    merge = _git(root, "rev-parse", "HEAD")
    if normalized_history is not None:
        normalized = _git(
            root,
            "commit-tree",
            f"{merge}^{{tree}}",
            "-p",
            base,
            "-m",
            "normalized replacement",
            "-m",
            "Cascade-Task: task_002",
        )
        _git(root, "reset", "--hard", normalized)
        if normalized_history == "removed":
            _git(root, "reset", "--hard", base)
        elif normalized_history == "different":
            root.joinpath("replacement.txt").write_text("different\n", encoding="utf-8")
            _git(root, "add", "replacement.txt")
            _git(
                root, "commit", "--amend", "-m", "normalized replacement",
                "-m", "Cascade-Task: task_002",
            )
        elif normalized_history == "reverted":
            _git(root, "revert", "--no-edit", normalized)
        elif normalized_history != "retained":
            raise AssertionError(normalized_history)
    if not incomplete:
        move_doc("task_002", "completed", root=root)

    _event(root, "TaskReviewRequested", {
        "feature_id": "feat_001",
        "task_id": "task_001",
        "round": 2,
        "limit": 2,
        "evidence": {
            "task_id": "task_001",
            "feature_base_sha": base,
            "deliverable_sha": source,
        },
    })
    _event(root, "TasksMinted", {
        "feature_id": "feat_001", "task_ids": ["task_002"],
    })
    if not missing:
        _event(root, "TaskReviewRequested", {
            "feature_id": "feat_001",
            "task_id": "task_002",
            "round": 0,
            "limit": 2,
            "evidence": {
                "task_id": "task_002",
                "feature_base_sha": base,
                "deliverable_sha": source,
            },
        })
    _event(root, "TaskMerged", {
        "task_id": "task_002",
        "branch": "task/task_002",
        "merge_sha": base if forged else merge,
        "target_branch": "feat/feat_001",
    })
    if operator_retirement:
        cancel_work_item("task_004", "Operator reduced the scope", root=root)
        choose(root, "feat_001", "task_004", "continue_reduced_scope")
        if invalid_operator_feedback:
            parent = read_doc("feat_001", root=root)
            parent.meta.cancellation_feedback[0].decision_ref = "forged"
            write_doc(parent, root=root)
    return root


def _publication_review_limit_feature(
    tmp_path: Path, *, reverted: bool = False, operator_retirement: bool = False,
) -> tuple[Path, Path]:
    """Build the automatic replacement in a registered Feature owner."""
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    commit_board(root, "publication trunk")
    feature_base = _git(root, "rev-parse", "HEAD")
    owner = root / ".cascade" / "worktrees" / "feat_feat_001"
    _git(root, "worktree", "add", "-b", "feat/feat_001", str(owner), feature_base)
    save_registry(root, [IntegrationWorktree(
        kind="feature",
        work_id="feat_001",
        branch="feat/feat_001",
        path=owner,
        base_sha=feature_base,
    )])

    add_doc(
        owner,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=[
            "task_001", "task_002", *(["task_004"] if operator_retirement else []),
        ],
    )
    original = add_doc(
        owner,
        id="task_001",
        title="Original",
        tier="task",
        status="cancelled",
        parent="feat_001",
    )
    original.meta.cancellation_reason = (
        "Feature requested replacement by task_002. Review feedback."
    )
    original.meta.cancelled_at = datetime.now(timezone.utc)
    original.meta.cancellation_request_id = "task-review:task_002"
    original.meta.cancellation_step = "complete"
    write_doc(original, root=owner)
    add_doc(
        owner,
        id="task_002",
        title="Replacement",
        tier="task",
        status="active",
        parent="feat_001",
    )
    if operator_retirement:
        add_doc(
            owner,
            id="task_004",
            title="Operator retired",
            tier="task",
            status="active",
            parent="feat_001",
        )
    commit_board(owner, "review replacement base")
    base = _git(owner, "rev-parse", "HEAD")

    task_owner = root / ".cascade" / "worktrees" / "task_task_002"
    _git(root, "worktree", "add", "-b", "task/task_002", str(task_owner), base)
    task_owner.joinpath("replacement.txt").write_text("delivered\n", encoding="utf-8")
    _git(task_owner, "add", "replacement.txt")
    _git(
        task_owner,
        "commit",
        "-m",
        "replacement delivery",
        "-m",
        "Cascade-Task: task_002",
    )
    source = _git(task_owner, "rev-parse", "HEAD")
    _git(owner, "merge", "--no-ff", "task/task_002", "-m", "merge replacement")
    merge = _git(owner, "rev-parse", "HEAD")
    if reverted:
        _git(owner, "revert", "-m", "1", "--no-edit", merge)
    move_doc("task_002", "completed", root=owner)
    commit_board(owner, "complete replacement lifecycle")

    _event(root, "TaskReviewRequested", {
        "feature_id": "feat_001",
        "task_id": "task_001",
        "round": 2,
        "limit": 2,
        "evidence": {"task_id": "task_001", "feature_base_sha": base, "deliverable_sha": source},
    })
    _event(root, "TasksMinted", {"feature_id": "feat_001", "task_ids": ["task_002"]})
    _event(root, "TaskReviewRequested", {
        "feature_id": "feat_001",
        "task_id": "task_002",
        "round": 0,
        "limit": 2,
        "evidence": {"task_id": "task_002", "feature_base_sha": base, "deliverable_sha": source},
    })
    _event(root, "TaskMerged", {
        "task_id": "task_002",
        "branch": "task/task_002",
        "merge_sha": merge,
        "target_branch": "feat/feat_001",
    })
    if operator_retirement:
        cancel_work_item("task_004", "Operator reduced the scope", root=root)
        choose(root, "feat_001", "task_004", "continue_reduced_scope")
        commit_board(owner, "record operator retirement")
    return root, owner


def test_review_limit_replacement_reaches_review_and_survives_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _review_limit_feature(tmp_path)
    board = refresh_merged_board(root)
    assert _all_child_tasks_completed("feat_001", board, repo=root)

    opened: list[str] = []
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr(
        "cascade.review.ensure_feature_review",
        lambda feature_id, **_kwargs: opened.append(feature_id),
    )
    assert try_complete_feature("feat_001", root=root) is False
    assert opened == ["feat_001"]
    assert read_doc("task_001", root=root).meta.status == "cancelled"

    # A fresh board read repeats the physical proof without repairing or
    # rewriting the cancelled card or its append-only review history.
    restarted = refresh_merged_board(root)
    assert _all_child_tasks_completed("feat_001", restarted, repo=root)


def test_review_limit_replacement_reaches_real_publication_preflight(
    tmp_path: Path,
) -> None:
    root, owner = _publication_review_limit_feature(tmp_path)

    history = prepare_feature_publication("feat_001", root=root)

    assert history.task_ids == ("task_002",)
    assert len(history.commits) == 1
    assert owner.joinpath("replacement.txt").read_text(encoding="utf-8") == "delivered\n"

    adopt_feature_publication(owner, "feat_001", history)
    # The last published Task includes its board move in the same commit.
    assert "docs/tasks/3_completed/" in _git(
        owner, "diff", "--name-only", history.commits[0] + "^", history.commits[0],
    )
    move_doc("feat_001", "completed", root=owner)
    assert _all_child_tasks_completed("feat_001", refresh_merged_board(root), repo=root)


def test_review_limit_replacement_publication_keeps_valid_operator_retirement(
    tmp_path: Path,
) -> None:
    root, _owner = _publication_review_limit_feature(tmp_path, operator_retirement=True)

    history = prepare_feature_publication("feat_001", root=root)

    assert history.task_ids == ("task_002",)


@pytest.mark.parametrize("failure", ["reverted", "removed", "operator"])
def test_review_limit_replacement_publication_preserves_other_cancellation_rules(
    tmp_path: Path, failure: str,
) -> None:
    root, owner = _publication_review_limit_feature(
        tmp_path,
        reverted=failure == "reverted",
        operator_retirement=failure == "operator",
    )
    if failure == "removed":
        owner.joinpath("replacement.txt").unlink()
        owner.joinpath("unrelated.txt").write_text("later work\n", encoding="utf-8")
        _git(owner, "add", "replacement.txt", "unrelated.txt")
        _git(owner, "commit", "-m", "remove replacement with unrelated work")
    elif failure == "operator":
        parent = read_doc("feat_001", root=owner)
        parent.meta.cancellation_feedback[0].decision_ref = "forged"
        write_doc(parent, root=owner)
        commit_board(owner, "forge operator retirement")

    if failure in {"reverted", "removed"}:
        with pytest.raises(GitError, match="completed or reconciled child task_001"):
            prepare_feature_publication("feat_001", root=root)
    else:
        with pytest.raises(GitError, match="completed or reconciled child task_004"):
            prepare_feature_publication("feat_001", root=root)


def test_review_limit_replacement_rejects_merge_absent_from_feature_history(
    tmp_path: Path,
) -> None:
    root = _review_limit_feature(tmp_path)
    assert _all_child_tasks_completed("feat_001", refresh_merged_board(root), repo=root)

    merge = _git(root, "log", "--merges", "-1", "--format=%H")
    base = _git(root, "rev-parse", f"{merge}^1")
    _git(root, "reset", "--hard", base)
    move_doc("task_002", "completed", root=root)

    assert not _all_child_tasks_completed(
        "feat_001", refresh_merged_board(root), repo=root,
    )


def test_review_limit_replacement_rejects_reverted_retained_merge(
    tmp_path: Path,
) -> None:
    root = _review_limit_feature(tmp_path)
    merge = _git(root, "log", "--merges", "-1", "--format=%H")
    _git(root, "revert", "-m", "1", "--no-edit", merge)

    assert not root.joinpath("replacement.txt").exists()
    assert not _all_child_tasks_completed(
        "feat_001", refresh_merged_board(root), repo=root,
    )


def test_review_limit_replacement_accepts_normalized_publication_history(
    tmp_path: Path,
) -> None:
    root = _review_limit_feature(tmp_path, normalized_history="retained")
    root.joinpath("replacement.txt").write_text(
        "delivered\nlater evolution\n", encoding="utf-8",
    )
    root.joinpath("unrelated.txt").write_text("later work\n", encoding="utf-8")
    _git(root, "add", "replacement.txt", "unrelated.txt")
    _git(root, "commit", "-m", "retain unrelated later work")

    assert _all_child_tasks_completed(
        "feat_001", refresh_merged_board(root), repo=root,
    )
    # The exact TaskMerged object remains review evidence, while the published
    # first-parent Task commit is the delivery retained by the Feature owner.
    merge = _git(root, "rev-list", "--reflog", "--merges", "-1")
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", merge, "HEAD"], cwd=root,
    ).returncode == 1


def test_review_limit_replacement_rejects_combined_normalized_removal(
    tmp_path: Path,
) -> None:
    root = _review_limit_feature(tmp_path, normalized_history="retained")
    root.joinpath("replacement.txt").unlink()
    root.joinpath("unrelated.txt").write_text("later work\n", encoding="utf-8")
    _git(root, "add", "replacement.txt", "unrelated.txt")
    _git(root, "commit", "-m", "remove delivery with unrelated work")

    assert not _all_child_tasks_completed(
        "feat_001", refresh_merged_board(root), repo=root,
    )


@pytest.mark.parametrize("normalized_history", ["removed", "different", "reverted"])
def test_review_limit_replacement_rejects_missing_normalized_delivery(
    tmp_path: Path, normalized_history: str,
) -> None:
    root = _review_limit_feature(tmp_path, normalized_history=normalized_history)

    assert not _all_child_tasks_completed(
        "feat_001", refresh_merged_board(root), repo=root,
    )


@pytest.mark.parametrize("failure", ["missing", "mismatched", "incomplete", "forged"])
def test_review_limit_replacement_rejects_unproved_evidence(
    tmp_path: Path, failure: str,
) -> None:
    root = _review_limit_feature(tmp_path, **{failure: True})
    board = refresh_merged_board(root)
    assert not _all_child_tasks_completed("feat_001", board, repo=root)


@pytest.mark.parametrize("invalid_operator_feedback", [False, True])
def test_review_limit_replacement_reconciles_operator_retirement_per_child(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    invalid_operator_feedback: bool,
) -> None:
    root = _review_limit_feature(
        tmp_path,
        operator_retirement=True,
        invalid_operator_feedback=invalid_operator_feedback,
    )
    board = refresh_merged_board(root)
    assert _all_child_tasks_completed("feat_001", board, repo=root) is (
        not invalid_operator_feedback
    )

    opened: list[str] = []
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr(
        "cascade.review.ensure_feature_review",
        lambda feature_id, **_kwargs: opened.append(feature_id),
    )
    assert try_complete_feature("feat_001", root=root) is False
    assert opened == ([] if invalid_operator_feedback else ["feat_001"])


def _accepted_replacement(tmp_path: Path) -> tuple[Path, IntegrationWorktree]:
    from cascade import review
    from cascade.workspace.integration_worktree import ensure_integration_worktree, prove_terminal_retirement

    root, owner = _publication_review_limit_feature(tmp_path)
    epic = ensure_integration_worktree(
        "epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root,
    )
    target = _git(epic.path, "rev-parse", "HEAD")
    history = prepare_feature_publication("feat_001", root=root)
    adopt_feature_publication(owner, "feat_001", history)
    move_doc("feat_001", "completed", root=owner)
    # A native PR merge puts the normalized Task on the second parent.
    _git(epic.path, "merge", "--no-ff", history.tip_sha, "-m", "accept Feature")
    merge = _git(epic.path, "rev-parse", "HEAD")
    move_doc("feat_001", "completed", root=epic.path, _physical_root=True)
    tip = _git(epic.path, "rev-parse", "HEAD")
    url = "https://example.test/pulls/1"
    review._update_record(root, "feat_001", {
        "url": url, "source_branch": "feat/feat_001", "target_branch": epic.branch,
        "closed": True, "reconciliation_status": "accepted",
        "source_head": history.tip_sha, "accepted_source_head": history.tip_sha,
        "target_head": target, "accepted_target_head": target,
        "accepted_merge_sha": merge, "observed_target_sha": tip,
        "accepted_merge_identity": {
            "available": True, "review_url": url, "review_generation": 0,
            "source_branch": "feat/feat_001", "target_branch": epic.branch,
            "source_revision": history.tip_sha, "merge_sha": merge, "observed_target_head": tip,
        },
    }, create=True)
    append_event("epic_001", Event(
        type="FeatureCompleted", ts=datetime.now(timezone.utc),
        payload={"feature_id": "feat_001"}, dest="epic_001",
    ), root=root)

    proof = prove_terminal_retirement("feature", "feat_001", trunk=root)
    assert proof.ok, proof
    assert set(proof.required_descendants) == {"task_001", "task_002"}
    assert _git(epic.path, "rev-parse", "HEAD") == tip
    return root, epic


def test_published_replacement_survives_feature_retirement(tmp_path: Path) -> None:
    from cascade.workspace.integration_worktree import prove_terminal_retirement

    root, epic = _accepted_replacement(tmp_path)
    # Retaining the PR merge in history cannot excuse a subsequent removal.
    _git(epic.path, "rm", "replacement.txt")
    _git(epic.path, "commit", "-m", "remove delivered work")
    refused = prove_terminal_retirement("feature", "feat_001", trunk=root)
    assert not refused.ok and "cancellation evidence" in refused.reason


def test_epic_retirement_after_replacement_queue_pruning(tmp_path: Path) -> None:
    from cascade import review
    from cascade.watchdog.events import prune_completed_work_queues
    from cascade.workspace.integration_worktree import (
        prove_terminal_retirement,
        retire_integration_worktree,
    )

    root, epic = _accepted_replacement(tmp_path)
    feature = "feat_001"
    record = review.review_record_for_feature(feature, root=root)
    review._record_feature_closeout(feature, record, root)
    assert retire_integration_worktree(
        "feature", feature, merged_into=epic.branch, merge_confirmed=True, trunk=root,
    )
    assert feature in prune_completed_work_queues(root=root)
    move_doc("epic_001", "completed", root=epic.path, _physical_root=True)
    _git(root, "merge", "--ff-only", epic.branch)

    def proof():
        return prove_terminal_retirement("epic", "epic_001", trunk=root)

    assert proof().ok
    # A receipt does not replace the live closeout or publication trail.
    assert not _all_child_tasks_completed(feature, refresh_merged_board(root), repo=root)
    receipt = review.review_record_for_feature(feature, root=root)["completion_receipt"]
    review._update_record(root, feature, {"completion_receipt": {**receipt, "current_generation": 99}})
    assert not proof().ok
    review._update_record(root, feature, {"completion_receipt": receipt})
    # Only the accepted generation and completion decision remain operational.
    review._update_record(root, feature, {
        "accepted_candidate_proof": None, "accepted_merge_identity": None,
    })
    assert proof().ok
    # Later queue traffic and legitimate product edits cannot undo acceptance.
    _event(root, "TasksMinted", {"feature_id": feature, "task_ids": ["task_002"]})
    assert proof().ok
    assert feature in prune_completed_work_queues(root=root)
    assert proof().ok
    card = read_doc("task_002", root=root).meta.path
    card.write_text(card.read_text(encoding="utf-8") + "\nChanged scope.\n", encoding="utf-8")
    _git(root, "commit", "-am", "change the replacement card after acceptance")
    assert proof().ok
    _git(root, "rm", "replacement.txt")
    _git(root, "commit", "-m", "remove delivered work on trunk")
    assert proof().ok
    assert retire_integration_worktree("epic", "epic_001", merged_into="HEAD", trunk=root)
