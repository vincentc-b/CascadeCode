"""Generation-bound admission of late work to an existing Feature.

The repair receipt is deliberately stored in the existing action ledger.  A
queue event by itself is not authority: the watchdog joins it to this receipt
and to the exact active document bytes before allowing the introduction.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal, Mapping

from cascade.board.errors import BoardError, GitError
from cascade.board.gitutil import head_sha, last_commit_touching, read_blob
from cascade.board.parse import parse_doc, parse_text, render_doc
from cascade.board.store import save_doc
from cascade.board.types import WorkMeta
from cascade.comments.gate import blocking_threads_for, refusal_if_blocked
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.feature.registry import register_feature_tool
from cascade.feature.review_recovery import record_owner_stage
from cascade.task.action_recovery import (
    ActionRecoveryUnavailable,
    _actions,
    _read_payload,
    _write_payload,
)
from cascade.task.execution import execution_lease_is_live
from cascade.task.lifecycle_lock import (
    lifecycle_root,
    task_lifecycle_lock,
    task_lifecycle_read_lock,
)
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import (
    git_root_for_path,
    integration_branch,
    merged_board,
    resolve_mutation_owner,
)

RepairOperation = Literal["inspect", "admit", "resume"]
_ACTIVE_PHASES = frozenset(
    {
        "prepared",
        "authority_recorded",
        "parent_enabled",
        "delivery_pending",
        "review_pending",
        "integration_pending",
        "retirement_pending",
    }
)
_MARKER_PREFIX = "<!-- cascade-feature-repair:"
_OPEN_REVIEW_REQUIRED_FIELDS = (
    "reason",
    "approval_reference",
    "scope_reference",
    "review_url",
    "review_forge",
    "source_ref",
    "target_ref",
    "observed_source_head",
    "observed_target_head",
    "observed_review_generation",
)


class FeatureRepairError(ValueError):
    """The exact Feature repair cannot be admitted or resumed."""


class _FeatureRepairRefusal(FeatureRepairError):
    """Internal typed prerequisite result for open-review admission."""

    def __init__(self, code: str, next_prerequisite: str, *, terminal: bool = False):
        super().__init__(code)
        self.code = code
        self.next_prerequisite = next_prerequisite
        self.terminal = terminal


def _digest(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def _stable_action_id(feature_id: str, request_id: str) -> str:
    value = _digest(f"feature_repair\0{feature_id}\0{request_id}")[:24]
    return f"feature_repair:{feature_id}:{value}"


def _copy(value: Mapping[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(dict(value)))


def _result(action: Mapping[str, Any], *, replayed: bool = False) -> dict[str, Any]:
    phase = str(action.get("phase", ""))
    admitted = phase in _ACTIVE_PHASES
    verified = phase == "verified"
    return {
        "ok": admitted or verified,
        "action_id": action.get("action_id"),
        "generation": action.get("generation"),
        "phase": action.get("phase"),
        "blocker": action.get("delivery_prerequisite") or action.get("blocker"),
        "next_action": action.get("delivery_prerequisite") or action.get("next_action"),
        "classification": _copy(action["classification"]) if action.get("classification") else None,
        "evidence": {
            "authority_event_id": action.get("authority_event_id"),
            "introduction_commit": action.get("introduction_commit"),
            "introduction_blob": action.get("introduction_blob"),
        },
        "replayed": replayed,
        "requested": True,
        "admitted": admitted,
        "acknowledged": True,
        "executing": phase in {"delivery_pending", "review_pending", "integration_pending"},
        "executed": phase in {"retirement_pending", "verified"},
        "waiting": phase == "waiting",
        "refused": phase == "refused",
        "verification_pending": admitted and not verified,
        "verified": verified,
        "next_prerequisite": action.get("delivery_prerequisite") or action.get("next_action"),
    }


def _typed_refusal(
    action_id: str,
    refusal: _FeatureRepairRefusal,
    *,
    action: Mapping[str, Any] | None = None,
    replayed: bool = False,
) -> dict[str, Any]:
    phase = "refused" if refusal.terminal else "waiting"
    generation = action.get("generation") if action is not None else None
    return {
        "ok": False,
        "action_id": action_id,
        "generation": generation,
        "phase": phase,
        "blocker": refusal.code,
        "next_action": refusal.next_prerequisite,
        "next_prerequisite": refusal.next_prerequisite,
        "classification": _copy(action["classification"]) if action and action.get("classification") else None,
        "evidence": {},
        "replayed": replayed,
        "requested": True,
        "admitted": False,
        "acknowledged": action is not None,
        "executing": False,
        "executed": False,
        "waiting": not refusal.terminal,
        "refused": refusal.terminal,
        "verification_pending": False,
        "verified": False,
    }


def inspect_feature_repair(
    feature_id: str,
    request_id: str,
    *,
    root: Path,
) -> dict[str, Any]:
    """Inspect one stable request without creating lifecycle state."""

    repo = lifecycle_root(Path(root).resolve())
    action_id = _stable_action_id(feature_id, request_id)
    with task_lifecycle_read_lock(root=repo):
        action = _actions(_read_payload(repo)).get(action_id)
    if action is None:
        return {
            "ok": False,
            "action_id": action_id,
            "generation": None,
            "phase": "absent",
            "blocker": "repair_not_prepared",
            "next_action": "admit",
            "evidence": {},
            "replayed": False,
        }
    return _result(action, replayed=True)


def inspect_open_review_repair(
    feature_id: str,
    request_id: str,
    *,
    root: Path,
    reason: str | None = None,
    evidence: Mapping[str, Any] | None = None,
    requesting_parent_id: str | None = None,
    authenticated_human: AuthenticatedHuman | None = None,
    approval_reference: str | None = None,
    scope_reference: str | None = None,
    review_url: str | None = None,
    review_forge: str | None = None,
    source_ref: str | None = None,
    target_ref: str | None = None,
    observed_source_head: str | None = None,
    observed_target_head: str | None = None,
    observed_review_generation: int | None = None,
    claim_id: str | None = None,
    incident_budget_id: str | None = None,
) -> dict[str, Any]:
    """Inspect an open-review replay and enforce its canonical fingerprint."""

    try:
        request = _open_review_request(
            reason=reason,
            evidence=evidence,
            requesting_parent_id=requesting_parent_id,
            authenticated_human=authenticated_human,
            approval_reference=approval_reference,
            scope_reference=scope_reference,
            review_url=review_url,
            review_forge=review_forge,
            source_ref=source_ref,
            target_ref=target_ref,
            observed_source_head=observed_source_head,
            observed_target_head=observed_target_head,
            observed_review_generation=observed_review_generation,
            claim_id=claim_id,
            incident_budget_id=incident_budget_id,
        )
    except FeatureRepairError as exc:
        code = str(exc).replace(" ", "_")
        return _typed_refusal(
            _stable_action_id(feature_id, request_id),
            _FeatureRepairRefusal(code, "complete_repair_request"),
        )
    if request is None:  # pragma: no cover - the wrapper requires open-review fields
        raise FeatureRepairError("open review repair request content is required")

    repo = lifecycle_root(Path(root).resolve())
    action_id = _stable_action_id(feature_id, request_id)
    with task_lifecycle_read_lock(root=repo):
        actions = _actions(_read_payload(repo))
        action = actions.get(action_id)
        if action is None:
            writer = max((row for row in actions.values() if row.get("kind") == "feature_repair"
                          and row.get("feature_id") == feature_id and row.get("phase") in _ACTIVE_PHASES),
                         key=lambda row: int(row.get("generation") or 0), default=None)
            if writer is not None:
                return _typed_refusal(writer["action_id"], _FeatureRepairRefusal(
                    "repair_writer_active", "join_current_repair_generation"), action=writer, replayed=True)
            candidate = None
            try:
                generation = 1 + max((int(row.get("generation") or 0) for row in actions.values()
                                      if row.get("kind") == "feature_repair" and row.get("feature_id") == feature_id), default=0)
                candidate = _prepare_open_review_action(
                    feature_id, request_id, action_id=action_id, generation=generation,
                    request=request, claim_owner=None, root=repo,
                )
                doc, owner_root = _current_feature(feature_id, repo)
                _recheck_action(candidate, doc, owner_root=owner_root, task_id=None, root=repo)
            except _FeatureRepairRefusal as refusal:
                return _typed_refusal(action_id, refusal) | {
                    "classification": candidate.get("classification") if candidate else None}
            except (BoardError, FeatureRepairError):
                return _typed_refusal(action_id, _FeatureRepairRefusal(
                    "review_checkout_unavailable", "restore_canonical_feature_owner"))
            return inspect_feature_repair(feature_id, request_id, root=repo) | {
                "classification": candidate["classification"]}
    if action.get("request_digest") != _request_digest(request):
        return _typed_refusal(
            action_id,
            _FeatureRepairRefusal(
                "request_content_changed",
                "submit_a_new_request_id",
                terminal=True,
            ),
            action=action,
            replayed=True,
        )
    return _result(action, replayed=True)


def feature_repair(
    feature_id: str,
    request_id: str,
    *,
    root: Path,
    operation: RepairOperation = "inspect",
    task_id: str | None = None,
    approval_reference: str | None = None,
    scope_reference: str | None = None,
    expected_generation: int | None = None,
    claim_owner: str | None = None,
    reason: str | None = None,
    evidence: Mapping[str, Any] | None = None,
    requesting_parent_id: str | None = None,
    authenticated_human: AuthenticatedHuman | None = None,
    review_url: str | None = None,
    review_forge: str | None = None,
    source_ref: str | None = None,
    target_ref: str | None = None,
    observed_source_head: str | None = None,
    observed_target_head: str | None = None,
    observed_review_generation: int | None = None,
    claim_id: str | None = None,
    incident_budget_id: str | None = None,
) -> dict[str, Any]:
    """Inspect, admit, or resume an exact generation-bound Feature repair.

    ``request_id`` is the queued Task delivery action (or reserved mint request)
    identity.  It, rather than a caller-selected role, supplies replay identity.
    """

    if operation == "inspect":
        return inspect_feature_repair(feature_id, request_id, root=root)
    if operation not in {"admit", "resume"}:
        raise FeatureRepairError(f"unknown feature repair operation: {operation}")
    open_request = _open_review_request(
        reason=reason,
        evidence=evidence,
        requesting_parent_id=requesting_parent_id,
        authenticated_human=authenticated_human,
        approval_reference=approval_reference,
        scope_reference=scope_reference,
        review_url=review_url,
        review_forge=review_forge,
        source_ref=source_ref,
        target_ref=target_ref,
        observed_source_head=observed_source_head,
        observed_target_head=observed_target_head,
        observed_review_generation=observed_review_generation,
        claim_id=claim_id,
        incident_budget_id=incident_budget_id,
    )
    return _admit_or_resume(
        feature_id,
        request_id,
        root=Path(root).resolve(),
        task_id=task_id,
        approval_reference=approval_reference,
        scope_reference=scope_reference,
        expected_generation=expected_generation,
        claim_owner=claim_owner,
        resume=operation == "resume",
        open_request=open_request,
    )


def admit_feature_repair(
    feature_id: str, request_id: str, *, root: Path, **kwargs: Any
) -> dict[str, Any]:
    return feature_repair(
        feature_id, request_id, root=root, operation="admit", **kwargs
    )


def resume_feature_repair(
    feature_id: str, request_id: str, *, root: Path, **kwargs: Any
) -> dict[str, Any]:
    return feature_repair(
        feature_id, request_id, root=root, operation="resume", **kwargs
    )


def admit_open_review_repair(
    feature_id: str, request_id: str, *, root: Path, **kwargs: Any
) -> dict[str, Any]:
    """Admit one scoped request against the Feature's existing open review.

    The caller supplies the review observation it is acting on.  Admission
    joins that evidence to the current local review registry while holding the
    lifecycle fence; stale or incomplete evidence is returned as a typed
    prerequisite rather than being converted into a new review or Task
    mismatch.
    """

    try:
        return feature_repair(
            feature_id, request_id, root=root, operation="admit", **kwargs
        )
    except BoardError:
        return _typed_refusal(
            _stable_action_id(feature_id, request_id),
            _FeatureRepairRefusal("review_checkout_unavailable", "restore_canonical_feature_owner"),
        )
    except FeatureRepairError as exc:
        code = str(exc).replace(" ", "_")
        return _typed_refusal(
            _stable_action_id(feature_id, request_id),
            _FeatureRepairRefusal(code, "complete_repair_request"),
        )


def _unexecuted_disposition_result(
    action: Mapping[str, Any], *, replayed: bool
) -> dict[str, Any]:
    disposition = action.get("unexecuted_disposition")
    return {
        "ok": True,
        "action_id": action.get("action_id"),
        "generation": action.get("generation"),
        "phase": action.get("phase"),
        "disposition": _copy(disposition) if isinstance(disposition, Mapping) else None,
        "replayed": replayed,
        "requested": True,
        "admitted": False,
        "acknowledged": True,
        "executing": False,
        "executed": False,
        "waiting": False,
        "refused": False,
        "verification_pending": False,
        "verified": False,
        "next_prerequisite": "reconcile_original_review_acceptance",
    }


def _accepted_epic_retarget(
    action: Mapping[str, Any], record: Mapping[str, Any],
    snapshot: Mapping[str, Any] | None, *, root: Path,
) -> bool:
    """An accepted native retarget can obsolete a never-admitted request."""
    from cascade.review import _actual_accepted_merge_identity
    from cascade.watchdog.incident_postcheck import _intended_target_contains, _required_checks

    if (
        not isinstance(snapshot, Mapping)
        or not str(action.get("target_ref") or "").startswith("feat/")
        or record.get("target_branch") != f"epic/{action.get('epic_id')}"
        or snapshot.get("state") != "merged"
    ):
        return False
    accepted = _actual_accepted_merge_identity(record, snapshot, root=root)
    if accepted is None:
        return False
    target_head = str(accepted["observed_target_head"])
    merge_sha = str(accepted["merge_sha"])
    source_head = str(accepted["source_revision"])
    try:
        parents = subprocess.check_output(
            ["git", "show", "-s", "--format=%P", merge_sha], cwd=root,
            text=True, stderr=subprocess.DEVNULL, timeout=5,
        ).split()
    except (OSError, subprocess.SubprocessError):
        return False
    if len(parents) != 2 or parents[1] != source_head:
        return False
    return bool(
        _required_checks(snapshot, source_head, target_head).get("verified")
        and _intended_target_contains(
            root, str(record["target_branch"]), target_head, merge_sha,
        ) is True
    )


def retire_obsolete_review_request(
    feature_id: str, record: dict[str, object], snapshot: dict[str, object], *, root: Path,
) -> None:
    """Retire a repair when its original PR merged before publication."""
    from cascade.review import (
        _exact_accepted_observation, _external_review_approval_is_exact,
        matching_exact_result_receipt,
    )
    from cascade.workspace.integration_worktree import merged_board

    action = latest_feature_repair_records([feature_id], root=root).get(feature_id)
    if (
        not action or action.get("publication_receipt")
        or action.get("repair_route") != "open_review"
        or action.get("review_generation") != int(record.get("current_generation") or 0)
        or action.get("review_url") != record.get("url")
        or action.get("source_ref") != record.get("source_branch")
        or action.get("review_forge") != record.get("forge")
    ):
        return
    passive = action.get("phase") in {"prepared", "waiting", "refused"}
    if (passive and action.get("target_ref") != record.get("target_branch")
        and not _accepted_epic_retarget(action, record, snapshot, root=root)):
        return
    if not passive and action.get("phase") not in _ACTIVE_PHASES:
        return
    feature = merged_board(root).by_id.get(feature_id)
    identity = _exact_accepted_observation(record, snapshot, root)
    if (
        not feature or not feature.parent or action.get("epic_id") != feature.parent
        or action.get("request_authority") != {"kind": "parent", "id": feature.parent}
        or identity is None or matching_exact_result_receipt(record, snapshot, root=root) is None
        or not _external_review_approval_is_exact(record, snapshot, identity, feature_id, root)
    ):
        return
    if not isinstance(action.get("action_id"), str) or type(action.get("generation")) is not int:
        return
    if record.get("target_branch") != f"epic/{feature.parent}":
        return
    if not passive:
        # A merged PR cannot accept another push. Keep any local changes on
        # their branch and send the decision to the Epic reviewing that merge.
        # Never label this unpublished repair verified.
        from cascade.review import review_record_for_feature
        from cascade.team_supervision import message_team

        repo = lifecycle_root(root)
        with task_lifecycle_lock(root=repo):
            payload = _read_payload(repo)
            actions = _actions(payload)
            current = review_record_for_feature(feature_id, root=root)
            if (actions.get(action["action_id"]) != action or not current
                or any(current.get(key) != record.get(key) for key in (
                    "url", "current_generation", "source_branch", "target_branch", "source_head", "target_head",
                ))):
                return
            for child_id in (action.get("reserved_task_id"), action.get("reserved_verifier_task_id")):
                if child_id:
                    child = merged_board(root).by_id.get(child_id)
                    if not child or child.status != "completed" or execution_lease_is_live(child_id, root=root):
                        return
            message_team(
                feature.parent,
                f"{record['url']} merged before the repair for {action.get('reason')} was published. "
                f"Inspect {record['source_branch']} for unpublished work and carry any needed "
                f"changes into the Epic PR. The merge was {identity['merge_sha']}.",
                f"merged-before-publication:{action['action_id']}", feature_id=feature_id, root=root,
            )
            action.update(phase="superseded", blocker=None, next_action=None,
                          superseded_by_merge=identity["merge_sha"],
                          updated_at=datetime.now(timezone.utc).isoformat())
            actions[action["action_id"]] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
        return
    supersede_unexecuted_feature_repair(
        feature_id, action["action_id"], action["generation"], expected_action=action,
        requesting_parent_id=feature.parent, root=root,
        evidence_references={
            "review": str(record["url"]), "accepted_merge": str(identity["merge_sha"]),
            "accepted_source": str(identity["source_revision"]),
        },
    )


def supersede_unexecuted_feature_repair(
    feature_id: str,
    action_id: str,
    generation: int,
    *,
    expected_action: Mapping[str, Any],
    evidence_references: Mapping[str, str],
    root: Path,
    requesting_parent_id: str | None = None,
    authenticated_human: AuthenticatedHuman | None = None,
) -> dict[str, Any]:
    """Terminally retain a never-authorized repair request as unexecuted.

    This transition does not accept delivery and does not emit queue authority.
    Every absence proof and the original request binding is rechecked under the
    existing lifecycle fence; unknown or positive execution evidence refuses
    without changing the action.
    """

    def refuse(code: str, prerequisite: str) -> dict[str, Any]:
        return _typed_refusal(
            action_id,
            _FeatureRepairRefusal(code, prerequisite, terminal=True),
            action=action if isinstance(action, Mapping) else None,
        )

    if (
        not feature_id.startswith("feat_")
        or not isinstance(action_id, str)
        or not action_id
        or isinstance(generation, bool)
        or not isinstance(generation, int)
        or generation < 1
    ):
        raise FeatureRepairError("stable Feature action and positive generation required")
    if authenticated_human is not None and not isinstance(
        authenticated_human, AuthenticatedHuman
    ):
        raise FeatureRepairError("authenticated_human must come from an authenticated boundary")
    if bool(requesting_parent_id) == bool(authenticated_human):
        raise FeatureRepairError(
            "unexecuted disposition requires exactly one parent or authenticated human"
        )
    if not isinstance(expected_action, Mapping):
        raise FeatureRepairError("expected action evidence must be a mapping")
    if (
        not isinstance(evidence_references, Mapping)
        or len(evidence_references) == 0
        or len(evidence_references) > 20
    ):
        raise FeatureRepairError("unexecuted evidence references are out of bounds")
    normalized_references: dict[str, str] = {}
    for key, value in evidence_references.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise FeatureRepairError("unexecuted evidence references must be text")
        key_text = " ".join(key.split())
        value_text = " ".join(value.split())
        if (
            not key_text
            or not value_text
            or len(key_text.encode()) > 128
            or len(value_text.encode()) > 512
        ):
            raise FeatureRepairError("unexecuted evidence reference is out of bounds")
        normalized_references[key_text] = value_text

    repo = lifecycle_root(Path(root).resolve())
    from cascade.review import review_record_for_feature

    preview = review_record_for_feature(feature_id, root=repo)
    retarget_snapshot = None
    if (
        isinstance(preview, Mapping)
        and preview.get("url") == expected_action.get("review_url")
        and preview.get("target_branch") != expected_action.get("target_ref")
    ):
        from cascade.review import _record_to_mr
        from cascade.tracking import merge_request_snapshot

        try:
            retarget_snapshot = merge_request_snapshot(repo, _record_to_mr(preview))
        except (GitError, OSError, ValueError, KeyError):
            pass
    action: Mapping[str, Any] | None = None
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = actions.get(action_id)
        if not isinstance(action, Mapping):
            return refuse("repair_action_missing", "restore_original_repair_action")
        if action.get("feature_id") != feature_id or action.get("kind") != "feature_repair":
            return refuse("foreign_repair_action", "restore_original_repair_action")
        if action.get("repair_route") != "open_review":
            return refuse("unsupported_repair_route", "use_original_open_review_action")
        if action.get("generation") != generation:
            return refuse("repair_generation_changed", "refresh_original_repair_generation")
        if any(
            row.get("kind") == "feature_repair"
            and row.get("feature_id") == feature_id
            and int(row.get("generation") or 0) > generation
            for row in actions.values()
        ):
            return refuse("repair_generation_superseded", "join_current_repair_generation")

        binding_fields = (
            "action_id", "feature_id", "epic_id", "generation", "request_id",
            "request_digest", "owner_fingerprint", "review_generation", "review_url",
            "review_forge", "source_ref", "target_ref", "source_head", "target_head",
            "prior_document_path", "prior_document_digest", "intended_active_path",
            "intended_document_digest",
        )
        if any(expected_action.get(field) != action.get(field) for field in binding_fields):
            return refuse("repair_content_changed", "refresh_original_repair_evidence")

        digest_request = {
            "reason": action.get("reason"),
            "evidence": action.get("request_evidence"),
            "approval_reference": action.get("approval_reference"),
            "scope_reference": action.get("scope_reference"),
            "review_url": action.get("review_url"),
            "review_forge": action.get("review_forge"),
            "source_ref": action.get("source_ref"),
            "target_ref": action.get("target_ref"),
            "observed_source_head": action.get("source_head"),
            "observed_target_head": action.get("target_head"),
            "observed_review_generation": action.get("review_generation"),
            "claim_id": action.get("claim_id"),
            "incident_budget_id": action.get("incident_budget_id"),
            "authority": action.get("request_authority"),
        }
        if action.get("request_digest") != _request_digest(digest_request):
            return refuse("repair_request_digest_invalid", "restore_original_repair_content")

        try:
            doc, owner_root = _current_feature(feature_id, repo)
        except (FeatureRepairError, OSError):
            return refuse("repair_owner_unavailable", "restore_canonical_feature_owner")
        if action.get("epic_id") != doc.meta.parent:
            return refuse("repair_owner_changed", "restore_canonical_feature_owner")
        if requesting_parent_id is not None and requesting_parent_id != doc.meta.parent:
            return refuse("parent_authority_changed", "request_from_current_parent")
        expected_owner = _digest(
            "\0".join(
                (
                    str(repo.resolve()),
                    str(owner_root.resolve()),
                    feature_id,
                    str(doc.meta.parent or ""),
                    str(action.get("prior_document_path") or ""),
                )
            )
        )
        if expected_owner != action.get("owner_fingerprint"):
            return refuse("repair_owner_changed", "restore_canonical_feature_owner")

        record = review_record_for_feature(feature_id, root=repo)
        expected_review = {
            "review_generation": int(record.get("current_generation") or 0)
            if isinstance(record, Mapping) else None,
            "review_url": record.get("url") if isinstance(record, Mapping) else None,
            "review_forge": record.get("forge") if isinstance(record, Mapping) else None,
            "source_ref": record.get("source_branch") if isinstance(record, Mapping) else None,
            "target_ref": record.get("target_branch") if isinstance(record, Mapping) else None,
        }
        if not isinstance(record, Mapping) or any(
            action.get(field) != value
            for field, value in expected_review.items()
            if field != "target_ref"
        ):
            return refuse("original_review_changed", "restore_original_review_identity")
        if action.get("target_ref") != expected_review["target_ref"] and not (
            record == preview
            and _accepted_epic_retarget(action, record, retarget_snapshot, root=repo)
        ):
            return refuse("original_review_changed", "restore_original_review_identity")

        disposition = action.get("unexecuted_disposition")
        digest_payload = {
            "action": {field: action.get(field) for field in binding_fields},
            "evidence_references": normalized_references,
        }
        evidence_digest = _digest(
            json.dumps(digest_payload, sort_keys=True, separators=(",", ":"))
        )
        if action.get("phase") == "superseded_unexecuted":
            if (
                isinstance(disposition, Mapping)
                and disposition.get("evidence_digest") == evidence_digest
                and disposition.get("evidence_references") == normalized_references
            ):
                return _unexecuted_disposition_result(action, replayed=True)
            return refuse("disposition_evidence_changed", "use_original_disposition_evidence")
        if action.get("phase") not in {"prepared", "waiting", "refused"}:
            return refuse("repair_was_admitted", "reconcile_executed_repair")

        forbidden = (
            "authority_event_id", "authority_recorded_at", "introduction_commit",
            "introduction_blob", "introduced_at", "reserved_task_id",
            "reserved_task_spec_digest", "reserved_mint_request_digest", "child_persisted",
            "reserved_verifier_task_id", "reserved_verifier_task_spec_digest",
            "reserved_verifier_mint_request_digest", "verifier_child_persisted",
            "verifier_final_validation",
            "claim_id", "claim_owner", "incident_budget_id", "final_validation",
            "verification_postcheck", "verified_at", "execution_result",
        )
        if any(action.get(field) not in (None, False, "", [], {}) for field in forbidden):
            return refuse("repair_execution_evidence_present", "reconcile_executed_repair")
        attempts = action.get("attempts")
        if not isinstance(attempts, list) or any(
            not isinstance(row, Mapping) or "outcome" not in row or row["outcome"] not in (None, "")
            for row in attempts
        ):
            return refuse("repair_execution_evidence_unknown", "inspect_repair_attempts")
        try:
            events, _ = read_events(feature_id, 0, root=repo)
        except (OSError, ValueError):
            return refuse("repair_authority_evidence_unknown", "restore_feature_queue")
        if any(
            event.type == "FeatureRepairAuthorized"
            and (
                event.payload.get("action_id") == action_id
                or event.payload.get("generation") == generation
            )
            for event in events
        ):
            return refuse("repair_authority_event_present", "reconcile_executed_repair")
        def contains_action_binding(value: object) -> bool:
            if isinstance(value, Mapping):
                if value.get("action_id") == action_id or value.get(
                    "repair_action_id"
                ) == action_id:
                    return True
                return any(contains_action_binding(row) for row in value.values())
            if isinstance(value, list):
                return any(contains_action_binding(row) for row in value)
            return False

        for section in ("incident_budgets", "executions"):
            evidence = payload.get(section)
            if evidence is not None and not isinstance(evidence, Mapping):
                return refuse(
                    "repair_execution_evidence_unknown",
                    "restore_canonical_execution_evidence",
                )
            if contains_action_binding(evidence):
                return refuse(
                    "repair_execution_evidence_present", "reconcile_executed_repair"
                )

        serialized = json.dumps(
            {"evidence_references": normalized_references, "evidence_digest": evidence_digest},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        if len(serialized) > 32 * 1024:
            raise FeatureRepairError("unexecuted disposition evidence exceeds byte limit")
        now = datetime.now(timezone.utc).isoformat()
        updated = dict(action)
        updated.update(
            phase="superseded_unexecuted",
            blocker=None,
            next_action="reconcile_original_review_acceptance",
            unexecuted_disposition={
                "status": "superseded_unexecuted",
                "action_id": action_id,
                "generation": generation,
                "evidence_references": normalized_references,
                "evidence_digest": evidence_digest,
                "disposed_at": now,
                "admitted": False,
                "executed": False,
                "verified": False,
            },
            updated_at=now,
        )
        actions[action_id] = updated
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _unexecuted_disposition_result(updated, replayed=False)


def repair_action_for_mint(
    feature_id: str, request_id: str, *, root: Path
) -> dict[str, Any]:
    """Return the admitted mint action bound to the current Feature generation.

    Callers hold ``task_lifecycle_lock``.  This deliberately reads the action
    ledger without acquiring a review-registry lock, preserving the lifecycle
    lock ordering used by mint and closeout.
    """

    action_id = _stable_action_id(feature_id, request_id)
    action = _actions(_read_payload(lifecycle_root(root))).get(action_id)
    if (
        action is None
        or action.get("kind") != "feature_repair"
        or action.get("feature_id") != feature_id
        or action.get("task_id") is not None
        or action.get("phase") not in _ACTIVE_PHASES
    ):
        raise FeatureRepairError("mint requires an admitted feature repair action")
    marker = (
        f"{_MARKER_PREFIX} action_id={action_id} "
        f"generation={action.get('generation')} -->"
    )
    doc, _ = _current_feature(feature_id, lifecycle_root(root))
    if doc.meta.status != "active" or marker not in doc.body:
        raise FeatureRepairError("mint repair generation is not the current Feature")
    return action


def reserve_repair_child(
    action_id: str,
    *,
    task_id: str,
    spec_digest: str,
    request_digest: str,
    root: Path,
    verifier: bool = False,
    replacing: str | None = None,
) -> dict[str, Any]:
    """Persist one child identity and exact spec before either parent write.

    Replaying the same action returns the same reservation.  A changed title,
    dependency set, backend selection, or other rendered-spec field changes the
    digest and therefore fails closed instead of allocating another Task.
    """

    repo = lifecycle_root(root)
    payload = _read_payload(repo)
    actions = _actions(payload)
    action = actions.get(action_id)
    if action is None or action.get("kind") != "feature_repair":
        raise FeatureRepairError(
            "feature repair action disappeared before child reserve"
        )
    if (action.get("classification") or {}).get("lane") in {"mechanical", "bounded_semantic"}:
        raise FeatureRepairError("reconciliation lane cannot reserve a repair Task")
    if verifier and (
        action.get("repair_route") != "open_review"
        or not action.get("final_validation")
        or not action.get("reserved_task_id")
        or action.get("reserved_task_id") == task_id
    ):
        raise FeatureRepairError("verifier requires a distinct validated repair child")
    reservation = "reserved_verifier" if verifier else "reserved"
    existing_id = action.get(f"{reservation}_task_id")
    existing_digest = action.get(f"{reservation}_task_spec_digest")
    if replacing and existing_id == replacing:
        prefix = "verifier_" if verifier else ""
        if action.get(prefix + "delivery_receipt"):
            raise FeatureRepairError("delivered repair cannot be replaced")
        # Keep the same action and budget. The rejected commit's validation
        # must never transfer to the next implementer.
        action.pop(prefix + "final_validation", None)
        action[prefix + "child_persisted"] = False
    elif existing_id is not None or existing_digest is not None:
        if (
            existing_id != task_id
            or existing_digest != spec_digest
            or action.get(f"{reservation}_mint_request_digest") != request_digest
        ):
            raise FeatureRepairError("reserved repair child specification changed")
        return action
    action.update(
        {
            f"{reservation}_task_id": task_id,
            f"{reservation}_task_spec_digest": spec_digest,
            f"{reservation}_mint_request_digest": request_digest,
        },
        phase="delivery_pending",
        next_action="persist_reserved_verifier" if verifier else "persist_reserved_task",
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    actions[action_id] = action
    payload["actions"] = actions
    _write_payload(repo, payload)
    return action


def mark_repair_child_persisted(
    action_id: str, *, root: Path, verifier: bool = False
) -> None:
    """Checkpoint both idempotent child writes after canonical readback."""

    repo = lifecycle_root(root)
    payload = _read_payload(repo)
    actions = _actions(payload)
    action = actions.get(action_id)
    if action is None or action.get("kind") != "feature_repair":
        raise FeatureRepairError("feature repair action disappeared after child write")
    action.update(
        {"verifier_child_persisted" if verifier else "child_persisted": True},
        phase="delivery_pending",
        next_action="deliver_reserved_verifier" if verifier else "deliver_reserved_task",
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    actions[action_id] = action
    payload["actions"] = actions
    _write_payload(repo, payload)


def current_feature_repair_generation(feature_id: str, *, root: Path) -> int:
    """Return the greatest live repair generation, or zero for ordinary work."""

    try:
        actions = _actions(_read_payload(lifecycle_root(root)))
    except ActionRecoveryUnavailable:
        return 0
    return max(
        (
            int(action.get("generation") or 0)
            for action in actions.values()
            if action.get("kind") == "feature_repair"
            and action.get("feature_id") == feature_id
            and action.get("phase") in _ACTIVE_PHASES
        ),
        default=0,
    )


def current_feature_repair_record(
    feature_id: str, *, root: Path
) -> dict[str, Any] | None:
    """Return a copy of the greatest live repair action for review binding."""

    return current_feature_repair_records([feature_id], root=root).get(feature_id)


def current_feature_repair_records(
    feature_ids: list[str] | tuple[str, ...] | set[str], *, root: Path, strict: bool = False
) -> dict[str, dict[str, Any]]:
    """Select live repairs in one read. Strict callers require a readable ledger."""
    wanted = set(feature_ids)
    if not wanted:
        return {}
    try:
        actions = _actions(_read_payload(lifecycle_root(root)))
    except ActionRecoveryUnavailable:
        if strict:
            raise
        return {}
    return _select_current_repairs(actions, wanted)


def _select_current_repairs(
    actions: dict[str, dict[str, Any]], wanted: set[str],
) -> dict[str, dict[str, Any]]:
    current: dict[str, dict[str, Any]] = {}
    for action in actions.values():
        feature_id = action.get("feature_id")
        if (action.get("kind") != "feature_repair" or feature_id not in wanted
            or action.get("phase") not in _ACTIVE_PHASES):
            continue
        key = str(feature_id)
        previous = current.get(key)
        if previous is None or int(action.get("generation") or 0) > int(previous.get("generation") or 0):
            current[key] = _copy(action)
    return current


def latest_feature_repair_records(
    feature_ids: list[str] | tuple[str, ...] | set[str], *, root: Path
) -> dict[str, dict[str, Any]]:
    """Project the latest durable repair for each Feature with one ledger read.

    Unlike ``current_feature_repair_record``, this read model retains waiting,
    refused, and verified generations.  Those phases are no longer execution
    authority, but they remain the canonical explanation shown to operators.
    """

    wanted = set(feature_ids)
    if not wanted:
        return {}
    try:
        ledger = _read_payload(lifecycle_root(root))
        actions = _actions(ledger)
    except ActionRecoveryUnavailable:
        return {}

    def generation(action: Mapping[str, Any]) -> int:
        value = action.get("generation")
        return value if type(value) is int and value >= 0 else 0

    latest: dict[str, dict[str, Any]] = {}
    for action in actions.values():
        feature_id = action.get("feature_id")
        if (
            action.get("kind") != "feature_repair"
            or action.get("repair_route") != "open_review"
            or feature_id not in wanted
        ):
            continue
        previous = latest.get(str(feature_id))
        if previous is None or generation(action) > generation(previous):
            latest[str(feature_id)] = _copy(action)

    from cascade.task.execution import BUDGET_EXHAUSTION_REASONS, repair_blocker, repair_refusal

    # Read the reservation and its owner from the same snapshot. A pending
    # delivery by itself says nothing about whether a worker can proceed.
    for action in latest.values():
        if action.get("phase") not in {"parent_enabled", "delivery_pending"}:
            continue
        child = (ledger.get("executions") or {}).get(action.get("reserved_task_id")) or {}
        budget = (ledger.get("incident_budgets") or {}).get(action.get("incident_budget_id")) or {}
        if budget.get("status") == "exhausted" and child.get("phase") not in {"awaiting_merge", "merge_blocked"}:
            action["repair_blocker"] = repair_refusal("bounded_extension_required")
            if ((repair_blocker(child) or {}).get("reason") in BUDGET_EXHAUSTION_REASONS
                    and action.get("phase") == "delivery_pending"
                    and not budget.get("extensions")):
                action["repair_blocker"]["resume_task_id"] = action["reserved_task_id"]
        elif blocker := repair_blocker(child):
            action["repair_blocker"] = blocker
    return latest


def feature_repair_actions(feature_id: str, *, root: Path) -> list[dict[str, Any]]:
    """Project all generations for closeout while the lifecycle fence is held."""

    try:
        actions = _actions(_read_payload(lifecycle_root(root)))
    except ActionRecoveryUnavailable:
        return []
    return [
        _copy(action)
        for action in actions.values()
        if action.get("kind") == "feature_repair"
        and action.get("feature_id") == feature_id
    ]


def mark_feature_repair_verified(
    feature_id: str,
    generation: int,
    *,
    postcheck: Mapping[str, Any],
    root: Path,
) -> bool:
    """Fence one exact generation to an independent Watchdog receipt.

    Delivery, publication and lifecycle callers are deliberately unable to
    manufacture this transition: the receipt must name the canonical action,
    corrected review head, check-policy observation and Epic integration proof.
    """

    repo = lifecycle_root(root)
    with task_lifecycle_lock(root=repo):
        return _mark_feature_repair_verified_locked(
            feature_id, generation, postcheck=postcheck, repo=repo
        )


def _mark_feature_repair_verified_locked(
    feature_id: str,
    generation: int,
    *,
    postcheck: Mapping[str, Any],
    repo: Path,
) -> bool:
    """Apply the exact receipt while the lifecycle fence is held."""

    payload = _read_payload(repo)
    actions = _actions(payload)
    if postcheck.get("verified") is not True:
        return False
    current = max(
        (
            row
            for row in actions.values()
            if row.get("kind") == "feature_repair"
            and row.get("repair_route") == "open_review"
            and row.get("feature_id") == feature_id
            and row.get("phase") in _ACTIVE_PHASES
        ),
        key=lambda row: int(row.get("generation") or 0),
        default=None,
    )
    if (
        not isinstance(current, Mapping)
        or current.get("generation") != generation
        or current.get("action_id") != postcheck.get("repair_action_id")
        or not isinstance(postcheck.get("required_check_policy"), Mapping)
        or not isinstance(postcheck.get("required_check_results"), Mapping)
        or not postcheck.get("accepted_merge_sha")
        or not postcheck.get("target_head")
    ):
        return False
    for action_id, action in actions.items():
        if (
            action.get("kind") == "feature_repair"
            and action.get("feature_id") == feature_id
            and int(action.get("generation") or 0) == generation
            and action.get("action_id") == postcheck.get("repair_action_id")
            and postcheck.get("repair_generation") == generation
            and postcheck.get("source_head")
            == postcheck.get("checked_source_head")
        ):
            action.update(
                phase="verified",
                next_action=None,
                verification_postcheck=_copy(postcheck),
                verified_at=datetime.now(timezone.utc).isoformat(),
                updated_at=datetime.now(timezone.utc).isoformat(),
            )
            if action.get("owner_stage"):
                record_owner_stage(action, "verified")
            actions[action_id] = action
            break
    else:
        return False
    payload["actions"] = actions
    _write_payload(repo, payload)
    return True


def mark_legacy_feature_repair_verified(
    feature_id: str, generation: int, *, root: Path
) -> None:
    """Preserve completed-parent mismatch closeout outside open-review repair."""

    repo = lifecycle_root(root)
    payload = _read_payload(repo)
    actions = _actions(payload)
    for action_id, action in actions.items():
        if (
            action.get("kind") == "feature_repair"
            and action.get("repair_route") != "open_review"
            and action.get("feature_id") == feature_id
            and int(action.get("generation") or 0) == generation
        ):
            action.update(
                phase="verified",
                next_action=None,
                verified_at=datetime.now(timezone.utc).isoformat(),
                updated_at=datetime.now(timezone.utc).isoformat(),
            )
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
            return


def mark_feature_repair_delivery_pending(
    task_id: str, delivery_evidence: Mapping[str, str], *, root: Path
) -> None:
    """Bind a green Task pair to the live repair without changing its identity."""

    repo = lifecycle_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        candidates = [
            (action_id, action)
            for action_id, action in actions.items()
            if action.get("kind") == "feature_repair"
            and action.get("phase") in _ACTIVE_PHASES
            and (
                action.get("task_id") == task_id
                or action.get("reserved_task_id") == task_id
                or action.get("reserved_verifier_task_id") == task_id
                or action.get("request_id") == f"{task_id}:queued_merge"
            )
        ]
        if not candidates:
            return
        action_id, action = max(
            candidates, key=lambda row: int(row[1].get("generation") or 0)
        )
        if action.get("phase") in {"prepared", "authority_recorded"}:
            raise FeatureRepairError(
                "Task validation cannot precede repair parent introduction"
            )
        if (action.get("schema_version") == 1 and action.get("task_id") == task_id
                and action.get("request_id") == f"{task_id}:queued_merge"):
            from cascade.task.action_recovery import load_action

            queued = load_action(f"{task_id}:queued_merge", root=repo)
            if queued and queued.get("recovery_state") == "completed":
                reconciled = reconcile_feature_repair_delivery(action["feature_id"], root=root)
                receipt = (reconciled or {}).get("delivery_receipt") or {}
                if receipt.get("final_validation") != dict(delivery_evidence):
                    raise FeatureRepairError("completed original delivery requires exact admission receipt")
                return
        verifier = action.get("reserved_verifier_task_id") == task_id
        receipt_key = "verifier_delivery_receipt" if verifier else "delivery_receipt"
        if action.get(receipt_key):
            if action[receipt_key]["final_validation"] != dict(delivery_evidence):
                raise FeatureRepairError("completed repair delivery evidence changed")
            return
        action.update(
            {"verifier_final_validation" if verifier else "final_validation": dict(delivery_evidence)},
            phase="delivery_pending",
            next_action="merge_verifier_task_delivery" if verifier else "merge_original_task_delivery",
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(repo, payload)


def continue_mechanical_review_repair(feature_id: str, *, root: Path) -> None:
    """Materialize the admitted clean merge in the registered source checkout."""
    from cascade.board.gitutil import _run
    from cascade.review_rebase import _remote_head
    from cascade.workspace.branch_synchronization import _worktree_cleanliness
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    with task_lifecycle_lock(root=root):
        action = current_feature_repair_record(feature_id, root=root)
        classification = (action or {}).get("classification") or {}
        if not action or action.get("phase") != "parent_enabled" or classification.get("lane") != "mechanical":
            return
        if graph_turn_owner_is_live(feature_id):
            raise GitError("scoped repair prerequisite: repair_writer_active")
        doc, owner = _current_feature(feature_id, root)
        if not scoped_repair_publication_authorized(doc.meta, action, root=root):
            raise GitError("scoped repair prerequisite: current_repair_authority")
        source, target = action["source_ref"], action["target_ref"]
        material = classification["material"]
        if (_worktree_cleanliness(owner) is not None
            or _run(["branch", "--show-current"], owner).stdout.strip() != source
            or _run(["rev-parse", "--quiet", "--verify", "MERGE_HEAD"], owner, check=False).returncode == 0):
            raise GitError("scoped repair prerequisite: clean_registered_checkout")
        if _owner_reconciliation_delivery(action, root=root) is not None:
            return
        if (head_sha(owner) != material["source_head"] or material["target_head"] != action["target_head"]
            or tuple(_remote_head(owner, "origin", ref) for ref in (source, target))
            != (action["source_head"], action["target_head"])):
            raise GitError("scoped repair prerequisite: review_heads_changed")
        result = _run(["-c", "commit.gpgsign=false", "merge", "--no-ff", "--no-edit",
                       material["target_head"]], owner, check=False)
        if result.returncode != 0 or _owner_reconciliation_delivery(action, root=root) is None:
            raise GitError("scoped repair prerequisite: exact_mechanical_merge")


def start_bounded_review_resolution(
    action: Mapping[str, Any], authorized_paths: list[str], *, root: Path,
) -> str:
    """Prepare the admitted Feature merge for the retained owner's resolution."""
    from cascade.board.gitutil import _run
    from cascade.review_rebase import (
        ReviewRebaseTurn, WorktreeSnapshot, _normalized_authorized_paths,
        _remote_head, inspect_owned_merge,
    )
    from cascade.workspace.branch_synchronization import _worktree_cleanliness

    classification = action.get("classification") or {}
    if (classification.get("lane") != "bounded_semantic"
        or classification.get("reason") != "authorized_conflict_paths"
        or action.get("phase") not in {"parent_enabled", "review_pending"}):
        return "bounded_owner_scope_required"
    permitted = _normalized_authorized_paths(authorized_paths)
    if not permitted or not permitted <= set(classification["authorized_paths"]):
        return "conflict_path_not_authorized"
    doc, owner = _current_feature(action["feature_id"], root)
    if not scoped_repair_publication_authorized(doc.meta, action, root=root):
        return "owner_authority_changed"
    source, target = action["source_ref"], action["target_ref"]
    base, target_sha = action["source_head_after_introduction"], action["target_head"]
    if (_worktree_cleanliness(owner) is not None
        or _run(["rev-parse", "--quiet", "--verify", "MERGE_HEAD"], owner, check=False).returncode == 0):
        return "preserve_unresolved_or_dirty_work"
    if (_run(["branch", "--show-current"], owner).stdout.strip() != source
        or tuple(_remote_head(owner, "origin", ref) for ref in (source, target))
        != (action["source_head"], target_sha)):
        return "remote_heads_changed"
    if _owner_reconciliation_delivery(action, root=root) is not None:
        return "local_resolution_ready"
    if head_sha(owner) != base:
        return "source_head_changed"
    turn = ReviewRebaseTurn(
        action["action_id"], "", owner, "origin", source, target, base, target_sha,
        WorktreeSnapshot(base, source, (), (base, target_sha)), (base, target_sha),
    )
    preview = inspect_owned_merge(turn, fetch_remote=False)
    if preview is None or len(preview["merge_bases"]) != 1:
        return "merge_preview_unavailable"
    if not set(preview["conflict_paths"]) <= permitted:
        return "conflict_path_not_authorized"
    if (head_sha(owner) != base or _worktree_cleanliness(owner) is not None
        or tuple(_remote_head(owner, "origin", ref) for ref in (source, target))
        != (action["source_head"], target_sha)):
        return "source_or_target_changed"
    merge = _run(["-c", "commit.gpgsign=false", "merge", "--no-ff", "--no-edit", target_sha], owner, check=False)
    if merge.returncode == 0:
        return "local_resolution_ready"
    if _run(["rev-parse", "--quiet", "--verify", "MERGE_HEAD"], owner, check=False).stdout.strip() == target_sha:
        return "semantic_conflict_requires_decision"
    return "merge_failed"


def resume_exhausted_repair(feature_id: str, action_id: str, task_id: str, *,
                            human: AuthenticatedHuman, root: Path) -> str:
    """Grant one finite continuation to a refused SWE launch on the same incident."""
    from cascade.agent.errors import ProviderBudgetRefusedError
    from cascade.board.store import read_doc
    from cascade.task.execution import BUDGET_EXHAUSTION_REASONS, execution_view, mark_stall_recovery_queued
    from cascade.task.incident_budget import extend_incident_budget, read_incident_budget
    from cascade.task.swe_turn import _mandatory_child_turn
    from cascade.workspace.kickoff import deferred_kickoffs, kickoff_graph_queue_event

    with task_lifecycle_lock(root=root):
        action = current_feature_repair_record(feature_id, root=root)
        if (not action or action["action_id"] != action_id
                or action.get("reserved_task_id") != task_id or not action.get("incident_budget_id")
                or action.get("phase") != "delivery_pending" or not action.get("child_persisted")):
            raise FeatureRepairError("The reserved repair has changed. Refresh the review.")
        budget_id = action["incident_budget_id"]
        budget = read_incident_budget(budget_id, root=root) or {}
        evidence = {"action_id": action_id, "task_id": task_id, "generation": action["generation"]}
        extensions = budget.get("extensions") or []
        if extensions and extensions[-1].get("evidence") != evidence:
            raise FeatureRepairError("The incident already has an extension.")
        events, _ = read_events(task_id, 0, root=root)
        if extensions and any(event.payload.get("extension_id") == extensions[-1]["receipt_id"] for event in events):
            return "already_requested"
        task = read_doc(task_id, root=root).meta
        row = execution_view(task_id, root=root) or {}
        if (task.status != "active" or task.parent != feature_id or row.get("phase") != "repair_blocked"
                or (row.get("repair_blocker") or {}).get("reason") not in BUDGET_EXHAUSTION_REASONS
                or (not extensions and budget.get("status") != "exhausted")):
            raise FeatureRepairError("Only an exhausted repair waiting for SWE launch can resume.")
        try:
            turn = _mandatory_child_turn(task_id, root=root)
        except ProviderBudgetRefusedError as exc:
            raise FeatureRepairError("Recheck the current mandatory failure before resuming.") from exc
        if not turn or turn.incident_id != budget_id or turn.operation_id in budget["operations"]:
            raise FeatureRepairError("The original repair turn is unavailable or already ran.")
        now = datetime.now(timezone.utc)
        if not extensions:
            age = (now - datetime.fromisoformat(budget["original_admitted_at"])).total_seconds()
            # The original wall clock continues during operator wait.
            additions = {"paid_turns": 3, "model_seconds": 2700}
            extra = int(age) + 5400 - budget["policy"]["limits"]["elapsed_seconds"]
            if extra > 0:
                additions["elapsed_seconds"] = extra
            budget = extend_incident_budget(
                budget_id, human, "Resume the reserved mandatory check repair after a refused launch",
                evidence, additions, root=root, now=now,
            )
        if budget["status"] != "active":
            raise FeatureRepairError("The incident still needs operator attention.")
        append_event(task_id, Event(type="TaskResumeRequested", dest=task_id, ts=now, payload={
            "task_id": task_id, "feature_id": feature_id,
            "extension_id": budget["extensions"][-1]["receipt_id"],
            "instruction": "Resume the existing CI repair. Reuse the previous work and address the Feature feedback.",
        }), root=root)
        mark_stall_recovery_queued(task_id, root=root, now=now)
    with deferred_kickoffs():
        kickoff_graph_queue_event(task_id, root=root, by="human")
    return "queued"


def refresh_reserved_repair_target(action, record, request, *, root: Path):
    """Keep a handed-off repair on its original failed job as the target advances."""
    from cascade.review import _git_ancestor, registered_review_checkouts, review_record_for_feature
    from cascade.review_health import review_check_obligations

    prior = (action.get("request_evidence") or {}).get("check_request")
    target = record.get("target_head")
    if (not prior or not action.get("reserved_task_id")
            or action.get("phase") not in {"delivery_pending", "review_pending"}
            or action.get("publication_receipt") or action.get("owner_delivery_receipt")
            or request["review"] != {**prior["review"], "target_head": target}
            or request["mandatory_runs"] != prior["mandatory_runs"]
            or request["policy"] != prior["policy"]
            or not _git_ancestor(root, action.get("target_head"), target)):
        return action
    feature_id = action["feature_id"]
    prior_policy = action["classification"]["acceptance_obligations"]["required_check_policy"]
    if review_check_obligations(record["required_check_policy"]) != review_check_obligations(prior_policy):
        return action
    with task_lifecycle_lock(root=root):
        ledger = _read_payload(root)
        if ((ledger.get("actions") or {}).get(action["action_id"]) != action
                or review_record_for_feature(feature_id, root=root) != record):
            return action
        source, checkout = registered_review_checkouts(feature_id, action["target_ref"], root=root)
        if head_sha(checkout) != target:
            return action
        refreshed = _copy(action)
        refreshed.setdefault("original_check_request", prior)
        refreshed.update(target_head=target, local_target_head=target)
        refreshed["request_evidence"]["check_request"] = request
        try:
            refreshed["classification"] = classify_open_review_repair(refreshed, owner_root=source, record=record)
        except _FeatureRepairRefusal:
            return action
        if refreshed["classification"]["lane"] != "substantial_task":
            return action
        ledger["actions"][action["action_id"]] = refreshed
        _write_payload(root, ledger)
        return refreshed


def scoped_repair_publication_authorized(parent: WorkMeta, action: Mapping[str, Any], *, root: Path) -> bool:
    """Recheck the original scope and material acceptance inputs for publication."""
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.review import registered_review_checkouts, review_record_for_feature
    from cascade.review_health import _json_identity

    try:
        record = review_record_for_feature(parent.id, root=root) or {}
        classification = action["classification"]
        obligations = classification["acceptance_obligations"]
        if (parent.cancelled_at is not None or parent.parent != action["epic_id"]
            or parent.approved_at is None or parent.approved_at.isoformat() != action["approved_at"]
            or record.get("closed") or record.get("forge_acceptance") or record.get("stacked_acceptance")
            or str(record.get("state") or record.get("forge_state") or "open").lower() not in {"open", "awaiting_review"}
            or any(record.get(key) != action.get(binding) for key, binding in (
                ("url", "review_url"), ("forge", "review_forge"),
                ("source_branch", "source_ref"), ("target_branch", "target_ref"),
                ("source_head", "source_head"), ("target_head", "target_head"),
            ))
            or _json_identity(record.get("required_check_policy")) != obligations.get("required_check_policy")):
            return False
        if not open_review_scope_authorized(parent, action, root=root, publishing=True):
            if classification["lane"] != "mechanical" or parent.status not in {"active", "completed"}:
                return False
            if approval_evidence(parent, root=root)[0] != "current":
                return False
        if record.get("current_generation") == action["generation"]:
            if record.get("action_id") != action["action_id"]:
                return False
        elif (record.get("current_generation") or 0) != action["review_generation"]:
            return False
        _, target = registered_review_checkouts(parent.id, action["target_ref"], root=root)
        return head_sha(target) == action.get("local_target_head", action["target_head"])
    except (BoardError, OSError, KeyError, ValueError, subprocess.SubprocessError):
        return False


def _owner_reconciliation_delivery(action: Mapping[str, Any], *, root: Path) -> dict[str, Any] | None:
    """Recognize a committed, path-bounded owner resolution of the admitted pair."""
    from cascade.board.gitutil import _run
    from cascade.watchdog.incidents import recovery_stage_receipt
    from cascade.review import review_record_for_feature
    from cascade.review_health import _json_identity
    from cascade.workspace.branch_synchronization import _worktree_cleanliness
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    classification = action.get("classification") or {}
    mechanical = classification.get("lane") == "mechanical"
    if (not mechanical and (classification.get("lane") != "bounded_semantic"
            or classification.get("reason") != "authorized_conflict_paths")) or (
            classification.get("acceptance_obligations", {}).get("independent_task_acceptance")):
        return None
    feature_id = action["feature_id"]
    if graph_turn_owner_is_live(feature_id):
        return None
    doc, owner = _current_feature(feature_id, root)
    record = review_record_for_feature(feature_id, root=root) or {}
    if (record.get("closed") or record.get("url") != action.get("review_url")
            or record.get("target_head") != action.get("target_head")
            or _json_identity(record.get("required_check_policy")) !=
            classification["acceptance_obligations"].get("required_check_policy")):
        return None
    source = head_sha(owner)
    merge_material = classification.get("material") or {}
    base = merge_material.get("source_head") if mechanical else action.get("source_head_after_introduction")
    target = action.get("target_head")
    if (not source or not base or not target
            or action.get("local_target_head", target) != target
            or doc.meta.approved_at is None
            or doc.meta.approved_at.isoformat() != action.get("approved_at")
            or _worktree_cleanliness(owner) is not None):
        return None
    existing = action.get("owner_delivery_receipt")
    material = {"source_head": source, "target_head": target,
                "introduction_commit": action.get("introduction_commit"),
                "request_digest": action.get("request_digest"),
                "classification": classification}
    if action.get("related_repairs"):
        material["related_repairs"] = action["related_repairs"]
    if isinstance(existing, Mapping) and existing.get("material") == material:
        return dict(existing)
    if existing is not None:
        return None
    parents = _run(["show", "-s", "--format=%P", source], owner, check=False)
    if (not mechanical or source != base) and (
        parents.returncode != 0 or parents.stdout.split() != [base, target]
    ):
        return None
    if mechanical:
        tree = _run(["rev-parse", "HEAD^{tree}"], owner, check=False)
        if tree.returncode != 0 or tree.stdout.strip() != merge_material.get("merged_tree"):
            return None
    # Reuse the isolated merge preview to compare the resolved index to
    # the exact automatic merge outside the admitted conflicting paths.
    from cascade.review_rebase import ReviewRebaseTurn, WorktreeSnapshot, inspect_owned_merge

    turn = ReviewRebaseTurn(
        action["action_id"], "", owner, "origin", action["source_ref"],
        action["target_ref"], base, target,
        WorktreeSnapshot(source, action["source_ref"], (), (base, target)), (base, target),
    )
    from cascade.feature.review_recovery import owner_repair_paths

    related = owner_repair_paths(action) - set(classification["authorized_paths"])
    preview = inspect_owned_merge(turn, resolved_head=source, fetch_remote=False,
                                  related_paths=frozenset(related))
    if preview is None or not set(preview["conflict_paths"]) <= set(
        classification.get("authorized_paths") or []
    ):
        return None
    reference = _digest(json.dumps(material, sort_keys=True))
    stage = recovery_stage_receipt(
        "validating", actor=f"feature_team:{feature_id}",
        capability="mechanical_reconciliation" if mechanical else "bounded_semantic_reconciliation",
        permitted_inputs=("source_head", "target_head", "introduction_commit",
                          "request_digest", "classification"),
        authority_revision=str(action["generation"]),
        obligation=str(action["action_id"]),
        result="owner_resolution_committed",
        verification_reference=reference,
    )
    return {"material": material, "stage_receipt": stage}


def late_original_delivery_base(
    task_id: str, repair: Mapping[str, Any], queued: Mapping[str, Any],
    evidence: Mapping[str, str], *, root: Path,
) -> str | None:
    """Prove the admitted parent-mismatch route for a queue predating admission."""
    from cascade.board.gitutil import _run
    from cascade.watchdog.incidents import authoritative_generation
    from cascade.workspace.errors import MutationOwnerError

    repo = lifecycle_root(root)
    feature_id = repair["feature_id"]
    request_id = f"{task_id}:queued_merge"
    candidates = feature_repair_actions(feature_id, root=repo)
    if (repair.get("schema_version") != 1 or repair.get("repair_route") is not None
            or type(repair.get("generation")) is not int or repair["generation"] < 1
            or repair.get("task_id") != task_id or repair.get("reserved_task_id")
            or repair.get("reserved_verifier_task_id")
            or repair.get("request_id") != request_id
            or repair.get("action_id") != _stable_action_id(feature_id, request_id)
            or repair.get("claim_owner") != f"feature_team:{feature_id}"
            or not repair.get("authority_event_id") or not repair.get("introduction_commit")
            or repair.get("phase") not in {"parent_enabled", "review_pending", "delivery_pending"}
            or (repair.get("phase") == "review_pending" and not repair.get("delivery_receipt"))
            or (repair.get("phase") == "parent_enabled"
                and repair.get("next_action") != "resume_original_task_delivery")
            or queued.get("action_id") != request_id
            or (queued.get("metadata") or {}).get("task_id") != task_id):
        return None
    if ([row for row in candidates if row.get("generation") == repair["generation"]] != [repair]
            or any(type(row.get("generation")) is not int or row["generation"] > repair["generation"] for row in candidates)
            or current_feature_repair_record(feature_id, root=repo) != repair):
        return None

    mismatch = (queued.get("metadata") or {}).get("parent_lifecycle_mismatch")
    if not isinstance(mismatch, Mapping) or not any(
        attempt.get("classification") == "parent_lifecycle_mismatch"
        and (attempt.get("completion_metadata") or {}).get("parent_lifecycle_mismatch") == mismatch
        for attempt in queued.get("attempts", [])
    ):
        return None
    material = mismatch.get("evidence")
    if not isinstance(material, Mapping):
        return None
    tested = material.get("tested_heads")
    gates = material.get("gates")
    admitted_owner = material.get("owner")
    if not all(isinstance(row, Mapping) for row in (tested, gates, admitted_owner)):
        return None
    parent = material.get("parent")
    if (mismatch.get("failure_class") != "parent_lifecycle_mismatch"
            or mismatch.get("selected_operation") != "feature_repair"
            or mismatch.get("accountable_owner") != repair["claim_owner"]
            or mismatch.get("authoritative_generation") != repair.get("scope_reference")
            or authoritative_generation(work_id=task_id, tier="task", evidence=material,
                                        capability="feature_repair") != repair.get("scope_reference")
            or material.get("delivery_action") != {"action_id": request_id, "action_kind": "queued_task_merge"}
            or parent != {"feature_id": feature_id, "feature_status": "completed", "epic_id": repair["epic_id"]}
            or tested.get("validation") != evidence
            or tested.get("current_source") != evidence["deliverable_sha"]
            or gates.get("approved_at") != repair.get("approved_at")
            or repair.get("final_validation", evidence) != evidence):
        return None

    try:
        doc, owner = _current_feature(feature_id, repo)
        if (doc.meta.approved_at is None
                or doc.meta.approved_at.isoformat() != repair.get("approved_at")
                or doc.meta.parent != repair.get("epic_id")):
            return None
        events, _ = read_events(feature_id, 0, root=repo)
        authorities = [event for event in events if event.type == "FeatureRepairAuthorized"
                       and event.payload.get("action_id") == repair["action_id"]]
        if len(authorities) != 1 or not _repair_authority_event_matches(repair, authorities[0]):
            return None
        if repair.get("delivery_receipt") is None:
            if admitted_owner.get("mutation_root") != str(owner.resolve()):
                return None
            if not repair_event_authorizes(
                doc.meta, authorities[0], root=repo, completed_legacy_delivery=True
            ):
                return None
        # The recorded introduction remains available in its Git object store
        # even after the publication tail is normalized.
        if (_digest(read_blob(repo, repair["introduction_commit"], repair["intended_active_path"]))
                != repair.get("introduction_blob")
                or repair.get("introduction_blob") != repair.get("intended_document_digest")):
            return None
        # In a split project, the introduction is committed in tracking.
        # The product merge still uses the original product target observation.
        target = tested.get("current_target")
        if repo == root:
            if target != repair.get("source_head"):
                return None
            target = repair.get("source_head_after_introduction")
        if not isinstance(target, str):
            return None
        base = evidence["feature_base_sha"]
        if any(_run(["merge-base", "--is-ancestor", base, revision], root, check=False).returncode != 0
               for revision in (target, evidence["deliverable_sha"])):
            return None
        changes = _run(["diff", "--name-only", base, target], root, check=False)
        if changes.returncode != 0 or set(changes.stdout.splitlines()) - {
            repair.get("prior_document_path"), repair.get("intended_active_path")
        }:
            return None
        return target
    except (BoardError, FeatureRepairError, MutationOwnerError, OSError, KeyError, ValueError):
        return None


def repair_verifier_candidate(
    action: Mapping[str, Any], *, root: Path,
    verifier_delivery: Mapping[str, Any] | None = None,
) -> bool:
    """Authenticate the implementation delivery, tested base and current product."""
    from cascade.board.context import get_project_context
    from cascade.board.gitutil import _run
    from cascade.feature.publication import _LIFECYCLE_PREFIXES
    from cascade.review import registered_review_checkouts, review_record_for_feature
    from cascade.review_health import _json_identity
    from cascade.task_rollup import completed_repair_delivery
    from cascade.workspace.branch_synchronization import _worktree_cleanliness

    try:
        project = get_project_context()
        product = project.target.root if project else root
        record = review_record_for_feature(action["feature_id"], root=root)
        obligations = (action.get("classification") or {}).get("acceptance_obligations") or {}
        if (record is None or record.get("closed")
                or record.get("target_head") != action.get("target_head")
                or _json_identity(record.get("required_check_policy")) != obligations.get("required_check_policy")):
            return False
        primary = action.get("reserved_task_id")
        if not isinstance(primary, str):
            return False
        receipt = completed_repair_delivery(primary, action, root=product)
        if receipt is None or (action.get("delivery_receipt") is not None
                               and action["delivery_receipt"] != receipt):
            return False
        checkout, target = registered_review_checkouts(action["feature_id"], action["target_ref"], root=product)
        if (head_sha(target) != action.get("local_target_head", action.get("target_head"))
                or _worktree_cleanliness(checkout) is not None):
            return False
        candidate = head_sha(checkout)
        if not candidate:
            return False
        merge = receipt["merge_sha"]
        pairs = [(merge, candidate)] if verifier_delivery is None else [
            (merge, verifier_delivery["final_validation"]["feature_base_sha"]),
            (verifier_delivery["merge_sha"], candidate),
        ]
        for delivered, current in pairs:
            if _run(["merge-base", "--is-ancestor", delivered, current], product, check=False).returncode != 0:
                return False
            changes = _run(["diff", "--name-only", delivered, current], product, check=False)
            if changes.returncode != 0 or any(
                not path.startswith(_LIFECYCLE_PREFIXES) for path in changes.stdout.splitlines()
            ):
                return False
        return True
    except (ActionRecoveryUnavailable, BoardError, OSError, KeyError, ValueError, subprocess.SubprocessError):
        return False


def reconcile_feature_repair_delivery(feature_id: str, *, root: Path) -> dict[str, Any] | None:
    """Resume the same action from completed child delivery, independent of queue state."""
    from cascade.task_rollup import completed_repair_delivery
    from cascade.board.context import get_project_context

    repo = lifecycle_root(root)
    project = get_project_context()
    delivery_root = project.target.root if project and repo == project.tracking.root.resolve() else root
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = _select_current_repairs(actions, {feature_id}).get(feature_id)
        if action is None or action.get("phase") in {"prepared", "authority_recorded"}:
            return action
        if action.get("phase") in {"integration_pending", "retirement_pending"} and action.get("publication_receipt"):
            return action
        task_id = action.get("reserved_task_id") or action.get("task_id")
        if not task_id:
            try:
                owner_receipt = _owner_reconciliation_delivery(action, root=repo)
            except (BoardError, FeatureRepairError, OSError, subprocess.SubprocessError):
                owner_receipt = None
            if owner_receipt is None:
                if action.get("owner_stage") == "checking_merge":
                    from cascade.workspace.kickoff import graph_turn_owner_is_live
                    if not graph_turn_owner_is_live(feature_id):
                        action["repair_blocker"] = {
                            "reason": "owner_merge_unverified", "label": "PR repair needs review",
                            "detail": "The committed merge could not be verified against the approved parents and declared files.",
                        }
                        record_owner_stage(action, "blocked")
                        payload["actions"][action["action_id"]] = action
                        _write_payload(repo, payload)
                if action.get("owner_delivery_receipt"):
                    return {**action, "delivery_prerequisite": "exact_bounded_owner_delivery"}
                return action
            if action.get("owner_delivery_receipt") != owner_receipt:
                from cascade.watchdog.incidents import append_stage_receipts

                action.update(owner_delivery_receipt=owner_receipt, phase="review_pending",
                              stage_receipts=append_stage_receipts(
                                  action.get("stage_receipts") or [], owner_receipt["stage_receipt"]
                              ),
                              next_action="publish_repair_review", blocker=None,
                              updated_at=datetime.now(timezone.utc).isoformat())
                if action.get("owner_stage"):
                    record_owner_stage(action, "publishing")
                actions[action["action_id"]] = action
                payload["actions"] = actions
                _write_payload(repo, payload)
            return action
        receipt = completed_repair_delivery(task_id, action, root=delivery_root)
        if receipt is None:
            return {**action, "delivery_prerequisite": "exact_completed_task_delivery"}
        updates = {"delivery_receipt": receipt, "final_validation": receipt["final_validation"]}
        verifier_id = action.get("reserved_verifier_task_id")
        independent = (action.get("request_evidence") or {}).get("repair_scope", {})
        verifier_required = isinstance(independent, Mapping) and independent.get("independent_task_acceptance") is True
        if verifier_id:
            verifier = completed_repair_delivery(verifier_id, action, root=delivery_root)
            if verifier is not None and repair_verifier_candidate(action, root=repo, verifier_delivery=verifier):
                updates.update(verifier_delivery_receipt=verifier,
                               verifier_final_validation=verifier["final_validation"])
        verifier_pending = (verifier_id or verifier_required) and not updates.get("verifier_delivery_receipt")
        if verifier_pending and not verifier_id:
            updates.update(next_action="mint_reserved_verifier", phase="delivery_pending")
        elif verifier_pending and action.get("phase") == "review_pending":
            # Retain the immutable receipt for replay. Changed product bytes
            # must also withdraw readiness from restart and read-only consumers.
            updates.update(phase="delivery_pending", next_action="exact_completed_verifier_delivery")
        if not verifier_pending:
            if action.get("phase") in {"parent_enabled", "delivery_pending"}:
                updates.update(phase="review_pending", next_action="publish_repair_review", blocker=None)
        if any(action.get(key) != value for key, value in updates.items()):
            action.update(updates, updated_at=datetime.now(timezone.utc).isoformat())
            actions[action["action_id"]] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
        if verifier_pending:
            return {**action, "delivery_prerequisite": "exact_completed_verifier_delivery"}
        return action


def mark_feature_repair_publication(
    feature_id: str, record: Mapping[str, Any], snapshot: Mapping[str, Any], *, root: Path
) -> None:
    """Join a persisted candidate receipt to the original repair, awaiting acceptance."""
    from cascade.review import matching_exact_result_receipt
    from cascade.task.action_recovery import load_action, resume_action
    from cascade.watchdog.incidents import append_stage_receipts, recovery_stage_receipt

    repo = lifecycle_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        action = current_feature_repair_record(feature_id, root=repo)
        if (action is None or action.get("action_id") != record.get("action_id")
                or action.get("generation") != record.get("current_generation")):
            return
        proof = matching_exact_result_receipt(record, snapshot, root=repo)
        if not proof or proof["identity"]["review"]["action_id"] != action["action_id"]:
            return
        if action.get("publication_receipt") != proof:
            stage = recovery_stage_receipt(
                "verifying", actor=f"feature_team:{feature_id}", capability="publish_repair_review",
                permitted_inputs=("exact_candidate_proof", "review_generation"),
                authority_revision=str(action["generation"]), obligation=action["action_id"],
                result="candidate_published", verification_reference=str(proof["fingerprint"]),
            )
            action.update(publication_receipt=proof, phase="integration_pending",
                          stage_receipts=append_stage_receipts(action.get("stage_receipts") or [], stage),
                          next_action="independent_review_repair_postcheck_pending",
                          updated_at=datetime.now(timezone.utc).isoformat())
            if action.get("owner_stage"):
                record_owner_stage(action, "published")
            actions[action["action_id"]] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
    incident_id = str(proof["incident_id"])
    anchor = load_action(incident_id, root=repo)
    if (anchor and anchor.get("action_kind") == "review_repair_validation"
            and anchor.get("recovery_state") != "completed"):
        resume_action(incident_id, root=repo, execute=lambda _context: {
            "metadata": {"published_head": record["source_head"],
                         "repair_generation": record["current_generation"],
                         "operation_id": proof["operation_id"]}
        })



def _open_review_request(
    *,
    reason: str | None,
    evidence: Mapping[str, Any] | None,
    requesting_parent_id: str | None,
    authenticated_human: AuthenticatedHuman | None,
    approval_reference: str | None,
    scope_reference: str | None,
    review_url: str | None,
    review_forge: str | None,
    source_ref: str | None,
    target_ref: str | None,
    observed_source_head: str | None,
    observed_target_head: str | None,
    observed_review_generation: int | None,
    claim_id: str | None,
    incident_budget_id: str | None,
) -> dict[str, Any] | None:
    if authenticated_human is not None and not isinstance(
        authenticated_human, AuthenticatedHuman
    ):
        raise FeatureRepairError(
            "authenticated_human must come from an authenticated boundary"
        )
    values: dict[str, Any] = {
        "reason": reason,
        "evidence": dict(evidence) if isinstance(evidence, Mapping) else evidence,
        "requesting_parent_id": requesting_parent_id,
        "authenticated_human": authenticated_human.subject
        if isinstance(authenticated_human, AuthenticatedHuman)
        else authenticated_human,
        "approval_reference": approval_reference,
        "scope_reference": scope_reference,
        "review_url": review_url,
        "review_forge": review_forge,
        "source_ref": source_ref,
        "target_ref": target_ref,
        "observed_source_head": observed_source_head,
        "observed_target_head": observed_target_head,
        "observed_review_generation": observed_review_generation,
        "claim_id": claim_id,
        "incident_budget_id": incident_budget_id,
    }
    open_only_fields = (
        reason,
        evidence,
        requesting_parent_id,
        authenticated_human,
        review_url,
        review_forge,
        source_ref,
        target_ref,
        observed_source_head,
        observed_target_head,
        observed_review_generation,
        claim_id,
        incident_budget_id,
    )
    if not any(value is not None for value in open_only_fields):
        return None
    if evidence is None or not isinstance(evidence, Mapping):
        raise FeatureRepairError("open review repair evidence must be a mapping")
    try:
        normalized = json.loads(json.dumps(values, sort_keys=True))
    except (TypeError, ValueError) as exc:
        raise FeatureRepairError("open review repair evidence must be JSON-safe") from exc
    missing = [
        field
        for field in _OPEN_REVIEW_REQUIRED_FIELDS
        if normalized.get(field) in {None, ""}
    ]
    if missing:
        raise FeatureRepairError(
            f"open review repair request is missing {', '.join(missing)}"
        )
    for field in (
        "reason",
        "approval_reference",
        "scope_reference",
        "review_url",
        "review_forge",
        "source_ref",
        "target_ref",
        "observed_source_head",
        "observed_target_head",
    ):
        value = normalized[field]
        if not isinstance(value, str) or not value.strip():
            raise FeatureRepairError(f"open review repair {field} must be nonempty")
    if bool(requesting_parent_id) == bool(authenticated_human):
        raise FeatureRepairError(
            "open review repair requires exactly one parent or authenticated human authority"
        )
    if isinstance(observed_review_generation, bool) or not isinstance(
        observed_review_generation, int
    ) or observed_review_generation < 0:
        raise FeatureRepairError("observed review generation must be nonnegative")
    normalized["authority"] = (
        {"kind": "parent", "id": requesting_parent_id}
        if requesting_parent_id
        else {"kind": "authenticated_human", "id": authenticated_human.subject}
    )
    normalized.pop("requesting_parent_id", None)
    normalized.pop("authenticated_human", None)
    return normalized


def _request_digest(request: Mapping[str, Any]) -> str:
    return _digest(
        json.dumps(dict(request), sort_keys=True, separators=(",", ":"))
    )


def _admit_or_resume(
    feature_id: str,
    request_id: str,
    *,
    root: Path,
    task_id: str | None,
    approval_reference: str | None,
    scope_reference: str | None,
    expected_generation: int | None,
    claim_owner: str | None,
    resume: bool,
    open_request: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if not feature_id.startswith("feat_") or not request_id.strip():
        raise FeatureRepairError(
            "feature_id and request_id must be stable nonempty identities"
        )
    action_id = _stable_action_id(feature_id, request_id)
    content_digest = _request_digest(open_request) if open_request is not None else None
    repo = lifecycle_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        actions = _actions(payload)
        existing = actions.get(action_id)
        if existing is not None:
            if existing.get("phase") == "waiting" and any(
                row.get("kind") == "feature_repair"
                and row.get("feature_id") == feature_id
                and int(row.get("generation") or 0) > int(existing.get("generation") or 0)
                for row in actions.values()
            ):
                return _typed_refusal(
                    action_id, _FeatureRepairRefusal("repair_generation_superseded", "join_current_repair_generation", terminal=True),
                    action=existing, replayed=True,
                )
            if open_request is not None:
                stored_digest = existing.get("request_digest")
                if stored_digest != content_digest:
                    return _typed_refusal(
                        action_id,
                        _FeatureRepairRefusal(
                            "request_content_changed",
                            "submit_a_new_request_id",
                            terminal=True,
                        ),
                        action=existing,
                        replayed=True,
                    )
            elif existing.get("request_digest") is not None:
                raise FeatureRepairError(
                    "open review repair requires its original request content"
                )
            if (
                expected_generation is not None
                and existing.get("generation") != expected_generation
            ):
                raise FeatureRepairError("stale feature repair generation")
            for field, current in (
                ("task_id", task_id),
                ("approval_reference", approval_reference),
                ("scope_reference", scope_reference),
            ):
                if current is not None and existing.get(field) != current:
                    raise FeatureRepairError(f"feature repair {field} changed")
            if claim_owner is not None and existing.get("claim_owner") not in {
                None,
                claim_owner,
            }:
                raise FeatureRepairError(
                    "feature repair claim is owned by another caller"
                )
            action = existing
            if resume and action.get("phase") in (_ACTIVE_PHASES - {"prepared", "authority_recorded"}):
                reconciled = reconcile_feature_repair_delivery(feature_id, root=repo)
                if reconciled and reconciled.get("action_id") == action_id:
                    action = reconciled
                    if action.get("delivery_receipt") or action.get("owner_delivery_receipt"):
                        return _result(action, replayed=True)
            if open_request is not None and action.get("phase") in (
                _ACTIVE_PHASES - {"prepared", "authority_recorded"}
            ):
                return _result(action, replayed=True)
        else:
            if resume:
                raise FeatureRepairError("feature repair has not been admitted")
            if open_request is not None:
                queued, _ = read_events(feature_id, 0, root=repo)
                authorized_ids = {event.payload.get("action_id") for event in queued
                                  if event.type == "FeatureRepairAuthorized"}
                # A crash between preparation and authority may leave a
                # stale prepared observation. Recheck its own gates before
                # allowing the generation mechanism to replace it.
                for row in actions.values():
                    if (row.get("feature_id") != feature_id or row.get("kind") != "feature_repair"
                        or row.get("repair_route") != "open_review" or row.get("phase") != "prepared"
                        or row.get("action_id") in authorized_ids
                        or any(row.get(field) for field in (
                            "authority_event_id", "incident_budget_id", "claim_id", "claim_owner",
                            "reserved_task_id", "introduction_commit",
                        ))
                        or row.get("request_authority") != open_request["authority"]):
                        continue
                    doc, owner_root = _current_feature(feature_id, repo)
                    try:
                        _recheck_action(row, doc, owner_root=owner_root, task_id=None, root=repo)
                    except _FeatureRepairRefusal as refusal:
                        if refusal.code in {"stale_review_evidence", "stale_source_head",
                                             "stale_target_head", "stale_mandatory_check"}:
                            row.update(phase="waiting", blocker=refusal.code,
                                       next_action=refusal.next_prerequisite)
                current = [
                    row
                    for row in actions.values()
                    if row.get("kind") == "feature_repair"
                    and row.get("feature_id") == feature_id
                    and (row.get("phase") in _ACTIVE_PHASES or (
                        row.get("phase") == "waiting" and (
                            row.get("action_id") in authorized_ids
                            or row.get("authority_event_id") or row.get("incident_budget_id")
                            or row.get("claim_id") or row.get("claim_owner")
                            or row.get("reserved_task_id") or row.get("introduction_commit")
                        )
                    ))
                ]
                if current:
                    writer = max(
                        current, key=lambda row: int(row.get("generation") or 0)
                    )
                    return _typed_refusal(
                        str(writer.get("action_id") or action_id),
                        _FeatureRepairRefusal(
                            "repair_writer_active", "join_current_repair_generation"
                        ),
                        action=writer,
                        replayed=True,
                    )
            generation = 1 + max(
                (
                    int(row.get("generation") or 0)
                    for row in actions.values()
                    if row.get("kind") == "feature_repair"
                    and row.get("feature_id") == feature_id
                ),
                default=0,
            )
            if expected_generation not in {None, generation}:
                raise FeatureRepairError("stale feature repair generation")
            action = (
                _prepare_open_review_action(
                    feature_id,
                    request_id,
                    action_id=action_id,
                    generation=generation,
                    request=open_request,
                    claim_owner=claim_owner,
                    root=repo,
                )
                if open_request is not None
                else _prepare_action(
                    feature_id,
                    request_id,
                    action_id=action_id,
                    generation=generation,
                    task_id=task_id,
                    approval_reference=approval_reference,
                    scope_reference=scope_reference,
                    claim_owner=claim_owner,
                    root=repo,
                )
            )
            actions[action_id] = action
            payload["version"] = max(int(payload.get("version") or 1), 3)
            payload["actions"] = actions
            _write_payload(repo, payload)

        if existing is not None and action.get("phase") in {
            "prepared",
            "authority_recorded",
            "waiting",
        }:
            if action.get("phase") == "waiting":
                action.update(phase="prepared", blocker=None)
            attempts = list(action.get("attempts") or [])
            attempts.append(
                {
                    "attempt": len(attempts) + 1,
                    "resumed_at": datetime.now(timezone.utc).isoformat(),
                    "outcome": None,
                }
            )
            action["attempts"] = attempts
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)

        # Re-read every mutable gate while holding the lifecycle lock.  A
        # prepared receipt is not permission to ignore a later lease or owner.
        doc, owner_root = _current_feature(feature_id, repo)
        try:
            if open_request is not None and action.get("phase") in {"prepared", "authority_recorded"}:
                from cascade.workspace.kickoff import graph_turn_owner_is_live
                if graph_turn_owner_is_live(feature_id):
                    raise _FeatureRepairRefusal("repair_writer_active", "join_live_feature_owner")
            _recheck_action(
                action, doc, owner_root=owner_root, task_id=task_id, root=repo
            )
        except _FeatureRepairRefusal as refusal:
            action.update(
                phase="refused" if refusal.terminal else "waiting",
                blocker=refusal.code,
                next_action=refusal.next_prerequisite,
                updated_at=datetime.now(timezone.utc).isoformat(),
            )
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
            return _typed_refusal(
                action_id, refusal, action=action, replayed=existing is not None
            )
        except FeatureRepairError as exc:
            if open_request is None:
                raise
            code = str(exc).replace(" ", "_")
            refusal = _FeatureRepairRefusal(code, "refresh_repair_prerequisites")
            action.update(
                phase="waiting",
                blocker=refusal.code,
                next_action=refusal.next_prerequisite,
                updated_at=datetime.now(timezone.utc).isoformat(),
            )
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
            return _typed_refusal(
                action_id, refusal, action=action, replayed=existing is not None
            )
        if action.get("phase") not in {"prepared", "authority_recorded"}:
            return _result(action, replayed=True)
        classification = action.get("classification") or {}
        if classification.get("lane") == "mechanical":
            # The existing action is the exclusive reservation. Continuation
            # consumes the exact material without a Feature planning turn.
            action.update(phase="parent_enabled", blocker=None,
                          next_action="continue_mechanical_reconciliation",
                          updated_at=datetime.now(timezone.utc).isoformat())
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
            return _result(action, replayed=existing is not None)
        # Persist the classification before any queue authority, including
        # when an owner wakeup is interrupted.
        if classification:
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
        check_request = (action.get("request_evidence") or {}).get("check_request")
        if isinstance(check_request, Mapping) and not action.get("incident_budget_id"):
            from cascade.task.action_recovery import create_or_load_action
            from cascade.task.incident_budget import bind_incident_budget

            budget_id = f"{action_id}:publication-budget"
            anchor = create_or_load_action(
                budget_id, "review_repair_validation", root=repo, attempt_bound=3,
                owning_team={"kind": "feature_team", "work_id": feature_id},
                evidence={"repair_action_id": action_id, "repair_generation": action["generation"],
                          "check_request": check_request, "affected_work_id": feature_id},
            )
            budget = bind_incident_budget(budget_id, budget_id, anchor["incident"]["authoritative_generation"], {}, root=repo)
            if budget.get("status") != "active":
                return _typed_refusal(action_id, _FeatureRepairRefusal(
                    "incident_budget_unavailable", "reconcile_or_extend_original_incident_budget"), action=action)
            action.update(incident_budget_id=budget_id, claim_id=f"{budget_id}:validator")
            payload = _read_payload(repo)
            actions = _actions(payload)
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)
        event_id = str(
            action.get("authority_event_id") or f"{action_id}:g{action['generation']}"
        )
        if action.get("phase") == "prepared":
            event = Event(
                type="FeatureRepairAuthorized",
                ts=datetime.now(timezone.utc),
                payload={
                    "id": feature_id,
                    "feature_id": feature_id,
                    "epic_id": action["epic_id"],
                    "action_id": action_id,
                    "generation": action["generation"],
                    "event_id": event_id,
                    "owner_fingerprint": action["owner_fingerprint"],
                    "source_ref": action["source_ref"],
                    "target_ref": action["target_ref"],
                    "source_head": action.get("source_head"),
                    "target_head": action.get("target_head"),
                    "request_digest": action.get("request_digest"),
                    "review_url": action.get("review_url"),
                    "review_generation": action.get("review_generation"),
                    "claim_id": action.get("claim_id"),
                    "incident_budget_id": action.get("incident_budget_id"),
                    "intended_active_path": action["intended_active_path"],
                    "document_digest": action["intended_document_digest"],
                },
                dest=feature_id,
            )
            queued, _ = read_events(feature_id, 0, root=repo)
            if not any(
                row.type == "FeatureRepairAuthorized"
                and row.payload.get("event_id") == event_id
                for row in queued
            ):
                append_event(
                    feature_id,
                    event,
                    root=repo,
                )
            action.update(
                phase="authority_recorded",
                authority_event_id=event_id,
                authority_recorded_at=datetime.now(timezone.utc).isoformat(),
                next_action="introduce_exact_active_document",
            )
            actions[action_id] = action
            payload["actions"] = actions
            _write_payload(repo, payload)

        commit = _introduce_active(action, doc, owner_root=owner_root)
        active_path = owner_root / str(action["intended_active_path"])
        blob = _digest(active_path.read_bytes())
        if blob != action["intended_document_digest"]:
            raise FeatureRepairError(
                "committed repair document does not match prepared digest"
            )
        attempts = list(action.get("attempts") or [])
        if attempts:
            attempts[-1] = {
                **attempts[-1],
                "outcome": "succeeded",
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
        if open_request is not None:
            from cascade.review import registered_review_checkouts
            _, target_root = registered_review_checkouts(feature_id, action["target_ref"], root=repo)
        else:
            target_root = resolve_mutation_owner(str(action["epic_id"]), trunk=repo)
        action.update(
            phase="parent_enabled",
            introduction_commit=commit,
            introduction_blob=blob,
            source_head_after_introduction=head_sha(owner_root),
            target_head_after_introduction=head_sha(target_root),
            introduced_at=datetime.now(timezone.utc).isoformat(),
            next_action="resume_original_task_delivery"
            if task_id
            else "continue_bounded_semantic_reconciliation"
            if classification.get("lane") == "bounded_semantic"
            else "mint_reserved_task",
            blocker=None,
            attempts=attempts,
        )
        actions[action_id] = action
        payload["actions"] = actions
        _write_payload(repo, payload)
        return _result(action, replayed=existing is not None)


def _current_feature(feature_id: str, root: Path):
    board = merged_board(root)
    meta = board.by_id.get(feature_id)
    if meta is None or meta.tier != "feature":
        raise FeatureRepairError(f"unknown feature {feature_id}")
    owner_root = resolve_mutation_owner(feature_id, trunk=root)
    try:
        doc = parse_doc(
            next(
                path
                for path in (owner_root / "docs/features").glob("*/*.md")
                if path.stem == feature_id or path.stem.startswith(feature_id + "_")
            )
        )
    except (StopIteration, OSError):
        raise FeatureRepairError(
            "exact feature mutation owner is unavailable"
        ) from None
    return doc, owner_root


def _prepare_action(
    feature_id: str,
    request_id: str,
    *,
    action_id: str,
    generation: int,
    task_id: str | None,
    approval_reference: str | None,
    scope_reference: str | None,
    claim_owner: str | None,
    root: Path,
) -> dict[str, Any]:
    doc, owner_root = _current_feature(feature_id, root)
    _admission_gates(doc, task_id=task_id, root=root)
    prior_path = doc.meta.path.resolve().relative_to(owner_root.resolve()).as_posix()
    prior_digest = _digest(doc.meta.path.read_bytes())
    active_rel = f"docs/features/2_active/{doc.meta.path.name}"
    marker = f"{_MARKER_PREFIX} action_id={action_id} generation={generation} -->"
    if marker not in doc.body:
        doc.body = doc.body.rstrip() + "\n\n" + marker + "\n"
    doc.meta.status = "active"
    doc.meta.updated = date.today()
    doc.meta.path = owner_root / active_rel
    intended = render_doc(doc)
    epic_id = str(doc.meta.parent)
    target_root = resolve_mutation_owner(epic_id, trunk=root)
    owner_fingerprint = _digest(
        "\0".join(
            (
                str(root.resolve()),
                str(owner_root.resolve()),
                feature_id,
                epic_id,
                prior_path,
            )
        )
    )
    gate_fingerprint = _digest(
        "\0".join(
            (
                feature_id,
                epic_id,
                request_id,
                task_id or "",
                doc.meta.approved_at.isoformat() if doc.meta.approved_at else "",
                approval_reference or "",
                scope_reference or "",
                prior_digest,
            )
        )
    )
    now = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": 1,
        "kind": "feature_repair",
        "action_id": action_id,
        "request_id": request_id,
        "feature_id": feature_id,
        "task_id": task_id,
        "epic_id": epic_id,
        "generation": generation,
        "gate_fingerprint": gate_fingerprint,
        "owner_fingerprint": owner_fingerprint,
        "claim_owner": claim_owner,
        "approval_reference": approval_reference,
        "approved_at": doc.meta.approved_at.isoformat()
        if doc.meta.approved_at
        else None,
        "scope_reference": scope_reference,
        "prior_document_path": prior_path,
        "prior_document_digest": prior_digest,
        "intended_active_path": active_rel,
        "intended_document_digest": _digest(intended),
        "source_ref": integration_branch("feature", feature_id),
        "target_ref": integration_branch("epic", epic_id),
        "source_head": head_sha(owner_root),
        "target_head": head_sha(target_root),
        "phase": "prepared",
        "blocker": None,
        "next_action": "record_feature_repair_authority",
        "attempts": [{"attempt": 1, "admitted_at": now, "outcome": None}],
        "created_at": now,
        "updated_at": now,
    }


def _prepare_open_review_action(
    feature_id: str,
    request_id: str,
    *,
    action_id: str,
    generation: int,
    request: Mapping[str, Any],
    claim_owner: str | None,
    root: Path,
) -> dict[str, Any]:
    """Snapshot request and intended introduction before any queue authority."""

    doc, owner_root = _current_feature(feature_id, root)
    prior_path = doc.meta.path.resolve().relative_to(owner_root.resolve()).as_posix()
    prior_digest = _digest(doc.meta.path.read_bytes())
    active_rel = f"docs/features/2_active/{doc.meta.path.name}"
    marker = f"{_MARKER_PREFIX} action_id={action_id} generation={generation} -->"
    if marker not in doc.body:
        doc.body = doc.body.rstrip() + "\n\n" + marker + "\n"
    doc.meta.status = "active"
    doc.meta.updated = date.today()
    doc.meta.path = owner_root / active_rel
    intended = render_doc(doc)
    epic_id = str(doc.meta.parent or "")
    owner_fingerprint = _digest(
        "\0".join(
            (str(root.resolve()), str(owner_root.resolve()), feature_id, epic_id, prior_path)
        )
    )
    now = datetime.now(timezone.utc).isoformat()
    request_copy = _copy(request)
    health = request_copy["evidence"].get("review_health", {})
    observation = health.get("observation", {}) if isinstance(health, Mapping) else {}
    local_pins = {}
    if isinstance(observation, Mapping):
        for key in ("local_source_head", "local_target_head"):
            if isinstance(observation.get(key), str):
                local_pins[key] = observation[key]
    if not local_pins:
        from cascade.review import clean_review_pins
        try:
            local_pins = clean_review_pins(feature_id, {
                "target_branch": request_copy["target_ref"],
                "source_head": request_copy["observed_source_head"],
                "target_head": request_copy["observed_target_head"],
            }, root=root)
        except (GitError, OSError, ValueError, subprocess.SubprocessError):
            # The locked gate below persists the precise refusal.
            pass
    return {
        "schema_version": 2,
        "kind": "feature_repair",
        "repair_route": "open_review",
        "action_id": action_id,
        "request_id": request_id,
        "request_digest": _request_digest(request_copy),
        "reason": request_copy["reason"],
        "request_evidence": request_copy["evidence"],
        "request_authority": request_copy["authority"],
        "feature_id": feature_id,
        "accountable_feature_id": feature_id,
        "task_id": None,
        "epic_id": epic_id,
        "generation": generation,
        "review_generation": request_copy["observed_review_generation"],
        "review_url": request_copy["review_url"],
        "review_forge": request_copy["review_forge"],
        "source_ref": request_copy["source_ref"],
        "target_ref": request_copy["target_ref"],
        "source_head": request_copy["observed_source_head"],
        "target_head": request_copy["observed_target_head"],
        **local_pins,
        "owner_fingerprint": owner_fingerprint,
        "claim_owner": claim_owner,
        "claim_id": request_copy.get("claim_id"),
        "incident_budget_id": request_copy.get("incident_budget_id"),
        "approval_reference": request_copy["approval_reference"],
        "approved_at": doc.meta.approved_at.isoformat() if doc.meta.approved_at else None,
        "scope_reference": request_copy["scope_reference"],
        "prior_document_path": prior_path,
        "prior_document_digest": prior_digest,
        "intended_active_path": active_rel,
        "intended_document_digest": _digest(intended),
        "phase": "prepared",
        "blocker": None,
        "next_action": "record_feature_repair_authority",
        "attempts": [{"attempt": 1, "admitted_at": now, "outcome": None}],
        "created_at": now,
        "updated_at": now,
    }


def _review_request_comment_id(action: Mapping[str, Any]) -> str | None:
    """Return the one comment durably identified as this review fix request."""

    request_id = action.get("request_id")
    scope_reference = action.get("scope_reference")
    evidence = action.get("request_evidence")
    if (
        not isinstance(request_id, str)
        or not request_id.startswith("review-fix:")
        or not isinstance(scope_reference, str)
        or not scope_reference.startswith("review-comment:")
        or not isinstance(evidence, Mapping)
    ):
        return None
    request_comment_id = request_id.removeprefix("review-fix:")
    scope_comment_id = scope_reference.removeprefix("review-comment:")
    evidence_comment_id = evidence.get("comment_id")
    if (
        request_comment_id
        and request_comment_id == scope_comment_id == evidence_comment_id
    ):
        return request_comment_id
    return None


def classify_open_review_repair(
    action: Mapping[str, Any], *, owner_root: Path, record: Mapping[str, Any],
) -> dict[str, Any]:
    """Select a lane from exact Git material and the authenticated request scope."""
    from cascade.review_rebase import (
        ReviewRebaseTurn, WorktreeSnapshot, inspect_owned_merge, _normalized_authorized_paths,
    )
    from cascade.review_health import _json_identity

    source = action.get("local_source_head", action["source_head"])
    target = action.get("local_target_head", action["target_head"])
    turn = ReviewRebaseTurn(
        action["action_id"], "", owner_root, "origin", action["source_ref"],
        action["target_ref"], source, target,
        WorktreeSnapshot(source, action["source_ref"], (), (source, target)), (source, target),
    )
    try:
        material = inspect_owned_merge(turn, fetch_remote=False)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        material = None
    if material is None:
        raise _FeatureRepairRefusal("merge_preview_unavailable", "refresh_exact_merge_material")
    evidence = action.get("request_evidence") or {}
    scope = evidence.get("repair_scope", {})
    if not isinstance(scope, Mapping) or any(
        key in scope and not isinstance(scope[key], bool)
        for key in ("material_approval_required", "independent_task_acceptance")
    ):
        raise _FeatureRepairRefusal("repair_scope_invalid", "clarify_approved_repair_scope")
    paths = scope.get("authorized_paths")
    authorized = _normalized_authorized_paths(paths) if isinstance(paths, list) else None
    if paths is not None and authorized is None:
        raise _FeatureRepairRefusal("authorized_paths_invalid", "clarify_approved_repair_scope")
    health = evidence.get("review_health")
    observation = health.get("observation") if isinstance(health, Mapping) else None
    observation = observation if isinstance(observation, Mapping) else {}
    reconciliation = action.get("reason") in {"merge_conflict", "merge_reconciliation", "moving_target"}
    health_state = (record.get("review_health") or {}).get("state")
    check_required = bool(evidence.get("check_request") or observation.get("health_state") == "failed"
                          or health_state in {"failed", "actionable_human_feedback"})
    conflicts = set(material["conflict_paths"])
    # The monitor knows the PR is conflicting. Only the local Git preview
    # supplies paths. A supplied scope still takes precedence, including a
    # narrower scope that requires the owner to seek approval.
    if (paths is None and action.get("reason") == "merge_conflict"
            and observation.get("health_state") == "conflict_or_moving_target"
            and len(material["merge_bases"]) == 1 and conflicts):
        authorized = _normalized_authorized_paths(material["conflict_paths"])
    obligations = {
        "required_check_policy": _json_identity(record.get("required_check_policy")),
        "mandatory_check_request": evidence.get("check_request"),
        "independent_task_acceptance": bool(scope.get("independent_task_acceptance") or check_required or not reconciliation),
        "intended_target_ref": f"epic/{action['epic_id']}",
    }
    if scope.get("material_approval_required") or (authorized is not None and not conflicts <= authorized):
        lane, reason = "material_approval", "approved_scope_change_required"
    elif obligations["independent_task_acceptance"]:
        lane, reason = "substantial_task", "independent_acceptance_required"
    elif not conflicts and material["merged_tree"] and len(material["merge_bases"]) == 1:
        lane = "mechanical"
        reason = "equivalent_trees" if material["source_tree"] == material["target_tree"] else "clean_merge"
    elif authorized is not None and len(material["merge_bases"]) == 1:
        lane, reason = "bounded_semantic", "authorized_conflict_paths"
    else:
        lane, reason = "bounded_semantic", "conflict_scope_or_proof_requires_owner"
    return {
        "lane": lane, "reason": reason, "material": material,
        "authorized_paths": sorted(authorized) if authorized is not None else [],
        "approval_reference": action["approval_reference"], "scope_reference": action["scope_reference"],
        "acceptance_obligations": obligations,
    }


def _open_review_admission_gates(
    action: dict[str, Any], doc, *, owner_root: Path, root: Path
) -> None:
    from cascade.review import review_record_for_feature

    if doc.meta.status not in {"completed", "active"}:
        raise _FeatureRepairRefusal(
            "feature_not_repairable", "restore_open_feature_lifecycle", terminal=True
        )
    board = merged_board(root)
    parent = board.by_id.get(doc.meta.parent) if doc.meta.parent else None
    if parent is None or parent.tier != "epic" or parent.status != "active":
        raise _FeatureRepairRefusal("parent_not_active", "activate_accountable_epic")
    authority = action.get("request_authority")
    if not isinstance(authority, Mapping):
        raise _FeatureRepairRefusal(
            "request_authority_missing", "authenticate_repair_request", terminal=True
        )
    if authority.get("kind") == "parent" and authority.get("id") != doc.meta.parent:
        raise _FeatureRepairRefusal(
            "parent_authority_changed", "request_from_current_parent", terminal=True
        )
    if authority.get("kind") not in {"parent", "authenticated_human"}:
        raise _FeatureRepairRefusal(
            "request_authority_invalid", "authenticate_repair_request", terminal=True
        )

    record = review_record_for_feature(doc.meta.id, root=root)
    if record is None:
        raise _FeatureRepairRefusal("review_evidence_missing", "restore_review_registry")
    if record.get("closed") or record.get("forge_acceptance") or record.get(
        "stacked_acceptance"
    ):
        raise _FeatureRepairRefusal(
            "review_is_not_open", "use_accepted_review_followup", terminal=True
        )
    forge_state = str(record.get("state") or record.get("forge_state") or "open").lower()
    if forge_state not in {"open", "awaiting_review", ""}:
        raise _FeatureRepairRefusal(
            "review_is_not_open", "refresh_or_reopen_original_review"
        )
    expected = {
        "review_url": record.get("url") or record.get("review_url"),
        "review_forge": record.get("forge"),
        "source_ref": record.get("source_branch"),
        "target_ref": record.get("target_branch"),
        "source_head": record.get("source_head"),
        "target_head": record.get("target_head"),
        "review_generation": int(record.get("current_generation") or 0),
    }
    if any(action.get(key) != value for key, value in expected.items()):
        raise _FeatureRepairRefusal(
            "stale_review_evidence", "refresh_review_observation"
        )
    request = (action.get("request_evidence") or {}).get("check_request")
    if isinstance(request, Mapping) and action.get("phase") in {"prepared", "authority_recorded", "waiting"}:
        from cascade.review_health import _mandatory_request
        current = _mandatory_request(doc.meta, record)
        if not current or any(
            current.get(key) != request.get(key)
            for key in current if key != "observation"
        ):
            raise _FeatureRepairRefusal("stale_mandatory_check", "refresh_current_mandatory_check")
    if action.get("source_ref") != integration_branch("feature", doc.meta.id):
        raise _FeatureRepairRefusal(
            "review_route_changed", "restore_original_review_route", terminal=True
        )

    for dep in doc.meta.depends_on:
        candidate = board.by_id.get(dep)
        if candidate is None or candidate.status != "completed":
            raise _FeatureRepairRefusal(
                "feature_dependency_incomplete", f"complete_dependency:{dep}"
            )
    gate = blocking_threads_for(doc.meta.id, root=root, board=board)
    request_comment_id = _review_request_comment_id(action)
    unexpected = [
        thread for thread in gate.threads if thread.id != request_comment_id
    ]
    if unexpected:
        raise _FeatureRepairRefusal(
            "governing_comments_changed", "resolve_or_refresh_governing_comments"
        )

    if action.get("phase") in {"prepared", "authority_recorded", "waiting"}:
        from cascade.review import clean_review_pins

        try:
            pins = clean_review_pins(doc.meta.id, record, root=root)
        except (GitError, OSError, ValueError, subprocess.SubprocessError) as exc:
            raise _FeatureRepairRefusal(str(exc), "refresh_review_observation") from exc
        for role in ("source", "target"):
            if pins[f"local_{role}_head"] != action.get(f"local_{role}_head", action.get(f"{role}_head")):
                raise _FeatureRepairRefusal(f"stale_{role}_head", "refresh_review_observation")

    if action.get("phase") in {"prepared", "authority_recorded", "waiting"}:
        from cascade.task.action_recovery import recovery_actions
        for writer in recovery_actions(root=root):
            recovery = writer.get("recovery") or {}
            if (writer.get("action_kind") == "review_rebase"
                and writer.get("recovery_state") != "completed"
                and (recovery.get("owning_team") or {}).get("work_id") == doc.meta.id):
                raise _FeatureRepairRefusal("repair_writer_active", "join_current_repair_generation")
        classification = classify_open_review_repair(action, owner_root=owner_root, record=record)
        previous = action.get("classification")
        if previous is not None and previous != classification:
            raise _FeatureRepairRefusal("repair_material_changed", "refresh_review_observation")
        action["classification"] = classification
        if classification["lane"] == "material_approval":
            raise _FeatureRepairRefusal(classification["reason"], "obtain_current_scope_approval")

    budget_id = action.get("incident_budget_id")
    if budget_id is not None:
        budgets = _read_payload(root).get("incident_budgets")
        budget = budgets.get(budget_id) if isinstance(budgets, Mapping) else None
        if not isinstance(budget, Mapping):
            raise _FeatureRepairRefusal(
                "incident_budget_missing", "restore_original_incident_budget"
            )
        if budget.get("status") != "active":
            raise _FeatureRepairRefusal(
                "incident_budget_unavailable", "reconcile_original_incident_budget"
            )
        live_claim = budget.get("live_claim")
        if isinstance(live_claim, Mapping) and live_claim.get("claim_id") != action.get(
            "claim_id"
        ):
            raise _FeatureRepairRefusal(
                "incident_claim_changed", "join_current_incident_claim"
            )


def _admission_gates(doc, *, task_id: str | None, root: Path) -> None:
    if doc.meta.status not in {"completed", "active"}:
        raise FeatureRepairError(
            "feature repair requires an active or completed Feature"
        )
    if not doc.meta.parent:
        raise FeatureRepairError("feature repair parent is unknown")
    board = merged_board(root)
    parent = board.by_id.get(doc.meta.parent)
    if parent is None or parent.tier != "epic" or parent.status != "active":
        raise FeatureRepairError(
            "feature repair requires an eligible active Epic target"
        )
    if doc.meta.approved_at is None:
        raise FeatureRepairError("feature repair approval is missing")
    if blocked := refusal_if_blocked(doc.meta.id, root=root, board=board):
        raise FeatureRepairError(blocked)
    try:
        owner_root = git_root_for_path(doc.meta.path)
    except GitError as exc:
        raise FeatureRepairError("feature repair checkout is unavailable") from exc
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=owner_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if status.returncode != 0 or status.stdout.strip():
        raise FeatureRepairError("feature repair checkout is dirty or unreadable")
    for dep in doc.meta.depends_on:
        candidate = board.by_id.get(dep)
        if candidate is None or candidate.status != "completed":
            raise FeatureRepairError(f"feature dependency {dep} is not completed")
    if task_id is not None:
        task = board.by_id.get(task_id)
        if task is None or task.tier != "task" or task.parent != doc.meta.id:
            raise FeatureRepairError("repair Task is not an existing direct child")
        if execution_lease_is_live(task_id, root=root):
            raise FeatureRepairError("live execution owns the repair Task")


def _recheck_action(
    action: dict[str, Any], doc, *, owner_root: Path, task_id: str | None, root: Path
) -> None:
    if (
        action.get("feature_id") != doc.meta.id
        or action.get("epic_id") != doc.meta.parent
    ):
        raise FeatureRepairError("feature repair ownership changed")
    if doc.meta.approved_at is None or doc.meta.approved_at.isoformat() != action.get(
        "approved_at"
    ):
        if action.get("repair_route") == "open_review":
            raise _FeatureRepairRefusal(
                "feature_approval_changed", "restore_or_refresh_feature_approval"
            )
        raise FeatureRepairError("feature repair approval changed")
    if action.get("repair_route") != "open_review":
        target_root = resolve_mutation_owner(str(doc.meta.parent), trunk=root)
        expected_target = (
            action.get("target_head_after_introduction")
            if action.get("phase") not in {"prepared", "authority_recorded"}
            else action.get("target_head")
        )
        if head_sha(target_root) != expected_target:
            raise FeatureRepairError("feature repair target head changed")
    expected_owner = _digest(
        "\0".join(
            (
                str(root.resolve()),
                str(owner_root.resolve()),
                doc.meta.id,
                str(doc.meta.parent),
                str(action["prior_document_path"]),
            )
        )
    )
    if expected_owner != action.get("owner_fingerprint"):
        raise FeatureRepairError("feature repair mutation owner changed")
    if action.get("repair_route") == "open_review":
        _open_review_admission_gates(
            action, doc, owner_root=owner_root, root=root
        )
    else:
        _admission_gates(doc, task_id=task_id or action.get("task_id"), root=root)
    current_rel = doc.meta.path.resolve().relative_to(owner_root.resolve()).as_posix()
    current_digest = _digest(doc.meta.path.read_bytes())
    allowed = {
        (action.get("prior_document_path"), action.get("prior_document_digest")),
        (action.get("intended_active_path"), action.get("intended_document_digest")),
    }
    if (current_rel, current_digest) not in allowed:
        raise FeatureRepairError("feature repair document changed after admission")


def _introduce_active(
    action: Mapping[str, Any], doc, *, owner_root: Path
) -> str | None:
    active_path = owner_root / str(action["intended_active_path"])
    if (
        active_path.exists()
        and _digest(active_path.read_bytes()) == action["intended_document_digest"]
    ):
        rel = active_path.relative_to(owner_root)
        return last_commit_touching(owner_root, rel)
    marker = f"{_MARKER_PREFIX} action_id={action['action_id']} generation={action['generation']} -->"
    if marker not in doc.body:
        doc.body = doc.body.rstrip() + "\n\n" + marker + "\n"
    previous = doc.meta.path
    doc.meta.status = "active"
    doc.meta.updated = date.today()
    doc.meta.path = active_path
    commit = save_doc(doc, previous_path=previous, root=owner_root)
    if commit is not None:
        blob = read_blob(owner_root, commit, str(action["intended_active_path"]))
        if _digest(blob) != action["intended_document_digest"]:
            raise FeatureRepairError(
                "introduction commit contains the wrong Feature blob"
            )
    return commit


def _repair_authority_event_matches(action: Mapping[str, Any], event: Event) -> bool:
    """Match the immutable authority event independently of current document position."""
    if event.type != "FeatureRepairAuthorized" or event.payload.get("action_id") != action.get("action_id"):
        return False
    bindings = {
        "feature_id": event.payload.get("feature_id"),
        "generation": event.payload.get("generation"),
        "authority_event_id": event.payload.get("event_id"),
        "owner_fingerprint": event.payload.get("owner_fingerprint"),
        "source_ref": event.payload.get("source_ref"),
        "target_ref": event.payload.get("target_ref"),
        "source_head": event.payload.get("source_head"),
        "target_head": event.payload.get("target_head"),
        "request_digest": event.payload.get("request_digest"),
        "review_url": event.payload.get("review_url"),
        "review_generation": event.payload.get("review_generation"),
        "claim_id": event.payload.get("claim_id"),
        "incident_budget_id": event.payload.get("incident_budget_id"),
        "intended_active_path": event.payload.get("intended_active_path"),
        "intended_document_digest": event.payload.get("document_digest"),
    }
    # The authorization names the target at introduction, before any
    # same-job continuation. Publication always checks the latest exact pair.
    original = action.get("original_check_request")
    if original:
        if bindings.pop("target_head") != original["review"]["target_head"]:
            return False
    return all(action.get(key) == value for key, value in bindings.items())


def repair_event_authorizes(
    meta, event: Event, *, root: Path, completed_legacy_delivery: bool = False,
    for_active_scan: bool = False,
) -> bool:
    """Recognize a repair introduction. Only the scanner sees it through closeout."""

    if (
        event.type != "FeatureRepairAuthorized"
        or event.payload.get("feature_id") != meta.id
    ):
        return False
    action_id = event.payload.get("action_id")
    generation = event.payload.get("generation")
    if not isinstance(action_id, str) or not isinstance(generation, int):
        return False
    try:
        with task_lifecycle_read_lock(root=root):
            actions = _actions(_read_payload(root))
            action = actions.get(action_id)
            # Verification can precede Boss moving the source document. The
            # original introduction stays legal, without granting new work.
            def eligible(row):
                return row.get("phase") in _ACTIVE_PHASES or (
                    for_active_scan and row.get("repair_route") == "open_review"
                    and row.get("phase") in {"verified", "superseded"}
                )

            current = max(
                (
                    row
                    for row in actions.values()
                    if row.get("kind") == "feature_repair"
                    and row.get("feature_id") == meta.id
                    and eligible(row)
                ),
                key=lambda row: int(row.get("generation") or 0),
                default=None,
            )
    except ActionRecoveryUnavailable:
        return False
    if action is None or current is not action:
        return False
    if not _repair_authority_event_matches(action, event):
        return False
    try:
        owner_root = resolve_mutation_owner(meta.id, trunk=root).resolve()
        if git_root_for_path(meta.path).resolve() != owner_root:
            return False
        expected_owner = _digest(
            "\0".join(
                (
                    str(root.resolve()),
                    str(owner_root),
                    meta.id,
                    str(action.get("epic_id") or ""),
                    str(action.get("prior_document_path") or ""),
                )
            )
        )
        if expected_owner != action.get("owner_fingerprint"):
            return False
        rel = meta.path.resolve().relative_to(owner_root.resolve()).as_posix()
        if rel != action["intended_active_path"] and not (
            completed_legacy_delivery
            and action.get("schema_version") == 1
            and action.get("repair_route") is None
            and action.get("task_id")
            and action.get("request_id") == f"{action['task_id']}:queued_merge"
            and meta.status == "completed"
            and rel == action.get("prior_document_path")
            and action.get("introduction_commit")
        ):
            return False
        commit = action.get("introduction_commit")
        if action["phase"] not in _ACTIVE_PHASES:
            # A later move back into active needs its own dispatch.
            from cascade.board.gitutil import _run

            added = _run(["log", "-1", "--diff-filter=A", "--format=%H", "--", rel], owner_root)
            if not commit or added.stdout.strip() != commit:
                return False
        if commit:
            from cascade.workspace.trunk import _is_ancestor

            current_head = head_sha(owner_root)
            if current_head is None or not _is_ancestor(
                owner_root, commit, current_head
            ):
                return False
            introduction_head = action.get("source_head_after_introduction")
            if (
                not isinstance(introduction_head, str)
                or not _is_ancestor(owner_root, commit, introduction_head)
                or not _is_ancestor(owner_root, introduction_head, current_head)
            ):
                return False
            if _digest(read_blob(owner_root, commit, action["intended_active_path"])) != action.get(
                "introduction_blob"
            ):
                return False
            # Later Feature-team edits are legitimate descendants of the
            # introduction.  They retain the immutable marker; authority is
            # proven by the recorded introduction blob, not by requiring the
            # active document to remain forever byte-identical.
            marker = (
                f"{_MARKER_PREFIX} action_id={action_id} generation={generation} -->"
            )
            if marker not in meta.path.read_text(encoding="utf-8"):
                return False
        elif _digest(meta.path.read_bytes()) != action["intended_document_digest"]:
            # Move/checkpoint gap: only the prepared exact bytes are accepted.
            return False
    except (GitError, OSError, KeyError, ValueError):
        return False
    return True


def open_review_scope_authorized(
    parent: WorkMeta, action: Mapping[str, Any], *, root: Path, publishing: bool = False,
) -> bool:
    """Authenticate original committed scope, live review route and budget."""
    if (parent.status != "active" or parent.approved_at is None
            or action.get("epic_id") != parent.parent
            or action.get("approved_at") != parent.approved_at.isoformat()):
        return False
    from cascade.board.context import get_project_context
    from cascade.feature.readiness_evidence import repair_scope_approved
    from cascade.review import registered_review_checkouts, review_record_for_feature

    try:
        owner = resolve_mutation_owner(parent.id, trunk=root)
        introduction = action.get("introduction_commit")
        if not isinstance(introduction, str) or not introduction:
            return False
        previous_path = action["prior_document_path"]
        previous = read_blob(owner, introduction + "^", previous_path)
        introduced = read_blob(owner, introduction, action["intended_active_path"])
        if (_digest(previous) != action.get("prior_document_digest")
                or _digest(introduced) != action.get("intended_document_digest")
                or _digest(introduced) != action.get("introduction_blob")):
            return False
        project = get_project_context()
        if project is None or project.target.root.resolve() == project.tracking.root.resolve():
            admitted_source = action.get("local_source_head")
            if not isinstance(admitted_source, str) or _digest(
                read_blob(owner, admitted_source, previous_path)
            ) != action.get("prior_document_digest"):
                return False
        prior = parse_text(previous, owner / previous_path)
        introduced_doc = parse_text(introduced, owner / action["intended_active_path"])
        current = parse_doc(parent.path)
        marker = f"{_MARKER_PREFIX} action_id={action['action_id']} generation={action['generation']} -->"
        if (prior.meta.id != parent.id or current.meta.id != parent.id
                or introduced_doc.body != prior.body.rstrip() + "\n\n" + marker + "\n"
                or not repair_scope_approved(prior, current, marker=marker, root=root)):
            return False
        record = review_record_for_feature(parent.id, root=root)
        if (not record or record.get("closed") or record.get("forge_acceptance")
                or record.get("stacked_acceptance")
                or str(record.get("state") or record.get("forge_state") or "open").lower()
                not in {"open", "awaiting_review"}):
            return False
        if any(record.get(key) != action.get(binding) for key, binding in (
            ("url", "review_url"), ("forge", "review_forge"),
            ("source_branch", "source_ref"), ("target_branch", "target_ref"),
            ("source_head", "source_head"), ("target_head", "target_head"),
        )):
            return False
        generation = record.get("current_generation")
        if generation == action.get("generation"):
            if record.get("action_id") != action.get("action_id"):
                return False
        elif generation != action.get("review_generation"):
            return False
        _, target_checkout = registered_review_checkouts(parent.id, action["target_ref"], root=root)
        if head_sha(target_checkout) != action.get("local_target_head", action.get("target_head")):
            return False
        budget_id = action.get("incident_budget_id")
        if budget_id is not None:
            budget = (_read_payload(root).get("incident_budgets") or {}).get(budget_id)
            # The allowance limits new work. Publishing an accepted delivery
            # spends no further turns and does not renew the claim.
            if not isinstance(budget, Mapping) or (
                budget.get("status") != "active"
                and not (publishing and action.get("delivery_receipt") and budget.get("status") == "exhausted")
            ):
                return False
            claim = budget.get("live_claim")
            if isinstance(claim, Mapping) and claim.get("claim_id") != action.get("claim_id"):
                return False
    except (ActionRecoveryUnavailable, BoardError, OSError, KeyError, ValueError, subprocess.SubprocessError):
        return False
    return True


def bounded_owner_turn_material(
    feature_id: str, payload: Mapping[str, Any], *, root: Path
) -> dict[str, Any] | None:
    """Return the bounded owner session's authenticated conflict inputs."""
    action = current_feature_repair_record(feature_id, root=root)
    classification = (action or {}).get("classification") or {}
    if (classification.get("lane") != "bounded_semantic"
            or classification.get("reason") != "authorized_conflict_paths"):
        return None
    assert action is not None
    doc, _ = _current_feature(feature_id, root)
    events, _ = read_events(feature_id, 0, root=root)
    if (action.get("phase") != "parent_enabled"
            or not any(event.payload == payload and event.type == "FeatureRepairAuthorized"
                       and repair_event_authorizes(doc.meta, event, root=root) for event in events)
            or not open_review_scope_authorized(doc.meta, action, root=root)):
        raise FeatureRepairError("bounded owner repair authority unavailable")
    from cascade.feature.review_recovery import owner_repair_paths
    return {"action_id": action["action_id"], "generation": action["generation"],
            "source_head": action["source_head_after_introduction"],
            "target_head": action["target_head"],
            "authorized_paths": sorted(owner_repair_paths(action))}


def repair_task_authorized(task: WorkMeta, parent: WorkMeta, *, root: Path) -> bool:
    """Prove dispatch authority for the specific child of a live repair action."""
    if task.parent != parent.id or parent.status != "active" or parent.approved_at is None:
        return False
    repo = lifecycle_root(root)
    action = current_feature_repair_record(parent.id, root=repo)
    if (action is None or action.get("phase") not in {"parent_enabled", "delivery_pending"}
            or action.get("epic_id") != parent.parent
            or action.get("approved_at") != parent.approved_at.isoformat()):
        return False
    reserved = (
        action.get("reserved_task_id") == task.id and action.get("child_persisted") is True
    ) or (
        action.get("reserved_verifier_task_id") == task.id
        and action.get("verifier_child_persisted") is True
    )
    if action.get("task_id") != task.id and not (reserved and task.id in parent.children):
        return False
    if action.get("repair_route") == "open_review":
        if not open_review_scope_authorized(parent, action, root=repo):
            return False
        if action.get("reserved_verifier_task_id") == task.id and not repair_verifier_candidate(action, root=repo):
            return False
    events, _ = read_events(parent.id, 0, root=repo)
    return any(
        event.type == "FeatureRepairAuthorized"
        and event.payload.get("action_id") == action.get("action_id")
        and repair_event_authorizes(parent, event, root=repo)
        for event in events
    )


register_feature_tool("feature_repair", feature_repair)
