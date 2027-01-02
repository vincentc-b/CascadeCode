"""Durable recovery records for logical lifecycle actions.

Records live in the existing lifecycle sidecar (.cascade/executions.json), under
an additive actions key. This keeps recovery on the same locking and atomic
replacement boundary as task execution health.
"""

from __future__ import annotations

import json
import hashlib
import os
import stat
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Mapping

from cascade.board_changes import board_changed
from cascade.board.context import resolve_root
from cascade.board.work_ids import parse_work_id_parts
from cascade.task.lifecycle_lock import (
    lifecycle_root,
    task_lifecycle_lock,
    task_lifecycle_read_lock,
)
from cascade.watchdog.incidents import (
    append_generation_history,
    authoritative_generation,
    incident_record,
    transition_receipt_v1,
)

FailureClassification = Literal[
    "deterministic_repair",
    "transient_retry",
    "parent_lifecycle_mismatch",
    "owner_decision",
    "human_gate",
    "terminal_blocker",
]
RecoveryState = Literal[
    "failed",
    "routing",
    "investigating",
    "pending",
    "running",
    "retryable",
    "repaired",
    "repairing",
    "ready_to_resume",
    "resuming",
    "awaiting_owner_decision",
    "awaiting_human_gate",
    "blocked",
    "completed",
]
AttemptOutcome = Literal["succeeded", "failed", "cancelled"]
PreconditionState = Literal["pending", "repaired", "unrepairable"]
DecisionOwner = Literal["task_team", "feature_team", "epic_team"]
ReconciliationOutcome = Literal["resume", "safe_retry", "already_completed", "blocker"]
RepairOperation = Literal[
    "validate_checkout",
    "restore_abort_state",
    "refresh_branch_heads",
    "safe_synchronize",
]

_CLASSIFICATIONS = frozenset(FailureClassification.__args__)
_STATES = frozenset(RecoveryState.__args__)
_OUTCOMES = frozenset(AttemptOutcome.__args__)
_PRECONDITION_STATES = frozenset(PreconditionState.__args__)
_DECISION_OWNERS = frozenset(DecisionOwner.__args__)
_REPAIR_OPERATIONS = frozenset(RepairOperation.__args__)


class ActionRecoveryError(ValueError):
    """An action recovery transition cannot be recorded."""


class ActionRecoveryUnavailable(ActionRecoveryError):
    """The canonical action ledger exists but cannot be read safely."""


class ActionNotFound(ActionRecoveryError):
    """The requested durable action does not exist."""


class AttemptAlreadyFinalized(ActionRecoveryError):
    """An attempt outcome is immutable once it has been finalized."""


class ActionFailure(ActionRecoveryError):
    """An executor-reported failure with a durable recovery classification."""

    def __init__(
        self,
        classification: FailureClassification,
        message: str = "action failed",
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.classification = classification
        self.metadata = _validate_metadata(metadata, field="failure metadata")


@dataclass(frozen=True)
class ActionContext:
    """Stable information for an executor's idempotent downstream effect."""

    action_id: str
    attempt_number: int
    idempotency_key: str


@dataclass(frozen=True)
class ActionResult:
    """An explicit outcome returned by an action executor."""

    outcome: AttemptOutcome = "succeeded"
    classification: FailureClassification | None = None
    metadata: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class ActionReconciliation:
    """One persisted, mutually-exclusive restart decision for an action.

    ``resume`` retains useful local rebase state, while ``safe_retry`` means
    the checkpoint's pre-mutation source is still checked out.  The other two
    outcomes deliberately prevent another side effect.
    """

    outcome: ReconciliationOutcome
    reason: str
    action_id: str
    checkpoint_id: str | None
    local_head: str | None
    remote_head: str | None
    affected_paths: tuple[str, ...] = ()
    resume_instructions: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome,
            "reason": self.reason,
            "action_id": self.action_id,
            "checkpoint_id": self.checkpoint_id,
            "local_head": self.local_head,
            "remote_head": self.remote_head,
            "affected_paths": list(self.affected_paths),
            "resume_instructions": self.resume_instructions,
        }


def _path(root: Path) -> Path:
    return lifecycle_root(root) / ".cascade" / "executions.json"


def _iso(now: datetime | None) -> str:
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()


def _read_payload(root: Path) -> dict[str, Any]:
    path = _path(root)
    if not path.exists():
        return {}
    try:
        # Lifecycle sidecars are atomically-written regular files.  Refuse
        # devices/FIFOs instead of letting an observer or recovery worker
        # block forever while merely projecting local authority.
        if not stat.S_ISREG(path.stat().st_mode):
            raise ActionRecoveryUnavailable(
                "canonical action ledger is not a regular file"
            )
        value = json.loads(path.read_text(encoding="utf-8"))
    except ActionRecoveryUnavailable:
        raise
    except (OSError, json.JSONDecodeError) as exc:
        raise ActionRecoveryUnavailable(
            "canonical action ledger is unreadable"
        ) from exc
    return dict(value) if isinstance(value, dict) else {}


def _write_payload(root: Path, payload: Mapping[str, Any]) -> None:
    path = _path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, text=True
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, separators=(",", ":")))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        board_changed()
    finally:
        Path(temporary).unlink(missing_ok=True)


def _actions(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    actions = payload.get("actions")
    if not isinstance(actions, dict):
        return {}
    return {
        str(identity): dict(action)
        for identity, action in actions.items()
        if isinstance(action, dict)
    }


def _validate_identity(identity: str) -> None:
    if not identity or identity.strip() != identity:
        raise ActionRecoveryError("action identity must be a nonempty stable string")


def _validate_choice(value: str, choices: frozenset[str], *, field: str) -> None:
    if value not in choices:
        raise ActionRecoveryError(f"unknown {field}: {value}")


def _validate_metadata(
    metadata: Mapping[str, Any] | None, *, field: str
) -> dict[str, Any]:
    if metadata is None:
        return {}
    if not isinstance(metadata, Mapping):
        raise ActionRecoveryError(f"{field} must be a mapping")
    try:
        encoded = json.dumps(dict(metadata))
    except (TypeError, ValueError) as exc:
        raise ActionRecoveryError(f"{field} must be JSON serializable") from exc
    return json.loads(encoded)


def _copy(action: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(action))


def _action_work_ids(action: Mapping[str, Any]) -> tuple[str | None, tuple[str, ...]]:
    recovery = action.get("recovery") if isinstance(action.get("recovery"), Mapping) else {}
    metadata = action.get("metadata") if isinstance(action.get("metadata"), Mapping) else {}
    evidence = recovery.get("evidence") if isinstance(recovery.get("evidence"), Mapping) else {}
    owner = recovery.get("owning_team") if isinstance(recovery.get("owning_team"), Mapping) else {}
    candidates = (
        evidence.get("affected_work_id"), metadata.get("affected_work_id"),
        metadata.get("task_id"), metadata.get("feature_id"), metadata.get("epic_id"),
        owner.get("work_id"), str(action.get("action_id") or "").split(":", 1)[0],
    )
    affected = tuple(dict.fromkeys(
        item for item in candidates if isinstance(item, str) and _work_tier(item) is not None
    ))
    graph_id = owner.get("work_id") if isinstance(owner.get("work_id"), str) else None
    return graph_id, affected


def _append_action_transition(
    action: dict[str, Any],
    transition_kind: str,
    *,
    occurred_at: str | None,
    attempt_number: int | None = None,
    claim_id: str | None = None,
    safe_payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Append one immutable receipt while the authoritative action is locked."""

    receipts = [dict(item) for item in action.get("transition_receipts", []) if isinstance(item, Mapping)]
    sequence = len(receipts) + 1
    incident = action.get("incident") if isinstance(action.get("incident"), Mapping) else {}
    generation = incident.get("authoritative_generation")
    if not isinstance(generation, str):
        seed = f"{action.get('action_id')}:{action.get('action_kind')}"
        generation = "sha256:" + hashlib.sha256(seed.encode()).hexdigest()
    graph_id, affected = _action_work_ids(action)
    action_id = str(action.get("action_id"))
    receipt = transition_receipt_v1(
        source_kind="task_action",
        source_key=action_id,
        action=str(action.get("action_kind") or "action_recovery"),
        action_id=action_id,
        original_incident_id=(
            str(incident["original_incident_id"])
            if incident.get("original_incident_id") is not None else None
        ),
        generation=generation,
        graph_id=graph_id,
        affected_work_ids=affected,
        attempt_number=attempt_number,
        claim_id=claim_id,
        sequence=sequence,
        transition_kind=transition_kind,
        occurred_at=occurred_at,
        source_reference=f"executions.json#actions/{action_id}/transition_receipts/{sequence}",
        safe_payload=safe_payload,
    )
    receipts.append(receipt)
    action["transition_receipts"] = receipts
    return receipt


def _notify_transition(repo: Path, receipt: Mapping[str, Any], snapshot: Mapping[str, Any]) -> None:
    """Invoke the optional publisher only after the caller releases its lock."""

    from cascade.recovery_progress.notifications import notify_committed_transition

    try:
        notify_committed_transition(repo, receipt, snapshot)
    except Exception:
        # Tests or downstream integrations may replace the wrapper itself.  A
        # notification is never repair authority and cannot change the commit.
        pass


def _validate_lifecycle_state(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ActionRecoveryError("lifecycle state must be a nonempty string")
    return value


def _validate_owning_team(value: Mapping[str, Any] | None) -> dict[str, str] | None:
    """Validate the durable owner without coupling recovery to board documents."""

    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ActionRecoveryError("owning team must be a mapping")
    kind = value.get("kind")
    work_id = value.get("work_id")
    _validate_choice(kind, _DECISION_OWNERS, field="owning team kind")
    if not isinstance(work_id, str) or not work_id or work_id.strip() != work_id:
        raise ActionRecoveryError("owning team work_id must be a nonempty string")
    return {"kind": kind, "work_id": work_id}


def _validate_human_blocker(value: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Keep a human gate actionable after the process that observed it exits."""

    if value is None:
        return None
    details = _validate_metadata(value, field="human blocker")
    required = ("code", "message", "required_action")
    if any(
        not isinstance(details.get(key), str) or not details[key].strip()
        for key in required
    ):
        raise ActionRecoveryError(
            "human blocker needs nonempty code, message, and required_action"
        )
    return details


def _recovery_record(
    action_id: str,
    action_kind: str,
    *,
    lifecycle_state: str | None = None,
    owning_team: Mapping[str, Any] | None = None,
    evidence: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    retry_marker: Mapping[str, Any] | None = None,
    routing_marker: Mapping[str, Any] | None = None,
    human_blocker: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the additive durable context shared by lifecycle actions.

    ``metadata`` remains deliberately application-defined for compatibility.
    This separately named record holds the facts needed to resume a branch or
    lifecycle request without reconstructing them from transient process state.
    """

    return {
        "original_action": {"action_id": action_id, "action_kind": action_kind},
        "lifecycle_state": _validate_lifecycle_state(lifecycle_state),
        "owning_team": _validate_owning_team(owning_team),
        "evidence": _validate_metadata(evidence, field="evidence"),
        "provenance": _validate_metadata(provenance, field="provenance"),
        "retry_marker": _validate_metadata(retry_marker, field="retry marker"),
        "routing_marker": _validate_metadata(routing_marker, field="routing marker"),
        "human_blocker": _validate_human_blocker(human_blocker),
    }


def create_or_load_action(
    action_id: str,
    action_kind: str,
    *,
    root: Path,
    attempt_bound: int,
    recovery_state: RecoveryState = "pending",
    failure_classification: FailureClassification | None = None,
    metadata: Mapping[str, Any] | None = None,
    lifecycle_state: str | None = None,
    owning_team: Mapping[str, Any] | None = None,
    evidence: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    retry_marker: Mapping[str, Any] | None = None,
    routing_marker: Mapping[str, Any] | None = None,
    human_blocker: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Create one action by stable identity, or return its original durable record."""

    _validate_identity(action_id)
    if not action_kind or action_kind.strip() != action_kind:
        raise ActionRecoveryError("action kind must be a nonempty string")
    if attempt_bound < 1:
        raise ActionRecoveryError("attempt bound must be positive")
    if recovery_state not in _STATES:
        raise ActionRecoveryError(f"unknown recovery state: {recovery_state}")
    if (
        failure_classification is not None
        and failure_classification not in _CLASSIFICATIONS
    ):
        raise ActionRecoveryError(
            f"unknown failure classification: {failure_classification}"
        )
    initial_metadata = _validate_metadata(metadata, field="metadata")
    recovery = _recovery_record(
        action_id,
        action_kind,
        lifecycle_state=lifecycle_state,
        owning_team=owning_team,
        evidence=evidence,
        provenance=provenance,
        retry_marker=retry_marker,
        routing_marker=routing_marker,
        human_blocker=human_blocker,
    )
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        existing = actions.get(action_id)
        if existing is not None:
            if existing.get("action_kind") != action_kind:
                raise ActionRecoveryError(
                    f"action identity {action_id!r} already belongs to a different kind"
                )
            return _copy(existing)

        created = _iso(now)
        action = {
            "action_id": action_id,
            "action_kind": action_kind,
            "recovery_state": recovery_state,
            "failure_classification": failure_classification,
            "attempt_count": 0,
            "attempt_bound": attempt_bound,
            "metadata": initial_metadata,
            "recovery": recovery,
            "idempotency_key": action_id,
            "execution_claim": None,
            "created_at": created,
            "updated_at": created,
            "attempts": [],
        }
        _refresh_incident(action, now=now)
        receipt = _append_action_transition(
            action,
            "created",
            occurred_at=created,
            safe_payload={"recovery_state": recovery_state},
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        committed = _copy(action)
    _notify_transition(repo, receipt, committed)
    return committed


def update_recovery_record(
    action_id: str,
    *,
    root: Path,
    lifecycle_state: str | None = None,
    owning_team: Mapping[str, Any] | None = None,
    evidence: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    retry_marker: Mapping[str, Any] | None = None,
    routing_marker: Mapping[str, Any] | None = None,
    human_blocker: Mapping[str, Any] | None = None,
    clear_human_blocker: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Persist new lifecycle evidence without replacing the original request.

    Each supplied mapping replaces only its corresponding context field.  This
    makes retries and owner handoffs additive at the action boundary while
    preserving historical user files, approvals, and application ``metadata``.
    ``clear_human_blocker`` is explicit so an empty update cannot accidentally
    erase an unresolved human gate.
    """

    _validate_identity(action_id)
    if clear_human_blocker and human_blocker is not None:
        raise ActionRecoveryError("cannot set and clear a human blocker together")
    validated = {
        "lifecycle_state": _validate_lifecycle_state(lifecycle_state),
        "owning_team": _validate_owning_team(owning_team),
        "evidence": _validate_metadata(evidence, field="evidence")
        if evidence is not None
        else None,
        "provenance": _validate_metadata(provenance, field="provenance")
        if provenance is not None
        else None,
        "retry_marker": _validate_metadata(retry_marker, field="retry marker")
        if retry_marker is not None
        else None,
        "routing_marker": _validate_metadata(routing_marker, field="routing marker")
        if routing_marker is not None
        else None,
        "human_blocker": _validate_human_blocker(human_blocker),
    }
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        action_kind = action.get("action_kind")
        if not isinstance(action_kind, str):
            raise ActionRecoveryError("action has no valid action kind")
        # Records written before this extension are valid.  Materialize the
        # additive context on their first update, retaining every old field.
        recovery = _recovery_record(action_id, action_kind)
        if isinstance(action.get("recovery"), Mapping):
            recovery.update(
                _validate_metadata(action["recovery"], field="recovery record")
            )
        original = recovery.get("original_action")
        if original != {"action_id": action_id, "action_kind": action_kind}:
            raise ActionRecoveryError(
                "recovery record cannot change original action identity"
            )
        for field, value in validated.items():
            if value is not None:
                recovery[field] = value
        if clear_human_blocker:
            recovery["human_blocker"] = None
        stamped = _iso(now)
        action.update(recovery=recovery, updated_at=stamped)
        _refresh_incident(action, now=now)
        receipt = _append_action_transition(
            action,
            "routing_updated",
            occurred_at=stamped,
            safe_payload={
                "lifecycle_state": recovery.get("lifecycle_state"),
                "routing_status": (
                    recovery.get("routing_marker", {}).get("status")
                    if isinstance(recovery.get("routing_marker"), Mapping) else None
                ),
            },
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 3)
        payload["actions"] = actions
        _write_payload(repo, payload)
        committed = _copy(action)
    _notify_transition(repo, receipt, committed)
    return committed


def replace_action_metadata(
    action_id: str, metadata: Mapping[str, Any], *, root: Path
) -> dict[str, Any]:
    """Atomically replace an action's descriptive, non-control metadata.

    Validation evidence is descriptive: it identifies the commit/base pair the
    queued merge represents, while recovery state and completed attempts remain
    immutable.  Replacing it lets a later green validation supersede stale
    evidence without creating a second queue item for the same Task.
    """

    _validate_identity(action_id)
    replacement = _validate_metadata(metadata, field="metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        action["metadata"] = replacement
        _refresh_incident(action)
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def merge_action_metadata(
    action_id: str, updates: Mapping[str, Any], *, root: Path
) -> dict[str, Any]:
    """Atomically merge descriptive fields without losing concurrent evidence."""

    _validate_identity(action_id)
    additions = _validate_metadata(updates, field="metadata updates")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        metadata = _validate_metadata(action.get("metadata") or {}, field="metadata")
        metadata.update(additions)
        action["metadata"] = metadata
        _refresh_incident(action)
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def load_action(action_id: str, *, root: Path) -> dict[str, Any] | None:
    """Load a durable action and its complete append-only attempt history."""

    _validate_identity(action_id)
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        action = _actions(_read_payload(repo)).get(action_id)
    return _copy(action) if action is not None else None


def derive_recovery_owner(
    *,
    affected_work_id: str,
    intended_target_ref: str | None,
    root: Path,
    cross_feature: bool = False,
) -> dict[str, str] | None:
    """Derive the team which owns a failed integration boundary.

    The target is authoritative: a Feature target belongs to that Feature
    Team, while an Epic/trunk target belongs to the Epic Team.  Returning
    ``None`` deliberately fails closed when the durable board cannot prove an
    owner; callers persist that condition as a routing blocker.
    """

    target = (intended_target_ref or "").removeprefix("refs/heads/")
    if target.startswith("feat/") and not cross_feature:
        feature_id = target.removeprefix("feat/")
        return {"kind": "feature_team", "work_id": feature_id} if feature_id else None
    if target.startswith("epic/"):
        epic_id = target.removeprefix("epic/")
        return {"kind": "epic_team", "work_id": epic_id} if epic_id else None

    # A trunk promotion belongs to the Epic that is being promoted.  For
    # non-targeted actions, recover the parent from the board only when it is
    # unambiguous; this keeps malformed or stale work ids from being routed.
    try:
        from cascade.board.store import read_doc

        doc = read_doc(affected_work_id, root=resolve_root(root))
    except Exception:
        return None
    if doc.meta.tier == "epic":
        return {"kind": "epic_team", "work_id": doc.meta.id}
    if doc.meta.tier == "feature" and doc.meta.parent:
        return {"kind": "epic_team", "work_id": doc.meta.parent}
    if doc.meta.tier == "task" and doc.meta.parent and not cross_feature:
        return {"kind": "feature_team", "work_id": doc.meta.parent}
    return None


def capture_and_route_action_failure(
    action_id: str,
    action_kind: str,
    *,
    affected_work_id: str,
    intended_target_ref: str | None,
    root: Path,
    failure_code: str,
    safe_summary: str,
    evidence: Mapping[str, Any] | None = None,
    provenance: Mapping[str, Any] | None = None,
    conflicting_paths: list[str] | tuple[str, ...] = (),
    attempt_bound: int = 100,
    cross_feature: bool = False,
    owning_team: Mapping[str, Any] | None = None,
    review_id: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Durably capture a first failure and enqueue one owning-team inquiry.

    The queue has no separate idempotency API, so the event carries a stable
    investigation id and is checked while holding the same process lock as its
    recovery marker.  A crash after the append but before the marker is written
    is repaired by that check on the next call; a marker is never written before
    the event exists.  Subsequent retries return the original episode unchanged.
    """

    _validate_identity(action_id)
    _validate_identity(affected_work_id)
    if not isinstance(failure_code, str) or not failure_code.strip():
        raise ActionRecoveryError("failure code must be a nonempty string")
    if not isinstance(safe_summary, str) or not safe_summary.strip():
        raise ActionRecoveryError("safe summary must be a nonempty string")
    if any(not isinstance(path, str) or not path for path in conflicting_paths):
        raise ActionRecoveryError("conflicting paths must be nonempty strings")
    if review_id is not None:
        _validate_identity(review_id)

    repo = resolve_root(root)
    create_or_load_action(
        action_id,
        action_kind,
        root=repo,
        attempt_bound=attempt_bound,
        lifecycle_state="failed",
        evidence=evidence,
        provenance=provenance,
        now=now,
    )
    owner = (
        _validate_owning_team(owning_team)
        if owning_team is not None
        else derive_recovery_owner(
            affected_work_id=affected_work_id,
            intended_target_ref=intended_target_ref,
            root=repo,
            cross_feature=cross_feature,
        )
    )
    investigation_id = f"recovery:{action_id}"
    failure_evidence = _validate_metadata(evidence, field="evidence")
    failure_evidence = {
        **failure_evidence,
        "failure_code": failure_code,
        "safe_summary": safe_summary,
        "conflicting_paths": list(conflicting_paths),
        "affected_work_id": affected_work_id,
        "intended_target_ref": intended_target_ref,
        "review_id": review_id,
    }
    failure_provenance = _validate_metadata(provenance, field="provenance")

    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:  # Defensive: create_or_load above is durable.
            raise ActionNotFound(action_id)
        action_recovery = dict(action.get("recovery") or {})
        marker = action_recovery.get("routing_marker")
        if (
            isinstance(marker, Mapping)
            and marker.get("investigation_id") == investigation_id
        ):
            durable_owner = action_recovery.get("owning_team")
            if (
                action.get("recovery_state") == "awaiting_owner_decision"
                and isinstance(durable_owner, Mapping)
                and durable_owner.get("kind") in _DECISION_OWNERS
                and isinstance(durable_owner.get("work_id"), str)
            ):
                durable_evidence = action_recovery.get("evidence")
                stored = (
                    durable_evidence if isinstance(durable_evidence, Mapping) else {}
                )
                _enqueue_recovery_request_if_missing(
                    str(durable_owner["work_id"]),
                    investigation_id=investigation_id,
                    action_id=action_id,
                    action_kind=action_kind,
                    affected_work_id=str(
                        stored.get("affected_work_id") or affected_work_id
                    ),
                    failure_code=str(stored.get("failure_code") or failure_code),
                    safe_summary=str(stored.get("safe_summary") or safe_summary),
                    conflicting_paths=tuple(
                        stored.get("conflicting_paths") or conflicting_paths
                    ),
                    intended_target_ref=stored.get(
                        "intended_target_ref", intended_target_ref
                    ),
                    owner_kind=str(durable_owner["kind"]),
                    review_id=str(stored.get("review_id") or review_id or "") or None,
                    root=repo,
                    now=now,
                )
                if review_id is not None and marker.get("review_id") is None:
                    action_recovery["routing_marker"] = {
                        **dict(marker),
                        "review_id": review_id,
                        "request": {
                            "action_id": action_id,
                            "review_id": review_id,
                            "owner_kind": durable_owner["kind"],
                            "owner_work_id": durable_owner["work_id"],
                        },
                    }
                    action_recovery["evidence"] = {
                        **dict(stored),
                        "review_id": review_id,
                    }
                    action["recovery"] = action_recovery
                    actions[action_id] = action
                    payload["actions"] = actions
                    _write_payload(repo, payload)
            return _copy(action)

        stamped = _iso(now)
        if owner is None:
            blocker = {
                "code": "ambiguous_recovery_owner",
                "message": "The failed action has no unambiguous owning team.",
                "required_action": "Assign the owning Feature or Epic Team before resuming.",
            }
            action_recovery.update(
                evidence=failure_evidence,
                provenance={
                    **failure_provenance,
                    **_validate_metadata(
                        action_recovery.get("provenance")
                        if isinstance(action_recovery.get("provenance"), Mapping)
                        else None,
                        field="provenance",
                    ),
                },
                routing_marker={
                    "investigation_id": investigation_id,
                    "status": "blocked",
                    "reason": "ambiguous_owner",
                },
                human_blocker=blocker,
            )
            action.update(
                recovery=action_recovery,
                failure_classification="terminal_blocker",
                recovery_state="blocked",
                updated_at=stamped,
            )
        else:
            _enqueue_recovery_request_if_missing(
                owner["work_id"],
                investigation_id=investigation_id,
                action_id=action_id,
                action_kind=action_kind,
                affected_work_id=affected_work_id,
                failure_code=failure_code,
                safe_summary=safe_summary,
                conflicting_paths=tuple(conflicting_paths),
                intended_target_ref=intended_target_ref,
                owner_kind=owner["kind"],
                review_id=review_id,
                root=repo,
                now=now,
            )
            action_recovery.update(
                owning_team=owner,
                evidence=failure_evidence,
                provenance={
                    **failure_provenance,
                    **_validate_metadata(
                        action_recovery.get("provenance")
                        if isinstance(action_recovery.get("provenance"), Mapping)
                        else None,
                        field="provenance",
                    ),
                },
                routing_marker={
                    "investigation_id": investigation_id,
                    "idempotency_key": investigation_id,
                    "status": "enqueued",
                    "queue_item_id": investigation_id,
                    "first_enqueued_at": stamped,
                    "review_id": review_id,
                    "request": {
                        "action_id": action_id,
                        "review_id": review_id,
                        "owner_kind": owner["kind"],
                        "owner_work_id": owner["work_id"],
                    },
                },
            )
            action.update(
                recovery=action_recovery,
                failure_classification="owner_decision",
                recovery_state="awaiting_owner_decision",
                updated_at=stamped,
            )
        if action_kind == "team_delivery_check":
            # The owner can publish a decision before the graph acknowledges
            # the inquiry. Bind the routed evidence in this same write so
            # acknowledgement alone cannot supersede that decision.
            _refresh_incident(action, now=now)
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 3)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def _enqueue_recovery_request_if_missing(
    work_id: str,
    *,
    investigation_id: str,
    action_id: str,
    action_kind: str,
    affected_work_id: str,
    failure_code: str,
    safe_summary: str,
    conflicting_paths: tuple[str, ...],
    intended_target_ref: object,
    owner_kind: str,
    review_id: str | None,
    root: Path,
    now: datetime | None,
) -> None:
    """Restore one lost routed event without duplicating a surviving event."""

    # Import here to keep the storage module free of queue imports at import time.
    from cascade.watchdog.events import append_event, read_events
    from cascade.watchdog.types import Event

    events, _ = read_events(work_id, 0, root=root)
    if any(
        event.type == "BranchActionRecoveryRequested"
        and event.payload.get("investigation_id") == investigation_id
        for event in events
    ):
        return
    append_event(
        work_id,
        Event(
            type="BranchActionRecoveryRequested",
            ts=datetime.now(timezone.utc) if now is None else now,
            payload={
                "investigation_id": investigation_id,
                "action_id": action_id,
                "action_kind": action_kind,
                "affected_work_id": affected_work_id,
                "failure_code": failure_code,
                "safe_summary": safe_summary,
                "conflicting_paths": list(conflicting_paths),
                "intended_target_ref": intended_target_ref,
                "owner_kind": owner_kind,
                "owner_work_id": work_id,
                "review_id": review_id,
            },
            dest=work_id,
        ),
        root=root,
    )


def pending_recovery_team_ids(*, root: Path) -> set[str]:
    """Return teams that still own an enqueued semantic recovery decision."""

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        actions = _actions(_read_payload(repo))
    from cascade.task.operator_decisions import current_request

    pending: set[str] = set()
    for action in actions.values():
        for request in action.get("operator_requests", {}).values():
            if request.get("answer") and current_request(action, request):
                pending.add(request["request"]["owner_id"])
        if (
            action.get("kind") == "feature_repair"
            and action.get("phase")
            in {
                "prepared",
                "authority_recorded",
                "parent_enabled",
                "delivery_pending",
                "review_pending",
                "integration_pending",
                "retirement_pending",
            }
            and isinstance(action.get("feature_id"), str)
        ):
            pending.add(str(action["feature_id"]))
            continue
        if action.get("recovery_state") != "awaiting_owner_decision":
            continue
        recovery = action.get("recovery")
        if not isinstance(recovery, Mapping):
            continue
        owner = recovery.get("owning_team")
        marker = recovery.get("routing_marker")
        if (
            isinstance(owner, Mapping)
            and owner.get("kind") in _DECISION_OWNERS
            and isinstance(owner.get("work_id"), str)
            and isinstance(marker, Mapping)
            and marker.get("status") == "enqueued"
        ):
            pending.add(str(owner["work_id"]))
    return pending


def record_action_checkpoint(
    action_id: str,
    checkpoint_id: str,
    *,
    root: Path,
    refs: Mapping[str, str],
    shas: Mapping[str, str],
    affected_paths: tuple[str, ...] | list[str] = (),
    command_summary: str = "",
    test_summary: str = "",
    resume_instructions: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Persist the evidence needed to safely restart one logical action.

    Checkpoints are append-only by identity.  Replaying the same checkpoint is
    a no-op; changing evidence for an existing identity is refused so a stale
    restart cannot silently acquire a new meaning.
    """

    _validate_identity(action_id)
    _validate_identity(checkpoint_id)
    normalized_refs = _string_map(refs, field="checkpoint refs")
    normalized_shas = _string_map(shas, field="checkpoint SHAs")
    paths = _paths(affected_paths)
    if not isinstance(command_summary, str) or not isinstance(test_summary, str):
        raise ActionRecoveryError(
            "checkpoint command and test summaries must be strings"
        )
    if not isinstance(resume_instructions, str) or not resume_instructions:
        raise ActionRecoveryError(
            "checkpoint resume instructions must be a nonempty string"
        )
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        checkpoint = {
            "checkpoint_id": checkpoint_id,
            "refs": normalized_refs,
            "shas": normalized_shas,
            "affected_paths": list(paths),
            "command_summary": command_summary,
            "test_summary": test_summary,
            "resume_instructions": resume_instructions,
        }
        checkpoints = [
            dict(item)
            for item in action.get("checkpoints", [])
            if isinstance(item, dict)
        ]
        existing = next(
            (
                item
                for item in checkpoints
                if item.get("checkpoint_id") == checkpoint_id
            ),
            None,
        )
        if existing is not None:
            comparable = {key: existing.get(key) for key in checkpoint}
            if comparable != checkpoint:
                raise ActionRecoveryError(
                    f"checkpoint identity {checkpoint_id!r} already has different evidence"
                )
            return _copy(action)
        stamped = _iso(now)
        checkpoints.append({**checkpoint, "recorded_at": stamped})
        action.update(
            checkpoints=checkpoints, checkpoint=checkpoints[-1], updated_at=stamped
        )
        _refresh_incident(action, now=now)
        receipt = _append_action_transition(
            action,
            "checkpoint_recorded",
            occurred_at=stamped,
            safe_payload={"checkpoint_id": checkpoint_id},
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        committed = _copy(action)
    _notify_transition(repo, receipt, committed)
    return committed


def reconcile_action(
    action_id: str,
    *,
    root: Path,
    local_head: str | None,
    remote_head: str | None,
    rebase_in_progress: bool = False,
    dirty_paths: tuple[str, ...] | list[str] = (),
) -> ActionReconciliation:
    """Choose and persist exactly one safe restart outcome from current facts.

    A checkpoint records ``source_head``/``target_head`` before mutation and
    may record ``rebased_head`` once the local rebase succeeds.  ``remote_head``
    is the current remote *target* head.  A changed target never retries an
    admitted rebase: its conflict meaning may have changed and needs a fresh
    admission.  A source publication is already complete when the action's
    ``published_head`` equals the local remote head supplied by the caller.
    """

    _validate_identity(action_id)
    if local_head is not None and (not isinstance(local_head, str) or not local_head):
        raise ActionRecoveryError("local head must be a nonempty SHA or None")
    if remote_head is not None and (
        not isinstance(remote_head, str) or not remote_head
    ):
        raise ActionRecoveryError("remote head must be a nonempty SHA or None")
    paths = _paths(dirty_paths)
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        checkpoint = (
            action.get("checkpoint")
            if isinstance(action.get("checkpoint"), dict)
            else None
        )
        decision = _reconciliation_for(
            action,
            checkpoint,
            local_head=local_head,
            remote_head=remote_head,
            rebase_in_progress=rebase_in_progress,
            dirty_paths=paths,
        )
        durable = decision.as_dict()
        # Reconciliation itself is idempotent.  Do not churn timestamps or
        # sidecar writes when a restarted supervisor observes identical facts.
        if action.get("last_reconciliation") != durable:
            action["last_reconciliation"] = durable
            action["updated_at"] = _iso(None)
            actions[action_id] = action
            payload["version"] = max(int(payload.get("version") or 1), 2)
            payload["actions"] = actions
            _write_payload(repo, payload)
        return decision


def _string_map(value: Mapping[str, str], *, field: str) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise ActionRecoveryError(f"{field} must be a mapping")
    normalized = {str(key): item for key, item in value.items()}
    if not normalized or any(
        not key or not isinstance(item, str) or not item
        for key, item in normalized.items()
    ):
        raise ActionRecoveryError(
            f"{field} must contain nonempty string keys and values"
        )
    return dict(sorted(normalized.items()))


def _paths(value: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    if not isinstance(value, (tuple, list)) or any(
        not isinstance(path, str) or not path for path in value
    ):
        raise ActionRecoveryError("affected paths must be nonempty strings")
    return tuple(dict.fromkeys(value))


def _reconciliation_for(
    action: Mapping[str, Any],
    checkpoint: Mapping[str, Any] | None,
    *,
    local_head: str | None,
    remote_head: str | None,
    rebase_in_progress: bool,
    dirty_paths: tuple[str, ...],
) -> ActionReconciliation:
    checkpoint_id = checkpoint.get("checkpoint_id") if checkpoint else None
    affected = tuple(checkpoint.get("affected_paths") or ()) if checkpoint else ()
    instructions = checkpoint.get("resume_instructions") if checkpoint else None
    state = action.get("recovery_state")
    if state == "completed":
        return ActionReconciliation(
            "already_completed",
            "action_completed",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if state in {"blocked", "awaiting_owner_decision", "awaiting_human_gate"}:
        return ActionReconciliation(
            "blocker",
            "action_not_resumable",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if checkpoint is None:
        return ActionReconciliation(
            "blocker",
            "checkpoint_missing",
            action["action_id"],
            None,
            local_head,
            remote_head,
        )
    shas = checkpoint.get("shas")
    if not isinstance(shas, Mapping):
        return ActionReconciliation(
            "blocker",
            "checkpoint_invalid",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    target = shas.get("target_head")
    source = shas.get("source_head")
    rebased = shas.get("rebased_head")
    published = shas.get("published_head")
    if not isinstance(target, str) or not isinstance(source, str):
        return ActionReconciliation(
            "blocker",
            "checkpoint_heads_missing",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if published and remote_head == published:
        return ActionReconciliation(
            "already_completed",
            "published_head_on_remote",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if remote_head != target:
        return ActionReconciliation(
            "blocker",
            "remote_head_changed",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if rebase_in_progress:
        return ActionReconciliation(
            "resume",
            "rebase_in_progress",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if dirty_paths:
        return ActionReconciliation(
            "blocker",
            "dirty_worktree",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            dirty_paths,
            instructions,
        )
    if isinstance(rebased, str) and local_head == rebased:
        return ActionReconciliation(
            "resume",
            "rebased_head_present",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    if local_head == source:
        return ActionReconciliation(
            "safe_retry",
            "source_head_unchanged",
            action["action_id"],
            checkpoint_id,
            local_head,
            remote_head,
            affected,
            instructions,
        )
    return ActionReconciliation(
        "blocker",
        "local_head_changed",
        action["action_id"],
        checkpoint_id,
        local_head,
        remote_head,
        affected,
        instructions,
    )


def recovery_actions(*, root: Path) -> list[dict[str, Any]]:
    """Return copies of durable actions for read-only board projections."""

    repo = resolve_root(root)
    with task_lifecycle_read_lock(root=repo):
        actions = _actions(_read_payload(repo))
    # _read_payload decodes a fresh private tree for every call. No shared
    # object escapes, so a second JSON round trip per historical action is redundant.
    return list(actions.values())


def record_repair_precondition(
    action_id: str,
    precondition_id: str,
    *,
    root: Path,
    state: PreconditionState = "pending",
    metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Persist one mechanical prerequisite without creating another action."""

    _validate_identity(action_id)
    _validate_identity(precondition_id)
    _validate_choice(state, _PRECONDITION_STATES, field="precondition state")
    details = _validate_metadata(metadata, field="precondition metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        preconditions = {
            str(item["precondition_id"]): dict(item)
            for item in action.get("repair_preconditions", [])
            if isinstance(item, dict) and isinstance(item.get("precondition_id"), str)
        }
        current = preconditions.get(precondition_id)
        desired = {
            "precondition_id": precondition_id,
            "state": state,
            "metadata": details,
        }
        if (
            current is not None
            and {key: current.get(key) for key in desired} == desired
        ):
            return _copy(action)
        stamped = _iso(now)
        preconditions[precondition_id] = {**desired, "updated_at": stamped}
        action.update(
            repair_preconditions=list(preconditions.values()),
            updated_at=stamped,
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def record_owner_decision(
    action_id: str,
    decision_id: str,
    *,
    root: Path,
    owner: DecisionOwner,
    metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Hand a semantic issue to its owning team without creating a new action."""

    _validate_identity(action_id)
    _validate_identity(decision_id)
    _validate_choice(owner, _DECISION_OWNERS, field="decision owner")
    details = _validate_metadata(metadata, field="decision metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        if action.get("recovery_state") in {"completed", "blocked"}:
            raise ActionRecoveryError("terminal action cannot await an owner decision")
        decisions = {
            str(item["decision_id"]): dict(item)
            for item in action.get("owner_decisions", [])
            if isinstance(item, dict) and isinstance(item.get("decision_id"), str)
        }
        current = decisions.get(decision_id)
        if current is not None:
            if current.get("owner") != owner or current.get("metadata") != details:
                raise ActionRecoveryError(
                    f"decision identity {decision_id!r} already has different details"
                )
            return _copy(action)
        stamped = _iso(now)
        decisions[decision_id] = {
            "decision_id": decision_id,
            "action_id": action_id,
            "owner": owner,
            "state": "awaiting_resolution",
            "metadata": details,
            "created_at": stamped,
            "resolved_at": None,
            "resolution": None,
        }
        action.update(
            owner_decisions=list(decisions.values()),
            failure_classification="owner_decision",
            recovery_state="awaiting_owner_decision",
            updated_at=stamped,
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def record_owner_resolution(
    action_id: str,
    decision_id: str,
    resolution_id: str,
    *,
    root: Path,
    metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Resolve a decision and return the original persisted action to retryable."""

    _validate_identity(action_id)
    _validate_identity(decision_id)
    _validate_identity(resolution_id)
    details = _validate_metadata(metadata, field="resolution metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        decisions = [
            dict(item)
            for item in action.get("owner_decisions", [])
            if isinstance(item, dict)
        ]
        index = next(
            (
                i
                for i, item in enumerate(decisions)
                if item.get("decision_id") == decision_id
            ),
            None,
        )
        if index is None:
            raise ActionRecoveryError(f"owner decision not found: {decision_id}")
        decision = decisions[index]
        if decision.get("action_id") != action_id:
            raise ActionRecoveryError("owner decision belongs to a different action")
        resolution = {
            "resolution_id": resolution_id,
            "action_id": action_id,
            "decision_id": decision_id,
            "metadata": details,
        }
        if decision.get("state") == "resolved":
            if decision.get("resolution") != resolution:
                raise ActionRecoveryError(
                    "owner decision already has a different resolution"
                )
            return _copy(action)
        if decision.get("state") != "awaiting_resolution":
            raise ActionRecoveryError("unknown decision state")
        stamped = _iso(now)
        decisions[index] = {
            **decision,
            "state": "resolved",
            "resolution": resolution,
            "resolved_at": stamped,
        }
        unresolved = any(item.get("state") != "resolved" for item in decisions)
        recovery = (
            dict(action.get("recovery"))
            if isinstance(action.get("recovery"), Mapping)
            else {}
        )
        marker = recovery.get("routing_marker")
        if isinstance(marker, Mapping) and marker.get("review_id") == decision_id:
            recovery["routing_marker"] = {
                **dict(marker),
                "status": "resolved",
                "result": {
                    "action_id": action_id,
                    "review_id": decision_id,
                    "resolution_id": resolution_id,
                    "metadata": details,
                    "resolved_at": stamped,
                },
            }
        action.update(
            owner_decisions=decisions,
            failure_classification="owner_decision" if unresolved else None,
            recovery_state="awaiting_owner_decision" if unresolved else "retryable",
            recovery=recovery,
            updated_at=stamped,
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def start_attempt(
    action_id: str,
    *,
    root: Path,
    start_metadata: Mapping[str, Any] | None = None,
    recovery_state: RecoveryState = "running",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Atomically append one attempt start and update the action state."""

    _validate_identity(action_id)
    if recovery_state not in _STATES:
        raise ActionRecoveryError(f"unknown recovery state: {recovery_state}")
    start = _validate_metadata(start_metadata, field="start metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        attempts = list(action.get("attempts") or [])
        if attempts and attempts[-1].get("outcome") is None:
            raise ActionRecoveryError("latest attempt has not been finalized")
        attempt_number = int(action.get("attempt_count") or 0) + 1
        if attempt_number > int(action.get("attempt_bound") or 0):
            raise ActionRecoveryError("configured attempt bound reached")
        started = _iso(now)
        attempts.append(
            {
                "attempt_number": attempt_number,
                "started_at": started,
                "start_metadata": start,
                "outcome": None,
                "classification": None,
                "completed_at": None,
                "completion_metadata": None,
            }
        )
        action["attempt_count"] = attempt_number
        action["recovery_state"] = recovery_state
        action["updated_at"] = started
        action["attempts"] = attempts
        _refresh_incident(action, now=now)
        receipt = _append_action_transition(
            action,
            "attempt_started",
            occurred_at=started,
            attempt_number=attempt_number,
            safe_payload={"recovery_state": recovery_state},
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        committed = _copy(action)
    _notify_transition(repo, receipt, committed)
    return committed


def finalize_attempt(
    action_id: str,
    attempt_number: int,
    *,
    root: Path,
    outcome: AttemptOutcome,
    classification: FailureClassification | None,
    recovery_state: RecoveryState,
    completion_metadata: Mapping[str, Any] | None = None,
    now: datetime | None = None,
    _transition_kind: str = "attempt_finalized",
    _notify: bool = True,
) -> dict[str, Any]:
    """Atomically finalize the current attempt and record the resulting state.

    Earlier entries are never rewritten. The only mutable history is the
    currently open final entry, which is completed exactly once.
    """

    _validate_identity(action_id)
    if outcome not in _OUTCOMES:
        raise ActionRecoveryError(f"unknown attempt outcome: {outcome}")
    if classification is not None and classification not in _CLASSIFICATIONS:
        raise ActionRecoveryError(f"unknown failure classification: {classification}")
    if recovery_state not in _STATES:
        raise ActionRecoveryError(f"unknown recovery state: {recovery_state}")
    completion = _validate_metadata(completion_metadata, field="completion metadata")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        attempts = list(action.get("attempts") or [])
        if (
            not attempts
            or int(attempts[-1].get("attempt_number") or 0) != attempt_number
        ):
            raise ActionRecoveryError("only the latest attempt may be finalized")
        attempt = dict(attempts[-1])
        if attempt.get("outcome") is not None:
            raise AttemptAlreadyFinalized(f"attempt {attempt_number}")
        finished = _iso(now)
        attempt.update(
            outcome=outcome,
            classification=classification,
            completed_at=finished,
            completion_metadata=completion,
        )
        attempts[-1] = attempt
        action["failure_classification"] = classification
        action["recovery_state"] = recovery_state
        action["updated_at"] = finished
        action["attempts"] = attempts
        claim = action.pop("execution_claim", None)
        _refresh_incident(action, now=now)
        receipt = _append_action_transition(
            action,
            _transition_kind,
            occurred_at=finished,
            attempt_number=attempt_number,
            claim_id=(str(claim.get("claim_id")) if isinstance(claim, Mapping) and claim.get("claim_id") else None),
            safe_payload={
                "outcome": outcome,
                "classification": classification,
                "recovery_state": recovery_state,
            },
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        committed = _copy(action)
    if _notify:
        _notify_transition(repo, receipt, committed)
    return committed


def repair_action(
    action_id: str,
    operation: RepairOperation,
    *,
    root: Path,
    execute: Callable[[dict[str, Any]], ActionResult | Mapping[str, Any] | None],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Perform one bounded, allowlisted supervisor repair.

    This deliberately has no generic shell or git operation argument.  The
    caller selects one of the small mechanical operation names and supplies the
    implementation for its already-owned checkout.  Both the durable state
    transition and that implementation run under the lifecycle lock, so a
    concurrent resume cannot act on stale checkout facts.
    """

    _validate_identity(action_id)
    _validate_choice(operation, _REPAIR_OPERATIONS, field="repair operation")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        state = action.get("recovery_state")
        if state in {"completed", "blocked", "running", "resuming", "repairing"}:
            return _copy(action)

        repairs = list(action.get("repair_attempts") or [])
        bound = int(action.get("attempt_bound") or 0)
        if len(repairs) >= bound:
            stamped = _iso(now)
            blocker = {
                "code": "repair_attempt_bound_reached",
                "message": "The supervisor repair attempt limit has been reached.",
                "required_action": "Review the recorded recovery evidence and repair the checkout manually.",
            }
            recovery = dict(action.get("recovery") or {})
            recovery["human_blocker"] = blocker
            action.update(
                recovery=recovery,
                failure_classification="terminal_blocker",
                recovery_state="blocked",
                updated_at=stamped,
            )
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
            return _copy(action)

        started = _iso(now)
        repair_number = len(repairs) + 1
        entry = {
            "repair_number": repair_number,
            "operation": operation,
            "started_at": started,
            "outcome": None,
            "classification": None,
            "completed_at": None,
            "completion_metadata": None,
        }
        repairs.append(entry)
        action.update(
            repair_attempts=repairs, recovery_state="repairing", updated_at=started
        )
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(repo, payload)

        try:
            outcome, classification, metadata = _result_parts(execute(_copy(action)))
            if outcome == "succeeded":
                classification, final_state = None, "ready_to_resume"
            else:
                classification = classification or "terminal_blocker"
                final_state = _FAILURE_STATES[classification]
        except ActionFailure as exc:
            outcome, classification, metadata = (
                "failed",
                exc.classification,
                exc.metadata,
            )
            final_state = _FAILURE_STATES[classification]
        except BaseException as exc:
            outcome, classification, final_state = (
                "failed",
                "terminal_blocker",
                "blocked",
            )
            metadata = {"error_type": type(exc).__name__, "message": str(exc)}

        # Re-read while still holding the lock: a nested operation may have
        # updated unrelated descriptive fields, but never owns this open repair.
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        repairs = list(action.get("repair_attempts") or [])
        if not repairs or repairs[-1].get("repair_number") != repair_number:
            raise ActionRecoveryError("only the latest repair attempt may be finalized")
        completed = _iso(now)
        repairs[-1] = {
            **repairs[-1],
            "outcome": outcome,
            "classification": classification,
            "completed_at": completed,
            "completion_metadata": metadata,
        }
        action.update(
            repair_attempts=repairs,
            failure_classification=classification,
            recovery_state=final_state,
            updated_at=completed,
        )
        if final_state == "blocked":
            recovery = dict(action.get("recovery") or {})
            recovery["human_blocker"] = {
                "code": "supervisor_repair_failed",
                "message": "The allowlisted supervisor repair could not safely continue.",
                "required_action": "Inspect the repair evidence and resolve the checkout or authorization blocker.",
            }
            action["recovery"] = recovery
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 3)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


_RESUMABLE_STATES = frozenset(("pending", "retryable", "repaired", "ready_to_resume"))
_FAILURE_STATES: dict[FailureClassification, RecoveryState] = {
    "deterministic_repair": "repaired",
    "transient_retry": "retryable",
    # The queued action remains resumable after its owning Feature performs the
    # generation-bound repair.  task_rollup suppresses an unchanged generation
    # before another attempt can be claimed.
    "parent_lifecycle_mismatch": "retryable",
    "owner_decision": "awaiting_owner_decision",
    "human_gate": "awaiting_human_gate",
    "terminal_blocker": "blocked",
}


def _claim_resume_attempt(
    action_id: str,
    *,
    root: Path,
    reclaim_running: bool = False,
    now: datetime | None = None,
) -> tuple[dict[str, Any], ActionContext] | None:
    """Atomically claim one eligible action and append its running attempt."""

    _validate_identity(action_id)
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        from cascade.task.operator_decisions import current_request

        if any(current_request(action, row) and not row.get("answer")
               for row in action.get("operator_requests", {}).values()):
            return None
        state = action.get("recovery_state")
        attempts = list(action.get("attempts") or [])
        if state == "running":
            if not reclaim_running:
                return None
            if not attempts or attempts[-1].get("outcome") is not None:
                raise ActionRecoveryError("running action has no open attempt")
            reclaimed_at = _iso(now)
            attempts[-1] = {
                **attempts[-1],
                "outcome": "cancelled",
                "classification": "transient_retry",
                "completed_at": reclaimed_at,
                "completion_metadata": {"reason": "reclaimed_after_restart"},
            }
            action["failure_classification"] = "transient_retry"
            action["recovery_state"] = "retryable"
        elif state not in _RESUMABLE_STATES:
            return None
        attempt_number = int(action.get("attempt_count") or 0) + 1
        # Validation against a superseded base still consumes its metered
        # tool operation, but is not a failed engineering attempt. Keep
        # physical attempt numbers monotonic for checkpoint and claim IDs.
        charged = attempt_number
        if action.get("action_kind") == "review_rebase" and action.get("incident_budget_id"):
            charged -= sum(
                (prior.get("completion_metadata") or {}).get("reason") == "target_remote_changed"
                for prior in attempts
            )
        if charged > int(action.get("attempt_bound") or 0):
            blocked_at = _iso(now)
            action["failure_classification"] = "terminal_blocker"
            action["recovery_state"] = "blocked"
            action["updated_at"] = blocked_at
            _refresh_incident(action, now=now)
            _append_action_transition(
                action,
                "attempt_bound_exhausted",
                occurred_at=blocked_at,
                safe_payload={"recovery_state": "blocked"},
            )
            actions[action_id] = action
            payload["version"] = max(int(payload.get("version") or 1), 2)
            payload["actions"] = actions
            _write_payload(repo, payload)
            return None

        claimed_at = _iso(now)
        claim_id = uuid.uuid4().hex
        attempts.append(
            {
                "attempt_number": attempt_number,
                "started_at": claimed_at,
                "start_metadata": {"claim_id": claim_id},
                "outcome": None,
                "classification": None,
                "completed_at": None,
                "completion_metadata": None,
            }
        )
        action.update(
            attempt_count=attempt_number,
            # ``running`` is retained for old supervisors that already use it
            # as their in-flight fence; the action's lifecycle context records
            # that this is a resume rather than a newly minted action.
            recovery_state="running",
            updated_at=claimed_at,
            attempts=attempts,
            execution_claim={"claim_id": claim_id, "claimed_at": claimed_at,
                             **({"owner_process": _review_owner_identity()}
                                if action.get("action_kind") == "review_rebase" else {})},
        )
        _refresh_incident(action, now=now)
        _append_action_transition(
            action,
            "attempt_claimed",
            occurred_at=claimed_at,
            attempt_number=attempt_number,
            claim_id=claim_id,
            safe_payload={"recovery_state": "running"},
        )
        actions[action_id] = action
        payload["version"] = max(int(payload.get("version") or 1), 2)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action), ActionContext(
            action_id=action_id,
            attempt_number=attempt_number,
            idempotency_key=str(action.get("idempotency_key") or action_id),
        )


def _record_execution_start(
    action_id: str,
    context: ActionContext,
    *,
    root: Path,
    now: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Commit proof that preflight passed immediately before executor entry."""

    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions.get(action_id)
        if action is None:
            raise ActionNotFound(action_id)
        claim = action.get("execution_claim")
        attempts = list(action.get("attempts") or [])
        if (
            action.get("recovery_state") != "running"
            or not isinstance(claim, Mapping)
            or not attempts
            or attempts[-1].get("attempt_number") != context.attempt_number
            or attempts[-1].get("outcome") is not None
        ):
            raise ActionRecoveryError("resume claim changed before executor entry")
        started = _iso(now)
        receipt = _append_action_transition(
            action,
            "execution_started",
            occurred_at=started,
            attempt_number=context.attempt_number,
            claim_id=str(claim.get("claim_id")),
            safe_payload={"recovery_state": "running"},
        )
        action["updated_at"] = started
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(root, payload)
        return _copy(action), _copy(receipt)


def _result_parts(
    result: ActionResult | Mapping[str, Any] | None,
) -> tuple[AttemptOutcome, FailureClassification | None, dict[str, Any]]:
    if result is None:
        return "succeeded", None, {}
    if isinstance(result, ActionResult):
        return (
            result.outcome,
            result.classification,
            _validate_metadata(result.metadata, field="result metadata"),
        )
    if isinstance(result, Mapping):
        outcome = result.get("outcome", "succeeded")
        classification = result.get("classification")
        if outcome not in _OUTCOMES:
            raise ActionRecoveryError(f"unknown attempt outcome: {outcome}")
        if classification is not None and classification not in _CLASSIFICATIONS:
            raise ActionRecoveryError(
                f"unknown failure classification: {classification}"
            )
        return (
            outcome,
            classification,
            _validate_metadata(result.get("metadata"), field="result metadata"),
        )
    raise ActionRecoveryError(
        "action executor must return ActionResult, a mapping, or None"
    )


def _executor_live_identity(
    action: Mapping[str, Any],
    receipt: Mapping[str, Any],
    context: ActionContext,
) -> dict[str, Any]:
    """Project the exact admitted attempt identity for observational liveness."""

    generation = receipt.get("generation")
    claim = action.get("execution_claim")
    graph_id, _affected = _action_work_ids(action)
    if not isinstance(generation, str) or not isinstance(claim, Mapping):
        raise ActionRecoveryError("executor claim omitted exact live identity")
    claim_id = claim.get("claim_id")
    if not isinstance(claim_id, str) or not claim_id:
        raise ActionRecoveryError("executor claim omitted exact claim identity")
    incident = action.get("incident")
    return {
        "graph_id": graph_id or context.action_id.split(":", 1)[0],
        "action_id": context.action_id,
        "action_generation": generation,
        "attempt_number": context.attempt_number,
        "claim_id": claim_id,
        "claim_expires_at": (
            incident.get("claim_expires_at")
            if isinstance(incident, Mapping)
            and isinstance(incident.get("claim_expires_at"), str)
            else None
        ),
    }


def resume_action(
    action_id: str,
    *,
    root: Path,
    execute: Callable[[ActionContext], ActionResult | Mapping[str, Any] | None],
    preflight: Callable[[ActionContext], None] | None = None,
    reclaim_running: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Claim and run one eligible action, returning its durable state.

    Claiming and attempt creation share one locked write, so concurrent calls
    observe the running action and never invoke a second downstream effect.
    A restarted supervisor may explicitly reclaim its unfinished running attempt;
    it receives the same idempotency key for the replacement effect.
    """

    # Claim and preflight share the lifecycle critical section.  The executor
    # runs after it is released so a slow provider or git operation cannot
    # deadlock concurrent callers; its durable running claim remains the fence
    # against a replacement action.  Lifecycle executors themselves acquire
    # the same lock around their mutation.
    repo = resolve_root(root)
    committed: dict[str, Any]
    committed_receipt: dict[str, Any]
    preflight_result: dict[str, Any] | None = None
    with task_lifecycle_lock(root=repo):
        claimed = _claim_resume_attempt(
            action_id, root=repo, reclaim_running=reclaim_running, now=now
        )
        if claimed is None:
            action = load_action(action_id, root=repo)
            if action is None:
                raise ActionNotFound(action_id)
            return action
        _, context = claimed
        try:
            if preflight is not None:
                preflight(context)
        except ActionFailure as exc:
            preflight_result = finalize_attempt(
                action_id,
                context.attempt_number,
                root=repo,
                outcome="failed",
                classification=exc.classification,
                recovery_state=_FAILURE_STATES[exc.classification],
                completion_metadata=exc.metadata,
                now=now,
                _transition_kind="preflight_refused",
                _notify=False,
            )
        except BaseException as exc:
            preflight_result = finalize_attempt(
                action_id,
                context.attempt_number,
                root=repo,
                outcome="failed",
                classification="terminal_blocker",
                recovery_state="blocked",
                completion_metadata={
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                },
                now=now,
                _transition_kind="preflight_refused",
                _notify=False,
            )
        if preflight_result is None:
            committed, committed_receipt = _record_execution_start(
                action_id, context, root=repo, now=now
            )
        else:
            committed = preflight_result
            committed_receipt = dict(committed["transition_receipts"][-1])
    if preflight_result is not None:
        _notify_transition(repo, committed_receipt, committed)
        return preflight_result
    try:
        from cascade.recovery_progress.live import live_observation

        with live_observation(
            "executor", **_executor_live_identity(committed, committed_receipt, context)
        ):
            # Publish the committed start only after its exact executor identity
            # is observable.  The fast path can then distinguish real execution
            # from a durable start left behind by a dead or restarted worker.
            _notify_transition(repo, committed_receipt, committed)
            outcome, classification, metadata = _result_parts(execute(context))
        if outcome == "succeeded":
            classification, state = None, "completed"
        else:
            classification = classification or "terminal_blocker"
            state = _FAILURE_STATES[classification]
    except ActionFailure as exc:
        outcome, classification, metadata = "failed", exc.classification, exc.metadata
        state = _FAILURE_STATES[classification]
    except BaseException as exc:
        outcome, classification, state = "failed", "terminal_blocker", "blocked"
        metadata = {"error_type": type(exc).__name__, "message": str(exc)}
    return finalize_attempt(
        action_id,
        context.attempt_number,
        root=repo,
        outcome=outcome,
        classification=classification,
        recovery_state=state,
        completion_metadata=metadata,
        now=now,
    )


def publication_task_receipts(task_ids, *, root: Path) -> dict:
    """Read the original queue evidence together without rearming completed Tasks."""
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        actions = _actions(_read_payload(repo))
        receipts = {}
        for task_id in task_ids:
            action = actions.get(f"{task_id}:queued_merge", {})
            metadata = action.get("metadata")
            pair = metadata.get("final_validation") if isinstance(metadata, dict) else None
            if (
                action.get("action_kind") != "queued_task_merge"
                or action.get("recovery_state") != "completed"
                or not isinstance(pair, dict)
                or set(pair) != {"task_id", "deliverable_sha", "feature_base_sha"}
                or pair["task_id"] != task_id
                or not all(isinstance(sha, str) and len(sha) == 40
                           and all(c in "0123456789abcdef" for c in sha)
                           for sha in (pair["deliverable_sha"], pair["feature_base_sha"]))
            ):
                raise ActionRecoveryError(f"invalid_completed_task_receipt {task_id}")
            receipts[task_id] = pair
        return receipts


def set_pending_task_handoff(task_id: str, handoff: dict | None, *, root: Path) -> None:
    """Keep the parent notification on the existing merge action until acknowledged."""
    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions[f"{task_id}:queued_merge"]
        if handoff is None:
            action.pop("pending_task_handoff", None)
        else:
            action["pending_task_handoff"] = handoff
        payload["actions"] = actions
        _write_payload(root, payload)


def reconcile_completed_task_delivery(task_id: str, *, root: Path) -> None:
    """Canonical completion supersedes an obsolete blocker, retaining attempts."""
    from cascade.board.store import read_doc

    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        if read_doc(task_id, root=repo).meta.status != "completed":
            return
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(f"{task_id}:queued_merge")
        if action is None or action.get("recovery_state") == "completed":
            return
        action["recovery_state"] = "completed"
        action["completion_reconciliation"] = {
            "reason": "canonical_task_completed",
            "at": _iso(None),
        }
        action["updated_at"] = _iso(None)
        _refresh_incident(action)
        payload["actions"] = actions
        _write_payload(repo, payload)


def acknowledge_team_recovery(work_id: str, *, root: Path) -> None:
    """Record that the concrete owner has entered its supervised turn."""
    repo = resolve_root(root)
    notifications: list[tuple[dict[str, Any], dict[str, Any]]] = []
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        changed = False
        for action in actions.values():
            recovery = action.get("recovery") or {}
            if (recovery.get("owning_team") or {}).get("work_id") != work_id:
                continue
            marker = recovery.get("routing_marker") or {}
            if marker.get("status") == "enqueued" and not marker.get("acknowledged_at"):
                stamped = _iso(None)
                marker["acknowledged_at"] = stamped
                marker["acknowledgement"] = {
                    "action_id": action.get("action_id"),
                    "review_id": marker.get("review_id"),
                    "owner_work_id": work_id,
                    "acknowledged_at": stamped,
                }
                action["updated_at"] = stamped
                _refresh_incident(action)
                receipt = _append_action_transition(
                    action,
                    "owner_acknowledged",
                    occurred_at=stamped,
                    safe_payload={"owner_work_id": work_id},
                )
                notifications.append((_copy(receipt), _copy(action)))
                changed = True
        if changed:
            payload["actions"] = actions
            _write_payload(repo, payload)
    for receipt, snapshot in notifications:
        _notify_transition(repo, receipt, snapshot)


def admit_review_publication_generation(
    action_id: str, generation: Mapping[str, Any], *, root: Path,
    allow_legacy_policy_upgrade: bool = False,
) -> tuple[dict[str, Any], bool]:
    """Record material review-publication evidence without granting allowance.

    Generation admission is only the first gate.  The incident budget must
    separately reserve every expensive validator operation.  This function
    therefore never grows the legacy attempt bound and never treats a changed
    clock or report as authority to retry.
    """
    identity = _validate_metadata(generation, field="review publication generation")
    repo = resolve_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        action = _actions(payload)[action_id]
        if action.get("action_kind") not in {"review_rebase", "review_repair_validation"}:
            raise ActionRecoveryError("not a review publication action")
        state = action.get("recovery_state")
        if state in {"completed", "running", "resuming", "repairing", "awaiting_human_gate"}:
            return _copy(action), False
        if (action.get("recovery") or {}).get("human_blocker"):
            return _copy(action), False
        generations = action.get("review_publication_generations", [])
        if generations and generations[-1].get("identity") == identity:
            # Material evidence is still eligible for a bounded transient retry;
            # the cumulative gate owns backoff, classification and remaining use.
            return _copy(action), True
        if state == "blocked":
            attempts = action.get("attempts") or []
            latest = attempts[-1] if attempts else {}
            reason = (latest.get("completion_metadata") or {}).get("reason")
            if (
                int(action.get("attempt_count") or 0) < int(action.get("attempt_bound") or 0)
                or latest.get("classification") != "owner_decision"
                or reason not in {"repository_checks_timed_out", "repository_checks_failed", "repository_checks_unavailable"}
                or (not generations and not allow_legacy_policy_upgrade)
            ):
                return _copy(action), False
            action["recovery_state"] = "awaiting_owner_decision"
            action["failure_classification"] = "owner_decision"
        action.setdefault("review_publication_generations", []).append({
            "identity": identity, "at": _iso(None), "previous_state": state,
            "previous_attempt_count": int(action.get("attempt_count") or 0),
        })
        action["updated_at"] = _iso(None)
        _refresh_incident(action)
        payload["actions"][action_id] = action
        _write_payload(repo, payload)
        return _copy(action), True


def rearm_clean_target_task_action(task_id: str, *, root: Path) -> bool:
    """Recover a legacy terminal dirty-target refusal, not arbitrary blockers."""
    from cascade.task_rollup import (
        _DIRTY_TARGET_REASONS, _target_merge_preflight, delivery_evidence_is_current,
    )

    repo = resolve_root(root)
    action_id = f"{task_id}:queued_merge"
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if not action or action.get("recovery_state") != "blocked":
            return False
        if action.get("failure_classification") != "terminal_blocker":
            return False
        attempts = action.get("attempts") or []
        refusal = (attempts[-1].get("completion_metadata") or {}) if attempts else {}
        if refusal.get("reason") not in _DIRTY_TARGET_REASONS:
            return False
        evidence = (action.get("metadata") or {}).get("final_validation")
        if not isinstance(evidence, dict) or not delivery_evidence_is_current(task_id, evidence, root=repo):
            return False
        if (refusal.get("source_sha"), refusal.get("target_sha")) != (
            evidence.get("deliverable_sha"), evidence.get("feature_base_sha"),
        ):
            return False
        preflight = _target_merge_preflight(task_id, repo)
        if preflight is None or not preflight.ok:
            return False
        # Preserve the exact original validation and history; the previously
        # refused checkout is now clean, so the ordinary guarded merge may retry.
        action["recovery_state"] = "retryable"
        action["failure_classification"] = None
        action["attempt_bound"] = max(int(action.get("attempt_bound") or 1), int(action.get("attempt_count") or 0) + 1)
        action.setdefault("clean_target_rechecks", []).append({"at": _iso(None), "validation": dict(evidence)})
        _refresh_incident(action)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return True


def rearm_validated_task_action(
    task_id: str, evidence: Mapping[str, str], *, root: Path
) -> dict[str, Any]:
    """A newly validated head pair may rearm the same action without erasing history."""
    from cascade.task_rollup import delivery_evidence_is_current

    repo = resolve_root(root)
    action_id = f"{task_id}:queued_merge"
    with task_lifecycle_lock(root=repo):
        if not delivery_evidence_is_current(task_id, dict(evidence), root=repo):
            raise ActionRecoveryError("stale delivery generation")
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions[action_id]
        generations = action.setdefault("delivery_generations", [])
        identity = dict(evidence)
        if any(g.get("validation") == identity for g in generations):
            return _copy(action)
        generations.append(
            {
                "validation": identity,
                "at": _iso(None),
                "previous_state": action["recovery_state"],
            }
        )
        if (
            action["recovery_state"] == "blocked"
            and action.get("failure_classification") != "human_gate"
        ):
            action["recovery_state"] = "retryable"
            action["failure_classification"] = None
            action["attempt_bound"] = max(
                int(action.get("attempt_bound") or 1),
                int(action.get("attempt_count") or 0) + 1,
            )
        _refresh_incident(action)
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _copy(action)


def _refresh_incident(action: dict[str, Any], *, now: datetime | None = None) -> None:
    """Add the shared incident envelope when a typed affected work item exists."""

    recovery = (
        action.get("recovery") if isinstance(action.get("recovery"), Mapping) else {}
    )
    metadata = (
        action.get("metadata") if isinstance(action.get("metadata"), Mapping) else {}
    )
    recovery_evidence = (
        recovery.get("evidence")
        if isinstance(recovery.get("evidence"), Mapping)
        else {}
    )
    owner = (
        recovery.get("owning_team")
        if isinstance(recovery.get("owning_team"), Mapping)
        else {}
    )
    candidates = (
        recovery_evidence.get("affected_work_id"),
        metadata.get("affected_work_id"),
        metadata.get("task_id"),
        metadata.get("feature_id"),
        metadata.get("epic_id"),
        owner.get("work_id"),
        str(action.get("action_id") or "").split(":", 1)[0],
    )
    work_id = next(
        (
            candidate
            for candidate in candidates
            if isinstance(candidate, str) and _work_tier(candidate) is not None
        ),
        None,
    )
    if work_id is None:
        return
    tier = _work_tier(work_id)
    if tier is None:
        return
    action_kind = str(action.get("action_kind") or "action_recovery")
    evidence = {
        "action_id": action.get("action_id"),
        "action_kind": action_kind,
        "metadata": metadata,
        "lifecycle_state": recovery.get("lifecycle_state"),
        "owning_team": owner,
        "evidence": recovery_evidence,
        "checkpoint": action.get("checkpoint"),
        "delivery_generations": action.get("delivery_generations"),
    }
    if action.get("review_publication_generations"):
        evidence["review_publication_generation"] = (
            action["review_publication_generations"][-1].get("identity")
        )
    # Capability authority is part of the generation: a previously successful
    # action must be reconsidered when registration, owner scope, reachability,
    # locking, or retry policy changes even if lifecycle evidence is unchanged.
    from cascade.watchdog.incidents import capability_authority_fingerprint

    generation = authoritative_generation(
        work_id=work_id,
        tier=tier,
        evidence=evidence,
        capability=action_kind,
        capability_fingerprint=capability_authority_fingerprint(),
    )
    state = str(action.get("recovery_state") or "pending")
    if state == "completed":
        outcome = "success"
    elif state in {"running", "repairing", "resuming", "routing", "investigating"}:
        outcome = "claimed"
    elif state in {"blocked", "awaiting_human_gate"}:
        outcome = "unsafe"
    elif state in {"awaiting_owner_decision", "pending", "ready_to_resume", "repaired"}:
        outcome = "deferred"
    else:
        outcome = "error"
    concrete_owner = (
        f"{owner.get('kind')}:{owner.get('work_id')}"
        if owner.get("kind") and owner.get("work_id")
        else f"{tier}:{work_id}"
    )
    contract = incident_record(
        work_id=work_id,
        tier=tier,
        accountable_owner=concrete_owner,
        failure_class=str(action.get("failure_classification") or "action_recovery"),
        generation=generation,
        evidence=evidence,
        selected_capability=action_kind,
        original_incident_id=(
            str(action["incident_budget_id"])
            if isinstance(action.get("incident_budget_id"), str)
            else None
        ),
        request={
            "original_action": recovery.get("original_action")
            or {"action_id": action.get("action_id"), "action_kind": action_kind}
        },
        acknowledgement={
            "execution_claim": action.get("execution_claim"),
            "routing_marker": recovery.get("routing_marker"),
        },
        result={"recovery_state": state},
        attempts=[
            item for item in action.get("attempts") or [] if isinstance(item, Mapping)
        ],
        outcome=outcome,  # type: ignore[arg-type]
        now=now,
        attempt_bound=max(int(action.get("attempt_bound") or 1), 1),
    )
    append_generation_history(action, contract)


def _work_tier(work_id: str) -> str | None:
    try:
        return parse_work_id_parts(work_id).tier
    except Exception:
        return None


def _review_owner_identity() -> dict | None:
    from cascade.review_owner import current_review_owner
    return current_review_owner()


def record_observed_review_publication(
    action_id: str, operation_id: str, source_head: str, *, root: Path,
) -> bool:
    """Record a witnessed publication without charging another action attempt."""
    from cascade.review_owner import review_owner_exited

    with task_lifecycle_lock(root=root):
        payload = _read_payload(root)
        action = _actions(payload).get(action_id) or {}
        checkpoint = action.get("checkpoint") or {}
        if (action.get("action_kind") != "review_rebase"
            or checkpoint.get("checkpoint_id") != f"source-publication:{operation_id}"
            or (checkpoint.get("shas") or {}).get("candidate") != source_head):
            return False
        state = action.get("recovery_state")
        if state == "completed":
            return True
        metadata = {"reason": "remote_publication_observed", "published_head": source_head,
                    "operation_id": operation_id}
        if state == "running":
            claim = action.get("execution_claim") or {}
            if not review_owner_exited(claim.get("owner_process")):
                return False
            finalize_attempt(action_id, action["attempt_count"], root=root, outcome="succeeded",
                             classification=None, recovery_state="completed", completion_metadata=metadata)
            return True
        if state not in {"blocked", "awaiting_owner_decision"}:
            return False
        action.update(recovery_state="completed", failure_classification=None,
                      completion_reconciliation=metadata, updated_at=_iso(None))
        _refresh_incident(action)
        payload["actions"][action_id] = action
        _write_payload(root, payload)
        return True


def reconcile_abandoned_review_publications(*, root: Path) -> int:
    """Fail proven-dead publication claims back to their owner, never retry Git.

    Run before board projection so malformed team documents cannot hide an
    interrupted publication. Unknown legacy owners remain untouched.
    """
    from cascade.review_owner import review_owner_exited
    repo = resolve_root(root)
    changed = 0
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        for action_id, action in actions.items():
            if action.get('action_kind') != 'review_rebase' or action.get('recovery_state') != 'running':
                continue
            claim = action.get('execution_claim') or {}
            if not review_owner_exited(claim.get('owner_process')):
                continue
            attempts = list(action.get('attempts') or [])
            if not attempts or attempts[-1].get('outcome') is not None:
                continue
            recovery = dict(action.get('recovery') or {})
            owner = recovery.get('owning_team') or {}
            evidence = dict(recovery.get('evidence') or {})
            investigation_id = f"recovery:{action_id}:owner-exited:{claim.get('claim_id')}"
            summary = ('The review publication process exited without recording a result. '
                       'Preserve the checkout; inspect remaining validators, local and remote heads, '
                       'and validation evidence before retrying publish_review_resolution. '
                       'A local commit alone does not prove publication.')
            # Enqueue before closing the attempt; replay after a crash deduplicates
            # this claim-specific request. No new action or dispatch is invented.
            if owner.get('kind') in _DECISION_OWNERS and owner.get('work_id'):
                _enqueue_recovery_request_if_missing(
                    str(owner['work_id']), investigation_id=investigation_id,
                    action_id=action_id, action_kind='review_rebase',
                    affected_work_id=str(owner['work_id']), failure_code='publication_owner_exited',
                    safe_summary=summary, conflicting_paths=(),
                    intended_target_ref=evidence.get('intended_target_ref'),
                    owner_kind=str(owner['kind']), review_id=evidence.get('review_id'), root=repo, now=None,
                )
                recovery['routing_marker'] = {'status': 'enqueued', 'investigation_id': investigation_id}
            evidence.update(failure_code='publication_owner_exited', safe_summary=summary)
            recovery['evidence'] = evidence
            finished = _iso(None)
            attempts[-1] = {**attempts[-1], 'outcome': 'failed', 'classification': 'owner_decision',
                           'completed_at': finished, 'completion_metadata': {'reason': 'publication_owner_exited'}}
            action.update(recovery_state='awaiting_owner_decision', failure_classification='owner_decision',
                          updated_at=finished, attempts=attempts, recovery=recovery)
            action.pop('execution_claim', None)
            _refresh_incident(action)
            changed += 1
        if changed:
            payload['actions'] = actions
            _write_payload(repo, payload)
    return changed
