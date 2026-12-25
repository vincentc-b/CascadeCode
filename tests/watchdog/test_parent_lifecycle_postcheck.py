import json
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from cascade.watchdog.incident_postcheck import (
    reconcile_open_review_repair,
    reconcile_parent_lifecycle_incident,
)
from cascade.watchdog.incidents import incident_record
from cascade.watchdog.reservations import verify_incident_postcheck


GENERATION = "sha256:" + "4" * 64
STAMP = datetime(2026, 11, 24, tzinfo=timezone.utc)


def _contract(*, outcome: str = "deferred") -> dict:
    value = incident_record(
        work_id="task_001",
        tier="task",
        accountable_owner="feature_team:feat_001",
        failure_class="parent_lifecycle_mismatch",
        generation=GENERATION,
        evidence={
            "feature_id": "feat_001",
            "reason": "unresolved_recovery_reference",
            "parent_lifecycle_evidence": {
                "parent": {"epic_id": "epic_001"},
                "tested_heads": {
                    "validation": {
                        "task_id": "task_001",
                        "deliverable_sha": "source",
                        "feature_base_sha": "target",
                    }
                },
            },
        },
        selected_capability="feature_repair",
        result={
            "adapter_result": {
                "action_id": "feature_repair:feat_001:one",
                "generation": 2,
                "phase": "retirement_pending",
                "executed": True,
            }
        },
        outcome=outcome,  # type: ignore[arg-type]
        now=STAMP,
    )
    return value


def _write_incident(root: Path, incident: dict) -> None:
    path = root / ".cascade" / "executions.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "version": 3,
                "actions": {
                    "reservation": {
                        "action_id": "reservation",
                        "recovery_state": "retryable",
                        "incident": incident,
                    }
                },
            }
        ),
        encoding="utf-8",
    )


def test_exact_postcheck_is_the_only_path_to_verified_history(tmp_path: Path) -> None:
    _write_incident(tmp_path, _contract())

    assert verify_incident_postcheck(
        "task_001",
        "parent_lifecycle_mismatch",
        GENERATION,
        {
            "verified": True,
            "verified_at": STAMP.isoformat(),
            "reason": "all_generation_obligations_proven",
        },
        root=tmp_path,
        now=STAMP,
    )

    payload = json.loads((tmp_path / ".cascade" / "executions.json").read_text())
    row = payload["actions"]["reservation"]
    assert row["incident"]["outcome"] == "success"
    assert row["incident"]["result"]["postcheck"]["verified"] is True
    assert [receipt["stage"] for receipt in row["incident"]["stage_receipts"]] == [
        "verifying",
        "resolved",
    ]
    assert row["incident"]["stage_receipts"][-1]["verification_reference"] == GENERATION
    assert row["incident_history"][-1]["outcome"] == "deferred"
    assert row["recovery_state"] == "completed"
    assert not verify_incident_postcheck(
        "task_001",
        "parent_lifecycle_mismatch",
        "sha256:" + "5" * 64,
        {"verified": True},
        root=tmp_path,
    )


def test_repeated_and_restarted_postcheck_does_not_reexecute_same_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cascade.watchdog.audit_recovery import AuditRecoveryWorker

    calls: list[str] = []
    monkeypatch.setattr(
        "cascade.watchdog.incident_postcheck.reconcile_parent_lifecycle_incident",
        lambda *_args, **_kwargs: {"verified": False, "reason": "review_pending"},
    )
    monkeypatch.setattr(
        "cascade.watchdog.audit_recovery.dispatch_audit_recovery",
        lambda *_args, **_kwargs: calls.append("executed") or True,
    )
    request = (
        {
            "work_id": "task_001",
            "authoritative_generation": GENERATION,
            "postcheck_generation": GENERATION,
            "failure_class": "parent_lifecycle_mismatch",
        },
    )
    for _restart in range(2):
        worker = AuditRecoveryWorker(tmp_path)
        worker.submit(request)
        worker._pending.join()
        worker.stop(timeout=2)

    assert calls == []


@pytest.mark.parametrize(
    ("changed", "reason"),
    [
        ("none", "all_generation_obligations_proven"),
        ("review", "pending:review_generation_accepted"),
        ("runtime", "pending:loaded_runtime_current"),
        ("lease", "pending:execution_lease_retired"),
        ("feature_worktree", "pending:feature_worktree_retired"),
    ],
)
def test_postcheck_fails_closed_when_a_relevant_fact_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    changed: str,
    reason: str,
) -> None:
    import cascade.watchdog.incident_postcheck as subject
    from cascade.epic.wiring import load_epic_tools

    # The lazy Epic registry reloads tool modules on first use. Seed it
    # before replacing merged_board so a reload cannot retain this test's
    # synthetic board in the minting module after monkeypatch teardown.
    load_epic_tools()
    incident = _contract()
    monkeypatch.setattr(subject, "_incident", lambda *_args: incident)
    monkeypatch.setattr(
        subject, "verify_incident_postcheck", lambda *_args, **_kwargs: True
    )
    monkeypatch.setattr(subject, "task_lifecycle_lock", lambda **_kwargs: nullcontext())
    monkeypatch.setattr(
        subject,
        "load_action",
        lambda *_args, **_kwargs: {
            "recovery_state": "completed",
            "metadata": {
                "final_validation": incident["evidence"]["parent_lifecycle_evidence"][
                    "tested_heads"
                ]["validation"]
            },
        },
    )

    def completed(work_id: str) -> SimpleNamespace:
        return SimpleNamespace(
            id=work_id,
            status="completed",
            path=tmp_path / "docs" / "tasks" / "3_completed" / f"{work_id}.md",
        )

    board = SimpleNamespace(
        by_id={"task_001": completed("task_001"), "feat_001": completed("feat_001")}
    )
    monkeypatch.setattr(
        "cascade.workspace.integration_worktree.merged_board", lambda *_args: board
    )
    monkeypatch.setattr(
        "cascade.workspace.integration_worktree.resolve_mutation_owner",
        lambda *_args, **_kwargs: tmp_path,
    )
    monkeypatch.setattr(
        "cascade.workspace.integration_worktree.get_integration_worktree",
        lambda _root, kind, _work_id: (
            object() if changed == "feature_worktree" and kind == "feature" else None
        ),
    )
    monkeypatch.setattr(
        "cascade.feature.repair.feature_repair_actions",
        lambda *_args, **_kwargs: [
            {
                "action_id": "feature_repair:feat_001:one",
                "generation": 2,
                "phase": "verified",
            }
        ],
    )
    monkeypatch.setattr(
        "cascade.review.review_record_for_feature",
        lambda *_args, **_kwargs: {
            "current_generation": 3 if changed == "review" else 2,
            "generation": 2,
            "closed": True,
            "reconciliation_status": "accepted",
            "source_head": "source",
            "target_head": "target",
            "accepted_source_head": "source",
            "accepted_target_head": "target",
            "accepted_merge_sha": "merge",
        },
    )
    monkeypatch.setattr(
        "cascade.task.execution.execution_lease_is_live",
        lambda *_args, **_kwargs: changed == "lease",
    )
    monkeypatch.setattr(
        "cascade.workspace.supervisor_status.read_supervisor_status",
        lambda *_args, **_kwargs: {
            "runtime_identity": {"authority_manifest_id": "authority"}
        },
    )
    monkeypatch.setattr(
        "cascade.workspace.runtime_identity.verify_current_loaded_runtime_identity",
        lambda *_args, **_kwargs: {
            "state": "refused" if changed == "runtime" else "current",
            "reason": "stale process" if changed == "runtime" else None,
            "identity": None,
        },
    )

    result = reconcile_parent_lifecycle_incident(
        "task_001", GENERATION, root=tmp_path, now=STAMP
    )

    assert result["verified"] is (changed == "none")
    assert result["reason"] == reason


def test_open_review_postcheck_marks_only_exact_current_green_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.watchdog.incident_postcheck as subject

    action = {
        "kind": "feature_repair",
        "repair_route": "open_review",
        "action_id": "feature_repair:feat_001:one",
        "feature_id": "feat_001",
        "epic_id": "epic_001",
        "generation": 2,
        "phase": "retirement_pending",
        "review_url": "https://example.test/pulls/7",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "claim_id": "claim-1",
        "incident_budget_id": "budget-1",
        "reserved_task_id": "task_002",
        "final_validation": {"deliverable_sha": "corrected"},
    }
    record = {
        "url": action["review_url"],
        "forge": "github",
        "number": "7",
        "source_branch": action["source_ref"],
        "target_branch": action["target_ref"],
        "source_head": "corrected",
        "target_head": "target",
        "current_generation": 2,
        "generation": 2,
        "action_id": action["action_id"],
        "publication_action_id": action["action_id"],
        "closed": True,
        "reconciliation_status": "accepted",
        "accepted_source_head": "corrected",
        "accepted_target_head": "target",
        "accepted_merge_sha": "merge",
        # Cached green evidence must not authorize closeout; the postcheck uses
        # only the fresh normalized forge snapshot below.
        "required_check_policy": {"available": False},
        "required_check_results": {"available": False},
    }
    monkeypatch.setattr(subject, "task_lifecycle_lock", lambda **_kwargs: nullcontext())
    monkeypatch.setattr(subject, "_repair_owner_and_claim_current", lambda *_args: True)
    monkeypatch.setattr(
        "cascade.feature.repair.feature_repair_actions",
        lambda *_args, **_kwargs: [action],
    )
    monkeypatch.setattr(
        "cascade.feature.repair.mark_feature_repair_verified",
        lambda _feature_id, _generation, *, postcheck, root: (
            action.update(phase="verified", verification_postcheck=dict(postcheck))
            is None
        ),
    )
    monkeypatch.setattr(
        "cascade.review.review_record_for_feature",
        lambda *_args, **_kwargs: record,
    )
    forge_calls: list[str] = []
    merge_generation = 23
    monkeypatch.setattr(
        "cascade.tracking.merge_request_snapshot",
        lambda *_args, **_kwargs: (
            forge_calls.append("read")
            or {
                "state": "merged",
                "url": action["review_url"],
                "source_branch": action["source_ref"],
                "target_branch": action["target_ref"],
                "source_revision": "corrected",
                "target_revision": "merged-target",
                "merge_sha": "merge",
                "required_check_policy": {
                    "available": True,
                    "source_head": "corrected",
                    "target_head": "merged-target",
                    "required": ["tests"],
                },
                "required_check_results": {
                    "available": True,
                    "source_head": "corrected",
                    "target_head": "merged-target",
                    "statuses": {"tests": "success"},
                    "checks": {
                        "tests": {
                            "status": "success",
                            "source_head": "corrected",
                            "generation": 22,
                        }
                    },
                },
                "post_merge_ci": {
                    "state": "green",
                    "merge_sha": "merge",
                    "observed_target_sha": "merged-target",
                    "required_check_policy": {
                        "available": True,
                        "source_head": "merge",
                        "target_head": "merged-target",
                        "required": ["tests"],
                    },
                    "required_check_results": {
                        "available": True,
                        "source_head": "merge",
                        "target_head": "merged-target",
                        "statuses": {"tests": "success"},
                        "checks": {
                            "tests": {
                                "status": "success",
                                "source_head": "merge",
                                "generation": merge_generation,
                            }
                        },
                    },
                },
            }
        ),
    )
    git_calls: list[list[str]] = []
    monkeypatch.setattr(
        subject.subprocess,
        "run",
        lambda args, **_kwargs: (
            git_calls.append(args)
            or SimpleNamespace(
                returncode=0,
                stdout="merged-target\n" if args[1] == "rev-parse" else "",
            )
        ),
    )

    verified = reconcile_open_review_repair("feat_001", root=tmp_path, now=STAMP)
    replay = reconcile_open_review_repair("feat_001", root=tmp_path, now=STAMP)

    assert verified["verified"] is True
    assert verified["repair_generation"] == 2
    assert verified["checked_source_head"] == "corrected"
    assert action["phase"] == "verified"
    assert replay["verified"] is True
    assert replay["repair_action_id"] == verified["repair_action_id"]
    assert replay["required_check_results"] == verified["required_check_results"]
    assert forge_calls == ["read", "read"]
    assert len(git_calls) == 8

    # A verifier change between observation and the locked re-read fences
    # even an otherwise identical green replay.
    with monkeypatch.context() as changed:
        versions = iter(([action], [{**action, "reserved_verifier_task_id": "task_003"}]))
        changed.setattr("cascade.feature.repair.feature_repair_actions",
                        lambda *_a, **_k: next(versions))
        refused = reconcile_open_review_repair("feat_001", root=tmp_path, now=STAMP)
        assert refused["reason"] == "repair_generation_changed"
        assert refused["verified"] is False

    # A cached verified repair must not survive a missing exact-merge generation.
    merge_generation = None
    stale = reconcile_open_review_repair("feat_001", root=tmp_path, now=STAMP)
    assert stale["verified"] is False
    assert stale["reason"] == "required_checks_not_green"
    assert action["phase"] == "verified"

    # Restart must not fall back to the older verified action when a newer
    # generation is blocked or superseded.
    newer = dict(action, generation=3, phase="blocked_owner")
    monkeypatch.setattr("cascade.feature.repair.feature_repair_actions",
                        lambda *_a, **_k: [action, newer])
    pending = reconcile_open_review_repair("feat_001", root=tmp_path, now=STAMP)
    assert pending["verified"] is False
    assert pending["reason"] == "repair_generation_not_actionable"


def test_open_review_postcheck_retains_generation_when_check_policy_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    action = {
        "repair_route": "open_review",
        "action_id": "feature_repair:feat_001:one",
        "feature_id": "feat_001",
        "generation": 2,
        "phase": "retirement_pending",
        "review_url": "https://example.test/pulls/7",
        "review_forge": "github",
        "source_ref": "feat/feat_001",
        "target_ref": "epic/epic_001",
        "claim_id": "claim-1",
        "incident_budget_id": "budget-1",
    }
    record = {
        "url": action["review_url"],
        "forge": "github",
        "source_branch": action["source_ref"],
        "target_branch": action["target_ref"],
        "source_head": "corrected",
        "current_generation": 2,
        "generation": 2,
        "action_id": action["action_id"],
        "publication_action_id": action["action_id"],
    }
    monkeypatch.setattr(
        "cascade.feature.repair.feature_repair_actions",
        lambda *_args, **_kwargs: [action],
    )
    monkeypatch.setattr(
        "cascade.review.review_record_for_feature",
        lambda *_args, **_kwargs: record,
    )
    monkeypatch.setattr(
        "cascade.tracking.merge_request_snapshot",
        lambda *_args, **_kwargs: {
            "state": "merged",
            "url": action["review_url"],
            "source_branch": action["source_ref"],
            "target_branch": action["target_ref"],
            "source_revision": "corrected",
            "target_revision": "target",
            "required_check_policy": {"available": False},
        },
    )

    pending = reconcile_open_review_repair("feat_001", root=tmp_path)

    assert pending == {
        "verified": False,
        "verified_at": None,
        "reason": "required_check_policy_unavailable",
        "next_prerequisite": "refresh_required_check_policy",
    }
    assert action["phase"] == "retirement_pending"
    assert action["claim_id"] == "claim-1"
    assert action["incident_budget_id"] == "budget-1"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("policy_target", "required_check_policy_stale"),
        ("result_source", "required_check_results_stale"),
        ("red", "required_checks_not_green"),
        ("boolean_generation", "required_checks_not_green"),
    ],
)
def test_required_checks_refuse_changed_policy_or_old_head(
    change: str, reason: str
) -> None:
    from cascade.watchdog.incident_postcheck import _required_checks

    snapshot = {
        "required_check_policy": {
            "available": True,
            "source_head": "current-source",
            "target_head": "current-target",
            "required": ["tests"],
        },
        "required_check_results": {
            "available": True,
            "source_head": "current-source",
            "target_head": "current-target",
            "statuses": {"tests": "success"},
            "checks": {
                "tests": {
                    "status": "success",
                    "source_head": "current-source",
                    "generation": 10,
                }
            },
        },
    }
    if change == "policy_target":
        snapshot["required_check_policy"]["target_head"] = "old-target"
    elif change == "result_source":
        snapshot["required_check_results"]["source_head"] = "old-source"
    elif change == "boolean_generation":
        snapshot["required_check_results"]["checks"]["tests"]["generation"] = True
    else:
        snapshot["required_check_results"]["statuses"]["tests"] = "failure"
        snapshot["required_check_results"]["checks"]["tests"].update(
            status="failure", generation=11
        )

    pending = _required_checks(snapshot, "current-source", "current-target")

    assert pending["verified"] is False
    assert pending["reason"] == reason


def test_required_checks_accept_pipeline_generation_and_confirmed_empty_policy() -> (
    None
):
    from cascade.watchdog.incident_postcheck import _required_checks

    pipeline = {
        "required_check_policy": {
            "available": True,
            "source_head": "source",
            "target_head": "target",
            "required": ["pipeline"],
        },
        "required_check_results": {
            "available": True,
            "source_head": "source",
            "target_head": "target",
            "statuses": {"pipeline": "success"},
            "checks": {
                "pipeline": {
                    "status": "success",
                    "source_head": "source",
                    "generation": {"pipeline_id": 12, "job_id": 34},
                }
            },
        },
    }
    assert _required_checks(pipeline, "source", "target")["verified"] is True
    pipeline["required_check_policy"].update(required=[], confirmed_empty=True)
    pipeline["required_check_results"].update(statuses={}, checks={})
    assert _required_checks(pipeline, "source", "target")["verified"] is True


def test_original_external_review_postcheck_rechecks_exact_merge_ci(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.watchdog.incident_postcheck as subject

    record = {
        "url": "https://example.test/pulls/7",
        "number": "7",
        "forge": "github",
        "source_branch": "feat/feat_001",
        "target_branch": "epic/epic_001",
        "current_generation": 0,
        "closed": True,
        "reconciliation_status": "accepted",
        "accepted_source_head": "external-source",
        "accepted_merge_sha": "merge",
        "external_source_observations": [{"evidence_digest": "proof"}],
    }
    snapshot = {
        "state": "merged",
        "review_feedback": {
            "available": True,
            "approval_state": "approved",
            "approval_source_head": "external-source",
        },
        "post_merge_ci": {
            "state": "green",
            "merge_sha": "merge",
            "observed_target_sha": "target",
        },
    }
    monkeypatch.setattr(
        "cascade.review.review_record_for_feature",
        lambda *_args, **_kwargs: record,
    )
    monkeypatch.setattr(
        "cascade.tracking.merge_request_snapshot",
        lambda *_args, **_kwargs: snapshot,
    )
    from cascade.review import _actual_accepted_merge_identity

    source = "a" * 40
    identity = dict(url=record["url"], source_branch=record["source_branch"],
                    target_branch=record["target_branch"], source_revision=source,
                    target_revision="b" * 40, merge_sha="c" * 40)
    pinned = {**record, "source_head": source}
    assert _actual_accepted_merge_identity(pinned, {**snapshot, **identity}, root=tmp_path)
    for field in ("url", "source_branch", "target_branch", "source_revision"):
        changed = {**snapshot, **identity, field: "d" * 40}
        assert _actual_accepted_merge_identity(pinned, changed, root=tmp_path) is None

    monkeypatch.setattr(
        "cascade.review._actual_accepted_merge_identity",
        lambda *_args, **_kwargs: {
            "review_url": record["url"],
            "source_revision": "external-source",
            "merge_sha": "merge",
            "observed_target_head": "target",
            "first_parent_sha": "parent",
            "tree_sha": "tree",
            "external_source_evidence_digest": "proof",
        },
    )
    monkeypatch.setattr(
        "cascade.review.matching_exact_result_receipt",
        lambda *_args, **_kwargs: {},
    )
    monkeypatch.setattr(subject, "_intended_target_contains", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(subject, "_acceptance_policy_prerequisite", lambda *_args: None)

    verified = subject._recheck_original_review_acceptance("feat_001", tmp_path)
    assert verified["verified"] is True
    assert verified["reason"] == "accepted_original_review_proven"

    def refusal():
        result = subject._recheck_original_review_acceptance("feat_001", tmp_path)
        assert result["verified"] is False
        return result["reason"]

    with monkeypatch.context() as patch:
        patch.delitem(snapshot, "review_feedback")
        assert refusal() == "approval_revision_stale"
    with monkeypatch.context() as patch:
        patch.setattr(subject, "_intended_target_contains", lambda *a, **kw: False)
        assert refusal() == "intended_target_not_integrated"
    with monkeypatch.context() as patch:
        patch.delitem(snapshot, "post_merge_ci")
        assert refusal() == "post_merge_evidence_stale"
    for field in ("merge_sha", "observed_target_sha"):
        with monkeypatch.context() as patch:
            patch.setitem(snapshot["post_merge_ci"], field, "stale")
            assert refusal() == "post_merge_evidence_stale"

    snapshot["review_feedback"]["approval_source_head"] = "stale-source"
    stale = subject._recheck_original_review_acceptance("feat_001", tmp_path)
    assert stale["verified"] is False
    assert stale["reason"] == "approval_revision_stale"
    snapshot["review_feedback"]["approval_source_head"] = "external-source"
    snapshot["post_merge_ci"] = {
        **snapshot["post_merge_ci"],
        "state": "red",
    }
    refused = subject._recheck_original_review_acceptance("feat_001", tmp_path)
    assert refused["verified"] is False
    assert refused["reason"] == "post_merge_checks_red"


def test_original_external_review_acceptance_requires_current_plan_and_architecture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import cascade.watchdog.incident_postcheck as subject
    from cascade.workspace.architecture_review import ArchitectureProposalError

    feature = SimpleNamespace(
        id="feat_001", parent="epic_001", approved_at=STAMP
    )
    monkeypatch.setattr(
        "cascade.workspace.doc_root.read_doc_resolved",
        lambda *_args, **_kwargs: SimpleNamespace(meta=feature),
    )
    monkeypatch.setattr(
        "cascade.feature.readiness_evidence.approval_evidence",
        lambda *_args, **_kwargs: ("stale", "old-plan"),
    )

    stale = subject._acceptance_policy_prerequisite(
        "feat_001", tmp_path, {"merge_sha": "a" * 40}
    )
    assert stale == {
        "verified": False,
        "verified_at": None,
        "reason": "approval_evidence_stale",
        "next_prerequisite": "refresh_exact_revision_approval",
    }

    monkeypatch.setattr(
        "cascade.feature.readiness_evidence.approval_evidence",
        lambda *_args, **_kwargs: ("current", "current-plan"),
    )
    monkeypatch.setattr(
        "cascade.lifecycle_review_gate.require_lifecycle_review_gate",
        lambda *_args, **_kwargs: SimpleNamespace(rollout_version=1),
    )

    def stale_architecture(*_args, **_kwargs) -> None:
        raise ArchitectureProposalError(
            "review_required", "accept the architecture at the delivered merge"
        )

    monkeypatch.setattr(
        "cascade.lifecycle_review_gate.require_published_delivery_architecture",
        stale_architecture,
    )
    pending = subject._acceptance_policy_prerequisite(
        "feat_001", tmp_path, {"merge_sha": "a" * 40}
    )
    assert pending == {
        "verified": False,
        "verified_at": None,
        "reason": "review_required",
        "next_prerequisite": "accept_current_architecture_tuple",
    }
    monkeypatch.setattr(
        "cascade.lifecycle_review_gate.require_lifecycle_review_gate",
        lambda *_args, **_kwargs: SimpleNamespace(rollout_version=0),
    )
    assert subject._acceptance_policy_prerequisite(
        "feat_001", tmp_path, {"merge_sha": "a" * 40}
    ) is None


def test_superseded_unexecuted_joins_original_review_postcheck(tmp_path, monkeypatch):
    import cascade.watchdog.incident_postcheck as subject
    monkeypatch.setattr("cascade.feature.repair.feature_repair_actions", lambda *_a, **_k: [
        {"repair_route": "open_review", "phase": "superseded_unexecuted", "generation": 1},
    ])
    proof = {"verified": True, "reason": "accepted_original_review_proven"}
    monkeypatch.setattr(subject, "_recheck_original_review_acceptance", lambda *_a, **_k: proof)
    assert reconcile_open_review_repair("feat_001", root=tmp_path) == proof
