"""SWE turn prompt includes seeded skill playbook text and paths (feat_013)."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from cascade.agent import RoleResult
from cascade.board.store import pin_parent, read_doc
from cascade.task.registry import clear_task_tools
from cascade.task.skills_context import apply_skill_playbooks
from cascade.task.swe_turn import run_swe_turn, run_swe_turn_sync
from cascade.task.wiring import clear_task_wiring_state, install_task_wiring
from cascade.task.worktree import clear_task_runs, create_task_worktree
from cascade.watchdog.hooks import clear_hooks
from tests.support import add_doc, make_repo, write_role_skill_fixtures


@pytest.fixture(autouse=True)
def _isolation() -> None:
    clear_hooks()
    clear_task_tools()
    clear_task_runs()
    clear_task_wiring_state()
    yield
    clear_hooks()
    clear_task_tools()
    clear_task_runs()
    clear_task_wiring_state()


def _initial_commit(root: Path) -> None:
    (root / "README.md").write_text("board\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)


def test_swe_prompt_includes_playbook_text_and_paths(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_role_skill_fixtures(root)
    _initial_commit(root)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    task_id = "task_063"
    add_doc(
        root,
        id=task_id,
        title="SWE skills prompt",
        tier="task",
        status="active",
        parent="feat_001",
    )
    pin_parent(task_id, "feat_001", root=root)
    create_task_worktree(
        task_id,
        root=root,
        parent_rev=read_doc(task_id, root=root).meta.parent_rev,
        skills=[],
    )
    install_task_wiring(root)

    playbooks = [
        {
            "path": "skills/roles/frugal_engineering/SKILL.md",
            "text": "# Fixture playbook\nFIXTURE_FRUGAL_PHILOSOPHY\n",
        },
        {
            "path": "skills/roles/software_developer/SKILL.md",
            "text": "# Fixture playbook\nFIXTURE_SW_DEV_SIMPLICITY\n",
        },
    ]
    playbooks.append({
        "path": "skills/design/SKILL.md",
        "text": "FIXTURE_DESIGN_IMPLEMENTATION_COVERAGE",
    })
    apply_skill_playbooks(task_id, playbooks, root=root)

    captured: list[str] = []

    async def capture_prompt(turn: object) -> RoleResult:
        from cascade.agent.types import RoleTurn

        assert isinstance(turn, RoleTurn)
        captured.append(turn.prompt)
        return RoleResult(text="ok", status="finished")

    run_swe_turn_sync(
        task_id,
        provider="cursor",
        model_id="composer-2.5",
        prompt="implement feature",
        root=root,
        run_role_fn=capture_prompt,
    )

    assert len(captured) == 1
    prompt = captured[0]
    assert "Role skill paths:" in prompt
    assert "skills/roles/frugal_engineering/SKILL.md" in prompt
    assert "skills/roles/software_developer/SKILL.md" in prompt
    assert "--- skills/roles/frugal_engineering/SKILL.md ---" in prompt
    assert "FIXTURE_FRUGAL_PHILOSOPHY" in prompt
    assert "FIXTURE_SW_DEV_SIMPLICITY" in prompt
    assert "FIXTURE_DESIGN_IMPLEMENTATION_COVERAGE" in prompt
    assert "implement feature" in prompt
    assert "Execute the Task below now" in prompt
    assert "MUST call Cascade's swe_run_tests tool" in prompt
    assert "native shell do not satisfy" in prompt
    assert "tested change, validation outcome, and any relevant limitations" in prompt
    assert "Architect can review the delivered commit" in prompt
    assert "--- Task plan: task_063" in prompt
    assert "--- Pinned Feature plan: feat_001" in prompt
    assert "Revision-pinned architecture context" in prompt
    assert '"plan_revision"' in prompt


def test_failed_fresh_check_does_not_mark_task_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    admitted = []
    monkeypatch.setattr(
        "cascade.task.swe_turn.resolve_swe_task_run",
        lambda _task_id, **_kwargs: SimpleNamespace(),
    )
    monkeypatch.setattr(
        "cascade.agent.execution_preflight.recheck_provider_capability",
        lambda *_args, **_kwargs: SimpleNamespace(
            supported=False,
            classification="deterministic",
            checks=(
                SimpleNamespace(
                    result=SimpleNamespace(supported=False, reason="stale_selection")
                ),
            ),
        ),
    )

    result = asyncio.run(
        run_swe_turn(
            "task_001",
            provider="codex",
            model_id="old-model",
            prompt="work",
            root=tmp_path,
            on_admitted=lambda: admitted.append(True),
        )
    )

    assert result.failure_reason == "provider_blocked:stale_selection"
    assert admitted == []


def _repair_repo(tmp_path):
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", parent="epic_001", title="Feature", tier="feature", status="active")
    add_doc(root, id="task_001", title="Fix CI", tier="task", parent="feat_001", status="active")
    with (root / "cascade.toml").open("a") as config:
        config.write("\n[automation]\nenabled = true\n")
    return root


def test_mandatory_child_spends_once_per_review_decision(tmp_path, monkeypatch):
    from cascade.feature.task_review import request_task_review, review_task
    from cascade.task.execution import execution_view, mark_running
    from cascade.task.incident_budget import (
        bind_incident_budget, read_incident_budget, reserve_incident_operation, settle_incident_operation,
    )
    from cascade.task.swe_turn import _mandatory_child_turn
    from tests.task.test_incident_budget import _action

    root = _repair_repo(tmp_path)
    budget_id = "task_001:publication"
    anchor = _action(root, budget_id)
    bind_incident_budget(budget_id, budget_id, anchor["incident"]["authoritative_generation"], {}, root=root)
    action = {
        "action_id": "repair", "generation": 1, "phase": "delivery_pending",
        "reserved_task_id": "task_001", "request_evidence": {"check_request": {"dedup_key": "run"}},
        "incident_budget_id": budget_id, "claim_id": "owner",
    }
    monkeypatch.setattr("cascade.feature.repair.feature_repair_actions", lambda *a, **kw: [action])
    monkeypatch.setattr("cascade.periodic_checks.current_failure_matches", lambda *a: True)

    def spend():
        turn = _mandatory_child_turn("task_001", root=root)
        decision = reserve_incident_operation(
            turn.incident_id, turn.operation_id, "provider_turn:codex", {"paid_turns": 1},
            turn.claim_id, turn.policy_version, root=root,
        )
        if decision.admitted:
            settle_incident_operation(turn.incident_id, turn.operation_id, {"usage": {"paid_turns": 1}}, root=root)
        return decision

    mark_running("task_001", root=root)
    assert spend().admitted
    assert request_task_review("task_001", root=root, failure="tests_red")
    review_id = execution_view("task_001", root=root)["task_review"]["review_id"]
    for _ in range(2):
        review_task("task_001", review_id, "request_changes", "Run the full CI selection",
                    feature_id="feat_001", root=root)
    mark_running("task_001", root=root)
    assert spend().admitted
    assert spend().reason == "operation_identity_replayed"
    assert read_incident_budget(budget_id, root=root)["charged"]["paid_turns"] == 2


@pytest.mark.parametrize("reason", ["bounded_extension_required", "operation_identity_replayed",
                                    "serialized_operation_in_flight", "refresh_current_mandatory_check"])
def test_refused_swe_launch_does_not_request_review(tmp_path, monkeypatch, reason):
    from cascade.agent.errors import ProviderBudgetRefusedError
    from cascade.feature.task_review import pending_task_reviews
    from cascade.task import swe_turn
    from cascade.task.execution import execution_view, mark_running
    from cascade.task.wiring import restore_active_task_runs
    from cascade.watchdog.events import read_events

    root = _repair_repo(tmp_path)
    monkeypatch.setattr("cascade.agent.execution_preflight.recheck_provider_capability",
                        lambda *a, **kw: SimpleNamespace(supported=True))
    monkeypatch.setattr(swe_turn, "resolve_swe_task_run", lambda *a, **kw: SimpleNamespace())
    monkeypatch.setattr(swe_turn, "build_swe_role_turn", lambda *a, **kw: SimpleNamespace())
    monkeypatch.setattr(swe_turn, "augment_swe_prompt_with_work_context", lambda *a, **kw: "task")

    def check(*args, **kwargs):
        if reason == "refresh_current_mandatory_check":
            raise ProviderBudgetRefusedError("owner_decision", reason)

    async def refuse(_turn):
        assert reason != "refresh_current_mandatory_check"
        raise ProviderBudgetRefusedError("pending", reason)

    monkeypatch.setattr(swe_turn, "_mandatory_child_turn", check)
    monkeypatch.setattr(swe_turn, "run_role", refuse)
    result = asyncio.run(run_swe_turn(
        "task_001", provider="codex", model_id="test", prompt="work", root=root,
        on_admitted=lambda: mark_running("task_001", root=root),
    ))
    assert result.failed_closed
    row = execution_view("task_001", root=root)
    assert row["phase"] == "repair_blocked" and row["repair_blocker"]["reason"] == reason
    assert not row.get("task_review") and not row.get("revision_count")
    assert not row.get("session_count") and not row.get("in_flight_turn")
    assert not pending_task_reviews("feat_001", root=root)
    assert not read_events("feat_001", 0, root=root)[0]
    assert not restore_active_task_runs(root)
