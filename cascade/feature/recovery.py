"""Feature Team recovery tools for its own Task children."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from cascade.board.errors import GitError, NotFound
from cascade.board.types import WorkMeta
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.board.store import read_doc, write_doc
from cascade.feature.registry import register_feature_tool
from cascade.task.supervisor_recovery import (
    RecoveryResult,
    recovery_incident,
    supervisor_recover_task_delivery,
)
from cascade.watchdog.blockage import (
    propagate_direct_report_blockage,
    reconcile_direct_report_blockage,
)
from cascade.watchdog.dispatch import dispatch_task
from cascade.war_room.serialize import dispatch_result_to_dict
from cascade.workspace.integration_worktree import doc_filesystem_root, locate_trunk


class ParentLifecycleMismatchRecovery(TypedDict):
    """Read-only projection of one exact Feature repair request and result."""

    ok: bool
    task_id: str
    feature_id: str
    failure_class: str
    authoritative_generation: str | None
    selected_operation: str
    accountable_owner: str
    admitted_or_requested: bool
    acknowledged: bool
    executed: bool
    verified: bool
    request: dict[str, object]
    acknowledgement: dict[str, object]
    execution: dict[str, object]
    refusal: dict[str, object] | None
    next_prerequisite: object


def _owned_task(task_id: str, *, feature_id: str, root: Path):
    """Read a direct child Task, rejecting every other scope."""

    try:
        feature_root = doc_filesystem_root(feature_id, trunk=root)
    except GitError:
        feature_root = root
    try:
        task = read_doc(task_id, root=feature_root)
    except NotFound:
        # A Feature may have moved to a different checkout while its Task is
        # still on the tracking board. Keep the parent check below authoritative.
        try:
            task = read_doc(task_id, root=root)
        except NotFound:
            raise ValueError(f"unknown task {task_id}") from None
    if task.meta.tier != "task" or task.meta.parent != feature_id:
        raise ValueError(f"{task_id} is not a child of {feature_id}")
    return task


def revise_task(task_id: str, body: str, *, feature_id: str, root: Path) -> str | None:
    """Clarify a direct child between turns, retaining its identity and review history."""

    trunk = locate_trunk(Path(root).resolve())
    from hashlib import sha256
    from cascade.task.execution import _read, _write, execution_lease_is_live

    with task_lifecycle_lock(root=trunk):
        task = _owned_task(task_id, feature_id=feature_id, root=trunk)
        if task.meta.status not in ("backlog", "ready_to_plan", "blocked", "active"):
            raise ValueError(f"{task_id} cannot be revised while {task.meta.status}")
        if execution_lease_is_live(task_id, root=trunk):
            raise ValueError("live execution owns this Task")
        if not isinstance(body, str) or not body.strip():
            raise ValueError("task body must not be empty")
        normalized = body.strip() + "\n"
        if normalized == task.body.strip() + "\n":
            return None
        records = _read(trunk)
        row = records.setdefault(task_id, {})
        from cascade.task.guard import contract_revision_evidence

        evidence = contract_revision_evidence(
            task.body, normalized, str(row.get("last_error") or "")
        )
        old = sha256(task.body.strip().encode()).hexdigest()
        new = sha256(normalized.strip().encode()).hexdigest()
        revisions = row.setdefault("contract_revisions", [])
        # Persist intent first. A crash after the document commit can replay
        # the prepared generation only when its exact body is authoritative.
        record = next((r for r in revisions if r.get("new_revision") == new), None)
        if record is None:
            record = {
                "old_revision": old,
                "new_revision": new,
                "commit": None,
                "consumed": False,
                "evidence": evidence,
            }
            revisions.append(record)
        _write(trunk, records)
        # The SWE reads its parent at this pin. Keep the two plans together
        # when a Feature clarifies work that has already been dispatched.
        if task.meta.status == "active":
            task.meta.parent_rev = read_doc(feature_id, root=trunk).sha
        task.body = normalized
        revision = write_doc(task, root=task.meta.path.parents[3])
        record["commit"] = revision
        _write(trunk, records)
        return revision


def _typed_reason(error: object, *, blocked: bool) -> str:
    """Turn legacy execution errors into a small, operator-facing vocabulary."""

    value = str(error or "").strip().lower()
    if any(
        token in value
        for token in (
            "permission",
            "unauthorized",
            "forbidden",
            "credential",
            "write denied",
            "commit refused",
            "task_scope_denied",
        )
    ):
        return "permission_refused"
    if any(
        token in value
        for token in (
            "forge",
            "infra",
            "timeout",
            "connection",
            "network",
            "worker failed",
        )
    ):
        return "transient_forge_failure"
    if value in {
        "tests_red",
        "spec_error",
        "no_task_changes",
        "forbidden_commit_paths",
    }:
        return "execution_failure"
    return "blocked_execution" if blocked else "in_progress"


def recovery_status(
    task_id: str, *, feature_id: str, root: Path,
    execution: dict | None = None, delivery_actions: dict | None = None,
) -> dict[str, object]:
    """Return the recovery contract for one Feature-owned Task.

    Approval and review requirements remain distinct lifecycle actions; neither
    is represented as a retry control.
    """

    trunk = locate_trunk(Path(root).resolve())
    task = _owned_task(task_id, feature_id=feature_id, root=trunk)
    if execution is None:
        from cascade.task.execution import execution_view
        execution = execution_view(task_id, root=trunk) or {}
    return project_task_recovery(
        task.meta, root=trunk, execution=execution, delivery_actions=delivery_actions, body=task.body,
    )


def project_task_recovery(
    meta: WorkMeta, *, root: Path, execution: dict, delivery_actions: dict | None,
    body: str | None = None,
) -> dict[str, object]:
    """Render the supplied Task snapshot. Mutations resolve ownership separately."""
    task_id, feature_id = meta.id, meta.parent
    if meta.tier != "task" or not feature_id:
        raise ValueError("expected a Feature-owned Task")
    trunk = root
    from cascade.workspace.integration_worktree import (
        get_integration_worktree,
        integration_branch,
    )

    recorded_phase = str(
        execution.get("phase")
        or ("terminal" if meta.status == "blocked" else "unknown")
    )
    # Dispatch changes the task document before the worker records its next
    # execution phase. Do not re-offer a retry from that stale terminal record.
    phase = (
        "queued"
        if meta.status == "active" and recorded_phase == "terminal"
        else recorded_phase
    )
    typed_reason = _typed_reason(
        execution.get("last_error"), blocked=meta.status == "blocked"
    )
    terminal = meta.status == "blocked"
    # A terminal run gets one operator-initiated retry.  Once that retry has
    # been queued, another terminal outcome must be revised or resolved rather
    # than becoming a second orchestration path through the same control.
    attempt_count = int(execution.get("attempt") or 0)
    from hashlib import sha256

    revisions = execution.get("contract_revisions", [])
    if revisions and body is None:
        from cascade.board.parse import parse_doc
        body = parse_doc(meta.path).body
    current_revision = sha256(body.strip().encode()).hexdigest() if body is not None else None
    revised = any(
        r.get("new_revision") == current_revision
        and not r.get("consumed")
        and (r.get("evidence") or {}).get("eligible")
        for r in revisions
    )
    retryable = terminal and (
        revised
        or (
            attempt_count <= 1
            and typed_reason in {"transient_forge_failure", "blocked_execution"}
        )
    )
    checkout = get_integration_worktree(trunk, "task", task_id)
    affected: dict[str, object] = {"branch": integration_branch("task", task_id)}
    if checkout is not None:
        affected["checkout"] = checkout.path.as_posix()

    delivery_wait = None
    if not terminal and typed_reason != "permission_refused" and phase == "awaiting_merge":
        from cascade.task_rollup import pending_task_merges
        if task_id in pending_task_merges(trunk):
            delivery_wait = "parent_turn_boundary"

    if not terminal and phase in {"awaiting_merge", "merge_blocked"}:
        from cascade.task_rollup import dirty_target_wait

        if dirty_target_wait(task_id, root=trunk):
            delivery_wait = "feature_checkout_dirty"
            typed_reason = "feature_checkout_dirty"
            affected["feature_id"] = feature_id

    wait = execution.get("dispatch_blocker")
    if meta.status == "backlog" and isinstance(wait, dict) and wait.get("task_id") == task_id:
        phase = "awaiting_dispatch"
        typed_reason = wait["reason"]
        next_safe_step = wait["detail"]
        affected["feature_id"] = feature_id
        affected["accountable_role"] = wait["accountable_role"]
        action = "none"
    elif meta.status == "backlog":
        phase = "awaiting_dispatch"
        typed_reason = "not_dispatched"
        next_safe_step = "Check Task readiness and allow normal dispatch to start execution."
        action = "none"
    elif meta.status == "completed":
        phase = "completed"
        typed_reason = "task_completed"
        delivery_wait = None
        next_safe_step = "Task delivery is complete; continue Feature planning."
        action = "none"
    elif phase == "repair_blocked":
        blocker = execution["repair_blocker"]
        typed_reason = blocker["reason"]
        next_safe_step = blocker["detail"]
        action = "none"
    elif phase == "reviewing" and (execution.get("task_review") or {}).get("decision") == "wait_for_correction":
        typed_reason = "wait_for_correction"
        correction = execution["task_review"]["correction_task_id"]
        next_safe_step = f"Verification resumes after {correction} merges into the Feature."
        action = "none"
    elif phase == "reviewing":
        typed_reason = "feature_review"
        next_safe_step = "The Feature team is reviewing this Task and can accept or return feedback."
        action = "none"
    elif typed_reason == "permission_refused" and not revised:
        next_safe_step = (
            "Resolve the required permission or credential; retry cannot bypass it."
        )
        action = "permission"
    elif retryable:
        next_safe_step = (
            "Retry the original Task execution through its existing dispatch path."
        )
        action = "retry"
    elif terminal:
        next_safe_step = (
            "Revise the Task or resolve its terminal blocker before another dispatch."
        )
        action = "none"
    elif delivery_wait == "feature_checkout_dirty":
        next_safe_step = (
            "Preserve and reconcile the owning Feature checkout's local edits. "
            "Do not modify or duplicate the validated Task implementation; finish the turn "
            "so the supervisor can merge after the target is clean."
        )
        action = "none"
    elif delivery_wait is not None:
        next_safe_step = (
            "Task delivery is queued. Finish this planning turn so the supervisor "
            "can recheck and merge the child between parent turns. Do not poll or "
            "sleep waiting for the merge; resume on the completion or recovery event."
        )
        action = "none"
    else:
        next_safe_step = "Wait for the original execution path to report progress."
        action = "none"

    incident = recovery_incident(task_id, root=trunk, execution=execution)
    response: dict[str, object] = {
        "phase": phase,
        "reason": typed_reason,
        "attempt_count": attempt_count,
        "attempt_history": execution.get("attempt_history", []),
        "contract_revisions": revisions,
        "owner": execution.get("owner_pid"),
        "affected": affected,
        "next_safe_step": next_safe_step,
        "delivery_wait": delivery_wait,
        "terminal_blocker": {"retryable": retryable},
        "action": action,
        "incident": incident.as_dict() if incident is not None else None,
    }
    mismatch = _parent_lifecycle_mismatch_recovery(
        task_id,
        feature_id=feature_id,
        root=trunk,
        operation="inspect",
        delivery_actions=delivery_actions,
    )
    if mismatch is not None:
        response["parent_lifecycle_mismatch"] = mismatch
    return response


def retry_task(task_id: str, *, feature_id: str, root: Path) -> dict[str, object]:
    """Atomically claim one eligible retry through the normal dispatch gates."""

    trunk = locate_trunk(Path(root).resolve())
    status = recovery_status(task_id, feature_id=feature_id, root=trunk)
    if status["action"] != "retry":
        return {
            "ok": False,
            "reason": "not_retryable",
            "task_id": task_id,
            "recovery": status,
        }
    # Dispatch rechecks eligibility and ownership under its lifecycle lock.
    # Its boot/model handoff must run after that lock is released, and recovery
    # callers must not wait synchronously for the new SWE turn to finish.
    from cascade.workspace.kickoff import deferred_kickoffs

    with deferred_kickoffs():
        result = dispatch_task(
            task_id, "boss", root=trunk, expected_parent=feature_id,
            retry_attempt=int(status.get("attempt_count") or 0),
        )
    response: dict[str, object] = {
        **dispatch_result_to_dict(result),
        "task_id": task_id,
        "recovery": recovery_status(task_id, feature_id=feature_id, root=trunk),
    }
    return response


def recover_task(
    task_id: str,
    *,
    feature_id: str,
    root: Path,
    expected_generation: str | None = None,
) -> dict[str, object]:
    """Request supervised recovery for one direct child Task.

    Feature Teams can request recovery but cannot manipulate a Task worktree,
    lease, or merge queue themselves.  The shared supervisor operation owns
    those mutations and durably coalesces simultaneous health-sweep and tool
    requests by incident id.
    """

    trunk = locate_trunk(Path(root).resolve())
    task = _owned_task(task_id, feature_id=feature_id, root=trunk)
    mismatch = _parent_lifecycle_mismatch_recovery(
        task_id,
        feature_id=feature_id,
        root=trunk,
        operation="recover",
        expected_generation=expected_generation,
    )
    if mismatch is not None:
        return mismatch
    # The Feature owns its own dirty checkout. Replaying Task execution here
    # cannot reconcile that work and may create competing changes.
    from cascade.task.execution import execution_view
    from cascade.task_rollup import dirty_target_wait

    execution = execution_view(task_id, root=trunk) or {}
    if task.meta.status == "backlog" and execution.get("dispatch_blocker"):
        status = recovery_status(task_id, feature_id=feature_id, root=trunk, execution=execution)
        return {
            "ok": False, "task_id": task_id, "outcome": "blocker",
            "decision": "await_dispatch", "reason": status["reason"],
            "blocker": status["reason"], "recovery": status,
        }
    if execution.get("phase") in {"awaiting_merge", "merge_blocked"} and dirty_target_wait(task_id, root=trunk):
        status = recovery_status(task_id, feature_id=feature_id, root=trunk)
        return {
            "ok": False, "task_id": task_id, "outcome": "blocker",
            "decision": "wait_for_feature_checkout",
            "reason": "feature_checkout_dirty", "blocker": "feature_checkout_dirty",
            "recovery": status,
        }
    result = supervisor_recover_task_delivery(
        task_id, root=trunk, feature_id=feature_id
    )
    outcome = _recovery_outcome(result.decision, result.reason, task.meta.status)
    _project_recovery_incident(
        task_id,
        feature_id=feature_id,
        root=trunk,
        result=result,
        blocked=outcome == "blocker",
    )
    response: dict[str, object] = {
        "ok": outcome != "blocker",
        "task_id": task_id,
        "outcome": outcome,
        "decision": result.decision,
        "reason": result.reason,
        "recovery": result.as_dict(),
    }
    if outcome == "blocker":
        response["blocker"] = result.reason
    return response


def _parent_lifecycle_mismatch_recovery(
    task_id: str,
    *,
    feature_id: str,
    root: Path,
    operation: str,
    expected_generation: str | None = None,
    delivery_actions: dict | None = None,
) -> dict[str, object] | None:
    """Route an exact completed-parent incident through ``feature_repair``.

    This adapter creates no second lifecycle transition and starts no team
    turn.  It checks the direct child above, binds the caller to the durable
    queued-action generation, then lets Feature repair recheck owner, approval,
    comments, dependencies, checkout cleanliness, heads, and execution lease
    under the lifecycle lock.
    """

    from cascade.feature.repair import FeatureRepairError, feature_repair
    from cascade.task.action_recovery import load_action

    action_id = f"{task_id}:queued_merge"
    action = (delivery_actions.get(action_id) if operation == "inspect" and delivery_actions is not None
              else load_action(action_id, root=root))
    metadata = action.get("metadata") if isinstance(action, dict) else None
    mismatch = (
        metadata.get("parent_lifecycle_mismatch")
        if isinstance(metadata, dict)
        else None
    )
    if not isinstance(mismatch, dict):
        return None
    generation = mismatch.get("authoritative_generation")
    if not isinstance(generation, str):
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=None,
            operation="feature_repair.inspect",
            refusal="authoritative_generation_missing",
        )
    if expected_generation is not None and expected_generation != generation:
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=generation,
            operation="feature_repair.inspect",
            refusal="stale_authoritative_generation",
        )

    from cascade.task_rollup import _parent_lifecycle_mismatch

    current = _parent_lifecycle_mismatch(task_id, root)
    if current is None:
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=generation,
            operation="feature_repair.inspect",
            refusal="incident_no_longer_matches",
        )
    if current["authoritative_generation"] != generation:
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=current["authoritative_generation"],
            operation="feature_repair.inspect",
            refusal="authoritative_generation_changed",
        )

    from cascade.workspace.errors import MutationOwnerError

    try:
        inspected = feature_repair(
            feature_id, action_id, root=root, operation="inspect"
        )
    except (FeatureRepairError, MutationOwnerError, GitError, OSError) as exc:
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=generation,
            operation="feature_repair.inspect",
            refusal=str(exc),
        )
    if operation == "inspect":
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=generation,
            operation="feature_repair.inspect",
            repair=inspected,
        )

    selected = "resume" if inspected.get("phase") != "absent" else "admit"
    try:
        repaired = feature_repair(
            feature_id,
            action_id,
            root=root,
            operation=selected,
            task_id=task_id,
            scope_reference=generation,
            claim_owner=f"feature_team:{feature_id}",
            **(
                {"expected_generation": inspected.get("generation")}
                if selected == "resume"
                else {}
            ),
        )
    except (FeatureRepairError, MutationOwnerError, GitError, OSError) as exc:
        return _mismatch_result(
            task_id,
            feature_id=feature_id,
            generation=generation,
            operation=f"feature_repair.{selected}",
            repair=inspected,
            refusal=str(exc),
        )
    return _mismatch_result(
        task_id,
        feature_id=feature_id,
        generation=generation,
        operation=f"feature_repair.{selected}",
        repair=repaired,
    )


def _mismatch_result(
    task_id: str,
    *,
    feature_id: str,
    generation: str | None,
    operation: str,
    repair: dict[str, object] | None = None,
    refusal: str | None = None,
) -> ParentLifecycleMismatchRecovery:
    """Return the typed request/acknowledgement/execution projection."""

    repair = repair or {}
    phase = repair.get("phase")
    acknowledged = phase not in {None, "absent"}
    requested = operation != "feature_repair.inspect"
    executed = phase in {
        "parent_enabled",
        "delivery_pending",
        "review_pending",
        "integration_pending",
        "retirement_pending",
        "verified",
    }
    next_prerequisite = refusal or repair.get("blocker") or repair.get("next_action")
    return {
        "ok": refusal is None and bool(repair.get("ok")),
        "task_id": task_id,
        "feature_id": feature_id,
        "failure_class": "parent_lifecycle_mismatch",
        "authoritative_generation": generation,
        "selected_operation": operation,
        "accountable_owner": f"feature_team:{feature_id}",
        "admitted_or_requested": requested or acknowledged,
        "acknowledged": acknowledged,
        "executed": executed,
        # Only the later authoritative delivery/integration postcheck may set
        # this flag; reactivating the Feature is intentionally insufficient.
        "verified": phase == "verified",
        "request": {
            "action_id": f"{task_id}:queued_merge",
            "authoritative_generation": generation,
        },
        "acknowledgement": {
            "repair_action_id": repair.get("action_id"),
            "repair_generation": repair.get("generation"),
            "phase": phase,
        },
        "execution": {
            "executed": executed,
            "phase": phase,
            "evidence": repair.get("evidence"),
        },
        "refusal": (
            {"code": refusal, "message": refusal} if refusal is not None else None
        ),
        "next_prerequisite": next_prerequisite,
    }


def _project_recovery_incident(
    task_id: str,
    *,
    feature_id: str,
    root: Path,
    result: RecoveryResult,
    blocked: bool,
) -> None:
    """Project one durable recovery incident onto its direct parent only."""

    parent = _owned_task(task_id, feature_id=feature_id, root=root)
    feature = read_doc(feature_id, root=root)
    if blocked:
        propagate_direct_report_blockage(
            feature,
            parent,
            _incident_blocker_reason(task_id, root=root, result=result),
            root=root,
            incident_id=result.incident_id,
        )
    else:
        reconcile_direct_report_blockage(
            feature,
            parent,
            root=root,
            incident_id=result.incident_id,
        )


def _incident_blocker_reason(
    task_id: str, *, root: Path, result: RecoveryResult
) -> str:
    """Keep semantic merge conflicts actionable in parent provenance."""

    from cascade.task.execution import execution_view

    execution = execution_view(task_id, root=root) or {}
    merge = execution.get("merge_blocker")
    if isinstance(merge, dict) and merge.get("reason") == "branch_conflict":
        paths = merge.get("conflict_paths")
        rendered_paths = (
            ", ".join(str(path) for path in paths) if isinstance(paths, list) else ""
        )
        suffix = f" ({rendered_paths})" if rendered_paths else ""
        return f"semantic merge conflict{suffix}"
    return result.reason


def _recovery_outcome(decision: str, reason: str, task_status: str) -> str:
    """Translate supervisor decisions into the small Feature Team contract."""

    if decision == "requeue_commit":
        return "merge_queued"
    if decision == "resume_workspace":
        return "restart_requested"
    if decision == "no_op_live_owner":
        return "already_running"
    if (
        decision == "already_delivered"
        and reason == "validated_delivery_already_queued"
    ):
        return "merge_queued"
    if decision == "already_delivered" and task_status == "completed":
        return "already_complete"
    return "blocker"


register_feature_tool("revise_task", revise_task)
register_feature_tool("retry_task", retry_task)
register_feature_tool("recovery_status", recovery_status)
register_feature_tool("recover_task", recover_task)
