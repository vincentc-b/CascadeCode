"""Second periodic-check adapter: inspect the owning team's delivery obligations.

The supervisor observes and records; the existing action router and graph
writer own delivery. A receipt is never inferred from an agent response.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import subprocess
import time
from bisect import bisect_right
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cascade.board.errors import BoardError
from cascade.workspace.errors import WorkspaceError
from cascade.periodic_checks import CheckObservation, TeamDeliveryRequest, material_generation, current_failure_matches
from cascade.task.action_recovery import (
    _read_payload, _write_payload, create_or_load_action, load_action,
    capture_and_route_action_failure, recovery_actions,
)
from cascade.task.lifecycle_lock import task_lifecycle_lock

_KIND = "team_delivery_check"
_MAX_OWNERS = 8
_MAX_QUEUE = 1024 * 1024
LIFECYCLE_CADENCE_SECONDS = 15 * 60
LIFECYCLE_INACTIVITY_SECONDS = 30 * 60
_PLANNING_GATE = "epic_plan_role_sign_off"
_PLANNING_SUCCESS = "exact Epic role receipt independently current for the original plan, architecture and dependencies"
_PLANNING_DUE = "epic_plan_role_sign_off_due"
_last_owner: dict[tuple[Path, bool | None], str] = {}


def _git(path, *args, deadline=None):
    timeout = min(2, deadline - time.monotonic()) if deadline is not None else 2
    if timeout <= 0:
        raise TimeoutError("observation_deadline")
    result = subprocess.run(["git", "--no-optional-locks", *args], cwd=path,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise ValueError("owner_git_unavailable")
    return result.stdout


def _queue(root, work_id):
    path = root / "docs" / "_queue" / f"{work_id}.jsonl"
    if path.is_symlink() or not path.is_file():
        raise ValueError("queue_unavailable")
    with path.open("rb") as handle:
        data = handle.read(_MAX_QUEUE + 1)
    if len(data) > _MAX_QUEUE or not data.endswith(b"\n"):
        raise ValueError("queue_evidence_unavailable")
    rows = []
    end = 0
    for line in data.splitlines(keepends=True):
        start = end
        end += len(line)
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("payload"), dict):
            raise ValueError("queue_evidence_unavailable")
        rows.append((start, end, row))
    return data, rows


def _observe(root, owner_id, *, action=None, postcheck=False, executing=False, deadline=None):
    """Return bounded facts and a classification; never manufacture queue input."""
    from cascade.agent.execution_preflight import provider_blocker
    from cascade.boss.epic_complete import _epic_close_blocker
    from cascade.boss.rollup import _all_child_tasks_completed, _has_open_human_comments
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.review import epic_review_snapshot, feature_delivery_view, review_record_for_feature
    from cascade.workspace.architecture_review import ArchitectureProposalError
    from cascade.workspace.integration_worktree import (
        load_registry_readonly, integration_branch, integration_worktree_path, merged_board_readonly,
    )
    from cascade.workspace.kickoff import (
        graph_turn_owner_is_live, _queue_offset, _graph_has_inflight_turn, _unanswered_staged_input,
    )
    from cascade.epic.return_graph import holds_turn

    facts = {"owner_id": owner_id}
    deadline = min(deadline or float("inf"), time.monotonic() + 10)
    try:
        board = merged_board_readonly(root)
        meta = board.by_id.get(owner_id)
        if meta is None or meta.tier not in {"epic", "feature"}:
            return "unavailable", "owner_unavailable", facts
        tier = meta.tier
        facts["tier"] = tier
        planning = tier == "epic" and meta.status == "active" and meta.plan_approved_at is None
        if planning:
            facts["obligation"] = _PLANNING_GATE
        if meta.status not in {"active", "completed"} or meta.cancelled_at:
            return "passive_wait", "lifecycle_not_eligible", facts
        if not executing and graph_turn_owner_is_live(owner_id):
            return "passive_wait", "live_owner", facts
        entries = [item for item in load_registry_readonly(root)
                   if item.kind == tier and item.work_id == owner_id]
        entry = entries[0] if len(entries) == 1 else None
        branch = integration_branch(tier, owner_id)
        if (entry is None or entry.branch != branch
                or entry.path.resolve() != integration_worktree_path(tier, owner_id, trunk=root)
                or not entry.path.is_dir()):
            return "unavailable", "registered_owner_unavailable", facts
        actual = _git(entry.path, "symbolic-ref", "--short", "HEAD", deadline=deadline).decode().strip()
        head = _git(entry.path, "rev-parse", "HEAD", deadline=deadline).decode().strip()
        facts.update(branch=branch, head=head, owner_path=str(entry.path.relative_to(root)))
        if actual != branch:
            return "passive_wait", "owner_branch_drift_preserve_checkout", facts
        dirty = _git(entry.path, "status", "--porcelain", "-z", "--untracked-files=all", deadline=deadline)
        if dirty:
            facts["status_digest"] = hashlib.sha256(dirty).hexdigest()
            facts["status_rows"] = dirty.count(b"\0")
            return "passive_wait", "dirty_owned_checkout_unproved_provenance", facts
        if (postcheck and tier == "epic" and meta.status == "active"
                and meta.plan_approved_at is not None and action
                and action["recovery"]["evidence"]["obligation_evidence"].get("obligation") == _PLANNING_GATE):
            outcome, reason = _observe_approved_epic_planning(root, meta, facts, action)
            if time.monotonic() >= deadline:
                return "unavailable", "observation_deadline", facts
            return outcome, reason, facts
        record = {}
        if tier == "epic":
            snapshot = epic_review_snapshot(owner_id, root=root)
            if snapshot and snapshot.blocker and snapshot.blocker.code.startswith("trunk_sync_"):
                facts["sync_generation"] = material_generation(snapshot.sync_receipt)
                facts["sync_blocker"] = snapshot.blocker.code
                return "passive_wait", "operator_trunk_reconciliation_required", facts
        else:
            snapshot = None
            record = review_record_for_feature(owner_id, root=root) or {}
        if (planning or not postcheck) and (record.get("url") or (snapshot and snapshot.review_url)):
            source = snapshot.source_branch if snapshot else record.get("source_branch")
            target = snapshot.target_branch if snapshot else record.get("target_branch")
            facts["review_generation"] = snapshot.generation if snapshot else record.get("current_generation")
            if snapshot:
                facts.update(accepted_merge=snapshot.accepted_merge_sha, target_head=snapshot.observed_target_sha)
            if source != branch or (tier == "feature" and target != f"epic/{meta.parent}"):
                return "passive_wait", "review_route_requires_existing_reconciliation", facts
            if record.get("source_head") and record["source_head"] != head:
                return "passive_wait", "review_source_head_drift", facts
            if tier == "feature":
                delivery = feature_delivery_view(owner_id, root=root)
                if delivery.get("phase") == "verified_integrated":
                    return "healthy", "delivery_verified", facts
            elif snapshot and snapshot.verified_closure:
                return "healthy", "delivery_verified", facts
            if record.get("closed") or record.get("forge_state") == "merged" or record.get("state") == "merged" or (snapshot and snapshot.forge_state == "merged"):
                return "passive_wait", "merged_review_independent_verification_pending", facts
            return "passive_wait", "review_acceptance_or_verification_pending", facts
        # Only local promotion needs the local base. A forge PR can be opened
        # while the operator has independent commits on the product branch.
        from cascade.review import epic_review_forge

        if (tier == "epic" and not planning and not (snapshot and snapshot.review_url)
                and epic_review_forge(root) is None):
            from cascade.workspace.trunk import resolve_product_trunk

            base = resolve_product_trunk(root)
            target = _git(root, "rev-parse", "--verify", f"refs/heads/{base}", deadline=deadline).decode().strip()
            facts.update(base_branch=base, target_head=target)
            if _git(root, "rev-list", "-1", target, "--not", head, deadline=deadline).strip():
                facts["prerequisite"] = f"{owner_id} must reconcile {base} through guarded branch synchronization"
                return "passive_wait", "epic_base_reconciliation_required", facts
        if planning:
            if time.monotonic() >= deadline:
                return "unavailable", "observation_deadline", facts
            outcome, reason = _observe_epic_planning(root, meta, facts, action=action, executing=executing)
            if time.monotonic() >= deadline:
                return "unavailable", "observation_deadline", facts
            return outcome, reason, facts
        if not (meta.plan_approved_at if tier == "epic" else meta.approved_at):
            return "passive_wait", "approval_pending", facts
        if tier == "feature":
            from cascade.feature.readiness_evidence import approval_evidence
            state, revision = approval_evidence(meta, root=root)
            if state != "current" or not revision:
                return "passive_wait", "approval_evidence_unavailable_or_stale", facts
            facts["approval_revision"] = revision
        else:
            facts["plan_approval"] = meta.plan_approved_at.isoformat()
        from cascade.watchdog.audit import _human_action_gates
        if _human_action_gates(owner_id, root=root):
            return "passive_wait", "human_gate_pending", facts
        if holds_turn(owner_id, root=root) or provider_blocker(owner_id, root=root):
            return "passive_wait", "owner_or_provider_prerequisite", facts
        if _has_open_human_comments(owner_id, root):
            return "passive_wait", "human_comments_pending", facts
        if meta.depends_on:
            from cascade.dependency_evaluation import evaluate_dependencies
            if evaluate_dependencies(meta, root=root, board=board).unsatisfied_ids:
                return "passive_wait", "dependency_pending", facts
        children = sorted(set(meta.children) | {m.id for m in board.by_id.values() if m.parent == owner_id})
        if not children or len(children) > 20 or any(
            (child := board.by_id.get(cid)) is None or child.parent != owner_id
            or child.tier != ("feature" if tier == "epic" else "task")
            or child.status not in {"completed", "cancelled"} or child.path.parent.name != "3_completed"
            for cid in children
        ):
            return "passive_wait", "child_delivery_pending", facts
        from cascade.task.execution import execution_lease_is_live
        if tier == "feature" and any(execution_lease_is_live(cid, root=root) for cid in children):
            return "passive_wait", "child_writer_live", facts
        if tier == "epic" and _epic_close_blocker(owner_id, repo=root, board=board):
            return "passive_wait", "child_acceptance_pending", facts
        if tier == "feature" and not _all_child_tasks_completed(owner_id, board, repo=root):
            return "passive_wait", "child_acceptance_pending", facts
        retired = {cid for cid in children if board.by_id[cid].status == "cancelled"}
        if retired:
            from cascade.cancellation_feedback import cancellation_feedback_view

            facts["retired_children"] = material_generation([
                [cancellation_feedback_view(row), row.decision_ref, row.resolved_at.isoformat()]
                for row in meta.cancellation_feedback if row.child_id in retired
            ])
        checkpoint = root / ".cascade" / "checkpoints" / f"{owner_id}.sqlite"
        if not checkpoint.is_file():
            return "unavailable", "checkpoint_unavailable", facts
        cursor = _queue_offset(owner_id, tier, root=root, feature_id=None)
        data, rows = _queue(root, owner_id)
        if cursor < 0 or cursor > len(data) or cursor not in {0, *(end for _, end, _ in rows)}:
            return "unavailable", "queue_cursor_unavailable", facts
        facts["cursor"] = cursor
        # An interrupted enqueue may have left just this action unread. It is
        # not a new material failure and must not prevent refreshing its lease.
        own_key = action and action["action_id"]
        if action and action["recovery"].get("routing_marker"):
            _inquiry_copies(data, rows, action)
        ordinary = [(start, end, row) for start, end, row in rows
                    if not (own_key and row.get("type") == "BranchActionRecoveryRequested"
                            and row["payload"].get("action_id") == own_key)]
        if any(end > cursor for _, end, _ in ordinary):
            return "passive_wait", "resume_durable_queue", facts
        if not executing and (
            _graph_has_inflight_turn(owner_id, tier, root=root, feature_id=None)
            or _unanswered_staged_input(owner_id, tier, root=root, feature_id=None)
        ):
            return "passive_wait", "resume_durable_checkpoint", facts
        event_type, child_key = ("FeatureCompleted", "feature_id") if tier == "epic" else ("TaskMerged", "task_id")
        proofs = []
        for cid in children:
            if cid in retired:
                continue
            if time.monotonic() >= deadline:
                return "unavailable", "observation_deadline", facts
            events = [(start, end, row) for start, end, row in ordinary
                      if row.get("type") == event_type and row["payload"].get(child_key) == cid]
            if not events:
                return "passive_wait", "completion_handoff_missing_reconcile", facts
            start, end, row = events[-1]
            if tier == "feature":
                merge_sha = row["payload"].get("merge_sha")
                if (not isinstance(merge_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", merge_sha)
                        or row["payload"].get("target_branch") != branch):
                    return "unavailable", "child_merge_evidence_unavailable", facts
                _git(entry.path, "merge-base", "--is-ancestor", merge_sha, head, deadline=deadline)
            else:
                if feature_delivery_view(cid, root=root).get("phase") != "verified_integrated":
                    return "passive_wait", "child_acceptance_pending", facts
            proofs.append([cid, start, end, hashlib.sha256(data[start:end]).hexdigest()])
        facts["handoffs"] = proofs
        # Bind only the actual owed closeout receipt; do not retry human review
        # gates, unknown policy, or an external acceptance prerequisite.
        if time.monotonic() >= deadline:
            return "unavailable", "observation_deadline", facts
        try:
            require_lifecycle_review_gate(owner_id, "closeout", root=root)
        except ArchitectureProposalError as exc:
            if exc.code != "missing_reconciliation" and not (
                exc.code == "stale_reconciliation" and str(exc).startswith("stale_reconciliation: no reconciliation receipt covers implementation ")
            ):
                return "passive_wait", "architecture_or_acceptance_prerequisite", facts
            return "actionable_failure", "closeout_reconciliation_receipt_due", facts
        return "healthy", "closeout_evidence_current", facts
    except (BoardError, WorkspaceError, OSError, ValueError, RuntimeError, subprocess.SubprocessError, sqlite3.Error):
        return "unavailable", "canonical_evidence_unavailable", facts


def _observe_epic_planning(root, meta, facts, *, action, executing):
    from cascade.agent.execution_preflight import provider_blocker
    from cascade.agent.graph_turn import latest_input
    from cascade.boss.rollup import _all_child_tasks_completed, _has_open_human_comments
    from cascade.epic.checkpoint import thread_config
    from cascade.epic.graph import ensure_epic_graph
    from cascade.epic.plan_readiness import compute_epic_plan_readiness
    from cascade.epic.return_graph import holds_turn
    from cascade.watchdog.audit import _human_action_gates

    owner = meta.id
    checkpoint = root / ".cascade" / "checkpoints" / f"{owner}.sqlite"
    if checkpoint.is_symlink() or not checkpoint.is_file():
        return "unavailable", "checkpoint_unavailable"
    graph = ensure_epic_graph(owner, root=root)
    state = graph.get_state(thread_config(owner))
    cursor = (state.values or {}).get("last_queue_offset")
    data, rows = _queue(root, owner)
    if type(cursor) is not int or cursor not in {0, *(end for _, end, _ in rows)}:
        return "unavailable", "queue_cursor_unavailable"
    facts["cursor"] = cursor
    from cascade.watchdog.events import OPERATOR_ANSWER_EVENT

    own_id = action["action_id"] if action else None
    if action and action["recovery"].get("routing_marker"):
        _inquiry_copies(data, rows, action)
    ordinary = [(start, end) for start, end, row in rows if not (
        own_id and row.get("type") in {"BranchActionRecoveryRequested", OPERATOR_ANSWER_EVENT}
        and row["payload"].get("action_id") == own_id
    )]
    facts["input_end"] = ordinary[-1][1] if ordinary else 0
    facts["input_digest"] = material_generation([
        hashlib.sha256(data[start:end]).hexdigest() for start, end in ordinary
    ])
    if any(end > cursor for _, end in ordinary):
        return "passive_wait", "resume_durable_queue"
    messages = (state.values or {}).get("messages") or []
    latest = latest_input(messages)
    staged = bool(messages and messages[-1].get("role") in {"event", "human"})
    if not executing and (state.next or staged):
        return "passive_wait", "resume_durable_checkpoint"
    if own_id and latest and latest == _inquiry_input(rows, own_id) and not executing:
        facts["inquiry_answered"] = True
    readiness = compute_epic_plan_readiness(owner, root=root)
    if readiness is None or not readiness.plan_revision:
        return "unavailable", "canonical_revision_unavailable"
    facts["plan_revision"] = readiness.plan_revision
    facts["architecture_unit"] = readiness.architecture_review_unit_id
    facts["sign_offs"] = {
        role: receipt["evidence_snapshot_id"] for role, receipt in readiness.sign_offs.items()
    }
    if readiness.can_approve_plan:
        return "passive_wait", "human_plan_approval_pending"
    reason = readiness.approve_disabled_reason
    if reason not in {"missing_epic_manager_sign_off", "missing_epic_architect_sign_off"}:
        return "passive_wait", reason or "planning_evidence_unavailable"
    if holds_turn(owner, root=root) or _human_action_gates(owner, root=root) or _has_open_human_comments(owner, root):
        return "passive_wait", "human_gate_pending"
    if provider_blocker(owner, root=root):
        return "passive_wait", "owner_or_provider_prerequisite"
    if not facts["architecture_unit"] or len(readiness.sign_offs) != 1:
        return "unavailable", "exact_planning_obligation_unavailable"
    role = "epic_manager" if reason == "missing_epic_manager_sign_off" else "epic_architect"
    if not (state.values.get("model_ids") or {}).get(role) or not (state.values.get("provider_ids") or {}).get(role):
        return "passive_wait", "role_provider_selection_pending"
    facts["role"] = role
    snapshot = state.values.get("architect_handoff")
    if (role == "epic_manager" and snapshot
            and facts["sign_offs"].get("epic_architect") == snapshot):
        facts["fresh_handoff"] = True
    return "actionable_failure", _PLANNING_DUE


def _observe_approved_epic_planning(root, meta, facts, action):
    """Recheck planning evidence after approval, solely for the original postcheck."""
    from cascade.epic.planning_signoffs import current_valid_sign_offs
    from cascade.planning_action_dependencies import require_action_dependencies
    from cascade.workspace.architecture_review import require_planning_architecture

    original = action["recovery"]["evidence"]["obligation_evidence"]
    revision = original["plan_revision"]
    unit = require_planning_architecture(
        meta.id, root=root, plan_revision=revision, approved_epic_path=meta.path,
    )
    if unit is None or unit.review_unit_id != original["architecture_unit"]:
        return "passive_wait", "original_planning_evidence_changed"
    require_action_dependencies(meta.id, root=root)
    sign_offs = current_valid_sign_offs(
        meta.id, root=root, plan_revision=revision, architecture_review_unit_id=unit.review_unit_id,
    )
    facts.update(plan_revision=revision, architecture_unit=unit.review_unit_id,
                 sign_offs={role: row.evidence_snapshot_id for role, row in sign_offs.items()})
    return "passive_wait", "original_plan_approval_proven"


def _inquiry_input(rows, action_id):
    for _, _, row in reversed(rows):
        if row.get("type") == "BranchActionRecoveryRequested" and row["payload"].get("action_id") == action_id:
            return {"kind": "event", "text": row["type"] + " " + json.dumps(
                row["payload"], ensure_ascii=False, separators=(",", ":")
            )}
    return None


def _material(facts):
    return {k: v for k, v in facts.items() if k not in {"cursor", "inquiry_answered", "fresh_handoff"}}


def _common(owner_id, outcome, reason, facts, *, now):
    # Cursor progress and display state do not replenish the original claim.
    generation = material_generation(_material(facts))
    planning = facts.get("obligation") == _PLANNING_GATE
    cadence = LIFECYCLE_CADENCE_SECONDS if planning else 0
    return CheckObservation(
        check_id=f"team-delivery:{owner_id}", work_id=owner_id, scope="owned_delivery",
        owner_tier=facts.get("tier", "epic" if owner_id.startswith("epic_") else "feature"),
        owner_id=owner_id, observed_at=now.isoformat(), next_check_at=(now + timedelta(seconds=cadence)).isoformat(),
        fresh_until=(now + timedelta(seconds=cadence + 60)).isoformat(), outcome=outcome,
        reason=reason, evidence_ref=f"team-delivery:{owner_id}:{generation}",
        material_generation=generation,
        success_predicate=_PLANNING_SUCCESS if planning else
            "original child handoffs consumed and exact closeout reconciliation receipt independently valid",
    )


def _saved(root, owner_id):
    return _read_payload(root).get("periodic_team_checks", {}).get(owner_id, {})


def _utcnow():
    return datetime.now(timezone.utc)


def _lifecycle_progress(previous, outcome, reason, facts, now):
    """Carry the last observed durable progress and clock high-water mark."""
    high_water = datetime.fromisoformat(previous["clock_high_water"]) if previous else now
    if now < high_water:
        return {**previous, "age_seconds": None}, "unavailable", "observation_clock_rollback"

    generation = material_generation(_material(facts))
    update = previous.get("progress_generation") != generation or previous.get("progress_reason") != reason
    stamp = now if update else datetime.fromisoformat(previous["last_progress_at"])
    age = int((now - stamp).total_seconds())
    if update:
        source = "owner_obligation"
        if facts.get("status_digest"):
            source = "owned_checkout_changes"
        elif previous and facts.get("head") and previous.get("head") != facts["head"]:
            source = "owner_commit"
        elif previous and facts.get("input_digest") and previous.get("input_digest") != facts["input_digest"]:
            source = "durable_queue_input"
    else:
        source = previous["last_progress_source"]
    progress = {
        "clock_high_water": now.isoformat(), "progress_generation": generation,
        "progress_reason": reason, "head": facts.get("head"), "input_digest": facts.get("input_digest"),
        "last_progress_at": stamp.isoformat(), "last_progress_source": source, "age_seconds": age,
    }
    if reason == _PLANNING_DUE and not facts.get("fresh_handoff") and age < LIFECYCLE_INACTIVITY_SECONDS:
        return progress, "passive_wait", "planning_inactivity_threshold_pending"
    return progress, outcome, reason


def _obligation_class(facts, reason):
    if facts.get("obligation") == _PLANNING_GATE:
        return "internal_planning"
    if reason in {"child_delivery_pending", "child_writer_live", "completion_handoff_missing_reconcile"}:
        return "child_handoff"
    if reason == "child_acceptance_pending":
        return "rollup"
    return "closeout"


def _persist(root, owner_id, common, facts, *, progress=None, action=None):
    payload = _read_payload(root)
    checks = payload.setdefault("periodic_team_checks", {})
    from cascade.watchdog.config import ConfigError, read_automation_config
    planning = facts.get("obligation") == _PLANNING_GATE
    cadence = LIFECYCLE_CADENCE_SECONDS if planning else None
    enabled = None
    try:
        config = read_automation_config(root)
        enabled = config.enabled
        if not planning and math.isfinite(config.poll_seconds):
            cadence = config.poll_seconds
            observed = datetime.fromisoformat(common["observed_at"])
            common["next_check_at"] = (observed + timedelta(seconds=min(cadence, 60))).isoformat()
    except (ConfigError, OSError, ValueError):
        pass
    previous = checks.get(owner_id, {}).get("lifecycle", {})
    lifecycle = {**previous, **(progress or {})}
    lifecycle.update(
        classification=_obligation_class(facts, common["reason"]),
        accountable_role=facts.get("role"),
        blocker=common["reason"] if common["outcome"] != "healthy" else None,
        next_check_at=common["next_check_at"],
    )
    lifecycle["inactivity_seconds"] = LIFECYCLE_INACTIVITY_SECONDS if planning else None
    if action:
        restoration = action.get("check_restoration") or {}
        lifecycle["last_action_id"] = action["action_id"]
        lifecycle["last_action_result"] = action["recovery_state"]
        if restoration.get("verified"):
            lifecycle["last_action_result"] = "verified"
        elif common["reason"] in {"original_incident_budget_exhausted", "original_owner_generation_unverified",
                                  "original_incident_operation_unsettled"}:
            lifecycle["last_action_result"] = common["reason"]
    checks[owner_id] = {"observation": common, "evidence": facts, "lifecycle": lifecycle,
                        "cadence_seconds": cadence, "schedule_enabled": enabled}
    _write_payload(root, payload)


def reconcile_team_delivery(root: Path, *, planning_only=None, clock=_utcnow) -> list[CheckObservation]:
    """Observe a bounded rotating set, with separate planning and review lanes."""
    from cascade.workspace.integration_worktree import locate_trunk, merged_board_readonly, load_registry_readonly
    root = locate_trunk(root)
    board = merged_board_readonly(root)
    registered = {entry.work_id for entry in load_registry_readonly(root) if entry.kind in {"epic", "feature"}}
    unresolved = {(row.get("recovery", {}).get("owning_team") or {}).get("work_id")
                  for row in recovery_actions(root=root)
                  if row.get("action_kind") == _KIND and row.get("recovery_state") != "completed"}
    def in_lane(meta):
        return planning_only is None or planning_only == (
            meta.tier == "epic" and meta.status == "active" and meta.plan_approved_at is None
        )

    owners = sorted(m.id for m in board.by_id.values()
                    if m.tier in {"epic", "feature"} and m.status in {"active", "completed"}
                    and in_lane(m)
                    and (m.path.parent.name == "2_active" or m.id in registered or m.id in unresolved))
    lane = (root, planning_only)
    pivot = bisect_right(owners, _last_owner.get(lane, ""))
    selected = (owners[pivot:] + owners[:pivot])[:_MAX_OWNERS]
    deadline = time.monotonic() + 15
    results = []
    for owner_id in selected:
        if time.monotonic() >= deadline:
            break
        results.append(reconcile_owner_delivery(root, owner_id, deadline=deadline, clock=clock))
        _last_owner[lane] = owner_id
    return results


def reconcile_owner_delivery(root, owner_id, *, deadline=None, clock=_utcnow, admit=True, handoff_only=False):
    from cascade.task.incident_budget import bind_incident_budget, read_incident_budget, record_incident_budget_exhaustion
    from cascade.workspace.kickoff import graph_turn_owner_is_live
    from cascade.watchdog.incident_postcheck import record_team_delivery_restoration

    with task_lifecycle_lock(root=root):
        actions = recovery_actions(root=root)
        owner_actions = [row for row in actions if row.get("action_kind") == _KIND
                         and (row.get("recovery", {}).get("owning_team") or {}).get("work_id") == owner_id
                         and row.get("recovery_state") != "completed"]
        # A human can approve before the periodic planning postcheck runs.
        # Any later closeout action has its own original proof and budget.
        original = next(
            (row for row in owner_actions
             if row["recovery"]["evidence"]["team_check_request"]["obligation"] != _PLANNING_GATE),
            owner_actions[0] if owner_actions else None,
        )
        outcome, reason, facts = _observe(root, owner_id, action=original, deadline=deadline)
        now = clock()
        saved = _saved(root, owner_id)
        planning = facts.get("obligation") == _PLANNING_GATE
        if handoff_only and not planning:
            return _common(owner_id, outcome, reason, facts, now=now)
        previous = saved.get("lifecycle", {})
        progress, outcome, reason = _lifecycle_progress(
            previous if "clock_high_water" in previous else {}, outcome, reason, facts, now,
        )

        def persist(outcome, reason, *, action=original):
            common = _common(owner_id, outcome, reason, facts, now=now)
            _persist(root, owner_id, common, facts, progress=progress, action=action)
            return common

        if reason == "observation_clock_rollback":
            return persist(outcome, reason)
        if original and original["recovery"].get("routing_marker"):
            record_team_delivery_restoration(root, original, deadline=deadline)
            original = load_action(original["action_id"], root=root)
            from cascade.task.operator_decisions import has_current_operator_request

            if has_current_operator_request(original):
                return persist("passive_wait", "operator_decision_pending", action=original)
            budget = read_incident_budget(original["action_id"], root=root)
            settled = budget and budget["operations"] and all(
                op.get("state") == "settled" for op in budget["operations"].values()
            )
            if (admit and original.get("recovery_state") != "completed" and budget
                    and budget.get("status") == "active" and not graph_turn_owner_is_live(owner_id)
                    and ((outcome == "actionable_failure" and settled) or facts.get("inquiry_answered"))):
                record_incident_budget_exhaustion(
                    original["action_id"], "owner investigation finished without independently restored evidence", root=root,
                )
                return persist("passive_wait", "original_incident_budget_exhausted", action=original)
            if planning and outcome == "actionable_failure" and budget:
                if budget.get("status") == "exhausted":
                    return persist("passive_wait", "original_incident_budget_exhausted", action=original)
                if budget["operations"] and not settled:
                    return persist("unavailable", "original_incident_operation_unsettled", action=original)
        if not admit or outcome != "actionable_failure" or graph_turn_owner_is_live(owner_id):
            return persist(outcome, reason, action=original)
        common = _common(owner_id, outcome, reason, facts, now=now)
        generation = common["material_generation"]
        key = f"{owner_id}:team_delivery:{generation}"
        # Keep the original allowance attached until its obligation is independently proved.
        if original and original["action_id"] != key:
            prior_obligation = original["recovery"]["evidence"]["team_check_request"]["obligation"]
            if prior_obligation != _PLANNING_GATE or not facts.get("plan_approval"):
                return persist("passive_wait", "original_owner_generation_unverified", action=original)
            original = None
        if any(row.get("action_kind") != _KIND
               and row.get("recovery_state") not in {"completed", "blocked"}
               and (row.get("recovery", {}).get("owning_team") or {}).get("work_id") == owner_id
               for row in actions):
            return persist("passive_wait", "join_existing_owner_action")
        # Persist the observation before appending authority. If the writer
        # stops during routing, the next pass rejoins this same generation.
        persist(outcome, reason)
        if planning:
            objective = (
                f"Review the current Epic plan and record your own {facts['role']} sign-off "
                "only if warranted. Report any prerequisite and preserve human approval."
            )
        else:
            objective = "Reconcile the exact owed implementation/design receipt and report any prerequisite; preserve existing approvals."
        request = TeamDeliveryRequest(
            observation=common, obligation=facts.get("obligation", "closeout_reconciliation_receipt"),
            objective=objective,
            allowed_scope=f"registered {facts['branch']} checkout and existing review/architecture evidence tools only",
            dedup_key=generation, obligation_evidence=facts,
        )
        team = {"kind": f"{facts['tier']}_team", "work_id": owner_id}
        evidence = {"team_check_request": request, "affected_work_id": owner_id, "obligation_evidence": facts}
        action = create_or_load_action(key, _KIND, root=root, attempt_bound=1, owning_team=team,
                                       evidence=evidence)
        if action.get("recovery_state") == "completed":
            return persist(outcome, reason, action=action)
        budget = bind_incident_budget(key, key, action["incident"]["authoritative_generation"], {}, root=root)
        if budget["status"] != "active":
            return persist("passive_wait", "original_incident_budget_unavailable", action=action)
        routed = capture_and_route_action_failure(
            key, _KIND, affected_work_id=owner_id, intended_target_ref=facts["branch"],
            root=root, failure_code=reason, attempt_bound=1,
            safe_summary=request["objective"], evidence=action["recovery"]["evidence"], owning_team=team,
        )
        budget = bind_incident_budget(key, key, routed["incident"]["authoritative_generation"], {}, root=root)
        if (original and routed.get("recovery_state") == "awaiting_owner_decision"
                and budget["status"] == "active" and not budget["operations"]
                and not graph_turn_owner_is_live(owner_id)):
            if not _readmit_consumed_inquiry(root, owner_id, routed, facts["cursor"]):
                return persist("unavailable", "original_inquiry_evidence_unavailable", action=routed)
        return persist(outcome, reason, action=routed)


def _inquiry_copies(data, rows, action):
    """Return identical copies of the canonical routed inquiry, or fail closed."""
    marker = action["recovery"]["routing_marker"]
    owner = action["recovery"]["owning_team"]["work_id"]
    routed = [(start, end, row) for start, end, row in rows
              if row.get("type") == "BranchActionRecoveryRequested"
              and row["payload"].get("action_id") == action["action_id"]]
    if not routed:
        return []
    start, end, row = routed[0]
    if (row["payload"].get("investigation_id") != marker["investigation_id"]
            or row["payload"].get("action_kind") != _KIND
            or row["payload"].get("owner_work_id") != owner
            or row.get("dest") != owner
            or any(data[a:b] != data[start:end] for a, b, _ in routed)):
        raise ValueError("original_inquiry_evidence_unavailable")
    return routed


def _readmit_consumed_inquiry(root, owner_id, action, cursor) -> bool:
    """Requeue the same unspent claim, never ordinary input or a new investigation.

    Called under the lifecycle lock after the independent restoration and
    material fences. The checkpoint cursor is the disposition: an unread
    copy joins existing delivery; only a fully consumed copy may be retried.
    """
    from cascade.task.operator_decisions import has_current_operator_request
    if has_current_operator_request(action):
        return False
    from cascade.watchdog.events import append_event, _decode_line

    try:
        data, rows = _queue(root, owner_id)
        if cursor > len(data):
            return False  # Truncation is unavailable evidence.
        if cursor < len(data):
            return True  # Concurrent input wins, including a newly routed copy.
        routed = _inquiry_copies(data, rows, action)
        if not routed:
            raise ValueError("original_inquiry_missing")
        start, end, _ = routed[0]
        if len(data) + end - start > _MAX_QUEUE:
            raise ValueError("queue_evidence_unavailable")
        event = _decode_line(data[start:end])
    except (OSError, ValueError, TypeError):
        return False
    append_event(owner_id, event, root=root)
    return True


def team_delivery_role(owner_id, event_text, *, root):
    """Resolve the admitted role for an Epic graph node from the action ledger."""
    try:
        payload = json.loads(event_text.partition(" ")[2])
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, dict) or payload.get("action_kind") != _KIND:
        return None
    action_id = payload.get("action_id")
    if not isinstance(action_id, str):
        return None
    action = load_action(action_id, root=root)
    if not action or action.get("action_kind") != _KIND:
        return None
    recovery = action["recovery"]
    if (recovery.get("owning_team") or {}).get("work_id") != owner_id:
        return None
    return recovery["evidence"]["team_check_request"]["obligation_evidence"].get("role")


def _request_time_is_current(root, owner_id, request, now):
    saved = _saved(root, owner_id)
    if request["obligation"] != _PLANNING_GATE:
        return current_failure_matches(saved.get("observation"), request["dedup_key"])
    # An admitted exact inquiry survives a worker restart or an observation
    # of its own live writer. Its original evidence is still re-read below.
    admitted = datetime.fromisoformat(request["observation"]["observed_at"])
    high_water = saved.get("lifecycle", {}).get("clock_high_water")
    return admitted <= now and (not high_water or datetime.fromisoformat(high_water) <= now)


def operator_team_evidence_current(root, owner_id, action):
    """Refresh the original Watchdog obligation for a resumed operator decision."""
    request = action["recovery"]["evidence"]["team_check_request"]
    outcome, reason, facts = _observe(root, owner_id, action=action, executing=True)
    now = _utcnow()
    if request["obligation"] == _PLANNING_GATE and not _request_time_is_current(
        root, owner_id, request, now,
    ):
        return False
    fresh = _common(owner_id, outcome, reason, facts, now=now)
    return current_failure_matches(fresh, request["dedup_key"])


def team_delivery_turn(scope_id, action_id, role, *, root):
    """Use the original incident's provider meter, not a free periodic turn."""
    from cascade.agent.types import IncidentProviderTurn
    from cascade.agent.errors import ProviderBudgetRefusedError
    from cascade.task.incident_budget import bind_incident_budget

    with task_lifecycle_lock(root=root):
        action = load_action(action_id, root=root)
        if not action or action.get("action_kind") != _KIND:
            return None, None
        from cascade.task.operator_decisions import has_current_operator_request
        if has_current_operator_request(action):
            raise ProviderBudgetRefusedError("owner_decision", "operator_decision_controls_replay")
        recovery = action["recovery"]
        request = recovery["evidence"]["team_check_request"]
        required_role = request["obligation_evidence"].get("role")
        if required_role and role != required_role:
            raise ProviderBudgetRefusedError("owner_decision", "team_delivery_other_role")
        if ((recovery.get("owning_team") or {}).get("work_id") != scope_id
                or action.get("recovery_state") != "awaiting_owner_decision"
                or not _request_time_is_current(root, scope_id, request, _utcnow())):
            raise ProviderBudgetRefusedError("owner_decision", "team_delivery_evidence_changed")
        outcome, reason, facts = _observe(root, scope_id, action=action, executing=True)
        fresh = _common(scope_id, outcome, reason, facts, now=datetime.now(timezone.utc))
        if not current_failure_matches(fresh, request["dedup_key"]):
            raise ProviderBudgetRefusedError("owner_decision", "team_delivery_evidence_changed")
        budget = bind_incident_budget(action_id, action_id, action["incident"]["authoritative_generation"], {}, root=root)
        if budget["status"] != "active":
            raise ProviderBudgetRefusedError("owner_decision", "team_delivery_budget_unavailable")
        return IncidentProviderTurn(action_id, f"team-delivery:{action_id}", f"team-delivery:{action_id}:{role}", root), request


def filter_team_delivery_events(work_id, events, *, root):
    """Revalidate original authority under the queue writer before staging."""
    normal = [event for event in events if not (
        event.type == "BranchActionRecoveryRequested"
        and event.payload.get("action_kind") == _KIND
    )]
    if normal:
        # A repair already handed to the publisher needs no second planning
        # turn for its merge receipt. Keep other instructions in the batch.
        if any(event.type == "TaskMerged" for event in normal):
            from cascade.feature.repair import current_feature_repair_record

            repair = current_feature_repair_record(work_id, root=root) or {}
            if repair.get("phase") == "review_pending":
                receipt = repair.get("delivery_receipt") or {}
                merge = receipt.get("merge_sha")
                if merge:
                    normal = [event for event in normal if not (
                        event.type == "TaskMerged" and event.payload.get("merge_sha") == merge
                    )]
        return normal
    if len(events) != 1:
        return []
    event = events[0]
    from cascade.task.incident_budget import read_incident_budget
    with task_lifecycle_lock(root=root):
        action = load_action(event.payload.get("action_id", ""), root=root)
        if not action or action.get("action_kind") != _KIND:
            return []
        from cascade.task.operator_decisions import has_current_operator_request
        if has_current_operator_request(action):
            return []
        request = action["recovery"]["evidence"]["team_check_request"]
        if (action.get("recovery_state") != "awaiting_owner_decision"
                or (action["recovery"].get("owning_team") or {}).get("work_id") != work_id):
            return []
        budget = read_incident_budget(action["action_id"], root=root)
        if not budget or budget["status"] != "active" or budget["operations"]:
            return []
        outcome, reason, facts = _observe(root, work_id, action=action, executing=True)
        current = _common(work_id, outcome, reason, facts, now=_utcnow())
        if request["obligation"] == _PLANNING_GATE:
            if not _request_time_is_current(root, work_id, request, _utcnow()):
                return []
        else:
            _persist(root, work_id, current, facts)
        return events if current_failure_matches(current, request["dedup_key"]) else []
