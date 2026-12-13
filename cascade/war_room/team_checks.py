"""Bounded, passive projection of the existing team-delivery action ledger."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import time
from datetime import datetime, timezone
from pathlib import Path

from cascade.periodic_checks import material_generation, validate_observation
from cascade.task.action_recovery import _path
from cascade.workspace.integration_worktree import load_registry_readonly, merged_board_readonly

_MAX_LEDGER = 1024 * 1024
_MAX_ROWS = 100
OPERATOR_LEDGER_LIMIT = 8 * 1024 * 1024


def _bounded_json(path: Path, *, limit: int = _MAX_LEDGER):
    # Writers atomically replace this file; read one revision, without taking
    # a writer lock or creating a sidecar. Never open a device or FIFO.
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return {}
            data = stream.read(limit + 1)
        if len(data) > limit:
            return {}
        payload = json.loads(data)
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def _ledger(root):
    return _bounded_json(_path(root))


def _owners(root, payload, records):
    board = merged_board_readonly(root)
    registered = {entry.work_id for entry in load_registry_readonly(root)
                  if entry.kind in {"epic", "feature"}}
    actions = payload.get("actions")
    pending = set()
    if isinstance(actions, dict):
        for action in actions.values():
            if not isinstance(action, dict) or action.get("action_kind") != "team_delivery_check":
                continue
            recovery = action.get("recovery")
            owner = recovery.get("owning_team") if isinstance(recovery, dict) else None
            if (isinstance(owner, dict) and isinstance(owner.get("work_id"), str)
                    and action.get("recovery_state") != "completed"):
                pending.add(owner["work_id"])
    # A closing receipt can survive retirement of the registered checkout.
    # Keep the owner inspectable until independent closeout is terminal.
    closing = {key for key, record in records.items()
               if isinstance(record, dict)
               and ((record.get("kind") == "epic_close" and record.get("stage") != "completed")
                    or (key.startswith("feat_") and record.get("url")
                        and (not record.get("closed")
                             or ((record.get("forge_state") == "merged" or record.get("accepted_merge_sha"))
                                 and not record.get("completion_receipt")))))}
    return sorted((m for m in board.by_id.values()
                   if m.tier in {"epic", "feature"} and not m.cancelled_at
                   and m.status in {"active", "blocked", "completed"}
                   and (m.path.parent.name == "2_active" or m.id in registered or m.id in pending or m.id in closing)),
                  key=lambda m: m.id)


def _text(value, limit=512):
    return value if isinstance(value, str) and 0 < len(value.encode("utf-8")) <= limit else None


def _handoffs_valid(facts):
    rows = facts.get("handoffs")
    cursor = facts.get("cursor")
    return (type(cursor) is int and cursor >= 0 and isinstance(rows, list)
            and 0 < len(rows) <= 20
            and all(isinstance(row, list) and len(row) == 4
                    and isinstance(row[0], str) and re.fullmatch(r"(?:feat|task)_[A-Za-z0-9_-]{1,120}", row[0])
                    and type(row[1]) is int and type(row[2]) is int
                    and 0 <= row[1] < row[2] <= cursor
                    and isinstance(row[3], str) and re.fullmatch(r"[0-9a-f]{64}", row[3])
                    for row in rows))


def _team_check(owner, tier, payload, *, blocked=False):
    view = dict(check_id=f"team-delivery:{owner}", work_id=owner, owner_id=owner,
                owner_tier=tier, scope="owned_delivery", freshness="unknown",
                outcome="unavailable", reason="periodic_check_evidence_missing",
                next_prerequisite="await_stored_team_observation", restoration={"state": "not_observed"})
    if blocked:
        return {**view, "reason": "owner_lifecycle_not_eligible"}
    checks = payload.get("periodic_team_checks")
    row = checks.get(owner) if isinstance(checks, dict) else None
    if row is None:
        return view
    from cascade.watchdog.team_delivery import (
        LIFECYCLE_CADENCE_SECONDS, _PLANNING_DUE, _PLANNING_GATE, _PLANNING_SUCCESS, _material,
    )

    try:
        common = validate_observation(row["observation"])
        facts = row["evidence"]
        generation = common["material_generation"]
        planning = isinstance(facts, dict) and facts.get("obligation") == _PLANNING_GATE
        lifecycle = row.get("lifecycle", {})
        predicate = _PLANNING_SUCCESS if planning else (
            "original child handoffs consumed and exact closeout reconciliation receipt independently valid"
        )
        if (not isinstance(facts, dict) or len(json.dumps(row).encode()) > 32 * 1024
                or common["work_id"] != owner or common["owner_id"] != owner
                or common["owner_tier"] != tier or common["scope"] != view["scope"]
                or common["check_id"] != view["check_id"]
                or common["success_predicate"] != predicate
                or (common["outcome"] in {"healthy", "actionable_failure"}
                    and (facts.get("branch") != f"{'feat' if tier == 'feature' else 'epic'}/{owner}"
                         or not isinstance(facts.get("head"), str)
                         or not re.fullmatch(r"[0-9a-f]{40}", facts["head"])))
                or common["evidence_ref"] != f"team-delivery:{owner}:{generation}"
                or facts.get("owner_id") != owner or facts.get("tier", tier) != tier
                or material_generation(_material(facts)) != generation
                or datetime.fromisoformat(common["observed_at"]) > datetime.now(timezone.utc)):
            raise ValueError("invalid team observation")
        if common["outcome"] == "actionable_failure" and not (
            (not planning and common["reason"] == "closeout_reconciliation_receipt_due" and _handoffs_valid(facts))
            or (planning and tier == "epic" and common["reason"] == _PLANNING_DUE
                and facts.get("role") in {"epic_manager", "epic_architect"}
                and _text(facts.get("architecture_unit"))
                and re.fullmatch(r"[0-9a-f]{40}", str(facts.get("plan_revision"))))
        ):
            raise ValueError("missing exact obligation evidence")
        if common["outcome"] == "healthy" and (
                common["reason"] not in {"delivery_verified", "closeout_evidence_current"}
                or (common["reason"] == "closeout_evidence_current" and not _handoffs_valid(facts))):
            raise ValueError("missing exact healthy evidence")
        freshness_seconds = 60 + (LIFECYCLE_CADENCE_SECONDS if planning else 0)
        if (datetime.fromisoformat(common["fresh_until"]) -
                datetime.fromisoformat(common["observed_at"])).total_seconds() != freshness_seconds:
            raise ValueError("invalid team observation freshness window")
        # Include the timestamp rather than material alone: one current display
        # revision, even if a fresh pass observes the same obligation.
        token = "team:" + hashlib.sha256(json.dumps(common, sort_keys=True).encode()).hexdigest()
        fresh = datetime.now(timezone.utc) < datetime.fromisoformat(common["fresh_until"])
        cadence = row.get("cadence_seconds")
        enabled = row.get("schedule_enabled")
        if cadence is not None and (type(cadence) not in (int, float) or not math.isfinite(cadence) or cadence < 1):
            raise ValueError("invalid cadence")
        if enabled is not None and type(enabled) is not bool:
            raise ValueError("invalid schedule")
        view.update(common, freshness="current" if fresh else "stale", recheck_token=token,
                    cadence_seconds=cadence, schedule_enabled=enabled,
                    next_prerequisite=common["reason"] if common["outcome"] != "healthy" else None)
        if not fresh:
            view.update(outcome="unavailable", reason="periodic_check_expired",
                        next_prerequisite="refresh_team_observation")
        if isinstance(lifecycle, dict):
            view["lifecycle"] = {key: _text(lifecycle.get(key)) for key in (
                "classification", "accountable_role", "blocker", "last_progress_at",
                "last_progress_source", "last_action_id", "last_action_result", "next_check_at",
            )}
            age = lifecycle.get("age_seconds")
            view["lifecycle"]["age_seconds"] = age if type(age) is int and age >= 0 else None
            threshold = lifecycle.get("inactivity_seconds")
            view["lifecycle"]["inactivity_seconds"] = threshold if type(threshold) is int and threshold > 0 else None
        view["diagnostic"] = {
            "branch": _text(facts.get("branch")),
            "head": _text(facts.get("head"), 64),
            "cursor": facts.get("cursor") if type(facts.get("cursor")) is int and facts["cursor"] >= 0 else None,
        }
        actions = payload.get("actions", {})
        if not isinstance(actions, dict):
            raise ValueError("invalid action ledger")
        # Exact request generation only. A later observation cannot make an
        # older unverified request look restored.
        action_id = f"{owner}:team_delivery:{generation}"
        action = actions.get(action_id)
        request_generation = generation
        if action is None:
            # Live/join/changed evidence can have a different generation
            # while the original action remains outstanding. Preserve that
            # request's identity without attributing it to the current check.
            pending = [(key, value) for key, value in actions.items()
                       if key.startswith(f"{owner}:team_delivery:")
                       and isinstance(value, dict) and value.get("action_kind") == "team_delivery_check"
                       and value.get("recovery_state") != "completed"]
            if len(pending) == 1:
                action_id, action = pending[0]
                request_generation = action_id.rsplit(":", 1)[-1]
            elif len(pending) > 1:
                view["restoration"] = {"state": "unavailable", "reason": "ambiguous_original_request",
                                       "delivery_verified": False}
        if action is None and planning and common["reason"] == "human_plan_approval_pending":
            last_id = lifecycle.get("last_action_id")
            if isinstance(last_id, str) and last_id.startswith(f"{owner}:team_delivery:"):
                action = actions.get(last_id)
                action_id, request_generation = last_id, last_id.rsplit(":", 1)[-1]
        if action is not None:
            if not isinstance(action, dict) or action.get("action_id") != action_id or action.get("action_kind") != "team_delivery_check":
                raise ValueError("invalid team action")
            request = action["recovery"]["evidence"]["team_check_request"]
            original = validate_observation(request["observation"])
            if (not re.fullmatch(r"[0-9a-f]{64}", request_generation)
                    or request["dedup_key"] != request_generation
                    or original["material_generation"] != request_generation
                    or original["owner_id"] != owner or original["work_id"] != owner
                    or original["scope"] != "owned_delivery"
                    or action["recovery"]["owning_team"] != {"kind": f"{tier}_team", "work_id": owner}
                    or not _text(action.get("recovery_state"), 80)):
                raise ValueError("mismatched team request")
            receipt = action.get("check_restoration")
            original_facts = request.get("obligation_evidence", {})
            current_sign_offs = facts.get("sign_offs", {})
            same_proof = (
                planning and original_facts.get("obligation") == _PLANNING_GATE
                and common["reason"] == "human_plan_approval_pending"
                and isinstance(receipt, dict) and _text(receipt.get("evidence_snapshot_id"))
                and receipt["evidence_snapshot_id"] == current_sign_offs.get(original_facts.get("role"))
                and all(current_sign_offs.get(role) == snapshot
                        for role, snapshot in original_facts.get("sign_offs", {}).items())
                and all(original_facts.get(key) == facts.get(key) for key in (
                    "plan_revision", "architecture_unit", "owner_path", "branch"
                ))
            )
            current_restoration = fresh and (request_generation == generation or same_proof)
            incident = action.get("incident")
            repair_generation = _text(incident.get("authoritative_generation"), 128) if isinstance(incident, dict) else None
            view["request"] = {"action_id": action_id, "generation": request_generation,
                               "repair_generation": repair_generation,
                               "state": _text(action.get("recovery_state"), 80)}
            view["restoration"] = {"state": "pending" if current_restoration else "stale", "delivery_verified": False}
            if receipt is not None:
                if (not isinstance(receipt, dict) or receipt.get("original_generation") != request_generation
                        or type(receipt.get("verified")) is not bool or receipt.get("delivery_verified") is not False
                        or not _text(receipt.get("reason"))
                        or (receipt["verified"] and receipt["reason"] != (
                            "exact_epic_role_receipt_proven" if request.get("obligation") == _PLANNING_GATE
                            else "exact_closeout_receipt_and_handoffs_proven"))):
                    raise ValueError("invalid independent restoration")
                view["restoration"] = {
                    "state": ("restored" if receipt["verified"] and action.get("recovery_state") == "completed"
                              else "pending") if current_restoration else "stale",
                    "reason": receipt["reason"], "delivery_verified": False}
        reason = common["reason"]
        view["classification"] = (
            "unavailable" if view["outcome"] == "unavailable" else
            "healthy" if view["outcome"] == "healthy" else
            "owner_failure" if view["outcome"] == "actionable_failure" else
            "operator_prerequisite" if reason in {"operator_trunk_reconciliation_required",
                "owner_branch_drift_preserve_checkout", "dirty_owned_checkout_unproved_provenance"} else
            "live_or_join" if reason in {"live_owner", "child_writer_live", "join_existing_owner_action",
                "resume_durable_queue", "resume_durable_checkpoint"} else
            "approval_wait" if "approval" in reason or "human_" in reason else
            "dependency_wait" if "dependency" in reason or "child_" in reason else
            "provider_wait" if "provider" in reason else "external_or_owner_wait")
        return view
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        return dict(check_id=f"team-delivery:{owner}", work_id=owner, owner_id=owner,
                    owner_tier=tier, scope="owned_delivery", freshness="unknown",
                    outcome="unavailable", reason="periodic_check_evidence_invalid",
                    next_prerequisite="await_stored_team_observation", restoration={"state": "not_observed"})


def operator_request_verification(payload, result, checks):
    """Read the independent outcome for the exact queued decision."""
    checkout = result.get("checkout_outcome")
    if checkout:
        return checkout["boss_verification"]
    if not (result["saved"] and result["queued"]):
        return "not_observed"
    request = result["request"]
    owner = request["owner_id"]
    if owner not in checks:
        tier = "epic" if owner.startswith("epic_") else "feature"
        checks[owner] = _team_check(owner, tier, payload)
    check = checks[owner]
    original = check.get("request", {})
    if (original.get("action_id") != request["action_id"]
            or original.get("repair_generation") != request["generation"]):
        return "not_observed"
    action = payload["actions"][request["action_id"]]
    rows = action.get("operator_requests")
    row = rows.get(request["request_id"]) if isinstance(rows, dict) else None
    history = action.get("incident_history") or []
    if (not isinstance(row, dict) or row.get("request") != request or not row.get("answer")
            or not row.get("queued_at")
            or not isinstance(history, list) or row.get("generation_index") != len(history)):
        return "not_observed"
    return check["restoration"]["state"]


def work_delivery_views(root: Path, metas) -> dict:
    """Project stored observations and decision links for board and plan metadata."""
    from cascade.war_room.operator_requests import operator_request_summaries

    owners = {meta.id: meta for meta in metas if meta.tier in {"epic", "feature"}}
    if not owners:
        return {}
    # The decision reader permits up to 8 MiB of the same atomic ledger.
    payload = _bounded_json(_path(root), limit=OPERATOR_LEDGER_LIMIT)
    requests = operator_request_summaries(payload, set(owners))
    checks = payload.get("periodic_team_checks")
    views = {}
    for work_id, meta in owners.items():
        view = {}
        if isinstance(checks, dict) and work_id in checks:
            view["periodic_check"] = _team_check(meta.id, meta.tier, payload, blocked=meta.status == "blocked")
        if work_id in requests:
            view["operator_requests"] = requests[work_id]
        if view:
            views[work_id] = view
    return views


def team_delivery_views(root: Path) -> dict:
    """One bounded response for active/closing owners, including absent checks."""
    from cascade.review import epic_review_snapshot_from_record
    from cascade.war_room.serialize import epic_review_snapshot_to_dict
    payload = _ledger(root)
    records = _review_records(root)
    owners = _owners(root, payload, records)
    from cascade.war_room.operator_requests import operator_request_summaries

    displayed = owners[:_MAX_ROWS]
    decisions = operator_request_summaries(payload, {meta.id for meta in displayed})
    rows = []
    for meta in displayed:
        row = {
            "id": meta.id,
            "periodic_check": _team_check(meta.id, meta.tier, payload, blocked=meta.status == "blocked"),
        }
        if meta.id in decisions:
            row["operator_requests"] = decisions[meta.id]
        if meta.tier == "epic":
            try:
                snapshot = epic_review_snapshot_from_record(records.get(meta.id))
                row["post_merge_delivery"] = (
                    epic_review_snapshot_to_dict(snapshot)["delivery"] if snapshot else
                    {"accepted_merge": {"state": "unavailable"}, "trunk_sync": {"state": "unavailable"}})
            except (ValueError, TypeError, OSError, AttributeError):
                row["post_merge_delivery"] = {"trunk_sync": {"state": "unavailable"}}
        rows.append(row)
    return {"team_checks": rows, "team_checks_omitted": max(0, len(owners) - _MAX_ROWS)}


def _review_records(root):
    from cascade.review import _state_path
    from cascade.workspace.integration_worktree import locate_trunk
    return _bounded_json(_state_path(locate_trunk(root)))


def recheck_team_delivery(root: Path, owner_id: str, token: str) -> dict:
    """Recognize only a current persisted token; serialize with scheduled passes."""
    from cascade.task.lifecycle_lock import task_lifecycle_lock
    from cascade.watchdog.team_delivery import reconcile_owner_delivery
    payload = _ledger(root)
    meta = next((m for m in _owners(root, payload, _review_records(root)) if m.id == owner_id), None)
    if (meta is None or meta.status == "blocked"
            or _team_check(meta.id, meta.tier, payload).get("recheck_token") != token):
        return {"outcome": "refused", "reason": "team_observation_changed_refresh"}
    with task_lifecycle_lock(root=root):
        payload = _ledger(root)
        meta = next((m for m in _owners(root, payload, _review_records(root)) if m.id == owner_id), None)
        if (meta is None or meta.status == "blocked"
                or _team_check(meta.id, meta.tier, payload).get("recheck_token") != token):
            return {"outcome": "refused", "reason": "team_observation_changed_refresh"}
        return reconcile_owner_delivery(root, owner_id, deadline=time.monotonic() + 15, admit=False)
