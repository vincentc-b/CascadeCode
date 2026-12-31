"""Feature Team entrypoint for publishing an owned review resolution."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from cascade.feature.registry import register_feature_tool


def publish_review_resolution(action_id: str, *, feature_id: str, root: Path, authorized_paths: list[str] | None = None) -> dict[str, object]:
    from cascade.team_review_recovery import publish_team_review_resolution, resolve_owned_review_conflict

    if authorized_paths is not None:
        return resolve_owned_review_conflict(
            action_id, team_kind="feature_team", team_id=feature_id, root=root,
            authorized_paths=authorized_paths,
        )
    return publish_team_review_resolution(
        action_id, team_kind="feature_team", team_id=feature_id, root=root
    )


register_feature_tool("publish_review_resolution", publish_review_resolution)


def record_owner_stage(action, stage):
    """Keep conflict progress on the repair generation that owns the work."""
    from datetime import datetime, timezone
    from cascade.watchdog.incidents import transition_receipt_v1

    receipts = action.setdefault("transition_receipts", [])
    sequence = len(receipts) + 1
    owner = action["feature_id"]
    identity = action["action_id"]
    action["updated_at"] = datetime.now(timezone.utc).isoformat()
    action["owner_stage"] = stage
    if stage != "blocked":
        action.pop("repair_blocker", None)
    receipt = transition_receipt_v1(
        source_kind="task_action", source_key=identity, action="feature_repair",
        action_id=identity, generation=str(action["generation"]), graph_id=owner,
        affected_work_ids=[owner], sequence=sequence, transition_kind=stage,
        attempt_number=len(action["attempts"]), claim_id=action.get("owner_turn_id", identity),
        occurred_at=action["updated_at"],
        source_reference=f"executions.json#actions/{identity}/transition_receipts/{sequence}",
    )
    receipts.append(receipt)
    return receipt


def report_repair_progress(feature_id, action_id, *, root, stage, additional_paths=None, reason=""):
    """Let the authenticated Lead include related work in the same repair."""
    from cascade.feature.publication import _LIFECYCLE_PREFIXES
    from cascade.feature.repair import (
        _current_feature, scoped_repair_publication_authorized,
    )
    from cascade.review_rebase import _normalized_authorized_paths

    if stage not in ("resolving", "validating", "blocked"):
        raise ValueError("Unknown repair stage")
    if not isinstance(reason, str) or ((additional_paths or stage == "blocked") and not reason.strip()):
        raise ValueError("Explain the repair need or the remaining blocker")
    if additional_paths is not None and not isinstance(additional_paths, list):
        raise ValueError("Supply individual repository paths")

    def update(action):
        if additional_paths:
            paths = _normalized_authorized_paths(additional_paths)
            if not paths or any(
                path in {".", ".git", ".cascade"}
                or path.startswith((".git/", ".cascade/", "docs/_", "docs/briefs/", *_LIFECYCLE_PREFIXES))
                for path in paths
            ):
                raise ValueError("Supply product files within this checkout")
            scope = (action.get("request_evidence") or {}).get("repair_scope") or {}
            if scope.get("authorized_paths") is not None and not paths <= set(scope["authorized_paths"]):
                raise PermissionError("These paths exceed the explicit repair scope")
            if action["kind"] == "stack_merge":
                from cascade.feature.publication_stack import stack_turn_material
                stack_turn_material(feature_id, action, root=root)
            else:
                doc, _ = _current_feature(feature_id, root)
                if not scoped_repair_publication_authorized(doc.meta, action, root=root):
                    raise PermissionError("Review authority changed")
            action.setdefault("related_repairs", []).append({"paths": sorted(paths), "reason": reason.strip()})
        if stage == "blocked":
            action["repair_blocker"] = {
                "reason": "owner_repair_blocked", "label": "PR repair blocked",
                "detail": " ".join(reason.split())[:400],
            }
        return stage

    action = _update_owner_repair(feature_id, action_id, root, update)
    return {"stage": stage, "authorized_paths": sorted(owner_repair_paths(action))}


def owner_repair_paths(action):
    return set(action["classification"]["authorized_paths"]).union(
        *(entry["paths"] for entry in action.get("related_repairs", []))
    )


def _owner_action(feature_id, action_id, root):
    from cascade.feature.repair import current_feature_repair_record
    from cascade.feature.publication_stack import pending_stack_repair

    if action_id.startswith("stack_merge:"):
        return pending_stack_repair(feature_id, root=root)
    return current_feature_repair_record(feature_id, root=root)


def _update_owner_repair(feature_id, action_id, root, update):
    from cascade.task.action_recovery import _read_payload, _write_payload, _notify_transition
    from cascade.task.lifecycle_lock import lifecycle_root, task_lifecycle_lock

    repo = lifecycle_root(root)
    with task_lifecycle_lock(root=repo):
        payload = _read_payload(repo)
        action = _owner_action(feature_id, action_id, repo)
        if (not action or action["action_id"] != action_id or action["phase"] != "parent_enabled"
                or (action.get("classification") or {}).get("reason") != "authorized_conflict_paths"):
            raise PermissionError("The original Feature repair is no longer current")
        stage = update(action)
        receipt = record_owner_stage(action, stage)
        payload["actions"][action_id] = action
        _write_payload(repo, payload)
    _notify_transition(repo, receipt, action)
    return action


@contextmanager
def owner_repair_turn(feature_id, action_id, *, root):
    """A returned Lead turn without a candidate is a visible stop, even without a report."""
    from cascade.board.gitutil import head_sha
    from cascade.feature.checkout import feature_checkout_root
    from cascade.recovery_progress.live import live_observation

    def finish(action):
        if action.get("repair_blocker"):
            return "blocked"
        if head_sha(feature_checkout_root(feature_id, trunk=root)) != action["source_head_after_introduction"]:
            return "checking_merge"
        action["repair_blocker"] = {
            "reason": "owner_repair_incomplete", "label": "PR repair incomplete",
            "detail": "The Feature Lead stopped before committing the merge. Check the Feature transcript.",
        }
        return "blocked"

    from uuid import uuid4
    action = _owner_action(feature_id, action_id, root)
    if not action or action["action_id"] != action_id:
        raise PermissionError("Feature repair has been superseded")
    turn_id = uuid4().hex

    def begin(row):
        row["owner_turn_id"] = turn_id
        return "resolving"

    with live_observation("executor", graph_id=feature_id, action_id=action_id,
                          action_generation=str(action["generation"]),
                          attempt_number=len(action["attempts"]), claim_id=turn_id):
        _update_owner_repair(feature_id, action_id, root, begin)
        try:
            yield
        finally:
            _update_owner_repair(feature_id, action_id, root, finish)
