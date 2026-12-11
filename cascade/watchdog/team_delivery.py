"""Second periodic-check adapter: inspect the owning team's delivery obligations.

The supervisor observes and records; the existing action router and graph
writer own delivery. A receipt is never inferred from an agent response.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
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
_last_owner: dict[Path, str] = {}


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
    from cascade.boss.rollup import _has_open_human_comments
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
        if tier == "epic":
            snapshot = epic_review_snapshot(owner_id, root=root)
            if snapshot and snapshot.blocker and snapshot.blocker.code.startswith(("trunk_sync_", "trunk_preflight_")):
                facts["sync_generation"] = material_generation(snapshot.sync_receipt)
                facts["sync_blocker"] = snapshot.blocker.code
                return "passive_wait", "operator_trunk_reconciliation_required", facts
        else:
            snapshot = None
        record = review_record_for_feature(owner_id, root=root) or {}
        if not postcheck and (record.get("url") or (snapshot and snapshot.review_url)):
            source = record.get("source_branch")
            target = record.get("target_branch")
            facts["review_generation"] = record.get("current_generation")
            if source != branch or (tier == "feature" and target != f"epic/{meta.parent}"):
                return "passive_wait", "review_route_requires_existing_reconciliation", facts
            if record.get("source_head") and record["source_head"] != head:
                return "passive_wait", "review_source_head_drift", facts
            if tier == "feature":
                delivery = feature_delivery_view(owner_id, root=root)
                facts["review_generation"] = record.get("current_generation")
                if delivery.get("phase") == "verified_integrated":
                    return "healthy", "delivery_verified", facts
            elif snapshot and snapshot.verified_closure:
                return "healthy", "delivery_verified", facts
            if record.get("closed") or record.get("forge_state") == "merged" or record.get("state") == "merged" or (snapshot and snapshot.forge_state == "merged"):
                return "passive_wait", "merged_review_independent_verification_pending", facts
            return "passive_wait", "review_acceptance_or_verification_pending", facts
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
            or child.status != "completed" or child.path.parent.name != "3_completed"
            for cid in children
        ):
            return "passive_wait", "child_delivery_pending", facts
        from cascade.task.execution import execution_lease_is_live
        if tier == "feature" and any(execution_lease_is_live(cid, root=root) for cid in children):
            return "passive_wait", "child_writer_live", facts
        if tier == "epic" and _epic_close_blocker(owner_id, repo=root, board=board):
            return "passive_wait", "child_acceptance_pending", facts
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
    except (BoardError, WorkspaceError, OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return "unavailable", "canonical_evidence_unavailable", facts


def _common(owner_id, outcome, reason, facts, *, now):
    # Cursor progress and display state do not replenish the original claim.
    generation = material_generation({k: v for k, v in facts.items() if k != "cursor"})
    return CheckObservation(
        check_id=f"team-delivery:{owner_id}", work_id=owner_id, scope="owned_delivery",
        owner_tier=facts.get("tier", "epic" if owner_id.startswith("epic_") else "feature"),
        owner_id=owner_id, observed_at=now.isoformat(), next_check_at=now.isoformat(),
        fresh_until=(now + timedelta(seconds=60)).isoformat(), outcome=outcome,
        reason=reason, evidence_ref=f"team-delivery:{owner_id}:{generation}",
        material_generation=generation,
        success_predicate="original child handoffs consumed and exact closeout reconciliation receipt independently valid",
    )


def _saved(root, owner_id):
    return _read_payload(root).get("periodic_team_checks", {}).get(owner_id, {})


def _persist(root, owner_id, common, facts):
    payload = _read_payload(root)
    checks = payload.setdefault("periodic_team_checks", {})
    from cascade.watchdog.config import ConfigError, read_automation_config
    cadence = None
    enabled = None
    try:
        config = read_automation_config(root)
        if math.isfinite(config.poll_seconds):
            cadence, enabled = config.poll_seconds, config.enabled
            observed = datetime.fromisoformat(common["observed_at"])
            common["next_check_at"] = (observed + timedelta(seconds=min(cadence, 60))).isoformat()
    except (ConfigError, OSError, ValueError):
        pass
    checks[owner_id] = {"observation": common, "evidence": facts,
                        "cadence_seconds": cadence, "schedule_enabled": enabled}
    _write_payload(root, payload)


def reconcile_team_delivery(root: Path) -> list[CheckObservation]:
    """Fair bounded pass piggybacking on the existing review cadence."""
    from cascade.workspace.integration_worktree import locate_trunk, merged_board_readonly, load_registry
    root = locate_trunk(root)
    board = merged_board_readonly(root)
    registered = {entry.work_id for entry in load_registry(root) if entry.kind in {"epic", "feature"}}
    unresolved = {(row.get("recovery", {}).get("owning_team") or {}).get("work_id")
                  for row in recovery_actions(root=root)
                  if row.get("action_kind") == _KIND and row.get("recovery_state") != "completed"}
    owners = sorted(m.id for m in board.by_id.values()
                    if m.tier in {"epic", "feature"} and m.status in {"active", "completed"}
                    and (m.path.parent.name == "2_active" or m.id in registered or m.id in unresolved))
    pivot = bisect_right(owners, _last_owner.get(root, ""))
    selected = (owners[pivot:] + owners[:pivot])[:_MAX_OWNERS]
    deadline = time.monotonic() + 15
    results = []
    for owner_id in selected:
        if time.monotonic() >= deadline:
            break
        results.append(reconcile_owner_delivery(root, owner_id, deadline=deadline))
        _last_owner[root] = owner_id
    return results


def reconcile_owner_delivery(root, owner_id, *, deadline=None):
    from cascade.task.incident_budget import bind_incident_budget, read_incident_budget, record_incident_budget_exhaustion
    from cascade.workspace.kickoff import graph_turn_owner_is_live
    from cascade.watchdog.incident_postcheck import record_team_delivery_restoration

    with task_lifecycle_lock(root=root):
        actions = [row for row in recovery_actions(root=root) if row.get("action_kind") == _KIND
                   and (row.get("recovery", {}).get("owning_team") or {}).get("work_id") == owner_id
                   and row.get("recovery_state") != "completed"]
        original = actions[-1] if actions else None
        outcome, reason, facts = _observe(root, owner_id, action=original if not graph_turn_owner_is_live(owner_id) else None, deadline=deadline)
        common = _common(owner_id, outcome, reason, facts, now=datetime.now(timezone.utc))
        _persist(root, owner_id, common, facts)
        if original:
            record_team_delivery_restoration(root, original, outcome, facts)
            current = load_action(original["action_id"], root=root)
            budget = read_incident_budget(original["action_id"], root=root)
            # One stable investigation per exact obligation. A completed
            # provider turn with no restored receipt escalates rather than
            # minting another request or resetting its allowance.
            if (current and current.get("recovery_state") != "completed"
                    and budget and budget.get("status") == "active"
                    and not graph_turn_owner_is_live(owner_id)
                    and outcome == "actionable_failure"
                    and budget.get("operations")
                    and all(op.get("state") == "settled" for op in budget["operations"].values())):
                record_incident_budget_exhaustion(original["action_id"],
                    "owner investigation finished without independently restored evidence", root=root)
                common = _common(owner_id, "passive_wait", "original_incident_budget_exhausted",
                                 facts, now=datetime.now(timezone.utc))
                _persist(root, owner_id, common, facts)
                return common
        if outcome != "actionable_failure" or graph_turn_owner_is_live(owner_id):
            return common
        generation = common["material_generation"]
        key = f"{owner_id}:team_delivery:{generation}"
        # Never create another budget while the earlier obligation is unproved.
        if original and original["action_id"] != key:
            common = _common(owner_id, "passive_wait", "original_owner_generation_unverified",
                             facts, now=datetime.now(timezone.utc))
            _persist(root, owner_id, common, facts)
            return common
        if any(row.get("action_kind") != _KIND
               and row.get("recovery_state") not in {"completed", "blocked"}
               and (row.get("recovery", {}).get("owning_team") or {}).get("work_id") == owner_id
               for row in recovery_actions(root=root)):
            common = _common(owner_id, "passive_wait", "join_existing_owner_action",
                             facts, now=datetime.now(timezone.utc))
            _persist(root, owner_id, common, facts)
            return common
        request = TeamDeliveryRequest(
            observation=common, obligation="closeout_reconciliation_receipt",
            objective="Reconcile the exact owed implementation/design receipt and report any prerequisite; preserve existing approvals.",
            allowed_scope=f"registered {facts['branch']} checkout and existing review/architecture evidence tools only",
            dedup_key=generation, obligation_evidence=facts,
        )
        team = {"kind": f"{facts['tier']}_team", "work_id": owner_id}
        evidence = {"team_check_request": request, "affected_work_id": owner_id, "obligation_evidence": facts}
        action = create_or_load_action(key, _KIND, root=root, attempt_bound=1, owning_team=team,
                                       evidence=evidence)
        if action.get("recovery_state") == "completed":
            return common
        budget = bind_incident_budget(key, key, action["incident"]["authoritative_generation"], {}, root=root)
        if budget["status"] != "active":
            common = _common(owner_id, "passive_wait", "original_incident_budget_unavailable",
                             facts, now=datetime.now(timezone.utc))
            _persist(root, owner_id, common, facts)
            return common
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
                common = _common(owner_id, "unavailable", "original_inquiry_evidence_unavailable",
                                 facts, now=datetime.now(timezone.utc))
                _persist(root, owner_id, common, facts)
        return common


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


def team_delivery_turn(scope_id, action_id, role, *, root):
    """Use the original incident's provider meter, not a free periodic turn."""
    from cascade.agent.types import IncidentProviderTurn
    from cascade.agent.errors import ProviderBudgetRefusedError
    from cascade.task.incident_budget import bind_incident_budget

    with task_lifecycle_lock(root=root):
        action = load_action(action_id, root=root)
        if not action or action.get("action_kind") != _KIND:
            return None, None
        recovery = action["recovery"]
        request = recovery["evidence"]["team_check_request"]
        if ((recovery.get("owning_team") or {}).get("work_id") != scope_id
                or action.get("recovery_state") != "awaiting_owner_decision"
                or not current_failure_matches(_saved(root, scope_id).get("observation"), request["dedup_key"])):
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
        return normal
    if len(events) != 1:
        return []
    event = events[0]
    from cascade.task.incident_budget import read_incident_budget
    with task_lifecycle_lock(root=root):
        action = load_action(event.payload.get("action_id", ""), root=root)
        if not action or action.get("action_kind") != _KIND:
            return []
        request = action["recovery"]["evidence"]["team_check_request"]
        if (action.get("recovery_state") != "awaiting_owner_decision"
                or (action["recovery"].get("owning_team") or {}).get("work_id") != work_id):
            return []
        budget = read_incident_budget(action["action_id"], root=root)
        if not budget or budget["status"] != "active" or budget["operations"]:
            return []
        outcome, reason, facts = _observe(root, work_id, action=action, executing=True)
        current = _common(work_id, outcome, reason, facts, now=datetime.now(timezone.utc))
        _persist(root, work_id, current, facts)
        return events if current_failure_matches(current, request["dedup_key"]) else []
