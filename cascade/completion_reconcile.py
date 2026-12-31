"""Idempotent feature and epic completion reconciliation (feat_002 / task_004)."""

from __future__ import annotations

import logging
from pathlib import Path

from cascade.board.context import resolve_root
from cascade.board.errors import GitError
from cascade.boss.epic_complete import epic_completed_recorded, try_complete_epic
from cascade.boss.rollup import feature_completed_recorded, try_complete_feature
from cascade.feature.publication_status import retry_deferred
from cascade.review import (
    ReviewObservations,
    epic_close_documents_staged,
    epic_review_snapshots,
    reconcile_feature_review_completions,
)
from cascade.watchdog.events import read_events
from cascade.workspace.integration_worktree import locate_trunk, merged_board

_LOG = logging.getLogger(__name__)


def reconcile_completion(
    root: Path | None = None, *, owner_id: str | None = None,
    observed: ReviewObservations | None = None, review_ids: set[str] | None = None,
) -> dict[str, list[str]]:
    """Derive terminal feature and epic completion from persisted lifecycle state.

    Restart-safe: repeated calls do not duplicate ``FeatureCompleted`` or
    ``EpicCompleted`` transitions.
    """

    repo = resolve_root(root)
    trunk = locate_trunk(repo)
    features: list[str] = []
    epics: list[str] = []

    # A Task hook is on the delivery path. The startup/periodic sweep still
    # reconciles every outstanding owner, including unrelated stack changes.
    if owner_id:
        features.extend(reconcile_feature_review_completions(repo, feature_ids={owner_id}))
    elif review_ids is not None:
        features.extend(reconcile_feature_review_completions(repo, review_ids=review_ids, observed=observed))
    elif observed:
        features.extend(reconcile_feature_review_completions(repo, observed=observed))
    else:
        features.extend(reconcile_feature_review_completions(repo))

    from cascade.stacked_dispatch import reconcile_stacked_native_retargeting

    if not owner_id:
        if review_ids is None:
            reconcile_stacked_native_retargeting(repo)
        else:
            reconcile_stacked_native_retargeting(repo, review_ids=review_ids)

    board = merged_board(trunk)
    if review_ids is not None:
        from cascade.review import _load
        registered = _load(trunk)
    from cascade.review import review_enabled
    from cascade.workspace.integration_worktree import load_registry

    # An interrupted local close can leave the terminal card on its Feature
    # branch while the Epic still has the active copy.
    local_features = set() if review_enabled(trunk) else {
        entry.work_id for entry in load_registry(trunk) if entry.kind == "feature"
    }
    owner = board.by_id.get(owner_id) if owner_id else None
    for meta in sorted(board.by_id.values(), key=lambda row: row.id):
        if owner_id and meta.id != owner_id:
            continue
        if meta.tier != "feature":
            continue
        if meta.path.parent.name != "2_active" and not (
            meta.status == "completed" and meta.id in local_features and meta.parent
            and not feature_completed_recorded(meta.id, meta.parent, root=repo)
        ):
            continue
        if review_ids is not None and meta.id not in review_ids and meta.id in registered:
            continue
        if not owner_id and retry_deferred(trunk, meta.id):
            continue
        epic_id = meta.parent or ""
        before = feature_completed_recorded(meta.id, epic_id, root=repo) if epic_id else False
        try:
            try_complete_feature(meta.id, root=repo)
        except (GitError, OSError):
            # Publication failures remain retryable on the next pass; they
            # must not prevent other teams from completing or dispatching.
            _LOG.exception("Feature completion failed for %s; will retry", meta.id)
            continue
        if epic_id and not before and feature_completed_recorded(meta.id, epic_id, root=repo):
            features.append(meta.id)

    board = merged_board(trunk)
    epics_to_check = [
        meta for meta in board.by_id.values()
        if meta.tier == "epic" and (not owner_id or (owner and owner.parent == meta.id))
    ]
    terminal = [row for row in epics_to_check if row.path.parent.name == "3_completed"]
    snapshots = epic_review_snapshots((row.id for row in terminal), root=repo) if terminal else {}
    staged = epic_close_documents_staged(
        [row for row in terminal if snapshots[row.id] is None], root=repo
    )
    recorded = None
    for meta in sorted(epics_to_check, key=lambda row: row.id):
        if review_ids is not None and meta.id not in review_ids and meta.id in registered:
            continue
        if meta.path.parent.name == "3_completed":
            snapshot = snapshots[meta.id]
            if snapshot is not None and snapshot.stage == "completed":
                # A crash can separate the verified snapshot from event delivery.
                if not snapshot.verified_closure:
                    continue
                if recorded is None:
                    recorded = {
                        event.payload.get("epic_id")
                        for event in read_events("war_room", 0, root=repo)[0]
                        if event.type == "EpicCompleted"
                    }
                if meta.id in recorded:
                    continue
            if snapshot is None and not staged.get(meta.id):
                continue
        elif meta.path.parent.name != "2_active":
            continue
        before = epic_completed_recorded(meta.id, root=repo)
        try:
            try_complete_epic(meta.id, root=repo)
        except (GitError, OSError):
            _LOG.exception("Epic completion failed for %s; will retry", meta.id)
            continue
        if not before and epic_completed_recorded(meta.id, root=repo):
            epics.append(meta.id)

    return {"features": features, "epics": epics}


def reconcile_completion_with_prompts(
    root: Path | None = None, *, owner_id: str | None = None,
    observed: ReviewObservations | None = None, review_ids: set[str] | None = None,
) -> dict[str, list[str]]:
    """Run completion reconciliation and surface epic close prompts for new completions."""

    repo = resolve_root(root)
    result = reconcile_completion(root=repo, owner_id=owner_id, observed=observed, review_ids=review_ids)
    if not result["features"]:
        return result
    from cascade.boss.epic_complete import on_feature_completed
    from cascade.workspace.integration_worktree import locate_trunk, merged_board

    board = merged_board(locate_trunk(repo))
    auto_completed_epics = set(result["epics"])

    for feature_id in result["features"]:
        feature = board.by_id.get(feature_id)
        if feature is None:
            continue
        epic_id = feature.parent or ""
        if not epic_id or epic_id in auto_completed_epics:
            continue
        epic = board.by_id.get(epic_id)
        if epic is None or epic.path.parent.name != "2_active":
            continue
        on_feature_completed(feature_id, root=repo)
    return result
