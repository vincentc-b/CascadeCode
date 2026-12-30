"""Thin lifecycle adapter for the revision-bound architecture review gate."""

from __future__ import annotations

from pathlib import Path

from cascade.board.context import get_project_context
from cascade.workspace.architecture_review import (
    ArchitectureReviewStore,
    ReviewApprovalContext,
    ReviewGateBoundary,
    ReviewGateResult,
    validate_review_gate,
)
from cascade.workspace.types import ProjectContext


def require_lifecycle_review_gate(
    work_id: str,
    boundary: ReviewGateBoundary,
    *,
    root: Path,
    approval_context: ReviewApprovalContext | None = None,
) -> ReviewGateResult:
    """Resolve repository roles and apply scoped comment/affected-work holds."""

    from cascade.scoped_change_holds import (
        ScopedChangeHoldError,
        require_no_scoped_change_hold,
    )
    from cascade.workspace.architecture_review import ArchitectureProposalError

    # Approval is the path that creates the refreshed evidence needed to
    # release changed work. It is intentionally not itself a held boundary.
    if boundary != "approval":
        try:
            require_no_scoped_change_hold(work_id, boundary, root=root)
        except ScopedChangeHoldError as exc:
            raise ArchitectureProposalError(
                exc.code, str(exc).partition(": ")[2]
            ) from exc

    project = get_project_context() or ProjectContext.colocated(root)
    store = ArchitectureReviewStore(project)
    if (
        boundary == "approval"
        and approval_context is None
        and (store.gate_rollout_version() or store.gate_policy_version(work_id) or 0) > 0
    ):
        raise ArchitectureProposalError(
            "stale_review_context",
            "approval requires the exact architecture review tuple displayed by the page",
        )
    affected = {work_id}
    for unit in store.units_affecting(work_id):
        affected.update(unit.affected_work_ids)
    from cascade.comments.gate import blocking_threads_for_many
    from cascade.workspace.blocking_scope import affected_blocking_threads

    gates = blocking_threads_for_many(affected, root=root)
    blocked = tuple(item for item, result in gates.items() if result.blocked)
    semantic_blockers = affected_blocking_threads(
        work_id, boundary, root=root, store=store
    )
    # Human approval covers the plan. Its descendants change together on
    # the Feature branch and are reviewed together in the PR. Explicit human
    # holds still apply, but an evolving design cannot freeze implementation.
    if boundary != "approval" and work_id.startswith(("task_", "feat_")):
        if semantic_blockers or (blocked and boundary != "integration"):
            raise ArchitectureProposalError(
                "review_required", "Resolve open blocking review threads for "
                + ", ".join([*blocked, *(item.thread_id for item in semantic_blockers)])
            )
        return ReviewGateResult(work_id, boundary, "feature_review", 0, None, None)
    result = validate_review_gate(
        project,
        work_id=work_id,
        boundary=boundary,
        store=store,
        blocking_work_ids=blocked,
        semantic_blockers=semantic_blockers,
        approval_context=approval_context,
    )
    if boundary == "closeout" and result.rollout_version > 0:
        from cascade.workspace.reconciliation import validate_reconciliation_closeout

        tier = _work_tier(work_id, project)
        validate_reconciliation_closeout(project, work_id, tier, review_store=store)
    return result


def _work_tier(work_id: str, project: ProjectContext):
    from cascade.workspace.doc_root import read_doc_resolved

    tier = read_doc_resolved(work_id, root=project.tracking.root).meta.tier
    if tier not in {"task", "feature", "epic"}:
        raise ValueError(f"unsupported closeout tier: {tier}")
    return tier


__all__ = ["require_lifecycle_review_gate"]
