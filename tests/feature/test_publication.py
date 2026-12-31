from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from cascade.agent.discovery.types import ProviderCompatibilityEvidence
from cascade.board.errors import GitError
from cascade.board.store import read_doc
from cascade.boss.merge import merge_task_branch
from cascade.boss.rollup import write_closeout
from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication, validate_feature_publication
from cascade.feature.publication import _build_publication_tail, _task_deliverable_commit
from cascade.review import ensure_feature_review
from cascade.task.git_tools import swe_commit
from cascade.task.worktree import clear_task_runs, get_task_run
from cascade.tracking import MergeRequest
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task
from cascade.workspace.integration_worktree import IntegrationWorktree, get_integration_worktree
from tests.support import add_doc, make_repo, approve_board_feature
from tests.feature.test_recovery import _select_roles
from tests.test_approval_selection_gate import _inventory


@pytest.fixture(autouse=True)
def _provider_inventory(monkeypatch):
    inventory = _inventory("offered")
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )
    monkeypatch.setattr("cascade.review.find_merge_request", lambda *args, **kwargs: None)


@pytest.fixture(autouse=True)
def _isolation() -> None:
    clear_task_runs()
    yield
    clear_task_runs()


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _completed_feature(
    tmp_path: Path, *, remote_state: str = "missing", role_skills: bool = False
) -> tuple[Path, IntegrationWorktree]:
    root = make_repo(tmp_path, role_skills=role_skills)
    if role_skills:
        _git(root, "add", "skills")
    (root / "README.md").write_text("board\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-m", "init")
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Deliver value", tier="task", parent="feat_001")
    _select_roles(root, "epic_001", "epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe")
    _select_roles(root, "feat_001", "feature_lead", "feature_architect", "swe")
    _select_roles(root, "task_001", "swe")
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    feature_entry = get_integration_worktree(root, "feature", "feat_001")
    assert feature_entry is not None
    if remote_state == "prepublication":
        _git(
            feature_entry.path,
            "update-ref",
            "refs/remotes/origin/feat/feat_001",
            "feat/feat_001",
        )
    elif remote_state == "partial":
        checkpoint = feature_entry.path / "docs" / "_war_room" / "checkpoint.txt"
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        checkpoint.write_text("checkpoint\n", encoding="utf-8")
        _git(feature_entry.path, "add", str(checkpoint.relative_to(feature_entry.path)))
        _git(
            feature_entry.path,
            "commit",
            "-m",
            "partial publication",
            "-m",
            "Cascade-Task: task_001",
        )
        _git(
            feature_entry.path,
            "update-ref",
            "refs/remotes/origin/feat/feat_001",
            "feat/feat_001",
        )
    if remote_state == "mixed_checkpoint":
        epic = get_integration_worktree(root, "epic", "epic_001")
        assert epic is not None
        (epic.path / "epic-only.txt").write_text("unrelated Epic history\n")
        _git(epic.path, "add", "epic-only.txt")
        _git(epic.path, "commit", "-m", "Epic-only historical checkpoint")
        _git(feature_entry.path, "merge", "--no-ff", "--no-edit", epic.branch)
    assert dispatch_task("task_001", "human", root=root).ok
    run = get_task_run("task_001")
    assert run is not None
    deliverable = run.worktree / "product.py"
    deliverable.write_text("VALUE = 1\n", encoding="utf-8")
    swe_commit("implement value", task_id="task_001", task_run=run, root=root)
    if remote_state == "mixed_checkpoint":
        from cascade.task.execution import mark_awaiting_merge
        from cascade.task_rollup import queue_task_merge, retry_pending_task_merges

        _git(run.worktree, "merge", "--no-edit", feature_entry.branch)
        deliverable.write_text("VALUE = 2\n", encoding="utf-8")
        _git(run.worktree, "add", "product.py")
        _git(run.worktree, "commit", "-m", "refine value", "-m", "Cascade-Task: task_001")
        mark_awaiting_merge("task_001", root=root)
        queue_task_merge("task_001", root=root, delivery_evidence={
            "task_id": "task_001",
            "deliverable_sha": _git(run.worktree, "rev-parse", "HEAD"),
            "feature_base_sha": _git(feature_entry.path, "rev-parse", "HEAD"),
        })
        assert retry_pending_task_merges(root) == ["task_001"]
        _git(feature_entry.path, "update-ref", "refs/remotes/origin/feat/feat_001", "HEAD")
    else:
        assert merge_task_branch("task_001", root=root).ok

    write_closeout("feat_001", "Implemented and validated product.py.", root=feature_entry.path)
    # Publication is valid while active; terminal completion waits for review.
    return root, feature_entry


def test_prepare_feature_publication_folds_history_to_one_commit_per_task(
    tmp_path: Path,
) -> None:
    root, feature_entry = _completed_feature(tmp_path)
    history = prepare_feature_publication("feat_001", root=root)

    assert history.task_ids == ("task_001",)
    assert len(history.commits) == 1
    assert (feature_entry.path / "product.py").read_text(encoding="utf-8") == "VALUE = 1\n"
    feature = read_doc("feat_001", root=feature_entry.path)
    assert feature.meta.status == "active"
    assert feature.meta.path.parent.name == "2_active"
    assert _git(feature_entry.path, "status", "--porcelain", "--untracked-files=no") == ""
    assert prepare_feature_publication("feat_001", root=root).tip_sha == history.tip_sha


def test_closeout_retry_preserves_dispatch_only_for_continuous_card(tmp_path):
    from cascade.feature.publication import publication_original_tip

    root, entry = _completed_feature(tmp_path)
    owner = entry.path
    original = _git(owner, "rev-parse", "HEAD")
    adopt_feature_publication(owner, "feat_001", prepare_feature_publication("feat_001", root=root))
    card = read_doc("feat_001", root=owner).meta.path
    rel = card.relative_to(owner)
    for turn in range(2):
        card.write_text(card.read_text() + f"\nCloseout observation {turn}.\n")
        _git(owner, "commit", "-am", "Record verification evidence")
        adopt_feature_publication(owner, "feat_001", prepare_feature_publication("feat_001", root=root))
        assert publication_original_tip("feat_001", root=owner, active_path=rel) == original
    # An Epic-side update without the active card does not reintroduce
    # the card that has remained on the Feature since dispatch.
    side = _git(owner, "commit-tree", entry.base_sha + "^{tree}", "-p", entry.base_sha, "-m", "Epic update")
    _git(owner, "merge", "--no-ff", "-m", "Integrate Epic history", side)
    assert publication_original_tip("feat_001", root=owner, active_path=rel) == original
    (owner / "product.py").write_text("VALUE = 2\n")
    _git(owner, "commit", "-am", "Unverified product change")
    with pytest.raises(GitError, match="requires a new Task"):
        prepare_feature_publication("feat_001", root=root)
    _git(owner, "rm", str(rel))
    _git(owner, "commit", "-m", "Remove active card")
    _git(owner, "revert", "--no-edit", "HEAD")
    assert publication_original_tip("feat_001", root=owner, active_path=rel) is None


def test_retired_task_survives_publication_without_delivery_credit(tmp_path):
    from cascade.board.store import read_doc_in_worktree
    from cascade.board.supersession import admit_child_supersession
    from cascade.boss.rollup import _all_child_tasks_completed, try_complete_feature
    from cascade.epic.dependency_approvals import AuthenticatedHuman
    from cascade.workspace.integration_worktree import merged_board_readonly
    from tests.test_cancellation_feedback import choose

    root, owner = _completed_feature(tmp_path)
    exclude = root / ".git/info/exclude"
    with exclude.open("a", encoding="utf-8") as stream:
        stream.write("\n.cascade/\ndocs/_war_room/\ndocs/_queue/\n")
    child = add_doc(owner.path, id="task_002", title="Retired Task", tier="task", parent="feat_001")
    parent = read_doc_in_worktree("feat_001", owner.path)
    admission = admit_child_supersession(
        child.meta.id, parent.sha, "Task replaced by existing delivery", parent_id=parent.meta.id,
        parent_tier="feature", root=root, authenticated_human=AuthenticatedHuman("operator"),
    )
    assert admission["cleanup"] == "complete", admission
    assert dispatch_task(child.meta.id, "boss", root=root).reason == "child_supersession_admitted"
    assert not try_complete_feature(parent.meta.id, root=root)
    feedback = choose(root, parent.meta.id, child.meta.id, "continue_reduced_scope")
    history = prepare_feature_publication(parent.meta.id, root=root)
    assert history.task_ids == ("task_001",)
    assert len(history.commits) == 1
    stored = read_doc_in_worktree(child.meta.id, owner.path, rev=history.tip_sha)
    assert stored.meta.status == "cancelled" and stored.meta.cancellation_request_id == admission["request_id"]
    assert read_doc_in_worktree(parent.meta.id, owner.path, rev=history.tip_sha).meta.cancellation_feedback == [feedback]
    board = merged_board_readonly(root)
    assert _all_child_tasks_completed(parent.meta.id, board, repo=root)
    assert prepare_feature_publication(parent.meta.id, root=root) == history
    assert try_complete_feature(parent.meta.id, root=root)
    assert merged_board_readonly(root).by_id[child.meta.id].status == "cancelled"


def test_legacy_task_commit_uses_durable_validation_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    product = root / "product.py"
    product.write_text("VALUE = 0\n", encoding="utf-8")
    _git(root, "add", "product.py")
    _git(root, "commit", "-m", "base")
    _git(root, "checkout", "-b", "task/task_001")
    product.write_text("VALUE = 1\n", encoding="utf-8")
    _git(root, "commit", "-am", "legacy task delivery")
    delivery = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-b", "feat/feat_001")
    monkeypatch.setattr(
        "cascade.feature.publication.load_action",
        lambda _action_id, *, root: {
            "action_kind": "queued_task_merge",
            "recovery_state": "blocked",
            "metadata": {"final_validation": {
                "task_id": "task_001",
                "deliverable_sha": delivery,
                "feature_base_sha": _git(root, "rev-parse", f"{delivery}^"),
            }},
        },
    )

    assert _task_deliverable_commit(root, "task_001") == delivery


@pytest.mark.parametrize("merge_shaped_task", [False, True])
def test_legacy_validation_merge_uses_task_side_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, merge_shaped_task: bool
) -> None:
    root = make_repo(tmp_path)
    product = root / "product.py"
    product.write_text("VALUE = 0\n", encoding="utf-8")
    _git(root, "add", "product.py")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-b", "feat/feat_001")
    (root / "feature.txt").write_text("current feature\n", encoding="utf-8")
    _git(root, "add", "feature.txt")
    _git(root, "commit", "-m", "feature checkpoint")
    feature_base = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-b", "task/task_001", base)
    product.write_text("VALUE = 1\n", encoding="utf-8")
    _git(root, "commit", "-am", "legacy task delivery")
    if merge_shaped_task:
        _git(root, "checkout", "-b", "legacy-repair", base)
        (root / "repair.txt").write_text("preserved repair\n", encoding="utf-8")
        _git(root, "add", "repair.txt")
        _git(root, "commit", "-m", "legacy repair")
        _git(root, "checkout", "task/task_001")
        _git(root, "merge", "--no-ff", "legacy-repair", "-m", "integrate repair")
    task_parent = _git(root, "rev-parse", "HEAD")
    _git(root, "merge", "--no-ff", "feat/feat_001", "-m", "validate current feature")
    validated = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "feat/feat_001")
    _git(root, "merge", "--no-ff", "task/task_001", "-m", "integrate task")
    monkeypatch.setattr(
        "cascade.feature.publication.load_action",
        lambda _action_id, *, root: {
            "action_kind": "queued_task_merge",
            "recovery_state": "completed",
            "metadata": {"final_validation": {
                "task_id": "task_001",
                "deliverable_sha": validated,
                "feature_base_sha": feature_base,
            }},
        },
    )

    assert _task_deliverable_commit(root, "task_001") == (
        validated if merge_shaped_task else task_parent
    )


def test_publication_reuses_integration_resolution_for_conflicting_task_patch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    worker = root / "worker.py"
    worker.write_text("STATE = 'base'\n", encoding="utf-8")
    _git(root, "add", "worker.py")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")

    _git(root, "checkout", "-b", "task-one", base)
    worker.write_text("STATE = 'one'\n", encoding="utf-8")
    _git(root, "commit", "-am", "task one", "-m", "Cascade-Task: task_001")
    first = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-b", "feature", base)
    _git(root, "merge", "--no-ff", "task-one", "-m", "integrate one")

    _git(root, "checkout", "-b", "task-two", base)
    worker.write_text("STATE = 'two'\n", encoding="utf-8")
    (root / "second.py").write_text("SECOND = True\n", encoding="utf-8")
    _git(root, "add", "worker.py", "second.py")
    _git(root, "commit", "-m", "task two", "-m", "Cascade-Task: task_002")
    second = _git(root, "rev-parse", "HEAD")
    conflict = subprocess.run(
        ["git", "merge", "--no-ff", "feature", "-m", "resolve both"],
        cwd=root, capture_output=True, text=True,
    )
    assert conflict.returncode != 0
    worker.write_text("STATE = 'one and two'\n", encoding="utf-8")
    _git(root, "add", "worker.py")
    _git(root, "commit", "-m", "resolve both")
    _git(root, "checkout", "feature")
    _git(root, "merge", "--ff-only", "task-two")

    _git(root, "checkout", "-b", "task-three")
    (root / "third.py").write_text("THIRD = True\n", encoding="utf-8")
    _git(root, "add", "third.py")
    _git(root, "commit", "-m", "task three", "-m", "Cascade-Task: task_003")
    third = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "feature")
    _git(root, "merge", "--ff-only", "task-three")
    final = _git(root, "rev-parse", "HEAD")
    monkeypatch.setattr(
        "cascade.feature.publication.read_doc",
        lambda task_id, *, root: SimpleNamespace(meta=SimpleNamespace(title=task_id)),
    )

    tip = _build_publication_tail(
        root, base_sha=base, final_tree_ref=final,
        task_ids=["task_001", "task_002", "task_003"],
        task_commits=[first, second, third],
    )
    history = validate_feature_publication(
        "feat_001", source_root=root, source_ref=tip, base_ref=base,
        expected_task_ids=["task_001", "task_002", "task_003"],
    )
    assert len(history.commits) == 3
    assert _git(root, "show", f"{history.commits[1]}:worker.py") == "STATE = 'one and two'"
    assert _git(root, "show", f"{history.commits[1]}:second.py") == "SECOND = True"
    assert _git(root, "rev-parse", f"{tip}^{{tree}}") == _git(root, "rev-parse", f"{final}^{{tree}}")


@pytest.mark.parametrize("remote_state", ["prepublication", "mixed_checkpoint"])
def test_review_force_pushes_normalized_history_with_exact_lease(
    tmp_path: Path, monkeypatch, remote_state
) -> None:
    root, feature_entry = _completed_feature(tmp_path, remote_state=remote_state)
    remote_tip = _git(feature_entry.path, "rev-parse", "origin/feat/feat_001")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    _git(root, "remote", "add", "origin", str(remote))
    _git(
        feature_entry.path,
        "push",
        "origin",
        f"{remote_tip}:refs/heads/feat/feat_001",
    )
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    monkeypatch.setattr(
        "cascade.review.create_merge_request",
        lambda _root, **kwargs: MergeRequest(
            url="https://example.test/review/1",
            number="1",
            forge="github",
            source_branch=str(kwargs["source_branch"]),
            target_branch=str(kwargs["target_branch"]),
            draft=False,
        ),
    )

    mr = ensure_feature_review("feat_001", root=root)

    assert mr is not None
    published_tip = _git(feature_entry.path, "rev-parse", "feat/feat_001")
    assert _git(remote, "rev-parse", "refs/heads/feat/feat_001") == published_tip
    assert published_tip != remote_tip
    history = validate_feature_publication(
        "feat_001",
        source_root=feature_entry.path,
        source_ref=published_tip,
        base_ref=feature_entry.base_sha,
        expected_task_ids=["task_001"],
    )
    assert history.task_ids == ("task_001",)
    if remote_state == "mixed_checkpoint":
        assert _git(feature_entry.path, "show", f"{published_tip}:epic-only.txt") == "unrelated Epic history"


def test_prepare_feature_publication_replaces_ancestor_prepublication_remote(
    tmp_path: Path,
) -> None:
    root, feature_entry = _completed_feature(tmp_path, remote_state="prepublication")

    history = prepare_feature_publication("feat_001", root=root)

    assert history.task_ids == ("task_001",)
    assert len(history.commits) == 1
    assert history.remote_lease_sha is not None
    assert (feature_entry.path / "product.py").read_text(encoding="utf-8") == "VALUE = 1\n"

    retried = prepare_feature_publication("feat_001", root=root)
    assert retried.tip_sha == history.tip_sha
    assert retried.remote_lease_sha == history.remote_lease_sha


def test_prepare_feature_publication_rejects_malformed_partial_remote(
    tmp_path: Path,
) -> None:
    root, _ = _completed_feature(tmp_path, remote_state="partial")

    with pytest.raises(GitError, match="needs exactly one Cascade-Task trailer"):
        prepare_feature_publication("feat_001", root=root)


def test_prepare_feature_publication_replaces_receipted_mixed_checkpoint(tmp_path, monkeypatch):
    # Keep the active Feature available for the explicit publication boundary.
    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    remote_tip = _git(entry.path, "rev-parse", "refs/remotes/origin/feat/feat_001")
    original = _git(entry.path, "rev-parse", "HEAD")
    final_tree = _git(entry.path, "rev-parse", "HEAD^{tree}")
    history = prepare_feature_publication("feat_001", root=root)

    assert history.task_ids == ("task_001",)
    assert history.remote_lease_sha == remote_tip
    assert _git(entry.path, "rev-parse", "HEAD^{tree}") == final_tree
    assert prepare_feature_publication("feat_001", root=root) == history
    assert _git(entry.path, "rev-parse", "HEAD") == original
    # Simulate the three refs left by an interrupted pre-upgrade rewrite.
    recovery = "refs/cascade/publication-recovery/feat_001"
    _git(entry.path, "update-ref", recovery, remote_tip)
    _git(entry.path, "update-ref", recovery + "-source", original)
    _git(entry.path, "update-ref", recovery + "-normalized", history.tip_sha)
    adopt_feature_publication(entry.path, "feat_001", history)
    assert prepare_feature_publication("feat_001", root=root) == history
    # A same-tree, same-trailer replacement cannot borrow a previous lease.
    replacement = _git(entry.path, "commit-tree", final_tree, "-p", entry.base_sha,
                       "-m", "replacement", "-m", "Cascade-Task: task_001")
    _git(entry.path, "update-ref", "refs/heads/feat/feat_001", replacement)
    with pytest.raises(GitError, match="exact checkpoint provenance"):
        prepare_feature_publication("feat_001", root=root)
    _git(entry.path, "update-ref", "refs/heads/feat/feat_001", history.tip_sha)

    moved = _git(entry.path, "commit-tree", f"{remote_tip}^{{tree}}", "-p", remote_tip,
                 "-m", "remote moved during publication")
    _git(entry.path, "update-ref", "refs/remotes/origin/feat/feat_001", moved)
    with pytest.raises(GitError, match="has diverged"):
        prepare_feature_publication("feat_001", root=root)
    assert _git(entry.path, "rev-parse", "HEAD") == history.tip_sha


def test_prepare_feature_publication_rejects_unreceipted_tag_on_mixed_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    (entry.path / "unverified.py").write_text("extra = True\n")
    _git(entry.path, "add", "unverified.py")
    _git(entry.path, "commit", "-m", "unverified publication", "-m", "Cascade-Task: task_001")
    checkpoint = _git(entry.path, "rev-parse", "HEAD")
    _git(entry.path, "update-ref", "refs/remotes/origin/feat/feat_001", checkpoint)

    with pytest.raises(GitError):
        prepare_feature_publication("feat_001", root=root)
    assert _git(entry.path, "rev-parse", "HEAD") == checkpoint



def test_prepare_feature_publication_rejects_ambiguous_mixed_checkpoint(tmp_path, monkeypatch):
    from cascade.task.action_recovery import load_action

    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    original = _git(entry.path, "rev-parse", "HEAD")
    action = load_action("task_001:queued_merge", root=root)
    completed = next(attempt for attempt in action["attempts"] if attempt["outcome"] == "succeeded")
    # Another successful receipt claiming a distinct descendant of the same
    # validation pair makes the checkpoint's merge provenance ambiguous.
    later = _git(entry.path, "commit-tree", f"{original}^{{tree}}", "-p", original, "-m", "later checkpoint")
    _git(entry.path, "update-ref", "refs/heads/feat/feat_001", later)
    _git(entry.path, "update-ref", "refs/remotes/origin/feat/feat_001", later)
    action["attempts"].append({
        **completed, "completion_metadata": {**completed["completion_metadata"], "merge_sha": later},
    })
    monkeypatch.setattr("cascade.feature.publication.load_action", lambda *_a, **_kw: action)
    with pytest.raises(GitError):
        prepare_feature_publication("feat_001", root=root)
    assert _git(entry.path, "rev-parse", "HEAD") == later
    assert _git(entry.path, "rev-parse", f"{original}^{{tree}}") == _git(entry.path, "rev-parse", f"{later}^{{tree}}")


def test_prepare_feature_publication_rejects_mixed_checkpoint_with_existing_review(tmp_path, monkeypatch):
    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    original = _git(entry.path, "rev-parse", "HEAD")
    monkeypatch.setattr("cascade.review.review_record_for_feature", lambda *a, **kw: {"url": "review"})

    with pytest.raises(GitError):
        prepare_feature_publication("feat_001", root=root)
    assert _git(entry.path, "rev-parse", "HEAD") == original


def test_prepare_feature_publication_rejects_diverged_remote(tmp_path: Path) -> None:
    root, feature_entry = _completed_feature(tmp_path)
    tree = _git(feature_entry.path, "rev-parse", f"{feature_entry.base_sha}^{{tree}}")
    remote_tip = _git(
        feature_entry.path,
        "commit-tree",
        tree,
        "-p",
        feature_entry.base_sha,
        "-m",
        "remote checkpoint",
    )
    _git(
        feature_entry.path,
        "update-ref",
        "refs/remotes/origin/feat/feat_001",
        remote_tip,
    )

    with pytest.raises(GitError, match="has diverged"):
        prepare_feature_publication("feat_001", root=root)


def test_validate_feature_publication_rejects_lifecycle_only_commit(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "README.md").write_text("base\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    plan = root / "docs" / "tasks" / "3_completed" / "task_001_plan.md"
    plan.parent.mkdir(parents=True, exist_ok=True)
    plan.write_text("done\n", encoding="utf-8")
    _git(root, "add", str(plan.relative_to(root)))
    _git(root, "commit", "-m", "docs only", "-m", "Cascade-Task: task_001")

    with pytest.raises(GitError, match="lifecycle-only"):
        validate_feature_publication(
            "feat_001",
            source_root=root,
            source_ref="HEAD",
            base_ref=base,
            expected_task_ids=["task_001"],
        )


def test_additive_task_repairs_publish_validated_aggregate_without_rewriting_task(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    (root / "README.md").write_text("base\n")
    _git(root, "add", "README.md")
    _git(root, "commit", "-m", "base")
    _git(root, 'checkout', '-b', 'feat/feat_001')
    base = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', '-b', 'task/task_001')
    for name in ('first.py', 'repair.py', 'additional.py', 'last.py'):
        (root / name).write_text(f'# {name}\n')
        _git(root, 'add', name)
        _git(root, 'commit', '-m', f'Implement {name}', '-m', 'Cascade-Task: task_001')
    validated = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', 'feat/feat_001')
    _git(root, 'merge', '--ff-only', 'task/task_001')
    _git(root, 'checkout', '-b', 'task/task_002')
    (root / 'next.py').write_text('# Next Task\n')
    _git(root, 'add', 'next.py')
    _git(root, 'commit', '-m', 'Next Task', '-m', 'Cascade-Task: task_002')
    next_tip = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', 'feat/feat_001')
    _git(root, 'merge', '--ff-only', 'task/task_002')
    action = {'action_kind':'queued_task_merge', 'recovery_state':'completed',
              'metadata':{'final_validation':{'task_id':'task_001','deliverable_sha':validated,'feature_base_sha':base}}}
    monkeypatch.setattr('cascade.feature.publication.load_action', lambda action_id, **kw: action if action_id.startswith('task_001:') else None)
    monkeypatch.setattr('cascade.feature.publication.read_doc', lambda task_id, **kw: SimpleNamespace(meta=SimpleNamespace(title=task_id)))
    delivery = _task_deliverable_commit(root, 'task_001')
    assert delivery == validated
    published = _build_publication_tail(root, base_sha=base, final_tree_ref='HEAD', task_ids=['task_001','task_002'], task_commits=[delivery,next_tip])
    history = validate_feature_publication('feat_001',source_root=root,source_ref=published,base_ref=base,expected_task_ids=['task_001','task_002'])
    assert len(history.commits) == 2
    for name in ('first.py','repair.py','additional.py','last.py'):
        assert _git(root, 'show', f'{history.commits[0]}:{name}') == f'# {name}'
    assert _git(root,'rev-parse','task/task_001') == validated
    assert _git(root,'rev-parse',f'{published}^{{tree}}') == _git(root,'rev-parse','HEAD^{tree}')
    # Neither an unintegrated source nor a forged base may authorize folding.
    action['metadata']['final_validation']['feature_base_sha'] = next_tip
    with pytest.raises(GitError, match='exactly one'):
        _task_deliverable_commit(root,'task_001')


def test_review_recovers_remote_creation_before_local_registry_write(tmp_path, monkeypatch):
    import cascade.review as review

    root, entry = _completed_feature(tmp_path)
    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    monkeypatch.setattr(review, "push_branch", lambda *args, **kwargs: None)
    created = []
    save_record = review._update_record

    def create(_root, **kwargs):
        mr = MergeRequest(url="https://example.test/review/1", number="1", forge="github",
                          source_branch=kwargs["source_branch"], target_branch=kwargs["target_branch"], draft=False)
        created.append(mr)
        return mr

    def fail_write(*args, **kwargs):
        raise OSError("simulated registry write failure")

    monkeypatch.setattr(review, "create_merge_request", create)
    monkeypatch.setattr(review, "find_merge_request", lambda *args, **kwargs: created[0] if created else None)
    monkeypatch.setattr(review, "_update_record", fail_write)
    with pytest.raises(OSError, match="registry write failure"):
        ensure_feature_review("feat_001", root=root)
    normalized = _git(entry.path, "rev-parse", "HEAD")
    monkeypatch.setattr(review, "_update_record", save_record)
    assert ensure_feature_review("feat_001", root=root) == created[0]
    assert ensure_feature_review("feat_001", root=root) == created[0]
    assert len(created) == 1
    assert _git(entry.path, "rev-parse", "HEAD") == normalized


def test_publication_replays_validated_tasks_in_ancestry_order(tmp_path, monkeypatch):
    """A lower-numbered Task may absorb an already-landed higher-numbered Task."""
    root = make_repo(tmp_path)
    shared = root / 'shared.py'
    shared.write_text('VALUE = "base"\n')
    _git(root, 'add', 'shared.py')
    _git(root, 'commit', '-m', 'base')
    base = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', '-b', 'task-one')
    shared.write_text('VALUE = "one"\n')
    (root / 'adapter.py').write_text('ADAPTER = True\n')
    _git(root, 'add', '.')
    _git(root, 'commit', '-m', 'task one')
    _git(root, 'checkout', '-b', 'task-two', base)
    shared.write_text('VALUE = "two"\n')
    _git(root, 'commit', '-am', 'task two')
    second = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', 'task-one')
    conflict = subprocess.run(['git', 'merge', '--no-ff', 'task-two'], cwd=root,
                              capture_output=True, text=True)
    assert conflict.returncode != 0
    shared.write_text('VALUE = "one and two"\n')
    _git(root, 'add', 'shared.py')
    _git(root, 'commit', '-m', 'resolve against landed task two')
    first = _git(root, 'rev-parse', 'HEAD')
    _git(root, 'checkout', '-b', 'feature')
    (root / 'final.py').write_text('FINAL = True\n')
    _git(root, 'add', 'final.py')
    _git(root, 'commit', '-m', 'task three')
    final = _git(root, 'rev-parse', 'HEAD')
    action = {'metadata': {'final_validation': {
        'task_id': 'task_001', 'deliverable_sha': first, 'feature_base_sha': second}}}
    monkeypatch.setattr('cascade.feature.publication.load_action',
                        lambda action_id, **kw: action if action_id.startswith('task_001:') else None)
    monkeypatch.setattr('cascade.feature.publication.read_doc',
                        lambda task_id, **kw: SimpleNamespace(meta=SimpleNamespace(title=task_id)))
    tip = _build_publication_tail(root, base_sha=base, final_tree_ref=final,
        task_ids=['task_001', 'task_002', 'task_003'], task_commits=[first, second, final])
    history = validate_feature_publication('feat_001', source_root=root,
        source_ref=tip, base_ref=base, expected_task_ids=['task_001', 'task_002', 'task_003'])
    assert history.task_ids == ('task_002', 'task_001', 'task_003')
    assert _git(root, 'show', f'{history.commits[0]}:shared.py') == 'VALUE = "two"'
    assert 'adapter.py' not in _git(root, 'ls-tree', '--name-only', history.commits[0]).splitlines()
    assert _git(root, 'show', f'{history.commits[1]}:adapter.py') == 'ADAPTER = True'
    assert _git(root, 'rev-parse', f'{tip}^{{tree}}') == _git(root, 'rev-parse', f'{final}^{{tree}}')
    assert _git(root, 'rev-parse', 'task-one') == first
    assert _git(root, 'rev-parse', 'task-two') == second
    assert _git(root, 'rev-parse', 'feature') == final


def test_normalization_keeps_integrated_stack_and_reuses_exact_tip(tmp_path, monkeypatch):
    from cascade.stacked_dispatch import FeatureDispatchSelection, persist_feature_dispatch_selection

    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    feature = entry.path
    # Two upstream branches advanced after the dependent checkout was created.
    predecessor = tmp_path / "upstream"
    _git(root, "worktree", "add", "-b", "feat/feat_002", str(predecessor), entry.base_sha)
    for name in ("first", "second"):
        (predecessor / name).write_text(name)
        _git(predecessor, "add", name)
        _git(predecessor, "commit", "-m", name)
        if name == "first":
            _git(predecessor, "branch", "feat/feat_003")
    selection = FeatureDispatchSelection("feat_001", "feat/feat_002", "feat_002")
    persist_feature_dispatch_selection(selection, root=root)
    _git(feature, "merge", "--no-ff", "--no-edit", selection.base_branch)
    tree = _git(feature, "rev-parse", "HEAD^{tree}")
    from cascade.feature.publication import StackPublicationRefusal
    from cascade.task.action_recovery import _read_payload, _write_payload
    from cascade import review

    def check_refusal():
        payload = _read_payload(root)
        metadata = payload["actions"]["task_001:queued_merge"]["metadata"]
        pair = metadata.pop("final_validation")
        refs = _git(root, "show-ref")
        record = review.review_record_for_feature("feat_001", root=root)
        for replacement in (None, {**pair, "deliverable_sha": entry.base_sha}):
            if replacement:
                metadata["final_validation"] = replacement
            _write_payload(root, payload)
            with pytest.raises(StackPublicationRefusal) as caught:
                prepare_feature_publication("feat_001", root=root)
            assert caught.value.owner == "feat_001"
            assert caught.value.source_head == _git(feature, "rev-parse", "HEAD")
            assert caught.value.target_head == _git(predecessor, "rev-parse", "HEAD")
            assert caught.value.prerequisite
            with pytest.raises(StackPublicationRefusal):
                validate_feature_publication(
                    "feat_001", source_root=feature, source_ref="HEAD",
                    base_ref=selection.base_branch, expected_task_ids=None,
                )
            assert _git(root, "show-ref") == refs
            assert review.review_record_for_feature("feat_001", root=root) == record
        metadata["final_validation"] = pair
        _write_payload(root, payload)

    check_refusal()
    _git(root, "update-ref", "-d", "refs/remotes/origin/feat/feat_001")
    history = prepare_feature_publication("feat_001", root=root)
    assert history.source_sha == _git(feature, "rev-parse", "HEAD")
    adopt_feature_publication(feature, "feat_001", history)
    assert history.base_sha == _git(predecessor, "rev-parse", "HEAD")
    assert history.task_ids == ("task_001",)
    assert _git(feature, "rev-parse", "HEAD^{tree}") == tree
    for branch in ("feat/feat_003", "feat/feat_002"):
        _git(feature, "merge-base", "--is-ancestor", branch, "HEAD")
    check_refusal()
    assert prepare_feature_publication("feat_001", root=root) == history

    _git(predecessor, "commit", "--allow-empty", "-m", "late movement")
    # Unpublished movement on the predecessor does not invalidate this tree.
    assert prepare_feature_publication("feat_001", root=root).tip_sha == history.tip_sha
    assert _git(feature, "rev-parse", "HEAD") == history.tip_sha
    _git(predecessor, "reset", "--hard", history.base_sha)

    # A dependent publication cannot resurrect a deleted target on the forge.

    remote = tmp_path / "stack.git"
    _git(root, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    created = []

    def create(_root, **kwargs):
        mr = MergeRequest("https://example.test/review/1", "1", "github",
                          kwargs["source_branch"], kwargs["target_branch"], False)
        created.append(mr)
        return mr

    monkeypatch.setattr(review, "create_merge_request", create)
    with pytest.raises(GitError, match="verify the predecessor"):
        ensure_feature_review("feat_001", root=root)
    assert not created
    assert not _git(remote, "branch", "--list")
    _git(predecessor, "push", "origin", selection.base_branch)
    _git(feature, "push", "origin", "feat/feat_001")
    _git(predecessor, "commit", "--allow-empty", "-m", "movement after source push")
    # Unpublished movement on the predecessor does not invalidate this tree.
    assert prepare_feature_publication("feat_001", root=root).tip_sha == history.tip_sha
    assert _git(remote, "rev-parse", "feat/feat_001") == history.tip_sha
    _git(predecessor, "reset", "--hard", history.base_sha)
    opened = ensure_feature_review("feat_001", root=root)
    check_refusal()
    assert prepare_feature_publication("feat_001", root=root).tip_sha == history.tip_sha
    assert opened.target_branch == selection.base_branch
    assert review.review_record_for_feature("feat_001", root=root)["target_head"] == history.base_sha
    assert ensure_feature_review("feat_001", root=root) == opened
    assert created == [opened]


def test_unexpected_remote_push_preserves_both_branches_and_reports_once(tmp_path, monkeypatch):
    from cascade import review
    from cascade.feature.publication_status import publication_failure, publish_for_team, retry_deferred
    from cascade.watchdog.events import read_events

    root, entry = _completed_feature(tmp_path)
    owner, branch = entry.path, entry.branch
    original = _git(owner, "rev-parse", "HEAD")
    remote = tmp_path / "remote.git"
    _git(root, "init", "--bare", str(remote))
    # Populate from the bare repository so no client-side push can update
    # the owner's remote-tracking ref, including on newer versions of Git.
    _git(remote, "fetch", str(owner), f"{entry.base_sha}:refs/heads/{branch}")
    _git(root, "remote", "add", "origin", str(remote))
    assert not _git(owner, "for-each-ref", f"refs/remotes/origin/{branch}")
    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    monkeypatch.setattr(review, "create_merge_request", lambda *a, **k: pytest.fail("unexpected PR"))
    for attempt in (1, 2):
        with pytest.raises(GitError):
            publish_for_team("feat_001", root, owner)
        assert _git(owner, "rev-parse", "HEAD") == original
        assert _git(remote, "rev-parse", branch) == entry.base_sha
        assert not _git(owner, "for-each-ref", "refs/cascade/publication-dispatch/feat_001")
        failure = publication_failure(root, "feat_001")
        assert failure["attempts"] == attempt
        assert "remote Feature branch changed" in failure["reason"]
        assert retry_deferred(root, "feat_001")
    events, _ = read_events("feat_001", 0, root=root)
    assert sum(event.type == "FeaturePublicationFailed" for event in events) == 1


def test_inherited_notes_keep_independent_edits_and_refuse_overlap(tmp_path):
    from cascade.feature.publication import PublicationHistory, _exclude_predecessor_notes

    root = make_repo(tmp_path)
    design = root / "DESIGN.md"
    design.write_text("shared\n" + "context\n" * 10)
    _git(root, "add", "DESIGN.md")
    _git(root, "commit", "-m", "Published")
    published = _git(root, "rev-parse", "HEAD")
    design.write_text(design.read_text().replace("shared", "private"))
    _git(root, "commit", "-am", "Inherited notes")
    fork = _git(root, "rev-parse", "HEAD")
    commits = []
    for i in range(2):
        design.write_text(design.read_text() + f"dependent {i}\n")
        _git(root, "commit", "-am", f"Task {i}")
        commits.append(_git(root, "rev-parse", "HEAD"))
    history = PublicationHistory(fork, commits[-1], ("task_001", "task_002"), tuple(commits))
    clean, checkpoint = _exclude_predecessor_notes(root, "feat_001", history, published, commits[-1])
    for i, commit in enumerate(clean.commits):
        text = _git(root, "show", f"{commit}:DESIGN.md")
        assert "private" not in text and "shared" in text and f"dependent {i}" in text
    assert _git(root, "rev-parse", f"{checkpoint}^") == commits[-1]
    assert _git(root, "rev-parse", f"{checkpoint}^{{tree}}") == _git(root, "rev-parse", f"{clean.tip_sha}^{{tree}}")
    design.write_text(design.read_text().replace("private", "collision"))
    _git(root, "commit", "-am", "Conflict")
    tip = _git(root, "rev-parse", "HEAD")
    conflict = PublicationHistory(fork, tip, ("task_001",), (tip,))
    with pytest.raises(GitError, match="overlap"):
        _exclude_predecessor_notes(root, "feat_001", conflict, published, tip)
    assert _git(root, "rev-parse", "HEAD") == tip
    assert not _git(root, "status", "--porcelain")


def test_inherited_product_change_needs_reconciliation(tmp_path):
    from cascade.feature.publication import PublicationHistory, _exclude_predecessor_notes
    from cascade.feature.publication_status import _reason

    root = make_repo(tmp_path)
    source = root / "code.py"
    source.write_text("version = 1\n")
    _git(root, "add", "code.py")
    _git(root, "commit", "-m", "Published")
    published = _git(root, "rev-parse", "HEAD")
    source.write_text("version = 2\n")
    _git(root, "commit", "-am", "Unpublished product change")
    fork = _git(root, "rev-parse", "HEAD")
    _git(root, "commit", "--allow-empty", "-m", "Dependent Task")
    tip = _git(root, "rev-parse", "HEAD")
    history = PublicationHistory(fork, tip, ("task_001",), (tip,))
    with pytest.raises(GitError, match="other files") as failure:
        _exclude_predecessor_notes(root, "feat_001", history, published, tip)
    assert "Reconcile the branches" in _reason(failure.value)
    assert _git(root, "rev-parse", "HEAD") == tip


@pytest.mark.parametrize("conflict", [False, True])
def test_ready_feature_appends_to_published_stack_without_inheriting_private_work(tmp_path, monkeypatch, conflict):
    from cascade import review
    from cascade.feature.publication_stack import stack_turn_material
    from cascade.agent import adapter
    from cascade.agent.providers import ProviderStatus
    from cascade.agent.types import RoleResult
    from cascade.feature.graph import clear_feature_graph_sessions
    from cascade.workspace.kickoff import kickoff_graph_queue_event, wait_for_background_kickoffs
    from cascade.watchdog.events import read_events
    from cascade.stacked_dispatch import read_feature_dispatch_selection

    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint", role_skills=conflict)
    _git(root, "update-ref", "-d", "refs/remotes/origin/feat/feat_001")
    remote = tmp_path / "origin.git"
    _git(root, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    tip = tmp_path / "ready-first"
    # The higher index finishes first. Its open review already stacks on another Feature.
    _git(root, "worktree", "add", "-b", "feat/feat_003", str(tip), entry.base_sha)
    _git(tip, "branch", "feat/feat_002")
    filename = "product.py" if conflict else "sibling.py"
    (tip / filename).write_text("OTHER = 3\n")
    _git(tip, "add", filename)
    _git(tip, "commit", "-m", "Complete the first ready sibling")
    published = _git(tip, "rev-parse", "HEAD")
    _git(tip, "push", "origin", "feat/feat_002", "feat/feat_003")
    (tip / "private.txt").write_text("unpublished")
    _git(tip, "add", "private.txt")
    _git(tip, "commit", "-m", "Private notes")
    for index, target in ((2, "epic/epic_001"), (3, "feat/feat_002")):
        key = f"feat_00{index}"
        review._store_review_generation(root, key, {
            "url": f"https://example.test/pull/{index}", "number": str(index), "forge": "github",
            "source_branch": f"feat/{key}", "target_branch": target, "closed": False,
            "source_head": _git(remote, "rev-parse", f"feat/{key}"),
            "target_head": entry.base_sha,
        }, generation=0, action_id=None)

    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    monkeypatch.setattr(review, "find_merge_request", lambda *a, **kw: None)
    monkeypatch.setattr(review, "merge_request_snapshot", lambda _, mr: {
        "url": mr.url, "state": "open", "source_branch": mr.source_branch,
        "target_branch": mr.target_branch, "source_revision": _git(remote, "rev-parse", mr.source_branch),
        "target_revision": entry.base_sha,
    })
    created = []

    def create(_checkout, **kwargs):
        created.append(kwargs["target_branch"])
        return MergeRequest("https://example.test/pull/4", "4", "github",
                            kwargs["source_branch"], kwargs["target_branch"], False)

    monkeypatch.setattr(review, "create_merge_request", create)
    expected_tip = "feat_003"
    if conflict:
        for _ in range(2):
            assert ensure_feature_review("feat_001", root=root) is None
        assert not created
        event, = [e for e in read_events("feat_001", 0, root=root)[0] if e.type == "FeatureStackConflict"]
        material = stack_turn_material("feat_001", event.payload, root=root)
        assert material["authorized_paths"] == ["product.py"]
        turns = []

        async def resolve(turn, **kwargs):
            turns.append(turn.role)
            assert turn.cwd == entry.path.resolve() and turn.repair_action_id == material["action_id"]
            assert published in turn.prompt and "product.py" in turn.prompt
            result = subprocess.run(["git", "merge", "--no-ff", published], cwd=entry.path, capture_output=True)
            assert result.returncode != 0
            (entry.path / "product.py").write_text("VALUE = 2\nOTHER = 3\n")
            _git(entry.path, "add", "product.py")
            _git(entry.path, "commit", "-m", "Keep both Feature changes")
            return RoleResult(text="Resolved", status="finished")

        monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", lambda: _inventory("offered"))
        monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
        monkeypatch.setattr(adapter, "resolve_credential", lambda _: SimpleNamespace(token="scripted"))
        monkeypatch.setattr(adapter, "_dispatch_role", resolve)
        clear_feature_graph_sessions()
        assert kickoff_graph_queue_event("feat_001", root=root)
        assert wait_for_background_kickoffs(60)
        assert turns == ["feature_lead"]
        # Another team published during the repair. Rejoin at its tip.
        expected_tip = "feat_004"
        newer = tmp_path / "published-during-repair"
        _git(root, "worktree", "add", "-b", "feat/feat_004", str(newer), published)
        (newer / "parallel.txt").write_text("parallel work")
        _git(newer, "add", "parallel.txt")
        _git(newer, "commit", "-m", "Another ready sibling")
        _git(newer, "push", "origin", "feat/feat_004")
        review._store_review_generation(root, expected_tip, {
            "url": "https://example.test/pull/5", "number": "5", "forge": "github",
            "source_branch": "feat/feat_004", "target_branch": "feat/feat_003",
            "source_head": _git(newer, "rev-parse", "HEAD"), "target_head": published,
        }, generation=0, action_id=None)
    for _ in range(2):
        assert ensure_feature_review("feat_001", root=root).target_branch == f"feat/{expected_tip}"
    assert created == [f"feat/{expected_tip}"]
    assert read_feature_dispatch_selection("feat_001", root=root).predecessor_id == expected_tip
    assert _git(remote, "rev-parse", "feat/feat_001^") == _git(remote, "rev-parse", f"feat/{expected_tip}")
    assert "OTHER = 3" in _git(remote, "show", "feat/feat_001:" + filename)
    assert _git(remote, "rev-parse", "feat/feat_003") == published
    assert not (entry.path / "private.txt").exists()
