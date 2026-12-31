"""Real local Git, ordinary Epic review, runtime writers and terminal fences.

Only the forge response is scripted. The reviewer works in a separate clone;
Cascade must never push the product branch or resolve an operator conflict.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from cascade import automation
from cascade.board.store import read_doc, read_doc_in_worktree, write_doc
from cascade.boss.epic_complete import confirm_epic_complete_result, try_complete_epic_result
from cascade.boss.rollup import _emit_feature_completed
from cascade.review import (
    EpicCloseBlocker, EpicReviewSnapshot, epic_review_snapshot, persist_epic_review_snapshot,
)
from cascade.tracking import MergeRequest
from cascade.epic.activation import activate_epic_on_worktree
from cascade.watchdog.events import read_events
from cascade.workspace import (
    ArchitectureBaseline, ArchitectureProposalError, ArchitectureReviewStore, ArchitectureReviewUnit,
    PinnedArchitectureArtifact, PinnedDocumentRef, ProjectContext, ReconciliationReceiptStore,
    validate_reconciliation_closeout,
    create_architecture_artifact_ref, record_reconciliation_receipt, resolve_design_ownership,
)
from cascade.lifecycle_review_gate import require_lifecycle_review_gate
from tests.workspace.test_reconciliation_receipts import _receipt
from cascade.workspace.integration_worktree import create_integration_worktree, get_integration_worktree
from tests.support import add_doc, commit_board
from tests.test_epic_review_state import _green_post_merge_ci
from tests.war_room.test_team_delivery_ui import server_for
from tests.war_room.test_open_reviews_api import _get_json
from tests.workspace.test_closeout_workspace import _git, _remote_operator


EPIC = "epic_001"


def _bytes(root, *args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=root)


def _checkout(root):
    paths = _bytes(root, "ls-files", "-z") + _bytes(
        root, "ls-files", "--others", "--exclude-standard", "-z"
    )
    return {
        "head": _git(root, "rev-parse", "HEAD"),
        "branch": _git(root, "branch", "--show-current"),
        "commits": _bytes(root, "rev-list", "HEAD"),
        "index": (root / ".git/index").read_bytes(),
        "entries": _bytes(root, "ls-files", "-s", "-z"),
        "status": _bytes(root, "status", "--porcelain", "-z"),
        "files": {p: (root / p).read_bytes() for p in
                  set(paths.decode().strip("\0").split("\0")) if (root / p).is_file()},
    }


def _remote_refs(root):
    return _git(root, "ls-remote", "--heads", "origin")


def _terminal_events(root):
    return [e for e in read_events("war_room", 0, root=root)[0]
            if e.type == "EpicCompleted"]


@pytest.mark.parametrize(
    "mixed,receipt_required,retirement,concurrent",
    [
        (False, False, False, False),
        (True, False, False, False),
        ("forge-lag", False, False, False),
        (False, True, False, False),
        (False, False, True, False),
        (False, False, False, True),
        (False, False, False, "material"),
    ],
    ids=["corrected-writers", "historical-mixed", "forge-lag", "current-reconciliation-writer", "retired-feature", "concurrent-epics", "material"],
)
def test_operator_checkout_through_accepted_review(
    tmp_path, monkeypatch, mixed, receipt_required, retirement, concurrent,
):
    root = _remote_operator(tmp_path)
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    legacy_path = root / "architecture/review-units.json"
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    (root / "DESIGN.md").write_text("# Existing design\n")
    # A real historical store, committed before runtime relocation.
    ArchitectureReviewStore(project, path=legacy_path).bind_gate_policy(EPIC, 0)
    add_doc(root, id=EPIC, title="Delivery", tier="epic")
    if concurrent:
        add_doc(root, id="epic_002", title="Peer", tier="epic")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "configure workspace")
    _git(root, "push", "origin", "main")
    base = _git(root, "rev-parse", "HEAD")
    legacy_bytes = legacy_path.read_bytes()

    review = MergeRequest("https://github.com/example/project/pull/1", "1", "github",
                          "epic/epic_001", "main", False)
    created = []
    live = {"state": "open", "merge_sha": None}
    monkeypatch.setattr("cascade.review.review_enabled", lambda _: True)
    monkeypatch.setattr("cascade.review.detect_forge", lambda *a, **kw: "github")
    monkeypatch.setattr("cascade.tracking.detect_forge", lambda *a, **kw: "github")
    monkeypatch.setattr("cascade.review.find_merge_request", lambda *a, **kw: created[0] if created else None)

    def create(*args, **kwargs):
        created.append(review)
        return review

    monkeypatch.setattr("cascade.review.create_merge_request", create)
    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *a, **kw: live)

    entry = create_integration_worktree("epic", EPIC, branch=review.source_branch,
                                        base_ref=base, trunk=root)
    activate_epic_on_worktree(EPIC, trunk=root, epic_wt=entry)
    if concurrent:
        peer = create_integration_worktree(
            "epic", "epic_002", branch="epic/epic_002", base_ref=base, trunk=root,
        )
        activate_epic_on_worktree("epic_002", trunk=root, epic_wt=peer)
        add_doc(peer.path, id="feat_002", tier="feature", title="Independent", parent="epic_002")
        commit_board(peer.path)
        child = create_integration_worktree(
            "feature", "feat_002", branch="feat/feat_002", base_ref=peer.branch, trunk=root,
        )
        child_head = _git(child.path, "rev-parse", "HEAD")
        (child.path / "draft").write_bytes(b"independent work")
    add_doc(entry.path, id="feat_001", tier="feature", title="Feature",
            status="completed", parent=EPIC)
    if concurrent == "material":
        (entry.path / "api.py").write_text("def version(): return 2\n")
        _git(entry.path, "add", "api.py")
    commit_board(entry.path)
    _git(root, "branch", "feat/feat_001", _git(entry.path, "rev-parse", "HEAD"))
    _emit_feature_completed("feat_001", EPIC, root)
    assert any(e.type == "FeatureCompleted" for e in read_events(EPIC, 0, root=root)[0])
    # Live board updates from the operator-facing API are owned by the Epic.
    doc = read_doc(EPIC, root=root)
    doc.meta.children = ["feat_001"]
    write_doc(doc, root=root)
    assert read_doc_in_worktree(EPIC, entry.path).meta.children == ["feat_001"]
    assert _git(root, "rev-parse", "HEAD") == base
    assert not _git(root, "status", "--porcelain")

    if retirement:
        from cascade.board.supersession import admit_child_supersession
        from cascade.epic.dependency_approvals import AuthenticatedHuman
        from cascade.watchdog.dispatch import dispatch_feature
        from tests.test_cancellation_feedback import choose

        child = add_doc(entry.path, id="feat_002", tier="feature", title="Superseded", parent=EPIC)
        child.meta.approved_at = datetime.now(timezone.utc)
        write_doc(child, root=entry.path)
        parent = read_doc_in_worktree(EPIC, entry.path)
        options = dict(
            parent_id=EPIC, parent_tier="epic", root=root,
            authenticated_human=AuthenticatedHuman("operator"),
        )

        def interrupt_feedback(*args, **kwargs):
            raise OSError("interrupted after durable cleanup")

        with monkeypatch.context() as interrupted:
            interrupted.setattr("cascade.cancellation_feedback.record_parent_cancellation_feedback", interrupt_feedback)
            admission = admit_child_supersession(child.meta.id, parent.sha, "Reduced delivery scope", **options)
        assert admission["prerequisite"] == "interrupted after durable cleanup"
        assert dispatch_feature(child.meta.id, "boss", root=root).reason == "child_supersession_admitted"
        held = confirm_epic_complete_result(EPIC, "human", root=root)
        assert held.reason == "child_features_incomplete" and held.blocker_ids == (child.meta.id,)
        replay = admit_child_supersession(child.meta.id, parent.sha, "Reduced delivery scope", **options)
        assert replay["cleanup"] == "complete" and replay["request_id"] == admission["request_id"]
        unresolved_source = _git(entry.path, "rev-parse", "HEAD")
        disposition = choose(root, EPIC, child.meta.id, "continue_reduced_scope")
        assert not created

    if mixed:
        # Restart from the old local preflight refusal with operator work intact.
        early = root / "early-edit.txt"
        early.write_bytes(b"operator bytes\n")
        before = _checkout(root)
        persist_epic_review_snapshot(EPIC, EpicReviewSnapshot(
            stage="blocked", source_branch=entry.branch, target_branch="main",
            blocker=EpicCloseBlocker("trunk_preflight_checkout_recovery_wait", "Local edits", True),
            sync_receipt={"ok": False, "inspection": {"reason": "dirty_checkout"}},
        ), root=root)

    with monkeypatch.context() as publishing:
        publishing.setattr("cascade.workspace.branch_synchronization.inspect_operator_trunk",
                           lambda **kw: pytest.fail("publication must not inspect the operator checkout"))
        pending = try_complete_epic_result(EPIC, root=root) if mixed else confirm_epic_complete_result(
            EPIC, "human", root=root,
        )
    assert not pending.ok and pending.reason == "pending_epic_review", pending
    if mixed:
        assert _checkout(root) == before
        assert _git(root, "ls-remote", "origin", "refs/heads/main").split()[0] == base
        state = epic_review_snapshot(EPIC, root=root)
        assert state.review_url == review.url and not state.blocker and not state.sync_receipt
        early.rename(tmp_path / early.name)
    assert created == [review]
    assert {line.split()[1] for line in _remote_refs(root).splitlines()} == {
        "refs/heads/main", "refs/heads/epic/epic_001",
    }
    assert not _terminal_events(root)
    source = _git(entry.path, "rev-parse", "HEAD")
    # Exercise the corrected architecture writer while the review is pending.
    runtime = ArchitectureReviewStore(project)
    runtime.bind_gate_policy("feat_001", 0)
    # Review the actual staged plan and pinned, unchanged design through the
    # existing architecture authority. Nothing accepts the Epic merge early.
    design = PinnedArchitectureArtifact(
        create_architecture_artifact_ref(project, ".", owning_work=EPIC),
        hashlib.sha256((root / "DESIGN.md").read_bytes()).hexdigest(),
    )
    plan_path = read_doc_in_worktree(EPIC, entry.path).meta.path.relative_to(entry.path)
    unit = ArchitectureReviewUnit(
        owner_work_id=EPIC, authorized_owner="epic-team",
        target_repository_key=project.target_repository_key,
        code_directory=Path("."), design_owner_directory=Path("."),
        code_repository_key=project.target.repository_key, integration_lineage="product:main",
        documentation_repository_key=project.target_repository_key,
        documentation_repository_role="target", documentation_destination_path=Path("."),
        proposed_ancestor_context=None, accepted_baseline=ArchitectureBaseline.empty(),
        baseline_pointer_id=None, baseline_generation=None, rollout_version=1, status="staged",
        plan=PinnedDocumentRef(project.target.repository_key, "target", plan_path, source,
                               hashlib.sha256((entry.path / plan_path).read_bytes()).hexdigest()),
        design=design, proposed_model=None, requirement_citations=(), decision_citations=(),
        view_citations=(), affected_work_ids=(EPIC,), architecture_impact="no_diagram_change",
        impact_reason="The delivered lifecycle documents do not change this design.",
    )
    runtime.save(unit)
    runtime.record_review(unit.review_unit_id, reviewer="architecture-owner",
                          decision="reviewed", reviewed_at=datetime.now(timezone.utc).isoformat())
    runtime.approve_review_unit(unit.review_unit_id)
    if receipt_required:
        runtime.enable_gate_rollout(1)
        runtime.rebind_gate_policy(EPIC, 1)
        with pytest.raises(ArchitectureProposalError, match="missing_reconciliation"):
            require_lifecycle_review_gate(EPIC, "closeout", root=root)
        receipt = _receipt(project, EPIC, "epic", "product:main", source, design,
                           pointer=None, generation=None)
        record_reconciliation_receipt(project, receipt)
        assert require_lifecycle_review_gate(EPIC, "closeout", root=root).rollout_version == 1
        reopened = ProjectContext.colocated(root)
        receipts = ReconciliationReceiptStore(reopened)
        assert receipts.path == root / ".cascade/reconciliation-receipts.json"
        assert receipts.for_work(EPIC) == (receipt,)
        assert validate_reconciliation_closeout(
            reopened, EPIC, "epic", implementation_revision=source,
        ) == receipt
        assert not (root / "architecture/reconciliation-receipts.json").exists()
        assert require_lifecycle_review_gate(EPIC, "closeout", root=root).rollout_version == 1
    else:
        # Exercise legitimate policy-zero work alongside the current-policy
        # case above; this does not establish current-policy closure.
        assert require_lifecycle_review_gate(EPIC, "closeout", root=root).rollout_version == 0
    restarted = ArchitectureReviewStore(ProjectContext.colocated(root))
    assert restarted.gate_policy_version("feat_001") == 0
    assert restarted.get(unit.review_unit_id).status == "approved"
    assert restarted.get_review(unit.review_unit_id).decision == "reviewed"
    assert restarted.path == root / ".cascade/architecture-review-units.json"
    proof = json.loads(restarted.path.read_bytes())["legacy_baseline"]
    assert proof["revision"] == base
    assert proof["sha256"] == hashlib.sha256(legacy_bytes).hexdigest()
    assert legacy_path.read_bytes() == legacy_bytes
    assert _git(root, "rev-parse", "HEAD") == base
    assert not _git(root, "status", "--porcelain")

    if mixed:
        # Warm the real monitor while the review is idle. Only the target
        # branch will change, long before the next scheduled forge refresh.
        now = 0
        observations = []
        live.update(url=review.url, source_branch=review.source_branch, target_branch="main",
                    source_revision=source, target_revision=base,
                    review_health={"state": "approval_only_wait", "reason": "approval_pending"})

        def observe(*args, **kwargs):
            observations.append(live["state"])
            return live.copy()

        monkeypatch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: now))
        monkeypatch.setattr("cascade.review_health.detect_forge", lambda *a, **kw: "github")
        monkeypatch.setattr("cascade.review_health.merge_request_snapshot", observe)
        monkeypatch.setattr("cascade.review.merge_request_snapshot", observe)
        automation.poll_reviews(root)
        now += 15
        automation.poll_reviews(root)
        warmed = len(observations)
        now += 15
        automation.poll_reviews(root)
        assert warmed and len(observations) == warmed
        assert not _terminal_events(root)

    reviewer = tmp_path / "reviewer"
    _git(tmp_path, "clone", "-b", "main", _git(root, "remote", "get-url", "origin"), str(reviewer))
    _git(reviewer, "config", "user.name", "Reviewer")
    _git(reviewer, "config", "user.email", "reviewer@example.com")
    _git(reviewer, "merge", "--no-ff", "--no-edit", "origin/epic/epic_001")
    merged = _git(reviewer, "rev-parse", "HEAD")
    _git(reviewer, "push", "origin", "main")
    if mixed == "forge-lag":
        # Git has the new target but the forge still reports the PR open.
        now += 15
        automation.poll_reviews(root)
        assert len(observations) > warmed and observations[-1] == "open"
        assert not _terminal_events(root)
        warmed = len(observations)
    live.update(state="merged", target_revision=merged,
                review_health={"state": "terminal", "reason": "merged"},
                url=review.url, source_branch=review.source_branch,
                target_branch=review.target_branch, source_revision=source, merge_sha=merged,
                accepted_merge_identity=dict(available=True, merge_sha=merged, review_url=review.url,
                    source_branch=review.source_branch, target_branch=review.target_branch,
                    source_revision=source, observed_target_head=merged),
                post_merge_ci={**_green_post_merge_ci(merged, merged), "state": "pending"})
    refs = _remote_refs(root)
    # The PR is merged. The separate push job must not gate delivery.
    assert not _terminal_events(root) and entry.path.exists()
    assert _git(root, "rev-parse", "HEAD") == base
    if retirement:
        live["source_revision"] = live["accepted_merge_identity"]["source_revision"] = unresolved_source
        refused = try_complete_epic_result(EPIC, root=root)
        assert not refused.ok and refused.blocker.code == "child_closeout_evidence_unproved", refused
        assert not _terminal_events(root) and _git(root, "rev-parse", "HEAD") == base
        live["source_revision"] = live["accepted_merge_identity"]["source_revision"] = source

    if mixed:
        # Historical changes have no exact producing receipt. Mimic the old
        # lifecycle commit and an unrelated unpublished fix, not a new writer.
        stale = root / "docs/epics/1_backlog"
        brief = next(stale.glob("*.md"))
        brief.write_bytes(brief.read_bytes() + b"\nlegacy lifecycle evidence\n")
        _git(root, "commit", "-am", "docs: lifecycle update")
        legacy_commit = _git(root, "rev-parse", "HEAD")
        (root / "README.md").write_bytes(b"unpublished operator fix\n")
        _git(root, "commit", "-am", "operator fix")
        local = _git(root, "rev-parse", "HEAD")
        legacy_path.write_bytes(legacy_bytes + b"\n")
        _git(root, "add", "architecture/review-units.json")
        legacy_path.write_bytes(legacy_bytes + b"\n\n")
        (root / "notes.txt").write_bytes(b"untracked operator bytes\n")
        before = _checkout(root)
        for attempt in range(2):
            if attempt:
                # A fresh controller must honor the same durable receipt.
                automation._last_review_poll.pop(str(root.resolve()))
            now += 15
            automation.poll_reviews(root)
            assert len(observations) > warmed and observations[warmed] == "merged"
            state = epic_review_snapshot(EPIC, root=root)
            assert state.accepted_merge_sha == merged and state.verified_closure
            assert state.stage == "completed" and state.landed_source_sha == source
            assert state.post_merge_ci["state"] == "pending" and not state.sync_receipt["ok"]
            inspection = state.sync_receipt["inspection"]
            assert inspection["ownership"] == "unknown"
            assert inspection["local_sha"] == local and inspection["remote_sha"] == merged
            assert inspection["ahead"] == 2 and inspection["behind"] > 0
            assert ["MM", "architecture/review-units.json"] in inspection["paths"]
            assert _checkout(root) == before and _remote_refs(root) == refs
            assert len(_terminal_events(root)) == 1 and entry.path.exists()
        with server_for(root) as url:
            board = _get_json(url + "/api/board")[1]
            row, = board["epics"]["3_completed"]
            assert row["id"] == EPIC and row["team_phase"] == "closed"
            assert not board["epics"]["2_active"]
            delivery = row["implementation_review"]["delivery"]
            assert delivery["verified_closure"]["verified"]
            assert delivery["merge_ci"]["state"] == "pending"
            assert delivery["trunk_sync"]["state"] == "failed"
            assert delivery["trunk_sync"]["inspection"]["owner"] == "operator"
            assert _checkout(root) == before
        # Explicit operator reconciliation: preserve the entire dirty checkout
        # on a local rescue branch then switch main back to its original base.
        # No destructive reset, discarded bytes, or push of unpublished work.
        _git(root, "switch", "-c", "operator-preserved")
        _git(root, "add", "notes.txt")
        _git(root, "commit", "-m", "preserve staged and untracked work")
        _git(root, "add", "architecture/review-units.json")
        _git(root, "commit", "-m", "preserve unstaged registry bytes")
        preserved_head = _git(root, "rev-parse", "HEAD")
        _git(root, "branch", "-f", "main", base)
        _git(root, "switch", "main")
        assert _git(root, "merge-base", "--is-ancestor", local, "operator-preserved") == ""
        assert _git(root, "merge-base", "--is-ancestor", legacy_commit, "operator-preserved") == ""
        assert _bytes(root, "show", "operator-preserved:architecture/review-units.json") == before["files"]["architecture/review-units.json"]
        assert _bytes(root, "show", "operator-preserved^:architecture/review-units.json") == legacy_bytes + b"\n"
        assert _bytes(root, "show", "operator-preserved:notes.txt") == before["files"]["notes.txt"]

    reviewed_date = read_doc_in_worktree(EPIC, entry.path).meta.updated

    class FollowingDay(date):
        @classmethod
        def today(cls):
            return reviewed_date + timedelta(days=1)

    monkeypatch.setattr("cascade.board.store.date", FollowingDay)
    assert try_complete_epic_result(EPIC, root=root).ok
    assert try_complete_epic_result(EPIC, root=root).ok
    assert _git(root, "rev-parse", review.source_branch) == source
    final = epic_review_snapshot(EPIC, root=root)
    assert final.stage == "completed" and final.verified_closure
    assert final.accepted_merge_sha == merged
    assert final.post_merge_ci["state"] == "pending"
    assert final.post_merge_ci["merge_sha"] == merged
    assert final.post_merge_ci["observed_target_sha"] == merged
    assert final.sync_receipt["local_sha"] == final.sync_receipt["remote_sha"] == merged
    assert final.sync_receipt["board_fingerprint"]
    assert read_doc_in_worktree(EPIC, root).meta.status == "completed"
    assert read_doc_in_worktree("feat_001", root).meta.status == "completed"
    assert _git(root, "rev-parse", "HEAD") == merged and not _git(root, "status", "--porcelain")
    assert not entry.path.exists() and get_integration_worktree(root, "epic", EPIC) is None
    assert len(_terminal_events(root)) == 1 and created == [review]
    if retirement:
        landed_child = read_doc_in_worktree(child.meta.id, root, rev=merged)
        landed_epic = read_doc_in_worktree(EPIC, root, rev=merged)
        assert landed_child.meta.status == "cancelled"
        assert landed_child.meta.cancellation_request_id == admission["request_id"]
        assert landed_epic.meta.cancellation_feedback == [disposition]

    if concurrent:
        from cascade.workspace.branch_synchronization import update_integration_branch

        assert _git(child.path, "rev-parse", "HEAD") == child_head
        if concurrent == "material":
            assert _git(root, "show", f"{merged}:api.py") == "def version(): return 2"
            _verify_material_retry(root, peer.path, child.path, child_head, created, monkeypatch)
            return
        result = update_integration_branch("epic_002", root=root)
        assert result.ok and not result.no_op, result
        assert _git(peer.path, "merge-base", "--is-ancestor", merged, "HEAD") == ""
        assert update_integration_branch("epic_002", root=root).no_op
        assert read_doc_in_worktree("epic_002", peer.path).meta.status == "active"
        assert _git(child.path, "rev-parse", "HEAD") == child_head
        assert (child.path / "draft").read_bytes() == b"independent work"

    assert _remote_refs(root) == refs
    if mixed:
        assert _git(root, "rev-parse", "operator-preserved") == preserved_head
    assert ArchitectureReviewStore(project).gate_policy_version("feat_001") == 0
    if receipt_required:
        assert ReconciliationReceiptStore(ProjectContext.colocated(root)).for_work(EPIC) == (receipt,)
        assert ArchitectureReviewStore(project).gate_policy_version(EPIC) == 1
    with server_for(root) as url:
        before = _checkout(root)
        board = _get_json(url + "/api/board")[1]
        row, = board["epics"]["3_completed"]
        assert row["id"] == EPIC
        review_view = row["implementation_review"]
        assert review_view["close_stage"] == "completed" and review_view["blocker"] is None
        assert review_view["delivery"]["verified_closure"]["verified"]
        assert review_view["delivery"]["physical_board"]["state"] == "verified"
        assert review_view["delivery"]["repair"] == {"owner": "boss", "prerequisite": None}
        assert review_view["delivery"]["accepted_merge"]["merge_sha"] == merged
        assert _checkout(root) == before

    if concurrent:
        from cascade.epic.branch_recovery import retry_integration_branch_update
        from cascade.task.action_recovery import load_action

        # A later advance independently adds the same interface on both branches.
        for checkout, version in ((peer.path, "peer"), (root, "main")):
            (checkout / "api.py").write_text(f"version = '{version}'\n")
            _git(checkout, "add", "api.py")
            _git(checkout, "commit", "-m", "define interface")
        prior = _git(peer.path, "rev-parse", "HEAD")
        blocked = update_integration_branch("epic_002", root=root)
        assert blocked.conflict_paths == ("api.py",), blocked
        assert blocked.affected_ids == ("epic_002",)
        assert _git(peer.path, "rev-parse", "HEAD") == prior
        action_id = "epic_002:integration_branch_update"
        action = load_action(action_id, root=root)
        assert action["recovery_state"] == "awaiting_owner_decision"
        assert action["recovery"]["evidence"]["observed_refs"] == blocked.detail
        merge = subprocess.run(["git", "merge", "main"], cwd=peer.path, capture_output=True)
        assert merge.returncode == 1
        (peer.path / "api.py").write_text("version = 'compatible'\n")
        _git(peer.path, "add", "api.py")
        _git(peer.path, "commit", "-m", "integrate reviewed interface")
        repaired = retry_integration_branch_update(action_id, epic_id="epic_002", root=root)
        assert repaired["recovery_state"] == "completed" and repaired["attempt_count"] == 1
        assert retry_integration_branch_update(action_id, epic_id="epic_002", root=root) == repaired
        assert _git(peer.path, "merge-base", "--is-ancestor", merged, "HEAD") == ""
        assert (child.path / "draft").read_bytes() == b"independent work"


def _verify_material_retry(root, peer, child, child_head, created, monkeypatch):
    """Exercise Watchdog replay, peer progress and overlapping owner retries."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from unittest.mock import Mock

    from cascade import team_branch_recovery
    from cascade.agent import adapter
    from cascade.workspace import branch_synchronization
    from cascade.epic.branch_recovery import retry_integration_branch_update
    from cascade.recovery_progress import notifications
    from cascade.recovery_progress.publisher import drain_recovery_progress
    from cascade.task.action_recovery import load_action
    from cascade.workspace.branch_synchronization import update_integration_branch

    prior = _git(peer, "rev-parse", "HEAD")
    (root / "README.md").write_bytes(b"staged")
    _git(root, "add", "README.md")
    (root / "README.md").write_bytes(b"unstaged")
    (root / "notes.txt").write_bytes(b"untracked")
    before = _checkout(root)
    # Simulate a missed post-commit callback before Watchdog startup.
    with monkeypatch.context() as offline:
        offline.setattr(notifications, "notify_committed_transition", lambda *_: False)
        blocked = update_integration_branch("epic_002", root=root)
    assert blocked.refusal_kind == "product_divergence" and not blocked.conflict_paths
    assert _git(peer, "rev-parse", "HEAD") == prior
    action_id = "epic_002:integration_branch_update"
    action = load_action(action_id, root=root)
    assert action["recovery_state"] == "awaiting_owner_decision"
    evidence = action["recovery"]["evidence"]
    assert action["recovery"]["owning_team"] == {"kind": "epic_team", "work_id": "epic_002"}
    assert evidence["owner_action"] == blocked.owner_action
    assert evidence["refusal_kind"] == "product_divergence"
    assert "epic_002" in action["transition_receipts"][-1]["affected_work_ids"]

    def peer_row():
        with server_for(root) as url:
            status, board = _get_json(url + "/api/board")
            assert status == 200
            return next(row for row in board["epics"]["2_active"] if row["id"] == "epic_002")

    missing = peer_row()["recovery_progress"]
    assert missing["completeness"] == "pending" and missing["error"]
    drain_recovery_progress(root)
    for _ in range(2):  # Reopen the server against the same immutable revision.
        row = peer_row()
        incident = row["recovery_incident"]
        primary = row["recovery_progress"]["primary"]
        assert primary["action_id"] == action_id
        assert primary["state"] == "waiting_blocked"
        assert incident["owner"]["work_id"] == "epic_002"
        assert incident["reason"] == evidence["refusal_kind"]
        assert primary["prerequisite"] in evidence["owner_action"]
        assert incident["next_step"] == evidence["owner_action"].replace(", then", ". Then")
    assert _checkout(root) == before
    assert _git(child, "rev-parse", "HEAD") == child_head
    assert (child / "draft").read_bytes() == b"independent work"
    _git(peer, "merge", "--no-ff", "--no-edit", "main")
    repaired = _git(peer, "rev-parse", "HEAD")
    entered, release = Event(), Event()
    update = team_branch_recovery._update_integration_branch

    def pause_update(*args, **kwargs):
        entered.set()
        assert release.wait(30)
        return update(*args, **kwargs)

    continuation = Mock(side_effect=pause_update)
    monkeypatch.setattr(team_branch_recovery, "_update_integration_branch", continuation)
    model = Mock(wraps=adapter.run_role)
    monkeypatch.setattr(adapter, "run_role", model)
    git = Mock(wraps=branch_synchronization._run)
    monkeypatch.setattr(branch_synchronization, "_run", git)
    reviews = len(created)
    reflog = _git(peer, "reflog", "show", "epic/epic_002")
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(retry_integration_branch_update, action_id, epic_id="epic_002", root=root)
        try:
            assert entered.wait(30)
            second = pool.submit(retry_integration_branch_update, action_id, epic_id="epic_002", root=root)
            assert second.result(timeout=20)["attempt_count"] == 1
        finally:
            release.set()
        completed = first.result(timeout=30)
    assert completed["recovery_state"] == "completed" and completed["attempt_count"] == 1
    drain_recovery_progress(root)
    progress = peer_row()["recovery_progress"]
    assert progress["action_id"] == action_id
    assert progress["primary"]["state"] in {"verification_pending", "verified_complete"}
    assert continuation.call_count == 1
    assert model.call_count == 0
    assert len(created) - reviews == 0
    writes = [call for call in git.call_args_list if call.args[0][0] in {"merge", "commit", "add"}]
    print("continuations", continuation.call_count, "model", model.call_count,
          "reviews", len(created) - reviews, "Git writes", writes)
    assert not writes
    assert _git(peer, "reflog", "show", "epic/epic_002") == reflog
    assert _git(peer, "rev-parse", "HEAD") == repaired
    assert _git(child, "rev-parse", "HEAD") == child_head
    assert (child / "draft").read_bytes() == b"independent work"
    assert _checkout(root) == before
    print("heads", prior, repaired, child_head, before["head"])


def test_split_epic_review_keeps_separate_tracking_retirement_pin(tmp_path, monkeypatch):
    from cascade.board.context import set_project_context
    from cascade.board.supersession import admit_child_supersession
    from cascade.epic.dependency_approvals import AuthenticatedHuman
    from tests.board.test_child_supersession import _checkout as register_checkout
    from tests.board.test_child_supersession import _scenario
    from tests.test_cancellation_feedback import choose

    product = _remote_operator(tmp_path)
    tracking, _, parent, child = _scenario(tmp_path / "tracking", "epic")
    _git(tracking, "merge", "--ff-only", "epic/epic_001")
    owner = register_checkout(product, "epic", EPIC)
    (owner / "implementation.py").write_text("DELIVERED = True\n")
    _git(owner, "add", "implementation.py")
    _git(owner, "commit", "-m", "Implement the remaining Epic scope")
    project = ProjectContext.split(product, tracking)

    review = MergeRequest("https://github.com/example/project/pull/1", "1", "github", "epic/epic_001", "main", False)
    live = {"state": "open"}
    monkeypatch.setattr("cascade.review.review_enabled", lambda _: True)
    monkeypatch.setattr("cascade.review.detect_forge", lambda *a, **kw: "github")
    monkeypatch.setattr("cascade.tracking.detect_forge", lambda *a, **kw: "github")
    monkeypatch.setattr("cascade.review.find_merge_request", lambda *a, **kw: None)
    monkeypatch.setattr("cascade.review.create_merge_request", lambda *a, **kw: review)
    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *a, **kw: live)

    set_project_context(project)
    try:
        admission = admit_child_supersession(
            child.meta.id, parent.sha, "Reduce scope", parent_id=EPIC, parent_tier="epic",
            root=product, authenticated_human=AuthenticatedHuman("operator"),
        )
        assert admission["cleanup"] == "complete", admission
        disposition = choose(product, EPIC, child.meta.id, "continue_reduced_scope")
        pending = confirm_epic_complete_result(EPIC, "human", root=product)
        assert pending.review_url == review.url, pending
        source = _git(owner, "rev-parse", "HEAD")
        tracking_pin = _git(tracking, "rev-parse", "HEAD")
        assert epic_review_snapshot(EPIC, root=product).tracking_revision == tracking_pin
        assert read_doc_in_worktree(EPIC, tracking, rev=tracking_pin).meta.cancellation_feedback == [disposition]

        reviewer = tmp_path / "split-reviewer"
        _git(tmp_path, "clone", "-b", "main", _git(product, "remote", "get-url", "origin"), str(reviewer))
        _git(reviewer, "config", "user.name", "Reviewer")
        _git(reviewer, "config", "user.email", "reviewer@example.com")
        _git(reviewer, "merge", "--no-ff", "--no-edit", "origin/epic/epic_001")
        merge = _git(reviewer, "rev-parse", "HEAD")
        _git(reviewer, "push", "origin", "main")
        live.update(
            state="merged", url=review.url, source_branch=review.source_branch,
            target_branch=review.target_branch, source_revision=source, merge_sha=merge,
            accepted_merge_identity=dict(
                available=True, merge_sha=merge, review_url=review.url, source_branch=review.source_branch,
                target_branch=review.target_branch, source_revision=source, observed_target_head=merge,
            ),
            post_merge_ci=_green_post_merge_ci(merge, merge),
        )
        result = try_complete_epic_result(EPIC, root=product)
        assert result.ok, result
        final = epic_review_snapshot(EPIC, root=product)
        assert final.tracking_revision == tracking_pin
        assert final.accepted_merge_sha == merge
        assert read_doc_in_worktree(child.meta.id, tracking).meta.status == "cancelled"
        assert _git(product, "ls-tree", "-r", "--name-only", "HEAD", "--", "docs/features") == ""
        assert len(_terminal_events(product)) == 1
    finally:
        set_project_context(None)
