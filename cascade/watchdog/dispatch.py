"""Dispatch law. Planning graphs do not call move_doc; this module does."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import time

from cascade.board.context import resolve_root
from cascade.board.gitutil import head_sha
from cascade.board.paths import column_dir
from cascade.board.gitutil import commit_paths, has_git
from cascade.board.store import move_doc, read_doc, save_doc, write_doc
from cascade.board.types import BoardIndex, WorkMeta
from cascade.dependency_evaluation import evaluate_dependencies
from cascade.agent.discovery.inventory import get_provider_inventory
from cascade.agent.capability_contract import EffectiveSelectionBatch
from cascade.agent.preflight import (
    ProviderCapabilityBatchPreflight,
)
from cascade.agent.execution_preflight import record_failed_provider_action
from cascade.agent.flex_continuation_contract import ActionKind
from cascade.agent.selection_preflight import RuntimeSelection, evaluate_work_selection
from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    ActivationSelection,
    activation_selection_fingerprint,
)
from cascade.agent.selection_admission import (
    SelectionAdmissionError,
    admit_work_selection,
)
from cascade.board.parse import parse_doc
from cascade.epic.activation import (
    _drop_stale_copies,
    activate_epic_on_worktree,
    prepare_epic_checkout,
)
from cascade.planning_action_dependencies import evaluate_action_dependencies
from cascade.watchdog.config import task_parallelism
from cascade.watchdog.events import append_event
from cascade.watchdog.hooks import invoke_boot
from cascade.watchdog.lock import process_lock
from cascade.watchdog.skills import (
    SkillPathError,
    effective_skill_paths,
    rewrite_skills_section,
)
from cascade.watchdog.types import DispatchResult, Event, Principal
from cascade.workspace.backlog_snapshot import (
    bind_snapshot_revision,
    resolve_validated_epic_activation_sha,
    snapshot_root,
)
from cascade.workspace.integration_worktree import (
    CheckoutHistoryRefused,
    automated_product_checkout,
    create_integration_worktree,
    doc_filesystem_root,
    get_integration_worktree,
    git_root_for_path,
    integration_branch,
    merged_board,
    refresh_merged_board,
    resume_unstarted_epic_worktree,
    unregister_missing_integration_worktree,
)

_OPEN = {"backlog", "ready_to_plan"}


def activate_epic(
    work_id: str,
    by: Principal,
    *,
    root: Path | None = None,
    accepted_selection: ActivationSelection | None = None,
    expected_document_revision: str | None = None,
) -> DispatchResult:
    """Human-only epic activation. Success lands the file in 2_active with status active."""

    repo = resolve_root(root)
    with process_lock:
        result = _activate_epic(
            work_id,
            by,
            repo,
            accepted_selection=accepted_selection,
            expected_document_revision=expected_document_revision,
        )
    return _boot_after(result, "epic", work_id, by, repo)


def dispatch_feature(
    work_id: str,
    by: Principal,
    *,
    root: Path | None = None,
    expected_parent: str | None = None,
) -> DispatchResult:
    """Human or Boss starts feature planning. Success status is active, not ready_to_plan."""

    repo = resolve_root(root)
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=repo):
        if by in ("human", "boss") and (refusal := _supersession_refusal(work_id, repo)):
            return refusal
        attempt_evidence: dict[str, object] = {}
        result = _dispatch_feature(
            work_id,
            by,
            repo,
            expected_parent=expected_parent,
            attempt_evidence=attempt_evidence,
        )
        board = attempt_evidence.get("board")
        if not isinstance(board, BoardIndex):
            try:
                board = merged_board(repo)
            except Exception:
                board = BoardIndex(by_id={})
        meta = attempt_evidence.get("meta")
        from cascade.feature.readiness_evidence import record_feature_dispatch_result

        # A replay after activation must not erase the original admission.
        if (
            result.reason == "bad_state"
            and isinstance(meta, WorkMeta)
            and meta.tier == "feature"
            and meta.status == "active"
        ):
            return result
        record_feature_dispatch_result(
            work_id,
            root=repo,
            board=board,
            meta=meta if isinstance(meta, WorkMeta) else None,
            result=result,
            provider_preflight=attempt_evidence.get("provider_preflight"),
        )
    return _boot_after(result, "feature", work_id, by, repo)


def dispatch_task(
    work_id: str,
    by: Principal,
    skills: list[Path] | None = None,
    *,
    root: Path | None = None,
    expected_parent: str | None = None,
    retry_attempt: int | None = None,
) -> DispatchResult:
    """Human or Boss starts a task when dependencies are done and a slot is free.

    A `blocked` task already in `2_active` is the legal restart. `skills is not None`
    replaces the skill list on the same write as the transition to `active`.
    Over cap: the file stays put and no TaskDispatched event is written.
    """

    repo = resolve_root(root)
    from cascade.task.execution import journey_observations_enabled

    observe_journey = journey_observations_enabled()
    observation_started = time.monotonic() if observe_journey else None
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=repo):
        if by in ("human", "boss") and (refusal := _supersession_refusal(work_id, repo)):
            result = refusal
        else:
            result = _dispatch_task(
                work_id, by, skills, repo, expected_parent=expected_parent,
                retry_attempt=retry_attempt,
            )
        if result.ok:
            from cascade.task.execution import _read, _write

            records = _read(repo)
            row = records.get(work_id, {})
            for revision in row.get("contract_revisions", []):
                revision["consumed"] = True
            if row:
                records[work_id] = row
                _write(repo, records)
    if observation_started is not None:
        from cascade.task.execution import record_dispatch_observation

        record_dispatch_observation(
            work_id, root=repo,
            elapsed_seconds=time.monotonic() - observation_started,
            eligible=result.ok, reason=result.reason,
        )
    return _boot_after(result, "task", work_id, by, repo)



def _supersession_refusal(work_id: str, root: Path) -> DispatchResult | None:
    from cascade.board.errors import SchemaError
    from cascade.board.supersession import read_supersession_admission
    from cascade.board.work_ids import tier_of_work_id

    try:
        tier = tier_of_work_id(work_id)
    except SchemaError:
        return None
    if tier not in {"feature", "task"}:
        return None
    try:
        admission = read_supersession_admission(work_id, root=root)
    except (OSError, ValueError, SchemaError) as exc:
        return _fail("supersession_evidence_unavailable", detail=str(exc))
    if admission is not None:
        return _fail("child_supersession_admitted", detail=admission.request_id)
    return None

def _boot_after(
    result: DispatchResult,
    tier: str,
    work_id: str,
    by: Principal,
    root: Path,
) -> DispatchResult:
    """Boot runs after the process lock is released so a hook can tick without deadlock."""

    if result.ok:
        from cascade.provider_recovery_replay import record_canonical_replay_transition

        if not record_canonical_replay_transition(result, work_id=work_id, root=root):
            return result
        if tier == "task":
            from cascade.task.execution import mark_queued

            mark_queued(work_id, root=root)
        invoke_boot(tier, work_id)
        from cascade.workspace.kickoff import kickoff_turn
        from cascade.workspace.types import KickoffReason
        from cascade.provider_recovery_replay import kickoff_receipt

        kind = "activate" if tier == "epic" else "dispatch"
        continuation = kickoff_receipt(work_id, root)
        kickoff_turn(
            KickoffReason(
                kind=kind,  # type: ignore[arg-type]
                work_id=work_id,
                by=by,  # type: ignore[arg-type]
                root=root,
                continuation_receipt_id=(continuation[0] if continuation else None),
                continuation_handoff_id=(continuation[1] if continuation else None),
            )
        )
    return result


def _activate_epic(
    work_id: str,
    by: str,
    root: Path,
    *,
    accepted_selection: ActivationSelection | None = None,
    expected_document_revision: str | None = None,
) -> DispatchResult:
    if by != "human":
        return _fail("unauthorized")
    board = refresh_merged_board(root)
    meta = board.by_id.get(work_id)
    if meta is None:
        return _fail("not_found")
    if meta.tier != "epic" or meta.status not in _OPEN:
        return _fail("bad_state")
    # A reviewed retry is a new planning run.  It must not attach to children
    # that belong to the archived run (or to a partially restored board).
    if any(
        candidate.parent == work_id and candidate.status != "backlog"
        for candidate in board.by_id.values()
    ):
        return _fail("existing_child_work")
    from cascade.epic.return_graph import read_manifest, reactivate_graph

    returned_manifest = read_manifest(root, work_id)
    returning = (
        returned_manifest is not None and returned_manifest["state"] == "returned"
    )
    existing = get_integration_worktree(root, "epic", work_id)
    if not returning and existing is not None:
        if unregister_missing_integration_worktree(
            "epic", work_id, trunk=root, require_missing_branch=True
        ):
            existing = None
        elif (
            returned_manifest is not None
            or meta.plan_approved_at is not None
            or meta.children
            or any(candidate.parent == work_id for candidate in board.by_id.values())
            or not _unstarted_epic(work_id, root)
        ):
            return _existing_activation_refusal()
    if not _deps_met(board, meta, root=root):
        return _fail("unmet_deps")
    snapshot_candidate = None
    if accepted_selection is not None:
        from cascade.workspace.doc_root import read_doc_resolved

        candidate_doc = bind_snapshot_revision(
            read_doc_resolved(work_id, root=root), trunk=root
        )
        if (
            accepted_selection.selection_fingerprint
            and accepted_selection.selection_fingerprint != activation_selection_fingerprint(
                accepted_selection.provider,
                accepted_selection.models,
                accepted_selection.reasoning,
                accepted_selection.flex_mode,
            )
        ):
            raise ActivationReadinessError(
                "malformed_selection", "The activation selection fingerprint is invalid"
            )
        from cascade.board.context import resolve_tracking_root
        if (
            not returning
            and automated_product_checkout(root)
            and has_git(root)
            and resolve_tracking_root(root) == root.resolve()
            and not candidate_doc.meta.path.resolve().is_relative_to(snapshot_root(root))
        ):
            from cascade.epic.activation import committed_lifecycle_input
            committed_lifecycle_input(work_id, root)
        candidate_doc.meta = _meta_with_activation_selection(
            candidate_doc.meta, accepted_selection
        )
        try:
            admit_work_selection(
                candidate_doc,
                root=root,
                inventory=get_provider_inventory(),
                action="epic_activation",
                expected_revision=expected_document_revision
                or accepted_selection.document_revision,
            )
        except SelectionAdmissionError as exc:
            raise ActivationReadinessError(
                "selection_not_admitted",
                str(exc),
                roles=exc.result.affected_roles,
                admission=exc,
            ) from exc
        if candidate_doc.meta.path.resolve().is_relative_to(snapshot_root(root)) or (
            not returning and has_git(root) and automated_product_checkout(root)
            and resolve_tracking_root(root) == root.resolve()
        ):
            snapshot_candidate = candidate_doc
    else:
        from cascade.board.context import resolve_tracking_root
        if (
            not returning and has_git(root) and automated_product_checkout(root)
            and resolve_tracking_root(root) == root.resolve()
            and not meta.path.resolve().is_relative_to(snapshot_root(root))
        ):
            from cascade.epic.activation import committed_lifecycle_input
            committed_lifecycle_input(work_id, root)
        if refusal := _provider_preflight_refusal(meta, by=by, root=root):
            return refusal
    if returning:
        if accepted_selection is not None:
            _persist_activation_selection(
                work_id,
                accepted_selection,
                expected_document_revision=expected_document_revision,
                root=root,
            )
        reactivate_graph(work_id, root=root)
        run_id = _begin_epic_activation_run(work_id, root)
        event = _emit(
            root,
            work_id,
            "EpicActivated",
            {"epic_id": work_id, "by": by, "run_id": run_id},
        )
        return DispatchResult(ok=True, reason=None, event=event)
    if not has_git(root):
        if accepted_selection is not None:
            _persist_activation_selection(
                work_id,
                accepted_selection,
                expected_document_revision=expected_document_revision,
                root=root,
            )
        move_doc(work_id, "active", root=root)
        run_id = _begin_epic_activation_run(work_id, root)
        event = _emit(
            root,
            work_id,
            "EpicActivated",
            {"epic_id": work_id, "by": by, "run_id": run_id},
        )
        return DispatchResult(ok=True, reason=None, event=event)
    base_sha = resolve_validated_epic_activation_sha(work_id, trunk=root)
    if base_sha is None:
        return _fail("brief_not_on_trunk")
    if head_sha(root) is None:
        return _fail("bad_state")
    if accepted_selection is not None and snapshot_candidate is None:
        _persist_activation_selection(
            work_id,
            accepted_selection,
            expected_document_revision=expected_document_revision,
            root=root,
        )
        # The concrete selection commit is the live checkout authority in a
        # colocated repository. Split projects retain their validated product
        # base while routing the document write to the tracking repository.
        persisted_base_sha = resolve_validated_epic_activation_sha(work_id, trunk=root)
        if persisted_base_sha is None:
            return _fail("brief_not_on_trunk")
        base_sha = persisted_base_sha
    if snapshot_candidate is not None and not snapshot_candidate.meta.path.resolve().is_relative_to(snapshot_root(root)):
        from cascade.board.store import read_doc_in_worktree
        from cascade.board.gitutil import read_blob
        committed = read_doc_in_worktree(work_id, root, rev=base_sha)
        relative = committed.meta.path.relative_to(root).as_posix()
        # Compare the entire admitted source file, not just the rendered body.
        if read_blob(root, base_sha, relative) != snapshot_candidate.meta.path.read_text(encoding="utf-8"):
            raise ActivationReadinessError(
                "stale_document_revision", "Commit or reconcile the edited Epic brief before activation"
            )
        snapshot_candidate.meta = _meta_with_activation_selection(committed.meta, accepted_selection)
        snapshot_candidate.sha = base_sha
    if snapshot_candidate is not None and snapshot_candidate.sha != base_sha:
        raise ActivationReadinessError(
            "stale_document_revision", "The Epic document changed; refresh and confirm again"
        )
    branch = integration_branch("epic", work_id)
    if existing is not None:
        epic_wt = resume_unstarted_epic_worktree(
            existing,
            trunk=root,
            base_sha=base_sha,
            prepare=prepare_epic_checkout,
        )
        if epic_wt is None:
            return _existing_activation_refusal()
    else:
        epic_wt = create_integration_worktree(
            "epic",
            work_id,
            branch=branch,
            base_ref=base_sha,
            trunk=root,
            prepare=prepare_epic_checkout,
        )
    activate_epic_on_worktree(
        work_id, trunk=root, epic_wt=epic_wt, snapshot_candidate=snapshot_candidate
    )
    run_id = _begin_epic_activation_run(work_id, root)
    event = _emit(
        root, work_id, "EpicActivated", {"epic_id": work_id, "by": by, "run_id": run_id}
    )
    return DispatchResult(ok=True, reason=None, event=event)


def _meta_with_activation_selection(
    meta: WorkMeta, selection: ActivationSelection
) -> WorkMeta:
    """Project accepted authority without mutating the scanned board object."""

    from dataclasses import replace

    fingerprint = activation_selection_fingerprint(
        selection.provider, selection.models, selection.reasoning, selection.flex_mode
    )
    return replace(
        meta,
        provider=selection.provider,
        models=dict(selection.models),
        reasoning=dict(selection.reasoning) or None,
        flex_mode=selection.flex_mode,
        accepted_selection={
            "schema": 1,
            "provider": selection.provider,
            "models": dict(selection.models),
            "reasoning": dict(selection.reasoning),
            "flex_mode": selection.flex_mode,
            "document_revision": selection.document_revision,
            "inventory_identity": selection.inventory_identity,
            "configuration_identity": selection.configuration_identity,
            "selection_fingerprint": fingerprint,
        },
    )


def _persist_activation_selection(
    work_id: str,
    selection: ActivationSelection,
    *,
    expected_document_revision: str | None,
    root: Path,
) -> None:
    """Commit exact accepted authority before any activation side effect.

    The lifecycle process lock held by ``activate_epic`` makes the revision
    comparison, write, and subsequent activation authorization one ordered
    transaction. An exact already-persisted selection is an idempotent retry;
    any other revision drift fails closed.
    """

    doc = read_doc(work_id, root=root)
    expected = expected_document_revision or selection.document_revision
    fingerprint = activation_selection_fingerprint(
        selection.provider,
        selection.models,
        selection.reasoning,
        selection.flex_mode,
    )
    if (
        selection.selection_fingerprint
        and selection.selection_fingerprint != fingerprint
    ):
        raise ActivationReadinessError(
            "malformed_selection", "The activation selection fingerprint is invalid"
        )
    current = activation_selection_fingerprint(
        doc.meta.provider or "codex",
        dict(doc.meta.models or {}),
        dict(doc.meta.reasoning or {}),
        bool(doc.meta.flex_mode),
    )
    if expected is not None and doc.sha != expected:
        if current == fingerprint:
            return
        raise ActivationReadinessError(
            "stale_document_revision",
            "The Epic document changed; refresh and confirm again",
        )
    if current == fingerprint and doc.meta.accepted_selection is not None:
        return
    doc.meta = _meta_with_activation_selection(doc.meta, selection)
    write_doc(doc, root=root)


def _existing_activation_refusal() -> DispatchResult:
    return _fail(
        "existing_activation_run",
        detail=(
            "An existing Epic checkout has activation history or cannot be proven clean "
            "and contained in the approved trunk. Its work was preserved."
        ),
    )


def _unstarted_epic(work_id: str, root: Path) -> bool:
    """Check durable evidence before reusing a provisioned backlog checkout."""
    from cascade.epic.checkpoint import checkpoint_path
    from cascade.watchdog.events import read_events
    from cascade.board.context import get_project_context

    project = get_project_context()
    if (
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
    ):
        return False
    checkpoint = checkpoint_path(work_id, root=root)
    if checkpoint.exists() or (checkpoint.parent / "archive" / work_id).exists():
        return False
    events, _ = read_events(work_id, 0, root=root)
    return not any(event.type == "EpicActivated" for event in events)


def _begin_epic_activation_run(work_id: str, root: Path) -> str:
    """Archive the prior graph state before the new activation boot resolves pins."""

    from cascade.epic.checkpoint import begin_activation_run
    from cascade.epic.graph import clear_epic_graph_session

    clear_epic_graph_session(work_id, root=root)
    return begin_activation_run(work_id, root=root)


def _dispatch_feature(
    work_id: str,
    by: str,
    root: Path,
    *,
    expected_parent: str | None = None,
    attempt_evidence: dict[str, object] | None = None,
) -> DispatchResult:
    if by not in ("human", "boss"):
        return _fail("unauthorized")
    dependency_evidence = evaluate_action_dependencies(work_id, root=root)
    if dependency_evidence.owner is None:
        if dependency_evidence.board is not None:
            return _fail("not_found")
        return _fail("dependency_status_unavailable")
    assert dependency_evidence.board is not None
    board = dependency_evidence.board
    meta = dependency_evidence.owner
    if attempt_evidence is not None:
        attempt_evidence["board"] = board
        if meta is not None:
            attempt_evidence["meta"] = meta
    if meta is None:
        return _fail("not_found")
    if meta.tier != "feature" or meta.status not in _OPEN:
        return _fail("bad_state")
    if not meta.parent:
        return _fail("bad_state")
    if expected_parent is not None and meta.parent != expected_parent:
        return _fail("feature_parent_changed")
    if dependency_evidence.outcome != "satisfied":
        return _fail(dependency_evidence.outcome)
    from cascade.feature.readiness import (
        compute_feature_readiness,
        dispatch_refusal_from_readiness,
    )
    from cascade.feature.readiness_evidence import approval_evidence

    approval_state, _approval_revision = approval_evidence(meta, root=root)
    readiness = compute_feature_readiness(
        work_id,
        root=root,
        board=board,
        approval_state=approval_state,
        bounded_dispatch_base=False,
    )
    if readiness is None:
        return _fail("not_found")
    if reason := dispatch_refusal_from_readiness(readiness):
        return _fail(reason)
    if refusal := _provider_preflight_refusal(
        meta, by=by, root=root, evidence=attempt_evidence
    ):
        return refusal
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.workspace.architecture_review import ArchitectureProposalError

    try:
        require_lifecycle_review_gate(work_id, "dispatch", root=root)
    except ArchitectureProposalError as exc:
        return _fail(exc.code, detail=str(exc))

    from cascade.stacked_dispatch import ensure_feature_dispatch_selection

    dispatch_plan = ensure_feature_dispatch_selection(work_id, meta, board, root=root)
    if not dispatch_plan.ok:
        return _fail(dispatch_plan.reason or "bad_state", detail=dispatch_plan.detail)
    assert dispatch_plan.selection is not None

    if not has_git(root):
        move_doc(work_id, "active", root=root)
        event = _emit(
            root,
            work_id,
            "FeatureReadyToPlan",
            {"id": work_id, "feature_id": work_id, "by": by},
        )
        return DispatchResult(ok=True, reason=None, event=event)

    epic_id = meta.parent
    epic_wt = get_integration_worktree(root, "epic", epic_id)
    if epic_wt is None:
        return _fail("bad_state")
    base_ref = dispatch_plan.selection.base_branch
    if head_sha(root) is None:
        return _fail("bad_state")

    # The dependency evaluation selected the exact dispatchable copy. Resolve
    # its checkout before registering the destination: activation can retain a
    # backlog copy outside the Epic checkout, and once the Feature worktree is
    # registered it becomes authoritative before relocation has populated it.
    source_root = git_root_for_path(meta.path)
    feat_branch = integration_branch("feature", work_id)
    feat_wt = create_integration_worktree(
        "feature",
        work_id,
        branch=feat_branch,
        base_ref=base_ref,
        trunk=root,
    )

    from cascade.board.context import get_project_context

    project = get_project_context()
    if (
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
        and root.resolve() == project.target.root.resolve()
    ):
        # The product worktree owns implementation history; the tracking
        # checkout remains the sole planning-document mutation owner.
        move_doc(work_id, "active", root=root)
        live = read_doc(work_id, root=root)
        live.meta.integration_branch = feat_wt.branch
        live.meta.integration_worktree = feat_wt.path.relative_to(
            root.resolve()
        ).as_posix()
        write_doc(live, root=root)
    else:
        _relocate_active(
            work_id,
            source_root=source_root,
            dest_root=feat_wt.path,
            trunk=root,
        )

    event = _emit(
        root,
        work_id,
        "FeatureReadyToPlan",
        {"id": work_id, "feature_id": work_id, "by": by},
    )
    return DispatchResult(ok=True, reason=None, event=event)


def _dispatch_task(
    work_id: str,
    by: str,
    skills: list[Path] | None,
    root: Path,
    *,
    expected_parent: str | None = None,
    retry_attempt: int | None = None,
) -> DispatchResult:
    if by not in ("human", "boss"):
        return _fail("unauthorized")
    if isinstance(skills, (str, Path)):
        raise TypeError("skills must be a list of paths or None")
    dependency_evidence = evaluate_action_dependencies(work_id, root=root)
    if dependency_evidence.owner is None:
        if dependency_evidence.board is not None:
            return _fail("not_found")
        return _fail("dependency_status_unavailable")
    assert dependency_evidence.board is not None
    board = dependency_evidence.board
    meta = dependency_evidence.owner
    if meta is None:
        return _fail("not_found")
    if expected_parent is not None and meta.parent != expected_parent:
        return _fail("task_parent_changed")
    # A competing UI request may already have claimed the blocked attempt.
    if retry_attempt is not None and meta.status != "blocked":
        return _fail("not_retryable")
    if not _task_can_start(meta):
        return _fail("bad_state")
    from cascade.task.execution import execution_lease_is_live

    if execution_lease_is_live(work_id, root=root):
        return _fail("execution_owner_live")
    if meta.status == "blocked":
        from cascade.task.execution import execution_view
        from cascade.feature.recovery import recovery_status
        from cascade.task_rollup import pending_task_merges, queued_delivery_evidence

        execution = execution_view(work_id, root=root) or {}

        if work_id in pending_task_merges(root) and queued_delivery_evidence(work_id, root=root):
            return _fail(
                "bad_state",
                detail=f"{meta.parent}: reconcile queued delivery for {work_id} before retrying execution",
            )
        if retry_attempt is not None and int(execution.get("attempt") or 0) != retry_attempt:
            return _fail("not_retryable")
        if (
            execution.get("phase") == "terminal"
            and recovery_status(work_id, feature_id=meta.parent, root=root)["action"]
            != "retry"
        ):
            return _fail("task_contract_revision_required")
    from cascade.task.guard import contract_scope_blocker
    from cascade.workspace.doc_root import read_doc_resolved

    scope_blocker = contract_scope_blocker(read_doc_resolved(work_id, root=root).body)
    if scope_blocker:
        _emit(
            root,
            meta.parent or work_id,
            "TaskScopeBlocked",
            {"task_id": work_id, **scope_blocker},
        )
        return _fail("task_scope_denied")
    if not meta.parent:
        return _fail("bad_state")
    parent = board.by_id.get(meta.parent)
    if parent is None:
        return _fail("bad_state")
    from cascade.cancellation_feedback import cancellation_dispatch_gated

    if cancellation_dispatch_gated(parent, board=board, root=root, dispatch_id=meta.id):
        return _fail("parent_cancellation_pending")
    if dependency_evidence.outcome != "satisfied":
        return _fail(dependency_evidence.outcome)
    if _dependency_review_pending(board, meta, root=root):
        return _fail("feature_awaiting_merge")
    if _active_task_count(board, root=root) >= task_parallelism(root):
        return _fail("cap")
    from cascade.comments.gate import refusal_if_blocked

    if blocked := refusal_if_blocked(work_id, root=root):
        return _fail(blocked)
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.workspace.architecture_review import ArchitectureProposalError, require_planning_architecture
    from cascade.workspace.errors import WorkspaceError

    try:
        require_planning_architecture(parent.id, root=root)
        require_lifecycle_review_gate(work_id, "dispatch", root=root)
    except ArchitectureProposalError as exc:
        if exc.code in {"architecture_proposal_missing", "architecture_proposal_stale",
                        "artifact_changed", "architecture_publication_pending"}:
            _record_task_planning_wait(meta, parent, board, exc.code, str(exc), root=root)
        return _fail(exc.code, detail=str(exc))
    except WorkspaceError as exc:
        return _fail("architecture_evidence_unavailable", detail=str(exc))

    from cascade.feature.repair import current_feature_repair_record, repair_task_authorized
    from cascade.feature.readiness_evidence import approval_evidence

    # A current ordinary receipt cannot substitute for lost repair authority.
    # Retain the marker as a refusal signal even if the action ledger is lost.
    repair = current_feature_repair_record(parent.id, root=root)
    repair_required = (repair is not None and repair.get("repair_route") == "open_review") or (
        "<!-- cascade-feature-repair:" in read_doc_resolved(parent.id, root=root).body
    )
    if parent.approved_at is not None or repair_required:
        approval_state, _ = approval_evidence(parent, root=root)
        if (repair_required or approval_state != "current") and not repair_task_authorized(meta, parent, root=root):
            reason = {
                "stale": "feature_approval_stale",
                "unknown": "feature_approval_unavailable",
                "current": "feature_repair_authority_unavailable",
            }[approval_state]
            detail = "Review and renew the current Feature scope approval before dispatch."
            if repair_required:
                detail = (
                    "Restore the saved Feature approval receipt and current repair authority. "
                    "Renew approval when the governing scope has changed."
                )
            _record_task_planning_wait(meta, parent, board, reason, detail, root=root)
            return _fail(reason, detail=detail)

    # Provider capability is intentionally the last read-only admission check.
    # Architecture and scope waits are durable and can span many supervisor
    # sweeps; re-running provider discovery while either wait is unchanged
    # spends work without making this Task any more eligible.
    if refusal := _provider_preflight_refusal(meta, by=by, root=root):
        return refusal

    if not has_git(root):
        move_doc(work_id, "active", root=root)
        event = _emit(
            root,
            work_id,
            "TaskDispatched",
            {
                "id": work_id,
                "task_id": work_id,
                "feature_id": meta.parent,
                "by": by,
                "skills": [],
            },
        )
        return DispatchResult(ok=True, reason=None, event=event)

    feat_id = meta.parent
    feat_wt = get_integration_worktree(root, "feature", feat_id)
    if feat_wt is None:
        return _fail("bad_state")

    # A new contract cannot authorize overwriting evidence from an old run.
    # Preserve dirty work for the owning team's scoped recovery operation.
    task_wt = get_integration_worktree(root, "task", work_id)
    if task_wt is not None and task_wt.path.is_dir():
        import subprocess

        branch = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=task_wt.path,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        if branch != integration_branch("task", work_id):
            return _fail(
                "task_worktree_branch_mismatch",
                detail=f"{meta.parent}: restore task/{work_id} at {task_wt.path} before retry",
            )
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=task_wt.path,
            capture_output=True,
            text=True,
            check=True,
        )
        if status.stdout.strip():
            from cascade.task.git_tools import _assert_commit_paths_allowed
            from cascade.task.guard import TaskToolDenied

            try:
                _assert_commit_paths_allowed(work_id, task_wt.path, board_root=root)
            except TaskToolDenied as exc:
                _emit(
                    root,
                    meta.parent,
                    "TaskScopeBlocked",
                    {
                        "task_id": work_id,
                        "reason": "task_worktree_scope_denied",
                        "detail": str(exc),
                        "next_step": "Preserved work includes protected paths. The owning planning team must resolve those paths before Task retry.",
                    },
                )
                return _fail("task_worktree_scope_denied")
            _emit(
                root,
                work_id,
                "TaskWorkspacePreserved",
                {
                    "task_id": work_id,
                    "instruction": "Resume the existing scoped changes; commit them before final validation. No work was discarded.",
                },
            )

    chosen = list(meta.skills) if skills is None else [Path(item) for item in skills]
    try:
        skill_paths = effective_skill_paths(feat_wt.path, chosen)
    except SkillPathError as exc:
        return _fail("bad_state", detail=f"skill_path_error: {exc}")

    # A Feature Team commonly mints several Tasks while it continues editing
    # the Feature plan.  The revision captured at mint time is therefore only
    # a draft pin.  Refresh it immediately before cutting the execution branch
    # so a not-yet-started Task cannot fail merely because a sibling was added
    # or the parent plan was clarified.
    task_source_root = git_root_for_path(meta.path)
    meta = _refresh_task_parent_pin(
        work_id,
        feat_id,
        source_root=task_source_root,
        feature_root=feat_wt.path,
    )

    task_source_root = git_root_for_path(meta.path)
    feat_branch = integration_branch("feature", feat_id)
    from cascade.task.worktree import create_task_worktree

    try:
        create_task_worktree(
            work_id,
            root=root,
            parent_rev=meta.parent_rev,
            skills=skill_paths,
            base_ref=feat_branch,
        )
    except CheckoutHistoryRefused as exc:
        # A verified approval may have replaced a prior wait. Keep the actual
        # admission refusal visible and let the supervisor serve other Tasks.
        reason = "task_checkout_history_refused"
        detail = "Task checkout failed board validation. " + exc.detail.replace(str(root) + "/", "")[:1000]
        _record_task_planning_wait(meta, parent, board, reason, detail, root=root)
        return _fail(reason, detail=detail)

    feature_root = feat_wt.path
    _place_task_active(
        feature_root,
        work_id,
        None if skills is None else skill_paths,
        source_root=task_source_root,
        trunk=root,
    )
    event = _emit(
        root,
        work_id,
        "TaskDispatched",
        {
            "id": work_id,
            "task_id": work_id,
            "feature_id": feat_id,
            "by": by,
            "skills": skill_paths,
            "parent_rev": meta.parent_rev,
            "instruction": (
                "Read the Task and pinned Feature plans, implement the scoped change, "
                "run the relevant tests, and leave a deliverable commit on the Task branch. "
                "A finished turn with only board lifecycle changes fails closed."
            ),
        },
    )
    return DispatchResult(ok=True, reason=None, event=event)


def _record_task_planning_wait(
    task: WorkMeta, parent: WorkMeta, board: BoardIndex, reason: str, detail: str, *, root: Path
) -> None:
    """Persist an observable pre-dispatch refusal and route one material refresh."""
    from cascade.feature.readiness_evidence import digest, _revision
    from cascade.task.execution import _read, _write
    from cascade.watchdog.events import read_events

    plan = read_doc(parent.id, root=root)
    architecture_facts = {
        "feature_id": parent.id,
        "plan_revision": plan.sha,
        "plan_digest": _revision(plan),
        "completed_children": sorted(child.id for child in board.by_id.values()
                                     if child.parent == parent.id and child.status == "completed"),
    }
    architecture_generation = digest(architecture_facts)
    facts = {**architecture_facts, "reason": reason}
    if reason == "task_checkout_history_refused":
        facts["checkout_error"] = digest(detail)
    generation = digest(facts)
    records = _read(root)
    record = records.get(task.id, {})
    previous = record.get("dispatch_blocker", {})
    if previous.get("generation") == generation:
        return
    observed_at = datetime.now(timezone.utc).isoformat()
    operator_wait = reason.startswith("feature_approval_") or reason == "task_checkout_history_refused"
    blocker = {
        **facts,
        "task_id": task.id,
        "generation": generation,
        "detail": detail,
        "accountable_role": "operator" if operator_wait else "feature_architect",
        "observed_at": observed_at,
        "first_observed_at": (
            previous.get("first_observed_at", observed_at)
            if previous.get("reason") == reason else observed_at
        ),
    }
    # Pending renders and approval waits need no repeated paid team turns.
    # An architecture refusal is durable on the parent's normal queue; the
    # queue cursor and supervisor deliver it again after interruption.
    if reason in {"architecture_proposal_missing", "architecture_proposal_stale", "artifact_changed"}:
        events, _ = read_events(parent.id, 0, root=root)
        if not any(event.type == "TaskPlanningEvidenceRefreshRequested"
                   and (
                       event.payload.get("architecture_generation") == architecture_generation
                       or all(event.payload.get(key) == value
                              for key, value in architecture_facts.items())
                   )
                   for event in events):
            _emit(root, parent.id, "TaskPlanningEvidenceRefreshRequested", {
                **blocker,
                "architecture_generation": architecture_generation,
                "instruction": ("Feature Architect: reconcile accepted Task deliveries and publish "
                                "planning architecture for the current Feature plan. Feature Lead: "
                                "verify the current scope and surface any required operator approval. "
                                "Normal supervisor dispatch will retry when evidence is current."),
            })
    records[task.id] = {**record, "dispatch_blocker": blocker}
    _write(root, records)


def _refresh_task_parent_pin(
    task_id: str,
    feature_id: str,
    *,
    source_root: Path,
    feature_root: Path,
) -> WorkMeta:
    """Commit the live Feature revision onto a Task before its branch is cut."""

    if automated_product_checkout(source_root):
        from cascade.epic.activation import committed_lifecycle_input
        task = committed_lifecycle_input(task_id, source_root)
        task.meta.path = feature_root / "docs/tasks" / task.meta.path.parent.name / task.meta.path.name
        if task.meta.path.exists():
            from cascade.board.errors import GitError
            raise GitError(f"reconcile existing Task destination: {task.meta.path}")
        task.sha = None
        source_root = feature_root
    else:
        task = read_doc(task_id, root=source_root)
    feature = read_doc(feature_id, root=feature_root)
    task.meta.parent_rev = feature.sha
    write_doc(task, root=source_root)
    return read_doc(task_id, root=source_root).meta


def _task_can_start(meta: WorkMeta) -> bool:
    """Backlog/ready_to_plan, or a blocked task already sitting in 2_active."""

    if meta.tier != "task" or not meta.parent:
        return False
    if meta.status in _OPEN:
        return True
    return meta.status == "blocked" and meta.path.parent.name == "2_active"


def _place_task_active(
    board_root: Path,
    work_id: str,
    skill_paths: list[str] | None,
    *,
    source_root: Path | None = None,
    trunk: Path,
) -> None:
    """One write: status active in 2_active, with a skill override applied only here."""

    source_root = source_root or doc_filesystem_root(work_id, trunk=trunk)
    doc = read_doc(work_id, root=source_root)
    previous = doc.meta.path.resolve()
    if skill_paths is not None:
        doc.meta.skills = [Path(item) for item in skill_paths]
        doc.body = rewrite_skills_section(doc.body, skill_paths)
    doc.meta.status = "active"
    from cascade.board.context import get_project_context

    project = get_project_context()
    if (
        project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
        and trunk.resolve() == project.target.root.resolve()
    ):
        doc.meta.path = (
            project.tracking.root / column_dir("task", "active") / previous.name
        ).resolve()
        save_doc(doc, previous_path=previous, root=project.tracking.root)
        return
    doc.meta.path = (
        board_root / column_dir("task", "active") / previous.name
    ).resolve()
    if source_root.resolve() == board_root.resolve():
        save_doc(doc, previous_path=previous, root=board_root)
        return
    _drop_stale_copies(
        work_id,
        tier=doc.meta.tier,
        keep=doc.meta.path,
        board_root=board_root,
    )
    write_doc(doc, root=board_root)
    if previous.exists() and previous != doc.meta.path.resolve() and not automated_product_checkout(source_root):
        previous.unlink()
        if has_git(source_root):
            commit_paths(source_root, [previous], f"docs: relocate {work_id}")


def _deps_met(board: BoardIndex, meta: WorkMeta, *, root: Path) -> bool:
    if not evaluate_dependencies(meta, root=root, board=board).satisfied:
        return False
    return not _dependency_review_pending(board, meta, root=root)


def _dependency_review_pending(
    board: BoardIndex, meta: WorkMeta, *, root: Path
) -> bool:
    """Require current intended-target delivery after lifecycle readiness."""

    feature_ids = [
        dep_id
        for dep_id in meta.depends_on
        if (dep := board.by_id.get(dep_id)) is not None and dep.tier == "feature"
    ]
    if not feature_ids:
        return False
    from cascade.review import (
        feature_delivery_satisfies_integration,
        feature_delivery_views,
    )

    deliveries = feature_delivery_views(feature_ids, root=root)
    return any(
        not feature_delivery_satisfies_integration(deliveries[feature_id])
        for feature_id in feature_ids
    )


def _active_task_count(board: BoardIndex, *, root: Path | None = None) -> int:
    count = 0
    for meta in board.by_id.values():
        if (
            meta.tier == "task"
            and meta.status == "active"
            and meta.path.parent.name == "2_active"
        ):
            if root is not None:
                from cascade.task.execution import execution_view

                execution = execution_view(meta.id, root=root) or {}
                if execution.get("phase") in {
                    "awaiting_merge",
                    "merge_blocked",
                    "terminal",
                }:
                    continue
            count += 1
    return count


def _emit(root: Path, dest: str, event_type: str, payload: dict[str, object]) -> Event:
    event = Event(
        type=event_type,
        ts=datetime.now(timezone.utc),
        payload=payload,
        dest=dest,
    )
    append_event(dest, event, root=root)
    return event


def _provider_preflight_refusal(
    meta: WorkMeta,
    *,
    by: str,
    root: Path,
    evidence: dict[str, object] | None = None,
) -> DispatchResult | None:
    """Check every role the dispatch will start before any durable work begins.

    Resolution is fail closed: incomplete legacy documents are represented as
    safe selection issues rather than silently skipping the gate.
    """

    if meta.tier not in ("epic", "feature", "task"):
        return None
    inventory = get_provider_inventory()
    action_kind = _failed_action_kind(meta, by)
    action = action_kind or f"{meta.tier}_dispatch"
    try:
        doc = parse_doc(meta.path)
        if not _same_dispatch_selection(meta, doc.meta):
            raise ValueError("owning document provenance changed")
    except Exception:
        # The merged board is only an index.  If its selected owning document
        # disappeared or changed before admission, project every resolved role
        # through the shared stale-selection path instead of trusting the copy.
        base = evaluate_work_selection(
            meta,
            root=root,
            inventory=inventory,
            action=action,
        )
        evaluated = evaluate_work_selection(
            meta,
            root=root,
            inventory=inventory,
            action=action,
            runtime_selections=(
                RuntimeSelection(
                    role=item.role,
                    provider="__stale__",
                    model_id="__stale__",
                )
                for item in base.selections.selections
            ),
        )
    else:
        evaluated = evaluate_work_selection(
            doc,
            root=root,
            inventory=inventory,
            action=action,
        )
    result = evaluated.result
    if evidence is not None:
        evidence["provider_preflight"] = result
    if result.supported:
        return None
    if action_kind is not None:
        try:
            record_failed_provider_action(
                meta.id,
                tier=meta.tier,
                action_kind=action_kind,
                result=result,
                root=root,
                original_actor=by,
                replay_arguments={
                    "by": by,
                    **({"feature_id": meta.parent} if meta.parent else {}),
                },
            )
        except ValueError:
            # An incomplete/stale selection is still refused, but cannot mint
            # the concrete identity required by Flex continuation.
            pass
    reason = (
        "provider_preflight_blocked"
        if result.outcome == "blocked"
        else "provider_preflight_unavailable"
    )
    return _fail(reason, preflight=result, selections=evaluated.selections)


def _failed_action_kind(meta: WorkMeta, by: str) -> ActionKind | None:
    """Map only the four continuation adapters; ordinary Task dispatch is out."""

    if meta.tier == "epic":
        return "epic_activation"
    if meta.tier == "feature":
        return "approval_dispatch" if by == "boss" else "feature_dispatch"
    if meta.tier == "task" and meta.status == "blocked":
        return "task_retry"
    if meta.tier == "task" and by == "boss":
        return "approval_dispatch"
    return None


def _same_dispatch_selection(indexed: WorkMeta, owning: WorkMeta) -> bool:
    """Confirm the board snapshot still names the reviewed owning selection."""

    return (
        owning.id == indexed.id
        and owning.tier == indexed.tier
        and owning.path.resolve() == indexed.path.resolve()
        and owning.parent == indexed.parent
        and owning.parent_rev == indexed.parent_rev
        and owning.provider == indexed.provider
        and owning.model == indexed.model
        and owning.models == indexed.models
        and owning.reasoning == indexed.reasoning
        and owning.flex_mode == indexed.flex_mode
    )


def _fail(
    reason: str,
    *,
    preflight: ProviderCapabilityBatchPreflight | None = None,
    selections: EffectiveSelectionBatch | None = None,
    detail: str | None = None,
) -> DispatchResult:
    return DispatchResult(
        ok=False,
        reason=reason,
        event=None,
        preflight=preflight,
        selections=selections,
        detail=detail,
    )


def _relocate_active(
    work_id: str, *, source_root: Path, dest_root: Path, trunk: Path
) -> None:
    """Move a work doc into ``dest_root`` ``2_active`` and drop the prior copy."""

    if automated_product_checkout(source_root):
        from cascade.epic.activation import committed_lifecycle_input
        doc = committed_lifecycle_input(work_id, source_root)
    else:
        doc = read_doc(work_id, root=source_root)
    old_path = doc.meta.path.resolve()
    tier = doc.meta.tier
    if tier == "feature":
        # The source selected for relocation may be a stale copy from an
        # integration branch. Preserve the durable approval from the merged
        # supervisor view in the new active document.
        approved = merged_board(trunk).by_id.get(work_id)
        if approved is not None:
            doc.meta.approved_at = approved.approved_at
    doc.meta.status = "active"
    doc.meta.path = (dest_root / column_dir(tier, "active") / old_path.name).resolve()
    _drop_stale_copies(
        work_id,
        tier=doc.meta.tier,
        keep=doc.meta.path,
        board_root=dest_root,
    )
    write_doc(doc, root=dest_root)
    if old_path.exists() and old_path != doc.meta.path.resolve() and not automated_product_checkout(source_root):
        old_path.unlink()
        if has_git(source_root) and source_root.resolve() != dest_root.resolve():
            commit_paths(source_root, [old_path], f"docs: relocate {work_id}")
