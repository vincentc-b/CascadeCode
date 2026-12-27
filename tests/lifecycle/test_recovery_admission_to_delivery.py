"""System recovery from stale Task admission through queued delivery."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import (
    DiscoveredModel,
    ProviderCompatibilityEvidence,
)
from cascade.approvals import approve_feature
from cascade.board.store import (
    board_scan_snapshot,
    read_doc,
    scan_physical_board,
    write_doc,
)
from cascade.feature.mint import mint_task
from cascade.feature.readiness_evidence import approval_evidence
from cascade.feature.recovery import recovery_status
from cascade.task.action_recovery import load_action
from cascade.task.execution import execution_view
from cascade.task.git_tools import swe_commit, swe_run_tests
from cascade.task.wiring import on_tests_finished
from cascade.task.worktree import clear_task_runs, get_task_run
from cascade.task_rollup import pending_task_merges, retry_pending_task_merges
from cascade.war_room.serialize import project_attempt_evidence
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task, read_events
from cascade.workspace.architecture_review import ArchitectureProposalError
from cascade.workspace.integration_worktree import get_integration_worktree
from tests.support import add_doc, make_repo


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _select(doc, root: Path) -> None:
    roles = {
        "epic": ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"),
        "feature": ("feature_lead", "feature_architect", "swe"),
        "task": ("swe",),
    }[doc.meta.tier]
    doc.meta.provider = "codex"
    doc.meta.models = {role: "offered" for role in roles}
    write_doc(doc, root=root)


def _assert_physical_completion(task_id: str, *, root: Path) -> None:
    """The retained trunk card and authoritative owner card each move once."""

    feature_run = get_integration_worktree(root, "feature", "feat_001")
    assert feature_run is not None
    for checkout in (root, feature_run.path):
        board = scan_physical_board(checkout)
        assert sum(meta.id == task_id for meta in board.by_id.values()) == 1
        task = board.by_id[task_id]
        assert task.status == "completed"
        assert task.path.parent.name == "3_completed"


def _retry_after_restart(root: Path) -> list[str]:
    """Run an ordinary queued-delivery sweep in a fresh supervisor process."""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from pathlib import Path; import sys; "
                "from cascade.task_rollup import retry_pending_task_merges; "
                "print(','.join(retry_pending_task_merges(Path(sys.argv[1]))))"
            ),
            str(root),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return [task_id for task_id in result.stdout.strip().split(",") if task_id]


def _deliver(task_id: str, filename: str, *, root: Path) -> None:
    assert dispatch_task(task_id, "human", root=root).ok
    run = get_task_run(task_id)
    assert run is not None
    (run.worktree / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    (run.worktree / filename).write_text(f"{task_id}\n", encoding="utf-8")
    test_name = f"test_{Path(filename).stem}.py"
    (run.worktree / test_name).write_text(
        "from pathlib import Path\n\n"
        f"def test_value():\n    assert Path('{filename}').read_text().strip() == '{task_id}'\n",
        encoding="utf-8",
    )
    swe_commit(f"deliver {task_id}", task_id=task_id, task_run=run, root=root)
    result = swe_run_tests(
        cmd=["pytest", test_name, "-q"],
        task_id=task_id,
        task_run=run,
        root=root,
    )
    assert result["exit_code"] == 0, result
    on_tests_finished(task_id, result, root=root)
    assert pending_task_merges(root) == {task_id}
    # Prime the request-local projection before completion. The retained trunk
    # card must still move even though this snapshot continues to describe the
    # pre-merge owner projection for the lifetime of the request.
    with board_scan_snapshot():
        assert read_doc(task_id, root=root).meta.status == "active"
        assert retry_pending_task_merges(root) == [task_id]
    assert read_doc(task_id, root=root).meta.status == "completed"
    _assert_physical_completion(task_id, root=root)
    assert sum(
        event.type == "TaskMerged" and event.payload.get("task_id") == task_id
        for event in read_events("feat_001", 0, root=root)[0]
    ) == 1


@pytest.fixture(autouse=True)
def _deterministic_provider(monkeypatch: pytest.MonkeyPatch):
    now = time.time()
    inventory = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(DiscoveredModel(id="offered", display_name="Offered"),),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 300, 300),
    )
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )
    clear_task_runs()
    yield
    clear_task_runs()


def test_original_third_task_crosses_authorized_admission_and_delivery_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two deliveries change the plan; the original third Task resumes once."""

    # The scenario drives the SWE boundary synchronously; no model graph turn
    # remains in flight between its explicit tool calls.
    monkeypatch.setattr(
        "cascade.workspace.kickoff._graph_has_inflight_turn", lambda *_args, **_kwargs: False
    )
    root = make_repo(tmp_path)
    epic = add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    feature = add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _select(epic, root)
    _select(feature, root)
    assert activate_epic("epic_001", "human", root=root).ok
    approve_feature("feat_001", root=root)
    assert dispatch_feature("feat_001", "human", root=root).ok

    feature_run = get_integration_worktree(root, "feature", "feat_001")
    assert feature_run is not None
    tasks = [mint_task(f"Delivery {index}", feature_id="feat_001", root=root) for index in range(1, 4)]
    # Retain the operator/trunk cards that exist in the reproduced production
    # journey while the Feature worktree owns the authoritative copies.
    owner_feature = scan_physical_board(feature_run.path).by_id["feat_001"]
    feature_relative = owner_feature.path.relative_to(feature_run.path)
    retained_feature = root / feature_relative
    retained_feature.parent.mkdir(parents=True, exist_ok=True)
    retained_feature.write_bytes(owner_feature.path.read_bytes())
    for task_id in tasks:
        owner_task = scan_physical_board(feature_run.path).by_id[task_id]
        relative = owner_task.path.relative_to(feature_run.path)
        retained = root / relative
        retained.parent.mkdir(parents=True, exist_ok=True)
        retained.write_bytes(owner_task.path.read_bytes())
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n", encoding="utf-8")
    _git(root, "add", "cascade.toml", "docs/features", "docs/tasks")
    _git(root, "commit", "-m", "Retain operator task cards")
    _deliver(tasks[0], "one.txt", root=root)
    _deliver(tasks[1], "two.txt", root=root)

    # The second delivery changes approved scope. Architecture publication and
    # scope renewal remain separate gates for the already-minted third Task.
    plan = read_doc("feat_001", root=feature_run.path)
    plan.body += "\n\n## Acceptance requirements\n\nReconcile the delivered architecture.\n"
    write_doc(plan, root=feature_run.path)
    current = read_doc("feat_001", root=root)
    assert approval_evidence(current.meta, root=root)[0] == "stale"

    architecture_reason: str | None = "architecture_proposal_stale"
    provider_checks = 0

    def architecture_gate(*_args, **_kwargs):
        if architecture_reason:
            raise ArchitectureProposalError(architecture_reason, "refresh owner artifact")

    def provider_gate(*_args, **_kwargs):
        nonlocal provider_checks
        provider_checks += 1
        return None

    monkeypatch.setattr(
        "cascade.workspace.architecture_review.require_planning_architecture",
        architecture_gate,
    )
    monkeypatch.setattr("cascade.watchdog.dispatch._provider_preflight_refusal", provider_gate)

    for _ in range(2):
        assert dispatch_task(tasks[2], "boss", root=root).reason == architecture_reason
    refreshes = [
        event for event in read_events("feat_001", 0, root=root)[0]
        if event.type == "TaskPlanningEvidenceRefreshRequested"
    ]
    assert len(refreshes) == 1
    assert provider_checks == 0
    projected = project_attempt_evidence(execution_view(tasks[2], root=root))
    assert projected is not None
    blocker = projected["dispatch_blocker"]
    assert blocker["reason"] == "architecture_proposal_stale"
    assert blocker["accountable_role"] == "feature_architect"
    assert blocker["task_id"] == tasks[2]
    observation = projected["dispatch_observations"][-1]
    assert observation["reason"] == "architecture_proposal_stale"
    assert observation["owner"] == "watchdog"
    assert observation["next_action"] == "resolve_dispatch_refusal"

    architecture_reason = None
    assert dispatch_task(tasks[2], "boss", root=root).reason == "feature_approval_stale"
    assert provider_checks == 0
    state, revision = approval_evidence(read_doc("feat_001", root=root).meta, root=root)
    assert state == "stale"

    # A delegated planning edit changes the full owner artifact but not the
    # signed scope generation. It cannot renew the stale operator decision.
    delegated = read_doc("feat_001", root=feature_run.path)
    delegated.body += "\n\n## Task breakdown\n\n- Retain the original recovery Task identity.\n"
    write_doc(delegated, root=feature_run.path)
    delegated_state, delegated_revision = approval_evidence(
        read_doc("feat_001", root=root).meta, root=root
    )
    assert (delegated_state, delegated_revision) == ("stale", revision)
    assert dispatch_task(tasks[2], "boss", root=root).reason == "feature_approval_stale"
    assert provider_checks == 0
    assert get_task_run(tasks[2]) is None
    with pytest.raises(ValueError, match="scope changed"):
        approve_feature("feat_001", root=root, expected_scope_revision="obsolete")
    approve_feature("feat_001", root=root, expected_scope_revision=revision)
    assert approval_evidence(read_doc("feat_001", root=root).meta, root=root)[0] == "current"
    assert provider_checks == 1
    assert get_task_run(tasks[2]) is not None
    assert sum(
        event.type == "TaskDispatched"
        for event in read_events(tasks[2], 0, root=root)[0]
    ) == 1

    run = get_task_run(tasks[2])
    assert run is not None
    (run.worktree / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    (run.worktree / "three.txt").write_text(f"{tasks[2]}\n", encoding="utf-8")
    (run.worktree / "test_three.py").write_text(
        "from pathlib import Path\n\n"
        f"def test_value():\n    assert Path('three.txt').read_text().strip() == '{tasks[2]}'\n",
        encoding="utf-8",
    )
    swe_commit("deliver original third task", task_id=tasks[2], task_run=run, root=root)
    validation = swe_run_tests(
        cmd=["pytest", "test_three.py", "-q"], task_id=tasks[2], task_run=run, root=root
    )
    validation_runs = 1
    assert validation["exit_code"] == 0, validation
    on_tests_finished(tasks[2], validation, root=root)
    action_id = f"{tasks[2]}:queued_merge"
    first_action = load_action(action_id, root=root)

    # Move the clean target after validation. A fresh supervisor requests one
    # replacement generation; another fresh-process sweep is a no-op. The
    # original action and stale receipt remain as history without an attempt.
    (feature_run.path / "target-generation.txt").write_text(
        "architecture owner advanced target\n", encoding="utf-8"
    )
    _git(feature_run.path, "add", "target-generation.txt")
    _git(feature_run.path, "commit", "-m", "Advance delivery target")
    assert _retry_after_restart(root) == []
    assert _retry_after_restart(root) == []
    stale_action = load_action(action_id, root=root)
    assert stale_action["action_id"] == first_action["action_id"] == action_id
    assert stale_action["attempt_count"] == first_action["attempt_count"] == 0
    assert stale_action["metadata"]["final_validation"] == validation["final_validation"]
    assert pending_task_merges(root) == set()
    retry_events = [
        event
        for event in read_events(tasks[2], 0, root=root)[0]
        if event.type == "TaskValidationRetryRequested"
        and event.payload.get("reason") == "delivery_heads_moved"
    ]
    assert len(retry_events) == 1
    assert retry_events[0].payload["stale_validation"] == validation["final_validation"]
    assert validation_runs == 1
    assert provider_checks == 1

    replacement = swe_run_tests(
        cmd=["pytest", "test_three.py", "-q"], task_id=tasks[2], task_run=run, root=root
    )
    validation_runs += 1
    assert replacement["exit_code"] == 0, replacement
    assert replacement["final_validation"] != validation["final_validation"]
    on_tests_finished(tasks[2], replacement, root=root)
    original_action = load_action(action_id, root=root)
    assert original_action["action_id"] == action_id
    assert original_action["attempt_count"] == 0
    assert original_action["metadata"]["final_validation"] == replacement["final_validation"]
    assert pending_task_merges(root) == {tasks[2]}
    original_head = _git(feature_run.path, "rev-parse", "HEAD")

    # A dirty parent is an ownership wait. Repeated sweeps preserve its HEAD,
    # index, untracked bytes, validation, action identity and finite budget.
    tracked = feature_run.path / "owner-note.txt"
    untracked = feature_run.path / "owner-untracked.txt"
    tracked.write_text("staged owner bytes\n", encoding="utf-8")
    untracked.write_bytes(b"untracked owner bytes\x00")
    _git(feature_run.path, "add", tracked.name)
    original_index = _git(feature_run.path, "diff", "--cached", "--binary")
    for _ in range(2):
        assert retry_pending_task_merges(root) == []
    waiting = load_action(action_id, root=root)
    assert waiting["action_id"] == original_action["action_id"] == action_id
    assert waiting["attempt_count"] == original_action["attempt_count"] == 0
    assert waiting["metadata"]["final_validation"] == replacement["final_validation"]
    assert _git(feature_run.path, "rev-parse", "HEAD") == original_head
    assert _git(feature_run.path, "diff", "--cached", "--binary") == original_index
    assert untracked.read_bytes() == b"untracked owner bytes\x00"
    assert validation_runs == 2
    assert provider_checks == 1
    recovery = recovery_status(tasks[2], feature_id="feat_001", root=root)
    assert recovery["reason"] == "feature_checkout_dirty"
    assert recovery["delivery_wait"] == "feature_checkout_dirty"
    assert "Preserve and reconcile" in recovery["next_safe_step"]

    _git(feature_run.path, "stash", "push", "--include-untracked", "-m", "owner handoff")
    with board_scan_snapshot():
        assert read_doc(tasks[2], root=root).meta.status == "active"
        assert retry_pending_task_merges(root) == [tasks[2]]
    assert retry_pending_task_merges(root) == []
    completed = load_action(action_id, root=root)
    assert completed["action_id"] == action_id
    assert completed["attempt_count"] == 1
    assert completed["recovery_state"] == "completed"
    assert read_doc(tasks[2], root=root).meta.status == "completed"
    _assert_physical_completion(tasks[2], root=root)
    assert validation_runs == 2
    assert provider_checks == 1
    assert sum(
        event.type == "TaskMerged" and event.payload.get("task_id") == tasks[2]
        for event in read_events("feat_001", 0, root=root)[0]
    ) == 1
