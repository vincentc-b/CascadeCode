"""Cross-boundary acceptance for late Feature repair convergence.

These scenarios intentionally use real Git worktrees, Task delivery, Feature
repair receipts, review generations, and parent integration. Provider discovery/compatibility and
scripted model/forge transport are deterministic; no lifecycle or review result
is manufactured.
"""

from __future__ import annotations

import subprocess
import hashlib
import hmac
import json
import os
import shutil
import signal
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import pytest

import cascade.review as review
from cascade.agent.discovery.types import ProviderCompatibilityEvidence
from cascade.board.errors import GitError
from cascade.board.context import set_project_context
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.boss.merge import merge_task_branch
from cascade.boss.rollup import write_closeout
from cascade.comments.store import comment
from cascade.feature.mint import mint_task
from cascade.feature.repair import (
    FeatureRepairError,
    admit_feature_repair,
    current_feature_repair_record,
    inspect_feature_repair,
)
from cascade.agent.types import RoleResult
from cascade.task.action_recovery import recovery_actions
from cascade.task.execution import execution_view, mark_running
from cascade.task.git_tools import swe_commit, swe_run_tests
from cascade.task.incident_budget import (
    POLICY_VERSION,
    bind_incident_budget,
    read_incident_budget,
    reserve_incident_operation,
    settle_incident_operation,
)
from cascade.task_rollup import retry_pending_task_merges
from cascade.task.worktree import clear_task_runs, get_task_run
from cascade.team_supervision import request_feature_review_repair
from cascade.tracking import MergeRequest
from cascade.watchdog import activate_epic, dispatch_feature, dispatch_task
from cascade.watchdog.events import read_events
from cascade.workspace.integration_worktree import get_integration_worktree
from cascade.workspace.source_fingerprint import source_fingerprint
from cascade.workspace.types import ProjectContext
from tests.feature.test_recovery import _select_roles
from tests.support import add_doc, approve_board_feature, make_repo
from tests.test_approval_selection_gate import _inventory


@pytest.fixture(autouse=True)
def _provider_and_task_isolation(monkeypatch: pytest.MonkeyPatch):
    # The disposable product tests only use pytest core.
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    inventory = _inventory("offered")
    monkeypatch.setattr(
        "cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory
    )
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )
    clear_task_runs()
    set_project_context(None)
    yield
    clear_task_runs()
    set_project_context(None)


def _git(root: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if check and result.returncode:
        raise AssertionError(result.stderr or result.stdout)
    return result.stdout.strip()


def _signed_runtime_receipt(
    path: Path,
    *,
    key: bytes,
    reviewed: Path,
    reviewed_revision: str,
    integrated: Path,
    integrated_revision: str,
    review_url: str,
) -> None:
    value: dict[str, object] = {
        "version": 1,
        "accepted_review_url": review_url,
        "authorized_actor": "release-operator@example.test",
        "environment": "late-repair-integration",
        "reviewed_repository": str(reviewed.resolve()),
        "reviewed_revision": reviewed_revision,
        "integrated_repository": str(integrated.resolve()),
        "integrated_revision": integrated_revision,
        "installed_source_sha256": source_fingerprint(reviewed / "cascade"),
    }
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    value["receipt_id"] = hashlib.sha256(canonical).hexdigest()
    signed = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    value["signature"] = hmac.new(key, signed, hashlib.sha256).hexdigest()
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _completed_feature(
    tmp_path: Path, *, role_skills: bool = False
) -> tuple[Path, object, str]:
    """Run the normal mint, dispatch, validation, and queued-delivery path."""

    root = make_repo(tmp_path, role_skills=role_skills)
    if role_skills:
        # Role playbooks must be tracked to follow the admitted child checkouts.
        _git(root, "add", "skills")
        _git(root, "commit", "-m", "seed role skill fixtures")
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    _select_roles(
        root,
        "epic_001",
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "swe",
    )
    _select_roles(root, "feat_001", "feature_lead", "feature_architect", "swe")
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    feature_entry = get_integration_worktree(root, "feature", "feat_001")
    assert feature_entry is not None

    task_id = mint_task(
        "Deliver value",
        body_stub="Implement and validate product.py.",
        feature_id="feat_001",
        root=root,
    )
    assert dispatch_task(task_id, "human", root=root).ok
    run = get_task_run(task_id)
    assert run is not None
    (run.worktree / "product.py").write_text("VALUE = 1\n", encoding="utf-8")
    (run.worktree / "test_product.py").write_text(
        "from product import VALUE\n\ndef test_value():\n    assert VALUE == 1\n",
        encoding="utf-8",
    )
    (run.worktree / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\n", encoding="utf-8"
    )
    swe_commit("implement value", task_id=task_id, task_run=run, root=root)
    validation = swe_run_tests(
        cmd=["pytest", "test_product.py", "-q"],
        task_id=task_id,
        task_run=run,
        root=root,
    )
    assert validation["exit_code"] == 0
    assert validation["final_validation"]["task_id"] == task_id
    assert merge_task_branch(task_id, root=root).ok
    write_closeout(
        "feat_001",
        "Implemented product.py through the supervised Task delivery path.",
        root=feature_entry.path,
    )
    return root, feature_entry, task_id


class DeterministicForge:
    """Contract-shaped forge boundary with observable publication count."""

    def __init__(
        self,
        historical: MergeRequest,
        state: str,
        *,
        historical_is_current: bool = False,
    ) -> None:
        self.historical = historical
        self.state = state
        self.historical_is_current = historical_is_current
        self.created: list[MergeRequest] = []
        self.current_source_head: str | None = None
        self.current_target_head: str | None = None
        self.current_merge_sha: str | None = None
        self.current_state = "open"
        self.comments: list[dict[str, object]] = []
        self.required_check_policy: dict[str, object] | None = None
        self.required_check_results: dict[str, object] | None = None

    def snapshot(self, _root: Path, mr: MergeRequest) -> dict[str, object]:
        current = bool(
            (self.created and mr == self.created[0])
            or (not self.created and self.historical_is_current and mr == self.historical)
        )
        assert current or mr == self.historical
        snapshot: dict[str, object] = {
            "state": self.current_state if current else self.state,
            "url": mr.url,
            "source_branch": mr.source_branch,
            "target_branch": mr.target_branch,
            "source_revision": self.current_source_head or "historical-source",
            "target_revision": (
                self.current_target_head if current else "historical-target"
            ),
            "merge_sha": (
                self.current_merge_sha if current and self.current_state == "merged" else
                "historical-merge" if not current and self.state == "merged" else None
            ),
            "comments": list(self.comments),
        }
        if current and self.required_check_policy is not None:
            snapshot["required_check_policy"] = self.required_check_policy
        if current and self.required_check_results is not None:
            snapshot["required_check_results"] = self.required_check_results
        if (
            current
            and self.current_state == "merged"
            and self.current_merge_sha is not None
            and self.current_target_head is not None
        ):
            snapshot["accepted_merge_identity"] = {
                "available": True,
                "review_url": mr.url,
                "source_branch": mr.source_branch,
                "target_branch": mr.target_branch,
                "source_revision": snapshot["source_revision"],
                "merge_sha": self.current_merge_sha,
                "observed_target_head": self.current_target_head,
            }
            # The repaired PR passed its source checks. Its merge does not run CI.
        return snapshot

    def find(self, *_args, **_kwargs) -> MergeRequest | None:
        return self.created[0] if self.created else None

    def create(self, _root: Path, **kwargs: object) -> MergeRequest:
        created = MergeRequest(
            url="https://forge.example/pulls/repair",
            number="2",
            forge="github",
            source_branch=str(kwargs["source_branch"]),
            target_branch=str(kwargs["target_branch"]),
            draft=False,
        )
        self.created.append(created)
        return created


def _assert_same_incident_budget(
    original: dict[str, object], current: dict[str, object]
) -> None:
    """Check immutable allowance identity and monotonic public accounting."""

    for key in (
        "incident_id",
        "original_action_id",
        "original_admitted_at",
        "policy",
        "accountable_owner",
        "bindings",
    ):
        assert current[key] == original[key]
    limits = dict(dict(current["policy"])["limits"])
    assert limits and all(
        isinstance(value, int) and value > 0 for value in limits.values()
    )
    original_charged = dict(original["charged"])
    current_charged = dict(current["charged"])
    assert all(current_charged[key] >= original_charged[key] for key in original_charged)
    assert set(dict(original["operations"])) <= set(dict(current["operations"]))


@pytest.mark.parametrize(("mandatory", "target_conflict", "independent"),
                         [(False, False, False), (True, False, False), (False, True, False), (False, False, True)],
                         ids=["parent-request", "periodic-mandatory", "advanced-target-conflict", "independent-verifier"])
def test_parent_requested_open_review_repair_reuses_identity_until_verified_retirement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mandatory: bool, target_conflict: bool, independent: bool
) -> None:
    """Follow one real Feature repair from parent request through retirement.

    Git repositories, queue/checkpoint delivery, Task tools, publication,
    merge observation, and the independent postcheck are production code.  The
    only scripted seams are planning/SWE provider output and forge/check
    transport.
    """

    from cascade.feature.checkpoint import thread_config as feature_thread_config
    from cascade.feature.graph import clear_feature_graph_sessions, ensure_feature_graph
    from cascade.feature.repair import feature_repair_actions
    from cascade.task import invoke_tool
    from cascade.task.graph import set_task_run_role_fn
    from cascade.watchdog.incident_postcheck import reconcile_open_review_repair
    from cascade.workspace.kickoff import deferred_kickoffs, wait_for_background_kickoffs
    from cascade.workspace.integration_worktree import retire_terminal_registered_worktrees

    if mandatory:
        # The fixture's initial lifecycle boot has no reviewed repair yet.
        # Refuse provider preflight deterministically instead of consulting
        # a real provider inventory before the scripted repair transport is installed.
        monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory",
                            lambda: _inventory("not-the-reviewed-model"))
    root, feature_entry, original_task_id = _completed_feature(
        tmp_path, role_skills=True
    )
    exclude = root / ".git" / "info" / "exclude"
    exclude.write_text(
        exclude.read_text(encoding="utf-8")
        + ".cascade/\ndocs/_comments/\ndocs/_queue/\ndocs/_war_room/\n"
    )
    epic_entry = get_integration_worktree(root, "epic", "epic_001")
    assert epic_entry is not None
    remote = tmp_path / "review-remote.git"
    subprocess.run(
        ["git", "init", "--bare", str(remote)], check=True, capture_output=True
    )
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "-u", "origin", "HEAD:main")
    _git(epic_entry.path, "push", "-u", "origin", "epic/epic_001")
    move_doc("feat_001", "completed", root=feature_entry.path)
    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication

    adopt_feature_publication(feature_entry.path, "feat_001", prepare_feature_publication("feat_001", root=root))
    original_source = _git(feature_entry.path, "rev-parse", "HEAD")
    if target_conflict:
        (epic_entry.path / "product.py").write_text("VALUE = 3\n")
        (epic_entry.path / "unrelated.py").write_text("UNRELATED = True\n")
        _git(epic_entry.path, "add", "product.py", "unrelated.py")
        _git(epic_entry.path, "commit", "-m", "Epic advances independently")
        _git(epic_entry.path, "push", "origin", "epic/epic_001")
    original_target = _git(epic_entry.path, "rev-parse", "HEAD")
    _git(feature_entry.path, "push", "-u", "origin", "feat/feat_001")
    original_review = MergeRequest(
        "https://github.com/example/project/pull/1" if mandatory else "https://forge.example/pulls/original",
        "1",
        "github",
        "feat/feat_001",
        "epic/epic_001",
        False,
    )
    review._store_review_generation(
        root,
        "feat_001",
        {
            "url": original_review.url,
            "number": original_review.number,
            "forge": original_review.forge,
            "source_branch": original_review.source_branch,
            "target_branch": original_review.target_branch,
            "source_head": original_source,
            "target_head": original_target,
            "draft": False,
            "closed": False,
            "state": "open",
            "seen_comments": ["review-thread-7"],
            "toast_notified": True,
        },
        generation=0,
        action_id=None,
    )
    provider_turns: list[str] = []

    async def scripted_planning_provider(role: str, *_args: object, **_kwargs: object) -> str:
        provider_turns.append(role)
        return f"{role} acknowledged the durable repair request"

    clear_feature_graph_sessions()
    if not mandatory:
        monkeypatch.setattr(
            "cascade.feature.graph.run_planning_role_turn", scripted_planning_provider
        )
    request = {
        "reason": "Repair the current failed check without replacing the review",
        "evidence": {"comment_id": "review-thread-7", "check": "product"},
        "approval_reference": "approved-feature-plan",
        "scope_reference": "review-comment:review-thread-7",
        "review_url": original_review.url,
        "review_forge": original_review.forge,
        "source_ref": original_review.source_branch,
        "target_ref": original_review.target_branch,
        "observed_source_head": original_source,
        "observed_target_head": original_target,
        "observed_review_generation": 0,
    }
    if independent:
        request["evidence"]["repair_scope"] = {"independent_task_acceptance": True}
    if mandatory:
        from cascade import automation, review_health, tracking
        from cascade.agent import adapter
        from cascade.agent.providers import ProviderStatus
        from types import SimpleNamespace
        from tests.test_tracking_find import _github_evidence_runner

        (root / "cascade.toml").write_text(
            '[automation]\nenabled = true\npoll_seconds = 120\nmandatory_review_checks = ["Recovery contract"]\n'
            '[validation]\nreview_command = ["python3", "-m", "pytest", "test_product.py", "-q"]\n'
        )
        observed = {"source": original_source, "run": 41, "conclusion": "success"}
        calls = []
        def snapshot(repo, mr):
            calls.append(observed.copy())
            result = tracking.merge_request_snapshot(repo, mr, runner=_github_evidence_runner(
                mr, policy={"contexts": []}, source_sha=observed["source"],
                target_sha=original_target, review_decision="REVIEW_REQUIRED",
                checks=[{"id": observed["run"], "name": "Recovery contract",
                         "head_sha": observed["source"], "status": "completed",
                         "conclusion": observed["conclusion"]}],
            ))
            if observed["source"] == original_source and original_target != request["observed_target_head"]:
                result.update(reported_base_sha=request["observed_target_head"],
                              observation_prerequisite="github_base_revision_mismatch")
                result["review_health"] = tracking._review_health(result)
            return result
        monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
        monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
        monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
        monkeypatch.setattr(review, "review_enabled", lambda _: True)
        # No separate review-callback/completion automation is needed to
        # exercise the deterministic health producer on the same registry.
        monkeypatch.setattr(review, "poll_feature_reviews", lambda *_: None)
        monkeypatch.setattr("cascade.completion_reconcile.reconcile_completion_with_prompts", lambda **_: None)
        monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", lambda: _inventory("offered"))
        monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
        monkeypatch.setattr(adapter, "resolve_credential", lambda _: SimpleNamespace(token="scripted"))
        async def planning_transport(turn, **kwargs):
            provider_turns.append(turn.role)
            assert turn.incident_turn is not None
            assert "Recovery contract" in turn.prompt
            return RoleResult(text="acknowledged", status="finished")
        monkeypatch.setattr(adapter, "_dispatch_role", planning_transport)
        # A fresh runner can have less uptime than the polling interval.
        monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: 10.0))

        def tick():
            automation._last_review_poll.pop(str(root.resolve()), None)
            automation.poll_reviews(root)
            assert wait_for_background_kickoffs(20)
        tick()
        assert len(calls) == 1
        automation.poll_reviews(root)
        assert len(calls) == 1
        assert not feature_repair_actions("feat_001", root=root)
        assert not provider_turns
        observed["conclusion"] = "failure"
        # Simulate losing the process between canonical observation and
        # admission. No request or allowance exists until the next poll.
        with monkeypatch.context() as interrupted:
            def lost_after_persistence(*args, **kwargs):
                raise OSError("interrupted before admission")
            interrupted.setattr(review_health, "_route_actionable_review_health", lost_after_persistence)
            tick()
        persisted = review.review_record_for_feature("feat_001", root=root)
        assert persisted["periodic_check"]["outcome"] == "actionable_failure"
        assert not feature_repair_actions("feat_001", root=root)
        assert not provider_turns
        from cascade.workspace import kickoff
        from cascade import periodic_checks
        from tests.test_review_recovery_journey import _budget_clock
        from datetime import timedelta
        # A process stops after admission and event append, before delivery.
        with monkeypatch.context() as interrupted:
            interrupted.setattr(kickoff, "kickoff_graph_queue_event", lambda *_a, **_kw: False)
            tick()
        actions = feature_repair_actions("feat_001", root=root)
        assert len(actions) == 1
        action = actions[0]
        admitted = {"action_id": action["action_id"], "generation": action["generation"]}
        request_id = action["request_id"]
        assert action["request_evidence"]["check_request"]["mandatory_runs"]["Recovery contract"]["generation"] == 41
        assert action["request_evidence"]["check_request"]["policy"]["forge_policy"] == "known_empty"
        assert action["request_evidence"]["check_request"]["dedup_key"] == persisted["periodic_check"]["material_generation"]
        assert not provider_turns
        expiry = datetime.fromisoformat(review.review_record_for_feature("feat_001", root=root)["periodic_check"]["fresh_until"])
        prior_budget = read_incident_budget(action["incident_budget_id"], root=root)
        with monkeypatch.context() as expired:
            expired.setattr(periodic_checks, "datetime", _budget_clock(expiry + timedelta(seconds=1)))
            kickoff.kickoff_graph_queue_event("feat_001", root=root)
        assert not provider_turns
        assert read_incident_budget(action["incident_budget_id"], root=root) == prior_budget
        before_refresh = review.review_record_for_feature("feat_001", root=root)["periodic_check"]
        # Re-observe same exact material and resume the retained queue event.
        tick()
        after_refresh = review.review_record_for_feature("feat_001", root=root)["periodic_check"]
        assert after_refresh["observed_at"] != before_refresh["observed_at"]
        assert after_refresh["material_generation"] == before_refresh["material_generation"]
        kickoff.kickoff_graph_queue_event("feat_001", root=root)
        assert wait_for_background_kickoffs(20)
        assert provider_turns == ["feature_lead", "feature_architect"], json.dumps(ensure_feature_graph("feat_001", root=root).get_state(feature_thread_config("feat_001")).values.get("messages"))
        tick()
        assert provider_turns == ["feature_lead", "feature_architect"]
    else:
        from cascade.feature.repair import admit_open_review_repair

        stale_request = {**request, "observed_source_head": "0" * 40}
        refused = admit_open_review_repair(
            "feat_001", "stale-review-observation", root=root,
            requesting_parent_id="epic_001", **stale_request,
        )
        assert refused["waiting"] and refused["generation"] == 1
        request_id = "review-fix:thread-7"
        admitted = request_feature_review_repair(
            "feat_001",
            "review-fix:thread-7",
            root=root,
            requesting_parent_id="epic_001",
            **request,
        )
        assert admitted["admitted"] is True
        assert admitted["wakeup_acknowledged"] is True
        assert admitted["verified"] is False
        assert provider_turns == ["feature_lead", "feature_architect"]
        checkpoint_after_admission = ensure_feature_graph("feat_001", root=root).get_state(
            feature_thread_config("feat_001")
        )
        admitted_history = list((checkpoint_after_admission.values or {}).get("messages", []))

        replay = request_feature_review_repair(
            "feat_001",
            "review-fix:thread-7",
            root=root,
            requesting_parent_id="epic_001",
            **request,
        )
        assert replay["action_id"] == admitted["action_id"]
        assert replay["generation"] == admitted["generation"] == 2
        assert provider_turns == ["feature_lead", "feature_architect"]
        checkpoint = ensure_feature_graph("feat_001", root=root).get_state(
            feature_thread_config("feat_001")
        )
        assert list((checkpoint.values or {}).get("messages", [])) == admitted_history

    from cascade.agent.mcp_wrappers import ToolEffectCollector, build_planning_mcp_servers
    from cascade.agent.mcp_stdio import _handle_message
    from cascade.agent.planning_sandbox import PlanningSandbox

    scratch = tmp_path / "owner-mcp"
    scratch.mkdir()
    server = build_planning_mcp_servers(PlanningSandbox(
        scratch_dir=scratch, repo_root=root, tier="feature", scope_id="feat_001",
        role="feature_lead", workspace_dir=feature_entry.path,
    ))["cascade"]
    config = json.loads(Path(server["env"]["CASCADE_MCP_CONFIG"]).read_text())
    assert config["role"] == "feature_lead"
    assert "mint_task" in config["tool_names"] and "dispatch_task" not in config["tool_names"]

    def owner_mint(*, expected_error=None, **arguments):
        result = _handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "mint_task", "arguments": arguments,
            }}, "feature", "feat_001", root, config["tool_names"],
            ToolEffectCollector(), role=config["role"],
        )["result"]
        if expected_error is not None:
            assert result["isError"] and expected_error in result["content"][0]["text"], result
            return None
        assert not result["isError"], result
        return json.loads(result["content"][0]["text"])

    def mint_repair() -> str:
        return owner_mint(
            title="Repair current review checks",
            body_stub="Change product.py to VALUE = 2 and validate test_product.py.",
            repair_request_id=request_id,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        repair_task_ids = list(pool.map(lambda _index: mint_repair(), range(2)))
    assert repair_task_ids[0] == repair_task_ids[1]
    repair_task_id = repair_task_ids[0]
    feature = read_doc("feat_001", root=feature_entry.path)
    assert feature.meta.children.count(repair_task_id) == 1
    assert original_task_id in feature.meta.children

    if not mandatory:
        early_forge = DeterministicForge(original_review, "open", historical_is_current=True)
        early_forge.current_source_head = original_source
        early_forge.current_target_head = original_target
        monkeypatch.setattr(review, "review_enabled", lambda _root: True)
        monkeypatch.setattr(review, "merge_request_snapshot", early_forge.snapshot)

    from dataclasses import replace
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.feature.repair import repair_task_authorized

    repair_task = read_doc(repair_task_id, root=feature_entry.path).meta
    original_task = read_doc(original_task_id, root=feature_entry.path).meta
    assert approval_evidence(feature.meta, root=root)[0] == "stale"
    assert repair_task_authorized(repair_task, feature.meta, root=root)
    assert not repair_task_authorized(original_task, feature.meta, root=root)
    assert not repair_task_authorized(repair_task, replace(feature.meta, approved_at=None), root=root)
    approval_path = root / ".cascade/feature_approvals.json"
    original_approval = approval_path.read_bytes()
    receipt = json.loads(original_approval)["features"]["feat_001"]
    assert receipt["approval_mode"] == "scope"
    assert receipt["scope_revision"] != approval_evidence(feature.meta, root=root)[1]
    if not mandatory and not target_conflict and not independent:
        # Actual dispatch must reject a lost receipt, changed governing scope,
        # and lost generation authority even after the graph session is reset.
        approval_path.unlink()
        try:
            assert dispatch_task(repair_task_id, "human", root=root).reason == "feature_approval_unavailable"
        finally:
            approval_path.write_bytes(original_approval)
        # Even an apparently current receipt must not replace the independent
        # proof of the originally approved scope and committed introduction.
        changed_receipt = json.loads(original_approval)
        changed_receipt["features"]["feat_001"]["scope_revision"] = approval_evidence(feature.meta, root=root)[1]
        approval_path.write_text(json.dumps(changed_receipt))
        try:
            assert approval_evidence(feature.meta, root=root)[0] == "current"
            assert dispatch_task(repair_task_id, "human", root=root).reason == "feature_repair_authority_unavailable"
        finally:
            approval_path.write_bytes(original_approval)
        original_doc = feature.meta.path.read_text()
        for original, changed in (
            ("In: this contract.", "In: expanded contract."),
            ("Implemented product.py through the supervised Task delivery path.", "Material closeout changed."),
        ):
            assert original in original_doc
            try:
                feature.meta.path.write_text(original_doc.replace(original, changed))
                assert dispatch_task(repair_task_id, "human", root=root).reason == "feature_approval_stale"
            finally:
                feature.meta.path.write_text(original_doc)
        registry = root / ".cascade/reviews.json"
        original_registry = registry.read_bytes()
        review._update_record(root, "feat_001", {"current_generation": admitted["generation"] + 1})
        try:
            assert dispatch_task(repair_task_id, "human", root=root).reason == "feature_approval_stale"
        finally:
            registry.write_bytes(original_registry)
        from cascade.board.parse import render_doc

        unrelated = read_doc(repair_task_id, root=feature_entry.path)
        unrelated.meta.id = "task_001_000_099"
        unrelated.meta.path = unrelated.meta.path.with_name("task_001_000_099_unrelated.md")
        unrelated.meta.path.write_text(render_doc(unrelated))
        try:
            assert dispatch_task(unrelated.meta.id, "human", root=root).reason == "feature_approval_stale"
        finally:
            unrelated.meta.path.unlink()
        ledger = root / ".cascade/executions.json"
        original_ledger = ledger.read_bytes()
        altered = json.loads(original_ledger)
        altered["actions"][admitted["action_id"]]["authority_event_id"] = "lost-authority"
        ledger.write_text(json.dumps(altered))
        try:
            clear_feature_graph_sessions()
            assert dispatch_task(repair_task_id, "human", root=root).reason == "feature_approval_stale"
        finally:
            ledger.write_bytes(original_ledger)
    assert approval_path.read_bytes() == original_approval

    validations: list[dict[str, object]] = []
    physical_task_turns: list[str] = []

    async def scripted_swe_provider(_turn: object) -> RoleResult:
        physical_task_turns.append(repair_task_id)
        if not mandatory:
            assert review.ensure_feature_review("feat_001", root=root).url == original_review.url
            bound = review.review_record_for_feature("feat_001", root=root)
            assert bound["current_generation"] == admitted["generation"] == 2
            assert not bound.get("exact_candidate_proof")
            assert _git(root, "ls-remote", "origin", "refs/heads/feat/feat_001").split()[0] == original_source
        if target_conflict:
            run = get_task_run(repair_task_id)
            conflict = subprocess.run(
                ["git", "merge", "--no-ff", original_target],
                cwd=run.worktree, capture_output=True, text=True,
            )
            assert conflict.returncode != 0
            assert "product.py" in _git(run.worktree, "diff", "--name-only", "--diff-filter=U")
            (run.worktree / "product.py").write_text("VALUE = 1\n")
            _git(run.worktree, "add", "product.py")
            _git(run.worktree, "commit", "-m", "Resolve Epic product conflict")
        invoke_tool(
            repair_task_id,
            "swe_write",
            {
                "path": "test_product.py",
                "content": "from product import VALUE\n\ndef test_value():\n    assert VALUE == 2\n",
            },
            root=root,
            feature_id="feat_001",
        )
        invoke_tool(
            repair_task_id,
            "swe_commit",
            {"message": "add current repair check"},
            root=root,
            feature_id="feat_001",
        )
        red = invoke_tool(
            repair_task_id,
            "swe_run_tests",
            {"cmd": ["pytest", "test_product.py", "-q"]},
            root=root,
            feature_id="feat_001",
        )
        validations.append(red)
        assert red["exit_code"] == 1
        invoke_tool(
            repair_task_id,
            "swe_write",
            {"path": "product.py", "content": "VALUE = 2  # repaired review\n"},
            root=root,
            feature_id="feat_001",
        )
        invoke_tool(
            repair_task_id,
            "swe_commit",
            {"message": "repair current review check"},
            root=root,
            feature_id="feat_001",
        )
        green = invoke_tool(
            repair_task_id,
            "swe_run_tests",
            {"cmd": ["pytest", "test_product.py", "-q"]},
            root=root,
            feature_id="feat_001",
        )
        validations.append(green)
        assert green["exit_code"] == 0
        return RoleResult(text="repair committed and validated", status="finished")

    from cascade.task import boot, wiring, worktree
    from cascade.watchdog import hooks

    monkeypatch.setitem(hooks._boot, "task", [])
    monkeypatch.setitem(hooks._teardown, "task", [])
    monkeypatch.setattr(boot, "_boot_root", None)
    monkeypatch.setattr(wiring, "_wiring_root", None)
    monkeypatch.setattr(worktree, "_root", None)
    wiring.install_task_wiring(root)
    if mandatory:
        from cascade.agent.errors import ProviderBudgetRefusedError
        from cascade.task.swe_turn import _mandatory_child_turn
        action = feature_repair_actions("feat_001", root=root)[0]
        budget_id = action["incident_budget_id"]
        original_budget = read_incident_budget(budget_id, root=root)
        expiry = datetime.fromisoformat(review.review_record_for_feature("feat_001", root=root)["periodic_check"]["fresh_until"])
        with monkeypatch.context() as expired:
            expired.setattr(periodic_checks, "datetime", _budget_clock(expiry + timedelta(seconds=1)))
            with pytest.raises(ProviderBudgetRefusedError, match="refresh_current_mandatory_check"):
                _mandatory_child_turn(repair_task_id, root=root)
        assert read_incident_budget(budget_id, root=root) == original_budget
        # Another Feature lands while the original failed job still names
        # yesterday's base. Continue the same writer on today's exact target.
        (epic_entry.path / "unrelated.py").write_text("UNRELATED = True\n")
        _git(epic_entry.path, "add", "unrelated.py")
        _git(epic_entry.path, "commit", "-m", "Another Feature lands")
        _git(epic_entry.path, "push", "origin", "epic/epic_001")
        original_target = _git(epic_entry.path, "rev-parse", "HEAD")
        tick()
        refreshed = feature_repair_actions("feat_001", root=root)[0]
        assert refreshed["target_head"] == original_target
        assert refreshed["action_id"] == action["action_id"]
        assert refreshed["reserved_task_id"] == repair_task_id
        assert refreshed["original_check_request"] == action["request_evidence"]["check_request"]
        from copy import deepcopy

        current = snapshot(root, review._record_to_mr(review.review_record_for_feature("feat_001", root=root)))
        assert review_health.repair_source_failure(current, refreshed)
        for changed in ({"generation": 77}, {"status": "success"}):
            different = deepcopy(current)
            different["required_check_results"]["checks"]["Recovery contract"].update(changed)
            assert review_health.repair_source_failure(different, refreshed) is None
        assert read_incident_budget(budget_id, root=root) == original_budget
        child = _mandatory_child_turn(repair_task_id, root=root)
        assert child.incident_id == budget_id and child.claim_id == action["claim_id"]
        async def repair_transport(turn, **kwargs):
            assert turn.incident_turn is not None
            assert turn.incident_turn.incident_id == child.incident_id
            assert turn.incident_turn.claim_id == child.claim_id
            if turn.role == "feature_architect":
                from cascade.feature.task_review import review_task
                from cascade.task.execution import execution_view

                pending = execution_view(repair_task_id, root=root)["task_review"]
                assert pending["decision"] == "pending"
                assert pending["evidence"] == validations[-1]["final_validation"]
                review_task(repair_task_id, pending["review_id"], "accept",
                            feature_id="feat_001", root=root)
                provider_turns.append(turn.role)
                return RoleResult(text="Accepted the validated repair", status="finished")
            assert turn.role == "swe"
            return await scripted_swe_provider(turn)
        monkeypatch.setattr(adapter, "_dispatch_role", repair_transport)
        set_task_run_role_fn(None)
    else:
        set_task_run_role_fn(scripted_swe_provider)
    with monkeypatch.context() as scheduling, deferred_kickoffs():
        if mandatory:
            scheduling.setattr(kickoff, "graph_turn_owner_is_live", lambda work: work == "feat_001")
        assert dispatch_task(repair_task_id, "human", root=root).ok
        if mandatory:
            assert wait_for_background_kickoffs(30)
            assert not physical_task_turns
            assert read_incident_budget(budget_id, root=root) == original_budget
    if mandatory:
        from cascade.epic.dependency_approvals import AuthenticatedHuman
        from cascade.feature.repair import resume_exhausted_repair
        from cascade.task.execution import execution_view
        from cascade.task.incident_budget import record_incident_budget_exhaustion

        record_incident_budget_exhaustion(budget_id, "turn allowance consumed", root=root)
        assert kickoff.kickoff_graph_queue_event(repair_task_id, root=root)
        assert execution_view(repair_task_id, root=root)["phase"] == "repair_blocked"
        assert not physical_task_turns
        with monkeypatch.context() as delayed:
            delayed.setattr(kickoff, "kickoff_graph_queue_event", lambda *a, **kw: False)
            args = ("feat_001", action["action_id"], repair_task_id)
            human = AuthenticatedHuman("local:operator")
            with monkeypatch.context() as expired:
                expired.setattr(periodic_checks, "datetime", _budget_clock(expiry + timedelta(hours=2)))
                with pytest.raises(ValueError, match="Recheck"):
                    resume_exhausted_repair(*args, human=human, root=root)
            assert not read_incident_budget(budget_id, root=root)["extensions"]
            assert resume_exhausted_repair(*args, human=human, root=root) == "queued"
            assert resume_exhausted_repair(*args, human=human, root=root) == "already_requested"
        budget = read_incident_budget(budget_id, root=root)
        assert len(budget["extensions"]) == 1
        assert budget["charged"] == original_budget["charged"]
        assert len([e for e in read_events(repair_task_id, 0, root=root)[0]
                    if e.type == "TaskResumeRequested"]) == 1
    with deferred_kickoffs():
        if mandatory:
            assert kickoff.kickoff_graph_queue_event(repair_task_id, root=root)
        repair_run = get_task_run(repair_task_id)
        assert repair_run is not None and repair_run.state != "booting"
    assert wait_for_background_kickoffs(90)
    # The SWE can enqueue the Architect after the first wait inspected the Feature queue.
    if mandatory:
        assert wait_for_background_kickoffs(30)
    if physical_task_turns != [repair_task_id]:
        from cascade.task.execution import execution_view

        pytest.fail(
            repr(
                {
                    "run": repair_run,
                    "execution": execution_view(repair_task_id, root=root),
                    "events": read_events(repair_task_id, 0, root=root)[0],
                }
            )
        )
    assert [row["exit_code"] for row in validations] == [1, 0]
    old_validation = validations[0]["final_validation"]
    current_validation = validations[1]["final_validation"]
    assert old_validation["deliverable_sha"] != current_validation["deliverable_sha"]
    if mandatory:
        from cascade.task.execution import execution_view

        assert execution_view(repair_task_id, root=root)["task_review"]["decision"] == "accept"
        # The Architect handoff also drains the accepted delivery queue.
        assert read_doc(repair_task_id, root=root).meta.status == "completed"
    else:
        assert merge_task_branch(repair_task_id, root=root).ok

    repair_action = current_feature_repair_record("feat_001", root=root)
    assert repair_action is not None
    assert repair_action["action_id"] == admitted["action_id"]
    assert repair_action["reserved_task_id"] == repair_task_id
    assert repair_action["final_validation"] == current_validation
    if not mandatory:
        assert repair_action["approval_reference"] == "approved-feature-plan"

    # The merge command may finish before the queue consumer persists the
    # Feature receipt. Replay concurrent sweeps with the scheduling index gone.
    from cascade.task_rollup import completed_repair_delivery, invalidate_task_merge, pending_task_merges
    from cascade.feature.repair import reconcile_feature_repair_delivery
    invalidate_task_merge(repair_task_id, root=root)
    assert repair_task_id not in pending_task_merges(root)
    assert completed_repair_delivery(
        repair_task_id, {**repair_action, "generation": repair_action["generation"] + 1}, root=root
    ) is None
    with ThreadPoolExecutor(max_workers=2) as pool:
        completed = list(pool.map(lambda _: retry_pending_task_merges(root), range(2)))
    assert all(repair_task_id not in row for row in completed)
    receipt = current_feature_repair_record("feat_001", root=root)
    assert receipt["delivery_receipt"]["final_validation"] == current_validation
    if independent:
        assert reconcile_feature_repair_delivery("feat_001", root=root)["delivery_prerequisite"] == "exact_completed_verifier_delivery"
        with monkeypatch.context() as scoped_review:
            scoped_review.setattr(review, "review_enabled", lambda _: True)
            with pytest.raises(GitError, match="exact_completed_verifier_delivery"):
                review.ensure_feature_review("feat_001", root=root)
        assert _git(root, "ls-remote", "origin", "refs/heads/feat/feat_001").split()[0] == original_source
        immutable_reservation = {key: receipt[key] for key in ("reserved_task_id", "reserved_task_spec_digest", "reserved_mint_request_digest")}
        verifier_args = dict(title="Independently verify delivered product", repair_request_id=request_id,
                             repair_verifier=True, depends_on=[repair_task_id],
                             skills=["skills/roles/software_developer/SKILL.md"],
                             body_stub="Verify the delivered product with an independent acceptance check.")
        verifier_id = owner_mint(**verifier_args)
        assert verifier_id not in {original_task_id, repair_task_id}
        clear_feature_graph_sessions()
        assert owner_mint(**verifier_args) == verifier_id
        owner_mint(expected_error="reserved repair child specification changed", **{
            **verifier_args, "body_stub": "Changed verifier contract",
        })
        verifier_doc = read_doc(verifier_id, root=feature_entry.path)
        assert verifier_doc.meta.depends_on == [repair_task_id]
        skill = Path("skills/roles/software_developer/SKILL.md")
        assert verifier_doc.meta.skills == [skill]
        assert str(skill) in verifier_doc.body.split("## Skills")[1]
        assert (feature_entry.path / skill).is_file()
        assert reconcile_feature_repair_delivery("feat_001", root=root)["delivery_prerequisite"] == "exact_completed_verifier_delivery"
        product = feature_entry.path / "product.py"
        original_product = product.read_text()
        product.write_text("VALUE = 99\n")
        _git(feature_entry.path, "add", "product.py")
        _git(feature_entry.path, "commit", "-m", "Change relevant verifier input")
        changed = dispatch_task(verifier_id, "human", root=root)
        assert not changed.ok, changed
        product.write_text(original_product)
        _git(feature_entry.path, "add", "product.py")
        _git(feature_entry.path, "commit", "-m", "Restore exact delivered input")
        async def independent_provider(_turn):
            run = get_task_run(verifier_id)
            assert run is not None
            assert (run.worktree / "product.py").read_text() == original_product
            (run.worktree / "test_independent.py").write_text("from product import VALUE\n\ndef test_acceptance():\n    assert VALUE == 99\n")
            invoke_tool(verifier_id, "swe_commit", {"message": "independent acceptance"}, root=root, feature_id="feat_001")
            red = invoke_tool(verifier_id, "swe_run_tests", {"cmd": ["pytest", "test_independent.py", "-q"]}, root=root, feature_id="feat_001")
            assert red["exit_code"] == 1
            assert reconcile_feature_repair_delivery("feat_001", root=root)["delivery_prerequisite"] == "exact_completed_verifier_delivery"
            (run.worktree / "test_independent.py").write_text("from product import VALUE\n\ndef test_acceptance():\n    assert VALUE == 2\n")
            invoke_tool(verifier_id, "swe_commit", {"message": "verify delivered product"}, root=root, feature_id="feat_001")
            green = invoke_tool(verifier_id, "swe_run_tests", {"cmd": ["pytest", "test_independent.py", "-q"]}, root=root, feature_id="feat_001")
            assert green["exit_code"] == 0 and green["final_validation"]
            return RoleResult(text="independent acceptance passed", status="finished")
        set_task_run_role_fn(independent_provider)
        with deferred_kickoffs():
            assert dispatch_task(verifier_id, "human", root=root).ok
        assert wait_for_background_kickoffs(90)
        assert merge_task_branch(verifier_id, root=root).ok
        receipt = reconcile_feature_repair_delivery("feat_001", root=root)
        assert receipt["verifier_delivery_receipt"]["final_validation"]["task_id"] == verifier_id
        assert {key: receipt[key] for key in immutable_reservation} == immutable_reservation
        assert receipt["delivery_receipt"]["final_validation"] == current_validation
        assert receipt["verifier_final_validation"] == receipt["verifier_delivery_receipt"]["final_validation"]
        assert receipt["verifier_final_validation"]["feature_base_sha"] != current_validation["feature_base_sha"]
        assert receipt["phase"] == "review_pending"
        product.write_text("VALUE = 99\n")
        try:
            stale = reconcile_feature_repair_delivery("feat_001", root=root)
            assert stale["delivery_prerequisite"] == "exact_completed_verifier_delivery"
            assert current_feature_repair_record("feat_001", root=root)["phase"] == "delivery_pending"
        finally:
            product.write_text(original_product)
        reused = reconcile_feature_repair_delivery("feat_001", root=root)
        assert reused["phase"] == "review_pending"
        assert reused["verifier_delivery_receipt"] == receipt["verifier_delivery_receipt"]
        assert reused["delivery_receipt"] == receipt["delivery_receipt"]
        receipt = reused
        assert approval_path.read_bytes() == original_approval
    assert receipt == reconcile_feature_repair_delivery("feat_001", root=root)
    assert receipt["phase"] == "review_pending"
    delivery = review.feature_delivery_view("feat_001", root=root)
    assert delivery["next_prerequisite"] == "publish_repair_review", delivery
    delivered_head = _git(feature_entry.path, "rev-parse", "HEAD")
    delivered_tree = _git(feature_entry.path, "rev-parse", "HEAD^{tree}")
    if target_conflict:
        assert _git(feature_entry.path, "merge-base", original_target, delivered_head) == original_target
        product = feature_entry.path / "product.py"
        product.write_text("VALUE = 99\n")
        with pytest.raises(GitError, match="tracked changes"):
            prepare_feature_publication("feat_001", root=root)
        _git(feature_entry.path, "add", "product.py")
        _git(feature_entry.path, "commit", "-m", "Unvalidated post-delivery edit")
        with pytest.raises(GitError, match="exact_delivered_product_tree"):
            prepare_feature_publication("feat_001", root=root)
        _git(feature_entry.path, "reset", "--hard", delivered_head)
        history = prepare_feature_publication("feat_001", root=root)
        assert history.tip_sha == delivered_head
        assert set(history.task_ids) == {original_task_id, repair_task_id}
        assert current_feature_repair_record("feat_001", root=root) == receipt
    assert read_doc(repair_task_id, root=root).meta.status == "completed"

    forge = DeterministicForge(
        original_review, "open", historical_is_current=True
    )
    forge.current_source_head = original_source
    forge.current_target_head = original_target
    monkeypatch.setattr(review, "review_enabled", lambda _root: True)
    if not mandatory:
        monkeypatch.setattr(review, "merge_request_snapshot", forge.snapshot)
        monkeypatch.setattr("cascade.tracking.merge_request_snapshot", forge.snapshot)
    else:
        monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "find_merge_request", forge.find)
    monkeypatch.setattr(review, "create_merge_request", forge.create)
    if not mandatory:
        from cascade import tracking

        with monkeypatch.context() as interrupted:
            def fail_before_push(*args, **kwargs):
                raise GitError("interrupted before push")
            interrupted.setattr(tracking, "publish_leased_review_source", fail_before_push)
            with pytest.raises(GitError, match="interrupted before push"):
                review.ensure_feature_review("feat_001", root=root)
        assert not review.review_record_for_feature("feat_001", root=root).get("exact_candidate_proof")
        pushes = []
        real_push = tracking.publish_leased_review_source

        def count_push(*args, **kwargs):
            pushes.append((args, kwargs))
            return real_push(*args, **kwargs)

        with monkeypatch.context() as concurrent:
            concurrent.setattr(tracking, "publish_leased_review_source", count_push)
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda _: review.poll_feature_reviews(root), range(2)))
        assert len(pushes) == 1
        forge.current_source_head = _git(root, "ls-remote", "origin", "refs/heads/feat/feat_001").split()[0]
        assert forge.current_source_head != original_source
        with monkeypatch.context() as replayed:
            replayed.setattr(tracking, "publish_leased_review_source", lambda *_a, **_kw: pytest.fail("duplicate repair push"))
            published = review.ensure_feature_review("feat_001", root=root)
    else:
        record_incident_budget_exhaustion(budget_id, "turn allowance consumed", root=root)
        published = review.ensure_feature_review("feat_001", root=root)
    assert published is not None and published.url == original_review.url
    current_review = review.review_record_for_feature("feat_001", root=root)
    assert current_review is not None
    corrected_source = str(current_review["source_head"])
    assert corrected_source != original_source
    if target_conflict:
        assert _git(feature_entry.path, "rev-parse", f"{corrected_source}^{{tree}}") == delivered_tree
        assert _git(feature_entry.path, "merge-base", original_target, corrected_source) == original_target
        assert _git(feature_entry.path, "merge-base", receipt["introduction_commit"], corrected_source) == receipt["introduction_commit"]
        assert _git(feature_entry.path, "show", f"{corrected_source}:unrelated.py") == "UNRELATED = True"
        assert read_doc("feat_001", root=feature_entry.path).meta.status == "active"
        assert current_review["exact_candidate_proof"]["identity"]["candidate"]["result_tree"] == delivered_tree
    assert current_review["action_id"] == admitted["action_id"]
    assert len(forge.created) == 0
    if independent:
        authority = current_review["exact_candidate_proof"]["identity"]["review"]["repair_authority"]
        assert authority["verifier_delivery_receipt"] == receipt["verifier_delivery_receipt"]
        assert authority["delivery_receipt"] == receipt["delivery_receipt"]
        assert _git(feature_entry.path, "show", f"{corrected_source}:test_independent.py").endswith("assert VALUE == 2")
    if mandatory:
        observed.update(source=corrected_source, conclusion="success")
        # The first forge read after push still reported the old head. Replay
        # must join the checkpoint without another push or validation.
        with monkeypatch.context() as replay:
            replay.setattr("cascade.tracking.publish_leased_review_source",
                           lambda *a, **kw: pytest.fail("duplicate push"))
            review.ensure_feature_review("feat_001", root=root)
        action = current_feature_repair_record("feat_001", root=root)
        assert action["publication_receipt"] == current_review["exact_candidate_proof"]
        with monkeypatch.context() as missing:
            missing.setattr("cascade.task.action_recovery.load_action", lambda *a, **kw: {})
            assert review.matching_exact_result_receipt(current_review, snapshot(root, published), root=root) is None
        tick()
        assert review.feature_review_view("feat_001", root=root)["periodic_check"]["restoration"]["state"] != "restored"
        observed["run"] = 42
        tick()
        projected = review.feature_review_view("feat_001", root=root)
        assert projected["periodic_check"]["restoration"]["state"] == "restored", projected
        assert calls[-1] == {"source": corrected_source, "run": 42, "conclusion": "success"}
        assert not projected["repair"]["verified"]
        assert len(feature_repair_actions("feat_001", root=root)) == 1
        assert provider_turns == ["feature_lead", "feature_architect", "feature_architect"]
        budget = read_incident_budget(budget_id, root=root)
        assert budget["charged"]["paid_turns"] == 4
        assert budget["status"] == "exhausted"
        assert current_review["exact_candidate_proof"]["kind"] == "accepted_task"
        assert budget["charged"]["tool_attempts"] == 0
        assert len(budget["operations"]) == 4
        assert all(operation["state"] == "settled" for operation in budget["operations"].values())
        authority = [event for event in read_events("feat_001", 0, root=root)[0]
                     if event.type == "FeatureRepairAuthorized"]
        assert len(authority) == 1
        assert authority[0].payload["action_id"] == admitted["action_id"]
        assert authority[0].payload["incident_budget_id"] == budget_id
        assert authority[0].payload["claim_id"] == child.claim_id
        assert physical_task_turns == [repair_task_id]
        assert _git(root, "ls-remote", "origin", "refs/heads/feat/feat_001").split()[0] == corrected_source
        return
    forge.comments = [
        {
            "id": "review-thread-7",
            "body": "Keep this review discussion attached to the original PR.",
            "author": {"login": "reviewer"},
        }
    ]
    review.poll_feature_reviews(root)
    current_review = review.review_record_for_feature("feat_001", root=root)
    assert current_review is not None
    assert current_review["seen_comments"] == ["review-thread-7"]

    forge.current_source_head = corrected_source
    forge.required_check_policy = {
        "available": True,
        "source_head": original_source,
        "target_head": original_target,
        "required": ["product"],
    }
    forge.required_check_results = {
        "available": True,
        "source_head": original_source,
        "target_head": original_target,
        "statuses": {"product": "success"},
        "checks": {
            "product": {
                "status": "success",
                "source_head": original_source,
                "generation": 1,
            }
        },
    }
    stale = reconcile_open_review_repair("feat_001", root=root)
    assert stale["verified"] is False
    assert stale["reason"] == "required_check_policy_stale"

    _git(epic_entry.path, "merge", "--no-ff", corrected_source, "-m", "merge repaired review")
    forge.current_state = "merged"
    forge.current_merge_sha = _git(epic_entry.path, "rev-parse", "HEAD")
    forge.current_target_head = forge.current_merge_sha
    forge.required_check_policy = {
        "available": True,
        "source_head": corrected_source,
        "target_head": forge.current_target_head,
        "required": ["product"],
    }
    forge.required_check_results = {
        "available": True,
        "source_head": corrected_source,
        "target_head": forge.current_target_head,
        "statuses": {"product": "success"},
        "checks": {
            "product": {
                "status": "success",
                "source_head": corrected_source,
                "generation": 2,
            }
        },
    }
    _git(epic_entry.path, "push", "origin", "epic/epic_001")
    assert _git(epic_entry.path, "status", "--porcelain") == ""
    # Local Epic documentation may advance after the remote merge.
    (epic_entry.path / "docs/architecture-review.md").write_text("Independently reviewed.\n")
    _git(epic_entry.path, "add", "docs/architecture-review.md")
    _git(epic_entry.path, "commit", "-m", "Record Epic review")
    # A generic completion sweep can race the merge-commit CI run. It must
    # leave the existing publication alone until independent verification.
    review._observe_review_state("feat_001", current_review, forge.snapshot(root, original_review), root=root)
    with monkeypatch.context() as waiting:
        waiting.setattr(review, "review_enabled", lambda _: True)
        waiting.setattr(review, "merge_request_snapshot", lambda *_: pytest.fail("republished a merged repair"))
        assert review.ensure_feature_review("feat_001", root=root).url == original_review.url
    assert not review.review_record_for_feature("feat_001", root=root)["closed"]
    # The accepted merge and independent postcheck precede owner retirement.
    # Replaying the ledger after retirement must not require a second owner.
    assert review.reconcile_feature_review_completions(root) == ["feat_001"]
    accepted_pending = review.review_record_for_feature("feat_001", root=root)
    assert accepted_pending is not None and accepted_pending["closed"] is True
    # Acceptance synchronization may add the completed lifecycle copy on the
    # intended target.  The next forge/check observation names that current
    # target while retaining the human-accepted merge object.
    forge.current_target_head = _git(epic_entry.path, "rev-parse", "HEAD")
    forge.required_check_policy["target_head"] = forge.current_target_head
    forge.required_check_results["target_head"] = forge.current_target_head
    _git(epic_entry.path, "push", "origin", "epic/epic_001")
    # A later Epic commit is no reason to re-poll a retired Feature.
    with monkeypatch.context() as idle:
        idle.setattr(review, "merge_request_snapshot", lambda *_: pytest.fail("repolled accepted Feature"))
        assert review.reconcile_feature_review_completions(root) == []
    assert review.review_record_for_feature("feat_001", root=root) == accepted_pending
    # A supplied current observation still updates the displayed target.
    assert review.reconcile_feature_review_completions(
        root, observed={"feat_001": (accepted_pending, forge.snapshot(root, original_review))},
    ) == []
    refreshed = review.review_record_for_feature("feat_001", root=root)
    assert refreshed["observed_target_sha"] == forge.current_target_head
    assert refreshed["accepted_merge_sha"] == forge.current_merge_sha
    verified = max(feature_repair_actions("feat_001", root=root), key=lambda row: row["generation"])["verification_postcheck"]
    assert verified["verified"] is True
    assert verified["repair_action_id"] == admitted["action_id"]
    assert verified["checked_source_head"] == corrected_source
    assert verified["required_check_results"]["source_head"] == corrected_source
    assert verified["accepted_merge_sha"] == forge.current_merge_sha
    assert verified["target_head"] == accepted_pending["observed_target_sha"]
    assert "post_merge_ci" not in verified
    assert review.reconcile_feature_review_completions(root) == []

    retire_terminal_registered_worktrees(root)
    assert get_integration_worktree(root, "feature", "feat_001") is None
    assert len(feature_repair_actions("feat_001", root=root)) == 2
    assert current_feature_repair_record("feat_001", root=root) is None
    accepted = review.review_record_for_feature("feat_001", root=root)
    assert accepted is not None and accepted["closed"] is True
    assert accepted["url"] == original_review.url
    assert accepted["seen_comments"] == ["review-thread-7"]

    # A later policy edit and owner retirement must not reopen a verified
    # repair. Recover the stale waits left by older completion sweeps.
    if not (mandatory or target_conflict or independent):
        with (root / "cascade.toml").open("a") as config:
            config.write("\n# changed after the Feature was delivered\n")
        review._update_record(root, "feat_001", {
            "acceptance_wait": "restore_exact_merge_evidence",
            "closeout_blocker": {"code": "repair_owner_or_claim_changed"},
        })
        monkeypatch.setattr(review, "push_branch", lambda *_: pytest.fail("republished completed work"))
        assert review.reconcile_feature_review_completions(root, feature_ids={"feat_001"}) == []
        restored = review.review_record_for_feature("feat_001", root=root)
        assert not restored.get("acceptance_wait") and not restored.get("closeout_blocker")
        assert restored["completion_receipt"] == accepted["completion_receipt"]
        assert restored["accepted_candidate_proof"] == accepted["accepted_candidate_proof"]
        latest = max(feature_repair_actions("feat_001", root=root), key=lambda row: row["generation"])
        assert latest["verification_postcheck"] == verified
        projected = review.feature_review_view("feat_001", root=root)
        assert projected["delivery_status"] == "verified_integrated"
        assert projected["repair"]["verified"]
        monkeypatch.setattr(review, "merge_request_snapshot", lambda *_: pytest.fail("repolled retired repair"))
        assert review.reconcile_feature_review_completions(root) == []

        # Explicit contradictory evidence still requires investigation.
        changed = {**forge.snapshot(root, original_review), "merge_sha": "b" * 40}
        review.reconcile_feature_review_completions(root, observed={"feat_001": (restored, changed)})
        assert review.feature_delivery_view("feat_001", root=root)["phase"] == "merge_verification_pending"
    assert provider_turns == ["feature_lead", "feature_architect"]
    assert physical_task_turns == [repair_task_id]


@pytest.mark.parametrize("split_roots", [True, False], ids=["split-roots", "colocated"])
def test_watchdog_owner_repair_delivers_and_independently_verifies_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, split_roots: bool
) -> None:
    """Join the production queue, owner tools, publication, and postcheck."""

    from cascade.feature.recovery import recover_task
    from cascade.review import reconcile_feature_review_completions
    from cascade.task.action_recovery import load_action
    from cascade.watchdog.audit_recovery import dispatch_audit_recovery
    from cascade.watchdog.capabilities import default_capability_registry
    from cascade.watchdog.incident_postcheck import reconcile_parent_lifecycle_incident
    from cascade.workspace.runtime_identity import verify_current_loaded_runtime_identity
    from cascade.workspace.supervisor_status import read_supervisor_status

    root = make_repo(tmp_path / "product", role_skills=True)
    tracking = make_repo(tmp_path / "tracking") if split_roots else root
    if split_roots:
        set_project_context(ProjectContext.split(root, tracking))
    source = Path(__file__).resolve().parents[1]
    shutil.copytree(
        source / "cascade",
        root / "cascade",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    config = "[automation]\nenabled = false\npoll_seconds = 999\n"
    if split_roots:
        config = f'tracking_repository = {json.dumps(str(tracking))}\n' + config
    (root / "cascade.toml").write_text(config, encoding="utf-8")
    _git(root, "add", "cascade", "cascade.toml", "skills")
    _git(root, "commit", "-m", "seed production recovery source")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    push_log = tmp_path / f"pushes-{'split' if split_roots else 'colocated'}.jsonl"
    push_hook = remote / "hooks" / "post-receive"
    push_hook.write_text(
        "#!/bin/sh\nwhile read old new ref; do "
        f'printf "%s %s %s\\n" "$old" "$new" "$ref" >> "{push_log}"; '
        "done\n",
        encoding="utf-8",
    )
    push_hook.chmod(0o755)
    _git(root, "remote", "add", "origin", str(remote))
    (root / ".git/info/exclude").write_text(
        ".cascade/\ndocs/_queue/\ndocs/_war_room/\n", encoding="utf-8"
    )
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    epic_doc = read_doc("epic_001", root=root)
    epic_doc.meta.children.append("feat_001")
    write_doc(epic_doc, root=root)
    feature_doc = read_doc("feat_001", root=root)
    feature_doc.body += (
        "\n## Closeout\n\nThe repaired product is covered by its real validator.\n"
    )
    write_doc(feature_doc, root=root)
    _select_roles(
        root, "epic_001", "epic_manager", "epic_architect", "feature_lead",
        "feature_architect", "swe",
    )
    _select_roles(root, "feat_001", "feature_lead", "feature_architect", "swe")
    if split_roots:
        # Product history retains the reviewed brief used to cut integration
        # branches; the distinct tracking checkout remains the mutation owner.
        shutil.copytree(tracking / "docs", root / "docs", dirs_exist_ok=True)
        _git(root, "add", "docs")
        _git(root, "commit", "-m", "bind reviewed tracking briefs to product base")
    _git(root, "push", "-u", "origin", "HEAD:main")
    assert activate_epic("epic_001", "human", root=root).ok
    approve_board_feature(root, "feat_001")
    assert dispatch_feature("feat_001", "human", root=root).ok
    feature_entry = get_integration_worktree(root, "feature", "feat_001")
    epic_entry = get_integration_worktree(root, "epic", "epic_001")
    assert feature_entry is not None and epic_entry is not None

    task_id = mint_task(
        "Repair the product", body_stub="Repair and validate product.py.",
        feature_id="feat_001", root=root,
    )
    from cascade.task import invoke_tool

    physical_turns: list[str] = []
    task_validations: list[dict[str, object]] = []
    repaired_adapter = (
        source / "cascade" / "feature" / "recovery.py"
    ).read_text(encoding="utf-8") + "\n# reviewed late-repair adapter revision\n"

    async def scripted_provider(_turn: object) -> RoleResult:
        physical_turns.append(task_id)
        for path, content in (
            ("product.py", "VALUE = 0\n"),
            ("test_product.py", "from product import VALUE\n\ndef test_value():\n    assert VALUE == 1\n"),
            ("cascade/feature/recovery.py", repaired_adapter),
            (".gitignore", "__pycache__/\n.pytest_cache/\n"),
        ):
            invoke_tool(
                task_id, "swe_write", {"path": path, "content": content},
                root=root, feature_id="feat_001",
            )
        invoke_tool(
            task_id, "swe_commit", {"message": "retain the real failing repair"},
            root=root, feature_id="feat_001",
        )
        red = invoke_tool(
            task_id, "swe_run_tests", {"cmd": ["pytest", "test_product.py", "-q"]},
            root=root, feature_id="feat_001",
        )
        task_validations.append(red)
        assert red["exit_code"] == 1 and "assert 0 == 1" in red["output"], red["output"]
        # CPython's timestamp-based bytecode cache uses whole seconds and size.
        # A same-size edit on a fast runner can otherwise reuse the red module.
        invoke_tool(
            task_id, "swe_write", {"path": "product.py", "content": "VALUE = 1  # repaired\n"},
            root=root, feature_id="feat_001",
        )
        invoke_tool(
            task_id, "swe_commit", {"message": "repair the product"},
            root=root, feature_id="feat_001",
        )
        green = invoke_tool(
            task_id, "swe_run_tests", {"cmd": ["pytest", "test_product.py", "-q"]},
            root=root, feature_id="feat_001",
        )
        task_validations.append(green)
        assert green["exit_code"] == 0, green["output"]
        assert green["final_validation"]["task_id"] == task_id
        return RoleResult(text="repair tested and queued", status="finished")

    from cascade.task.graph import set_task_run_role_fn
    from cascade.workspace.kickoff import (
        deferred_kickoffs,
        wait_for_background_kickoffs,
    )

    # Production dispatch creates a booting worktree and only the wired boot
    # hooks may transition it to coding. Install the same hooks as the worker;
    # a scripted provider does not authorize bypassing boot or skill loading.
    from cascade.task import boot, wiring, worktree
    from cascade.watchdog import hooks

    monkeypatch.setitem(hooks._boot, "task", [])
    monkeypatch.setitem(hooks._teardown, "task", [])
    monkeypatch.setattr(boot, "_boot_root", None)
    monkeypatch.setattr(wiring, "_wiring_root", None)
    monkeypatch.setattr(worktree, "_root", None)
    wiring.install_task_wiring(root)
    set_task_run_role_fn(scripted_provider)
    with deferred_kickoffs():
        assert dispatch_task(task_id, "human", root=root).ok
        run = get_task_run(task_id)
        assert run is not None and run.state != "booting"
    # This journey performs two real pytest subprocesses in the background;
    # allow scheduler contention without turning the wait into a latency SLA.
    assert wait_for_background_kickoffs(90)
    assert physical_turns == [task_id]
    assert [result["exit_code"] for result in task_validations] == [1, 0]
    red_target = task_validations[0]["final_validation"]
    green_target = task_validations[1]["final_validation"]
    assert isinstance(red_target, dict) and isinstance(green_target, dict)
    assert red_target["deliverable_sha"] != green_target["deliverable_sha"]
    completed_task_run = get_task_run(task_id)
    assert completed_task_run is not None
    assert green_target["deliverable_sha"] == _git(
        completed_task_run.worktree, "rev-parse", "HEAD"
    )
    assert green_target["feature_base_sha"] == red_target["feature_base_sha"]
    if split_roots and get_integration_worktree(root, "epic", "epic_001") is None:
        from cascade.workspace.integration_worktree import repair_missing_worktree

        restored_epic = repair_missing_worktree("epic", "epic_001", trunk=root)
        assert restored_epic is not None
        epic_entry = restored_epic

    # Reproduce the admitted obligation after the Task has queued green
    # delivery, but before the supervisor consumes it. Move the parent only
    # after the asynchronous boot/turn has finished; do not race board reads.
    move_doc("feat_001", "completed", root=feature_entry.path)
    from cascade.boss.rollup import _emit_feature_completed

    if not split_roots:
        _emit_feature_completed("feat_001", "epic_001", root)

    from cascade.task.action_recovery import resume_action
    from cascade.task_rollup import _resume_queued_merge

    refused = resume_action(
        f"{task_id}:queued_merge", root=root,
        execute=lambda _context: _resume_queued_merge(task_id, root),
        now=datetime(2020, 1, 1, tzinfo=timezone.utc),
    )
    assert refused["failure_classification"] == "parent_lifecycle_mismatch"
    queued = load_action(f"{task_id}:queued_merge", root=root)
    mismatch = queued["metadata"]["parent_lifecycle_mismatch"]
    mismatch_generation = mismatch["authoritative_generation"]
    original_incident_id = f"{task_id}:queued_merge"
    budget_generation = queued["incident"]["authoritative_generation"]
    bound_budget = bind_incident_budget(
        original_incident_id,
        original_incident_id,
        budget_generation,
        {"policy_version": POLICY_VERSION},
        root=root,
    )
    assert bound_budget["incident_id"] == original_incident_id
    assert bound_budget["original_action_id"] == original_incident_id

    from cascade.watchdog.audit import project_audit_observation

    first_observation = project_audit_observation(
        task_id, root=root, monotonic=lambda: 0.0
    )
    assert first_observation.classification == "proven_incident"
    assert dispatch_audit_recovery(root, task_id, timeout_seconds=90)
    repair_incident = next(
        row["incident"]
        for row in recovery_actions(root=root)
        if row.get("incident", {}).get("work_id") == task_id
        and row.get("incident", {}).get("failure_class")
        == "parent_lifecycle_mismatch"
    )
    incident_generation = repair_incident["authoritative_generation"]
    assert repair_incident["original_incident_id"] == original_incident_id
    adapter_budget = read_incident_budget(original_incident_id, root=root)
    assert adapter_budget is not None
    _assert_same_incident_budget(bound_budget, adapter_budget)
    assert adapter_budget["charged"]["tool_attempts"] == 1
    assert len(adapter_budget["operations"]) == 1
    owner_result = recover_task(
        task_id,
        feature_id="feat_001",
        root=root,
        expected_generation=mismatch_generation,
    )
    assert owner_result["executed"] is False
    assert owner_result["refusal"]["code"] in {
        "incident_no_longer_matches", "authoritative_generation_changed"
    }
    from cascade.feature import repair as repair_module
    from cascade.task.action_recovery import _read_payload, _write_payload
    from cascade.task.lifecycle_lock import lifecycle_root
    from cascade.task_rollup import (
        completed_repair_delivery, invalidate_task_merge, pending_task_merges,
    )

    # Colocated tracking puts lifecycle cards in the product tree. Keep
    # the Task hook from integrating locally before the simulated forge.
    if not split_roots:
        target_before_delivery = _git(epic_entry.path, "rev-parse", "HEAD")

    # Lose the receipt write after the real merge and before the next sweep.
    # The original action still settles; no second merge claim is needed.
    with monkeypatch.context() as interrupted:
        def unavailable_review(*args, **kwargs):
            raise GitError("Forge unavailable during Task delivery")

        if not split_roots:
            interrupted.setattr(review, "review_enabled", lambda _root: True)
            interrupted.setattr(review, "ensure_feature_review", unavailable_review)
        interrupted.setattr(
            repair_module, "reconcile_feature_repair_delivery",
            repair_module.current_feature_repair_record,
        )
        delivered = resume_action(
            f"{task_id}:queued_merge", root=root,
            execute=lambda _context: _resume_queued_merge(task_id, root),
        )
    assert delivered["recovery_state"] == "completed"
    assert delivered["metadata"]["final_validation"] == green_target
    assert "feature_repair" not in delivered["metadata"]
    admitted = current_feature_repair_record("feat_001", root=root)
    assert admitted["phase"] == "parent_enabled"
    assert admitted["next_action"] == "resume_original_task_delivery"
    assert not admitted.get("delivery_receipt")
    invalidate_task_merge(task_id, root=root)
    assert task_id not in pending_task_merges(root)
    assert completed_repair_delivery(task_id, admitted, root=root)
    for change in (
        {"task_id": "task_999"},
        {"generation": admitted["generation"] + 1},
        {"repair_route": "open_review"},
        {"request_id": "different:queued_merge"},
        {"scope_reference": "different-admission"},
    ):
        assert completed_repair_delivery(task_id, {**admitted, **change}, root=root) is None

    ledger_root = lifecycle_root(root)
    original_ledger = _read_payload(ledger_root)
    for mutation in ("missing_mismatch", "wrong_pair", "wrong_merge", "missing_authority",
                     "wrong_route", "wrong_generation", "wrong_task", "wrong_request"):
        changed = json.loads(json.dumps(original_ledger))
        action = changed["actions"][original_incident_id]
        if mutation == "missing_mismatch":
            del action["metadata"]["parent_lifecycle_mismatch"]
        elif mutation == "wrong_pair":
            action["metadata"]["final_validation"]["deliverable_sha"] = green_target["feature_base_sha"]
        elif mutation == "wrong_merge":
            action["attempts"][-1]["completion_metadata"]["merge_sha"] = green_target["feature_base_sha"]
        elif mutation == "missing_authority":
            del changed["actions"][admitted["action_id"]]["authority_event_id"]
        else:
            field, value = {
                "wrong_route": ("repair_route", "open_review"),
                "wrong_generation": ("generation", admitted["generation"] + 1),
                "wrong_task": ("task_id", "task_999"),
                "wrong_request": ("request_id", "different:queued_merge"),
            }[mutation]
            changed["actions"][admitted["action_id"]][field] = value
        _write_payload(ledger_root, changed)
        try:
            current = current_feature_repair_record("feat_001", root=root)
            assert completed_repair_delivery(task_id, current, root=root) is None
            assert repair_module.reconcile_feature_repair_delivery("feat_001", root=root)["delivery_prerequisite"]
            assert not current_feature_repair_record("feat_001", root=root).get("delivery_receipt")
        finally:
            _write_payload(ledger_root, original_ledger)

    event_file = root / "docs/_queue/feat_001.jsonl"
    event_bytes = event_file.read_bytes()
    rows = [json.loads(line) for line in event_bytes.splitlines()]
    merged_event = next(row for row in rows if row["type"] == "TaskMerged")
    for changed_rows in (
        [row for row in rows if row is not merged_event],
        rows + [merged_event],
        [{**row, "payload": {**row["payload"], "merge_sha": green_target["feature_base_sha"]}}
         if row is merged_event else row for row in rows],
    ):
        event_file.write_text("".join(json.dumps(row) + "\n" for row in changed_rows))
        try:
            assert completed_repair_delivery(task_id, admitted, root=root) is None
        finally:
            event_file.write_bytes(event_bytes)

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda _: retry_pending_task_merges(root), range(2))) == [[], []]
    reconciled = current_feature_repair_record("feat_001", root=root)
    assert reconciled["phase"] == "review_pending"
    assert reconciled["action_id"] == admitted["action_id"]
    assert reconciled["generation"] == admitted["generation"]
    assert reconciled["delivery_receipt"]["final_validation"] == green_target
    assert load_action(original_incident_id, root=root) == delivered
    assert repair_module.reconcile_feature_repair_delivery("feat_001", root=root) == reconciled

    forge = DeterministicForge(
        MergeRequest("https://forge.example/pulls/old", "0", "github",
                     "feat/feat_001", "epic/epic_001", False),
        "open",
    )
    if not split_roots:
        assert _git(epic_entry.path, "rev-parse", "HEAD") == target_before_delivery
    monkeypatch.setattr(review, "review_enabled", lambda _root: True)
    monkeypatch.setattr(review, "merge_request_snapshot", forge.snapshot)
    monkeypatch.setattr(review, "find_merge_request", forge.find)
    monkeypatch.setattr(review, "create_merge_request", forge.create)
    from cascade.boss.rollup import try_complete_feature

    if get_integration_worktree(root, "epic", "epic_001") is None:
        from cascade.workspace.integration_worktree import repair_missing_worktree

        restored_epic = repair_missing_worktree("epic", "epic_001", trunk=root)
        assert restored_epic is not None
        epic_entry = restored_epic

    # Reserve the expensive owner operation before entering the production
    # publication path. The first process dies after the remote and forge
    # accept the exact publication but before its local generation is stored.
    publication_operation = f"publication:{task_id}:{incident_generation}"
    publication_claim = f"publication-claim:{incident_generation}"
    publication_permit = reserve_incident_operation(
        original_incident_id,
        publication_operation,
        "feature_review_reconciliation",
        {"tool_attempts": 1},
        publication_claim,
        POLICY_VERSION,
        root=root,
    )
    assert publication_permit.admitted
    reserved_budget = read_incident_budget(original_incident_id, root=root)
    assert reserved_budget is not None
    assert reserved_budget["operations"][publication_operation]["state"] == "reserved"

    real_store_review_generation = review._store_review_generation
    interrupt_receipt = True

    def fail_before_local_receipt(*args: object, **kwargs: object) -> dict[str, object]:
        nonlocal interrupt_receipt
        if interrupt_receipt:
            interrupt_receipt = False
            raise OSError("post-push publication receipt interruption")
        return real_store_review_generation(*args, **kwargs)

    monkeypatch.setattr(review, "_store_review_generation", fail_before_local_receipt)
    with pytest.raises(OSError, match="post-push publication receipt interruption"):
        try_complete_feature("feat_001", root=root)
    assert interrupt_receipt is False
    interrupted_source_head = _git(
        root, "ls-remote", "origin", "refs/heads/feat/feat_001"
    ).split()[0]
    assert interrupted_source_head == _git(feature_entry.path, "rev-parse", "HEAD")
    forge.current_source_head = interrupted_source_head
    forge.current_target_head = _git(epic_entry.path, "rev-parse", "HEAD")
    authoritative_forge = forge.snapshot(root, forge.created[0])
    assert forge.current_target_head == _git(
        root, "ls-remote", "origin", "refs/heads/epic/epic_001"
    ).split()[0]
    assert authoritative_forge["state"] == "open"
    assert authoritative_forge["source_revision"] == interrupted_source_head
    assert authoritative_forge["target_revision"] == forge.current_target_head
    assert review.review_record_for_feature("feat_001", root=root) is None

    # Unavailable forge evidence cannot turn the remote effect into a receipt
    # or trigger a replacement review.
    # The original incident retains its accountable owner and next capability.
    def unavailable_find(*_args: object, **_kwargs: object) -> MergeRequest | None:
        raise GitError("authoritative forge evidence unavailable")

    monkeypatch.setattr(review, "find_merge_request", unavailable_find)
    with pytest.raises(GitError, match="authoritative forge evidence unavailable"):
        try_complete_feature("feat_001", root=root)
    still_pending = next(
        row["incident"]
        for row in recovery_actions(root=root)
        if row.get("incident", {}).get("work_id") == task_id
        and row.get("incident", {}).get("authoritative_generation")
        == incident_generation
    )
    assert still_pending["outcome"] != "success"
    assert still_pending["accountable_owner"]
    assert still_pending["selected_capability"]
    assert review.review_record_for_feature("feat_001", root=root) is None
    assert len(forge.created) == 1
    monkeypatch.setattr(review, "find_merge_request", forge.find)

    forge.current_source_head = "changed-authoritative-source"
    with pytest.raises(GitError, match="review route conflicts"):
        try_complete_feature("feat_001", root=root)
    assert review.review_record_for_feature("feat_001", root=root) is None
    assert len(forge.created) == 1
    forge.current_source_head = interrupted_source_head

    settled_publication = settle_incident_operation(
        original_incident_id,
        publication_operation,
        {
            "outcome": "success",
            "quality": "known",
            "usage": {"tool_attempts": 1},
            "claim_complete": True,
        },
        root=root,
    )
    assert settled_publication.admitted
    assert reserve_incident_operation(
        original_incident_id,
        publication_operation,
        "feature_review_reconciliation",
        {"tool_attempts": 1},
        publication_claim,
        POLICY_VERSION,
        root=root,
    ).reason == "operation_identity_replayed"
    assert settle_incident_operation(
        original_incident_id,
        publication_operation,
        {"outcome": "success", "quality": "known", "usage": {}},
        root=root,
    ).reason == "operation_already_settled"
    # Competing owner callers reuse the authoritative remote/forge effects and
    # persist one immutable review generation without another publication.
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(
            pool.map(
                lambda _index: try_complete_feature("feat_001", root=root), range(2)
            )
        )
    assert len(forge.created) == 1
    record = review.review_record_for_feature("feat_001", root=root)
    assert record is not None
    assert record["source_head"] == interrupted_source_head
    assert record["target_head"] == forge.current_target_head
    publication_pushes = push_log.read_text(encoding="utf-8").splitlines()
    assert sum(
        line.split()[1] == interrupted_source_head
        and line.split()[2] == "refs/heads/feat/feat_001"
        for line in publication_pushes
    ) == 1
    remote_reconciled_budget = read_incident_budget(original_incident_id, root=root)
    assert remote_reconciled_budget is not None
    _assert_same_incident_budget(adapter_budget, remote_reconciled_budget)
    assert remote_reconciled_budget["charged"]["tool_attempts"] == 2
    assert len(remote_reconciled_budget["operations"]) == 2

    forge.current_state = "merged"
    _git(
        epic_entry.path,
        "merge",
        "--no-ff",
        str(record["source_head"]),
        "-m",
        "integrate repair",
    )
    forge.current_merge_sha = _git(epic_entry.path, "rev-parse", "HEAD")
    forge.current_target_head = forge.current_merge_sha
    forge.required_check_policy = {
        "available": True, "source_head": interrupted_source_head,
        "target_head": forge.current_target_head, "required": ["product"],
    }
    forge.required_check_results = {
        "available": True, "source_head": interrupted_source_head,
        "target_head": forge.current_target_head, "statuses": {"product": "success"},
        "checks": {"product": {"status": "success", "source_head": interrupted_source_head,
                               "generation": 2}},
    }
    _git(epic_entry.path, "push", "origin", "epic/epic_001")

    # A pre-existing premature completion event cannot substitute for closing
    # the accepted target copy; repeated reconciliation is effect-idempotent.
    reconcile_feature_review_completions(root)
    if not split_roots:
        forge.current_target_head = _git(epic_entry.path, "rev-parse", "HEAD")
        forge.required_check_policy["target_head"] = forge.current_target_head
        forge.required_check_results["target_head"] = forge.current_target_head
    pushes_after_acceptance = push_log.read_text(encoding="utf-8").splitlines()
    if not split_roots:
        # The task merge reintroduced the active path beside Epic completion.
        active = epic_entry.path / "docs/features/2_active/feat_001_feature.md"
        completed = epic_entry.path / "docs/features/3_completed" / active.name
        assert not active.exists()
        original = completed.read_bytes().replace(b"status: completed", b"status: active")
        try:
            active.write_bytes(original.replace(b"parent: epic_001", b"parent: epic_002"))
            for _ in range(2):
                assert reconcile_feature_review_completions(root) == []
                held = review.review_record_for_feature("feat_001", root=root)
                assert held["acceptance_wait"] == "resolve_conflicting_feature_documents"
                assert held["accepted_merge_sha"] == forge.current_merge_sha
                assert held["url"] == record["url"]
                assert b"parent: epic_002" in active.read_bytes()
        finally:
            active.unlink()
    reconcile_feature_review_completions(root)
    reconcile_feature_review_completions(root)
    assert push_log.read_text(encoding="utf-8").splitlines() == pushes_after_acceptance
    from cascade.workspace.integration_worktree import (
        retire_terminal_registered_worktrees,
    )

    retire_terminal_registered_worktrees(root)
    retire_terminal_registered_worktrees(root)
    from cascade.task.worktree import remove_task_worktree

    completed_run = get_task_run(task_id)
    if completed_run is not None and completed_run.worktree.is_dir():
        remove_task_worktree(completed_run, root=root)
    assert not completed_task_run.worktree.exists()
    assert get_integration_worktree(root, "task", task_id) is None
    accepted = review.review_record_for_feature("feat_001", root=root)
    assert accepted is not None
    assert not accepted.get("acceptance_wait")
    assert accepted["target_branch"] == record["target_branch"]
    assert accepted["closed"] is True
    assert accepted["accepted_source_head"] == record["source_head"]
    assert accepted["accepted_merge_sha"] == forge.current_merge_sha

    # Review validation, delivery, and retirement are still insufficient while
    # the accepted recovery adapter is not loaded by an independently verified
    # worker.  The original incident must remain the current candidate.
    pending_runtime = reconcile_parent_lifecycle_incident(
        task_id, incident_generation, root=root
    )
    assert pending_runtime["verified"] is False
    assert pending_runtime["reason"] == "pending:loaded_runtime_current"

    reviewed = tmp_path / f"reviewed-{'split' if split_roots else 'colocated'}"
    integrated = tmp_path / f"integrated-{'split' if split_roots else 'colocated'}"
    _git(root, "worktree", "add", "--detach", str(reviewed), str(record["source_head"]))
    _git(root, "worktree", "add", "--detach", str(integrated), str(forge.current_merge_sha))
    assert "reviewed late-repair adapter revision" in (
        reviewed / "cascade" / "feature" / "recovery.py"
    ).read_text(encoding="utf-8")
    key = b"late-repair-runtime-authority-key-32-bytes"
    key_path = tmp_path / f"authority-{'split' if split_roots else 'colocated'}.key"
    receipt = tmp_path / f"deployment-{'split' if split_roots else 'colocated'}.json"
    manifest = tmp_path / f"manifest-{'split' if split_roots else 'colocated'}.json"
    key_path.write_bytes(key)
    _signed_runtime_receipt(
        receipt,
        key=key,
        reviewed=reviewed,
        reviewed_revision=str(record["source_head"]),
        integrated=integrated,
        integrated_revision=str(forge.current_merge_sha),
        review_url=str(accepted["url"]),
    )
    bootstrap = subprocess.run(
        [
            sys.executable,
            "-m",
            "cascade.cli",
            "runtime-bootstrap",
            "--reviewed-source",
            str(reviewed),
            "--integrated-source",
            str(integrated),
            "--deployment-receipt",
            str(receipt),
            "--authority-key",
            str(key_path),
            "--output",
            str(manifest),
        ],
        cwd=reviewed,
        env={**os.environ, "PYTHONPATH": str(reviewed)},
        capture_output=True,
        text=True,
    )
    assert bootstrap.returncode == 0, bootstrap.stderr
    bootstrap_budget = read_incident_budget(original_incident_id, root=root)
    assert bootstrap_budget is not None
    _assert_same_incident_budget(remote_reconciled_budget, bootstrap_budget)
    assert bootstrap_budget["charged"]["tool_attempts"] == 2

    from tests.harness.cascade_up_subprocess import (
        free_port,
        get_supervisor_health,
        poll_until,
        wait_for_http,
        worker_pid_for_launcher,
    )

    port = free_port()
    launcher = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "cascade.cli",
            "up",
            "--root",
            str(root),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--runtime-authority",
            str(manifest),
            "--runtime-authority-key",
            str(key_path),
        ],
        cwd=reviewed,
        env={
            **os.environ,
            "PYTHONPATH": str(reviewed),
            "CASCADE_ENABLE_FAKE_PROVIDER": "1",
        },
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    worker_starts: list[int] = []
    try:
        base = f"http://127.0.0.1:{port}"
        wait_for_http(f"{base}/api/health")

        def runtime_identity() -> dict[str, object]:
            status, health = get_supervisor_health(base)
            if status != 200 or not health:
                return {}
            value = health.get("runtime_identity")
            return value if isinstance(value, dict) else {}

        poll_until(lambda: runtime_identity().get("verified") is True)
        first_pid = worker_pid_for_launcher(launcher.pid)
        assert first_pid is not None
        worker_starts.append(first_pid)
        os.kill(first_pid, signal.SIGKILL)
        poll_until(
            lambda: runtime_identity().get("verified") is True
            and runtime_identity().get("worker_pid") != first_pid,
            timeout=60,
        )
        restarted = runtime_identity()
        worker_starts.append(int(restarted["worker_pid"]))
        assert restarted["reviewed_revision"] == record["source_head"]
        assert restarted["integrated_revision"] == forge.current_merge_sha
        assert restarted["accepted_review_url"] == accepted["url"]
        assert restarted["capability_generation"] == default_capability_registry().fingerprint()
        loaded_recovery = restarted["loaded_modules"]["cascade.feature.recovery"]
        assert set(loaded_recovery) == {"sha256", "callables"}
        assert loaded_recovery["sha256"] == hashlib.sha256(
            (reviewed / "cascade" / "feature" / "recovery.py").read_bytes()
        ).hexdigest()
        assert loaded_recovery["callables"] == ["recover_task"]

        # The full provenance stays in the private launcher status. Reinspect
        # the live worker before trusting that status after its restart.
        private_status = read_supervisor_status(root)
        assert private_status is not None
        private_identity = private_status["runtime_identity"]
        checked = verify_current_loaded_runtime_identity(
            private_identity,
            expected_workspace_root=root,
            expected_capability_generation=default_capability_registry().fingerprint(),
        )
        assert checked["state"] == "current", checked["reason"]
        assert checked["identity"] is not None
        assert checked["identity"]["worker_pid"] == restarted["worker_pid"]
        assert checked["identity"]["process_start_id"] == restarted["process_start_id"]
        private_recovery = checked["identity"]["loaded_modules"]["cascade.feature.recovery"]
        assert Path(private_recovery["origin"]).resolve() == (
            reviewed / "cascade" / "feature" / "recovery.py"
        ).resolve()
        assert private_recovery["sha256"] == loaded_recovery["sha256"]
        assert private_recovery["callables"] == loaded_recovery["callables"]
        restarted_budget = read_incident_budget(original_incident_id, root=root)
        assert restarted_budget is not None
        _assert_same_incident_budget(bootstrap_budget, restarted_budget)
        assert restarted_budget["charged"]["tool_attempts"] == 2

        # The worker recovery lane and two callers may all observe the same
        # candidate.  The lifecycle fence permits exactly one terminal receipt.
        with ThreadPoolExecutor(max_workers=2) as pool:
            calls = list(
                pool.map(
                    lambda _index: reconcile_parent_lifecycle_incident(
                        task_id, incident_generation, root=root
                    ),
                    range(2),
                )
            )
        assert any(call.get("verified") is True for call in calls) or any(
            row.get("incident", {}).get("outcome") == "success"
            for row in recovery_actions(root=root)
        )
    finally:
        launcher.send_signal(signal.SIGTERM)
        launcher.wait(timeout=60)
    assert launcher.returncode == 0, launcher.stderr.read() if launcher.stderr else ""
    assert len(set(worker_starts)) == 2

    final_budget = read_incident_budget(original_incident_id, root=root)
    assert final_budget is not None
    _assert_same_incident_budget(restarted_budget, final_budget)
    assert final_budget["charged"]["tool_attempts"] == 2

    incident_rows = [
        row
        for row in recovery_actions(root=root)
        if row.get("incident", {}).get("work_id") == task_id
        and row.get("incident", {}).get("authoritative_generation")
        == incident_generation
    ]
    assert len(incident_rows) == 1
    final_incident = incident_rows[0]["incident"]
    assert final_incident["outcome"] == "success"
    assert [
        receipt["stage"]
        for receipt in final_incident["stage_receipts"]
        if receipt["stage"] == "resolved"
    ] == ["resolved"]
    assert (
        dispatch_audit_recovery(
            root, task_id, expected_generation=incident_generation
        )
        is False
    )
    assert retry_pending_task_merges(root) == []
    assert len(forge.created) == 1
    assert physical_turns == [task_id]
    pushed = [line.split() for line in push_log.read_text(encoding="utf-8").splitlines()]
    refs = [entry[2] for entry in pushed]
    assert refs.count("refs/heads/feat/feat_001") == 1
    if split_roots:
        # The guarded checkout retains a distinct product target even though
        # the tracking checkout owns lifecycle writes. Count the initial target
        # publication and the accepted merge, not a spurious retry or closeout.
        epic_updates = [entry[:2] for entry in pushed if entry[2] == "refs/heads/epic/epic_001"]
        assert epic_updates == [
            ["0" * 40, record["target_head"]],
            [record["target_head"], forge.current_merge_sha],
        ]
    else:
        assert refs.count("refs/heads/epic/epic_001") == 3
    review_messages = [
        event
        for event in read_events("war_room", 0, root=root)[0]
        if event.type == "Toast"
        and event.payload.get("kind") == "feature_review_opened"
    ]
    assert len(review_messages) == 1
    # Consume the exact remainder of the original finite allowance. A later
    # expensive recovery must be refused against the same incident and retain
    # both its operation history and stable escalation identity.
    remaining_attempts = int(final_budget["remaining"]["tool_attempts"])
    assert remaining_attempts > 0
    exhaustion_operation = f"exhaust:{task_id}:{incident_generation}"
    exhaustion_claim = f"exhaustion-claim:{incident_generation}"
    assert reserve_incident_operation(
        original_incident_id,
        exhaustion_operation,
        "feature_review_reconciliation",
        {"tool_attempts": remaining_attempts},
        exhaustion_claim,
        POLICY_VERSION,
        root=root,
    ).admitted
    exhausted_settlement = settle_incident_operation(
        original_incident_id,
        exhaustion_operation,
        {
            "outcome": "success",
            "quality": "known",
            "usage": {"tool_attempts": remaining_attempts},
            "claim_complete": True,
        },
        root=root,
    )
    assert exhausted_settlement.state == "exhausted"
    exhausted_budget = read_incident_budget(original_incident_id, root=root)
    assert exhausted_budget is not None
    _assert_same_incident_budget(final_budget, exhausted_budget)
    assert exhausted_budget["status"] == "exhausted"
    assert exhausted_budget["charged"]["tool_attempts"] == 6
    assert len(exhausted_budget["operations"]) == 3
    assert exhausted_budget["wait_reason"] == "bounded_extension_required"
    escalation_id = exhausted_budget["escalation_id"]
    assert isinstance(escalation_id, str) and escalation_id
    refused_expensive_recovery = reserve_incident_operation(
        original_incident_id,
        f"refused:{task_id}:{incident_generation}",
        "feature_review_reconciliation",
        {"tool_attempts": 1},
        f"refused-claim:{incident_generation}",
        POLICY_VERSION,
        root=root,
    )
    assert refused_expensive_recovery.state == "exhausted"
    assert refused_expensive_recovery.reason == "bounded_extension_required"
    refused_budget = read_incident_budget(original_incident_id, root=root)
    assert refused_budget is not None
    assert refused_budget["incident_id"] == original_incident_id
    assert refused_budget["original_action_id"] == original_incident_id
    assert refused_budget["escalation_id"] == escalation_id
    assert refused_budget["operations"] == exhausted_budget["operations"]


@pytest.mark.parametrize(
    ("historical_state", "expected_route", "expected_url", "created"),
    [
        ("open", "refresh", "https://forge.example/pulls/original", 0),
        ("merged", "follow_up", "https://forge.example/pulls/repair", 1),
    ],
)
def test_completed_feature_repair_publishes_current_heads_and_integrates_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    historical_state: str,
    expected_route: str,
    expected_url: str,
    created: int,
) -> None:
    """A late repair keeps old acceptance separate from current delivery."""

    root, feature_entry, task_id = _completed_feature(tmp_path)
    epic_entry = get_integration_worktree(root, "epic", "epic_001")
    assert epic_entry is not None
    move_doc("feat_001", "completed", root=feature_entry.path)

    historical = MergeRequest(
        url="https://forge.example/pulls/original",
        number="1",
        forge="github",
        source_branch="feat/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )
    historical_projection = {
        "url": historical.url,
        "number": historical.number,
        "forge": historical.forge,
        "source_branch": historical.source_branch,
        "target_branch": historical.target_branch,
        "source_head": "historical-source",
        "target_head": "historical-target",
        "draft": False,
        "closed": historical_state == "merged",
        "accepted_merge_sha": (
            "historical-merge" if historical_state == "merged" else None
        ),
        "accepted_source_head": (
            "historical-source" if historical_state == "merged" else None
        ),
        "accepted_target_head": (
            "historical-target" if historical_state == "merged" else None
        ),
        "reconciliation_status": (
            "accepted" if historical_state == "merged" else "pending"
        ),
        "seen_comments": [],
        "toast_notified": True,
    }
    review._store_review_generation(
        root,
        "feat_001",
        historical_projection,
        generation=0,
        action_id=None,
    )

    admitted = admit_feature_repair(
        "feat_001",
        f"late-delivery:{task_id}",
        task_id=task_id,
        approval_reference="approved-feature-plan",
        scope_reference="late-review-reconciliation",
        root=root,
    )
    assert admitted["phase"] == "parent_enabled"
    assert admitted["generation"] == 1
    historical_row = review.feature_review_generation("feat_001", 0, root=root)
    assert historical_row is not None

    forge = DeterministicForge(historical, historical_state)
    monkeypatch.setattr(review, "review_enabled", lambda _root: True)
    monkeypatch.setattr(review, "merge_request_snapshot", forge.snapshot)
    monkeypatch.setattr(review, "find_merge_request", forge.find)
    monkeypatch.setattr(review, "create_merge_request", forge.create)
    monkeypatch.setattr(review, "push_branch", lambda *_args, **_kwargs: None)

    published = review.ensure_feature_review("feat_001", root=root)
    published_record = review.review_record_for_feature("feat_001", root=root)
    assert published_record is not None
    forge.current_source_head = str(published_record["source_head"])
    replay = review.ensure_feature_review("feat_001", root=root)
    assert published is not None and replay is not None
    assert published.url == replay.url == expected_url
    assert len(forge.created) == created

    current = review.review_record_for_feature("feat_001", root=root)
    assert current is not None
    assert current["current_generation"] == 1
    assert current["action_id"] == admitted["action_id"]
    assert current["route"] == expected_route
    assert current["source_head"] == _git(feature_entry.path, "rev-parse", "HEAD")
    assert current["target_head"] == _git(epic_entry.path, "rev-parse", "HEAD")
    assert current["source_head"] != historical_row["source_head"]
    assert review.feature_review_generation("feat_001", 0, root=root) == historical_row
    if historical_state == "merged":
        assert historical_row["accepted_merge_sha"] == "historical-merge"
        assert current["previous_review_url"] == historical.url

    # Forge acceptance and Git integration are deliberately separate facts.
    # Land the exact current source on the real Epic line, then prove replay
    # cannot create another publication or authority event.
    _git(epic_entry.path, "merge", "--no-ff", "feat/feat_001", "-m", "integrate repair")
    assert (
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", current["source_head"], "HEAD"],
            cwd=epic_entry.path,
            check=False,
        ).returncode
        == 0
    )
    assert review.ensure_feature_review("feat_001", root=root).url == expected_url
    authority = [
        event
        for event in read_events("feat_001", 0, root=root)[0]
        if event.type == "FeatureRepairAuthorized"
    ]
    opened = [
        event
        for event in read_events("war_room", 0, root=root)[0]
        if event.type == "Toast"
        and event.payload.get("kind") == "feature_review_opened"
    ]
    assert len(authority) == 1
    assert len(opened) == 1


def _interrupt_after_prepare(
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[Path, dict[str, object]], None]:
    import cascade.feature.repair as repair

    real_write = repair._write_payload
    calls = 0

    def interrupt(repo: Path, payload: dict[str, object]) -> None:
        nonlocal calls
        calls += 1
        real_write(repo, payload)
        if calls == 1:
            raise OSError("prepared repair interruption")

    monkeypatch.setattr(repair, "_write_payload", interrupt)
    return real_write


@pytest.mark.parametrize(
    "refusal",
    [
        "source_moved",
        "target_moved",
        "dirty_checkout",
        "approval_changed",
        "blocking_comment",
        "dependency_refusal",
        "live_owner",
    ],
)
def test_prepared_repair_refusals_are_typed_and_preserve_durable_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    refusal: str,
) -> None:
    """Mutable gates are reread; a refusal cannot rewrite the repair receipt."""

    root, feature_entry, task_id = _completed_feature(tmp_path)
    epic_entry = get_integration_worktree(root, "epic", "epic_001")
    assert epic_entry is not None
    move_doc("feat_001", "completed", root=feature_entry.path)
    ledger_write = _interrupt_after_prepare(monkeypatch)
    with pytest.raises(OSError, match="prepared repair interruption"):
        admit_feature_repair(
            "feat_001",
            f"late-delivery:{task_id}",
            task_id=task_id,
            approval_reference="approved-feature-plan",
            root=root,
        )

    import cascade.feature.repair as repair

    # Restore the ledger writer after the deliberately interrupted checkpoint.
    monkeypatch.setattr(repair, "_write_payload", ledger_write)

    if refusal == "source_moved":
        feature = read_doc("feat_001", root=feature_entry.path)
        feature.body += "\nLate unreviewed source edit.\n"
        write_doc(feature, root=feature_entry.path)
    elif refusal == "target_moved":
        (epic_entry.path / "target-moved.txt").write_text("moved\n", encoding="utf-8")
        _git(epic_entry.path, "add", "target-moved.txt")
        _git(epic_entry.path, "commit", "-m", "move target")
    elif refusal == "dirty_checkout":
        feature = read_doc("feat_001", root=feature_entry.path)
        feature.meta.path.write_text(
            feature.meta.path.read_text(encoding="utf-8") + "\ndirty\n",
            encoding="utf-8",
        )
    elif refusal == "approval_changed":
        feature = read_doc("feat_001", root=feature_entry.path)
        feature.meta.approved_at = datetime(2030, 1, 1, tzinfo=timezone.utc)
        write_doc(feature, root=feature_entry.path)
    elif refusal == "blocking_comment":
        comment(
            "feat_001",
            "Scope",
            "Do not admit this repair yet.",
            author="human",
            blocking=True,
            root=root,
        )
    elif refusal == "dependency_refusal":
        add_doc(
            root,
            id="feat_999",
            title="Unfinished dependency",
            tier="feature",
            parent="epic_001",
        )
        feature = read_doc("feat_001", root=feature_entry.path)
        feature.meta.depends_on = ["feat_999"]
        write_doc(feature, root=feature_entry.path)
    elif refusal == "live_owner":
        mark_running(task_id, root=root)
    else:  # pragma: no cover - exhaustive parameter guard
        raise AssertionError(refusal)

    before_action = next(
        row
        for row in recovery_actions(root=root)
        if row.get("kind") == "feature_repair"
    )
    with pytest.raises((FeatureRepairError, GitError)):
        admit_feature_repair(
            "feat_001",
            f"late-delivery:{task_id}",
            task_id=task_id,
            approval_reference="approved-feature-plan",
            root=root,
        )
    after_action = next(
        row
        for row in recovery_actions(root=root)
        if row.get("kind") == "feature_repair"
    )
    for key in (
        "action_id",
        "generation",
        "prior_document_digest",
        "intended_document_digest",
        "source_head",
        "target_head",
    ):
        assert after_action[key] == before_action[key]
    assert after_action["phase"] == "prepared"
    assert after_action.get("authority_event_id") is None
    assert after_action.get("introduction_commit") is None
    inspected = inspect_feature_repair(
        "feat_001", f"late-delivery:{task_id}", root=root
    )
    assert inspected["phase"] == "prepared"
    assert not [
        row
        for row in recovery_actions(root=root)
        if row.get("kind") == "feature_repair"
        and row.get("phase") != "prepared"
    ]
    assert not [
        event
        for event in read_events("feat_001", 0, root=root)[0]
        if event.type == "FeatureRepairAuthorized"
    ]


def test_completed_stacked_recovery_reserves_mandatory_repair_once(tmp_path, monkeypatch):
    """A completed real Task survives exact open-review refresh and parent recovery."""
    import importlib

    from cascade import review_health, tracking
    from cascade.epic.recovery import recover_feature
    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication
    from cascade.feature.repair import feature_repair_actions
    from cascade.stacked_dispatch import FeatureDispatchSelection, persist_feature_dispatch_selection
    from cascade.workspace.integration_worktree import (
        IntegrationWorktree, integration_worktree_path, load_registry, save_registry,
    )
    from tests.test_tracking_find import _github_evidence_runner

    root, source, completed_task = _completed_feature(tmp_path, role_skills=True)
    epic = get_integration_worktree(root, "epic", "epic_001")
    assert epic is not None
    exclude = root / ".git/info/exclude"
    with exclude.open("a") as stream:
        stream.write("\n.cascade/\ndocs/_queue/\ndocs/_comments/\ndocs/_war_room/\n")
    move_doc("feat_001", "completed", root=source.path)
    adopt_feature_publication(source.path, "feat_001", prepare_feature_publication("feat_001", root=root))
    approval = read_doc("feat_001", root=source.path).meta.approved_at
    original_receipt = read_doc(completed_task, root=source.path).meta.path.read_bytes()
    original_merges = [
        event.payload for event in read_events("feat_001", 0, root=root)[0]
        if event.type == "TaskMerged"
    ]
    execution_receipt = execution_view(completed_task, root=root)
    assert approval and original_merges
    assert execution_receipt["health"] == "succeeded"

    predecessor = "feat_002"
    target_ref = f"feat/{predecessor}"
    add_doc(epic.path, id=predecessor, title="Predecessor", tier="feature",
            parent="epic_001", status="completed")
    base = _git(epic.path, "rev-parse", "HEAD")
    target = integration_worktree_path("feature", predecessor, trunk=root)
    target.parent.mkdir(parents=True, exist_ok=True)
    _git(root, "worktree", "add", "-b", target_ref, str(target), base)
    save_registry(root, [*load_registry(root), IntegrationWorktree(
        "feature", predecessor, target_ref, target, base,
    )])
    persist_feature_dispatch_selection(
        FeatureDispatchSelection("feat_001", target_ref, predecessor), root=root,
    )

    remote = tmp_path / "original-review.git"
    _git(tmp_path, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    original_source = _git(source.path, "rev-parse", "HEAD")
    original_target = _git(target, "rev-parse", "HEAD")
    record = {
        "url": "https://github.com/example/project/pull/366", "number": "366",
        "forge": "github", "source_branch": source.branch, "target_branch": target_ref,
        "source_head": original_source, "target_head": original_target,
        "state": "open", "closed": False,
    }
    review._store_review_generation(root, "feat_001", record, generation=0, action_id=None)
    (root / "cascade.toml").write_text(
        '[automation]\nenabled = true\nmandatory_review_checks = ["Recovery contract"]\n'
        '[validation]\nreview_command = ["python3", "-m", "pytest", "test_product.py", "-q"]\n'
    )
    _git(source.path, "commit", "--allow-empty", "-m", "published owner checkpoint")
    _git(target, "commit", "--allow-empty", "-m", "published predecessor checkpoint")
    _git(root, "push", "origin", source.branch, target_ref)
    source_head = _git(source.path, "rev-parse", "HEAD")
    target_head = _git(target, "rev-parse", "HEAD")
    assert source_head != original_source and target_head != original_target
    assert not _git(source.path, "status", "--porcelain")
    assert not _git(target, "status", "--porcelain")

    observed = {"head": original_source, "conclusion": "success", "run": 41,
                "approval": "APPROVED"}
    def snapshot(repo, mr):
        # The scripted forge reads actual published refs; only check transport
        # is synthetic. An old successful run cannot certify either new pin.
        published_source = _git(repo, "ls-remote", "origin", f"refs/heads/{mr.source_branch}").split()[0]
        published_target = _git(repo, "ls-remote", "origin", f"refs/heads/{mr.target_branch}").split()[0]
        return tracking.merge_request_snapshot(repo, mr, runner=_github_evidence_runner(
            mr, policy={"contexts": []}, source_sha=published_source,
            target_sha=published_target, review_decision=observed["approval"], checks=[{
                "id": observed["run"], "name": "Recovery contract",
                "head_sha": observed["head"],
                "status": "in_progress" if observed["conclusion"] == "pending" else "completed",
                "conclusion": None if observed["conclusion"] == "pending" else observed["conclusion"],
            }],
        ))
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    # Interrupt delivery after the durable queue append. Admission, registry,
    # ownership, receipt checks and subsequent child reservation remain real.
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_graph_queue_event", lambda *_a, **_kw: False)

    stale = review_health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert stale["outcome"] == "waiting", stale
    assert not feature_repair_actions("feat_001", root=root)
    observed.update(head=source_head, run=42, conclusion="pending", approval="REVIEW_REQUIRED")
    pending = review_health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert pending["outcome"] == "waiting", pending
    assert not feature_repair_actions("feat_001", root=root)
    observed.update(conclusion="success")
    approval_wait = review_health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert approval_wait["wait_type"] == "approval_only_wait", approval_wait
    assert not feature_repair_actions("feat_001", root=root)
    observed.update(approval="APPROVED")
    healthy = review_health.reconcile_open_review_health(root, owner_id="feat_001")[0]
    assert healthy["outcome"] == "healthy", healthy
    refreshed = review.review_record_for_feature("feat_001", root=root)
    assert refreshed["source_head"] == source_head and refreshed["target_head"] == target_head
    assert refreshed["original_open_source_head"] == original_source
    assert not feature_repair_actions("feat_001", root=root)
    assert read_doc("feat_001", root=source.path).meta.children == [completed_task]

    mr = MergeRequest(record["url"], record["number"], "github", source.branch, target_ref, False)
    concurrent_snapshot = snapshot(root, mr)
    with ThreadPoolExecutor(max_workers=2) as pool:
        updates = list(pool.map(lambda _: review.record_feature_review_evidence(
            "feat_001", concurrent_snapshot, root=root, expected_review=refreshed,
        ), range(2)))
    assert sorted(updates) == [False, True]
    current = review.review_record_for_feature("feat_001", root=root)
    assert current["review_evidence_revision"] == refreshed["review_evidence_revision"] + 1
    assert current["original_open_source_head"] == original_source
    assert current["original_open_target_head"] == original_target

    # Local target may advance again without changing the published pair.
    _git(target, "commit", "--allow-empty", "-m", "unpublished predecessor coordination")
    observed.update(conclusion="failure", run=43)
    routed = recover_feature("feat_001", epic_id="epic_001", root=root)
    assert routed["outcome"] == "routed", routed
    action, = feature_repair_actions("feat_001", root=root)
    assert action["target_ref"] == target_ref
    assert action["target_head"] == target_head
    assert action["local_target_head"] == _git(target, "rev-parse", "HEAD")
    assert action["classification"]["lane"] == "substantial_task"
    assert action["classification"]["reason"] == "independent_acceptance_required"
    assert action["classification"]["acceptance_obligations"]["intended_target_ref"] == epic.branch
    assert action["request_evidence"]["check_request"]["mandatory_runs"]["Recovery contract"]["generation"] == 43
    budget = read_incident_budget(action["incident_budget_id"], root=root)

    importlib.reload(review_health)
    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    with ThreadPoolExecutor(max_workers=2) as pool:
        replayed = list(pool.map(
            lambda _: review_health.reconcile_open_review_health(root, owner_id="feat_001")[0],
            range(2),
        ))
    assert all(result["action_id"] == action["action_id"] for result in replayed)
    assert read_incident_budget(action["incident_budget_id"], root=root) == budget

    def reserve(_):
        return mint_task(
            "Repair Recovery contract", body_stub="Restore the exact failed product check.",
            feature_id="feat_001", repair_request_id=action["request_id"], root=root,
        )
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(reserve, range(2))
    assert first == second and first != completed_task
    saved_generation = review.feature_review_generation("feat_001", 0, root=root)

    # A new interpreter has no in-memory registry, action or reservation cache.
    # Retry the same production mint request using only the persisted checkout.
    restarted = subprocess.run(
        [sys.executable, "-c", '''
import json, sys
from pathlib import Path
from cascade import review
from cascade.feature.mint import mint_task
from cascade.feature.repair import feature_repair_actions
root = Path(sys.argv[1])
child = mint_task(
    "Repair Recovery contract", body_stub="Restore the exact failed product check.",
    feature_id="feat_001", repair_request_id=sys.argv[2], root=root,
)
action, = feature_repair_actions("feat_001", root=root)
print(json.dumps({"child": child, "action": action,
                  "review": review.review_record_for_feature("feat_001", root=root),
                  "original": review.feature_review_generation("feat_001", 0, root=root)}))
''', str(root), action["request_id"]],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, check=True, timeout=30,
    )
    persisted = json.loads(restarted.stdout)
    assert persisted["child"] == first
    assert persisted["original"] == saved_generation
    assert review.feature_review_generation("feat_001", 0, root=root) == saved_generation
    for field in ("url", "number", "forge", "source_branch", "target_branch", "current_generation"):
        assert persisted["review"][field] == current[field]
    for field in ("url", "number"):
        assert persisted["original"][field] == record[field]
    assert persisted["review"]["original_open_source_head"] == original_source
    assert persisted["review"]["original_open_target_head"] == original_target
    retained, = feature_repair_actions("feat_001", root=root)
    assert persisted["action"] == retained
    for field in ("action_id", "request_id", "request_digest", "generation", "approval_reference",
                  "approved_at", "source_head", "target_head", "incident_budget_id"):
        assert retained[field] == action[field]
    assert retained["reserved_task_id"] == first
    feature = read_doc("feat_001", root=source.path)
    assert feature.meta.approved_at == approval
    assert set(feature.meta.children) == {completed_task, first}
    assert read_doc(completed_task, root=source.path).meta.path.read_bytes() == original_receipt
    assert execution_view(completed_task, root=root) == execution_receipt
    events = read_events("feat_001", 0, root=root)[0]
    assert [event.payload for event in events if event.type == "TaskMerged"] == original_merges
    assert len([event for event in events if event.type == "FeatureRepairAuthorized"]) == 1
    assert _git(root, "ls-remote", "origin", f"refs/heads/{source.branch}").split()[0] == source_head
    assert _git(root, "ls-remote", "origin", f"refs/heads/{target_ref}").split()[0] == target_head


@pytest.mark.parametrize("outcome", ["docs", "related", "unrelated", "blocked", "interrupted"])
def test_bounded_feature_repair_uses_one_retained_owner_session(tmp_path, monkeypatch, outcome):
    from cascade.agent.mcp_stdio import _handle_message
    from cascade.agent.mcp_wrappers import ToolEffectCollector
    from cascade.recovery_progress.publisher import publish_committed_transition
    from cascade.war_room.recovery_progress import read_recovery_progress

    def progress_stage():
        action = current_feature_repair_record("feat_001", root=root)
        publish_committed_transition(root, action["transition_receipts"][-1], action)
        return read_recovery_progress(root, "feat_001")["primary"]
    from types import SimpleNamespace
    from cascade import review_health, tracking
    from tests.test_tracking_find import _github_evidence_runner
    from cascade.agent import adapter
    from cascade.agent.providers import ProviderStatus
    from cascade.feature.graph import clear_feature_graph_sessions
    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication
    from cascade.feature.repair import reconcile_feature_repair_delivery
    from cascade.workspace.kickoff import wait_for_background_kickoffs

    root, source, original_task = _completed_feature(tmp_path, role_skills=True)
    exclude = root / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + ".cascade/\ndocs/_comments/\ndocs/_queue/\ndocs/_war_room/\n")
    target = get_integration_worktree(root, "epic", "epic_001")
    move_doc("feat_001", "completed", root=source.path)
    adopt_feature_publication(source.path, "feat_001", prepare_feature_publication("feat_001", root=root))
    source_head = _git(source.path, "rev-parse", "HEAD")
    (target.path / "product.py").write_text("VALUE = 3\n")
    _git(target.path, "add", "product.py")
    dependent = add_doc(target.path, id="feat_002", title="Follow up", tier="feature",
                        parent="epic_001", depends_on=["feat_001"])
    _git(target.path, "commit", "-m", "Independent Epic product change")
    target_head = _git(target.path, "rev-parse", "HEAD")
    remote = tmp_path / "remote.git"
    _git(root, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", source.branch, target.branch)
    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    record = {"url": "https://github.com/example/project/pull/9", "forge": "github", "number": "9",
              "source_branch": source.branch, "target_branch": target.branch,
              "source_head": source_head, "target_head": target_head, "state": "open", "closed": False}
    review._store_review_generation(root, "feat_001", record, generation=0, action_id=None)
    monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", lambda: _inventory("offered"))
    monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: SimpleNamespace(token="scripted"))
    turns = []

    async def transport(turn, **_kwargs):
        turns.append(turn.role)
        assert turn.provider == "codex" and turn.model_id == "offered"
        assert turn.cwd == source.path.resolve()
        config_path = Path(turn.tools["cascade"]["env"]["CASCADE_MCP_CONFIG"])
        config = json.loads(config_path.read_text())
        assert config["scope_id"] == "feat_001" and config["role"] == "feature_lead"
        assert "publish_review_resolution" in config["tool_names"]
        assert "dispatch_task" not in config["tool_names"]
        assert turn.permission_mode == "default"
        assert turn.repair_action_id
        assert "product.py" in turn.prompt
        assert target_head in turn.prompt
        conflict = subprocess.run(["git", "merge", "--no-ff", target_head], cwd=turn.cwd, capture_output=True)
        assert conflict.returncode != 0
        assert _git(turn.cwd, "diff", "--name-only", "--diff-filter=U") == "product.py"
        def report(stage, **kwargs):
            assert "report_repair_progress" in config["tool_names"]
            response = _handle_message(
                {"id": 1, "method": "tools/call", "params": {
                    "name": "report_repair_progress", "arguments": {"stage": stage, **kwargs}}},
                "feature", config["scope_id"], root, config["tool_names"], ToolEffectCollector(),
                role=config["role"], repair_action_id=config["repair_action_id"],
            )
            assert "result" in response and not response["result"].get("isError"), response

        if outcome in {"blocked", "interrupted"}:
            if outcome == "blocked":
                report("blocked", reason="The Feature Lead needs access to a missing build dependency.")
            return RoleResult(text="Cannot complete the merge", status="finished")
        (turn.cwd / "product.py").write_text("VALUE = 1\n")
        _git(turn.cwd, "add", "product.py")
        if outcome == "docs":
            (turn.cwd / "architecture").mkdir(exist_ok=True)
            (turn.cwd / "architecture/workspace.contract.json").write_text("{}\n")
            (turn.cwd / "DESIGN.md").write_text("Combined behavior\n")
            _git(turn.cwd, "add", "DESIGN.md", "architecture/workspace.contract.json")
        if outcome == "related":
            report("resolving", additional_paths=["consumer.py"], reason="Update the caller for the merged API")
            (turn.cwd / "consumer.py").write_text("from product import VALUE\n")
            _git(turn.cwd, "add", "consumer.py")
        report("validating")
        if outcome == "unrelated":
            (turn.cwd / "unrelated.py").write_text("UNRELATED = True\n")
            _git(turn.cwd, "add", "unrelated.py")
        _git(turn.cwd, "commit", "-m", "Resolve scoped conflict")
        return RoleResult(text="Resolved the owned source conflict", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    clear_feature_graph_sessions()
    # Start at the monitor. Only Git knows which files conflict.
    def snapshot(repo, mr):
        published = _git(remote, "rev-parse", source.branch)
        runner = _github_evidence_runner(
            mr, policy={"contexts": []}, checks=[], source_sha=published, target_sha=target_head,
        )

        def github(args, cwd):
            result = runner(args, cwd)
            if published == source_head and args[:3] == ["gh", "pr", "view"]:
                payload = json.loads(result.stdout)
                payload.update(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
                result.stdout = json.dumps(payload)
            return result

        return tracking.merge_request_snapshot(repo, mr, runner=github)

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    result = review_health.reconcile_open_review_health(root, owner_id="feat_001")
    assert result[0]["outcome"] == "routed", result
    assert wait_for_background_kickoffs(60)
    assert turns == ["feature_lead"]
    assert current_feature_repair_record("feat_001", root=root)["classification"]["authorized_paths"] == ["product.py"]
    delivered = reconcile_feature_repair_delivery("feat_001", root=root)
    if outcome in {"unrelated", "blocked", "interrupted"}:
        assert not delivered.get("owner_delivery_receipt")
        assert delivered["repair_blocker"]["detail"]
        progress = progress_stage()
        assert progress["state"] == "waiting_blocked", progress
        assert progress["owner"] == "feat_001"
        review.poll_feature_reviews(root)
        assert _git(remote, "rev-parse", source.branch) == source_head
        return
    assert delivered["owner_delivery_receipt"]["material"]["source_head"] == _git(source.path, "rev-parse", "HEAD")
    assert delivered["phase"] == "review_pending"
    from cascade.war_room.room_settings import write_stacked_pr_enabled
    from cascade.dependency_evaluation import evaluate_dependencies

    write_stacked_pr_enabled("epic_001", True, root=root)
    assert not evaluate_dependencies(dependent.meta, root=root).satisfied
    assert read_doc("feat_001", root=source.path).meta.children == [original_task]
    assert not delivered.get("reserved_task_id")
    if outcome == "docs":
        import fcntl
        from cascade import review_validation
        from cascade.boss.rollup import try_complete_feature

        validate = review_validation.validate_exact_merge_candidate

        def validate_while_available(*args, **kwargs):
            # A second process can still claim unrelated work during validation.
            with (root / ".cascade/task-lifecycle.lock").open("a") as handle:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return validate(*args, **kwargs)

        monkeypatch.setattr(review_validation, "validate_exact_merge_candidate", validate_while_available)
        assert not try_complete_feature("feat_001", root=root)
        assert review.review_record_for_feature("feat_001", root=root)["url"] == record["url"]
    else:
        published = review.ensure_feature_review("feat_001", root=root)
        assert published.url == record["url"]
    assert progress_stage()["state"] == "verification_pending"
    assert evaluate_dependencies(dependent.meta, root=root).satisfied
    write_stacked_pr_enabled("epic_001", False, root=root)
    assert not evaluate_dependencies(dependent.meta, root=root).satisfied
    assert _git(remote, "rev-parse", source.branch) == _git(source.path, "rev-parse", "HEAD")
    assert _git(remote, "rev-parse", target.branch) == target_head


def test_retargeted_conflict_reaches_completed_lead_once_across_restart(tmp_path, monkeypatch):
    """Use the real GitHub adapter, retained queue, graph checkpoint and role prompt."""
    from dataclasses import replace
    from types import SimpleNamespace

    from cascade import review_health, tracking
    from cascade.agent import adapter
    from cascade.agent.providers import ProviderStatus
    from cascade.feature.graph import clear_feature_graph_sessions
    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication
    from cascade.stacked_dispatch import reconcile_stacked_native_retargeting
    from cascade.workspace.kickoff import deliver_queue_kickoffs, kickoff_graph_queue_event, wait_for_background_kickoffs
    from tests.test_stacked_retarget_integration import _seed_dispatch_stack, _seed_review
    from tests.test_tracking_find import _github_evidence_runner

    root, source, original_task = _completed_feature(tmp_path, role_skills=True)
    epic = get_integration_worktree(root, "epic", "epic_001")
    move_doc("feat_001", "completed", root=source.path)
    adopt_feature_publication(source.path, "feat_001", prepare_feature_publication("feat_001", root=root))
    target_head = _git(epic.path, "rev-parse", "HEAD")
    (epic.path / "local.txt").write_text("Private Epic work")
    _git(epic.path, "add", "local.txt")
    _git(epic.path, "commit", "-m", "Advance Epic locally")
    # The SWE used for completed Tasks is no longer offered. Neither the
    # original selection nor any child should have to change to review a PR.
    feature = read_doc("feat_001", root=source.path)
    feature.meta.models["swe"] = "retired-swe"
    write_doc(feature, root=source.path)
    source_head = _git(source.path, "rev-parse", "HEAD")
    _seed_review(root, "feat_002", closed=True)
    _seed_dispatch_stack(root, "feat_001", "feat_002")
    url = "https://github.com/example/project/pull/9"
    review._update_record(root, "feat_001", {
        "url": url, "number": "9", "source_head": source_head, "target_head": "d" * 40,
    })
    reported = {"base": "c" * 40, "source": source_head, "merge": "CONFLICTING"}

    def snapshot(repo, mr):
        runner = _github_evidence_runner(
            replace(mr, target_branch=epic.branch), policy={"contexts": []}, checks=[],
            source_sha=reported["source"], target_sha=target_head,
        )

        def transport(args, cwd):
            result = runner(args, cwd)
            data = json.loads(result.stdout)
            if args[:3] == ["gh", "pr", "view"]:
                data.update(
                    mergeable=reported["merge"],
                    mergeStateStatus="DIRTY" if reported["merge"] == "CONFLICTING" else "CLEAN",
                )
            elif args[-1].endswith("/pulls/9"):
                data["base"]["sha"] = reported["base"]
            return subprocess.CompletedProcess(args, 0, json.dumps(data), "")

        return tracking.merge_request_snapshot(repo, mr, runner=transport)

    monkeypatch.setattr(review_health, "detect_forge", lambda _: "github")
    monkeypatch.setattr(review_health, "merge_request_snapshot", snapshot)
    monkeypatch.setattr(review, "merge_request_snapshot", snapshot)
    monkeypatch.setattr("cascade.agent.execution_preflight.refresh_provider_inventory", lambda: _inventory("offered"))
    monkeypatch.setattr(adapter, "probe_provider", lambda provider: ProviderStatus(provider, True, True, "env"))
    monkeypatch.setattr(adapter, "resolve_credential", lambda _: SimpleNamespace(token="scripted"))
    turns = []

    async def provider(turn, **kwargs):
        turns.append(turn)
        return RoleResult(text="Checked both published heads.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", provider)

    def poll():
        return review_health.reconcile_open_review_health(root, owner_id="feat_001")[0]

    reported["source"] = "e" * 40
    assert poll()["outcome"] == "waiting"
    assert reconcile_stacked_native_retargeting(root)["blocked"] == ["feat_001"]
    reported.update(source=source_head, merge="MERGEABLE")
    assert poll()["outcome"] == "waiting"
    reported["merge"] = "CONFLICTING"
    assert poll()["event"] == "FeatureReviewConflict"
    assert reconcile_stacked_native_retargeting(root)["reconciled"] == ["feat_001"]
    assert poll()["outcome"] == "waiting"
    record = review.review_record_for_feature("feat_001", root=root)
    assert record["target_branch"] == epic.branch and record["target_head"] == "d" * 40
    assert record["review_health"]["reason"] == "merge_conflict"
    assert record["observed_target_sha"] == target_head
    clear_feature_graph_sessions()
    deliver_queue_kickoffs(root)
    assert wait_for_background_kickoffs(60)
    assert [turn.role for turn in turns] == ["feature_lead"]
    assert turns[0].cwd == source.path.resolve()
    assert all(text in turns[0].prompt for text in (url, source_head, target_head, reported["base"], "Reproduce the merge"))
    clear_feature_graph_sessions()
    reported["base"] = target_head
    assert poll()["outcome"] == "waiting"
    assert not kickoff_graph_queue_event("feat_001", root=root)
    events = [e for e in read_events("feat_001", 0, root=root)[0] if e.type == "FeatureReviewConflict"]
    assert len(events) == 1
    assert not current_feature_repair_record("feat_001", root=root)
    assert read_doc("feat_001", root=source.path).meta.children == [original_task]
    assert (epic.path / "local.txt").read_text() == "Private Epic work"
    assert read_doc("feat_001", root=source.path).meta.models["swe"] == "retired-swe"
    # A new published target is a new problem, even on the same PR.
    target_head = _git(epic.path, "rev-parse", "HEAD")
    assert poll()["event"] == "FeatureReviewConflict"
    assert poll()["outcome"] == "waiting"
    notices = [e for e in read_events("feat_001", 0, root=root)[0] if e.type == "FeatureReviewConflict"]
    assert [e.payload["target_revision"] for e in notices] == [reported["base"], target_head]
