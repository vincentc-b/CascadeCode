"""Closeout reconciliation receipts across Task, Feature, and Epic tiers."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from cascade.lifecycle_review_gate import (
    require_lifecycle_review_gate,
    require_task_reconciliation_closeout,
)
from cascade.workspace import (
    ArchitectureBaseline,
    ArchitectureProposalError,
    ArchitectureReviewStore,
    ArchitectureReviewUnit,
    PinnedArchitectureArtifact,
    PinnedDocumentRef,
    ProjectContext,
    ReconciledDesign,
    ReconciliationReceipt,
    ReconciliationReceiptStore,
    create_architecture_artifact_ref,
    record_reconciliation_receipt,
    resolve_design_ownership,
    validate_reconciliation_closeout,
)
from tests.support import add_doc, make_repo


@pytest.mark.parametrize(
    ("tier", "work_id", "lineage"),
    (
        ("task", "task_034_006_003", "feature:feat_034_006"),
        ("feature", "feat_034_006", "epic:epic_034"),
        ("epic", "epic_034", "product:main"),
    ),
)
def test_code_only_no_change_receipt_closes_each_tier(
    tmp_path: Path, tier: str, work_id: str, lineage: str
) -> None:
    project, store, design, head = _reviewed_no_change(tmp_path, tier, work_id, lineage)
    current = store.resolve_current(lineage, lineage_revision=head)
    assert current is not None
    receipt = _receipt(
        project, work_id, tier, lineage, head, design,
        pointer=current.pointer_id, generation=current.generation,
    )

    record_reconciliation_receipt(project, receipt, review_store=store)

    assert validate_reconciliation_closeout(
        project, work_id, tier, implementation_revision=head, review_store=store
    ) == receipt


def test_shared_parent_design_is_recorded_once_and_survives_restart(tmp_path):
    work_id = "feat_034_006"
    lineage = "epic:epic_034"
    project, store, design, head = _reviewed_no_change(tmp_path, "feature", work_id, lineage)
    current = store.resolve_current(lineage, lineage_revision=head)
    child = store.get(current.accepted_review_unit_id)
    parent = replace(child, owner_work_id="epic_034", affected_work_ids=(work_id,))
    store.save(parent)
    receipt = _receipt(project, work_id, "feature", lineage, head, design,
                       pointer=current.pointer_id, generation=current.generation)
    record_reconciliation_receipt(project, receipt)
    assert validate_reconciliation_closeout(
        project, work_id, "feature", implementation_revision=head
    ) == receipt


def test_material_mismatch_blocks_then_reviewed_update_receipt_clears(
    tmp_path: Path,
) -> None:
    project, store, design, head = _reviewed_no_change(
        tmp_path, "feature", "feat_034_006", "epic:epic_034"
    )
    current = store.resolve_current("epic:epic_034", lineage_revision=head)
    assert current is not None
    mismatch = replace(
        _receipt(
            project, "feat_034_006", "feature", "epic:epic_034", head, design,
            pointer=current.pointer_id, generation=current.generation,
        ),
        state="material_mismatch",
        mismatch_reasons=("containers view omits the landed worker",),
    )
    record_reconciliation_receipt(project, mismatch, review_store=store)

    with pytest.raises(ArchitectureProposalError, match="material_mismatch"):
        validate_reconciliation_closeout(
            project, "feat_034_006", "feature", implementation_revision=head,
            review_store=store,
        )

    accepted = replace(
        mismatch,
        outcome="accepted_update",
        accepted_review_unit_id=current.accepted_review_unit_id,
        no_change_reason=None,
        state="reconciled",
        mismatch_reasons=(),
    )
    record_reconciliation_receipt(project, accepted, review_store=store)

    assert validate_reconciliation_closeout(
        project, "feat_034_006", "feature", implementation_revision=head,
        review_store=store,
    ) == accepted


def test_stale_implementation_and_pending_split_promotion_hold_closeout(
    tmp_path: Path,
) -> None:
    project, store, design, head = _reviewed_no_change(
        tmp_path, "task", "task_034_006_003", "feature:feat_034_006"
    )
    current = store.resolve_current("feature:feat_034_006", lineage_revision=head)
    assert current is not None
    receipt = _receipt(
        project, "task_034_006_003", "task", "feature:feat_034_006", head, design,
        pointer=current.pointer_id, generation=current.generation,
    )
    record_reconciliation_receipt(project, receipt, review_store=store)
    changed = _commit(project.target.root, "implementation.py", "changed\n")

    with pytest.raises(ArchitectureProposalError, match="stale_reconciliation"):
        validate_reconciliation_closeout(
            project, "task_034_006_003", "task", implementation_revision=changed,
            review_store=store,
        )

    store.set_acceptance_hold(("task_034_006_003",), "promotion-split-1")
    with pytest.raises(ArchitectureProposalError, match="acceptance_pending"):
        validate_reconciliation_closeout(
            project, "task_034_006_003", "task", implementation_revision=head,
            review_store=store,
        )


def test_receipt_is_enforced_by_feature_and_task_terminal_lifecycle_paths(
    tmp_path: Path,
) -> None:
    feature_project, feature_store, feature_design, feature_head = _reviewed_no_change(
        tmp_path / "feature", "feature", "feat_034_006", "epic:epic_034"
    )
    feature_store.enable_gate_rollout(1)
    feature_store.bind_gate_policy("feat_034_006", 1)
    with pytest.raises(ArchitectureProposalError, match="missing_reconciliation"):
        require_lifecycle_review_gate(
            "feat_034_006", "closeout", root=feature_project.target.root
        )
    feature_current = feature_store.resolve_current(
        "epic:epic_034", lineage_revision=feature_head
    )
    assert feature_current is not None
    record_reconciliation_receipt(
        feature_project,
        _receipt(
            feature_project, "feat_034_006", "feature", "epic:epic_034",
            feature_head, feature_design, pointer=feature_current.pointer_id,
            generation=feature_current.generation,
        ),
        review_store=feature_store,
    )
    assert require_lifecycle_review_gate(
        "feat_034_006", "closeout", root=feature_project.target.root
    ).rollout_version == 1

    task_project, task_store, task_design, task_head = _reviewed_no_change(
        tmp_path / "task", "task", "task_034_006_003", "feature:feat_034_006"
    )
    task_store.enable_gate_rollout(1)
    task_store.bind_gate_policy("task_034_006_003", 1)
    with pytest.raises(ArchitectureProposalError, match="missing_reconciliation"):
        require_task_reconciliation_closeout(
            "task_034_006_003", root=task_project.target.root
        )
    task_current = task_store.resolve_current(
        "feature:feat_034_006", lineage_revision=task_head
    )
    assert task_current is not None
    record_reconciliation_receipt(
        task_project,
        _receipt(
            task_project, "task_034_006_003", "task", "feature:feat_034_006",
            task_head, task_design, pointer=task_current.pointer_id,
            generation=task_current.generation,
        ),
        review_store=task_store,
    )
    require_task_reconciliation_closeout(
        "task_034_006_003", root=task_project.target.root
    )

@pytest.mark.parametrize("split", [False, True])
def test_committed_legacy_initializes_target_runtime_and_live_readers_agree(tmp_path, split):
    from cascade.workspace.architecture_browsing import _read_receipt_state
    from cascade.workspace.architecture_context import _target_commit_evidence
    from cascade.workspace.historical_inventory import _receipt_commit_map

    work, lineage = "feat_034_006", "epic:epic_034"
    project, reviews, design, head = _reviewed_no_change(tmp_path, "feature", work, lineage)
    root = project.target.root
    current = reviews.resolve_current(lineage, lineage_revision=head)
    receipt = _receipt(project, work, "feature", lineage, head, design,
                       pointer=current.pointer_id, generation=current.generation)
    legacy_path = root / "architecture/reconciliation-receipts.json"
    explicit = ReconciliationReceiptStore(project, path=legacy_path)
    record_reconciliation_receipt(project, receipt, receipt_store=explicit)
    legacy_revision = _commit(root, str(legacy_path.relative_to(root)), legacy_path.read_text())
    legacy_bytes = legacy_path.read_bytes()

    if split:
        tracking = make_repo(tmp_path / "tracking")
        add_doc(tracking, id="epic_034", title="Architecture", tier="epic", status="active")
        add_doc(tracking, id=work, title="Reconciliation", tier="feature",
                status="active", parent="epic_034")
        _git(tracking, "add", ".")
        _git(tracking, "commit", "-m", "tracking board")
        project = ProjectContext.split(root, tracking)
        reviews = ArchitectureReviewStore(project)

    runtime = ReconciliationReceiptStore(project)
    assert runtime.for_work(work) == (receipt,)
    assert not runtime.path.exists()  # passive reads must not initialize
    assert _read_receipt_state(project)[work] == [receipt.to_dict()]
    # Replay the identical authorized receipt; even a no-op append initializes
    # the runtime authority once, with the exact committed provenance.
    record_reconciliation_receipt(project, receipt)
    assert runtime.path == root / ".cascade/reconciliation-receipts.json"
    state = json.loads(runtime.path.read_bytes())
    assert state["legacy_baseline"] == {
        "operation": "initialize_from_committed_reconciliation_baseline",
        "destination": ".cascade/reconciliation-receipts.json",
        "repository_key": project.target.repository_key,
        "revision": legacy_revision,
        "path": "architecture/reconciliation-receipts.json",
        "sha256": _digest(legacy_bytes),
    }
    assert legacy_path.read_bytes() == legacy_bytes
    assert _git(root, "status", "--porcelain", "--", str(legacy_path)) == ""
    assert _git(root, "rev-parse", "HEAD") == legacy_revision
    if split:
        assert not (tracking / ".cascade/reconciliation-receipts.json").exists()
    newer = _commit(root, "implementation.py", "new code\n")
    updated = replace(
        receipt, implementation_revisions=(head, newer), implementation_head=newer,
        outcome="accepted_update", accepted_review_unit_id=current.accepted_review_unit_id,
        no_change_reason=None,
    )
    record_reconciliation_receipt(project, updated)
    before = runtime.path.read_bytes()
    record_reconciliation_receipt(project, updated)
    assert runtime.path.read_bytes() == before

    # Local legacy drift is preserved, never re-imported after initialization.
    legacy_path.write_bytes(legacy_bytes + b"\n")
    restarted = ReconciliationReceiptStore(project)
    assert restarted.for_work(work) == (receipt, updated)
    assert ReconciliationReceiptStore(project, path=runtime.path).for_work(work) == (receipt, updated)
    assert validate_reconciliation_closeout(
        project, work, "feature", implementation_revision=newer,
    ) == updated
    assert _read_receipt_state(project)[work] == [receipt.to_dict(), updated.to_dict()]
    rows, unavailable = _target_commit_evidence(project, work)
    assert not unavailable and {row["commit_id"] for row in rows} == {head, newer}
    assert _receipt_commit_map(root, legacy_revision, {work}) == ({head: {work}}, [])
    assert explicit.for_work(work) == (receipt,)  # injected path is independent
    assert legacy_path.read_bytes() == legacy_bytes + b"\n"


@pytest.mark.parametrize("shape", [
    "untracked", "ignored", "staged", "dirty", "deleted", "staged_delete",
    "assume_unchanged", "malformed", "duplicate", "symlink",
])
def test_unproved_legacy_refuses_without_mutating_evidence(tmp_path, shape):
    from cascade.workspace.errors import WorkspaceError
    from cascade.workspace.architecture_context import _target_commit_evidence

    work, lineage = "feat_034_006", "epic:epic_034"
    project, reviews, design, head = _reviewed_no_change(tmp_path, "feature", work, lineage)
    root = project.target.root
    current = reviews.resolve_current(lineage, lineage_revision=head)
    receipt = _receipt(project, work, "feature", lineage, head, design,
                       pointer=current.pointer_id, generation=current.generation)
    relative = "architecture/reconciliation-receipts.json"
    legacy = root / relative
    valid = json.dumps({"version": 1, "receipts": {work: [receipt.to_dict()]}})
    legacy.write_text(valid)
    if shape == "ignored":
        _commit(root, ".gitignore", relative + "\n")
    elif shape == "malformed":
        _commit(root, relative, json.dumps({"version": 1, "receipts": {work: [{}]}}))
    elif shape == "duplicate":
        _commit(root, relative, '{"version": 1, "version": 1, "receipts": {}}')
    elif shape == "symlink":
        legacy.unlink()
        (root / "other.json").write_text(valid)
        legacy.symlink_to("../other.json")
        _git(root, "add", relative)
        _git(root, "commit", "-m", "ambiguous symlink")
    elif shape != "untracked":
        _commit(root, relative, valid)
        if shape in {"deleted", "staged_delete"}:
            legacy.unlink()
            if shape == "staged_delete":
                _git(root, "add", relative)
        else:
            if shape == "assume_unchanged":
                _git(root, "update-index", "--assume-unchanged", relative)
            legacy.write_text(valid + "\n")
            if shape == "staged":
                _git(root, "add", relative)

    def snapshot():
        return (_git(root, "rev-parse", "HEAD"), (root / ".git/index").read_bytes(),
                legacy.read_bytes() if legacy.exists() else None,
                legacy.readlink() if legacy.is_symlink() else None)

    before = snapshot()
    runtime = ReconciliationReceiptStore(project)
    with pytest.raises(WorkspaceError, match="legacy reconciliation|invalid reconciliation"):
        runtime.for_work(work)
    with pytest.raises(WorkspaceError, match="legacy reconciliation|invalid reconciliation"):
        record_reconciliation_receipt(project, receipt)
    rows, unavailable = _target_commit_evidence(project, work)
    assert not rows and unavailable[0]["reason"] == "reconciliation_receipts_unreadable"
    assert not runtime.path.exists()
    assert snapshot() == before


def test_unborn_target_has_no_legacy_baseline(tmp_path):
    from cascade.workspace.errors import WorkspaceError

    project = ProjectContext.colocated(make_repo(tmp_path))
    runtime = ReconciliationReceiptStore(project)
    assert runtime.for_work("feat_034_006") == ()
    assert not runtime.path.exists()
    runtime.legacy_path.parent.mkdir()
    runtime.legacy_path.write_text('{"version": 1, "receipts": {}}')
    with pytest.raises(WorkspaceError, match="unproved legacy"):
        runtime.for_work("feat_034_006")


def test_absent_baseline_and_first_materialization_fence(tmp_path, monkeypatch):
    from cascade.workspace.errors import WorkspaceError

    work, lineage = "feat_034_006", "epic:epic_034"
    project, reviews, design, head = _reviewed_no_change(tmp_path, "feature", work, lineage)
    current = reviews.resolve_current(lineage, lineage_revision=head)
    receipt = _receipt(project, work, "feature", lineage, head, design,
                       pointer=current.pointer_id, generation=current.generation)
    runtime = ReconciliationReceiptStore(project)
    legacy = runtime.legacy_path
    assert runtime.for_work(work) == () and not runtime.path.exists()
    original = runtime._write

    def concurrent_edit(state, **kwargs):
        legacy.write_text("unproved concurrent bytes")
        original(state, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_write", concurrent_edit)
        with pytest.raises(WorkspaceError, match="unproved legacy"):
            record_reconciliation_receipt(project, receipt, receipt_store=runtime)
    assert legacy.read_text() == "unproved concurrent bytes" and not runtime.path.exists()
    # Explicit operator removal in this isolated test restores absence.
    legacy.unlink()
    record_reconciliation_receipt(project, receipt)
    assert runtime.for_work(work) == (receipt,)
    assert "legacy_baseline" not in json.loads(runtime.path.read_bytes())
    assert not legacy.exists()


def _reviewed_no_change(
    tmp_path: Path, tier: str, work_id: str, lineage: str
) -> tuple[ProjectContext, ArchitectureReviewStore, PinnedArchitectureArtifact, str]:
    root = make_repo(tmp_path)
    parent = None
    if tier in {"feature", "task"}:
        add_doc(root, id="epic_034", title="Architecture", tier="epic", status="active")
        parent = "epic_034"
    if tier == "task":
        add_doc(
            root, id="feat_034_006", title="Scoped design", tier="feature",
            status="active", parent="epic_034",
        )
        parent = "feat_034_006"
    add_doc(
        root, id=work_id, title="Reconciliation", tier=tier, status="active",
        parent=parent,
    )
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    root.joinpath("DESIGN.md").write_text("# Reconciled design\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "add work and architecture")
    head = _git(root, "rev-parse", "HEAD")
    doc_path = next((root / "docs" / f"{tier}s" / "2_active").glob(f"{work_id}_*.md"))
    plan = PinnedDocumentRef(
        project.target.repository_key, "target", doc_path.relative_to(root), head,
        _digest(doc_path.read_bytes()),
    )
    design = PinnedArchitectureArtifact(
        create_architecture_artifact_ref(project, ".", owning_work=work_id),
        _digest(root.joinpath("DESIGN.md").read_bytes()),
    )
    unit = ArchitectureReviewUnit(
        owner_work_id=work_id,
        authorized_owner=f"{tier}-team",
        target_repository_key=project.target_repository_key,
        code_directory=Path("."),
        design_owner_directory=Path("."),
        code_repository_key=project.target.repository_key,
        integration_lineage=lineage,
        documentation_repository_key=project.target_repository_key,
        documentation_repository_role="target",
        documentation_destination_path=Path("."),
        proposed_ancestor_context=None,
        accepted_baseline=ArchitectureBaseline.empty(),
        baseline_pointer_id=None,
        baseline_generation=None,
        rollout_version=1,
        status="staged",
        plan=plan,
        design=design,
        proposed_model=None,
        requirement_citations=("REQ-ROOT-012",),
        decision_citations=("dec_003",),
        view_citations=(),
        affected_work_ids=(work_id,),
        architecture_impact="no_diagram_change",
        impact_reason="The code-only change does not alter the C4 model",
    )
    store = ArchitectureReviewStore(project)
    store.save(unit)
    store.record_review(
        unit.review_unit_id,
        reviewer="architecture-owner",
        decision="reviewed",
        reviewed_at="2026-11-10T12:00:00+00:00",
    )
    store.approve_review_unit(unit.review_unit_id)
    store.accept(unit.review_unit_id, integration_revision=head, expected_generation=None)
    return project, store, design, head


def _receipt(
    project: ProjectContext,
    work_id: str,
    tier: str,
    lineage: str,
    head: str,
    design: PinnedArchitectureArtifact,
    *,
    pointer: str,
    generation: int,
) -> ReconciliationReceipt:
    return ReconciliationReceipt(
        work_id=work_id,
        tier=tier,
        target_repository_key=project.target_repository_key,
        integration_lineage=lineage,
        implementation_revisions=(head,),
        implementation_head=head,
        affected_code_directories=(Path("."),),
        leaf_designs=(ReconciledDesign(design, design),),
        ancestor_designs=(),
        baseline_pointer_id=pointer,
        baseline_generation=generation,
        semantic_artifact_digest=None,
        affected_view_keys=(),
        outcome="no_change",
        no_change_reason="Inspected implementation is code-only; design and C4 views remain accurate.",
    )


def _commit(root: Path, path: str, content: str) -> str:
    root.joinpath(path).write_text(content, encoding="utf-8")
    _git(root, "add", path)
    _git(root, "commit", "-m", f"change {path}")
    return _git(root, "rev-parse", "HEAD")


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return result.stdout.strip()


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
