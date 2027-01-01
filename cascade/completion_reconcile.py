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
    selected = observed.get(owner_id) if owner_id and observed else None
    if selected:
        from cascade.review import _load
        registry = _load(trunk)
        if registry.get(owner_id) != selected[0]:
            return {"features": [], "epics": []}
        if selected[0].get("kind") == "epic_close":
            from cascade.boss.epic_complete import try_complete_epic_result

            before = epic_completed_recorded(owner_id, root=trunk)
            try:
                result = try_complete_epic_result(owner_id, root=trunk, observed_review=selected)
            except (GitError, OSError):
                _LOG.exception("Epic completion failed for %s, will retry", owner_id)
            else:
                if result.ok and not before:
                    epics.append(owner_id)
            return {"features": [], "epics": epics}
        else:
            affected = {owner_id}
            target = str(selected[0].get("target_branch") or "")
            if target.startswith("feat/"):
                affected.add(target.removeprefix("feat/"))
            else:
                affected.update(
                    key for key, row in registry.items()
                    if row.get("target_branch") == f"feat/{owner_id}"
                    and row.get("stacked_acceptance")
                )
            features.extend(reconcile_feature_review_completions(
                repo, feature_ids=affected, observed=observed,
            ))
    elif owner_id:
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
    from cascade.review import review_enabled
    from cascade.workspace.integration_worktree import load_registry

    # An interrupted local close can leave the terminal card on its Feature
    # branch while the Epic still has the active copy.
    local_features = set() if review_enabled(trunk) else {
        entry.work_id for entry in load_registry(trunk) if entry.kind == "feature"
    }
    owner = board.by_id.get(owner_id) if owner_id else None
    delivered = False
    if selected and owner and owner.tier == "feature" and owner.parent:
        from cascade.review import _completion_identity, review_record_for_feature
        from cascade.stacked_dispatch import _load as load_dispatch

        current = review_record_for_feature(owner_id, root=trunk)
        expected = selected[0]
        if current and all(current.get(key) == expected.get(key) for key in (
            "url", "source_branch", "target_branch", "current_generation", "source_head",
        )):
            children = {key for key, row in load_dispatch(trunk).items()
                        if row.get("predecessor_id") == owner_id}
            reconcile_stacked_native_retargeting(repo, review_ids=children)
            delivered = (
                current.get("completion_receipt") == _completion_identity(current)
                and feature_completed_recorded(owner_id, owner.parent, root=repo)
            )
            if delivered:
                from cascade.automation import reconcile_approval_dispatch
                reconcile_approval_dispatch(trunk, completed_feature=owner_id)
    for meta in sorted(board.by_id.values(), key=lambda row: row.id):
        if selected or (owner_id and meta.id != owner_id):
            continue
        if meta.tier != "feature":
            continue
        if meta.path.parent.name != "2_active" and not (
            meta.status == "completed" and meta.id in local_features and meta.parent
            and not feature_completed_recorded(meta.id, meta.parent, root=repo)
        ):
            continue
        if review_ids is not None and meta.id not in review_ids:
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
    completed_parents = {
        board.by_id[fid].parent for fid in features if fid in board.by_id
    }
    epics_to_check = [
        meta for meta in board.by_id.values()
        if meta.tier == "epic" and (
            (not owner_id and (review_ids is None or meta.id in review_ids or meta.id in completed_parents))
            or meta.id == owner_id
            or (owner and owner.parent == meta.id and (not selected or delivered))
        )
    ]
    terminal = [row for row in epics_to_check if row.path.parent.name == "3_completed"]
    snapshots = epic_review_snapshots((row.id for row in terminal), root=repo) if terminal else {}
    staged = epic_close_documents_staged(
        [row for row in terminal if snapshots[row.id] is None], root=repo
    )
    retained_epics = {entry.work_id for entry in load_registry(trunk) if entry.kind == "epic"}
    recorded = None
    for meta in sorted(epics_to_check, key=lambda row: row.id):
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
                if meta.id in recorded and meta.id not in retained_epics:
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
