"""JSON-friendly shapes for board API responses.

GET /api/doc/{id} returns::

    {
        "meta": { ... WorkMeta fields ... },
        "body": "<markdown body>",
        "sha": "<commit sha or null>"
    }

Dates are ISO-8601 strings; paths are repo-relative or absolute posix strings.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
import math
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cascade.amendments.types import Amendment
from cascade.board.paths import legal_folder
from cascade.board.types import BoardIndex, WorkDoc, WorkMeta
from cascade.comments.types import Comment
from cascade.feature.briefing import BriefingPack
from cascade.watchdog.types import DispatchResult, Event
from cascade.workspace.integration_worktree import IntegrationWorktree
from cascade.agent.capability_contract import role_scope
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryFailure,
    ProviderInventoryItem,
    ProviderInventoryResult,
    get_provider_inventory,
    project_inventory_freshness,
)
from cascade.agent.discovery.types import (
    DiscoveredModel,
    ProviderCompatibilityEvidence,
    ReasoningCapability,
)
from cascade.agent.providers import ProviderId, ProviderStatus
from cascade.review import (
    EpicReviewSnapshot,
    OpenReview,
    epic_close_documents_staged,
    epic_post_merge_ci_evidence_complete,
    epic_sync_evidence_complete,
    epic_verified_closure_evidence_complete,
)
from cascade.war_room.room_settings import RoomSettings
from cascade.workspace.types import FlightOverlap, FlightReport

if TYPE_CHECKING:
    from cascade.feature.readiness import FeatureReadiness

_COLUMN_FOLDERS = frozenset({"1_backlog", "2_active", "3_completed"})
_TIER_TO_VIEW_KEY = {"epic": "epics", "feature": "features", "task": "tasks"}
_OPEN_FEATURE_STATUS = frozenset({"backlog", "ready_to_plan"})
_BOARD_ATTEMPT_LIMIT = 5
_BOARD_STAGE_DETAIL_LIMIT = 24
_BOARD_DISPATCH_DETAIL_LIMIT = 8
_COHORT_ATTEMPT_LIMIT = 20
_ATTEMPT_FIELDS = frozenset(
    {
        "attempt", "attempt_id", "phase", "outcome", "queued_at",
        "first_queued_at", "started_at", "heartbeat_at", "finished_at",
        "heartbeat_age_seconds", "health", "last_error", "validation_failures",
        "validation_started_at", "last_validation_seconds", "validation_seconds",
        "validation_preflight_seconds", "session_seconds", "merge_wait_started_at",
        "dispatch_wait_started_at", "dispatch_blocker", "merge_blocker",
        "in_flight_turn", "stage_aggregates", "comparison_fingerprint",
        "session_count", "session_tool_calls", "validation_count", "failed_check_count",
        "comparison_fingerprint_source", "comparable",
        "provider_configuration_fingerprint",
        "provider_configuration_fingerprint_source",
    }
)
_STAGE_FIELDS = frozenset(
    {
        "stage", "source", "quality", "overlap_group", "elapsed_seconds",
        "started_at", "finished_at", "reason", "owner", "next_action",
        "fingerprint", "attempt", "attempt_id", "eligible", "observed_at",
    }
)


def _date_iso(value: date) -> str:
    return value.isoformat()


def _path_str(path: Path) -> str:
    return path.as_posix()


def _bounded_stage_projection(
    rows: object, *, limit: int = _BOARD_STAGE_DETAIL_LIMIT
) -> list[dict[str, Any]]:
    """Retain stage coverage plus recent detail without exposing ledger internals."""

    if not isinstance(rows, list):
        return []
    safe = [
        {key: value for key, value in row.items() if key in _STAGE_FIELDS}
        for row in rows
        if isinstance(row, dict)
    ]
    if len(safe) <= limit:
        return safe
    anchors: set[int] = set()
    stages: set[str] = set()
    for index, row in enumerate(safe):
        stage = row.get("stage")
        if isinstance(stage, str) and stage not in stages:
            stages.add(stage)
            anchors.add(index)
    recent = [index for index in range(len(safe)) if index not in anchors]
    keep = anchors | set(recent[-max(0, limit - len(anchors)):])
    return [row for index, row in enumerate(safe) if index in keep]


def project_attempt_evidence(record: object, *, include_history: bool = True) -> dict[str, Any] | None:
    """Allowlist one execution and bound the histories used by the Task board."""

    if not isinstance(record, dict):
        return None
    projected = {key: value for key, value in record.items() if key in _ATTEMPT_FIELDS}
    projected["stage_observations"] = _bounded_stage_projection(
        record.get("stage_observations")
    )
    projected["stage_detail_truncated"] = len(record.get("stage_observations") or []) > len(
        projected["stage_observations"]
    )
    projected["dispatch_observations"] = _bounded_stage_projection(
        record.get("dispatch_observations"), limit=_BOARD_DISPATCH_DETAIL_LIMIT
    )
    projected["dispatch_detail_truncated"] = len(
        record.get("dispatch_observations") or []
    ) > len(projected["dispatch_observations"])
    if include_history:
        # Live review and repair status belong to the current attempt only.
        for field, visible in (
            ("task_review", ("decision", "round", "limit", "replacement_of", "replacement_id",
                             "needs_attention", "unchanged_after_replan", "unchanged_after_feedback",
                             "focused_revision_used", "correction_task_id", "correction_unavailable")),
            ("review_activity", ("started_at", "tests_started_at")),
            ("repair_blocker", ("label", "detail")),
        ):
            value = record.get(field)
            if isinstance(value, dict):
                projected[field] = {key: value[key] for key in visible if key in value}
        if isinstance(record.get("task_review"), dict):
            projected["task_review"]["failure"] = bool(record["task_review"].get("failure"))
        history = record.get("attempt_history")
        projected["attempt_history"] = [
            project_attempt_evidence(item, include_history=False)
            for item in (history[-(_BOARD_ATTEMPT_LIMIT - 1):] if isinstance(history, list) else [])
            if isinstance(item, dict)
        ]
    return projected


def _attempt_seconds(record: dict[str, Any]) -> float | None:
    try:
        start = datetime.fromisoformat(str(record.get("first_queued_at") or record["queued_at"]))
        finish = datetime.fromisoformat(str(record["finished_at"]))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if finish.tzinfo is None:
            finish = finish.replace(tzinfo=timezone.utc)
        elapsed = (finish - start).total_seconds()
        return elapsed if elapsed >= 0 else None
    except (KeyError, TypeError, ValueError):
        return None


def _statistics(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"sample_size": 0, "median_seconds": None, "p95_seconds": None,
                "variance_seconds_squared": None}
    ordered = sorted(values)
    middle = len(ordered) // 2
    median = (
        ordered[middle]
        if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) / 2
    )
    mean = sum(ordered) / len(ordered)
    return {
        "sample_size": len(ordered),
        "median_seconds": round(median, 6),
        "p95_seconds": round(ordered[math.ceil(len(ordered) * 0.95) - 1], 6),
        "variance_seconds_squared": round(
            sum((value - mean) ** 2 for value in ordered) / len(ordered), 6
        ),
    }


def _attempt_rows(record: object) -> list[dict[str, Any]]:
    if not isinstance(record, dict):
        return []
    history = record.get("attempt_history")
    return [
        *([item for item in history if isinstance(item, dict)] if isinstance(history, list) else []),
        record,
    ]


def task_cohort_projection(
    task_ids: list[str], executions: dict[str, dict[str, Any] | None]
) -> dict[str, Any]:
    """Summarize a bounded comparable cohort while retaining excluded evidence."""

    candidates = [
        (task_id, attempt)
        for task_id in task_ids
        for attempt in _attempt_rows(executions.get(task_id))
    ]
    candidates.sort(
        key=lambda item: str(
            item[1].get("finished_at") or item[1].get("heartbeat_at")
            or item[1].get("queued_at") or ""
        ),
        reverse=True,
    )
    candidates = candidates[:_COHORT_ATTEMPT_LIMIT]
    reference_fingerprint = next(
        (
            str(attempt["comparison_fingerprint"])
            for _, attempt in candidates
            if attempt.get("outcome") == "succeeded"
            and attempt.get("phase") == "terminal"
            and attempt.get("comparable") is True
            and attempt.get("comparison_fingerprint_source") == "matched_scenario_v1"
            and _attempt_seconds(attempt) is not None
            and attempt.get("comparison_fingerprint")
        ),
        None,
    )
    evidence: list[dict[str, Any]] = []
    comparable: list[tuple[dict[str, Any], float]] = []
    provider_configuration_counts: dict[str, int] = {}
    missing = incomplete = incomparable = unknown_configuration = 0
    for task_id, attempt in candidates:
        provider_fingerprint = attempt.get("provider_configuration_fingerprint")
        if not provider_fingerprint and attempt.get("comparison_fingerprint_source") == (
            "swe_turn_configuration_v1"
        ):
            provider_fingerprint = attempt.get("comparison_fingerprint")
        if isinstance(provider_fingerprint, str) and provider_fingerprint:
            provider_configuration_counts[provider_fingerprint] = (
                provider_configuration_counts.get(provider_fingerprint, 0) + 1
            )
        elapsed = _attempt_seconds(attempt)
        reason = None
        if attempt.get("outcome") != "succeeded" or attempt.get("phase") != "terminal":
            reason = "incomplete_or_unsuccessful"
            incomplete += 1
        elif elapsed is None:
            reason = "missing_elapsed_time"
            missing += 1
        elif attempt.get("comparable") is False:
            reason = "incomparable_configuration"
            incomparable += 1
        elif (
            not attempt.get("comparison_fingerprint")
            or attempt.get("comparable") is not True
            or attempt.get("comparison_fingerprint_source") != "matched_scenario_v1"
        ):
            reason = "unknown_configuration"
            unknown_configuration += 1
        elif reference_fingerprint is None or (
            attempt.get("comparison_fingerprint") != reference_fingerprint
        ):
            reason = "incomparable_configuration"
            incomparable += 1
        else:
            comparable.append((attempt, elapsed))
        evidence.append(
            {
                "task_id": task_id,
                "attempt": attempt.get("attempt"),
                "attempt_id": attempt.get("attempt_id"),
                "outcome": attempt.get("outcome"),
                "phase": attempt.get("phase"),
                "elapsed_seconds": elapsed,
                "included": reason is None,
                "exclusion_reason": reason,
                "provider_configuration_fingerprint": provider_fingerprint,
            }
        )

    stage_values: dict[str, list[float]] = {}
    stage_quality: dict[str, set[str]] = {}
    stage_overlap: dict[str, set[str]] = {}
    stage_attempts: dict[str, set[str]] = {}
    stage_timed_attempts: dict[str, set[str]] = {}
    stage_retained_counts: dict[str, int] = {}
    stage_observed_counts: dict[str, int] = {}
    stage_truncated_attempts: dict[str, set[str]] = {}
    for attempt, _elapsed in comparable:
        identity = str(attempt.get("attempt_id") or attempt.get("attempt") or "unknown")
        attempt_stage_values: dict[str, list[float]] = {}
        attempt_stage_retained_counts: dict[str, int] = {}
        for row in attempt.get("stage_observations") or []:
            if not isinstance(row, dict) or not isinstance(row.get("stage"), str):
                continue
            stage = row["stage"]
            stage_quality.setdefault(stage, set()).add(str(row.get("quality") or "unknown"))
            stage_overlap.setdefault(stage, set()).add(str(row.get("overlap_group") or "unknown"))
            stage_attempts.setdefault(stage, set()).add(identity)
            stage_retained_counts[stage] = stage_retained_counts.get(stage, 0) + 1
            attempt_stage_retained_counts[stage] = (
                attempt_stage_retained_counts.get(stage, 0) + 1
            )
            elapsed = row.get("elapsed_seconds")
            if isinstance(elapsed, (int, float)) and elapsed >= 0:
                attempt_stage_values.setdefault(stage, []).append(float(elapsed))
                stage_timed_attempts.setdefault(stage, set()).add(identity)
        aggregates = attempt.get("stage_aggregates")
        aggregated_stages: set[str] = set()
        if isinstance(aggregates, dict):
            for stage, aggregate in aggregates.items():
                if not isinstance(stage, str) or not isinstance(aggregate, dict):
                    continue
                aggregated_stages.add(stage)
                observed = int(aggregate.get("observation_count") or 0)
                stage_observed_counts[stage] = stage_observed_counts.get(stage, 0) + observed
                stage_attempts.setdefault(stage, set()).add(identity)
                quality_counts = aggregate.get("quality_counts")
                if isinstance(quality_counts, dict):
                    stage_quality.setdefault(stage, set()).update(
                        str(quality)
                        for quality, count in quality_counts.items()
                        if isinstance(quality, str) and int(count or 0) > 0
                    )
                overlap_groups = aggregate.get("overlap_groups")
                if isinstance(overlap_groups, list):
                    stage_overlap.setdefault(stage, set()).update(
                        str(group) for group in overlap_groups if isinstance(group, str)
                    )
                retained = attempt_stage_retained_counts.get(stage, 0)
                if observed > retained:
                    stage_truncated_attempts.setdefault(stage, set()).add(identity)
        for stage, values in attempt_stage_values.items():
            if stage not in aggregated_stages:
                stage_observed_counts[stage] = stage_observed_counts.get(stage, 0) + len(values)
            ordered = sorted(values)
            middle = len(ordered) // 2
            stage_values.setdefault(stage, []).append(
                ordered[middle]
                if len(ordered) % 2
                else (ordered[middle - 1] + ordered[middle]) / 2
            )
    overlap_stages: dict[str, set[str]] = {}
    for stage, groups in stage_overlap.items():
        for group in groups:
            overlap_stages.setdefault(group, set()).add(stage)
    stages = {
        stage: {
            **_statistics(stage_values.get(stage, [])),
            "attempt_sample_size": len(stage_timed_attempts.get(stage, set())),
            "measure": "per_attempt_observation_median",
            "retained_observation_count": stage_retained_counts.get(stage, 0),
            "observed_observation_count": max(
                stage_retained_counts.get(stage, 0),
                stage_observed_counts.get(stage, 0),
            ),
            "truncated_attempt_count": len(stage_truncated_attempts.get(stage, set())),
            "missing_attempt_count": len(comparable)
            - len(stage_timed_attempts.get(stage, set())),
            "qualities": sorted(stage_quality.get(stage, {"unknown"})),
            "overlap_groups": sorted(stage_overlap.get(stage, {"unknown"})),
            "overlap_warning": any(
                len(overlap_stages.get(group, set())) > 1
                for group in stage_overlap.get(stage, set())
            ),
        }
        for stage in sorted(stage_attempts)
    }
    return {
        **_statistics([elapsed for _, elapsed in comparable]),
        "candidate_count": len(candidates),
        "missing_data_count": missing,
        "incomplete_count": incomplete,
        "incomparable_count": incomparable,
        "unknown_configuration_count": unknown_configuration,
        "comparison_fingerprint": reference_fingerprint,
        "comparison_fingerprint_source": (
            "matched_scenario_v1" if reference_fingerprint is not None else None
        ),
        "provider_configuration_groups": [
            {"fingerprint": fingerprint, "attempt_count": count}
            for fingerprint, count in sorted(provider_configuration_counts.items())
        ],
        "stages": stages,
        "attempts": evidence,
        "truncated": sum(len(_attempt_rows(executions.get(task_id))) for task_id in task_ids)
        > len(candidates),
    }


def attempt_evidence_detail(
    task_id: str, attempt: int, attempt_id: str, *, root: Path
) -> dict[str, Any]:
    """Read one exact attempt without starting work or trusting a stale selector."""

    from cascade.task.execution import ExecutionStoreUnavailable, execution_views

    try:
        record = execution_views({task_id}, root=root).get(task_id)
    except ExecutionStoreUnavailable:
        return {
            "state": "error",
            "task_id": task_id,
            "attempt": attempt,
            "attempt_id": attempt_id,
            "error": "execution_evidence_unavailable",
        }
    if not isinstance(record, dict):
        return {
            "state": "missing", "task_id": task_id, "attempt": attempt,
            "attempt_id": attempt_id, "reason": "task_has_no_attempt_evidence",
        }
    rows = _attempt_rows(record)
    exact = next(
        (
            row for row in rows
            if row.get("attempt") == attempt and row.get("attempt_id") == attempt_id
        ),
        None,
    )
    if exact is not None:
        return {
            "state": "available",
            "task_id": task_id,
            "attempt": attempt,
            "attempt_id": attempt_id,
            "evidence": project_attempt_evidence(exact, include_history=False),
        }
    if any(
        row.get("attempt") == attempt or row.get("attempt_id") == attempt_id
        for row in rows
    ):
        return {
            "state": "stale", "task_id": task_id, "attempt": attempt,
            "attempt_id": attempt_id, "reason": "attempt_identity_mismatch",
        }
    return {
        "state": "missing", "task_id": task_id, "attempt": attempt,
        "attempt_id": attempt_id, "reason": "attempt_not_retained",
    }


def work_meta_to_dict(
    meta: WorkMeta,
    *,
    root: Path | None = None,
    execution: dict[str, Any] | None = None,
    review: dict[str, object] | None = None,
    branch_sync: dict[str, Any] | None = None,
    recovery_incident: dict[str, object] | None = None,
    recovery_progress: dict[str, object] | None = None,
    sidecars_preloaded: bool = False,
    board_snapshot: BoardIndex | None = None,
    delivery_actions: dict[str, dict] | None = None,
    pending_deliveries: set[str] | None = None,
    epic_snapshots: dict[str, EpicReviewSnapshot | None] | None = None,
) -> dict:
    value = {
        "id": meta.id,
        "title": meta.title,
        "tier": meta.tier,
        "status": meta.status,
        "parent": meta.parent,
        "children": list(meta.children),
        "depends_on": list(meta.depends_on),
        "owners": list(meta.owners),
        "skills": [_path_str(p) for p in meta.skills],
        "parent_rev": meta.parent_rev,
        "created": _date_iso(meta.created),
        "updated": _date_iso(meta.updated),
        "path": _path_str(meta.path),
        "monitoring_blockers": [
            {
                "child_id": item.child_id,
                "reason": item.reason,
                "incident_id": item.incident_id,
                "blocked_supervisor": item.blocked_supervisor,
            }
            for item in meta.monitoring_blockers
        ],
    }
    if meta.status in {"cancelling", "cancelled"} and root is not None:
        from cascade.cancellation_feedback import project_cancellation_feedback

        value["cancellation"] = project_cancellation_feedback(meta, root=root)
    if meta.tier == "task" and root is not None:
        if sidecars_preloaded:
            value["execution"] = execution
        else:
            from cascade.task.execution import execution_view

            value["execution"] = execution_view(meta.id, root=root)
        from cascade.task_rollup import pending_task_merges
        from cascade.task.action_recovery import load_action

        action_id = f"{meta.id}:queued_merge"
        delivery_action = (
            delivery_actions.get(action_id)
            if delivery_actions is not None
            else load_action(action_id, root=root)
        )
        pending = (
            pending_deliveries
            if pending_deliveries is not None
            else pending_task_merges(root)
        )
        validation = ((delivery_action or {}).get("metadata") or {}).get(
            "final_validation"
        )
        value["delivery_review"] = {
            "kind": "local_task_delivery",
            "owner": meta.id,
            "supervisor": meta.parent,
            "source_branch": f"task/{meta.id}",
            "target_branch": f"feat/{meta.parent}",
            "validation": validation,
            "queued": meta.id in pending,
            "action": delivery_action,
        }
        # Recovery stays attached to the original action; its contract, rather
        # than broad board state, authorizes any safe retry control.
        if meta.parent and meta.status in {"active", "blocked"}:
            from cascade.feature.recovery import project_task_recovery

            value["recovery"] = project_task_recovery(
                meta, root=root,
                execution=value["execution"] or {}, delivery_actions=delivery_actions,
            )
        else:
            value["recovery"] = None
    if meta.tier == "feature":
        value["approved"] = meta.approved_at is not None
        if meta.approved_at is not None:
            value["approved_at"] = meta.approved_at.isoformat()
    if meta.tier == "epic":
        value["plan_approved"] = meta.plan_approved_at is not None
        if root is not None:
            from cascade.review import epic_review_snapshot, feature_review_view
            from cascade.epic.dependency_status import project_dependency_status

            snapshot = epic_snapshots.get(meta.id) if epic_snapshots is not None else epic_review_snapshot(meta.id, root=root)
            value["implementation_review"] = (
                epic_review_snapshot_to_dict(snapshot) if snapshot is not None else None
            )
            if value["implementation_review"] is not None:
                value["implementation_review"]["recovery"] = (
                    review if sidecars_preloaded else feature_review_view(meta.id, root=root)
                )
            if meta.path.parent.name == "2_active":
                # Software setup approvals are separate from work-item dependency status.
                value["software_dependency_status"] = project_dependency_status(
                    meta.id, root=root, board_snapshot=board_snapshot
                )
        if (
            root is not None
            and meta.plan_approved_at is None
            and meta.path.parent.name == "2_active"
        ):
            from cascade.epic.plan_readiness import (
                compute_epic_plan_readiness,
                project_epic_plan_readiness,
                epic_plan_readiness_to_dict,
            )

            readiness = (
                project_epic_plan_readiness(meta.id, root=root, board=board_snapshot)
                if board_snapshot is not None
                else compute_epic_plan_readiness(meta.id, root=root)
            )
            if readiness is not None:
                value["plan_readiness"] = epic_plan_readiness_to_dict(readiness)
    if meta.tier == "feature" and root is not None:
        if sidecars_preloaded:
            value["review"] = review
        else:
            from cascade.review import feature_review_views

            value["review"] = feature_review_views(
                [meta.id], root=root, board_snapshot=board_snapshot
            )[meta.id]
        from cascade.stacked_dispatch import feature_stacked_dispatch_view

        stacked = feature_stacked_dispatch_view(meta.id, root=root)
        if stacked is not None:
            value["stacked_dispatch"] = stacked
    if branch_sync is not None:
        value["branch_sync"] = branch_sync
    value["recovery_incident"] = recovery_incident
    value["recovery_progress"] = recovery_progress
    return value


def _provider_selection(meta: WorkMeta) -> dict[str, object]:
    """Project saved choices without credentials or provider errors."""
    return {
        "provider": meta.provider,
        "models": dict(meta.models or {}),
        "reasoning": dict(meta.reasoning or {}),
        "flex_mode": meta.flex_mode,
    }


def _provider_recovery_view(
    meta: WorkMeta,
    *,
    root: Path,
    return_to_backlog: dict[str, object] | None = None,
    inventory: ProviderInventoryResult | None = None,
    compatibility_cache: dict[str, ProviderCompatibilityEvidence] | None = None,
) -> dict[str, object] | None:
    """Attach the safe, server-computed provider recovery projection to a row."""

    from cascade.agent.execution_preflight import provider_blocker
    from cascade.epic.lifecycle_gate import lifecycle_gate
    from cascade.provider_recovery_state import provider_recovery_state

    blocker = provider_blocker(meta.id, root=root)
    continuation = None
    if blocker and isinstance(blocker.get("failed_action"), dict):
        from cascade.provider_recovery_command import continue_without_flex_eligibility

        continuation = continue_without_flex_eligibility(
            meta.id,
            root=root,
            inventory=inventory,
            compatibility_cache=compatibility_cache,
        ).to_dict()

    recovery = provider_recovery_state(
        blocker,
        tier=meta.tier,
        status=meta.status,
        turn_stoppable=lifecycle_gate().turn_stoppable(meta.id),
        return_to_backlog=return_to_backlog,
        continue_without_flex=continuation,
    )
    if recovery is None:
        return None
    # These are the same persisted selection controls used by the command
    # boundary.  They deliberately exclude credentials and provider errors.
    recovery["selection"] = _provider_selection(meta)
    # The live readiness projection can change after an inventory refresh.
    # Keep the failed execution snapshot available for the recovery dialog.
    failed_preflight = blocker.get("failed_preflight")
    if isinstance(failed_preflight, dict):
        recovery["failed_diagnostics"] = dict(failed_preflight)
    elif isinstance(blocker.get("checks"), list):
        # Older execution blockers still retained the ordered role checks.
        recovery["failed_diagnostics"] = {
            "work_id": blocker.get("work_id"),
            "action": blocker.get("action"),
            "selection_fingerprint": blocker.get("selection_fingerprint"),
            "inventory_freshness": blocker.get("inventory_freshness"),
            "classification": blocker.get("classification"),
            "reason_code": blocker.get("reason_code"),
            "message": blocker.get("reason"),
            "checks": blocker["checks"],
        }
    failed_action = blocker.get("failed_action")
    if isinstance(failed_action, dict):
        recovery["failed_action"] = dict(failed_action)
    return recovery


def _provider_readiness_actions(
    readiness: dict[str, object],
    *,
    recovery: dict[str, object] | None,
) -> dict[str, dict[str, object]]:
    """Project read-only controls without granting command authority."""

    remedies = {
        remedy for remedy in readiness.get("remedies", ()) if isinstance(remedy, str)
    }
    freshness = readiness.get("inventory_freshness")
    stale = isinstance(freshness, dict) and freshness.get("stale") is True
    transient = readiness.get("outcome") == "transient"
    recovery_actions = recovery.get("actions") if isinstance(recovery, dict) else None
    recovery_actions = recovery_actions if isinstance(recovery_actions, dict) else {}

    def recovery_action(name: str) -> dict[str, object]:
        value = recovery_actions.get(name)
        if isinstance(value, dict):
            return dict(value)
        return {
            "eligible": False,
            "reason_code": "no_provider_blocker",
            "reason": "No failed provider action is available for recovery.",
        }

    refresh_eligible = stale or transient or "refresh_and_retry" in remedies
    return {
        "refresh": (
            {"eligible": True}
            if refresh_eligible
            else {
                "eligible": False,
                "reason_code": "inventory_current",
                "reason": "Provider inventory is current and no transient failure requires refresh.",
            }
        ),
        "retry": recovery_action("retry"),
        "provider_setup": (
            {"eligible": True}
            if "open_provider_setup" in remedies
            else recovery_action("provider_setup")
        ),
        "change_provider": (
            {"eligible": True}
            if remedies.intersection({"choose_configuration", "migrate_or_default"})
            else recovery_action("change_provider")
        ),
        "continue_without_flex": recovery_action("continue_without_flex"),
    }


def _unknown_provider_inventory() -> ProviderInventoryResult:
    """Fail closed when the bounded inventory snapshot cannot be acquired."""

    return ProviderInventoryResult(
        providers=(),
        failures=(),
        freshness=InventoryFreshness(
            from_cache=False,
            fetched_at=None,
            expires_at=None,
            ttl_seconds=0.0,
        ),
    )


def _provider_readiness_view(
    meta: WorkMeta,
    *,
    root: Path,
    inventory: ProviderInventoryResult,
    recovery: dict[str, object] | None,
    compatibility_cache: dict[str, ProviderCompatibilityEvidence] | None = None,
) -> dict[str, object]:
    """Evaluate one row using the board's single normalized inventory snapshot."""

    from cascade.agent.selection_preflight import evaluate_work_selection

    # Provider-neutral authoring preferences are not a selected configuration.
    # Do not resolve them through legacy project-default provider/tier pins.
    if (meta.tier == "epic" and meta.status in {"backlog", "ready_to_plan"}
            and meta.model_preferences is not None and meta.accepted_selection is None):
        return {
            "outcome": "selection_required", "supported": False,
            "action": "readiness", "checks": [],
            "message": "Choose and confirm a provider and all role models at activation.",
            "inventory_freshness": inventory_freshness_to_dict(inventory.freshness),
        }

    result = evaluate_work_selection(
        meta,
        root=root,
        inventory=inventory,
        action="readiness",
        compatibility_cache=compatibility_cache,
    ).result.to_dict()
    result["actions"] = _provider_readiness_actions(result, recovery=recovery)
    return result


def plan_content_to_dict(doc: WorkDoc) -> dict:
    """Serialize navigation and lifecycle fields without projecting action evidence."""
    meta = doc.meta
    return {
        "meta": {
            "id": meta.id,
            "title": meta.title,
            "tier": meta.tier,
            "status": meta.status,
            "parent": meta.parent,
            "children": list(meta.children),
            "depends_on": list(meta.depends_on),
            "path": _path_str(meta.path),
            "plan_approved": meta.plan_approved_at is not None,
            "approved": meta.approved_at is not None,
        },
        "body": doc.body,
        "sha": doc.sha,
    }


def work_doc_to_dict(
    doc: WorkDoc, *, root: Path | None = None, board_snapshot: BoardIndex | None = None
) -> dict:
    incident = None
    progress_meta = None
    if root is not None:
        from cascade.war_room.recovery_progress import (
            board_recovery_projection,
            read_recovery_progress,
        )

        incident, progress_meta = board_recovery_projection(
            read_recovery_progress(root, doc.meta.id, limit=1)
        )
    return {
        "meta": work_meta_to_dict(
            doc.meta,
            root=root,
            recovery_incident=incident,
            recovery_progress=progress_meta,
            board_snapshot=board_snapshot,
        ),
        "body": doc.body,
        "sha": doc.sha,
    }


def column_folder_for_meta(meta: WorkMeta, *, root: Path) -> str:
    """Folder name (1_backlog, 2_active, 3_completed) from the doc path."""

    folder = meta.path.parent.name
    if folder in _COLUMN_FOLDERS:
        return folder

    from cascade.board.errors import GitError
    from cascade.workspace.integration_worktree import git_root_for_path

    try:
        doc_root = git_root_for_path(meta.path)
    except GitError:
        raise ValueError(f"cannot infer column folder from path {meta.path}") from None
    rel = meta.path.resolve().relative_to(doc_root.resolve())
    parts = rel.parts
    if len(parts) >= 3 and parts[0] == "docs" and parts[2] in _COLUMN_FOLDERS:
        return parts[2]
    raise ValueError(f"cannot infer column folder from path {meta.path}")


def _payload_json(value: dict[str, Any]) -> dict[str, Any]:
    """JSON-encode dispatch event payloads (paths → posix strings)."""

    out: dict[str, Any] = {}
    for key, item in value.items():
        if isinstance(item, Path):
            out[key] = _path_str(item)
        elif isinstance(item, list):
            out[key] = [_path_str(v) if isinstance(v, Path) else v for v in item]
        else:
            out[key] = item
    return out


def event_to_dict(event: Event) -> dict:
    return {
        "type": event.type,
        "ts": event.ts.astimezone(timezone.utc).isoformat(),
        "payload": _payload_json(event.payload),
        "dest": event.dest,
    }


def dispatch_result_to_dict(result: DispatchResult) -> dict:
    payload = {
        "ok": result.ok,
        "reason": result.reason,
        "event": event_to_dict(result.event) if result.event is not None else None,
    }
    if result.preflight is not None:
        # Keep the stable machine reason for compatibility, but lead consumers
        # with the evaluator's safe operator-facing explanation.  The complete
        # batch remains available for role-by-role diagnostics.
        preflight = result.preflight.to_dict()
        message = getattr(result.preflight, "message", None)
        if not isinstance(message, str) or not message:
            candidate = preflight.get("message")
            message = (
                candidate
                if isinstance(candidate, str) and candidate
                else "Provider configuration blocked this action."
            )
        payload["code"] = result.reason
        payload["error"] = message
        payload["message"] = message
        payload["preflight"] = preflight
    if result.selections is not None:
        payload["selections"] = result.selections.to_dict()
    if result.detail is not None:
        payload["code"] = result.reason
        payload["error"] = result.detail
        payload["message"] = result.detail
    return payload


def room_settings_to_dict(settings: RoomSettings) -> dict[str, object]:
    return {
        "graph_id": settings.graph_id,
        "stacked_pr_enabled": settings.stacked_pr_enabled,
    }


def message_to_dict(message: dict) -> dict:
    """Chat sidecar line as JSON (id, graph_id, author, body, ts)."""

    return {
        "id": message["id"],
        "graph_id": message["graph_id"],
        "author": message["author"],
        "body": message["body"],
        "ts": message["ts"],
    }


def briefing_stub_to_dict(graph_id: str) -> dict:
    return {
        "graph_id": graph_id,
        "doc_excerpt": "stub until feat_005",
        "messages": [],
    }


def graph_message_to_dict(message: dict) -> dict:
    """One LangGraph transcript line for briefing / API responses."""

    out: dict[str, Any] = {
        "role": message.get("role"),
        "content": message.get("content", ""),
    }
    if message.get("id") is not None:
        out["id"] = message["id"]
    if message.get("ts") is not None:
        out["ts"] = message["ts"]
    if message.get("name") is not None:
        out["name"] = message["name"]
    return out


def comment_to_dict(comment: Comment) -> dict:
    return comment.to_dict()


def briefing_pack_to_dict(pack: BriefingPack) -> dict:
    parent = (
        work_doc_to_dict(pack.parent_constraints)
        if pack.parent_constraints is not None
        else None
    )
    return {
        "doc": work_doc_to_dict(pack.doc),
        "decision_log": pack.decision_log,
        "open_comments": [comment_to_dict(c) for c in pack.open_comments],
        "parent_constraints": parent,
        "recent_messages": [graph_message_to_dict(m) for m in pack.recent_messages],
    }


def _rationale_summary(text: str, *, limit: int = 160) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def amendment_summary_to_dict(record: Amendment) -> dict[str, Any]:
    return {
        "amd_id": record.id,
        "feature_id": record.feature_id,
        "section": record.section,
        "diff_path": _path_str(record.diff_path),
        "rationale_summary": _rationale_summary(record.rationale),
        "state": record.state,
    }


def integration_worktree_to_dict(
    entry: IntegrationWorktree, *, root: Path
) -> dict[str, str]:
    rel_path = entry.path
    try:
        rel_path = entry.path.resolve().relative_to(root.resolve())
    except ValueError:
        pass
    return {
        "kind": entry.kind,
        "work_id": entry.work_id,
        "branch": entry.branch,
        "path": _path_str(rel_path),
        "base_sha": entry.base_sha,
    }


def flight_overlap_to_dict(record: FlightOverlap) -> dict[str, list[str]]:
    return {
        "paths": list(record.paths),
        "work_ids": list(record.work_ids),
    }


def flight_report_to_dict(report: FlightReport, *, root: Path) -> dict[str, Any]:
    return {
        "epics": [integration_worktree_to_dict(e, root=root) for e in report.epics],
        "features": [
            integration_worktree_to_dict(e, root=root) for e in report.features
        ],
        "tasks": [integration_worktree_to_dict(e, root=root) for e in report.tasks],
        "changed_paths": {
            wid: list(paths) for wid, paths in sorted(report.changed_paths.items())
        },
        "overlaps": [flight_overlap_to_dict(o) for o in report.overlaps],
    }


def provider_status_to_dict(status: ProviderStatus) -> dict[str, Any]:
    return {
        "id": status.id,
        "installed": status.installed,
        "authenticated": status.authenticated,
        "auth_source": status.auth_source,
    }


def providers_view_to_dict(
    default: ProviderId, statuses: list[ProviderStatus]
) -> dict[str, Any]:
    return {
        "default": default,
        "providers": [provider_status_to_dict(item) for item in statuses],
    }


def reasoning_capability_to_dict(
    capability: ReasoningCapability | None,
) -> dict[str, Any] | None:
    if capability is None:
        return None
    return {
        "default_level": capability.default_level,
        "override_levels": list(capability.override_levels),
        "default_only": not capability.supports_overrides,
    }


def inventory_freshness_to_dict(freshness: InventoryFreshness) -> dict[str, Any]:
    freshness = project_inventory_freshness(freshness)
    return {
        "from_cache": freshness.from_cache,
        "fetched_at": freshness.fetched_at,
        "expires_at": freshness.expires_at,
        "ttl_seconds": freshness.ttl_seconds,
        "age_seconds": freshness.age_seconds,
        "stale": freshness.stale,
    }


def provider_inventory_model_to_dict(model: DiscoveredModel) -> dict[str, Any]:
    return {
        "id": model.id,
        "display_name": model.display_name,
        "size": model.size,
        "reasoning": reasoning_capability_to_dict(model.reasoning),
        "supports_flex_mode": model.supports_flex_mode,
    }


def provider_inventory_item_to_dict(item: ProviderInventoryItem) -> dict[str, Any]:
    return {
        "id": item.provider_id,
        "display_name": item.display_name,
        "models": [provider_inventory_model_to_dict(model) for model in item.models],
        "supports_flex_mode": item.supports_flex_mode,
    }


def provider_inventory_failure_to_dict(
    failure: ProviderInventoryFailure,
) -> dict[str, Any]:
    return {
        "id": failure.provider_id,
        "reason": failure.reason,
        "message": failure.message,
        "failure_kind": failure.failure_kind,
    }


def _brief_inventory_availability(result: ProviderInventoryResult) -> str:
    if result.providers:
        if result.failures:
            return "partial"
        return "available"
    return "unavailable"


def brief_provider_inventory_to_dict(
    result: ProviderInventoryResult,
    *,
    default_provider: ProviderId,
    force_refresh: bool = False,
    refresh_failed: bool = False,
    refresh_error: str | None = None,
) -> dict[str, Any]:
    """UI-facing brief provider inventory (feat_006 / task_006_001_003)."""

    available_ids = {item.provider_id for item in result.providers}
    selected_default = default_provider if default_provider in available_ids else None
    if selected_default is None and result.providers:
        selected_default = result.providers[0].provider_id

    return {
        "availability": _brief_inventory_availability(result),
        "loading": False,
        "default_provider": selected_default,
        "providers": [
            provider_inventory_item_to_dict(item) for item in result.providers
        ],
        "failures": [
            provider_inventory_failure_to_dict(item) for item in result.failures
        ],
        "freshness": inventory_freshness_to_dict(result.freshness),
        "refresh": {
            "forced": force_refresh,
            "failed": refresh_failed,
            "error": refresh_error,
        },
    }


_REASON_SOURCES = {
    "not_approved": ("board", "approval"),
    "approval_status_unavailable": ("board", "approval"),
    "dependency_unmet": ("board", "dependencies"),
    "dependency_status_unavailable": ("board", "dependencies"),
    "sibling_active_execution": ("board",),
    "feature_awaiting_merge": ("board", "review"),
    "review_threads_blocking": ("board", "review"),
    "epic_inactive": ("board",),
    "parent_cancellation_pending": ("board",),
    "not_in_backlog": ("board",),
    "dispatch_base_unavailable": ("board", "review", "dispatch_base"),
}


def feature_readiness_to_dict(
    readiness: "FeatureReadiness",
    *,
    meta: WorkMeta | None = None,
    board: BoardIndex | None = None,
    root: Path | None = None,
    approval_state: str = "unknown",
    approval_revision: str | None = None,
    provider_readiness: dict[str, object] | None = None,
    pending_review_ids: frozenset[str] = frozenset(),
    review_refusal: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "approved": readiness.approved,
        "blockers": list(readiness.blockers),
        "approval": {
            "result": readiness.approval_eligibility.result,
            "eligibility": readiness.approval_eligibility.eligibility,
            "state": readiness.approval_state,
            "eligible": readiness.approval_eligibility.eligible,
            "explanation": readiness.approval_eligibility.explanation,
            "affected_work_ids": list(
                readiness.approval_eligibility.affected_work_ids
            ),
        },
    }
    if readiness.explanation is None or meta is None or board is None or root is None:
        return result
    from cascade.feature.readiness_evidence import (
        SOURCES,
        board_revision,
        dependency_revision,
        dispatch_base_revision,
        provider_revision,
        read_dispatch_attempt,
        review_revision,
        source_history,
    )

    reasons = [
        {
            "code": reason.code,
            "kind": reason.kind,
            "message": reason.message,
            "actor": reason.actor,
            "next_action": reason.next_action,
            "affected_work_ids": list(reason.affected_work_ids),
            "links": _readiness_reason_links(
                reason.code, reason.affected_work_ids, board
            ),
            "source_ids": list(_REASON_SOURCES.get(reason.code, ("board",))),
        }
        for reason in readiness.explanation.reasons
    ]
    freshness = (provider_readiness or {}).get("inventory_freshness")
    provider_stale = (
        not isinstance(freshness, dict) or freshness.get("stale") is not False
    )
    provider_outcome = (provider_readiness or {}).get("outcome")
    if provider_stale or provider_outcome in {None, "transient"}:
        reasons.append(
            {
                "code": "provider_evidence_unavailable",
                "kind": "unknown",
                "message": "Provider compatibility evidence is unavailable or stale.",
                "actor": "system",
                "next_action": None,
                "affected_work_ids": [meta.id],
                "links": [],
                "source_ids": ["board", "provider"],
            }
        )
    elif provider_outcome != "supported":
        reasons.append(
            {
                "code": "provider_configuration_unsupported",
                "kind": "human_action",
                "message": "The selected provider configuration must be corrected.",
                "actor": "human",
                "next_action": "Choose a supported provider configuration.",
                "affected_work_ids": [meta.id],
                "links": [],
                "source_ids": ["board", "provider"],
            }
        )
    priority = {"human_action": 0, "unknown": 1, "work_wait": 2, "system_wait": 3}
    reasons.sort(
        key=lambda row: (
            priority.get(str(row["kind"]), 4),
            str(row["code"]),
            tuple(row["affected_work_ids"]),
        )
    )
    provider_identity = provider_revision(
        (provider_readiness or {}).get("selection_fingerprint"), freshness
    )
    sources: dict[str, dict[str, str | None]] = {
        "board": {"state": "current", "revision": board_revision(board)},
        "approval": {"state": approval_state, "revision": approval_revision},
        "dependencies": {
            "state": "unknown"
            if any(r["code"] == "dependency_status_unavailable" for r in reasons)
            else "current",
            "revision": dependency_revision(meta, board),
        },
        "review": {
            "state": "current",
            "revision": review_revision(pending_review_ids, review_refusal),
        },
        "provider": {
            "state": "stale" if provider_stale else "current",
            "revision": provider_identity,
        },
        "dispatch_base": {
            "state": "unknown"
            if any(r["code"] == "dispatch_base_unavailable" for r in reasons)
            else "current",
            "revision": dispatch_base_revision(meta, root=root),
        },
    }
    primary = reasons[0] if reasons else None
    summary = (
        "ready_awaiting_dispatch"
        if primary is None
        else {
            "human_action": "needs_action",
            "unknown": "unavailable",
            "work_wait": "waiting",
            "system_wait": "waiting",
        }[str(primary["kind"])]
    )
    result["explanation"] = {
        "version": 1,
        "summary": summary,
        "primary_reason_code": primary["code"] if primary else None,
        "reasons": reasons,
        "satisfied": [
            {
                "code": item.code,
                "message": item.message,
                "affected_work_ids": list(item.affected_work_ids),
            }
            for item in readiness.explanation.satisfied
        ],
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "sources": {key: sources[key] for key in SOURCES},
        "last_dispatch_attempt": source_history(
            read_dispatch_attempt(meta.id, root=root), sources
        ),
    }
    return result


def _readiness_reason_links(
    code: str, affected_work_ids: tuple[str, ...], board: BoardIndex
) -> list[dict[str, str]]:
    """Use only the existing local plan route; missing work has no dead link."""

    linkable = {
        "not_approved",
        "approval_status_unavailable",
        "dependency_unmet",
        "sibling_active_execution",
        "feature_awaiting_merge",
        "review_threads_blocking",
        "epic_inactive",
        "parent_cancellation_pending",
    }
    if code not in linkable:
        return []
    return [
        {"label": f"Open {work_id} plan", "href": f"/plan/{work_id}"}
        for work_id in affected_work_ids
        if work_id in board.by_id
    ]


def _backlog_open_feature(meta: WorkMeta) -> bool:
    return (
        meta.tier == "feature"
        and meta.status in _OPEN_FEATURE_STATUS
        and meta.path.parent.name == "1_backlog"
    )


def open_review_to_dict(review: OpenReview) -> dict[str, Any]:
    ctx = review.context
    return {
        **review.details,
        "id": review.id,
        "url": review.url,
        "state": review.state,
        "context": {
            "feature_id": ctx.feature_id,
            "epic_id": ctx.epic_id,
            "feature_title": ctx.feature_title,
            "epic_title": ctx.epic_title,
        },
    }


def trunk_inspection_projection(sync: dict, *, target: str | None) -> dict:
    """Allowlist exact stored trunk proof; no Git operation or repair authority."""
    inspection = sync.get("inspection")
    unavailable = {"state": "unavailable", "prerequisite": "refresh_persisted_trunk_inspection"}
    try:
        if not isinstance(inspection, dict) or _delivery_payload_too_large(inspection):
            return unavailable
        def exact(key, limit=256, optional=False):
            value = inspection.get(key)
            if optional and value is None:
                return None
            if _exact_delivery_text(value, limit) is None:
                raise ValueError(key)
            return value
        def sha(key):
            value = exact(key, 64, optional=True)
            if value is not None and not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", value):
                raise ValueError(key)
            return value
        local, remote = sha("local_sha"), sha("remote_sha")
        generation = exact("generation", 64)
        if not re.fullmatch(r"[0-9a-f]{64}", generation):
            raise ValueError("generation")
        branch, configured = exact("current_branch", optional=True), exact("target")
        ownership, owner = exact("ownership"), exact("owner")
        ok = inspection.get("ok")
        if (ownership not in {"none", "unknown"} or owner != "operator"
                or type(ok) is not bool or (ok != (ownership == "none"))
                or (sync.get("ok") is True and not ok)
                or (target is not None and configured != target)
                or any(sync.get(key) is not None and sync[key] != value
                       for key, value in (("local_sha", local), ("remote_sha", remote)))):
            return unavailable
        ahead, behind = inspection.get("ahead"), inspection.get("behind")
        omitted = inspection.get("omitted_paths")
        if (any(v is not None and (type(v) is not int or v < 0) for v in (ahead, behind))
                or type(omitted) is not int or omitted < 0):
            return unavailable
        paths, operations = inspection["paths"], inspection["operations"]
        if (not isinstance(paths, list) or len(paths) > 20
                or any(not isinstance(row, list) or len(row) != 2
                       or _exact_delivery_text(row[0], 16) is None
                       or _exact_delivery_text(row[1], 2048) is None for row in paths)
                or not isinstance(operations, list) or len(operations) > 20
                or any(_exact_delivery_text(op, 64) is None for op in operations)):
            return unavailable
        reason = exact("reason", optional=True)
        prerequisite = inspection.get("prerequisite")
        if not isinstance(prerequisite, str) or len(prerequisite.encode()) > 2048:
            return unavailable
        if ok and (not local or not remote or ahead != 0 or behind is None
                   or branch != configured or paths or omitted or operations or reason is not None):
            return unavailable
        if not ok and (not reason or not prerequisite):
            return unavailable
        ancestry = ("unavailable" if ahead is None or behind is None else
                    "diverged" if ahead and behind else "local_ahead" if ahead else
                    "local_ancestor" if behind else "equal")
        return {"state": "observed" if ok else "blocked", "target": configured,
                "remote": exact("remote"), "current_branch": branch,
                "local_sha": local, "remote_sha": remote, "ahead": ahead, "behind": behind,
                "ancestry": ancestry, "ownership": ownership, "owner": owner,
                "paths": paths, "omitted_paths": omitted, "operations": operations,
                "generation": generation, "reason": reason, "prerequisite": prerequisite}
    except (KeyError, TypeError, ValueError, UnicodeError, OverflowError):
        return unavailable


def epic_review_snapshot_to_dict(snapshot: EpicReviewSnapshot) -> dict[str, Any]:
    """Serialize bounded persisted Epic delivery evidence without live observation."""

    blocker = snapshot.blocker
    post_merge = snapshot.post_merge_ci
    sync = snapshot.sync_receipt
    ci_evidence_complete = epic_post_merge_ci_evidence_complete(snapshot)
    sync_evidence_complete = epic_sync_evidence_complete(snapshot)
    verified_evidence = epic_verified_closure_evidence_complete(snapshot)
    identity_values = (
        snapshot.accepted_merge_sha,
        snapshot.observed_target_sha,
        post_merge.get("merge_sha") if isinstance(post_merge, dict) else None,
        post_merge.get("observed_target_sha") if isinstance(post_merge, dict) else None,
        sync.get("local_sha") if isinstance(sync, dict) else None,
        sync.get("remote_sha") if isinstance(sync, dict) else None,
    )
    malformed = (
        not isinstance(post_merge, dict)
        or not isinstance(sync, dict)
        or any(
            value is not None
            and (
                not isinstance(value, str)
                or not value
                or "\n" in value
                or "\r" in value
                or len(value.encode("utf-8")) > 80
                or re.fullmatch(r"[0-9a-f]{40}", value) is None
            )
            for value in identity_values
        )
        or (
            snapshot.board_fingerprint is not None
            and len(snapshot.board_fingerprint.encode("utf-8")) > 160
        )
        or (
            snapshot.review_url is not None
            and _exact_delivery_text(snapshot.review_url, 2048) is None
        )
        or any(
            branch is not None and _exact_delivery_text(branch, 256) is None
            for branch in (snapshot.source_branch, snapshot.target_branch)
        )
    )
    accepted_sha = _bounded_delivery_text(snapshot.accepted_merge_sha, 80)
    observed_target = _bounded_delivery_text(snapshot.observed_target_sha, 80)
    ci_state = _bounded_delivery_text(post_merge.get("state"), 40) if not malformed else None
    ci_merge = _bounded_delivery_text(post_merge.get("merge_sha"), 80) if not malformed else None
    local_sha = _bounded_delivery_text(sync.get("local_sha"), 80) if not malformed else None
    remote_sha = _bounded_delivery_text(sync.get("remote_sha"), 80) if not malformed else None
    sync_result = _bounded_delivery_text(sync.get("sync_result"), 80) if not malformed else None
    stale = bool(
        not malformed
        and (
            (accepted_sha and ci_merge and accepted_sha != ci_merge)
            or (not snapshot.verified_closure and observed_target and remote_sha and observed_target != remote_sha)
        )
    )
    incomplete_ci = post_merge.get("state") == "green" and not ci_evidence_complete
    incomplete_sync = sync.get("ok") is True and not sync_evidence_complete
    incomplete_claim = snapshot.verified_closure and not verified_evidence
    delivery_unavailable = (
        malformed
        or incomplete_ci
        or incomplete_sync
        or incomplete_claim
        or _delivery_payload_too_large(
            {
                "post_merge_ci": post_merge,
                "sync_receipt": {key: value for key, value in sync.items() if key != "inspection"},
                "board_fingerprint": snapshot.board_fingerprint,
                "review_url": snapshot.review_url,
                "source_branch": snapshot.source_branch,
                "target_branch": snapshot.target_branch,
                "blocker": (
                    {
                        "code": blocker.code,
                        "message": blocker.message,
                        "owner": blocker.owner,
                        "prerequisite": blocker.prerequisite,
                    }
                    if blocker is not None
                    else None
                ),
            }
        )
    )
    if delivery_unavailable:
        stale = False
        ci_state = "unavailable"
        ci_merge = None
        local_sha = None
        remote_sha = None
        sync_result = None
    elif stale:
        ci_state = "stale"
    elif not ci_state:
        ci_state = "unavailable"

    prerequisite = (
        "refresh_persisted_delivery_observation"
        if delivery_unavailable or stale
        else blocker.prerequisite
        if blocker is not None and blocker.prerequisite
        else "authorize_supported_corrective_scope_on_current_target"
        if ci_state == "red"
        else None
        if snapshot.verified_closure and verified_evidence
        else "finish_independent_delivery_verification"
    )
    owner = (
        _bounded_delivery_text(blocker.owner, 160)
        if blocker is not None
        else "boss"
    ) or "boss"
    closure_state = (
        "unavailable"
        if delivery_unavailable
        else "stale"
        if stale
        else "verified"
        if snapshot.verified_closure and verified_evidence
        else "pending"
    )
    delivery = {
        "generation": snapshot.generation,
        "freshness": "unavailable" if delivery_unavailable else "stale" if stale else "current",
        "prospective_validation": {
            "state": "unavailable",
            "source_sha": None,
            "target_sha": None,
            "result_sha": None,
            "result_tree": None,
        },
        "accepted_merge": {
            "state": "stale" if stale else "accepted" if accepted_sha else "pending",
            "merge_sha": None if delivery_unavailable else accepted_sha,
            "observed_target_sha": None if delivery_unavailable else observed_target,
        },
        "merge_ci": {
            "state": ci_state,
            "reason": (
                "delivery_evidence_out_of_bounds"
                if delivery_unavailable
                else _bounded_delivery_text(post_merge.get("reason"), 160)
            ),
            "merge_sha": ci_merge,
            "observed_target_sha": (
                None
                if delivery_unavailable
                else _bounded_delivery_text(post_merge.get("observed_target_sha"), 80)
            ),
        },
        "trunk_sync": {
            "state": (
                "unavailable"
                if delivery_unavailable
                else "stale"
                if stale
                else "succeeded"
                if sync.get("ok") is True
                else "failed"
                if sync
                else "pending"
            ),
            "local_sha": local_sha,
            "remote_sha": remote_sha,
            "result": sync_result,
            "reason": (
                None
                if delivery_unavailable
                else _bounded_delivery_text(sync.get("reason"), 160)
            ),
        },
        "physical_board": {
            "state": (
                "unavailable"
                if delivery_unavailable
                else "verified"
                if snapshot.board_fingerprint
                else "unavailable" if snapshot.verified_closure else "pending"
            ),
            "fingerprint": (
                None
                if delivery_unavailable
                else _bounded_delivery_text(snapshot.board_fingerprint, 160)
            ),
        },
        "repair": {"owner": owner, "prerequisite": prerequisite},
        "verified_closure": {
            "state": closure_state,
            "verified": closure_state == "verified",
        },
        "next_prerequisite": prerequisite,
    }
    if "inspection" in sync:
        inspection = trunk_inspection_projection(sync, target=snapshot.target_branch)
        inspection_stale = bool(stale or (
            not snapshot.verified_closure and observed_target and inspection.get("remote_sha")
            and observed_target != inspection["remote_sha"]))
        if delivery_unavailable or inspection_stale or inspection["state"] == "unavailable":
            inspection = ({**inspection, "state": "stale"} if inspection_stale and inspection["state"] != "unavailable"
                          else {"state": "unavailable"})
            # Historical heads and paths can remain inspectable when stale,
            # but cannot establish current synchronization or closure.
            inspection["prerequisite"] = "refresh_persisted_trunk_inspection"
            delivery["trunk_sync"]["state"] = inspection["state"]
            delivery["trunk_sync"]["local_sha"] = None
            delivery["trunk_sync"]["remote_sha"] = None
            delivery["verified_closure"] = {"state": inspection["state"], "verified": False}
            delivery["next_prerequisite"] = inspection["prerequisite"]
        delivery["trunk_sync"]["inspection"] = inspection
        delivery["trunk_sync"]["prerequisite"] = (
            _exact_delivery_text(sync.get("prerequisite"), 2048)
            if inspection["state"] not in {"unavailable", "stale"} else None
        ) or inspection["prerequisite"]
        if inspection["state"] != "unavailable" and inspection["state"] != "stale":
            for key in ("local_sha", "remote_sha"):
                delivery["trunk_sync"][key] = inspection[key]
            if inspection["state"] == "blocked":
                delivery["trunk_sync"]["state"] = "failed"
    if snapshot.verified_closure and verified_evidence:
        if sync.get("retirement_pending") is True:
            delivery["trunk_sync"].update(
                retirement_pending=True, reason=_bounded_delivery_text(sync.get("reason"), 500),
                prerequisite=_bounded_delivery_text(sync.get("prerequisite"), 500),
            )
        # CI and local checkout diagnostics cannot undo proven remote delivery.
        delivery["accepted_merge"]["state"] = "accepted"
        delivery["verified_closure"] = {"state": "verified", "verified": True}
        delivery["next_prerequisite"] = None
        delivery["repair"]["prerequisite"] = None
    return {
        "close_stage": snapshot.stage,
        "review_url": _exact_delivery_text(snapshot.review_url, 2048),
        "source_branch": _exact_delivery_text(snapshot.source_branch, 256),
        "target_branch": _exact_delivery_text(snapshot.target_branch, 256),
        "forge_state": snapshot.forge_state,
        "blocker": (
            {
                "code": _bounded_delivery_text(blocker.code, 80),
                "message": _bounded_delivery_text(blocker.message, 500),
                "retryable": blocker.retryable,
                **(
                    {"owner": _bounded_delivery_text(blocker.owner, 160)}
                    if blocker.owner is not None
                    else {}
                ),
                **(
                    {
                        "prerequisite": _bounded_delivery_text(
                            blocker.prerequisite, 160
                        )
                    }
                    if blocker.prerequisite is not None
                    else {}
                ),
            }
            if blocker is not None
            else None
        ),
        "delivery": delivery,
    }


def _bounded_delivery_text(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    return value[:limit] if value else None


def _exact_delivery_text(value: object, limit: int) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    if "\n" in value or "\r" in value or len(value.encode("utf-8")) > limit:
        return None
    return value


def _delivery_payload_too_large(value: object) -> bool:
    try:
        return len(
            json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode(
                "utf-8"
            )
        ) > 32 * 1024
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return True


def active_feature_readiness(meta: WorkMeta, *, root: Path, board: BoardIndex) -> dict:
    """Project one active approval without evaluating unrelated board rows."""
    from cascade.feature.readiness import _approval_eligibility
    from cascade.feature.readiness_evidence import approval_evidence
    from cascade.dependency_evaluation import evaluate_dependencies

    from cascade.epic.change_dispositions import is_corrective_feature

    state, revision = approval_evidence(meta, root=root)
    canonical = "approved" if state == "current" else state
    if not is_corrective_feature(meta.id, root=root):
        # The plan and the board report the same admission decision. An
        # unavailable receipt is a history issue, never a new approval action.
        return {
            "approved": state == "current",
            "blockers": [],
            "approval": {
                "state": canonical, "revision": revision, "read_only": True,
                "eligible": False, "result": "approved" if state == "current" else "unknown",
                "explanation": (
                    "Feature approved at launch. Review plan changes in the Feature PR."
                    if state == "current" else
                    "The original approval record could not be verified. Review plan changes in the Feature PR."
                ),
                "affected_work_ids": [meta.id],
            },
        }
    eligibility = _approval_eligibility(
        meta.id, evaluate_dependencies(meta, root=root, board=board), approval_state=canonical
    )
    return {
        "approved": state == "current",
        "blockers": [] if state == "current" else ["approval_renewal_required"],
        "approval": {"state": canonical, "revision": revision,
                     "eligible": eligibility.eligible, "result": eligibility.result,
                     "explanation": eligibility.explanation,
                     "affected_work_ids": list(eligibility.affected_work_ids)},
    }


def board_view_from_index(
    board, *, root: Path, focused: bool = False, epic_id: str | None = None,
    feature_id: str | None = None, room_feature_id: str | None = None,
) -> dict:
    """Build feat_003 BoardView from a BoardIndex scan."""

    from cascade.review import (
        feature_delivery_satisfies_integration,
        feature_delivery_views,
        feature_review_views,
        epic_delivery_status,
        epic_review_snapshots,
    )
    from cascade.agent.turn_registry import live_turns
    from cascade.task.execution import execution_views
    from cascade.workspace.kickoff import graph_turn_owner_is_live
    from cascade.war_room.branch_sync import branch_sync_views
    from cascade.war_room.recovery_progress import (
        board_recovery_projection,
        read_recovery_progress_many,
    )

    from cascade.war_room.team_checks import work_delivery_views

    all_metas = sorted(board.by_id.values(), key=lambda meta: meta.id)
    epic_metas = [meta for meta in all_metas if meta.tier == "epic"]
    epic_snapshots = epic_review_snapshots([meta.id for meta in epic_metas], root=root)
    staged_epics = epic_close_documents_staged(epic_metas, root=root)
    epic_statuses = {
        meta.id: epic_delivery_status(meta, epic_snapshots[meta.id], staged=staged_epics.get(meta.id, False))
        for meta in epic_metas
    }
    from cascade.war_room.completed_epics import (
        bound_completed_epic_rows,
        completed_epics_board_settings,
    )

    settings = completed_epics_board_settings(root)
    limit = int(settings["completed_epic_display_limit"])
    metas = all_metas
    epic_columns = {key: legal_folder(status) for key, status in epic_statuses.items()}
    active_epics = {key for key, column in epic_columns.items() if column == "2_active"}
    if focused:
        completed_epics = [key for key, column in epic_columns.items() if column == "3_completed"]
        visible_epics = active_epics | set(bound_completed_epic_rows(completed_epics, limit=limit))
        visible_epics.update(key for key, column in epic_columns.items() if column == "1_backlog")
        parents = {epic_id} if epic_id else active_epics
        metas = [meta for meta in all_metas if (
            (meta.tier == "epic" and meta.id in visible_epics)
            or (meta.tier == "feature" and (meta.parent in parents or meta.id == room_feature_id))
            or (meta.tier == "task" and feature_id is not None and meta.parent == feature_id)
        )]
    backlog_feature_ids = {meta.id for meta in metas if _backlog_open_feature(meta)}
    team_views = work_delivery_views(root, metas)
    from cascade.feature.phase import feature_phase

    # Derive progress from the shared index even when the Task lens is closed.
    children: dict[str, list[WorkMeta]] = {}
    for child in all_metas:
        if child.parent:
            children.setdefault(child.parent, []).append(child)
    visible_tasks = {meta.id for meta in metas if meta.tier == "task"}
    active_tasks = {
        task.id for feature in metas if feature.tier == "feature" and feature.status == "active"
        for task in children.get(feature.id, ()) if task.status == "active"
    }
    from cascade.watchdog.config import read_automation_config

    automatic_delivery = bool(visible_tasks) and read_automation_config(root).enabled
    executions = execution_views(visible_tasks | active_tasks, root=root)
    reviewing = {
        key for key, run in executions.items() if run and run.get("phase") == "reviewing"
        and (run.get("task_review") or {}).get("decision") != "wait_for_correction"
    }
    turns = live_turns()
    integrations = {t.integration_feature_id: t.review_activity for t in turns if t.integration_feature_id}
    if reviewing:
        activity = {t.review_id: t.review_activity for t in turns if t.review_id}
        for key in reviewing:
            review = executions[key].get("task_review") or {}
            if review.get("decision") == "pending" and (live := activity.get(review.get("review_id"))):
                executions[key]["review_activity"] = live
    reviews = feature_review_views(
        {meta.id for meta in metas if meta.tier in {"feature", "epic"}},
        root=root,
        board_snapshot=board,
    )
    from cascade.board.context import get_project_context
    from cascade.workspace.architecture_review import ArchitectureReviewStore
    from cascade.workspace.errors import WorkspaceError
    from cascade.workspace.types import ProjectContext

    # Active Epic counts include children hidden by the Feature lens. Backlog
    # readiness also needs every pending review for its revision.
    approval_ids = {child.id for parent in active_epics for child in children.get(parent, ())}
    delivery_ids = approval_ids | {
        meta.id for meta in (all_metas if backlog_feature_ids else metas) if meta.tier == "feature"
    }
    context_required = set()
    if approval_ids:
        try:
            store = ArchitectureReviewStore(get_project_context() or ProjectContext.colocated(root))
            context_required = store.approval_context_required_for(approval_ids)
        except WorkspaceError:
            # Only the plan page can explain unavailable review evidence.
            context_required = approval_ids
    deliveries = feature_delivery_views(delivery_ids, root=root, board_snapshot=board)
    pending_review_ids = frozenset(
        key for key, delivery in deliveries.items()
        if not feature_delivery_satisfies_integration(delivery)
        and (board.by_id[key].status in {"completed", "cancelled"} or delivery.get("phase") != "implementation_ready")
    )
    from cascade.comments.gate import blocking_threads_for_many, gate_refusal_reason

    gate_results = blocking_threads_for_many(
        backlog_feature_ids, root=root, board=board
    )
    review_refusals = {
        feature_id: gate_refusal_reason(result) if result.blocked else None
        for feature_id, result in gate_results.items()
    }
    sync_views = branch_sync_views(metas, root=root)
    from cascade.task.action_recovery import recovery_actions
    from cascade.task_rollup import pending_task_merges

    pending_deliveries = pending_task_merges(root) if visible_tasks else set()
    actions = recovery_actions(root=root) if visible_tasks else []
    delivery_actions = {action["action_id"]: action for action in actions}
    # Keep global recovery notifications even when their cards are off-screen.
    progress_ids = [meta.id for meta in metas]
    if focused:
        visible_ids = set(progress_ids)
        progress_ids.extend(meta.id for meta in all_metas if meta.id not in visible_ids)
    progress = read_recovery_progress_many(root, progress_ids)
    projected_progress = {
        work_id: board_recovery_projection(result)
        for work_id, result in progress.items()
    }
    # A board render is one projection boundary.  Acquire the bounded cache
    # once and reuse that immutable evidence for every backlog/active row so a
    # large board cannot trigger provider discovery per item (or mix snapshots
    # within one response).
    if metas:
        try:
            provider_inventory = get_provider_inventory()
        except Exception:
            provider_inventory = _unknown_provider_inventory()
    else:
        provider_inventory = None

    columns = ("1_backlog", "2_active", "3_completed")
    view: dict[str, dict[str, list]] = {
        "epics": {col: [] for col in columns},
        "features": {col: [] for col in columns},
        "tasks": {col: [] for col in columns},
    }
    from cascade.workspace.integration_worktree import integration_worktree_path, load_registry_readonly
    registered_features = {entry.work_id for entry in load_registry_readonly(root) if entry.kind == "feature"}
    compatibility_cache: dict[str, ProviderCompatibilityEvidence] = {}
    for meta in metas:
        feature_readiness = None
        approval_state = "unknown"
        approval_revision = None
        key = _TIER_TO_VIEW_KEY[meta.tier]
        folder = epic_columns.get(meta.id) or column_folder_for_meta(meta, root=root)
        item = work_meta_to_dict(
            meta,
            root=root,
            execution=executions.get(meta.id),
            review=reviews.get(meta.id),
            branch_sync=sync_views.get(meta.id),
            recovery_incident=projected_progress[meta.id][0],
            recovery_progress=projected_progress[meta.id][1],
            sidecars_preloaded=True,
            board_snapshot=board,
            delivery_actions=delivery_actions,
            pending_deliveries=pending_deliveries,
            epic_snapshots=epic_snapshots,
        )
        if meta.tier == "task":
            # Recovery evaluates the complete in-memory snapshot above.  Only
            # the bounded, allowlisted evidence crosses the board API boundary.
            item["automatic_delivery"] = automatic_delivery
            item["execution"] = project_attempt_evidence(executions.get(meta.id))
        item.update(team_views.get(meta.id, {}))
        if meta.tier == "task" and meta.depends_on and meta.status in {"backlog", "ready_to_plan", "blocked"}:
            from cascade.dependency_projection import project_dependency_status

            item["dependency_status"] = project_dependency_status(meta, root=root, board=board).to_dict()
        if meta.tier in {"epic", "feature"}:
            readiness = item.get("plan_readiness")
            if isinstance(readiness, dict) and isinstance(
                readiness.get("dependency_status"), dict
            ):
                # Use the exact action-boundary projection already shown by
                # readiness so two live labels cannot disagree.
                item["dependency_status"] = readiness["dependency_status"]
            else:
                # Other rooms project this board snapshot, never chat prose.
                # The normal board poll therefore clears completed blockers.
                from cascade.dependency_projection import project_dependency_status

                item["dependency_status"] = project_dependency_status(
                    meta, root=root, board=board
                ).to_dict()
        if _backlog_open_feature(meta):
            from cascade.feature.readiness import compute_feature_readiness
            from cascade.feature.readiness_evidence import approval_evidence

            approval_state, approval_revision = approval_evidence(meta, root=root)

            feature_readiness = compute_feature_readiness(
                meta.id,
                root=root,
                board=board,
                pending_review_ids=pending_review_ids,
                review_refusals=review_refusals,
                approval_state=approval_state,
            )
        elif meta.tier == "feature" and meta.status == "active" and meta.approved_at is not None:
            item["readiness"] = active_feature_readiness(meta, root=root, board=board)
        if meta.tier == "epic" and folder == "2_active":
            # The row consumes the exact evaluator serialization used by the
            # command boundary.  Keep this read-only: command execution always
            # re-evaluates before handing off to the durable transition.
            from cascade.epic.return_command import load_return_eligibility_snapshot
            from cascade.epic.return_eligibility import evaluate_return_eligibility

            item["return_to_backlog"] = evaluate_return_eligibility(
                load_return_eligibility_snapshot(meta.id, root=root)
            ).to_dict()
        provider_recovery = _provider_recovery_view(
            meta,
            root=root,
            return_to_backlog=item.get("return_to_backlog"),
            inventory=provider_inventory,
            compatibility_cache=compatibility_cache,
        )
        review = item.get("review")
        if meta.tier == "feature":
            team_live = graph_turn_owner_is_live(meta.id)
            item["team_turn_live"] = team_live
            review_state = review.get("state") if isinstance(review, dict) else None
            if review_state == "awaiting_review" and review.get("draft"):
                review_state = "preparing_review"
            merged = review_state in {"awaiting_integration", "awaiting_closeout", "merged"}
            delivery_pending = deliveries[meta.id].get("phase") in {
                "review_pending", "repair_requested", "repair_in_progress",
                "merge_verification_pending",
            }
            # This is a presentation column, independent of the owning document
            # and the verification gates. Retain access to unresolved merged work.
            if merged and folder != "1_backlog":
                folder = "3_completed"
            elif review_state in {"preparing_review", "awaiting_review", "closed_unmerged"} or (
                folder == "3_completed" and (team_live or delivery_pending)
            ):
                folder = "2_active"
            if merged:
                closed = (
                    review_state == "merged" and meta.status == "completed"
                    and not team_live and feature_delivery_satisfies_integration(deliveries[meta.id])
                    and meta.id not in registered_features
                    and not integration_worktree_path("feature", meta.id, trunk=root).exists()
                )
                item["team_close_state"] = "closed" if closed else "closing"
            item["merged_attention"] = folder == "3_completed" and (
                item.get("team_close_state") == "closing" or
                team_live or delivery_pending or review_state in {"awaiting_integration", "awaiting_closeout"}
            )
            item["reviewing_task_ids"] = [
                task.id for task in children.get(meta.id, ()) if task.id in reviewing
            ]
            item["review_attention_task_ids"] = [
                task_id for task_id in item["reviewing_task_ids"]
                if (executions[task_id].get("task_review") or {}).get("needs_attention")
            ]
            for task_id in item["reviewing_task_ids"]:
                if live := executions[task_id].get("review_activity"):
                    item["active_review"] = {"task_id": task_id, **live}
                    item["team_turn_live"] = True
                    break
            item["team_phase"] = feature_phase(
                meta, children.get(meta.id, ()), reviewing=reviewing, team_live=team_live,
                review_state=review_state, close_state=item.get("team_close_state"),
            )
            stack_repair = None
            if not review and meta.status == "active":
                from cascade.feature.publication_stack import pending_stack_repair

                stack_repair = pending_stack_repair(meta.id, root=root, actions=delivery_actions if visible_tasks else None)
                if stack_repair:
                    item["stack_repair_stage"] = stack_repair.get("owner_stage") or "resolving"
            blocker = (stack_repair or {}).get("repair_blocker") or ((review or {}).get("repair") or {}).get("blocker") or next((
                run["repair_blocker"] for task in children.get(meta.id, ())
                if task.status == "active" and (run := executions.get(task.id)) and run.get("repair_blocker")
            ), None)
            if blocker and not merged and meta.status not in {"cancelling", "cancelled"}:
                item["team_phase"] = "repair_blocked"
                item["repair_blocker"] = blocker
            if feature_readiness is not None and item["team_phase"] == "queued" and not feature_readiness.approved:
                item["team_phase"] = "awaiting_approval"
            if item["team_phase"] == "preparing_pr" and meta.id in integrations:
                item["team_phase"] = "reviewing"
                item["team_turn_live"] = True
                item["active_review"] = integrations[meta.id]
            if item["team_phase"] == "preparing_pr":
                from cascade.feature.publication_status import publication_failure

                failure = publication_failure(root, meta.id)
                if failure:
                    item["publication_failure"] = failure
        close_review = item.get("implementation_review")
        if meta.tier == "epic":
            item["status"] = epic_statuses[meta.id]
        if folder == "3_completed" and meta.tier == "epic":
            item["team_phase"] = "closed"
        if folder == "2_active" and meta.tier in {"epic", "feature"}:
            owned = [child for child in children.get(meta.id, ()) if child.status != "cancelled"]
            item["child_count"] = len(owned)
            item["completed_count"] = sum(
                child.status == "completed" and (
                    child.id not in pending_review_ids
                    or deliveries[child.id].get("blocker") == "local_integration_pending"
                ) for child in owned
            )
            if meta.tier == "feature":
                item["worker_active"] = any(
                    (executions.get(child.id) or {}).get("health") == "healthy"
                    for child in owned if child.status == "active"
                )
            if meta.tier == "epic":
                item["approval_requires_context"] = any(child.id in context_required for child in owned)
                item["team_turn_live"] = graph_turn_owner_is_live(meta.id)
                if close_review:
                    item["team_phase"] = "monitoring_pr" if close_review.get("forge_state") == "open" else "closing"
                elif staged_epics.get(meta.id) or (
                    owned and item["completed_count"] == len(owned)
                ):
                    item["team_phase"] = "preparing_pr"
                elif item["plan_approved"] or any(child.approved_at for child in owned):
                    item["team_phase"] = "coordinating"
                elif (item.get("plan_readiness") or {}).get("can_approve_plan"):
                    item["team_phase"] = "awaiting_approval"
                else:
                    item["team_phase"] = "planning"
        if folder in {"1_backlog", "2_active"} and provider_inventory is not None:
            provider_readiness = _provider_readiness_view(
                meta,
                root=root,
                inventory=provider_inventory,
                recovery=provider_recovery,
                compatibility_cache=compatibility_cache,
            )
            item["provider_readiness"] = provider_readiness
            if _backlog_open_feature(meta) and meta.parent:
                parent = board.by_id.get(meta.parent)
                if parent and parent.tier == "epic" and parent.status == "active":
                    configuration = {"selection": _provider_selection(meta)}
                    if parent.provider and all(
                        (parent.models or {}).get(role) for role in role_scope("feature")
                    ):
                        configuration["epic_selection"] = _provider_selection(parent)
                    item["provider_configuration"] = configuration
            if feature_readiness is not None:
                item["readiness"] = feature_readiness_to_dict(
                    feature_readiness,
                    meta=meta,
                    board=board,
                    root=root,
                    approval_state=approval_state,
                    approval_revision=approval_revision,
                    provider_readiness=provider_readiness,
                    pending_review_ids=pending_review_ids,
                    review_refusal=review_refusals.get(meta.id),
                )
            if provider_recovery is not None:
                # The incident remains durable until a fresh execution-boundary
                # recheck resolves it.  Live diagnostics may change after a
                # cache refresh, but never erase or authorize recovery from the
                # persisted blocker.
                provider_recovery["diagnostics"] = provider_readiness
        item["provider_recovery"] = provider_recovery
        view[key][folder].append(item)

    view["epics"]["3_completed"] = bound_completed_epic_rows(
        view["epics"]["3_completed"],
        limit=limit,
    )
    view["board"] = settings
    visible_task_ids: dict[str, list[str]] = {}
    for meta in metas:
        if meta.tier == "task" and meta.parent:
            visible_task_ids.setdefault(meta.parent, []).append(meta.id)
    view["task_cohorts"] = {
        parent: task_cohort_projection(task_ids, executions)
        for parent, task_ids in sorted(visible_task_ids.items())
    }
    if focused:
        view["recovery_incidents"] = [
            {"id": work_id, "recovery_incident": result[0]}
            for work_id, result in projected_progress.items() if result[0] is not None
        ]
    return view
