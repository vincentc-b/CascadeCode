"""Append a ready Feature to its Epic's published PR chain."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from cascade.board.errors import GitError
from cascade.board.gitutil import head_sha
from cascade.feature.publication import _git
from cascade.stacked_dispatch import (
    _dispatch_record, _set_dispatch_record,
    effective_stacked_pr_enabled, read_feature_dispatch_selection,
)
from cascade.task.action_recovery import _read_payload, _write_payload, _notify_transition
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import Event


def _published_tip(epic_id, reviews):
    """Follow PR bases, independent of task dependencies or Feature numbering."""
    tip = None
    base = f"epic/{epic_id}"
    while True:
        children = [
            (key, row) for key, row in reviews.items()
            if row.get("target_branch") == base and row.get("source_branch") == f"feat/{key}"
            and row.get("url") and row.get("source_head") and not row.get("closed")
            and not row.get("accepted_merge_sha") and row.get("observed_review_state") != "merged"
        ]
        if not children:
            return tip
        # Legacy forks already have their own PRs. Preserve their existing
        # dispatch rules while they drain, without retargeting open reviews.
        if len(children) > 1:
            return None
        tip, = children
        base = tip[1]["source_branch"]


def _preview(checkout, feature_id, source, target, revision, *, resolved=None, extra=()):
    from cascade.review_rebase import ReviewRebaseTurn, WorktreeSnapshot, inspect_owned_merge

    branch = f"feat/{feature_id}"
    pair = (source, revision)
    turn = ReviewRebaseTurn(
        feature_id, "", checkout, "origin", branch, target, *pair,
        WorktreeSnapshot(source, branch, (), pair), pair,
    )
    return inspect_owned_merge(turn, resolved_head=resolved, fetch_remote=False,
                               related_paths=frozenset(extra))


def pending_stack_repair(feature_id, *, root, actions=None):
    key = (_dispatch_record(root, feature_id) or {}).get("stack_repair")
    if key:
        if actions is None:
            actions = _read_payload(root).get("actions") or {}
        return actions.get(key)
    return None


def _target_current(action, root):
    from cascade.review import review_record_for_feature

    target = review_record_for_feature(action["predecessor_id"], root=root) or {}
    return (not target.get("closed") and not target.get("accepted_merge_sha")
            and target.get("source_head") == action["target_head"]
            and target.get("source_branch") == action["target_ref"])


def stack_turn_material(feature_id, payload, *, root):
    from cascade.feature.checkout import feature_checkout_root
    from cascade.feature.review_recovery import owner_repair_paths
    from cascade.board.store import read_doc
    from cascade.review import review_record_for_feature

    action = pending_stack_repair(feature_id, root=root)
    if not action or action["action_id"] != payload.get("action_id"):
        raise ValueError("Stack repair superseded")
    checkout = feature_checkout_root(feature_id, trunk=root)
    meta = read_doc(feature_id, root=checkout).meta
    if (meta.status != "active" or not meta.approved_at or meta.approved_at.isoformat() != action["approved_at"]
            or meta.parent != action["epic_id"] or head_sha(checkout) != action["source_head_after_introduction"]
            or review_record_for_feature(feature_id, root=root) or not _target_current(action, root)):
        raise ValueError("Stack repair source or target changed")
    return {"action_id": action["action_id"], "source_head": head_sha(checkout),
            "target_head": action["target_head"], "authorized_paths": sorted(owner_repair_paths(action))}


def _request_resolution(meta, root, predecessor, target, material):
    source, revision = material["source_head"], material["target_head"]
    key = f"stack_merge:{meta.id}:{source}:{revision}"
    if not meta.approved_at or meta.status != "active":
        raise GitError("Stack conflict requires the approved active Feature owner")
    ledger = _read_payload(root)
    actions = ledger.setdefault("actions", {})
    if key not in actions:
        actions[key] = {
            "kind": "stack_merge", "action_id": key, "feature_id": meta.id, "attempts": [],
            "epic_id": meta.parent, "predecessor_id": predecessor, "generation": 1,
            "phase": "parent_enabled", "approved_at": meta.approved_at.isoformat(),
            "source_head_after_introduction": source, "target_head": revision, "target_ref": target,
            "classification": {"reason": "authorized_conflict_paths",
                               "authorized_paths": material["conflict_paths"]},
        }
        _write_payload(root, ledger)
    dispatch = _dispatch_record(root, meta.id) or {}
    _set_dispatch_record(root, meta.id, {**dispatch, "stack_repair": key})
    events, _ = read_events(meta.id, 0, root=root)
    if not any(e.type == "FeatureStackConflict" and e.payload.get("action_id") == key for e in events):
        append_event(meta.id, Event(type="FeatureStackConflict", ts=datetime.now(timezone.utc),
                     dest=meta.id, payload={"action_id": key, "target_branch": target}), root=root)


def _accept_resolution(meta, root, checkout, action):
    from cascade.feature.review_recovery import record_owner_stage, owner_repair_paths

    source = action["source_head_after_introduction"]
    revision = action["target_head"]
    head = head_sha(checkout)
    if head == source:
        return False
    if (meta.status != "active" or not meta.approved_at or meta.approved_at.isoformat() != action["approved_at"]
            or meta.parent != action["epic_id"] or action["feature_id"] != meta.id
            or _git(checkout, "branch", "--show-current").stdout.strip() != f"feat/{meta.id}"):
        raise GitError("Stack conflict resolution requires the original approved Feature checkout")
    paths = set(action["classification"]["authorized_paths"])
    if (_git(checkout, "show", "-s", "--format=%P", head).stdout.split() != [source, revision]
            or not _preview(checkout, action["feature_id"], source, action["target_ref"], revision,
                            resolved=head, extra=owner_repair_paths(action) - paths)):
        raise GitError("Stack conflict resolution changed unrelated paths or merge parents")
    with task_lifecycle_lock(root=root):
        ledger = _read_payload(root)
        current = ledger["actions"][action["action_id"]]
        if current != action or head_sha(checkout) != head:
            return False
        action["phase"] = "resolved"
        action["verification_postcheck"] = {
            "verified": True, "accepted_merge_sha": head,
            "repair_generation": action["generation"], "repair_action_id": action["action_id"],
        }
        receipt = record_owner_stage(action, "verified")
        ledger["actions"][action["action_id"]] = action
        _write_payload(root, ledger)
        dispatch = _dispatch_record(root, meta.id)
        dispatch.pop("stack_repair")
        _set_dispatch_record(root, meta.id, dispatch)
    _notify_transition(root, receipt, action)
    return True


def prepare_stack(meta, checkout: Path, *, root: Path) -> bool:
    """Called under the publication lock. False leaves the Lead in charge."""
    from cascade.review import _load, _git_ancestor
    from cascade.review_rebase import _remote_head
    from cascade.workspace.branch_synchronization import _worktree_cleanliness

    pending = pending_stack_repair(meta.id, root=root)
    if pending:
        from cascade.workspace.kickoff import graph_turn_owner_is_live
        if graph_turn_owner_is_live(meta.id):
            return False
        # A PR may have moved before the Lead even received the event. Only
        # replace an untouched request. Never discard a merge in progress.
        if (not pending.get("owner_turn_id") and not _target_current(pending, root)
                and head_sha(checkout) == pending["source_head_after_introduction"]
                and not _worktree_cleanliness(checkout)):
            with task_lifecycle_lock(root=root):
                dispatch = _dispatch_record(root, meta.id)
                dispatch.pop("stack_repair")
                _set_dispatch_record(root, meta.id, dispatch)
        elif not _accept_resolution(meta, root, checkout, pending):
            return False
    if not effective_stacked_pr_enabled(meta.id, meta.parent, root=root):
        return True
    tip = _published_tip(meta.parent, _load(root))
    if not tip:
        return True
    predecessor, review = tip
    target, revision = review["source_branch"], review["source_head"]
    selection = read_feature_dispatch_selection(meta.id, root=root)
    if selection and selection.stack_heads:
        return True
    if _remote_head(checkout, "origin", target) != revision:
        raise GitError(f"Refresh {target} and verify the predecessor review before publication")
    source = head_sha(checkout)
    if not _git_ancestor(checkout, revision, source):
        if (_worktree_cleanliness(checkout) or
                _git(checkout, "branch", "--show-current").stdout.strip() != f"feat/{meta.id}"):
            raise GitError("Stack publication requires the clean registered Feature checkout")
        material = _preview(checkout, meta.id, source, target, revision)
        if not material or len(material["merge_bases"]) != 1:
            raise GitError("Cannot verify the predecessor merge")
        if material["conflict_paths"]:
            with task_lifecycle_lock(root=root):
                _request_resolution(meta, root, predecessor, target, material)
            return False
        if head_sha(checkout) != source:
            raise GitError("Feature changed while preparing the stack")
        _git(checkout, "merge", "--no-ff", "--no-edit", revision)
    if not selection or selection.base_branch != target:
        with task_lifecycle_lock(root=root):
            _set_dispatch_record(root, meta.id, {"base_branch": target, "predecessor_id": predecessor,
                                                 "publication_base": revision})
    return True
