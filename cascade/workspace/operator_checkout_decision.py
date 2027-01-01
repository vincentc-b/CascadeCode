"""Bind operator checkout evidence to the original delivery gate and owner queue."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from cascade.board.errors import GitError, SchemaError
from cascade.task.action_recovery import (
    _read_payload, _write_payload, create_or_load_action,
    load_action, update_recovery_record,
)
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.task.operator_decisions import bounded_text, current_request, decision_generation
from cascade.workspace.errors import WorkspaceError

from .branch_synchronization import OperatorTrunkInspection, inspect_operator_trunk
from .operator_checkout_application import (
    REVIEW_PREFLIGHT, VERIFIED_CLOSEOUT, CheckoutApplicationResult, _APPLY_CHOICE,
    _fresh_checkout, checkout_application_evidence, reconcile_operator_checkout,
)
from .operator_checkout_recovery import (
    CheckoutRecoveryHold, _digest, _encode, _git, _load, _storage, _tree,
    capture_operator_checkout, rehearse_operator_checkout,
)

CHECKOUT_DECISION = "operator_checkout_decision"
_LEAVE = "leave_checkout_in_place"
_UNAVAILABLE = (GitError, OSError, SchemaError, WorkspaceError,
                ValueError, KeyError, TypeError, subprocess.SubprocessError)


def _gate_identity(root: Path, owner: str, gate: str) -> str:
    from cascade.review import epic_review_snapshot

    review = epic_review_snapshot(owner, root=root)
    if gate == REVIEW_PREFLIGHT:
        if review and review.review_url:
            raise CheckoutRecoveryHold("review_already_exists")
        return _digest(_encode([gate, owner]))
    if (gate != VERIFIED_CLOSEOUT or not review or review.forge_state != "merged"
            or not review.review_url or not review.accepted_merge_sha or not review.observed_target_sha):
        raise CheckoutRecoveryHold("accepted_review_unavailable")
    return _digest(_encode([
        gate, owner, review.generation, review.review_url, review.source_branch,
        review.target_branch, review.accepted_merge_sha, review.observed_target_sha,
    ]))


def verify_checkout_decision(root: Path, request: dict) -> None:
    """Require the exact admitted input and hash-bound rehearsal before saving."""
    _, gate, capture, rehearsal = request["evidence_ref"].split(":")
    directory = _storage(root) / capture
    manifest = _load(directory, capture)
    repository = directory / "git"
    raw = _git(repository, "cat-file", "blob",
               f"refs/cascade/recovery/rehearsal/{rehearsal}/result", private=True)
    classified = request["checkout_evidence"]["classified_rehearsal"]
    classification = _git(repository, "cat-file", "blob",
                          f"refs/cascade/recovery/rehearsal/{classified}/result", private=True)
    if (_digest(raw) != rehearsal or json.loads(raw)["capture"] != capture
            or _digest(classification) != classified or json.loads(classification)["capture"] != capture
            or request["checkout_evidence"]["checkout_generation"] != manifest["inspection_generation"]
            or request["checkout_evidence"]["target"] != manifest["target"]
            or request["checkout_evidence"]["gate_identity"] != _gate_identity(root, request["owner_id"], gate)
            or manifest["original_gate"] != gate or manifest["owner"]["id"] != request["owner_id"]
            or manifest["objective"] != request["objective"]):
        raise CheckoutRecoveryHold("checkout_binding_changed")
    fresh, state = _fresh_checkout(root, manifest, set(_tree(repository, manifest["target"], private=True)))
    if (fresh.generation != manifest["inspection_generation"]
            or fresh.local_sha != manifest["local"] or state != manifest["state"]):
        raise CheckoutRecoveryHold("checkout_changed")


def _safe_diff(capture, classified) -> list[str]:
    manifest = _load(capture.repository.parent, capture.capture_id)
    local = _tree(capture.repository, capture.local_sha, private=True)
    target = _tree(capture.repository, capture.target_sha, private=True)
    state = manifest["state"]
    # Use target-tracked names only. A path introduced by local work can itself
    # contain private material. Never include file contents or Git diagnostics.
    rows = []
    ordered = sorted(classified.intents, key=lambda row: row[1] != "conflicting")
    for number, (path, intent) in enumerate(ordered[:16], 1):
        name = path if path in target and re.fullmatch(r"[a-zA-Z0-9_./ -]{1,120}", path) else f"Path {number}"
        layers = [
            label for label, changed in (
                ("staged", state["stage"].get(path) != (list(local[path]) if path in local else None)),
                ("working", path in state["unstaged"]),
                ("untracked", path in state["untracked"]),
            ) if changed
        ]
        rows.append(f"{name} · {intent.replace('_', ' ')}" + (f" · {', '.join(layers)}" if layers else ""))
    omitted = len(classified.intents) - len(rows)
    if omitted:
        rows.append(f"{omitted} more changed paths retained in private recovery")
    return rows


def _publish(
    root: Path, owner: str, gate: str, inspection: OperatorTrunkInspection, action: dict | None,
) -> CheckoutApplicationResult | None:
    from .operator_decisions import publish_operator_request

    objective = (
        "Reconcile operator trunk so the Epic implementation review can be prepared."
        if gate == REVIEW_PREFLIGHT else
        "Reconcile operator trunk so Boss can verify the accepted Epic review."
    )
    gate_identity = _gate_identity(root, owner, gate)
    capture = capture_operator_checkout(root=root, inspection=inspection, owner_id=owner,
                                        objective=objective, original_gate=gate)
    classified = rehearse_operator_checkout(root=root, capture_id=capture.capture_id)
    # The first request is for a demonstrated intent conflict. Once an operator
    # has seen that request, changed dirty input needs an explicit new decision.
    if action is None and classified.prerequisite not in {"conflicting_intent", "ambiguous_intent"}:
        return None
    parked = rehearse_operator_checkout(root=root, capture_id=capture.capture_id, scope_paths=())
    if parked.prerequisite:
        raise CheckoutRecoveryHold(parked.prerequisite, capture.capture_id)
    evidence = checkout_application_evidence(gate, capture.capture_id, parked.rehearsal_id)
    action_id = f"{owner}:{gate}:operator_checkout"
    requests = action.get("operator_requests", {}) if action else {}
    predecessor = max(requests, key=lambda identity: requests[identity]["generation_index"], default=None)
    binding = {
        "affected_work_id": owner, "checkout_evidence": evidence, "gate_identity": gate_identity,
        "classified_rehearsal": classified.rehearsal_id,
        "predecessor": predecessor,
    }
    if action is None:
        action = create_or_load_action(
            action_id, CHECKOUT_DECISION, root=root, attempt_bound=1,
            recovery_state="awaiting_owner_decision",
            owning_team={"kind": "epic_team", "work_id": owner}, evidence=binding,
        )
    if action["recovery"]["evidence"] != binding:
        action = update_recovery_record(action_id, root=root, evidence=binding)
    result = publish_operator_request(
        action_id, root=root, owner_id=owner, role="epic_manager", generation=decision_generation(action),
        presentation={
            "objective": objective, "affected_ids": [owner], "evidence_ref": evidence,
            "decision": "Choose where to retain the operator work while the delivery gate waits.",
            "checkout_evidence": {
                "classified_rehearsal": classified.rehearsal_id,
                "checkout_generation": capture.inspection_generation,
                "gate_identity": gate_identity,
                "target": capture.target_sha,
                "safe_diff": _safe_diff(capture, classified),
            },
            "choices": [
                {"id": _APPLY_CHOICE, "label": "Retain work privately and align local trunk",
                 "consequence": "Preserve the original commits, index and working bytes in private recovery. "
                                "Set local trunk to the displayed target. Shared branches stay unchanged."},
                {"id": _LEAVE, "label": "Leave the checkout in place",
                 "consequence": "Keep the current checkout and private recovery. The delivery gate stays blocked."},
            ],
            "text_limit": 0,
        },
    )
    if not result.get("request"):
        raise CheckoutRecoveryHold("operator_request_unavailable", capture.capture_id)
    return CheckoutApplicationResult("waiting", capture.capture_id, parked.rehearsal_id,
                                     "Open Review and respond in War Room to choose a local outcome.")


def reconcile_checkout_decision(
    *, root: Path, owner_id: str, gate: str, inspection: OperatorTrunkInspection,
) -> CheckoutApplicationResult | None:
    """Discover a conflict, refresh stale material, or join the guarded writer."""
    if inspection.reason not in {None, "dirty_checkout", "diverged"}:
        return None
    try:
        with task_lifecycle_lock(root=root):
            action = load_action(f"{owner_id}:{gate}:operator_checkout", root=root)
            row = next((row for row in (action or {}).get("operator_requests", {}).values()
                        if current_request(action, row)), None)
            intent = (action or {}).get("checkout_applications", {}).get(
                row["request"]["request_id"] if row else ""
            )
            if row and row["request"]["checkout_evidence"]["gate_identity"] != _gate_identity(root, owner_id, gate):
                invalidate_checkout_decision(root, row["request"])
                row = None
            if row and (not intent or intent["state"] == "waiting"
                        or (intent["state"] == "applied" and not inspection.ok)
                        or intent["target"] != inspection.remote_sha):
                try:
                    verify_checkout_decision(root, row["request"])
                except _UNAVAILABLE:
                    invalidate_checkout_decision(root, row["request"])
                    row = None
            if not row and inspection.reason in {"dirty_checkout", "diverged"}:
                # Legacy requests already admitted on the same gate retain
                # their original authority and application path.
                if action is None:
                    existing = reconcile_operator_checkout(
                        root=root, owner_id=owner_id, gate=gate, target_sha=inspection.remote_sha,
                        accepted_sha=inspection.accepted_sha,
                    )
                    if existing is not None:
                        return existing
                return _publish(root, owner_id, gate, inspection, action)
            result = reconcile_operator_checkout(
                root=root, owner_id=owner_id, gate=gate, target_sha=inspection.remote_sha,
                accepted_sha=inspection.accepted_sha,
            )
            if (row and row.get("checkout_replayed") and row["answer"]["choice_id"] == _APPLY_CHOICE
                    and result and result.status == "waiting"
                    and inspection.reason in {"dirty_checkout", "diverged"}):
                try:
                    verify_checkout_decision(root, row["request"])
                except _UNAVAILABLE:
                    invalidate_checkout_decision(root, row["request"])
                    fresh = inspect_operator_trunk(root=root, target=inspection.target,
                                                  accepted_sha=inspection.accepted_sha,
                                                  expected_remote_sha=inspection.expected_remote_sha)
                    if fresh.reason in {"dirty_checkout", "diverged"}:
                        return _publish(root, owner_id, gate, fresh, action)
            return result
    except _UNAVAILABLE as exc:
        capture = exc.capture_id if isinstance(exc, CheckoutRecoveryHold) else None
        return CheckoutApplicationResult("waiting", capture or "", "",
                                         "Checkout evidence changed or is unavailable. Recheck the delivery gate.")


def refresh_refused_checkout_request(root: Path, request: dict) -> None:
    """Refresh display evidence after a live admission refusal, without applying it."""
    from cascade.review import epic_review_snapshot

    owner = request["owner_id"]
    _, gate, _, _ = request["evidence_ref"].split(":")
    with task_lifecycle_lock(root=root):
        action = load_action(request["action_id"], root=root)
        if not action or any(current_request(action, row) for row in action["operator_requests"].values()):
            return
        review = epic_review_snapshot(owner, root=root)
        closeout = gate == VERIFIED_CLOSEOUT and review is not None
        inspection = inspect_operator_trunk(
            root=root, target=review.target_branch if review else None,
            accepted_sha=review.accepted_merge_sha if closeout else None,
            expected_remote_sha=review.observed_target_sha if closeout else None,
        )
        if inspection.reason in {"dirty_checkout", "diverged"}:
            _publish(root, owner, gate, inspection, action)


def invalidate_checkout_decision(root: Path, request: dict) -> None:
    """Retain the original answer and prevent admission against refused evidence."""
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        row = payload["actions"][request["action_id"]]["operator_requests"][request["request_id"]]
        row["checkout_stale"] = True
        _write_payload(root, payload)


def replay_checkout_decision(work_id, event, *, root: Path) -> bool:
    """Consume the original owner's decision as a deterministic delivery action."""
    from cascade.boss.epic_complete import try_complete_epic_result
    from cascade.review import EpicTrunkPreflightError, preflight_epic_review_trunk
    from .operator_decisions import _authorized_row, operator_answer_event_ready

    action_id = event.payload.get("action_id")
    if not bounded_text(action_id, 512) or action_id.strip() != action_id:
        return False
    action = load_action(action_id, root=root)
    if not action or action["action_kind"] != CHECKOUT_DECISION:
        return False
    if not operator_answer_event_ready(work_id, event, root=root):
        return True
    with task_lifecycle_lock(root=root):
        _, row = _authorized_row(work_id, event.payload, root=root)
        if row is None:
            return True
        request = row["request"]
        payload = _read_payload(root)
        saved = payload["actions"][request["action_id"]]["operator_requests"][request["request_id"]]
        if not saved.get("checkout_replayed"):
            saved["checkout_replayed"] = True
            _write_payload(root, payload)
    if request["evidence_ref"].startswith(f"checkout:{REVIEW_PREFLIGHT}:"):
        try:
            preflight_epic_review_trunk(work_id, root=root)
        except EpicTrunkPreflightError:
            pass
    else:
        # Honor an existing explicit checkout choice independently of delivery.
        # Ordinary merge reconciliation never initiates a checkout application.
        from cascade.review import epic_review_snapshot
        from .branch_synchronization import synchronize_operator_trunk

        review = epic_review_snapshot(work_id, root=root)
        if (review and review.forge_state == "merged" and review.accepted_merge_sha
                and review.observed_target_sha and row["answer"]["choice_id"] == _APPLY_CHOICE):
            sync = synchronize_operator_trunk(
                root=root, target=review.target_branch, accepted_sha=review.accepted_merge_sha,
                expected_remote_sha=review.observed_target_sha, checkout_owner_id=work_id,
            )
            if sync.ok:
                record_checkout_gate(root, work_id, VERIFIED_CLOSEOUT, sync.recovery_ref, sync.remote_sha)
        if review and review.review_url:
            try_complete_epic_result(work_id, root=root)
    return True


def record_checkout_gate(root: Path, owner: str, gate: str, recovery_ref: str | None, target: str | None) -> None:
    """Retain the independent gate observation on the exact applied request."""
    if not recovery_ref:
        return
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        action = payload.get("actions", {}).get(f"{owner}:{gate}:operator_checkout") or {}
        for request_id, intent in action.get("checkout_applications", {}).items():
            row = action["operator_requests"][request_id]
            if (current_request(action, row) and intent["state"] == "applied"
                    and intent["target"] == target
                    and intent["evidence_ref"] == recovery_ref.replace("checkout:", f"checkout:{gate}:", 1)):
                if not intent.get("gate_verified"):
                    intent["gate_verified"] = True
                    _write_payload(root, payload)
                return
