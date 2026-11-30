"""resolve_amendment (task_028)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import cascade.epic.amendments  # noqa: F401 — registers tool
from cascade.amendments import extract_section_body, read_amendment
from cascade.epic.amendments import ResolveAmendmentError, resolve_amendment
from cascade.feature.amendments import ack_amendment, propose_epic_amendment
from cascade.watchdog import read_events
from tests.support import EPIC_BODY, add_doc, make_repo
from cascade.board.store import pin_parent, read_doc, write_doc


@pytest.fixture
def board(tmp_path: Path) -> dict[str, object]:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    epic = read_doc("epic_001", root=root)
    epic.body = EPIC_BODY
    write_doc(epic, root=root)
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    pin_parent("feat_001", "epic_001", root=root)
    return {"root": root}


def _propose(root: Path) -> str:
    return propose_epic_amendment(
        "epic_001",
        "Cross-module constraints",
        "Feature-owned write paths only.",
        "Need tighter isolation.",
        feature_id="feat_001",
        root=root,
    )


def test_accept_commits_epic_and_unblocks_feature(board: dict[str, object]) -> None:
    root = board["root"]
    amd_id = _propose(root)
    epic = read_doc("epic_001", root=root)
    rel = epic.meta.path.relative_to(root).as_posix()

    sha = resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)
    assert sha is not None
    assert len(sha) == 40

    epic_after = read_doc("epic_001", root=root)
    section = extract_section_body(epic_after.body, "Cross-module constraints")
    assert section.strip() == "Feature-owned write paths only."
    assert f"`{amd_id}`" in epic_after.body
    assert "**accepted**" in epic_after.body
    assert "feat_001" in epic_after.body

    log_sha = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", rel],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert log_sha == sha

    record = read_amendment(amd_id, root=root)
    assert record.state == "accepted"

    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "active"
    assert feature.meta.parent_rev == sha

    events, _ = read_events("feat_001", 0, root=root)
    approved = [e for e in events if e.type == "AmendmentApproved"]
    assert len(approved) == 1
    assert approved[0].payload == {
        "feature_id": "feat_001",
        "epic_id": "epic_001",
        "epic_rev": sha,
    }


def test_reject_leaves_epic_unchanged_and_logs_feature_decision(board: dict[str, object]) -> None:
    root = board["root"]
    amd_id = _propose(root)
    epic_before = read_doc("epic_001", root=root).body

    result = resolve_amendment(
        amd_id,
        "reject",
        note="Constraints already sufficient.",
        epic_id="epic_001",
        root=root,
    )
    assert result is None

    epic_after = read_doc("epic_001", root=root)
    assert epic_after.body == epic_before

    record = read_amendment(amd_id, root=root)
    assert record.state == "rejected"

    feature = read_doc("feat_001", root=root)
    assert feature.meta.status == "active"

    events, _ = read_events("feat_001", 0, root=root)
    rejected = [e for e in events if e.type == "AmendmentRejected"]
    assert len(rejected) == 1
    assert rejected[0].payload["reason"] == "Constraints already sufficient."

    assert "NOT auto-unblocked for dispatch" in feature.body
    assert "revise or replace" in feature.body


def test_revise_then_ack_then_accept(board: dict[str, object]) -> None:
    root = board["root"]
    amd_id = _propose(root)

    assert (
        resolve_amendment(
            amd_id,
            "revise",
            revised_text="Counter-proposed constraints.",
            epic_id="epic_001",
            root=root,
        )
        is None
    )
    record = read_amendment(amd_id, root=root)
    assert record.state == "revise_pending"
    assert read_doc("feat_001", root=root).meta.status == "blocked"

    with pytest.raises(ResolveAmendmentError, match="awaits feature ack"):
        resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)

    ack_amendment(amd_id, feature_id="feat_001", root=root)
    record = read_amendment(amd_id, root=root)
    assert record.state == "pending"
    assert record.proposed_text == "Counter-proposed constraints."
    assert read_doc("feat_001", root=root).meta.status == "blocked"

    sha = resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)
    assert sha is not None
    epic = read_doc("epic_001", root=root)
    section = extract_section_body(epic.body, "Cross-module constraints")
    assert section.strip() == "Counter-proposed constraints."


def test_resolve_fails_closed_on_wrong_epic_and_terminal_state(
    board: dict[str, object],
) -> None:
    root = board["root"]
    add_doc(root, id="epic_002", title="Other epic", tier="epic", status="active")
    amd_id = _propose(root)
    resolve_amendment(amd_id, "reject", epic_id="epic_001", root=root)

    with pytest.raises(ResolveAmendmentError, match="belongs to epic_001"):
        resolve_amendment(amd_id, "accept", epic_id="epic_002", root=root)

    with pytest.raises(ResolveAmendmentError, match="already rejected"):
        resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)


def test_accept_retry_finishes_unblock_when_already_accepted(
    board: dict[str, object],
) -> None:
    root = board["root"]
    amd_id = _propose(root)
    sha = resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)
    assert sha is not None

    feature = read_doc("feat_001", root=root)
    feature.meta.status = "blocked"
    write_doc(feature, root=root)

    sha_retry = resolve_amendment(amd_id, "accept", epic_id="epic_001", root=root)
    assert sha_retry == sha
    assert read_doc("feat_001", root=root).meta.status == "active"
    assert read_doc("feat_001", root=root).meta.parent_rev == sha


def test_reject_retry_finishes_unblock_when_already_rejected(
    board: dict[str, object],
) -> None:
    root = board["root"]
    amd_id = _propose(root)
    resolve_amendment(amd_id, "reject", epic_id="epic_001", root=root)

    feature = read_doc("feat_001", root=root)
    feature.meta.status = "blocked"
    write_doc(feature, root=root)

    assert resolve_amendment(amd_id, "reject", epic_id="epic_001", root=root) is None
    assert read_doc("feat_001", root=root).meta.status == "active"


def test_revise_requires_revised_text(board: dict[str, object]) -> None:
    root = board["root"]
    amd_id = _propose(root)
    with pytest.raises(ResolveAmendmentError, match="revised_text"):
        resolve_amendment(amd_id, "revise", epic_id="epic_001", root=root)


def test_mcp_amendment_resolution_updates_dispatched_feature(board) -> None:
    from cascade.agent.mcp_wrappers import ToolEffectCollector, dispatch_planning_tool, mcp_tool_catalog
    from cascade.amendments import read_amendment

    from cascade.workspace.integration_worktree import create_integration_worktree

    root = board["root"]
    create_integration_worktree("epic", "epic_001", branch="epic/epic_001", base_ref="HEAD", trunk=root)
    entry = create_integration_worktree("feature", "feat_001", branch="feat/feat_001",
                                        base_ref="epic/epic_001", trunk=root)
    feature_root = entry.path

    def call(tier, tool, scope, args):
        schema = mcp_tool_catalog(tier, [tool])[0]["inputSchema"]
        assert set(schema["required"]) <= set(args) <= set(schema["properties"])
        return dispatch_planning_tool(tier, tool, args, scope_id=scope,
                                      repo_root=root, collector=ToolEffectCollector())

    amd = call("feature", "propose_epic_amendment", "feat_001", {
        "target_file": "epic_001", "section": "Cross-module constraints",
        "proposed_text": "Audit then verify.", "rationale": "Separate the verification stages.",
    })
    assert read_doc("feat_001", root=feature_root).meta.status == "blocked"
    args = {"amd_id": amd, "decision": "accept"}
    commit = call("epic", "resolve_amendment", "epic_001", args)
    assert call("epic", "resolve_amendment", "epic_001", args) == commit
    feature = read_doc("feat_001", root=feature_root)
    assert feature.meta.status == "active" and feature.meta.parent_rev == commit
    assert read_amendment(amd, root=root).state == "accepted"


def test_queued_task_waits_for_amendment_without_spending_retry_budget(board, monkeypatch):
    from cascade.boss.merge import MergeResult
    from cascade.task.action_recovery import load_action
    from cascade.task_rollup import queue_task_merge, retry_pending_task_merges

    root = board["root"]
    add_doc(root, id="task_001", title="Audit", tier="task", status="active", parent="feat_001")
    amd = _propose(root)
    attempts = []

    def merge(task_id, **kwargs):
        attempts.append(task_id)
        return MergeResult(ok=False, reason="busy")

    monkeypatch.setattr("cascade.boss.merge.merge_task_branch", merge)
    queue_task_merge("task_001", root=root)
    for _ in range(2):
        retry_pending_task_merges(root)
    assert not attempts
    assert load_action("task_001:queued_merge", root=root)["attempt_count"] == 0
    resolve_amendment(amd, "accept", epic_id="epic_001", root=root)
    retry_pending_task_merges(root)
    assert attempts == ["task_001"]
