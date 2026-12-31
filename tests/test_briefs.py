from __future__ import annotations

import subprocess
import json
from pathlib import Path

import pytest

from cascade.agent.discovery.inventory import clear_provider_inventory_cache, get_provider_inventory
from cascade.agent.discovery.types import DiscoveredModel, ProviderDiscoverySnapshot
from cascade.board.parse import parse_text, render_doc
from cascade.briefs import build_brief_doc, create_brief, validate_brief
from tests.agent.test_provider_inventory import _fake_discover, _unavailable
from cascade.approvals import epic_plan_approved
from tests.support import approve_epic_plan_when_ready
from cascade.tracking import (
    MergeRequest,
    _unsafe_tracked_changes,
    create_merge_request,
    detect_forge,
    fast_forward_trunk,
)
from cascade.watchdog.config import read_automation_config
from cascade.watchdog.events import read_events
from cascade.review import poll_feature_reviews
from cascade.task_rollup import retry_pending_task_merges
from cascade.automation import _stale_parent_failures
from tests.support import add_doc, make_repo


def _request() -> dict[str, object]:
    return {
        "title": "Search experience",
        "intent": "Help operators find active work.",
        "success_criteria": "Search returns matching epics and features.",
        "constraints": "No hosted index.",
        "model_preferences": {
            "epic_manager": {"size": "large", "reasoning": "high"},
            "epic_architect": {"size": "large", "reasoning": "high"},
            "feature_lead": {"size": "medium"},
            "feature_architect": {"size": "large", "reasoning": "xhigh"},
            "swe": {"size": "medium", "reasoning": "medium"},
        },
        "flex_preference": True,
    }


@pytest.fixture(autouse=True)
def _brief_inventory(compatible_provider_cli, monkeypatch) -> None:
    clear_provider_inventory_cache()
    models = (
        DiscoveredModel(id="gpt-manager", display_name="Manager", supports_flex_mode=True),
        DiscoveredModel(id="gpt-architect", display_name="Architect", supports_flex_mode=True),
        DiscoveredModel(
            id="gpt-feature-lead", display_name="Feature lead", supports_flex_mode=True
        ),
        DiscoveredModel(
            id="gpt-feature-architect",
            display_name="Feature architect",
            supports_flex_mode=True,
        ),
        DiscoveredModel(id="gpt-swe", display_name="SWE", supports_flex_mode=True),
    )
    mapping = {
        "cursor": _unavailable("cursor", failure="not_installed"),
        "claude": _unavailable("claude", failure="not_authenticated"),
        "codex": ProviderDiscoverySnapshot(
            provider_id="codex",
            available=True,
            models=models,
            supports_flex_mode=True,
        ),
    }

    def _get_inventory(**kwargs: object) -> object:
        return get_provider_inventory(
            discover=_fake_discover(mapping),
            ttl_seconds=60.0,
            now=10.0,
            force_refresh=bool(kwargs.get("force_refresh")),
        )

    monkeypatch.setattr("cascade.briefs.get_provider_inventory", _get_inventory)
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", _get_inventory)
    yield
    clear_provider_inventory_cache()


def test_brief_doc_carries_neutral_preferences_and_template_sections(tmp_path: Path) -> None:
    request = validate_brief(_request(), root=tmp_path)
    path = tmp_path / "docs/epics/1_backlog/epic_004_search_experience.md"
    doc = build_brief_doc(request, "epic_004", path)

    assert doc.meta.provider is None
    assert doc.meta.models is None
    assert doc.meta.model_preferences is not None
    assert doc.meta.model_preferences["swe"].size == "medium"
    assert doc.meta.flex_preference is True
    assert "## Intent" in doc.body
    rendered = render_doc(doc)
    assert "flex_preference: true" in rendered
    assert parse_text(rendered, path).meta.flex_preference is True
    assert "## Feature breakdown" in doc.body


def test_neutral_brief_requires_flex_preference(tmp_path: Path) -> None:
    request = validate_brief(_request(), root=tmp_path)
    path = tmp_path / "docs/epics/1_backlog/epic_004_search_experience.md"
    assert build_brief_doc(request, "epic_004", path).meta.flex_preference is True
    raw = _request()
    del raw["flex_preference"]
    with pytest.raises(ValueError, match="flex_preference must be a boolean"):
        validate_brief(raw, root=tmp_path)


def test_brief_flex_preference_can_be_disabled_and_requires_boolean(tmp_path: Path) -> None:
    raw = _request()
    raw["flex_preference"] = False
    assert validate_brief(raw, root=tmp_path).flex_preference is False

    raw["flex_preference"] = "true"
    with pytest.raises(ValueError, match="flex_preference must be a boolean"):
        validate_brief(raw, root=tmp_path)


def test_unsupported_provider_cannot_enable_flex() -> None:
    from cascade.agent.discovery.inventory import ProviderInventoryItem
    from cascade.briefs import normalize_flex_mode

    provider = ProviderInventoryItem(
        provider_id="cursor",
        display_name="Cursor",
        models=(),
    )
    assert normalize_flex_mode(True, provider) is False
    assert normalize_flex_mode(None, provider) is False


def test_validate_brief_requires_all_preference_roles(tmp_path: Path) -> None:
    raw = _request()
    raw["model_preferences"] = dict(raw["model_preferences"])
    del raw["model_preferences"]["epic_architect"]
    with pytest.raises(ValueError, match="missing roles: epic_architect"):
        validate_brief(raw, root=tmp_path)


def test_create_brief_uses_remote_trunk_and_commits_only_markdown(
    tmp_path: Path, monkeypatch
) -> None:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    root = make_repo(tmp_path)
    (root / "README.md").write_text("remote trunk\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    subprocess.run(["git", "push", "-u", "origin", "main"], cwd=root, check=True, capture_output=True)
    remote_sha = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()

    (root / "local-only.txt").write_text("must not enter the brief PR\n", encoding="utf-8")
    subprocess.run(["git", "add", "local-only.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local ahead"], cwd=root, check=True, capture_output=True)

    observed: dict[str, object] = {}

    def inspect_push(worktree: Path, branch: str) -> None:
        observed["branch"] = branch
        observed["parent"] = subprocess.run(
            ["git", "rev-parse", "HEAD^"], cwd=worktree, check=True, capture_output=True, text=True
        ).stdout.strip()
        observed["files"] = subprocess.run(
            ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
            cwd=worktree,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()

    monkeypatch.setattr("cascade.briefs.forge_ready", lambda _repo: True)
    monkeypatch.setattr("cascade.briefs.push_branch", inspect_push)
    monkeypatch.setattr(
        "cascade.briefs.create_merge_request",
        lambda _root, **kwargs: MergeRequest(
            url="https://example.test/pull/1",
            number="1",
            forge="github",
            source_branch=str(kwargs["source_branch"]),
            target_branch=str(kwargs["target_branch"]),
            draft=False,
        ),
    )

    epic_id, _mr = create_brief(root, _request())

    assert observed == {
        "branch": f"cascade/brief/{epic_id}",
        "parent": remote_sha,
        "files": [f"docs/epics/1_backlog/{epic_id}_search_experience.md"],
    }


def test_github_merge_request_command_returns_link(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("cascade.tracking.remote_url", lambda root, remote="origin": "git@github.com:o/r.git")
    captured: list[str] = []

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        captured.extend(args)
        return subprocess.CompletedProcess(args, 0, "https://github.com/o/r/pull/42\n", "")

    mr = create_merge_request(
        tmp_path,
        title="Brief",
        body="body",
        source_branch="cascade/brief/epic_004",
        target_branch="main",
        runner=runner,
    )

    assert mr.url.endswith("/pull/42")
    assert mr.number == "42"
    assert captured[:3] == ["gh", "pr", "create"]


def test_detects_gitlab_remote(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("cascade.tracking.remote_url", lambda root, remote="origin": "https://gitlab.example/acme/repo.git")
    assert detect_forge(tmp_path) == "gitlab"


def test_epic_plan_approval_requires_feature_plan_and_persists(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    from cascade.approvals import approve_epic_plan

    with pytest.raises(ValueError, match="no feature plans"):
        approve_epic_plan("epic_001", root=root)
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")
    from cascade.board.store import read_doc, write_doc

    feature = read_doc("feat_001", root=root)
    feature.meta.provider = "codex"
    feature.meta.models = {
        "feature_lead": "gpt-feature-lead",
        "feature_architect": "gpt-feature-architect",
        "swe": "gpt-swe",
    }
    write_doc(feature, root=root)

    result = approve_epic_plan_when_ready("epic_001", root=root)

    assert result["features"] == ["feat_001"]
    assert epic_plan_approved("epic_001", root=root) is True
    from cascade.board.store import read_doc

    assert read_doc("feat_001", root=root).meta.approved_at is not None
    assert read_doc("epic_001", root=root).meta.plan_approved_at is not None


def test_existing_workspace_must_opt_into_automation(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    assert read_automation_config(root).enabled is False
    (root / "cascade.toml").write_text(
        "[automation]\nenabled = true\npoll_seconds = 9\nremote = \"upstream\"\n",
        encoding="utf-8",
    )
    config = read_automation_config(root)
    assert config.enabled is True
    assert config.poll_seconds == 9
    assert config.remote == "upstream"


def test_feature_review_comment_is_queued_for_feature_team(tmp_path: Path, monkeypatch) -> None:
    root = make_repo(tmp_path, git=False)
    monkeypatch.setattr("cascade.review.locate_trunk", lambda value: Path(value))
    state_path = root / ".cascade" / "reviews.json"
    state_path.parent.mkdir(parents=True)
    state_path.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.com/o/r/pull/7",
                    "number": "7",
                    "forge": "github",
                    "source_branch": "feat/feat_001",
                    "target_branch": "epic/epic_001",
                    "draft": True,
                    "seen_comments": [],
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "cascade.review.merge_request_snapshot",
        lambda root, mr: {
            "state": "open",
            "comments": [{"id": 81, "body": "Handle the empty state", "author": {"login": "reviewer"}}],
        },
    )

    poll_feature_reviews(root)

    events, _ = read_events("feat_001", 0, root=root)
    assert [event.type for event in events] == ["MergeRequestComment"]
    assert events[0].payload["comment_id"] == "81"
    assert "fixer tasks" in events[0].payload["instruction"]


def test_pull_guard_allows_runtime_sidecars_but_refuses_product_edits() -> None:
    assert _unsafe_tracked_changes(" M docs/_queue/war_room.jsonl\n") == []
    assert _unsafe_tracked_changes(" M docs/_comments/feat_001.jsonl\n") == []
    assert _unsafe_tracked_changes(" M cascade/task/graph.py\n") == ["cascade/task/graph.py"]


def test_pull_already_current_returns_proven_remote_sha(
    tmp_path: Path, monkeypatch
) -> None:
    from cascade.workspace.branch_synchronization import OperatorTrunkSyncResult

    monkeypatch.setattr(
        "cascade.workspace.branch_synchronization.synchronize_operator_trunk",
        lambda **kwargs: OperatorTrunkSyncResult(
            True, "main", "abc", "abc", "current", board_fingerprint="proof"
        ),
    )
    assert fast_forward_trunk(tmp_path, "main") == "abc"


def test_pull_refuses_dirty_fast_forward_with_reconciliation_prerequisite(
    tmp_path: Path, monkeypatch
) -> None:
    from cascade.workspace.branch_synchronization import OperatorTrunkSyncResult

    monkeypatch.setattr(
        "cascade.workspace.branch_synchronization.synchronize_operator_trunk",
        lambda **kwargs: OperatorTrunkSyncResult(
            False, "main", "old", "new", "refused",
            reason="dirty_checkout",
            prerequisite="commit, stash, or otherwise reconcile operator changes and retry",
            detail="operator checkout contains local changes",
        ),
    )
    from cascade.board.errors import GitError

    with pytest.raises(GitError, match="reconcile operator changes"):
        fast_forward_trunk(tmp_path, "main")


def test_pull_reports_missing_remote_trunk_clearly(tmp_path: Path, monkeypatch) -> None:
    from cascade.workspace.branch_synchronization import OperatorTrunkSyncResult

    monkeypatch.setattr(
        "cascade.workspace.branch_synchronization.synchronize_operator_trunk",
        lambda **kwargs: OperatorTrunkSyncResult(
            False, "main", "abc", None, "refused",
            reason="board_proof_unavailable",
            prerequisite="restore remote access and canonical board evidence, then retry",
            detail="origin has no branch 'main'",
        ),
    )
    from cascade.board.errors import GitError

    with pytest.raises(GitError, match="origin has no branch 'main'"):
        fast_forward_trunk(tmp_path, "main")


def test_pending_task_merge_retries_without_an_operator_click(tmp_path: Path, monkeypatch) -> None:
    from cascade.board.store import read_doc
    from cascade.task import invoke_tool
    from cascade.task.worktree import clear_task_runs
    from cascade.task.wiring import clear_task_wiring_state
    from tests.task.test_delivery_blocker_validation import _accept_delivery, _delivery

    clear_task_runs()
    clear_task_wiring_state()
    try:
        root, feature, _ = _delivery(tmp_path)
        from unittest.mock import Mock
        from cascade.boss import rollup

        merged = Mock(wraps=rollup.on_task_merged)
        monkeypatch.setattr(rollup, "on_task_merged", merged)
        result = invoke_tool(
            "task_001", "swe_run_tests",
            {"cmd": ["python3", "-m", "pytest", "-q", "test_delivery.py"]},
            root=root, feature_id="feat_001",
        )
        assert result["exit_code"] == 0 and result["final_validation"]
        _accept_delivery(root)
        assert retry_pending_task_merges(root) == ["task_001"]
        assert read_doc("task_001", root=feature.path).meta.status == "completed"
        assert retry_pending_task_merges(root) == []
        merged.assert_called_once_with("task_001", root=root)
    finally:
        clear_task_runs()
        clear_task_wiring_state()


def test_only_latest_stale_parent_failure_is_automatically_recoverable(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
        status="active",
    )
    add_doc(
        root,
        id="task_001",
        title="Stale child",
        tier="task",
        parent="feat_001",
        status="blocked",
    )
    from cascade.watchdog.events import append_event
    from cascade.watchdog.types import Event
    from datetime import datetime, timezone
    from cascade.workspace.integration_worktree import merged_board

    append_event(
        "feat_001",
        Event(
            type="TaskFailed",
            ts=datetime.now(timezone.utc),
            payload={"task_id": "task_001", "reason": "stale_parent_rev"},
            dest="feat_001",
        ),
        root=root,
    )
    board = merged_board(root)
    assert _stale_parent_failures(["task_001"], board=board, root=root) == ["task_001"]

    append_event(
        "feat_001",
        Event(
            type="TaskActivated",
            ts=datetime.now(timezone.utc),
            payload={"task_id": "task_001", "feature_id": "feat_001"},
            dest="feat_001",
        ),
        root=root,
    )
    assert _stale_parent_failures(["task_001"], board=board, root=root) == []
