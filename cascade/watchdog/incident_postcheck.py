"""Authoritative closeout for generation-bound parent lifecycle incidents."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from cascade.board.context import resolve_root
from cascade.task.action_recovery import load_action, recovery_actions
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.watchdog.reservations import verify_incident_postcheck


FAILURE_CLASS = "parent_lifecycle_mismatch"


def reconcile_open_review_repair(
    feature_id: str,
    *,
    root: Path,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Independently verify the current open-review repair before closeout.

    The forge read is intentionally performed before the lifecycle critical
    section.  Mutation is allowed only after the canonical action, registry
    row and evidence digest are re-read under the fence.
    """

    repo = resolve_root(root)
    from cascade.feature.repair import feature_repair_actions
    from cascade.review import review_record_for_feature

    actions = feature_repair_actions(feature_id, root=repo)
    candidates = [
        action
        for action in actions
        if action.get("repair_route") == "open_review"
    ]
    if not candidates:
        return _recheck_original_review_acceptance(feature_id, repo)
    action = max(candidates, key=lambda row: int(row.get("generation") or 0))
    if action.get("phase") == "superseded_unexecuted":
        # No repair was authorized. Verify the original accepted delivery,
        # keeping the obsolete generation as immutable disposition evidence.
        return _recheck_original_review_acceptance(feature_id, repo)
    if str(action.get("phase") or "").startswith(("blocked", "refused", "superseded")):
        return _pending("repair_generation_not_actionable", "join_current_repair_owner")
    record = review_record_for_feature(feature_id, root=repo)
    if not isinstance(record, Mapping):
        return _pending("review_evidence_missing", "restore_review_registry")
    observed = _observe_repair_review(repo, action, record)
    if observed.get("verified") is not True:
        return observed
    evidence_digest = _evidence_digest(action, record, observed)

    with task_lifecycle_lock(root=repo):
        current_actions = feature_repair_actions(feature_id, root=repo)
        current = max(
            (
                row
                for row in current_actions
                if row.get("repair_route") == "open_review"
            ),
            key=lambda row: int(row.get("generation") or 0),
            default=None,
        )
        current_record = review_record_for_feature(feature_id, root=repo)
        if not isinstance(current, Mapping) or not isinstance(current_record, Mapping):
            return _pending("repair_generation_changed", "rerun_independent_postcheck")
        if _evidence_digest(current, current_record, observed) != evidence_digest:
            return _pending("repair_generation_changed", "rerun_independent_postcheck")
        if (
            _intended_target_contains(
                repo,
                str(current.get("target_ref") or ""),
                str(observed.get("target_head") or ""),
                str(observed.get("accepted_merge_sha") or ""),
            )
            is not True
        ):
            return _pending("intended_target_changed", "rerun_independent_postcheck")
        if not _repair_owner_and_claim_current(
            repo, current
        ):
            return _pending(
                "repair_owner_or_claim_changed", "join_current_repair_owner"
            )

        stamped = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        postcheck = {
            **observed,
            "verified": True,
            "verified_at": stamped.isoformat(),
            "reason": "current_review_repair_proven",
            "feature_id": feature_id,
            "repair_action_id": current.get("action_id"),
            "repair_generation": current.get("generation"),
            "evidence_digest": evidence_digest,
        }
        if current.get("phase") == "verified":
            return postcheck

        from cascade.feature.repair import mark_feature_repair_verified

        if not mark_feature_repair_verified(
            feature_id,
            int(current.get("generation") or 0),
            postcheck=postcheck,
            root=repo,
        ):
            return _pending("repair_generation_changed", "rerun_independent_postcheck")
        return postcheck


def _repair_owner_and_claim_current(repo: Path, action: Mapping[str, Any]) -> bool:
    """Recheck the registered mutation owner and retained incident claim."""

    from cascade.task.action_recovery import ActionRecoveryUnavailable, _read_payload
    from cascade.workspace.errors import MutationOwnerError
    from cascade.workspace.integration_worktree import resolve_mutation_owner

    try:
        owner = resolve_mutation_owner(str(action["feature_id"]), trunk=repo).resolve()
    except (KeyError, MutationOwnerError, OSError, ValueError):
        return False
    owner_fingerprint = action.get("owner_fingerprint")
    if isinstance(owner_fingerprint, str):
        expected = hashlib.sha256(
            "\0".join(
                (
                    str(repo.resolve()),
                    str(owner),
                    str(action.get("feature_id") or ""),
                    str(action.get("epic_id") or ""),
                    str(action.get("prior_document_path") or ""),
                )
            ).encode()
        ).hexdigest()
        if owner_fingerprint != expected:
            return False
        from cascade.board.store import read_doc_in_worktree
        from cascade.board.errors import BoardError
        try:
            feature = read_doc_in_worktree(str(action["feature_id"]), owner).meta
            status = subprocess.run(
                ["git", "status", "--porcelain", "--untracked-files=all"],
                cwd=owner, capture_output=True, text=True, timeout=5,
            )
        except (BoardError, OSError, ValueError, subprocess.SubprocessError):
            return False
        if (
            feature.parent != action.get("epic_id")
            or feature.status == "cancelled"
            or feature.approved_at is None
            or status.returncode != 0
            or status.stdout.strip()
        ):
            return False
    budget_id = action.get("incident_budget_id")
    if budget_id is None or action.get("phase") == "verified":
        return True
    try:
        budgets = _read_payload(repo).get("incident_budgets")
    except ActionRecoveryUnavailable:
        return False
    budget = budgets.get(budget_id) if isinstance(budgets, Mapping) else None
    if not isinstance(budget, Mapping) or budget.get("status") != "active":
        return False
    claim = budget.get("live_claim")
    return isinstance(claim, Mapping) and claim.get("claim_id") == action.get(
        "claim_id"
    )


def _observe_repair_review(
    repo: Path, action: Mapping[str, Any], record: Mapping[str, Any]
) -> dict[str, Any]:
    """Read fresh forge facts and consume already-normalized check evidence."""

    from cascade.board.errors import GitError
    from cascade.tracking import MergeRequest, merge_request_snapshot

    identity = {
        "url": action.get("review_url"),
        "forge": action.get("review_forge"),
        "source_branch": action.get("source_ref"),
        "target_branch": action.get("target_ref"),
    }
    actual = {
        "url": record.get("url") or record.get("review_url"),
        "forge": record.get("forge"),
        "source_branch": record.get("source_branch"),
        "target_branch": record.get("target_branch"),
    }
    if identity != actual or any(value in {None, ""} for value in identity.values()):
        return _pending("review_identity_changed", "restore_original_review_identity")
    if (
        record.get("current_generation") != action.get("generation")
        or record.get("generation") != action.get("generation")
        or record.get("action_id") != action.get("action_id")
        or record.get("publication_action_id") != action.get("action_id")
    ):
        return _pending(
            "review_generation_changed", "refresh_current_review_generation"
        )
    source_head = record.get("source_head")
    if not isinstance(source_head, str) or not source_head:
        return _pending("corrected_source_head_missing", "refresh_review_observation")
    try:
        snapshot = merge_request_snapshot(
            repo,
            MergeRequest(
                url=str(identity["url"]),
                number=str(record.get("number") or "") or None,
                forge=str(identity["forge"]),
                source_branch=str(identity["source_branch"]),
                target_branch=str(identity["target_branch"]),
                draft=bool(record.get("draft", False)),
            ),
        )
    except (GitError, OSError, ValueError):
        return _pending("forge_evidence_unavailable", "retry_forge_observation")
    if (
        snapshot.get("url") != identity["url"]
        or snapshot.get("source_branch") != identity["source_branch"]
        or snapshot.get("target_branch") != identity["target_branch"]
        or snapshot.get("source_revision") != source_head
    ):
        return _pending("forge_evidence_stale", "refresh_review_observation")
    target_head = snapshot.get("target_revision")
    if not isinstance(target_head, str) or not target_head:
        return _pending("target_head_unavailable", "refresh_review_observation")
    check_result = _required_checks(snapshot, source_head, target_head)
    if check_result.get("verified") is not True:
        return check_result
    if snapshot.get("state") != "merged":
        return _pending("review_acceptance_pending", "wait_for_review_acceptance")
    from cascade.review import matching_exact_result_receipt

    exact_proof = matching_exact_result_receipt(record, snapshot, root=repo)
    if exact_proof is None:
        return _pending(
            "exact_candidate_proof_unavailable", "restore_exact_validation_receipt"
        )
    accepted_identity = snapshot.get("accepted_merge_identity")
    if (
        (record.get("candidate_proof_required") is True
         and not isinstance(accepted_identity, Mapping))
        or (isinstance(accepted_identity, Mapping) and (
            accepted_identity.get("available") is not True
            or accepted_identity.get("review_url") != identity["url"]
            or accepted_identity.get("source_branch") != identity["source_branch"]
            or accepted_identity.get("target_branch") != identity["target_branch"]
            or accepted_identity.get("source_revision") != source_head
            or accepted_identity.get("merge_sha") != snapshot.get("merge_sha")
            or accepted_identity.get("observed_target_head") != target_head
        ))
    ):
        return _pending(
            "accepted_merge_identity_unavailable", "refresh_forge_observation"
        )

    merge_sha = snapshot.get("merge_sha")
    if (
        record.get("closed") is not True
        or record.get("reconciliation_status") != "accepted"
        or record.get("accepted_source_head") != source_head
        or record.get("accepted_target_head") != record.get("target_head")
        or record.get("accepted_merge_sha") != merge_sha
        or not isinstance(merge_sha, str)
        or not merge_sha
    ):
        return _pending("accepted_generation_missing", "reconcile_review_acceptance")
    post_merge = snapshot.get("post_merge_ci")
    if (
        not isinstance(post_merge, Mapping)
        or post_merge.get("merge_sha") != merge_sha
        or post_merge.get("observed_target_sha") != target_head
    ):
        return _pending("post_merge_evidence_stale", "refresh_exact_merge_checks")
    post_state = post_merge.get("state")
    if post_state == "red":
        return _pending(
            "post_merge_checks_red", "authorize_corrective_scope_on_current_target"
        )
    if post_state != "green":
        return _pending(
            f"post_merge_checks_{post_state or 'unknown'}",
            "wait_for_exact_merge_checks",
        )
    if (
        record.get("acceptance_wait")
        or record.get("accepted_merge_sha") != post_merge.get("merge_sha")
        or record.get("observed_target_sha", target_head) != target_head
    ):
        return _pending("review_acceptance_stale", "refresh_original_review_acceptance")
    merge_checks = _required_checks(post_merge, merge_sha, target_head)
    if merge_checks.get("verified") is not True:
        return merge_checks
    if action.get("target_ref") != f"epic/{action.get('epic_id')}":
        return _pending("intended_target_changed", "restore_original_review_identity")
    integrated = _intended_target_contains(
        repo, str(action["target_ref"]), target_head, merge_sha
    )
    if integrated is None:
        return _pending(
            "target_integration_evidence_unavailable",
            "retry_epic_target_observation",
        )
    if not integrated:
        return _pending(
            "intended_target_not_integrated", "integrate_review_into_epic_target"
        )
    return {
        "verified": True,
        "source_head": source_head,
        "checked_source_head": check_result["checked_source_head"],
        "target_head": target_head,
        "accepted_merge_sha": merge_sha,
        "required_check_policy": check_result["required_check_policy"],
        "required_check_results": check_result["required_check_results"],
        "post_merge_ci": dict(post_merge),
        "forge_state": snapshot.get("state"),
    }


def _recheck_original_review_acceptance(feature_id: str, repo: Path) -> dict[str, Any]:
    """Freshly prove an externally advanced original review without a repair."""

    from cascade.review import (
        _actual_accepted_merge_identity,
        _external_review_approval_is_exact,
        _lifecycle_only_source_advance,
        matching_exact_result_receipt,
        review_record_for_feature,
    )
    from cascade.board.errors import GitError
    from cascade.tracking import MergeRequest, merge_request_snapshot

    record = review_record_for_feature(feature_id, root=repo)
    observations = (
        record.get("external_source_observations")
        if isinstance(record, Mapping)
        else None
    )
    if not isinstance(record, Mapping) or not isinstance(observations, list) or not observations:
        return _pending("repair_generation_missing", "restore_repair_generation")
    try:
        snapshot = merge_request_snapshot(
            repo,
            MergeRequest(
                url=str(record.get("url") or ""),
                number=str(record.get("number") or "") or None,
                forge=str(record.get("forge") or ""),
                source_branch=str(record.get("source_branch") or ""),
                target_branch=str(record.get("target_branch") or ""),
                draft=bool(record.get("draft", False)),
            ),
        )
    except (GitError, OSError, ValueError):
        return _pending("forge_evidence_unavailable", "retry_forge_observation")
    accepted = _actual_accepted_merge_identity(record, snapshot, root=repo)
    if accepted is None:
        return _pending("external_merge_history_changed", "refresh_external_merge_evidence")
    if not _external_review_approval_is_exact(record, snapshot, accepted, feature_id, repo):
        return _pending(
            "approval_revision_stale", "restore_exact_revision_review_approval"
        )
    proof = matching_exact_result_receipt(record, snapshot, root=repo)
    if proof is None:
        return _pending("exact_candidate_proof_unavailable", "restore_exact_validation_receipt")
    merge_sha = accepted.get("merge_sha")
    post_merge = snapshot.get("post_merge_ci")
    if (
        not isinstance(post_merge, Mapping)
        or post_merge.get("merge_sha") != merge_sha
        or post_merge.get("observed_target_sha") != accepted.get("observed_target_head")
    ):
        return _pending("post_merge_evidence_stale", "refresh_exact_merge_checks")
    if post_merge.get("state") == "red":
        return _pending("post_merge_checks_red", "authorize_corrective_scope_on_current_target")
    if post_merge.get("state") != "green":
        return _pending(
            f"post_merge_checks_{post_merge.get('state') or 'unknown'}",
            "wait_for_exact_merge_checks",
        )
    if (
        record.get("closed") is not True
        or record.get("reconciliation_status") != "accepted"
        or record.get("accepted_source_head") != accepted.get("source_revision")
        or record.get("accepted_merge_sha") != merge_sha
    ):
        return _pending("accepted_generation_missing", "reconcile_review_acceptance")
    target_head = accepted.get("observed_target_head")
    if record.get("acceptance_wait"):
        return _pending("review_acceptance_stale", "refresh_original_review_acceptance")
    lifecycle_only = _lifecycle_only_source_advance(feature_id, record, accepted, root=repo)
    # The Epic may have later local planning commits. The accepted merge
    # still has to be reachable through the exact observed remote target.
    integrated = _intended_target_contains(
        repo, str(record.get("target_branch") or ""),
        str(target_head or ""), str(merge_sha or ""), allow_local_descendant=True,
    )
    if integrated is not True:
        return _pending(
            "intended_target_not_integrated" if integrated is False else "target_integration_evidence_unavailable",
            "integrate_review_into_epic_target" if integrated is False else "retry_epic_target_observation",
        )
    if lifecycle_only:
        from cascade.lifecycle_review_gate import require_lifecycle_review_gate
        from cascade.workspace.architecture_review import ArchitectureProposalError
        try:
            require_lifecycle_review_gate(feature_id, "closeout", root=repo)
        except ArchitectureProposalError as exc:
            return _pending(exc.code, "resolve_current_closeout_gate")
    else:
        prerequisite = _acceptance_policy_prerequisite(feature_id, repo, accepted)
        if prerequisite is not None:
            return prerequisite
    return {
        "verified": True,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "reason": "accepted_original_review_proven",
        "lifecycle_only_source_advance": lifecycle_only,
        "feature_id": feature_id,
        "repair_action_id": None,
        "repair_generation": int(record.get("current_generation") or 0),
        "source_head": accepted.get("source_revision"),
        "target_head": target_head,
        "accepted_merge_sha": merge_sha,
        "first_parent_sha": accepted.get("first_parent_sha"),
        "tree_sha": accepted.get("tree_sha"),
        "post_merge_ci": dict(post_merge),
        "external_source_evidence_digest": accepted.get(
            "external_source_evidence_digest"
        ),
    }


def _acceptance_policy_prerequisite(
    feature_id: str, repo: Path, accepted: Mapping[str, object]
) -> dict[str, Any] | None:
    """Keep exact approval and accepted architecture independent of forge state."""

    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.lifecycle_review_gate import require_lifecycle_review_gate
    from cascade.board.errors import NotFound
    from cascade.workspace.architecture_review import ArchitectureProposalError
    from cascade.workspace.doc_root import read_doc_resolved

    try:
        feature = read_doc_resolved(feature_id, root=repo).meta
        approval_state, _ = approval_evidence(feature, root=repo)
        if feature.approved_at is None:
            approval_state = "unapproved"
    except (NotFound, OSError, ValueError, KeyError):
        return _pending("approval_evidence_unknown", "restore_exact_revision_approval")
    if approval_state != "current":
        return _pending(
            f"approval_evidence_{approval_state}", "refresh_exact_revision_approval"
        )
    try:
        gate = require_lifecycle_review_gate(feature_id, "closeout", root=repo)
        if gate.rollout_version > 0:
            from cascade.lifecycle_review_gate import require_published_delivery_architecture
            require_published_delivery_architecture(
                feature_id, feature.parent, str(accepted["merge_sha"]), root=repo
            )
    except ArchitectureProposalError as exc:
        return _pending(exc.code, "accept_current_architecture_tuple")
    return None


def _intended_target_contains(
    repo: Path, target_ref: str, target_head: str, merge_sha: str,
    *, allow_local_descendant: bool = False,
) -> bool | None:
    """Bind the accepted object to the exact locally synchronized target head."""

    if not target_ref or not target_head or not merge_sha:
        return False
    try:
        target = subprocess.run(
            ["git", "rev-parse", "--verify", target_ref],
            cwd=repo,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=5,
        )
        if target.returncode != 0:
            return False
        local_head = target.stdout.strip()
        if local_head != target_head:
            if not allow_local_descendant or subprocess.run(
                ["git", "merge-base", "--is-ancestor", target_head, local_head],
                cwd=repo, capture_output=True, check=False, timeout=5,
            ).returncode:
                return False
        return (
            subprocess.run(
                ["git", "merge-base", "--is-ancestor", merge_sha, target_head],
                cwd=repo,
                capture_output=True,
                check=False,
                timeout=5,
            ).returncode
            == 0
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _required_checks(
    snapshot: Mapping[str, Any], source_head: str, target_head: str
) -> dict[str, Any]:
    """Validate one fresh normalized policy/result generation fail closed."""

    policy = snapshot.get("required_check_policy")
    results = snapshot.get("required_check_results")
    if not isinstance(policy, Mapping) or policy.get("available") is not True:
        return _pending(
            "required_check_policy_unavailable", "refresh_required_check_policy"
        )
    required = policy.get("required")
    if (
        policy.get("source_head") != source_head
        or policy.get("target_head") != target_head
        or not target_head
        or not isinstance(required, list)
        or any(not isinstance(name, str) or not name for name in required)
        or (not required and policy.get("confirmed_empty") is not True)
    ):
        return _pending("required_check_policy_stale", "refresh_required_check_policy")
    if not isinstance(results, Mapping) or results.get("available") is not True:
        return _pending(
            "required_check_results_unavailable", "refresh_required_check_results"
        )
    statuses = results.get("statuses")
    checks = results.get("checks")
    if (
        results.get("source_head") != source_head
        or results.get("target_head") != target_head
        or not isinstance(statuses, Mapping)
        or not isinstance(checks, Mapping)
    ):
        return _pending(
            "required_check_results_stale", "refresh_required_check_results"
        )
    for name in required:
        check = checks.get(name)
        generation = check.get("generation") if isinstance(check, Mapping) else None
        if (
            statuses.get(name) not in {"success", "passed"}
            or not isinstance(check, Mapping)
            or check.get("status") not in {"success", "passed"}
            or check.get("source_head") != source_head
            or generation is None
            or generation == ""
            or isinstance(generation, bool)
        ):
            return _pending("required_checks_not_green", "wait_for_required_checks")
    return {
        "verified": True,
        "checked_source_head": source_head,
        "required_check_policy": dict(policy),
        "required_check_results": dict(results),
    }


def _evidence_digest(
    action: Mapping[str, Any], record: Mapping[str, Any], observed: Mapping[str, Any]
) -> str:
    fields = {
        "action": {
            key: action.get(key)
            for key in (
                "action_id",
                "generation",
                "phase",
                "feature_id",
                "epic_id",
                "review_url",
                "review_forge",
                "source_ref",
                "target_ref",
                "claim_id",
                "claim_owner",
                "owner_fingerprint",
                "incident_budget_id",
                "reserved_task_id",
                "final_validation",
                "reserved_verifier_task_id",
                "delivery_receipt",
                "verifier_delivery_receipt",
                "verifier_final_validation",
                "publication_receipt",
                "corrected_source_head",
            )
        },
        "review": {
            key: record.get(key)
            for key in (
                "current_generation",
                "generation",
                "action_id",
                "publication_action_id",
                "url",
                "forge",
                "source_branch",
                "target_branch",
                "source_head",
                "target_head",
                "closed",
                "reconciliation_status",
                "accepted_source_head",
                "accepted_target_head",
                "accepted_merge_sha",
                "required_check_policy",
                "required_check_results",
                "exact_candidate_proof",
                "evidence_revision",
                "post_merge_ci",
                "observed_target_sha",
                "acceptance_wait",
            )
        },
        "observed": dict(observed),
    }
    return hashlib.sha256(
        json.dumps(fields, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def pending_parent_lifecycle_postchecks(root: Path) -> dict[str, str]:
    """Return unresolved typed generations without consulting live systems."""

    from cascade.watchdog.audit_projection import project_recovery_sources

    pending: dict[str, str] = {}
    for incident in project_recovery_sources(resolve_root(root)).current:
        work_id = incident.work_id
        generation = incident.authoritative_generation
        if (
            incident.failure_class == FAILURE_CLASS
            and isinstance(work_id, str)
            and isinstance(generation, str)
        ):
            pending[work_id] = generation
    return pending


def reconcile_parent_lifecycle_incident(
    task_id: str,
    generation: str,
    *,
    root: Path,
    now: datetime | None = None,
    _locked: bool = False,
) -> dict[str, Any]:
    """Re-read every owed generation fact and verify exactly one incident.

    No cached audit or War Room projection participates.  The board, action
    ledger, review registry and worktree registry remain the owning stores.
    """

    repo = resolve_root(root)
    incident = _incident(task_id, generation, repo)
    if incident is None:
        return _pending("incident_generation_missing")
    evidence = incident.get("evidence")
    result = incident.get("result")
    if not isinstance(evidence, Mapping) or not isinstance(result, Mapping):
        return _pending("incident_evidence_missing")
    adapter = result.get("adapter_result")
    parent_evidence = evidence.get("parent_lifecycle_evidence")
    if not isinstance(adapter, Mapping) or not isinstance(parent_evidence, Mapping):
        return _pending("repair_execution_unproven")
    if adapter.get("executed") is not True:
        return _pending("repair_execution_unproven")

    feature_id = evidence.get("feature_id")
    acknowledgement = adapter.get("acknowledgement")
    acknowledgement = acknowledgement if isinstance(acknowledgement, Mapping) else {}
    repair_generation = adapter.get("generation")
    if repair_generation is None:
        repair_generation = acknowledgement.get("repair_generation")
    repair_action_id = adapter.get("action_id")
    if repair_action_id is None:
        repair_action_id = acknowledgement.get("repair_action_id")
    if (
        not isinstance(feature_id, str)
        or type(repair_generation) is not int
        or not isinstance(repair_action_id, str)
    ):
        return _pending("repair_identity_missing")

    # Keep the local lifecycle snapshot coherent while reading the stores that
    # closeout itself updates.  This path performs no provider or forge calls.
    with task_lifecycle_lock(root=repo):
        from cascade.feature.repair import feature_repair_actions
        from cascade.review import review_enabled, review_record_for_feature
        from cascade.task.execution import execution_lease_is_live
        from cascade.watchdog.capabilities import default_capability_registry
        from cascade.workspace.integration_worktree import (
            get_integration_worktree,
            merged_board,
            resolve_mutation_owner,
        )
        from cascade.workspace.runtime_identity import (
            verify_current_loaded_runtime_identity,
        )
        from cascade.workspace.supervisor_status import read_supervisor_status

        board = merged_board(repo)
        task = board.by_id.get(task_id)
        feature = board.by_id.get(feature_id)
        repairs = feature_repair_actions(feature_id, root=repo)
        repair = next(
            (
                row
                for row in repairs
                if row.get("action_id") == repair_action_id
                and row.get("generation") == repair_generation
            ),
            None,
        )
        delivery = load_action(f"{task_id}:queued_merge", root=repo)
        review = review_record_for_feature(feature_id, root=repo)
        supervisor = read_supervisor_status(repo)
        runtime_identity = (
            supervisor.get("runtime_identity")
            if isinstance(supervisor, Mapping)
            else None
        )
        runtime = verify_current_loaded_runtime_identity(
            runtime_identity,
            expected_workspace_root=repo,
            expected_capability_generation=default_capability_registry().fingerprint(),
        )
        try:
            owner_root = resolve_mutation_owner(feature_id, trunk=repo).resolve()
            owner_known = owner_root.is_dir()
        except Exception:
            owner_root = None
            owner_known = False

        original_heads = parent_evidence.get("tested_heads")
        original_validation = (
            original_heads.get("validation")
            if isinstance(original_heads, Mapping)
            else None
        )
        delivery_metadata = (
            delivery.get("metadata") if isinstance(delivery, Mapping) else None
        )
        delivered_validation = (
            delivery_metadata.get("final_validation")
            if isinstance(delivery_metadata, Mapping)
            else None
        )
        review_required = review_enabled(repo)
        review_current = (
            not review_required
            and review is None
            and isinstance(repair, Mapping)
            and repair.get("phase") == "verified"
        ) or (
            isinstance(review, Mapping)
            and review.get("current_generation") == repair_generation
            and review.get("generation") == repair_generation
            and review.get("closed") is True
            and review.get("reconciliation_status") == "accepted"
            and review.get("accepted_source_head") == review.get("source_head")
            and review.get("accepted_target_head") == review.get("target_head")
            and isinstance(review.get("accepted_merge_sha"), str)
            and bool(review.get("accepted_merge_sha"))
        )
        checks = {
            "owner_registered": owner_known,
            "owner_matches": incident.get("accountable_owner")
            == f"feature_team:{feature_id}",
            "task_completed": task is not None
            and task.status == "completed"
            and task.path.parent.name == "3_completed",
            "feature_completed": feature is not None
            and feature.status == "completed"
            and feature.path.parent.name == "3_completed",
            "delivery_completed": isinstance(delivery, Mapping)
            and delivery.get("recovery_state") == "completed",
            "validation_preserved": isinstance(original_validation, Mapping)
            and delivered_validation == original_validation,
            "repair_generation_verified": isinstance(repair, Mapping)
            and repair.get("phase") == "verified",
            "review_generation_accepted": review_current,
            "loaded_runtime_current": runtime.get("state") == "current",
            "execution_lease_retired": not execution_lease_is_live(task_id, root=repo),
            "task_worktree_retired": get_integration_worktree(repo, "task", task_id)
            is None,
            "feature_worktree_retired": get_integration_worktree(
                repo, "feature", feature_id
            )
            is None,
        }

    failed = [name for name, passed in checks.items() if not passed]
    stamped = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    postcheck: dict[str, Any] = {
        "verified": not failed,
        "verified_at": stamped.isoformat() if not failed else None,
        "reason": "all_generation_obligations_proven"
        if not failed
        else f"pending:{failed[0]}",
        "task_id": task_id,
        "feature_id": feature_id,
        "authoritative_generation": generation,
        "repair_action_id": repair_action_id,
        "repair_generation": repair_generation,
        "owner_root": owner_root.as_posix() if owner_root is not None else None,
        "review": (
            {
                key: review.get(key)
                for key in (
                    "current_generation",
                    "generation",
                    "action_id",
                    "publication_action_id",
                    "state",
                    "source_head",
                    "target_head",
                    "accepted_source_head",
                    "accepted_target_head",
                    "accepted_merge_sha",
                    "reconciliation_status",
                )
            }
            if isinstance(review, Mapping)
            else None
        ),
        "runtime": {
            "state": runtime.get("state"),
            "reason": runtime.get("reason"),
            "authority_manifest_id": (
                runtime_identity.get("authority_manifest_id")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "deployment_receipt_id": (
                runtime_identity.get("deployment_receipt_id")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "worker_pid": (
                runtime_identity.get("worker_pid")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "process_start_id": (
                runtime_identity.get("process_start_id")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "reviewed_revision": (
                runtime_identity.get("reviewed_revision")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "integrated_revision": (
                runtime_identity.get("integrated_revision")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
            "capability_generation": (
                runtime_identity.get("capability_generation")
                if isinstance(runtime_identity, Mapping)
                else None
            ),
        },
        "checks": checks,
    }
    if failed:
        return postcheck
    if not _locked:
        # The first read may perform repository-backed board/owner discovery.
        # Repeat the complete fact set while holding the lifecycle fence, then
        # keep that outer re-entrant lock through the exact ledger transition.
        with task_lifecycle_lock(root=repo):
            return reconcile_parent_lifecycle_incident(
                task_id,
                generation,
                root=repo,
                now=stamped,
                _locked=True,
            )
    postcheck["verified"] = verify_incident_postcheck(
        task_id,
        FAILURE_CLASS,
        generation,
        postcheck,
        root=repo,
        now=stamped,
    )
    if postcheck["verified"] is not True:
        postcheck["verified_at"] = None
        postcheck["reason"] = "incident_generation_changed"
    return postcheck


def _incident(task_id: str, generation: str, root: Path) -> Mapping[str, Any] | None:
    for row in recovery_actions(root=root):
        value = row.get("incident")
        if (
            isinstance(value, Mapping)
            and value.get("work_id") == task_id
            and value.get("failure_class") == FAILURE_CLASS
            and value.get("authoritative_generation") == generation
        ):
            return value
    return None


def _pending(reason: str, next_prerequisite: str | None = None) -> dict[str, Any]:
    result = {"verified": False, "verified_at": None, "reason": reason}
    if next_prerequisite is not None:
        result["next_prerequisite"] = next_prerequisite
    return result


__all__ = [
    "pending_parent_lifecycle_postchecks",
    "reconcile_open_review_repair",
    "reconcile_parent_lifecycle_incident",
]


def reconcile_epic_check_publication(work_id, record, snapshot, *, root):
    """Advance an Epic's observed source only from its owned publication receipt."""
    from cascade.review import record_epic_check_publication
    from cascade.task.action_recovery import recovery_actions
    from cascade.review_validation import ExactValidationMaterial, match_review_validation_receipt

    for action in recovery_actions(root=root):
        evidence = (action.get("recovery") or {}).get("evidence") or {}
        request = evidence.get("check_request")
        if not isinstance(request, Mapping) or evidence.get("affected_work_id") != work_id:
            continue
        if action.get("action_kind") != "review_rebase":
            continue
        generations = action.get("review_publication_generations") or []
        material = (generations[-1].get("identity") or {}) if generations else {}
        head = material.get("source_head")
        runs = request.get("mandatory_runs")
        original_policy = request.get("policy")
        original = request.get("review")
        if (not isinstance(runs, Mapping) or not runs or not isinstance(original, Mapping)
                or not isinstance(original_policy, Mapping) or not original_policy):
            return None
        if not (
            head and head != original.get("source_head")
            and snapshot.get("state") == "open"
            and snapshot.get("url") == record.get("url") == original.get("url")
            and snapshot.get("source_branch") == record.get("source_branch") == original.get("source_branch")
            and snapshot.get("target_branch") == record.get("target_branch") == original.get("target_branch")
            and snapshot.get("source_revision") == head
            and snapshot.get("target_revision") == record.get("target_head") == original.get("target_head")
            and record.get("source_head") == original.get("source_head")
            and (record.get("current_generation") or 0) == original.get("current_generation")
            and (action.get("recovery_state") == "completed"
                 or ((action.get("attempts") or [{}])[-1].get("completion_metadata") or {}).get("reason") == "publication_owner_exited")
        ):
            continue
        if not isinstance(material.get("exact_validation_material"), dict) or not isinstance(material.get("exact_validation_fingerprint"), str):
            continue
        exact = ExactValidationMaterial(material["exact_validation_material"], material["exact_validation_fingerprint"])
        state, _ = match_review_validation_receipt(action["action_id"], exact, root=root)
        if state != "matching_green":
            continue
        if material.get("observed_heads") != [original.get("source_head"), original.get("target_head")]:
            continue
        candidate = exact.identity.get("candidate") or {}
        if candidate.get("source_sha") != head or candidate.get("target_sha") != original.get("target_head"):
            continue
        updated = record_epic_check_publication(root, work_id, record, source_head=head, action_id=action["action_id"])
        return updated or record
    return record


def record_mandatory_check_restoration(work_id, record, snapshot, *, root):
    """Persist check restoration separately from delivery/merge acceptance.

    Only the poller's fresh, persisted observation of the original published
    head pair is eligible; a role result is never a passing check.
    """
    from cascade.feature.repair import feature_repair_actions
    from cascade.review import review_record_for_feature
    from cascade.task.action_recovery import _actions, _read_payload, _write_payload
    from cascade.tracking import _current_run_identity
    from cascade.periodic_checks import material_generation, validate_observation

    publication_id = record.get("publication_action_id")
    if not isinstance(publication_id, str) or not isinstance(record.get("periodic_check"), Mapping):
        return None
    try:
        common = validate_observation(record["periodic_check"])
    except (TypeError, ValueError):
        return None
    if datetime.fromisoformat(common["fresh_until"]) <= datetime.now(timezone.utc):
        return None
    with task_lifecycle_lock(root=root):
        current = review_record_for_feature(work_id, root=root)
        # Mapping equality treats 1 and True as the same value. Fence the
        # typed result facts as well as the registry revision.
        if current is None or current != record:
            return None
        if material_generation(current.get("required_check_results")) != material_generation(record.get("required_check_results")):
            return None
        payload = _read_payload(root)
        actions = _actions(payload)
        action = actions.get(publication_id)
        if not action:
            return None
        if work_id.startswith("feat_"):
            latest = feature_repair_actions(work_id, root=root)
            if not latest or max(latest, key=lambda a: a.get("generation", 0)).get("action_id") != publication_id:
                return None
            proof = record.get("exact_candidate_proof")
            if record.get("current_generation") != action.get("generation") or not isinstance(proof, Mapping):
                return None
            from cascade.review_validation import ExactValidationMaterial, match_review_validation_receipt
            identity = proof.get("identity")
            fingerprint = proof.get("fingerprint")
            if not isinstance(identity, dict) or not isinstance(fingerprint, str):
                return None
            candidate = identity.get("candidate") or {}
            if (candidate.get("source_sha") != record.get("source_head")
                or candidate.get("target_sha") != record.get("target_head")
                or (identity.get("review") or {}).get("action_id") != publication_id
                or proof.get("incident_id") != action.get("incident_budget_id")):
                return None
            state, validator = match_review_validation_receipt(
                str(proof["incident_id"]), ExactValidationMaterial(identity, fingerprint), root=root,
            )
            if state != "matching_green" or not validator or validator.get("operation_id") != proof.get("operation_id"):
                return None
            request = (action.get("request_evidence") or {}).get("check_request")
        else:
            request = ((action.get("recovery") or {}).get("evidence") or {}).get("check_request")
            if action.get("recovery_state") != "completed" and (
                ((action.get("attempts") or [{}])[-1].get("completion_metadata") or {}).get("reason") != "publication_owner_exited"
            ):
                return None
        if not isinstance(request, Mapping):
            return None
        runs = request.get("mandatory_runs")
        original_policy = request.get("policy")
        original = request.get("review")
        if (not isinstance(runs, Mapping) or not runs or not isinstance(original, Mapping)
                or not isinstance(original_policy, Mapping) or not original_policy):
            return None
        source, target = record.get("source_head"), record.get("target_head")
        policy = snapshot.get("required_check_policy") or {}
        results = snapshot.get("required_check_results") or {}
        persisted = record.get("required_check_results")
        persisted_policy = record.get("required_check_policy")
        if not all(isinstance(fact, Mapping) for fact in (policy, results, persisted, persisted_policy)):
            return None
        rows = results.get("checks")
        stored_rows = persisted.get("checks")
        reason = "wait_for_fresh_mandatory_runs"
        restored = False
        if (
            snapshot.get("state") not in {"open", "opened"}
            or snapshot.get("url") != record.get("url") or record.get("url") != original.get("url")
            or snapshot.get("source_branch") != original.get("source_branch")
            or snapshot.get("target_branch") != original.get("target_branch")
            or snapshot.get("source_revision") != source or source == original.get("source_head")
            or snapshot.get("target_revision") != target or target != original.get("target_head")
        ):
            reason = "refresh_exact_published_review_pair"
        elif (common["outcome"] == "unavailable" or policy.get("available") is not True or results.get("available") is not True
              or policy.get("forge_policy") not in ("known_required", "known_empty")
              or not isinstance(rows, Mapping) or not isinstance(stored_rows, Mapping)
              or not isinstance(policy.get("required"), list) or not isinstance(persisted_policy.get("required"), list)
              or persisted.get("available") is not True or persisted_policy.get("available") is not True
              or any(fact.get("source_head") != source or fact.get("target_head") != target
                     for fact in (persisted, persisted_policy))
              or policy.get("source_head") != source or policy.get("target_head") != target
              or results.get("source_head") != source or results.get("target_head") != target):
            reason = "refresh_current_mandatory_policy_and_runs"
        elif any(
            evidence.get(key, {} if key == "producer_constraints" else None) != value
            for evidence in (policy, persisted_policy)
            for key, value in original_policy.items()
        ):
            reason = "refresh_changed_mandatory_policy"
        else:
            restored = True
            for name, prior in runs.items():
                row = rows.get(name) or {}
                if not isinstance(row, Mapping) or not isinstance(prior, Mapping):
                    restored = False
                    break
                identity = row.get("identity") or {}
                prior_identity = prior.get("identity") or {}
                producer_keys = ("name", "producer", "producer_id", "stage")
                stored = stored_rows.get(name)
                if (not isinstance(stored, Mapping) or not isinstance(prior_identity, Mapping)
                    or row.get("actual_pass") is not True or stored.get("actual_pass") is not True
                    or any(row.get(k) != stored.get(k) for k in ("generation", "identity", "status", "source_head", "binding"))
                    or name not in policy["required"] or name not in persisted_policy["required"]
                    or row.get("source_head") != source
                    or not _current_run_identity(name, row, row.get("generation"))
                    or not _current_run_identity(name, prior, prior.get("generation"))
                    or any(identity.get(k) != prior_identity.get(k) for k in producer_keys)
                    or row.get("generation") == prior.get("generation")
                    or row.get("status") != "success"):
                    restored = False
                    reason = "wait_for_fresh_passing_original_mandatory_run"
                    break
            if restored:
                reason = "original_mandatory_checks_restored"
        receipt = {
            "actual_pass": restored,
            "restored": restored, "reason": reason, "next_prerequisite": None if restored else reason,
            "source_head": source, "target_head": target,
            "check_generation": record["periodic_check"]["material_generation"],
            "original_generation": request["dedup_key"],
            "delivery_verified": False,
        }
        if action.get("check_restoration") != receipt:
            action["check_restoration"] = receipt
            actions[publication_id] = action
            payload["actions"] = actions
            _write_payload(root, payload)
        return receipt


def record_team_delivery_restoration(root, action, *, deadline=None):
    """Independently prove the original obligation, never a role's report.

    Caller holds the lifecycle lock. Restoration requires the original
    consumed inquiry and evidence bound to its exact obligation.
    """
    from cascade.watchdog.team_delivery import _PLANNING_GATE, _git, _queue, _observe, _inquiry_copies
    from cascade.task.action_recovery import _actions, _read_payload, _write_payload, _refresh_incident
    from cascade.workspace.kickoff import _graph_state, _queue_offset, graph_turn_owner_is_live
    from cascade.board.context import get_project_context
    from cascade.workspace.types import ProjectContext
    from cascade.workspace.reconciliation import validate_reconciliation_closeout

    evidence = action["recovery"]["evidence"]["obligation_evidence"]
    owner = evidence["owner_id"]
    planning = evidence.get("obligation") == _PLANNING_GATE
    reason = "original_obligation_pending"
    verified = False
    sign_offs = None
    if not graph_turn_owner_is_live(owner):
        try:
            data, rows = _queue(root, owner)
            if planning:
                checkpoint = root / ".cascade" / "checkpoints" / f"{owner}.sqlite"
                if checkpoint.is_symlink() or not checkpoint.is_file():
                    raise ValueError("checkpoint_unavailable")
                state = _graph_state(owner, evidence["tier"], root=root, feature_id=None)
                cursor = (state or {}).get("last_queue_offset")
                if type(cursor) is not int:
                    raise ValueError("queue_cursor_unavailable")
            else:
                cursor = _queue_offset(owner, evidence["tier"], root=root, feature_id=None)
            routed = _inquiry_copies(data, rows, action)
            handoffs = evidence.get("handoffs", []) if planning else evidence["handoffs"]
            consumed = (
                bool(routed) and routed[0][1] <= cursor <= len(data)
                and (not planning or any(end == cursor for _, end, _ in rows))
                and all(end <= cursor and hashlib.sha256(data[start:end]).hexdigest() == digest
                        for _, start, end, digest in handoffs)
            )
            if not consumed:
                reason = "original_handoff_or_request_not_consumed"
            else:
                outcome, observed_gate, facts = _observe(root, owner, action=action, postcheck=True, deadline=deadline)
            if consumed and planning:
                identity = ("owner_id", "owner_path", "tier", "branch", "plan_revision", "architecture_unit")
                if outcome == "unavailable":
                    reason = "original_obligation_evidence_unavailable"
                elif all(facts.get(key) == evidence[key] for key in identity):
                    current = facts.get("sign_offs", {})
                    if (observed_gate in {"human_plan_approval_pending", "original_plan_approval_proven"}
                            and len(current) == 2 and current.get(evidence["role"])
                            and all(current.get(role) == snapshot for role, snapshot in evidence["sign_offs"].items())):
                        _git(root / evidence["owner_path"], "merge-base", "--is-ancestor",
                             evidence["head"], facts["head"], deadline=deadline)
                        sign_offs = current
                        verified = True
                        reason = "exact_epic_role_receipt_proven"
                else:
                    reason = "original_planning_evidence_changed"
            if (consumed and not planning and outcome == "healthy" and facts.get("head") == evidence["head"]
                    and facts.get("handoffs") == handoffs):
                # Even a healthy later delivery view is not an architecture
                # receipt for the original implementation head.
                project = get_project_context() or ProjectContext.colocated(root)
                validate_reconciliation_closeout(
                    project, owner, evidence["tier"], implementation_revision=evidence["head"],
                )
                verified = True
                reason = "exact_closeout_receipt_and_handoffs_proven"
        except Exception:
            # Canonical evidence missing/malformed, not a passing result.
            reason = "original_obligation_evidence_unavailable"
    receipt = {"verified": verified, "reason": reason, "delivery_verified": False,
               "original_generation": action["recovery"]["evidence"]["team_check_request"]["dedup_key"]}
    if sign_offs:
        receipt["evidence_snapshot_id"] = sign_offs[evidence["role"]]
        receipt["sign_offs"] = sign_offs
    payload = _read_payload(root)
    actions = _actions(payload)
    current = actions.get(action["action_id"])
    if current != action or current.get("check_restoration") == receipt:
        return
    current["check_restoration"] = receipt
    if verified:
        current["recovery_state"] = "completed"
        _refresh_incident(current)
    actions[action["action_id"]] = current
    payload["actions"] = actions
    _write_payload(root, payload)
