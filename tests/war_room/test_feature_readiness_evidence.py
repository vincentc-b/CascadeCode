"""Versioned board explanation and actual feature-dispatch evidence."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from cascade.board.store import read_doc, write_doc
from cascade.feature.readiness import compute_feature_readiness
from cascade.feature.readiness_evidence import (
    SOURCES,
    approval_evidence,
    read_dispatch_attempt,
    write_approval_evidence,
)
from cascade.war_room.serialize import feature_readiness_to_dict
from cascade.watchdog import dispatch_feature
from cascade.workspace.integration_worktree import merged_board
from tests.support import add_doc, make_repo


def _board(root: Path):
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        parent="epic_001",
    )
    return merged_board(root)


def test_explanation_v1_has_six_revision_sources_and_reason_sources(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    board = _board(root)
    meta = board.by_id["feat_001"]
    readiness = compute_feature_readiness(
        meta.id,
        root=root,
        board=board,
        pending_review_ids=frozenset(),
        review_refusals={},
        approval_state="current",
    )
    assert readiness is not None

    payload = feature_readiness_to_dict(
        readiness,
        meta=meta,
        board=board,
        root=root,
        approval_state="current",
        approval_revision="approval-revision",
        provider_readiness={
            "outcome": "supported",
            "selection_fingerprint": "selection-revision",
            "inventory_freshness": {
                "stale": False,
                "fetched_at": 1.0,
                "expires_at": 2.0,
            },
        },
    )

    explanation = payload["explanation"]
    assert explanation["version"] == 1
    assert explanation["evaluated_at"].endswith("+00:00")
    assert tuple(explanation["sources"]) == SOURCES
    assert explanation["primary_reason_code"] == "not_approved"
    reason = explanation["reasons"][0]
    assert reason["source_ids"] == ["board", "approval"]
    assert reason["links"] == [
        {"label": "Open feat_001 plan", "href": "/plan/feat_001"}
    ]
    assert explanation["last_dispatch_attempt"] is None


def test_actual_refusal_is_recorded_but_board_projection_does_not_write(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    board = _board(root)
    attempts = root / ".cascade" / "feature_dispatch_attempts.json"

    readiness = compute_feature_readiness(
        "feat_001",
        root=root,
        board=board,
        pending_review_ids=frozenset(),
        review_refusals={},
        approval_state="current",
    )
    assert readiness is not None
    feature_readiness_to_dict(
        readiness,
        meta=board.by_id["feat_001"],
        board=board,
        root=root,
        approval_state="current",
        approval_revision="approval-revision",
        provider_readiness=None,
    )
    assert not attempts.exists()

    first = dispatch_feature("feat_001", "human", root=root)
    assert first.ok is False
    assert first.reason == "not_approved"
    record = read_dispatch_attempt("feat_001", root=root)
    assert record is not None
    assert record["outcome"] == "refused"
    assert record["reason_code"] == "not_approved"
    assert set(record["source_revisions"]) == set(SOURCES)

    second = dispatch_feature("feat_001", "human", root=root)
    assert second.ok is False
    later = read_dispatch_attempt("feat_001", root=root)
    assert later is not None
    assert later["sequence"] > record["sequence"]
    assert later["attempt_id"] > record["attempt_id"]


def test_approval_evidence_is_bound_to_current_plan_body(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _board(root)
    doc = read_doc("feat_001", root=root)
    doc.meta.approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)
    write_approval_evidence(doc.meta, root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "current"

    changed = read_doc("feat_001", root=root)
    changed.meta.approved_at = None
    assert approval_evidence(changed.meta, root=root)[0] == "unknown"
    changed = read_doc("feat_001", root=root)
    changed.meta.owners.append("different-owner")
    write_doc(changed, root=root)
    assert approval_evidence(changed.meta, root=root)[0] == "stale"
    write_doc(doc, root=root)
    changed = read_doc("feat_001", root=root)
    changed.body = changed.body.replace("## Scope", "## Scope\n\nPlan scope changed.")
    write_doc(changed, root=root)
    assert approval_evidence(changed.meta, root=root)[0] == "stale"
    ledger = root / ".cascade" / "feature_approvals.json"
    original = ledger.read_bytes()
    board = merged_board(root)
    readiness = compute_feature_readiness(
        "feat_001", root=root, board=board, approval_state="stale"
    )
    assert readiness is not None
    projection = feature_readiness_to_dict(readiness)
    assert projection["approved"] is False
    assert projection["approval"]["state"] == "stale"
    assert projection["approval"]["result"] == "approval_required"
    assert ledger.read_bytes() == original


def test_approval_survives_planning_handoffs_but_not_scope_changes(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _board(root)
    doc = read_doc("feat_001", root=root)
    doc.meta.approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)
    write_approval_evidence(doc.meta, root=root)
    timestamp = doc.meta.approved_at
    accepted = approval_evidence(doc.meta, root=root)
    ledger = root / ".cascade" / "feature_approvals.json"
    original = ledger.read_bytes()

    for heading in ("Data structures", "API contracts", "Logic flow",
                    "Task breakdown", "Risks & upward questions", "Decision log"):
        doc = read_doc("feat_001", root=root)
        doc.body = doc.body.replace(f"## {heading}", f"## {heading}\n\nUpstream handoff.")
        write_doc(doc, root=root)
        assert approval_evidence(doc.meta, root=root) == accepted
        write_approval_evidence(doc.meta, root=root)
        assert doc.meta.approved_at == timestamp
        assert ledger.read_bytes() == original

    from cascade.feature.readiness_evidence import owning_revision

    exact = owning_revision(doc.meta, root=root)
    for heading in ("Diagram impact inventory and design review", "Diagram-impact inventory",
                    "Architecture and verification plan"):
        doc.body += f"\n\n## {heading}\n\nVerify C4 source links.\n"
        write_doc(doc, root=root)
        assert approval_evidence(doc.meta, root=root) == accepted
        assert ledger.read_bytes() == original
    assert owning_revision(doc.meta, root=root) != exact

    planning = doc.body
    for heading in ("Diagram-impact inventory and design acceptance",
                    "Diagram impact inventory and new scope", "Acceptance criteria"):
        doc.body = planning + f"\n\n## {heading}\n\nRequire a new outcome.\n"
        write_doc(doc, root=root)
        assert approval_evidence(doc.meta, root=root)[0] == "stale"
    assert ledger.read_bytes() == original
    doc.body = planning.replace("## Scope", "## Scope\n\nNew acceptance requirement.")
    write_doc(doc, root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "stale"


def test_legacy_migration_uses_exact_approved_git_revision(tmp_path: Path) -> None:
    import json
    from cascade.feature.readiness_evidence import migrate_legacy_approvals, owning_revision

    root = make_repo(tmp_path)
    _board(root)
    doc = read_doc("feat_001", root=root)
    doc.meta.approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)
    approved = owning_revision(doc.meta, root=root)
    timestamp = doc.meta.approved_at.isoformat()
    ledger = root / ".cascade" / "feature_approvals.json"
    ledger.parent.mkdir(exist_ok=True)
    ledger.write_text(json.dumps({"version": 1, "features": {
        "feat_001": {"approved_at": timestamp, "revision": approved}
    }}))
    doc = read_doc("feat_001", root=root)
    doc.body = doc.body.replace("## API contracts", "## API contracts\n\nHandoff details.")
    write_doc(doc, root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "stale"
    migrate_legacy_approvals(merged_board(root), root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "current"
    migrated = json.loads(ledger.read_text())["features"]["feat_001"]
    assert migrated["revision"] == approved
    assert migrated["approved_at"] == timestamp
    assert migrated["approval_mode"] == "scope"
    doc.body = doc.body.replace("## Scope", "## Scope\n\nUnapproved expansion.")
    write_doc(doc, root=root)
    assert approval_evidence(doc.meta, root=root)[0] == "stale"


def test_operator_confirms_exact_delivered_revision_without_replacing_dispatch(tmp_path):
    import json
    import subprocess

    import pytest
    from cascade.board import move_doc
    from cascade.feature.readiness_evidence import _revision, approve_delivered_feature_revision

    root = make_repo(tmp_path, git=True)
    _board(root)

    def current_head():
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

    subprocess.run(["git", "switch", "-qc", "planning"], cwd=root, check=True)
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "Planning branch"], cwd=root, check=True)
    doc = read_doc("feat_001", root=root)
    doc.meta.approved_at = datetime.now(timezone.utc)
    write_doc(doc, root=root)
    write_approval_evidence(doc.meta, root=root)
    original = current_head()
    path = root / ".cascade/feature_approvals.json"
    prior = json.loads(path.read_text())["features"]["feat_001"]
    subprocess.run(["git", "switch", "-q", "main"], cwd=root, check=True)
    subprocess.run(["git", "switch", "-qc", "delivery"], cwd=root, check=True)
    delivery_plan = read_doc("feat_001", root=root)
    delivery_plan.meta.approved_at = doc.meta.approved_at
    write_doc(delivery_plan, root=root)
    move_doc("feat_001", "active", root=root)
    move_doc("feat_001", "completed", root=root)
    delivered = read_doc("feat_001", root=root)
    delivered.body += "\n## Final requirements\nUpdated requirements.\n"
    write_doc(delivered, root=root)
    source = current_head()
    subprocess.run(["git", "switch", "-q", "main"], cwd=root, check=True)
    subprocess.run(["git", "merge", "--no-ff", "-qm", "merge delivery", "delivery"], cwd=root, check=True)
    final = current_head()
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", original, final], cwd=root
    ).returncode == 1
    assert approval_evidence(delivered.meta, root=root)[0] == "current"
    args = dict(root=root, original_approval_commit=original, delivery_commit=final,
                source_commit=source, review_url="https://example.test/pulls/1",
                expected_revision=_revision(read_doc("feat_001", root=root)))
    with pytest.raises(ValueError):
        approve_delivered_feature_revision("feat_001", **{**args, "expected_revision": "changed"})
    with pytest.raises(ValueError, match="original feature approval receipt"):
        approve_delivered_feature_revision("feat_001", **{**args, "original_approval_commit": source})
    from cascade.feature.readiness_evidence import delivered_revision_approved
    receipt = approve_delivered_feature_revision("feat_001", **args)
    identity = dict(root=root, merge_sha=final, source_sha=source, review_url=args["review_url"])
    assert delivered_revision_approved("feat_001", **identity)
    assert not delivered_revision_approved("feat_001", **{**identity, "source_sha": original})
    assert not delivered_revision_approved("feat_001", **{**identity, "review_url": "another review"})
    assert approve_delivered_feature_revision("feat_001", **args) == receipt
    assert approval_evidence(delivered.meta, root=root)[0] == "current"
    updated = json.loads(path.read_text())["features"]["feat_001"]
    assert updated.pop("delivery_approvals") == {final: receipt}
    assert updated == prior
    delivered.body += "\nAnother requirement.\n"
    write_doc(delivered, root=root)
    assert not delivered_revision_approved("feat_001", **identity)
    assert approval_evidence(delivered.meta, root=root)[0] == "current"


def test_dispatch_replay_preserves_attempt_until_provider_changes(tmp_path):
    from cascade.feature.readiness_evidence import SOURCES, record_dispatch_attempt

    revisions = dict.fromkeys(SOURCES, "admitted")
    states = dict.fromkeys(SOURCES, "current")

    def observe():
        return record_dispatch_attempt(
            "feat_001", root=tmp_path, outcome="started", reason_code=None, detail=None,
            source_revisions=revisions, source_states=states,
        )

    original = observe()
    assert observe() == original
    revisions["provider"] = "renewed"
    assert observe()["sequence"] == original["sequence"] + 1
