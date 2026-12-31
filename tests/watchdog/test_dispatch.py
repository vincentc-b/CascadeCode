"""Dispatch law: principal, dependencies, cap, and skills."""

from pathlib import Path
import time

import pytest

from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from cascade.board import move_doc, pin_parent, read_doc, write_doc
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.watchdog import (
    activate_epic,
    dispatch_feature,
    dispatch_task,
    read_events,
    register_boot_hook,
    register_teardown_hook,
    watchdog_tick,
)
from cascade.workspace.integration_worktree import merged_board, merged_board_snapshot
from tests.support import add_doc as _add_doc, approve_board_feature, make_repo


@pytest.fixture(autouse=True)
def supported_inventory(monkeypatch: pytest.MonkeyPatch) -> None:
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
    from cascade.agent.discovery.types import ProviderCompatibilityEvidence

    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)


def add_doc(root: Path, **kwargs):
    doc = _add_doc(root, **kwargs)
    roles = {
        "epic": ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"),
        "feature": ("feature_lead", "feature_architect", "swe"),
        "task": ("swe",),
    }[doc.meta.tier]
    doc.meta.provider = "codex"
    doc.meta.models = {role: "offered" for role in roles}
    write_doc(doc, root=root)
    return read_doc(doc.meta.id, root=root)


def _activate_epic(root: Path, epic_id: str = "epic_001") -> None:
    from cascade.workspace.integration_worktree import get_integration_worktree

    if get_integration_worktree(root, "epic", epic_id) is not None:
        return
    assert activate_epic(epic_id, "human", root=root).ok


def _open_feature(root: Path, feat_id: str = "feat_001", *, epic_id: str = "epic_001") -> None:
    _activate_epic(root, epic_id)
    approve_board_feature(root, feat_id)
    assert dispatch_feature(feat_id, "human", root=root).ok


@pytest.mark.parametrize("artifacts", ["present", "branch_only", "absent", "dirty", "diverged", "checkpoint", "event"])
def test_activate_epic_reconciles_only_proven_unstarted_registration(tmp_path: Path, artifacts: str) -> None:
    import subprocess
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Returned epic", tier="epic", status="backlog")
    run = create_integration_worktree("epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root)
    if artifacts in {"branch_only", "absent"}:
        subprocess.run(["git", "worktree", "remove", str(run.path)], cwd=root, check=True, capture_output=True)
    if artifacts == "dirty":
        (run.path / "uncommitted.txt").write_text("preserve me")
    if artifacts == "diverged":
        (run.path / "unique.txt").write_text("preserve me")
        subprocess.run(["git", "add", "unique.txt"], cwd=run.path, check=True)
        subprocess.run(["git", "commit", "-m", "committed work"], cwd=run.path, check=True, capture_output=True)
    if artifacts == "checkpoint":
        from cascade.epic.checkpoint import checkpoint_path
        checkpoint = checkpoint_path("epic_001", root=root)
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        checkpoint.touch()
    if artifacts == "event":
        from datetime import datetime, timezone
        from cascade.watchdog.events import append_event
        from cascade.watchdog.types import Event
        append_event("epic_001", Event(type="EpicActivated", ts=datetime.now(timezone.utc), payload={}, dest="epic_001"), root=root)
    if artifacts == "absent":
        subprocess.run(["git", "branch", "-D", run.branch], cwd=root, check=True, capture_output=True)
    result = activate_epic("epic_001", "human", root=root)
    assert result.ok is (artifacts in {"present", "absent"})
    if artifacts not in {"present", "absent"}:
        assert result.reason == "existing_activation_run"
    else:
        assert result.event.type == "EpicActivated"
        assert run.path.is_dir()


def test_activate_epic_human_succeeds_and_boss_is_unauthorized(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Ready epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="epic_002", title="Boss epic", tier="epic", status="ready_to_plan")
    booted: list[str] = []
    register_boot_hook("epic", booted.append)

    result = activate_epic("epic_001", "human", root=root)
    assert result.ok is True
    assert result.reason is None
    assert result.event is not None
    assert result.event.type == "EpicActivated"
    assert result.event.payload["epic_id"] == "epic_001"
    assert result.event.payload["by"] == "human"
    assert result.event.dest == "epic_001"
    assert booted == ["epic_001"]
    activated = read_doc("epic_001", root=root)
    assert activated.meta.status == "active"
    assert activated.meta.path.parent.name == "2_active"

    refused = activate_epic("epic_002", "boss", root=root)
    assert refused.ok is False
    assert refused.reason == "unauthorized"
    assert refused.event is None
    assert booted == ["epic_001"]
    untouched = read_doc("epic_002", root=root)
    assert untouched.meta.status == "ready_to_plan"
    assert untouched.meta.path.parent.name == "1_backlog"
    queued, _offset = read_events("epic_002", 0, root=root)
    assert queued == []

    missing = activate_epic("epic_999", "human", root=root)
    assert missing.reason == "not_found"
    assert missing.event is None


def test_boot_hook_failure_keeps_move_and_event(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Hook epic", tier="epic")

    def boom(_work_id: str) -> None:
        raise RuntimeError("hook failed")

    register_boot_hook("epic", boom)
    with pytest.raises(RuntimeError, match="hook failed"):
        activate_epic("epic_001", "human", root=root)

    doc = read_doc("epic_001", root=root)
    assert doc.meta.status == "active"
    events, _offset = read_events("epic_001", 0, root=root)
    assert [event.type for event in events] == ["EpicActivated"]
    watchdog_tick(root)
    assert read_doc("epic_001", root=root).meta.status == "active"


def test_dispatch_feature_by_human_and_boss_and_unmet_deps(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    _activate_epic(root)
    booted: list[str] = []
    register_boot_hook("feature", booted.append)
    add_doc(root, id="feat_001", title="Human feature", tier="feature", parent="epic_001")
    add_doc(root, id="feat_002", title="Boss feature", tier="feature", parent="epic_001")
    add_doc(root, id="feat_004", title="Unfinished dep", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="feat_003",
        title="Waiting feature",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_004"],
    )

    approve_board_feature(root, "feat_001")
    approve_board_feature(root, "feat_002")
    human = dispatch_feature("feat_001", "human", root=root)
    boss = dispatch_feature("feat_002", "boss", root=root)
    # Stacking orders publication. Independent Features may start together.
    for result, actor, feature in ((human, "human", "feat_001"), (boss, "boss", "feat_002")):
        assert result.ok and result.event is not None
        assert result.event.type == "FeatureReadyToPlan"
        assert result.event.payload["by"] == actor
        assert result.event.payload["feature_id"] == feature
        assert read_doc(feature, root=root).meta.status == "active"
    assert booted == ["feat_001", "feat_002"]

    refused = dispatch_feature("feat_003", "human", root=root)
    assert refused.ok is False
    assert refused.reason == "dependency_unmet"
    assert refused.event is None
    waiting = read_doc("feat_003", root=root)
    assert waiting.meta.status == "backlog"
    assert waiting.meta.path.parent.name == "1_backlog"
    queued, _offset = read_events("feat_003", 0, root=root)
    assert queued == []


def test_dispatch_feature_refuses_unapproved(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    _activate_epic(root)
    add_doc(root, id="feat_001", title="Needs approval", tier="feature", parent="epic_001")

    refused = dispatch_feature("feat_001", "human", root=root)
    assert refused.ok is False
    assert refused.reason == "not_approved"
    assert refused.event is None
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"

    approve_board_feature(root, "feat_001")
    started = dispatch_feature("feat_001", "human", root=root)
    assert started.ok is True
    assert started.event is not None


def test_dispatch_feature_refuses_while_sibling_awaits_merge(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    _activate_epic(root)
    write_stacked_pr_enabled("epic_001", False, root=root)
    add_doc(
        root,
        id="feat_001",
        title="Under review",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(root, id="feat_002", title="Next feature", tier="feature", parent="epic_001")
    state = root / ".cascade" / "reviews.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        '{"feat_001": {"closed": false, "url": "https://github.example/pull/1"}}\n',
        encoding="utf-8",
    )

    approve_board_feature(root, "feat_002")
    result = dispatch_feature("feat_002", "human", root=root)

    assert result.ok is False
    assert result.reason == "feature_awaiting_merge"
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"


def test_dispatch_task_emits_and_boots(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001")
    _open_feature(root)
    booted: list[str] = []
    torn: list[str] = []

    def _boot(work_id: str) -> None:
        booted.append(work_id)
        watchdog_tick(root)

    register_boot_hook("task", _boot)
    register_teardown_hook("task", torn.append)

    config = root / "cascade.toml"
    previous = config.read_text() if config.exists() else ""
    config.write_text(previous + "\n[architecture]\nrequire_planning_evidence = true\n")
    from cascade.task.execution import execution_view
    # Architecture policy applies to the plan, not each implementation attempt.
    result = dispatch_task("task_001", "human", root=root)
    assert result.ok is True
    assert result.reason is None
    assert result.event is not None
    assert result.event.type == "TaskDispatched"
    assert result.event.payload["id"] == "task_001"
    assert result.event.payload["task_id"] == "task_001"
    assert result.event.payload["feature_id"] == "feat_001"
    assert result.event.payload["by"] == "human"
    assert result.event.payload["skills"] == []
    assert booted == ["task_001"]
    assert torn == []
    assert read_doc("task_001", root=root).meta.status == "active"
    saved, _offset = read_events("task_001", 0, root=root)
    assert [event.type for event in saved] == ["TaskDispatched"]
    promoted = execution_view("task_001", root=root)["stage_observations"][0]
    assert promoted["stage"] == "eligibility"
    assert promoted["eligible"] is True
    assert promoted["attempt_id"]


def test_dispatch_task_refreshes_parent_pin_after_feature_plan_changes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)

    from cascade.workspace.integration_worktree import get_integration_worktree

    feature_run = get_integration_worktree(root, "feature", "feat_001")
    assert feature_run is not None
    feature_root = feature_run.path
    add_doc(feature_root, id="task_001", title="Task", tier="task", parent="feat_001")
    pin_parent("task_001", "feat_001", root=feature_root)
    old_pin = read_doc("task_001", root=feature_root).meta.parent_rev

    feature = read_doc("feat_001", root=feature_root)
    feature.body += (
        "\n\n## Architecture and verification plan\n\nTrace the changed C4 views.\n"
        "\n## Diagram impact inventory and design review\n\nVerify the proposed changes.\n"
        "\n## Task breakdown\n\nClarify the implementation sequence.\n"
    )
    write_doc(feature, root=feature_root)
    current_feature_sha = read_doc("feat_001", root=feature_root).sha
    assert old_pin != current_feature_sha

    booted: list[str] = []
    register_boot_hook("task", booted.append)
    result = dispatch_task("task_001", "boss", root=root)

    assert result.ok
    assert booted == ["task_001"]
    assert read_doc("task_001", root=feature_root).meta.parent_rev == current_feature_sha


def test_independent_recheck_after_closeout_dispatches_once(tmp_path):
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.task.execution import execution_view

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)
    feature = read_doc("feat_001", root=root)
    owner = feature.meta.path.parents[3]
    accepted = approval_evidence(feature.meta, root=root)
    receipt = root / ".cascade/feature_approvals.json"
    before = receipt.read_bytes()
    add_doc(owner, id="task_001", title="Implementation", tier="task", parent="feat_001", status="completed")
    add_doc(owner, id="task_002", title="Recheck", tier="task", parent="feat_001", depends_on=["task_001"])
    feature.meta.children = ["task_001", "task_002"]
    feature.body += ("\n\n## Closeout\n\nImplementation landed.\n\n"
                     "## Scoped independent recheck request\n\nVerify the original criteria.")
    feature.body += "\n\n## Final integrated Feature review\n\nAll verification Tasks completed."
    feature.body += "\n\n## Unexpected integration constraint\n\nRequire idempotent delivery."
    write_doc(feature, root=owner)
    assert approval_evidence(feature.meta, root=root) == accepted
    assert dispatch_task("task_002", "boss", root=root).ok
    assert not dispatch_task("task_002", "boss", root=root).ok
    assert "dispatch_blocker" not in execution_view("task_002", root=root)
    assert receipt.read_bytes() == before
    events, _ = read_events("task_002", 0, root=root)
    assert sum(e.type == "TaskDispatched" for e in events) == 1


def test_ready_task_recovers_stale_architecture_and_scope_approval(tmp_path, monkeypatch):
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.task.execution import execution_view

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)
    feature = read_doc("feat_001", root=root)
    feature_root = feature.meta.path.parents[3]
    original_approval = feature.meta.approved_at
    add_doc(feature_root, id="task_001", title="Task", tier="task", parent="feat_001")
    feature.body += "\n\n## Acceptance requirements\n\nRequire an additional integration check.\n"
    write_doc(feature, root=feature_root)
    current = read_doc("feat_001", root=root)
    assert approval_evidence(current.meta, root=root)[0] == "current"
    assert current.meta.approved_at == original_approval


    def stale_architecture(*args, **kwargs):
        pytest.fail("Task dispatch must not request new planning evidence")

    monkeypatch.setattr("cascade.workspace.architecture_review.require_planning_architecture", stale_architecture)
    # A corrupt checkout still requires repair, without a new approval.
    from tests.support import commit_board

    proposal = feature_root / "docs/features/2_active/_planning/feat_001_architecture_proposal.md"
    proposal.parent.mkdir(parents=True, exist_ok=True)
    proposal.write_text("---\nid: broken\n---\n")
    commit_board(feature_root, message="Malformed card in the planning directory")
    refusal = dispatch_task("task_001", "boss", root=root)
    assert refusal.reason == "task_checkout_history_refused"
    blocker = execution_view("task_001", root=root)["dispatch_blocker"]
    assert blocker["reason"] == refusal.reason
    assert proposal.name in blocker["detail"]
    assert read_doc("task_001", root=root).meta.status == "backlog"
    assert not read_events("task_001", 0, root=root)[0]
    proposal.write_text("# Feature architecture proposal\n")
    commit_board(feature_root, message="Restore the prose planning artifact")
    assert dispatch_task("task_001", "boss", root=root).ok
    assert not dispatch_task("task_001", "boss", root=root).ok
    assert "dispatch_blocker" not in execution_view("task_001", root=root)


@pytest.mark.parametrize("change_task_pin", [False, True])
def test_task_boot_uses_the_feature_revision_admitted_at_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change_task_pin: bool
) -> None:
    from cascade.feature.mint import mint_task
    from cascade.task.execution import execution_view
    from cascade.task.wiring import install_task_wiring
    from cascade.workspace.kickoff import kickoff_turn
    from cascade.workspace.types import KickoffReason

    root = make_repo(tmp_path, role_skills=True)
    from tests.support import commit_board
    commit_board(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)
    feature = read_doc("feat_001", root=root)
    feature_root = feature.meta.path.parents[3]
    task_id = mint_task("First task", feature_id="feat_001", root=root)
    starts: list[str] = []
    sibling_minted = False
    monkeypatch.setattr(
        "cascade.workspace.kickoff._invoke_role_turn",
        lambda work_id, _tier, **_kwargs: starts.append(work_id),
    )

    def mint_sibling_before_boot(work_id: str) -> None:
        nonlocal sibling_minted
        assert work_id == task_id
        if sibling_minted:
            return
        mint_task("Second task", feature_id="feat_001", root=root)
        sibling_minted = True
        task = read_doc(task_id, root=feature_root)
        current_feature = read_doc("feat_001", root=feature_root)
        assert task.meta.parent_rev != current_feature.sha
        if change_task_pin:
            task.meta.parent_rev = current_feature.sha
            write_doc(task, root=feature_root)
        # A queue delivery racing the boot hook cannot start the model early.
        kickoff_turn(KickoffReason(kind="queue_event", work_id=task_id, by="watchdog", root=root))
        assert starts == []

    register_boot_hook("task", mint_sibling_before_boot)
    install_task_wiring(root)
    result = dispatch_task(task_id, "boss", root=root)

    assert result.ok and result.event is not None
    task = read_doc(task_id, root=feature_root)
    events, _ = read_events("feat_001", 0, root=root)
    lifecycle_events = [
        event.type for event in events if event.payload.get("task_id") == task_id
    ]
    if change_task_pin:
        assert task.meta.status == "blocked"
        assert lifecycle_events == ["TaskFailed"]
        assert execution_view(task_id, root=root)["last_error"] == "stale_parent_rev"
        assert starts == []
        assert dispatch_task(task_id, "boss", root=root).ok
        assert read_doc(task_id, root=feature_root).meta.status == "active"
        assert starts == [task_id]
    else:
        assert task.meta.status == "active"
        assert task.meta.parent_rev == result.event.payload["parent_rev"]
        assert lifecycle_events == ["TaskActivated"]
        assert starts == [task_id]


def test_parallelism_cap_ignores_blocked_and_does_not_emit(tmp_path: Path) -> None:
    root = make_repo(tmp_path, parallelism=2)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Task A", tier="task", parent="feat_001")
    add_doc(root, id="task_002", title="Task B", tier="task", parent="feat_001")
    add_doc(root, id="task_003", title="Task C", tier="task", parent="feat_001")
    _open_feature(root)
    booted: list[str] = []
    register_boot_hook("task", booted.append)

    assert dispatch_task("task_001", "human", root=root).ok
    assert dispatch_task("task_002", "boss", root=root).ok
    capped = dispatch_task("task_003", "human", root=root)
    assert capped.ok is False
    assert capped.reason == "cap"
    assert capped.event is None
    waiting = read_doc("task_003", root=root)
    assert waiting.meta.status == "backlog"
    assert waiting.meta.path.parent.name == "1_backlog"
    queued, _offset = read_events("task_003", 0, root=root)
    assert queued == []
    war, _war_offset = read_events("war_room", 0, root=root)
    assert all(event.type not in {"TaskDispatched", "TaskDispatchQueued"} for event in war)
    assert booted == ["task_001", "task_002"]

    blocked = read_doc("task_001", root=root)
    blocked.meta.status = "blocked"
    write_doc(blocked, root=root)
    assert read_doc("task_001", root=root).meta.status == "blocked"
    assert read_doc("task_001", root=root).meta.path.parent.name == "2_active"
    watchdog_tick(root)
    assert read_doc("task_001", root=root).meta.status == "blocked"
    assert read_doc("task_002", root=root).meta.status == "active"

    started = dispatch_task("task_003", "human", root=root)
    assert started.ok is True
    assert started.event is not None
    assert started.event.type == "TaskDispatched"
    assert read_doc("task_003", root=root).meta.status == "active"
    assert booted == ["task_001", "task_002", "task_003"]
    saved, _saved_offset = read_events("task_003", 0, root=root)
    assert [event.type for event in saved] == ["TaskDispatched"]


def test_skills_override_and_rejected_paths(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Skilled task", tier="task", parent="feat_001")
    add_doc(
        root,
        id="task_002",
        title="Clear skills",
        tier="task",
        parent="feat_001",
        skills=[Path("skills/old/SKILL.md")],
    )
    _open_feature(root)
    from cascade.workspace.integration_worktree import get_integration_worktree
    feature = get_integration_worktree(root, "feature", "feat_001")
    skill = feature.path / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# demo\n", encoding="utf-8")
    import subprocess
    subprocess.run(["git", "add", "skills"], cwd=feature.path, check=True)
    subprocess.run(["git", "commit", "-m", "branch-local skill"], cwd=feature.path, check=True)

    missing = dispatch_task("task_001", "human", skills=[Path("skills/missing/SKILL.md")], root=root)
    assert missing.reason == "bad_state"
    assert missing.event is None
    assert read_doc("task_001", root=root).meta.path.parent.name == "1_backlog"
    assert read_doc("task_001", root=root).meta.skills == []

    escaped = dispatch_task("task_001", "boss", skills=[Path("../SKILL.md")], root=root)
    assert escaped.reason == "bad_state"
    assert escaped.event is None
    assert read_doc("task_001", root=root).meta.status == "backlog"

    absolute = dispatch_task("task_001", "human", skills=[skill.resolve()], root=root)
    assert absolute.reason == "bad_state"
    assert read_doc("task_001", root=root).meta.path.parent.name == "1_backlog"

    outside = tmp_path / "outside.md"
    outside.write_text("outside")
    link = feature.path / "skills" / "escape.md"
    link.symlink_to(outside)
    refused = dispatch_task("task_001", "human", skills=[Path("skills/escape.md")], root=root)
    assert refused.reason == "bad_state"
    assert "skill_path_error" in refused.detail
    link.unlink()

    accepted = dispatch_task(
        "task_001",
        "human",
        skills=[Path("skills/demo/SKILL.md")],
        root=root,
    )
    assert accepted.ok is True
    assert accepted.event is not None
    assert accepted.event.payload["skills"] == ["skills/demo/SKILL.md"]
    updated = read_doc("task_001", root=root)
    assert [path.as_posix() for path in updated.meta.skills] == ["skills/demo/SKILL.md"]
    assert "skills/demo/SKILL.md" in updated.body
    assert updated.meta.status == "active"

    cleared = dispatch_task("task_002", "boss", skills=[], root=root)
    assert cleared.ok is True
    assert cleared.event is not None
    assert cleared.event.payload["skills"] == []
    assert read_doc("task_002", root=root).meta.skills == []


def test_depends_on_existing_but_not_completed(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)
    from cascade.workspace.integration_worktree import get_integration_worktree
    feature = get_integration_worktree(root, "feature", "feat_001")
    assert feature is not None
    add_doc(feature.path, id="task_001", title="Dependency", tier="task", parent="feat_001")
    add_doc(
        feature.path,
        id="task_002",
        title="Blocked on dep",
        tier="task",
        parent="feat_001",
        depends_on=["task_001"],
    )
    refused = dispatch_task("task_002", "boss", root=root)
    assert refused.ok is False
    assert refused.reason == "dependency_unmet"
    assert refused.event is None
    waiting = read_doc("task_002", root=root)
    assert waiting.meta.status == "backlog"
    assert waiting.meta.path.parent.name == "1_backlog"

    move_doc("task_001", "completed", root=root)
    assert read_doc("task_001", root=root).meta.status == "completed"
    assert read_doc("task_001", root=root).meta.path.parent.name == "3_completed"
    started = dispatch_task("task_002", "human", root=root)
    assert started.ok is True
    assert started.event is not None
    assert started.event.type == "TaskDispatched"
    assert read_doc("task_002", root=root).meta.status == "active"


def test_feature_dispatch_rereads_dependencies_added_after_approval(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(
        root,
        id="feat_001",
        title="Incomplete predecessor",
        tier="feature",
        parent="epic_001",
    )
    add_doc(root, id="feat_002", title="Approved child", tier="feature", parent="epic_001")
    _activate_epic(root)
    approve_board_feature(root, "feat_002")
    stale_board = merged_board(root)

    child = read_doc("feat_002", root=root)
    child.meta.depends_on = ["feat_001"]
    write_doc(child, root=root)

    with merged_board_snapshot(root, stale_board):
        result = dispatch_feature("feat_002", "boss", root=root)

    assert result.ok is False
    assert result.reason == "dependency_unmet"
    assert read_doc("feat_002", root=root).meta.path.parent.name == "1_backlog"
    events, _offset = read_events("feat_002", 0, root=root)
    assert events == []


def test_feature_dispatch_rechecks_expected_epic_parent(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Expected", tier="epic", status="active")
    add_doc(root, id="epic_002", title="Other", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Moved child",
        tier="feature",
        parent="epic_002",
    )

    result = dispatch_feature("feat_001", "boss", root=root, expected_parent="epic_001")

    assert result.ok is False
    assert result.reason == "feature_parent_changed"
    assert read_doc("feat_001", root=root).meta.status == "backlog"


def test_task_dispatch_observes_dependency_completion_despite_stale_snapshot(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Predecessor", tier="task", parent="feat_001")
    add_doc(
        root,
        id="task_002",
        title="Dependent",
        tier="task",
        parent="feat_001",
        depends_on=["task_001"],
    )
    _open_feature(root)
    stale_board = merged_board(root)
    move_doc("task_001", "completed", root=root)

    with merged_board_snapshot(root, stale_board):
        result = dispatch_task("task_002", "boss", root=root)

    assert result.ok is True
    assert read_doc("task_002", root=root).meta.status == "active"


def test_feature_dispatch_refresh_failure_is_stable_and_does_not_activate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Approved child", tier="feature", parent="epic_001")
    _activate_epic(root)
    approve_board_feature(root, "feat_001")

    def fail_refresh(_root: Path):
        raise OSError("source unavailable")

    monkeypatch.setattr(
        "cascade.planning_action_dependencies.refresh_merged_board", fail_refresh
    )
    result = dispatch_feature("feat_001", "human", root=root)

    assert result.ok is False
    assert result.reason == "dependency_status_unavailable"
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"
    events, _offset = read_events("feat_001", 0, root=root)
    assert events == []


def test_blocked_task_redispatch_and_cap(tmp_path: Path) -> None:
    root = make_repo(tmp_path, parallelism=1)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Restart me", tier="task", parent="feat_001")
    add_doc(root, id="task_002", title="Holds the slot", tier="task", parent="feat_001")
    _open_feature(root)
    booted: list[str] = []
    register_boot_hook("task", booted.append)

    assert dispatch_task("task_001", "human", root=root).ok
    blocked = read_doc("task_001", root=root)
    blocked.meta.status = "blocked"
    write_doc(blocked, root=root)

    restarted = dispatch_task("task_001", "boss", root=root)
    assert restarted.ok is True
    assert restarted.event is not None
    assert restarted.event.type == "TaskDispatched"
    again = read_doc("task_001", root=root)
    assert again.meta.status == "active"
    assert again.meta.path.parent.name == "2_active"
    assert booted == ["task_001", "task_001"]
    queued, _offset = read_events("task_001", 0, root=root)
    assert [event.type for event in queued] == ["TaskDispatched", "TaskDispatched"]

    held = read_doc("task_001", root=root)
    held.meta.status = "blocked"
    write_doc(held, root=root)
    assert dispatch_task("task_002", "human", root=root).ok
    refused = dispatch_task("task_001", "human", root=root)
    assert refused.ok is False
    assert refused.reason == "cap"
    assert refused.event is None
    stayed = read_doc("task_001", root=root)
    assert stayed.meta.status == "blocked"
    assert stayed.meta.path.parent.name == "2_active"
    assert booted == ["task_001", "task_001", "task_002"]


def test_second_dispatch_of_active_task_is_bad_state(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Already running", tier="task", parent="feat_001")
    _open_feature(root)
    booted: list[str] = []
    register_boot_hook("task", booted.append)
    assert dispatch_task("task_001", "human", root=root).ok
    again = dispatch_task("task_001", "boss", root=root)
    assert again.ok is False
    assert again.reason == "bad_state"
    assert again.event is None
    assert read_doc("task_001", root=root).meta.status == "active"
    queued, _offset = read_events("task_001", 0, root=root)
    assert [event.type for event in queued] == ["TaskDispatched"]
    assert booted == ["task_001"]


def test_unmet_deps_when_dependency_is_active_or_blocked(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="First epic", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Needs the first",
        tier="epic",
        depends_on=["epic_001"],
    )
    waiting = activate_epic("epic_002", "human", root=root)
    assert waiting.reason == "unmet_deps"
    assert read_doc("epic_002", root=root).meta.status == "backlog"

    assert activate_epic("epic_001", "human", root=root).ok
    still = activate_epic("epic_002", "human", root=root)
    assert still.reason == "unmet_deps"
    assert still.event is None
    assert read_doc("epic_002", root=root).meta.path.parent.name == "1_backlog"

    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Dependency", tier="task", parent="feat_001")
    add_doc(
        root,
        id="task_002",
        title="Needs task one",
        tier="task",
        parent="feat_001",
        depends_on=["task_001"],
    )
    _open_feature(root)
    assert dispatch_task("task_001", "human", root=root).ok
    active_dep = dispatch_task("task_002", "boss", root=root)
    assert active_dep.reason == "dependency_unmet"
    assert read_doc("task_002", root=root).meta.status == "backlog"

    blocked = read_doc("task_001", root=root)
    blocked.meta.status = "blocked"
    write_doc(blocked, root=root)
    blocked_dep = dispatch_task("task_002", "human", root=root)
    assert blocked_dep.reason == "dependency_unmet"
    assert blocked_dep.event is None
    assert read_doc("task_002", root=root).meta.path.parent.name == "1_backlog"


def test_cap_does_not_rewrite_illegal_skills(tmp_path: Path) -> None:
    root = make_repo(tmp_path, parallelism=1)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Running", tier="task", parent="feat_001")
    add_doc(root, id="task_002", title="Waiting", tier="task", parent="feat_001")
    _open_feature(root)
    assert dispatch_task("task_001", "human", root=root).ok
    refused = dispatch_task(
        "task_002",
        "boss",
        skills=[Path("skills/missing/SKILL.md")],
        root=root,
    )
    assert refused.reason == "cap"
    assert refused.event is None
    waiting = read_doc("task_002", root=root)
    assert waiting.meta.skills == []
    assert waiting.meta.status == "backlog"
    assert waiting.meta.path.parent.name == "1_backlog"


def test_missing_stored_skill_refuses_without_moving(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(
        root,
        id="task_001",
        title="Broken skill",
        tier="task",
        parent="feat_001",
        skills=[Path("skills/missing/SKILL.md")],
    )
    refused = dispatch_task("task_001", "human", root=root)
    assert refused.reason == "bad_state"
    assert refused.event is None
    doc = read_doc("task_001", root=root)
    assert [path.as_posix() for path in doc.meta.skills] == ["skills/missing/SKILL.md"]
    assert doc.meta.status == "backlog"
    assert doc.meta.path.parent.name == "1_backlog"


def test_dispatch_feature_and_task_refuse_unknown_principal(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Task", tier="task", parent="feat_001")

    feature = dispatch_feature("feat_001", "planner", root=root)  # type: ignore[arg-type]
    assert feature.ok is False
    assert feature.reason == "unauthorized"
    assert feature.event is None
    assert read_doc("feat_001", root=root).meta.path.parent.name == "1_backlog"

    task = dispatch_task("task_001", "planner", root=root)  # type: ignore[arg-type]
    assert task.ok is False
    assert task.reason == "unauthorized"
    assert task.event is None
    assert read_doc("task_001", root=root).meta.path.parent.name == "1_backlog"


def test_symlink_skill_outside_repo_is_bad_state(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    add_doc(root, id="task_001", title="Linked skill", tier="task", parent="feat_001")
    outside = tmp_path / "outside_skill.md"
    outside.write_text("# outside\n", encoding="utf-8")
    link = root / "skills" / "escape.md"
    link.parent.mkdir(parents=True)
    link.symlink_to(outside)
    refused = dispatch_task("task_001", "human", skills=[Path("skills/escape.md")], root=root)
    assert refused.reason == "bad_state"
    assert refused.event is None
    doc = read_doc("task_001", root=root)
    assert doc.meta.skills == []
    assert doc.meta.status == "backlog"
    assert doc.meta.path.parent.name == "1_backlog"


def test_automated_dispatch_keeps_live_lifecycle_in_registered_owners(tmp_path: Path) -> None:
    import subprocess
    from cascade.workspace.integration_worktree import get_integration_worktree

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)
    git("add", "cascade.toml", ".gitignore")
    git("commit", "-m", "configure automation")
    head = git("rev-parse", "HEAD")
    assert activate_epic("epic_001", "human", root=root).ok
    epic = get_integration_worktree(root, "epic", "epic_001")
    assert epic is not None
    add_doc(epic.path, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    approve_board_feature(root, "feat_001")
    assert read_doc("feat_001", root=root).meta.status == "active"
    assert dispatch_feature("feat_001", "boss", root=root).reason == "bad_state"
    feature = get_integration_worktree(root, "feature", "feat_001")
    assert feature is not None
    add_doc(feature.path, id="task_001", title="Task", tier="task", parent="feat_001")
    assert dispatch_task("task_001", "boss", root=root).ok
    assert read_doc("task_001", root=root).meta.path.is_relative_to(feature.path)
    assert read_doc("task_001", root=root).meta.status == "active"
    assert git("rev-parse", "HEAD") == head
    assert git("status", "--porcelain") == b""


@pytest.mark.parametrize("dirty", [False, True])
def test_automated_legacy_feature_relocation_never_deletes_operator_copy(tmp_path: Path, dirty: bool) -> None:
    import subprocess
    from cascade.board.errors import GitError
    from cascade.watchdog.dispatch import _relocate_active
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    legacy = add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)
    git("add", "cascade.toml")
    git("commit", "-m", "configure automation")
    entry = create_integration_worktree("feature", "feat_001", branch="feat/feat_001",
                                        base_ref="HEAD", trunk=root)
    if dirty:
        legacy.meta.path.write_bytes(legacy.meta.path.read_bytes() + b"\noperator addition\n")
    source_bytes = legacy.meta.path.read_bytes()
    head, index = git("rev-parse", "HEAD"), git("write-tree")
    if dirty:
        with pytest.raises(GitError, match="dirty lifecycle input"):
            _relocate_active("feat_001", source_root=root, dest_root=entry.path, trunk=root)
    else:
        _relocate_active("feat_001", source_root=root, dest_root=entry.path, trunk=root)
        assert read_doc("feat_001", root=root).meta.status == "active"
    assert legacy.meta.path.read_bytes() == source_bytes
    assert git("rev-parse", "HEAD") == head
    assert git("write-tree") == index


def test_active_feature_task_consumes_prior_wait_without_rechecking_scope(tmp_path, monkeypatch):
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.task.execution import execution_view
    from cascade.watchdog.dispatch import _record_task_planning_wait

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _open_feature(root)
    plan = read_doc("feat_001", root=root)
    owner = plan.meta.path.parents[3]
    admitted = approval_evidence(plan.meta, root=root)
    receipt = root / ".cascade/feature_approvals.json"
    original = receipt.read_bytes()
    task = add_doc(owner, id="task_001", title="Verify", tier="task", parent="feat_001")
    plan.body += "\n## Acceptance\n\nVerify the revised scope in the PR.\n"
    plan.meta.owners.append("reviewer")
    write_doc(plan, root=owner)
    assert approval_evidence(plan.meta, root=root) == admitted
    _record_task_planning_wait(task.meta, plan.meta, merged_board(root),
                               "feature_approval_unavailable", "Previous refusal", root=root)

    def no_second_approval(*args, **kwargs):
        pytest.fail("ordinary Task dispatch must reuse Feature admission")

    monkeypatch.setattr("cascade.feature.readiness_evidence.approval_evidence", no_second_approval)
    assert dispatch_task("task_001", "boss", root=root).ok
    execution = execution_view("task_001", root=root)
    assert execution["attempt"] == 1 and "dispatch_blocker" not in execution
    assert execution["dispatch_wait_started_at"]
    assert receipt.read_bytes() == original
