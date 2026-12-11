"""Shared, deterministic periodic-check evidence and owner request boundary."""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Literal, TypedDict

CheckOutcome = Literal["healthy", "actionable_failure", "passive_wait", "unavailable"]


class CheckObservation(TypedDict):
    check_id: str
    work_id: str
    scope: str
    owner_tier: str
    owner_id: str
    observed_at: str
    fresh_until: str
    next_check_at: str
    outcome: CheckOutcome
    reason: str
    evidence_ref: str
    material_generation: str
    success_predicate: str


class CheckRequest(TypedDict):
    observation: CheckObservation
    obligation: str
    objective: str
    allowed_scope: str
    dedup_key: str


class TeamDeliveryRequest(CheckRequest):
    """Original owner checkout, completion ranges, and owed receipt evidence."""

    obligation_evidence: dict[str, object]


class MandatoryReviewRequest(CheckRequest):
    """Serialized original-review obligation in the existing owner action."""
    review: dict[str, object]
    mandatory_runs: dict[str, dict[str, object]]
    policy: dict[str, object]
    next_evidence_step: str


def validate_observation(value: object) -> CheckObservation:
    """Validate the bounded serialized contract without implying repair authority."""
    if not isinstance(value, Mapping) or set(value) != set(CheckObservation.__annotations__):
        raise ValueError("malformed periodic check observation")
    for name, item in value.items():
        if not isinstance(item, str) or not item or len(item.encode("utf-8")) > 512:
            raise ValueError(f"invalid periodic check field: {name}")
    if value["outcome"] not in {"healthy", "actionable_failure", "passive_wait", "unavailable"}:
        raise ValueError("invalid periodic check outcome")
    if not re.fullmatch(r"[0-9a-f]{64}", value["material_generation"]):
        raise ValueError("invalid periodic check generation")
    times = [datetime.fromisoformat(value[name]) for name in
             ("observed_at", "next_check_at", "fresh_until")]
    if any(time.utcoffset() is None for time in times) or not times[0] <= times[1] <= times[2]:
        raise ValueError("invalid periodic check freshness")
    return dict(value)  # type: ignore[return-value]


def current_failure_matches(value: object, generation: str) -> bool:
    """Require a current authoritative failure, not merely matching material."""
    try:
        observation = validate_observation(value)
    except (ValueError, TypeError, OverflowError):
        return False
    now = datetime.now(timezone.utc)
    return (
        observation["outcome"] == "actionable_failure"
        and observation["material_generation"] == generation
        and datetime.fromisoformat(observation["observed_at"]) <= now
        < datetime.fromisoformat(observation["fresh_until"])
    )


def material_generation(value: object) -> str:
    """Hash normalized material, never timestamps or display diagnostics."""
    def material(item):
        if isinstance(item, Mapping):
            return {k: material(v) for k, v in item.items()
                    if k not in {"observed_at", "fresh_until", "next_check_at",
                                 "diagnostic", "details_url", "error", "submitted_at"}}
        if isinstance(item, list):
            return [material(v) for v in item]
        return item
    return hashlib.sha256(json.dumps(material(value), sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def review_outcome(state: str, reason: str) -> CheckOutcome:
    if state == "green":
        return "healthy"
    if state in {"failed", "actionable_human_feedback"} or (
        state == "conflict_or_moving_target" and reason == "merge_conflict"
    ):
        return "actionable_failure"
    if state in {"missing", "pending", "approval_only_wait", "terminal"}:
        return "passive_wait"
    return "unavailable"
