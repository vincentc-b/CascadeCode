"""Branch synchronization domain service (task_016_001_001)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from cascade.stacked_dispatch import read_feature_dispatch_selection
from cascade.board.parse import render_doc
from cascade.board.store import list_board, move_doc, read_doc
from cascade.epic.branch_recovery import retry_integration_branch_update
from cascade.task.action_recovery import load_action
from cascade.task.worktree import clear_task_runs
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task
from cascade.watchdog.events import read_events
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.workspace.branch_synchronization import (
    inspect_branch_synchronization,
    update_integration_branch,
)
from cascade.workspace.integration_worktree import create_integration_worktree, integration_branch, integration_worktree_path
from tests.support import add_doc, approve_board_feature, make_repo


@pytest.fixture(autouse=True)
def _isolation(monkeypatch) -> None:
    from tests.test_approval_selection_gate import _inventory
    from cascade.agent.discovery.types import ProviderCompatibilityEvidence

    inventory = _inventory("offered")
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.agent.selection_preflight.probe_provider_compatibility",
                        lambda _: ProviderCompatibilityEvidence(True, True, True))
    clear_task_runs()
    yield
    clear_task_runs()


def _initial_commit(root: Path) -> None:
    with (root / ".git/info/exclude").open("a") as exclude:
        exclude.write("\ndocs/_war_room/chat/*.jsonl\n")
    (root / "README.md").write_text("board\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)


def _selected_doc(root: Path, **kwargs) -> None:
    from tests.feature.test_recovery import _select_roles

    doc = add_doc(root, **kwargs)
    roles = {
        "epic": ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"),
        "feature": ("feature_lead", "feature_architect", "swe"),
        "task": ("swe",),
    }
    _select_roles(root, doc.meta.id, *roles[doc.meta.tier])


def _stacked_board(root: Path) -> None:
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    _selected_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _selected_doc(root, id="task_001", title="Task", tier="task", parent="feat_001")
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_task("task_001", "human", root=root).ok


def _commit_on_branch(repo: Path, branch: str, rel: str, content: str, message: str) -> None:
    subprocess.run(["git", "checkout", branch], cwd=repo, check=True, capture_output=True)
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", rel], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", message], cwd=repo, check=True, capture_output=True)


def test_exact_lifecycle_merge_refuses_history_loss_without_moving_target(
    tmp_path: Path,
) -> None:
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

    root = make_repo(tmp_path)
    completed = add_doc(
        root, id="epic_001", title="Retained", tier="epic", status="completed"
    )
    target = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "branch", "target", target], cwd=root, check=True)
    subprocess.run(["git", "checkout", "-b", "source"], cwd=root, check=True)
    subprocess.run(
        ["git", "rm", completed.meta.path.relative_to(root).as_posix()],
        cwd=root,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "commit", "-m", "drop retained history"], cwd=root, check=True)
    subprocess.run(["git", "checkout", "target"], cwd=root, check=True)

    result = merge_exact_lifecycle_candidate(root, root, "source", "target")

    assert not result.ok
    assert result.reason == "board_history_history"
    assert result.refusal_kind == "history"
    assert result.affected_ids == ("epic_001",)
    assert "retained specification is missing" in result.detail
    assert "new exact candidate" in result.owner_action
    assert subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip() == target


def test_exact_lifecycle_merge_refuses_divergent_physical_duplicates(
    tmp_path: Path,
) -> None:
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "checkout", "-b", "target"], cwd=root, check=True)
    completed = add_doc(
        root, id="feat_001", title="Feature", tier="feature", status="completed",
        parent="epic_001",
    )
    target = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "checkout", "-b", "source", base], cwd=root, check=True)
    backlog = add_doc(
        root, id="feat_001", title="Feature", tier="feature", status="backlog",
        parent="epic_001",
    )
    subprocess.run(["git", "checkout", "target"], cwd=root, check=True)

    result = merge_exact_lifecycle_candidate(root, root, "source", "target")

    assert not result.ok
    assert result.reason == "board_history_duplicate"
    assert result.refusal_kind == "duplicate"
    assert result.affected_ids == ("feat_001",)
    assert "duplicate id feat_001" in result.detail
    assert completed.meta.path.relative_to(root).as_posix() in result.detail
    assert backlog.meta.path.relative_to(root).as_posix() in result.detail
    assert subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip() == target


def test_exact_lifecycle_merge_commits_only_the_proven_tree(tmp_path: Path) -> None:
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Retained", tier="epic", status="completed")
    target = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "branch", "target", target], cwd=root, check=True)
    subprocess.run(["git", "checkout", "-b", "source"], cwd=root, check=True)
    (root / "delivered.txt").write_text("exact\n", encoding="utf-8")
    subprocess.run(["git", "add", "delivered.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "deliver"], cwd=root, check=True)
    subprocess.run(["git", "checkout", "target"], cwd=root, check=True)

    result = merge_exact_lifecycle_candidate(root, root, "source", "target")

    assert result.ok
    assert result.merge_sha
    assert (root / "delivered.txt").read_text(encoding="utf-8") == "exact\n"
    assert subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"], cwd=root, check=True,
        capture_output=True, text=True,
    ).stdout == ""
    replay = merge_exact_lifecycle_candidate(root, root, "source", "target")
    assert replay.ok and replay.no_op
    assert replay.merge_sha == result.merge_sha


def test_exact_lifecycle_merge_restarts_after_target_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade import review_validation
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Retained", tier="epic", status="completed")
    target = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "branch", "target", target], cwd=root, check=True)
    subprocess.run(["git", "checkout", "-b", "source"], cwd=root, check=True)
    (root / "delivered.txt").write_text("exact\n", encoding="utf-8")
    subprocess.run(["git", "add", "delivered.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "deliver"], cwd=root, check=True)
    source = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    subprocess.run(["git", "checkout", "target"], cwd=root, check=True)
    original = review_validation.prove_accepted_terminal_history

    def move_after_proof(*args, **kwargs):
        proof = original(*args, **kwargs)
        subprocess.run(
            ["git", "update-ref", "refs/heads/target", source], cwd=root, check=True
        )
        return proof

    monkeypatch.setattr(
        review_validation, "prove_accepted_terminal_history", move_after_proof
    )

    result = merge_exact_lifecycle_candidate(root, root, "source", "target")

    assert not result.ok
    assert result.reason == "target_changed"
    assert result.refusal_kind == "target_changed"
    assert "new exact candidate" in result.owner_action


def test_lifecycle_preflight_does_not_repair_missing_checkout(
    tmp_path: Path,
) -> None:
    from cascade.workspace.branch_synchronization import (
        preflight_lifecycle_merge_target,
    )
    from cascade.workspace.integration_worktree import registry_path

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    feature = create_integration_worktree(
        "feature",
        "feat_001",
        branch="feat/feat_001",
        base_ref="HEAD",
        trunk=root,
    )
    registry_before = registry_path(root).read_bytes()
    subprocess.run(
        ["git", "worktree", "remove", str(feature.path)],
        cwd=root,
        check=True,
        capture_output=True,
    )

    result = preflight_lifecycle_merge_target("feat_001", root=root)

    assert not result.ok
    assert result.reason == "checkout_missing"
    assert not feature.path.exists()
    assert registry_path(root).read_bytes() == registry_before


def test_exact_lifecycle_merge_rechecks_canonical_owner_after_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    feature = create_integration_worktree(
        "feature",
        "feat_001",
        branch="feat/feat_001",
        base_ref="HEAD",
        trunk=root,
    )
    subprocess.run(
        ["git", "checkout", "-b", "source"], cwd=root, check=True, capture_output=True
    )
    (root / "delivered.txt").write_text("exact\n", encoding="utf-8")
    subprocess.run(["git", "add", "delivered.txt"], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-m", "deliver"], cwd=root, check=True, capture_output=True
    )

    calls = 0

    def moving_owner(*args, **kwargs):
        nonlocal calls
        calls += 1
        return feature.path if calls == 1 else root

    monkeypatch.setattr(
        "cascade.workspace.integration_worktree.resolve_mutation_owner", moving_owner
    )
    before = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=feature.path,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    result = merge_exact_lifecycle_candidate(
        root,
        feature.path,
        "source",
        "feat/feat_001",
        owner_work_id="feat_001",
        owner_tier="feature",
        owner_parent="epic_001",
    )

    assert not result.ok
    assert result.reason == "board_history_evidence_unavailable"
    assert result.affected_ids == ("feat_001",)
    assert "registered owner" in result.detail
    assert subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=feature.path,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip() == before


def test_exact_lifecycle_merge_binds_split_tracking_owner(tmp_path: Path) -> None:
    from cascade.board.context import set_project_context
    from cascade.workspace.branch_synchronization import merge_exact_lifecycle_candidate
    from cascade.workspace.types import ProjectContext

    target = make_repo(tmp_path / "target")
    tracking = make_repo(tmp_path / "tracking")
    _initial_commit(target)
    add_doc(tracking, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        tracking,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    set_project_context(ProjectContext.split(target, tracking))
    feature = create_integration_worktree(
        "feature",
        "feat_001",
        branch="feat/feat_001",
        base_ref="HEAD",
        trunk=target,
    )
    subprocess.run(
        ["git", "checkout", "-b", "source"],
        cwd=target,
        check=True,
        capture_output=True,
    )
    (target / "delivered.txt").write_text("split\n", encoding="utf-8")
    subprocess.run(["git", "add", "delivered.txt"], cwd=target, check=True)
    subprocess.run(
        ["git", "commit", "-m", "deliver"],
        cwd=target,
        check=True,
        capture_output=True,
    )

    result = merge_exact_lifecycle_candidate(
        target,
        feature.path,
        "source",
        "feat/feat_001",
        owner_work_id="feat_001",
        owner_tier="feature",
        owner_parent="epic_001",
    )

    assert result.ok
    assert (feature.path / "delivered.txt").read_text(encoding="utf-8") == "split\n"
    assert not list((feature.path / "docs").rglob("*.md"))


def test_feature_update_merges_epic_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    epic_wt = integration_worktree_path("epic", "epic_001", trunk=root)
    _commit_on_branch(epic_wt, "epic/epic_001", "epic.txt", "epic work\n", "on epic")

    inspection = inspect_branch_synchronization("feat_001", root=root)
    assert inspection.ok
    assert inspection.state is not None
    assert inspection.state.behind > 0
    assert inspection.update_blocked_reason is None

    result = update_integration_branch("feat_001", root=root)
    assert result.ok
    assert result.reason is None
    assert result.no_op is False

    follow_up = inspect_branch_synchronization("feat_001", root=root)
    assert follow_up.ok and follow_up.state is not None
    assert follow_up.state.behind == 0


def test_already_current_is_no_op(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    result = update_integration_branch("feat_001", root=root)
    assert result.ok
    assert result.no_op is True


def test_completed_feature_can_receive_its_active_repair_before_rollup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import datetime, timezone

    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event
    from cascade.workspace.branch_synchronization import (
        merge_lifecycle_source,
        preflight_lifecycle_merge_target,
    )

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="active",
            parent="epic_001", children=["task_001"])
    add_doc(root, id="task_001", title="Repair", tier="task", status="active",
            parent="feat_001")
    feature = create_integration_worktree("feature", "feat_001", branch="feat/feat_001",
                                          base_ref="HEAD", trunk=root)
    task = create_integration_worktree("task", "task_001", branch="task/task_001",
                                       base_ref=feature.branch, trunk=root)
    (task.path / "repair.py").write_text("fixed = True\n", encoding="utf-8")
    subprocess.run(["git", "add", "repair.py"], cwd=task.path, check=True)
    subprocess.run(["git", "commit", "-m", "Repair review snapshot"], cwd=task.path,
                   check=True, capture_output=True)
    monkeypatch.setattr("cascade.stacked_dispatch.refusal_if_feature_completion_without_pr",
                        lambda *args, **kwargs: None)
    move_doc("feat_001", "completed", root=feature.path)
    move_doc("feat_001", "completed", root=root)

    assert not preflight_lifecycle_merge_target("feat_001", root=root).ok
    assert preflight_lifecycle_merge_target(
        "feat_001", source_work_id="task_001", root=root
    ).ok
    merged = merge_lifecycle_source("feat_001", "task/task_001",
                                    source_work_id="task_001", root=root)
    assert merged.ok
    assert (feature.path / "repair.py").read_text() == "fixed = True\n"

    append_event("epic_001", Event(type="FeatureCompleted", ts=datetime.now(timezone.utc),
                                   payload={"feature_id": "feat_001"}, dest="epic_001"), root=root)
    assert preflight_lifecycle_merge_target(
        "feat_001", source_work_id="task_001", root=root
    ).reason == "not_active"


def test_epic_update_keeps_live_spec_over_managed_trunk_pointer(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")

    assert activate_epic("epic_001", "human", root=root).ok
    epic_wt = integration_worktree_path("epic", "epic_001", trunk=root)
    inspection = inspect_branch_synchronization("epic_001", root=root)
    assert inspection.ok and inspection.state is not None
    assert inspection.state.behind > 0
    original = (epic_wt / "docs/epics/2_active/epic_001_epic.md").read_bytes()

    result = update_integration_branch("epic_001", root=root)

    assert result.ok
    assert result.reason is None
    live = (epic_wt / "docs/epics/2_active/epic_001_epic.md").read_text(
        encoding="utf-8"
    )
    assert live.encode() == original
    assert "integration_worktree:" not in live
    assert "Live epic spec is on branch" not in live
    follow_up = inspect_branch_synchronization("epic_001", root=root)
    assert follow_up.ok and follow_up.state is not None
    assert follow_up.state.behind == 0


def test_operator_edits_to_pointer_do_not_replace_or_discard_live_plan(tmp_path):
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    assert activate_epic("epic_001", "human", root=root).ok
    epic = integration_worktree_path("epic", "epic_001", trunk=root)
    path = "docs/epics/2_active/epic_001_epic.md"
    before = (epic / path).read_bytes()
    edit = (root / path).read_text() + "\nOperator addition\n"
    _commit_on_branch(root, "main", path, edit, "Edit pointer externally")
    result = update_integration_branch("epic_001", root=root)
    assert not result.ok and result.reason == "branch_conflict"
    assert (epic / path).read_bytes() == before
    assert (root / path).read_text() == edit
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=epic)


def test_epic_base_preserves_descendant_and_requires_product_review(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_002", title="Second", tier="epic", status="ready_to_plan")
    _stacked_board(root)
    assert activate_epic("epic_002", "human", root=root).ok
    epic = integration_worktree_path("epic", "epic_001", trunk=root)
    child = integration_worktree_path("feature", "feat_001", trunk=root)
    second = integration_worktree_path("epic", "epic_002", trunk=root)

    def git(repo, *args):
        return subprocess.check_output(["git", *args], cwd=repo).strip()

    child_head = git(child, "rev-parse", "HEAD")
    original = git(epic, "rev-parse", "HEAD")
    with monkeypatch.context() as patch:
        patch.setattr("cascade.workspace.branch_synchronization._graph_has_inflight_turn",
                      lambda *args, **kwargs: True)
        assert update_integration_branch("epic_001", root=root).reason == "busy"
    registration = epic / ".git"
    registration.rename(epic / "held-registration")
    try:
        missing = update_integration_branch("epic_001", root=root)
        assert missing.reason == "checkout_missing"
        assert not registration.exists()
    finally:
        (epic / "held-registration").rename(registration)
    path = epic / "README.md"
    path.write_text("index")
    git(epic, "add", "README.md")
    path.write_text("working")
    extra = epic / "extra"
    extra.write_bytes(b"private")
    assert update_integration_branch("epic_001", root=root).reason == "dirty_index"
    assert git(epic, "show", ":README.md") == b"index"
    assert path.read_text() == "working" and extra.read_bytes() == b"private"
    git(epic, "restore", "--staged", "README.md")
    assert update_integration_branch("epic_001", root=root).reason == "local_changes"
    git(epic, "restore", "README.md")
    assert update_integration_branch("epic_001", root=root).reason == "local_changes"
    extra.unlink()
    assert git(epic, "rev-parse", "HEAD") == original
    assert update_integration_branch("epic_001", root=root).ok
    accepted = git(epic, "rev-parse", "HEAD")
    _commit_on_branch(second, "epic/epic_002", "api.py", "version = 2", "product")
    git(root, "merge", "-X", "ours", "--no-ff", "epic/epic_002", "-m", "accept history")
    refusal = update_integration_branch("epic_001", root=root)
    assert refusal.refusal_kind == "product_divergence"
    assert refusal.detail == f"main@{git(root, 'rev-parse', 'HEAD').decode()} -> epic/epic_001@{accepted.decode()}"
    assert git(epic, "rev-parse", "HEAD") == accepted
    assert git(child, "rev-parse", "HEAD") == child_head
    git(epic, "merge", "main", "--no-edit")
    assert update_integration_branch("epic_001", root=root).no_op
    git(root, "commit", "--allow-empty", "-m", "later advance")
    assert update_integration_branch("epic_001", root=root).ok
    assert update_integration_branch("epic_001", root=root).no_op
    git(epic, "merge-base", "--is-ancestor", accepted.decode(), "HEAD")


def test_epic_update_drops_stale_pointer_when_base_completes_another_epic(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="First", tier="epic", status="ready_to_plan")
    _selected_doc(root, id="epic_002", title="Second", tier="epic", status="ready_to_plan")
    assert activate_epic("epic_001", "human", root=root).ok
    assert activate_epic("epic_002", "human", root=root).ok
    # First sync the new Epic's own managed pointer, as normal activation does.
    assert update_integration_branch("epic_002", root=root).ok

    second = integration_worktree_path("epic", "epic_002", trunk=root)
    active_rel = "docs/epics/2_active/epic_001_first.md"
    completed_rel = "docs/epics/3_completed/epic_001_first.md"
    assert (second / active_rel).is_file()

    first = integration_worktree_path("epic", "epic_001", trunk=root)
    completed = read_doc("epic_001", root=first)
    completed.meta.status = "completed"
    completed.meta.path = root / completed_rel
    completed.body += "\n" + ("Completed implementation detail unique to this plan.\n" * 100)
    completed.meta.path.parent.mkdir(parents=True, exist_ok=True)
    completed.meta.path.write_text(render_doc(completed), encoding="utf-8")
    subprocess.run(["git", "rm", "--", active_rel], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "--", completed_rel], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "complete first epic", "--", active_rel, completed_rel],
        cwd=root, check=True, capture_output=True,
    )

    result = update_integration_branch("epic_002", root=root)
    assert result.ok
    assert not (second / active_rel).exists()
    assert list_board(second).by_id["epic_001"].status == "completed"
    assert read_doc("epic_002", root=second).meta.status == "active"
    assert subprocess.run(
        ["git", "status", "--porcelain"], cwd=second, check=True,
        capture_output=True, text=True,
    ).stdout == ""


def _seed_predecessor_review(root: Path, feature_id: str) -> None:
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    state: dict[str, object] = {}
    if path.is_file():
        state = json.loads(path.read_text(encoding="utf-8"))
    state[feature_id] = {
        "url": f"https://github.example/o/r/pull/{feature_id}",
        "number": "1",
        "forge": "github",
        "source_branch": integration_branch("feature", feature_id),
        "target_branch": integration_branch("epic", "epic_001"),
        "draft": False,
        "closed": False,
    }
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def test_persisted_feature_base_survives_room_settings_change(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    _selected_doc(root, id="feat_001", title="Feature A", tier="feature", parent="epic_001")
    assert activate_epic("epic_001", "human", root=root).ok
    write_stacked_pr_enabled("epic_001", True, root=root)
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    from cascade.board.store import move_doc

    move_doc("feat_001", "completed", root=root)
    _selected_doc(
        root,
        id="feat_002",
        title="Feature B",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    _seed_predecessor_review(root, "feat_001")
    approve_board_feature(root, "feat_002")
    assert dispatch_feature("feat_002", "human", root=root).ok

    write_stacked_pr_enabled("epic_001", False, root=root)

    selection = read_feature_dispatch_selection("feat_002", root=root)
    assert selection is not None
    assert selection.base_branch == integration_branch("feature", "feat_001")

    inspection = inspect_branch_synchronization("feat_002", root=root)
    assert inspection.ok and inspection.state is not None
    assert inspection.state.base_branch == integration_branch("feature", "feat_001")


    predecessor = integration_worktree_path("feature", "feat_001", trunk=root)
    dependent = integration_worktree_path("feature", "feat_002", trunk=root)

    def git(repo, *args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    original = git(dependent, "rev-parse", "HEAD")
    before = git(predecessor, "rev-parse", "HEAD")
    (predecessor / "product.py").write_text("changed = True")
    git(predecessor, "add", "product.py")
    git(predecessor, "commit", "-m", "unreviewed product")
    refused = update_integration_branch("feat_002", root=root)
    assert refused.reason == "product_divergence", refused
    assert git(dependent, "rev-parse", "HEAD") == original
    git(predecessor, "revert", "--no-edit", "HEAD")
    assert git(predecessor, "diff", before, "HEAD") == ""
    plan = next((predecessor / "docs/features").rglob("feat_001*.md"))
    with plan.open("a") as stream:
        stream.write("\nReviewed lifecycle note.\n")
    git(predecessor, "commit", "-am", "record predecessor lifecycle evidence")
    advanced = git(predecessor, "rev-parse", "HEAD")
    changed_plan = str(plan.relative_to(predecessor))
    dirty = predecessor / "unfinished.txt"
    dirty.write_text("pending")
    blocked = update_integration_branch("feat_002", root=root)
    assert not blocked.ok and original in blocked.detail and advanced in blocked.detail
    assert blocked.owner_action and dirty.read_text() == "pending"
    assert git(dependent, "rev-parse", "HEAD") == original
    dirty.unlink()
    result = update_integration_branch("feat_002", root=root)
    assert result.ok, result
    assert git(dependent, "diff", "--name-only", original, "HEAD") == changed_plan
    assert git(dependent, "diff", advanced, "HEAD", "--", changed_plan) == ""
    assert git(dependent, "show", "-s", "--format=%P") == f"{original} {advanced}"
    assert update_integration_branch("feat_002", root=root).no_op


def test_dirty_index_blocks_update(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    (feat_wt / "dirty.txt").write_text("staged\n", encoding="utf-8")
    subprocess.run(["git", "add", "dirty.txt"], cwd=feat_wt, check=True, capture_output=True)

    inspection = inspect_branch_synchronization("feat_001", root=root)
    assert inspection.update_blocked_reason == "dirty_index"
    result = update_integration_branch("feat_001", root=root)
    assert not result.ok and result.reason == "dirty_index"
    action = load_action("feat_001:integration_branch_update", root=root)
    assert action is not None
    assert action["recovery"]["owning_team"] == {
        "kind": "epic_team",
        "work_id": "epic_001",
    }
    events, _ = read_events("epic_001", 0, root=root)
    assert [event.type for event in events].count("BranchActionRecoveryRequested") == 1

    assert not update_integration_branch("feat_001", root=root).ok
    events, _ = read_events("epic_001", 0, root=root)
    assert [event.type for event in events].count("BranchActionRecoveryRequested") == 1


def test_untracked_reports_local_changes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    (feat_wt / "scratch.txt").write_text("untracked\n", encoding="utf-8")

    inspection = inspect_branch_synchronization("feat_001", root=root)
    assert inspection.update_blocked_reason == "local_changes"


def test_untracked_managed_runtime_sidecar_does_not_block_update(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    sidecar = feat_wt / "docs/_war_room/chat/feat_001.jsonl"
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    sidecar.write_text('{"author":"system"}\n', encoding="utf-8")

    inspection = inspect_branch_synchronization("feat_001", root=root)
    assert inspection.update_blocked_reason is None


def test_untracked_comment_sidecar_does_not_block_update(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    sidecar = feat_wt / "docs/_comments/feat_001.jsonl"
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    sidecar.write_text('{"author":"human"}\n', encoding="utf-8")

    inspection = inspect_branch_synchronization("feat_001", root=root)
    assert inspection.update_blocked_reason is None


def test_conflict_aborts_and_restores_head(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    epic_wt = integration_worktree_path("epic", "epic_001", trunk=root)
    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    rel = "conflict.txt"
    _commit_on_branch(epic_wt, "epic/epic_001", rel, "base side\n", "epic change")
    _commit_on_branch(feat_wt, "feat/feat_001", rel, "work side\n", "feature change")

    pre = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=feat_wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    result = update_integration_branch("feat_001", root=root)
    assert not result.ok
    assert result.reason == "branch_conflict"
    assert result.conflict_paths == (rel,)

    post = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=feat_wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert post == pre
    merge_head = subprocess.run(
        ["git", "rev-parse", "-q", "MERGE_HEAD"],
        cwd=feat_wt,
        capture_output=True,
    )
    assert merge_head.returncode != 0


def test_epic_team_can_retry_owned_branch_update_and_complete_incident(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    assert activate_epic("epic_001", "human", root=root).ok
    assert update_integration_branch("epic_001", root=root).ok
    epic_wt = integration_worktree_path("epic", "epic_001", trunk=root)

    _commit_on_branch(
        epic_wt, "epic/epic_001", "conflict.txt", "epic side\n", "epic change"
    )
    _commit_on_branch(root, "main", "conflict.txt", "trunk side\n", "trunk change")

    failed = update_integration_branch("epic_001", root=root)
    assert not failed.ok and failed.reason == "branch_conflict"
    assert failed.conflict_paths == ("conflict.txt",)
    assert "Epic team for epic_001" in failed.owner_action
    action_id = "epic_001:integration_branch_update"
    action = load_action(action_id, root=root)
    assert action is not None
    assert action["recovery_state"] == "awaiting_owner_decision"
    assert action["recovery"]["evidence"]["observed_refs"] == failed.detail

    merge = subprocess.run(
        ["git", "merge", "main", "--no-edit"],
        cwd=epic_wt,
        check=False,
        capture_output=True,
    )
    assert merge.returncode != 0
    (epic_wt / "conflict.txt").write_text("resolved\n", encoding="utf-8")
    subprocess.run(["git", "add", "conflict.txt"], cwd=epic_wt, check=True)
    subprocess.run(
        ["git", "commit", "-m", "resolve owned branch update"],
        cwd=epic_wt,
        check=True,
        capture_output=True,
    )
    move_doc("epic_001", "completed", root=epic_wt)
    assert inspect_branch_synchronization("epic_001", root=root).reason == "not_active"

    completed = retry_integration_branch_update(
        action_id, epic_id="epic_001", root=root
    )
    assert completed["recovery_state"] == "completed"
    assert completed["attempt_count"] == 1
    recovered_inspection = inspect_branch_synchronization(
        "epic_001", root=root, allow_completed_recovery=True
    )
    assert recovered_inspection.state is not None
    assert recovered_inspection.state.behind == 0

    assert retry_integration_branch_update(
        action_id, epic_id="epic_001", root=root
    ) == completed
    with pytest.raises(PermissionError, match="different team"):
        retry_integration_branch_update(action_id, epic_id="epic_999", root=root)


def test_task_update_uses_parent_feature_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)

    feat_wt = integration_worktree_path("feature", "feat_001", trunk=root)
    _commit_on_branch(feat_wt, "feat/feat_001", "feature.txt", "feature\n", "feature work")

    inspection = inspect_branch_synchronization("task_001", root=root)
    assert inspection.ok and inspection.state is not None
    assert inspection.state.base_branch == integration_branch("feature", "feat_001")
    assert inspection.state.behind > 0

    assert update_integration_branch("task_001", root=root).ok


def test_concurrent_writer_after_merge_abort_keeps_commit_and_edits(tmp_path, monkeypatch):
    from cascade.workspace import branch_synchronization as sync

    root = make_repo(tmp_path)
    _initial_commit(root)
    _stacked_board(root)
    epic = integration_worktree_path("epic", "epic_001", trunk=root)
    feature = integration_worktree_path("feature", "feat_001", trunk=root)
    _commit_on_branch(epic, "epic/epic_001", "change", "epic", "epic change")
    _commit_on_branch(feature, "feat/feat_001", "change", "feature", "feature change")
    run = sync._run

    def interleave(args, repo, **options):
        result = run(args, repo, **options)
        if args == ["merge", "--abort"] and result.returncode == 0:
            _commit_on_branch(feature, "feat/feat_001", "work", "committed", "other writer")
            (feature / "work").write_text("unstaged")
            (feature / "notes").write_text("untracked")
        return result

    monkeypatch.setattr(sync, "_run", interleave)
    result = update_integration_branch("feat_001", root=root)
    assert not result.ok and result.reason == "target_changed"
    assert run(["show", "HEAD:work"], feature).stdout == "committed"
    assert (feature / "work").read_text() == "unstaged"
    assert (feature / "notes").read_text() == "untracked"


@pytest.mark.parametrize("missing_at", [None, "initial", "pushed", "registered"])
def test_late_stack_advances_require_current_coverage(tmp_path: Path, monkeypatch, missing_at) -> None:
    """Carry a queued delivery across late stack movement and a lost forge response."""
    from concurrent.futures import ThreadPoolExecutor
    from unittest.mock import Mock

    import cascade.review as review
    from cascade.boss.rollup import write_closeout
    from cascade.feature.publication import (
        StackPublicationRefusal,
        prepare_feature_publication,
        validate_feature_publication,
    )
    from cascade.review import ensure_feature_review
    from cascade.task.action_recovery import publication_task_receipts
    from cascade.task.execution import mark_awaiting_merge
    from cascade.task.git_tools import swe_commit
    from cascade.task.worktree import get_task_run
    from cascade.task_rollup import queue_task_merge, retry_pending_task_merges
    from cascade.tracking import MergeRequest

    kickoff = Mock()
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", kickoff)
    root = make_repo(tmp_path)
    _initial_commit(root)
    _selected_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    features = ["feat_001", "feat_002", "feat_003", "feat_004"]
    for index, fid in enumerate(features):
        _selected_doc(root, id=fid, title=fid, tier="feature", parent="epic_001",
                      depends_on=features[:index])
    assert activate_epic("epic_001", "human", root=root).ok
    write_stacked_pr_enabled("epic_001", True, root=root)
    _selected_doc(root, id="task_004", title="Deliver", tier="task", parent=features[-1])
    for fid in features[:3]:
        approve_board_feature(root, fid)
        assert dispatch_feature(fid, "human", root=root).ok
        if fid != "feat_003":
            move_doc(fid, "completed", root=root)
            _seed_predecessor_review(root, fid)

    def git(repo, *args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    first, second, join = [
        integration_worktree_path("feature", fid, trunk=root) for fid in features[:3]
    ]
    original = git(join, "rev-parse", "HEAD")
    reviews = root / ".cascade/reviews.json"
    identity = reviews.read_bytes()
    paths = []
    for repo, fid in zip((first, second), features):
        plan = next((repo / "docs/features").rglob(f"{fid}*.md"))
        paths.append(str(plan.relative_to(repo)))
        with plan.open("a") as stream:
            stream.write(f"\nEvidence for {fid}.\n")
        git(repo, "commit", "-am", "advance lifecycle")
    earlier = git(first, "rev-parse", "HEAD")
    later = git(second, "rev-parse", "HEAD")
    refusal = update_integration_branch("feat_003", root=root)
    assert refusal.reason == "uncovered_dependency", refusal
    assert earlier in refusal.detail and later in refusal.detail
    assert git(join, "rev-parse", "HEAD") == original
    git(second, "merge", "--no-edit", earlier)
    covering = git(second, "rev-parse", "HEAD")
    def tree(revision, repo=join):
        return dict(line.split("\t", 1)[::-1] for line in git(repo, "ls-tree", "-r", revision).splitlines())

    expected = tree(original)
    incoming = tree(covering)
    for path in paths:
        expected[path] = incoming[path]
    result = update_integration_branch("feat_003", root=root)
    assert result.ok, result
    assert tree("HEAD") == expected
    assert git(join, "branch", "--show-current") == "feat/feat_003"
    for head in (original, earlier, later, covering):
        git(join, "merge-base", "--is-ancestor", head, "HEAD")
    assert sorted(git(join, "diff", "--name-only", original, "HEAD").splitlines()) == sorted(paths)
    assert list_board(join).by_id["feat_003"].depends_on == features[:2]
    assert reviews.read_bytes() == identity
    assert update_integration_branch("feat_003", root=root).no_op

    move_doc("feat_003", "completed", root=root)
    _seed_predecessor_review(root, "feat_003")
    identities = reviews.read_bytes()
    approve_board_feature(root, "feat_004")
    assert dispatch_feature("feat_004", "human", root=root).ok
    final = integration_worktree_path("feature", "feat_004", trunk=root)
    assert dispatch_task("task_004", "human", root=root).ok
    run = get_task_run("task_004")
    (run.worktree / "result.py").write_text("VALUE = 4\n")
    swe_commit("deliver result", task_id="task_004", task_run=run, root=root)
    delivered = git(final, "rev-parse", "HEAD")
    plan = next((join / "docs/features").rglob("feat_003*.md"))
    with plan.open("a") as stream:
        stream.write("\nFinal review evidence.\n")
    git(join, "commit", "-am", "record review")
    base = git(join, "rev-parse", "HEAD")
    expected_tree = tree(delivered, final)
    relative = str(plan.relative_to(join))
    expected_tree[relative] = tree(base)[relative]

    def blocked(reason):
        before = git(final, "status", "--porcelain"), git(final, "diff"), git(root, "show-ref")
        result = update_integration_branch("feat_004", root=root)
        assert not result.ok and result.reason == reason, result
        assert delivered in result.detail and git(join, "rev-parse", "HEAD") in result.detail
        assert "feat_004" in result.owner_action and result.owner_action.partition(": ")[2]
        assert before == (git(final, "status", "--porcelain"), git(final, "diff"), git(root, "show-ref"))

    reviews.unlink()
    blocked("missing_authority")
    reviews.write_bytes(identities)
    with monkeypatch.context() as patch:
        patch.setattr("cascade.workspace.branch_synchronization._graph_has_inflight_turn",
                      lambda owner, *args, **kwargs: owner == "feat_003")
        blocked("busy")
    (join / "README.md").write_text("local edits")
    blocked("local_changes")
    git(join, "restore", "README.md")
    (join / "result.py").write_text("conflict")
    git(join, "add", "result.py")
    git(join, "commit", "-m", "conflicting product")
    blocked("product_divergence")
    git(join, "revert", "--no-edit", "HEAD")
    base = git(join, "rev-parse", "HEAD")
    result = update_integration_branch("feat_004", root=root)
    assert result.ok, result
    assert tree("HEAD", final) == expected_tree
    assert list_board(final).by_id["feat_004"].depends_on == features[:3]
    assert reviews.read_bytes() == identities
    mark_awaiting_merge("task_004", root=root)
    evidence = dict(task_id="task_004", deliverable_sha=git(run.worktree, "rev-parse", "HEAD"),
                    feature_base_sha=git(final, "rev-parse", "HEAD"))
    queue_task_merge("task_004", root=root, delivery_evidence=evidence)

    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    with monkeypatch.context() as paused:
        paused.setattr(review, "ensure_feature_review", lambda *args, **kwargs: None)
        assert retry_pending_task_merges(root) == ["task_004"]
    assert publication_task_receipts(["task_004"], root=root)["task_004"] == evidence
    write_closeout("feat_004", "Delivered result.py.", root=final)
    expected_tree = tree("feat/feat_004", root)
    assert expected_tree[relative] == tree(base)[relative]
    assert git(root, "show", "feat/feat_004:result.py") == "VALUE = 4"

    remote = tmp_path / "forge.git"
    git(root, "init", "--bare", str(remote))
    git(root, "remote", "add", "origin", str(remote))
    git(remote, "config", "core.logAllRefUpdates", "true")
    git(join, "push", "origin", "feat/feat_003")
    prior_tips = git(root, "reflog", "show", "--format=%H", "feat/feat_004")
    opened = []

    def create(repo, **kwargs):
        opened.append(MergeRequest("https://example.test/review/4", "4", "github",
                                   kwargs["source_branch"], kwargs["target_branch"], False))
        raise OSError("lost forge response")

    monkeypatch.setattr(review, "create_merge_request", create)
    monkeypatch.setattr(review, "find_merge_request", lambda *args, **kwargs: next(iter(opened), None))
    def snapshot(repo, request):
        return {
            "url": request.url, "state": "open",
            "source_branch": request.source_branch, "target_branch": request.target_branch,
            "source_revision": git(remote, "rev-parse", request.source_branch),
            "target_revision": git(remote, "rev-parse", request.target_branch),
        }

    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)

    def validate():
        return validate_feature_publication(
            "feat_004", source_root=final, source_ref="feat/feat_004",
            base_ref="feat/feat_003", expected_task_ids=["task_004"],
        )

    def check_receipt_refusal():
        ledger = root / ".cascade/executions.json"
        original = ledger.read_bytes()
        source = git(final, "rev-parse", "HEAD")
        registry = reviews.read_bytes()
        registry_stat = reviews.stat()
        local_refs = git(root, "show-ref")
        remote_refs = git(remote, "show-ref")
        requests = list(opened)
        invalid = "invalid_completed_task_receipt task_004"
        changed = invalid if missing_at == "initial" else "task_receipts_changed"
        operations = [lambda: prepare_feature_publication("feat_004", root=root), validate]
        # A registered review lookup only returns the stored identity.
        if missing_at != "registered":
            operations.append(lambda: ensure_feature_review("feat_004", root=root))

        for replacement, reason in (
            (None, invalid),
            (dict(evidence, task_id="task_wrong"), invalid),
            (dict(evidence, deliverable_sha="invalid-sha"), invalid),
            (dict(evidence, deliverable_sha=base), changed),
        ):
            payload = json.loads(original)
            metadata = payload["actions"]["task_004:queued_merge"]["metadata"]
            if replacement is None:
                del metadata["final_validation"]
            else:
                metadata["final_validation"] = replacement
            operator_bytes = json.dumps(payload, indent=2).encode() + b"\n"
            ledger.write_bytes(operator_bytes)
            for operation in operations:
                with pytest.raises(StackPublicationRefusal) as caught:
                    operation()
                refusal = caught.value
                assert refusal.owner == "feat_004"
                assert (refusal.source_head, refusal.target_head) == (source, base)
                assert refusal.prerequisite == (
                    "reconcile the selected predecessor and verify the original review and Task receipts"
                )
                assert str(refusal) == (
                    f"feat_004: {reason} source={source} target={base}; {refusal.prerequisite}"
                )
                assert refusal.reason == reason
                assert ledger.read_bytes() == operator_bytes
                assert git(root, "show-ref") == local_refs
                assert git(remote, "show-ref") == remote_refs
                assert reviews.read_bytes() == registry
                assert reviews.stat() == registry_stat
                assert opened == requests
                kickoff.assert_not_called()
        ledger.write_bytes(original)

    kickoff.reset_mock()
    if missing_at == "initial":
        check_receipt_refusal()

    history = prepare_feature_publication("feat_004", root=root)
    assert history.base_sha == base and history.task_ids == ("task_004",)
    assert tree("feat/feat_004", root) == expected_tree

    pin = "refs/cascade/publication-recovery/feat_004-stack"
    saved = git(root, "rev-parse", pin)
    assert json.loads(git(root, "cat-file", "blob", saved))["evidence"]["receipts"] == {"task_004": evidence}

    def check_restart():
        ledger = root / ".cascade/executions.json"
        original = ledger.read_bytes()
        payload = json.loads(original)
        metadata = payload["actions"]["task_004:queued_merge"]["metadata"]
        for replacement in (None, dict(evidence, deliverable_sha=base)):
            if replacement is None:
                metadata.pop("final_validation")
            else:
                metadata["final_validation"] = replacement
            ledger.write_text(json.dumps(payload))
            with pytest.raises(StackPublicationRefusal):
                prepare_feature_publication("feat_004", root=root)
            assert git(root, "rev-parse", pin) == saved
            assert git(final, "rev-parse", "HEAD") == history.tip_sha
        ledger.write_bytes(original)
        git(join, "commit", "--allow-empty", "-m", "advance target")
        with pytest.raises(StackPublicationRefusal, match="target_changed"):
            prepare_feature_publication("feat_004", root=root)
        git(join, "reset", "--hard", base)
        assert prepare_feature_publication("feat_004", root=root) == history

    check_restart()
    with pytest.raises(OSError, match="lost forge response"):
        ensure_feature_review("feat_004", root=root)
    assert git(remote, "rev-parse", "feat/feat_004") == history.tip_sha
    if missing_at == "pushed":
        check_receipt_refusal()
        assert git(remote, "rev-parse", "feat/feat_004") == history.tip_sha
    check_restart()
    with ThreadPoolExecutor(max_workers=2) as pool:
        retries = [pool.submit(prepare_feature_publication, "feat_004", root=root) for _ in range(2)]
        assert [retry.result() for retry in retries] == [history, history]
    assert git(root, "rev-parse", pin) == saved
    for _ in range(2):
        assert ensure_feature_review("feat_004", root=root) == opened[0]
    if missing_at == "registered":
        registered = reviews.stat()
        check_receipt_refusal()
        assert prepare_feature_publication("feat_004", root=root).tip_sha == history.tip_sha
        assert validate() == history
        assert ensure_feature_review("feat_004", root=root) == opened[0]
        assert git(root, "rev-parse", pin) == saved
        assert reviews.stat() == registered

    assert git(root, "reflog", "show", "--format=%H", "feat/feat_004") == history.tip_sha + "\n" + prior_tips
    assert git(remote, "reflog", "show", "--format=%H", "feat/feat_004") == history.tip_sha
    kickoff.assert_not_called()
    assert len(opened) == 1
    assert opened[0].target_branch == "feat/feat_003"
    assert tree("feat/feat_004", remote) == expected_tree
    assert publication_task_receipts(["task_004"], root=root)["task_004"] == evidence
    for fid, record in json.loads(identities).items():
        assert json.loads(reviews.read_bytes())[fid] == record
