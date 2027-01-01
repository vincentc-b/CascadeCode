"""Prepare and validate the task-shaped history published for a Feature review."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Mapping

from cascade.board.errors import GitError, NotFound
from cascade.board.store import list_board, read_doc
from cascade.board.types import WorkMeta
from cascade.task.action_recovery import load_action
from cascade.workspace.integration_worktree import (
    get_integration_worktree,
    integration_branch,
    locate_trunk,
)

_TRAILER = "Cascade-Task:"
_LIFECYCLE_PREFIXES = (
    "docs/epics/",
    "docs/features/",
    "docs/tasks/",
    "docs/_queue/",
    "docs/_war_room/",
)


@dataclass(frozen=True)
class PublicationHistory:
    base_sha: str
    tip_sha: str
    task_ids: tuple[str, ...]
    commits: tuple[str, ...]
    remote_lease_sha: str | None = None
    required_source_paths: tuple[str, ...] = ()
    # Only a confirmed publication may advance the working branch.
    source_sha: str | None = field(default=None, compare=False)
    ref_updates: str = field(default="", compare=False, repr=False)


class StackPublicationRefusal(GitError):
    def __init__(self, feature_id, source_head, target_head, reason):
        self.owner = feature_id
        self.source_head = source_head
        self.target_head = target_head
        self.reason = reason
        self.prerequisite = "reconcile the selected predecessor and verify the original review and Task receipts"
        super().__init__(f"{feature_id}: {reason} source={source_head} target={target_head}; {self.prerequisite}")


def stack_publication_evidence(root, feature_id, dependencies, task_ids, source_head, target_head):
    from cascade.review import review_record_for_feature
    from cascade.task.action_recovery import ActionRecoveryError, publication_task_receipts
    from cascade.watchdog.events import read_events
    from cascade.workspace.branch_synchronization import same_delivery_commit

    record = review_record_for_feature(feature_id, root=root) or {}
    try:
        receipts = publication_task_receipts(task_ids, root=root)
    except ActionRecoveryError as exc:
        raise StackPublicationRefusal(feature_id, source_head, target_head, str(exc)) from exc

    pin = _optional_ref(root, f"{_recovery_ref(feature_id)}-stack")
    prior = {}
    if pin:
        saved = json.loads(_git(root, "cat-file", "blob", pin).stdout)
        prior = saved["evidence"]["receipts"]
        # A previous rewrite removed the original merges from the branch.
        # Trust only its unchanged prefix. Prove each subsequent delivery.
        if (not _is_ancestor(root, saved["normalized"], source_head)
                or any(receipts.get(key) != value for key, value in prior.items())):
            raise StackPublicationRefusal(feature_id, source_head, target_head, "task_receipts_changed")
    added = receipts.keys() - prior.keys()
    if added:
        events, _ = read_events(feature_id, 0, root=root)
        for task_id in sorted(added):
            pair = receipts[task_id]
            merges = [
                event.payload.get("merge_sha") for event in events
                if event.type == "TaskMerged" and event.payload.get("task_id") == task_id
                and event.payload.get("target_branch") == integration_branch("feature", feature_id)
                and event.payload.get("branch") == integration_branch("task", task_id)
            ]
            merge = merges[0] if len(merges) == 1 else None
            parents = []
            if isinstance(merge, str) and len(merge) == 40 and all(c in "0123456789abcdef" for c in merge):
                parents = _git(root, "show", "-s", "--format=%P", merge, check=False).stdout.split()
            if (len(parents) != 2 or parents[0] != pair["feature_base_sha"]
                    or not same_delivery_commit(root, pair["deliverable_sha"], parents[1])
                    or not _is_ancestor(root, merge, source_head)):
                raise StackPublicationRefusal(
                    feature_id, source_head, target_head, f"invalid_completed_task_receipt {task_id}"
                )
    return {
        "dependencies": sorted(dependencies),
        "review": [record.get(key) for key in ("url", "source_branch", "target_branch")],
        "receipts": receipts,
    }


def _publication_root(trunk: Path, checkout: Path) -> Path:
    from cascade.board.context import get_project_context

    project = get_project_context()
    return (
        project.tracking.root
        if project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
        and trunk.resolve() == project.target.root.resolve()
        else checkout
    )


def prepare_feature_publication(feature_id: str, *, root: Path) -> PublicationHistory:
    """Build an immutable candidate without moving the Feature branch."""

    trunk = locate_trunk(root)
    entry = get_integration_worktree(trunk, "feature", feature_id)
    if entry is None or not entry.path.is_dir():
        raise GitError(f"feature worktree missing: {feature_id}")
    source = integration_branch("feature", feature_id)
    planning_root = _publication_root(trunk, entry.path)
    target_doc = read_doc(feature_id, root=planning_root)
    publication_ready = (
        target_doc.meta.status == "completed"
        and target_doc.meta.path.parent.name == "3_completed"
    ) or (
        target_doc.meta.status == "active"
        and target_doc.meta.path.parent.name == "2_active"
    )
    if not publication_ready:
        raise GitError(f"{feature_id} must be ready for review publication")

    task_ids = _completed_task_ids(feature_id, planning_root, root=trunk)
    if not task_ids:
        raise GitError(f"{feature_id} has no completed task commits to publish")
    _require_clean(entry.path)

    old_tip = _git(entry.path, "rev-parse", source).stdout.strip()
    if _git(entry.path, "symbolic-ref", "-q", "HEAD", check=False).stdout.strip() != f"refs/heads/{source}":
        raise GitError("feature checkout is not on its registered publication branch")
    dispatch = f"refs/cascade/publication-dispatch/{feature_id}"
    previous = _publication_pair(entry.path, dispatch, entry.base_sha, old_tip)
    activation = entry.base_sha
    if not _is_ancestor(entry.path, activation, old_tip):
        if not previous:
            raise GitError("feature source does not descend from the registered publication base")
        # The confirmed review may have omitted inherited, unpublished notes.
        activation = _git(entry.path, "merge-base", activation, previous[1]).stdout.strip()
    remote_ref = f"refs/remotes/origin/{source}"
    remote_tip = _optional_ref(entry.path, remote_ref)
    from cascade.feature.repair import current_feature_repair_record

    repair = current_feature_repair_record(feature_id, root=trunk)
    if repair and repair.get("repair_route") == "open_review":
        return _prepare_delivered_repair(
            feature_id, entry.path, trunk, activation, old_tip, remote_tip,
            task_ids, target_doc.meta, repair,
        )

    # The branch can integrate a newer stacked target after activation.
    # Fold Task commits above the common history already present in the
    # source. Never import work just because the target advanced.
    from cascade.stacked_dispatch import _dispatch_record, read_feature_dispatch_selection

    selection = read_feature_dispatch_selection(feature_id, root=trunk)
    publication_base = activation
    target_ref = target_tip = None
    retargeted = (_dispatch_record(trunk, feature_id) or {}).get("accepted_merge")
    if selection and (selection.predecessor_id or retargeted):
        expected_target = (integration_branch("feature", selection.predecessor_id)
                           if selection.predecessor_id else integration_branch("epic", target_doc.meta.parent))
        if selection.base_branch != expected_target:
            raise GitError("stacked publication target does not match its predecessor")
        target_ref = f"refs/heads/{selection.base_branch}"
        target_tip = _optional_ref(entry.path, target_ref)
        if not target_tip:
            raise GitError("stacked publication target missing, verify predecessor integration")
        common = _git(entry.path, "merge-base", "--all", target_tip, old_tip).stdout.split()
        selected = (_dispatch_record(trunk, feature_id) or {}).get("publication_base")
        if len(common) != 1 or (common[0] != selected and not _is_ancestor(entry.path, activation, common[0])):
            raise GitError("stacked target has no unique covering publication base")
        publication_base = common[0]

    remote_lease_sha: str | None = None
    recovery_source_ref = f"{_recovery_ref(feature_id)}-source"
    recovery_normalized_ref = f"{_recovery_ref(feature_id)}-normalized"
    pin_ref = f"{_recovery_ref(feature_id)}-stack"
    pin = _optional_ref(entry.path, pin_ref) if target_ref else None
    # A push may have succeeded before the forge answered. Only a candidate
    # we built from this branch is replaceable with an exact lease on retry.
    pending = _optional_ref(entry.path, _pending_ref(feature_id, remote_tip)) if remote_tip else None
    if pending and _is_ancestor(entry.path, pending, old_tip):
        remote_lease_sha = remote_tip
    if target_ref:
        evidence = stack_publication_evidence(
            trunk, feature_id, target_doc.meta.depends_on, task_ids, old_tip, target_tip
        )
    if remote_tip is not None and remote_lease_sha is None:
        if not _is_ancestor(entry.path, activation, remote_tip):
            raise GitError(f"{remote_ref} does not descend from the feature publication base")
        try:
            published = validate_feature_publication(
                feature_id,
                source_root=entry.path,
                source_ref=remote_tip,
                base_ref=publication_base,
                expected_task_ids=None,
            )
        except StackPublicationRefusal:
            raise
        except GitError:
            # A feature branch can be pushed before review publication.  Such a
            # branch contains the ordinary lifecycle/checkpoint history and is
            # safe to replace only while it is an ancestor of the local source.
            recovery_ref = _recovery_ref(feature_id)
            recorded_tip = _optional_ref(entry.path, recovery_ref)
            if _is_ancestor(entry.path, remote_tip, old_tip):
                # Ordinary Task commits also carry Cascade-Task trailers.
                # Prove that every such commit belongs to a validated Task
                # already merged into this exact checkpoint before granting a
                # lease to normalize mixed, otherwise-invalid history.
                if not _is_ordinary_checkpoint(
                    entry.path, trunk, feature_id, task_ids, publication_base, remote_tip
                ):
                    raise
                base_sha = publication_base
                new_task_ids = list(task_ids)
                remote_lease_sha = remote_tip
            elif recorded_tip == remote_tip:
                # A previous attempt normalized locally but failed before its
                # leased push.  Reuse only the exact recorded remote tip.
                original_tip = _optional_ref(entry.path, recovery_source_ref)
                if (
                    original_tip is None
                    or _optional_ref(entry.path, recovery_normalized_ref) != old_tip
                    or not _is_ancestor(entry.path, remote_tip, original_tip)
                    or not _is_ordinary_checkpoint(
                        entry.path, trunk, feature_id, task_ids, publication_base, remote_tip
                    )
                    or _git(entry.path, "rev-parse", f"{original_tip}^{{tree}}").stdout
                    != _git(entry.path, "rev-parse", f"{old_tip}^{{tree}}").stdout
                ):
                    raise GitError("publication recovery lacks exact checkpoint provenance")
                history = validate_feature_publication(
                    feature_id,
                    source_root=entry.path,
                    source_ref=source,
                    base_ref=publication_base,
                    expected_task_ids=task_ids,
                )
                return PublicationHistory(
                    base_sha=history.base_sha,
                    tip_sha=history.tip_sha,
                    task_ids=history.task_ids,
                    commits=history.commits,
                    remote_lease_sha=remote_tip,
                )
            else:
                raise GitError(f"{remote_ref} has diverged from {source}; refusing publication rewrite")
        else:
            if not _is_ancestor(entry.path, remote_tip, old_tip):
                raise GitError(f"{remote_ref} has diverged from {source}; refusing publication rewrite")
            base_sha = remote_tip
            remote_lease_sha = remote_tip
            published_ids = set(published.task_ids)
            new_task_ids = [task_id for task_id in task_ids if task_id not in published_ids]
            if published_ids - set(task_ids):
                raise GitError("published feature history contains a task no longer owned by the feature")
            if not new_task_ids:
                return validate_feature_publication(
                    feature_id,
                    source_root=entry.path,
                    source_ref=source,
                    base_ref=publication_base,
                    expected_task_ids=task_ids,
                )
    else:
        # Normalization can succeed before either push does. Reuse the exact
        # validated local history: its original Task SHAs are intentionally no
        # longer ancestors after folding, so receipt resolution cannot repeat.
        try:
            return validate_feature_publication(
                feature_id,
                source_root=entry.path,
                source_ref=source,
                base_ref=publication_base,
                expected_task_ids=task_ids,
            )
        except StackPublicationRefusal:
            raise
        except GitError:
            pass
        base_sha = publication_base
        new_task_ids = list(task_ids)

    # A local closeout can follow normalization before the first push.
    # The original Task branches are no longer ancestors. Reuse only the
    # previously validated, tree-equivalent commits still in this history.
    folded = {}
    if previous and base_sha == publication_base:
        _, normalized = previous
        prior = validate_feature_publication(
            feature_id, source_root=entry.path, source_ref=normalized,
            base_ref=publication_base, expected_task_ids=None,
        )
        if prior.base_sha != publication_base or not set(prior.task_ids).issubset(task_ids):
            raise GitError("previous publication no longer matches the current base and Tasks")
        if set(prior.task_ids) == set(task_ids):
            paths = _git(
                entry.path, "diff", "--no-renames", "--name-only", "-z", normalized, old_tip,
            ).stdout.split("\0")
            if any(path and not path.startswith(_LIFECYCLE_PREFIXES) for path in paths):
                raise GitError("product change after normalization requires a new Task delivery")
        folded = dict(zip(prior.task_ids, prior.commits, strict=True))
    task_commits = [
        folded.get(task_id) or _task_deliverable_commit(entry.path, task_id)
        for task_id in new_task_ids
    ]
    new_tip = _build_publication_tail(
        entry.path,
        base_sha=base_sha,
        final_tree_ref=old_tip,
        task_ids=new_task_ids,
        task_commits=task_commits,
    )
    if planning_root == entry.path:
        from cascade.cancellation_feedback import retain_publication_cancellations

        retain_publication_cancellations(target_doc, planning_root, old_tip, root=trunk)
    # Validate the prospective history before moving any branch or recording
    # a lease. The original source tree and its provenance survive the rewrite.
    history = validate_feature_publication(
        feature_id,
        source_root=entry.path,
        source_ref=new_tip,
        base_ref=publication_base,
        expected_task_ids=task_ids,
    )
    if _git(entry.path, "rev-parse", f"{new_tip}^{{tree}}").stdout != _git(
        entry.path, "rev-parse", f"{old_tip}^{{tree}}"
    ).stdout:
        raise GitError("publication candidate tree differs from the integrated Feature tree")
    _require_clean(entry.path)
    if _optional_ref(entry.path, remote_ref) != remote_tip:
        raise GitError("remote checkpoint moved during publication preparation")
    # A fork made after local closeout may carry notes that never reached
    # the predecessor PR. Replay only our changes onto its published head.
    original = old_tip
    if (selection and selection.predecessor_id and publication_base == entry.base_sha
            and base_sha == publication_base):
        from cascade.review import _completion_delta, review_record_for_feature

        predecessor = selection.predecessor_id
        record = review_record_for_feature(predecessor, root=trunk) or {}
        published = record.get("source_head")
        if (published and published != publication_base
                and _is_ancestor(entry.path, published, publication_base)
                and not _completion_delta(entry.path, predecessor, published, publication_base,
                                          f"epic/{target_doc.meta.parent}", relocated=target_doc.meta)):
            history, original = _exclude_predecessor_notes(
                entry.path, predecessor, history, published, old_tip,
            )
            publication_base, new_tip = history.base_sha, history.tip_sha

    commands = ""
    if target_ref:
        if stack_publication_evidence(
            trunk, feature_id, target_doc.meta.depends_on, task_ids, old_tip, target_tip
        ) != evidence:
            raise StackPublicationRefusal(feature_id, old_tip, target_tip, "stale_authority")
        snapshot = json.dumps({
            "target": [target_ref, target_tip], "remote": remote_tip, "evidence": evidence,
            "source": old_tip, "normalized": new_tip, "base": publication_base,
        }, sort_keys=True)
        blob = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"], cwd=entry.path,
            input=snapshot, text=True, capture_output=True, check=True,
        ).stdout.strip()
        commands += f"update {pin_ref} {blob} {pin or '0' * len(blob)}\n"
    # Dispatch provenance is independent of remote checkpoint recovery.
    # Pin both sides even when a first publication has no remote lease.
    if previous:
        # Retain both sides of the previous rewrite for dispatch ancestry.
        for name, pin in zip(("original", "normalized"), previous, strict=True):
            commands += f"update {dispatch}/prior/{original}/{name} {pin}\n"
    for index, (name, tip) in enumerate((("original", original), ("normalized", new_tip))):
        expected = f" {previous[index]}" if previous else ""
        commands += f"update {dispatch}/{name} {tip}{expected}\n"
    commands += f"update refs/heads/{source} {new_tip} {old_tip}\n"
    return replace(history, source_sha=old_tip, ref_updates=commands, remote_lease_sha=remote_lease_sha)


def _exclude_predecessor_notes(
    root: Path, predecessor: str, history: PublicationHistory, published: str, source: str,
) -> tuple[PublicationHistory, str]:
    """Remove only inherited documentation, including from intermediate Task commits."""
    paths = _git(root, "diff", "--no-renames", "--name-only", "-z", published, history.base_sha)
    for path in map(Path, paths.stdout.rstrip("\0").split("\0")):
        if path.name == "DESIGN.md" or (
            path.parent.as_posix() in {"docs/features/2_active", "docs/features/3_completed"}
            and path.name.startswith(predecessor + "_") and path.suffix == ".md"
        ):
            continue
        raise GitError("unpublished predecessor changes include other files")

    patch = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--binary",
         history.base_sha, published],
        cwd=root, capture_output=True,
    )
    if patch.returncode:
        raise GitError("could not read unpublished predecessor notes")
    parent = published
    commits = []
    with tempfile.TemporaryDirectory(prefix="cascade-stack-") as tmp:
        stamp = _git(root, "show", "-s", "--format=%cI", source).stdout.strip()
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index"),
               "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}

        def apply(*options: str) -> None:
            result = subprocess.run(
                ["git", "apply", "--cached", "--whitespace=nowarn", *options, "-"],
                cwd=root, env=env, input=patch.stdout, capture_output=True,
            )
            if result.returncode:
                raise GitError("unpublished predecessor notes overlap Task changes")

        for commit in history.commits:
            _git_env(root, env, "read-tree", commit)
            # A conflicting edit belongs to the Feature team. Never resolve it
            # by dropping one side or by publishing the predecessor's version.
            apply()
            tree = _git_env(root, env, "write-tree").stdout.strip()
            apply("--reverse")
            if _git_env(root, env, "diff", "--cached", "--name-only", commit).stdout:
                raise GitError("unpublished predecessor notes overlap Task changes")
            message = _git(root, "show", "-s", "--format=%B", commit).stdout.rstrip()
            parent = _git_env(root, env, "commit-tree", tree, "-p", parent, "-m", message).stdout.strip()
            commits.append(parent)
        # Keep the original history reachable behind a tree-identical dispatch
        # checkpoint. The checkpoint is local and never enters the PR.
        original = _git_env(root, env, "commit-tree", tree, "-p", source,
                            "-m", "Exclude inherited predecessor notes").stdout.strip()
    return replace(history, base_sha=published, tip_sha=parent, commits=tuple(commits)), original


def _pending_ref(feature_id: str, tip: str) -> str:
    return f"refs/cascade/publication-pending/{feature_id}/{tip}"


def push_candidate(root: Path, feature_id: str, branch: str, history: PublicationHistory, push) -> None:
    """Push the exact candidate, never an incidental later checkout HEAD."""
    if not getattr(history, "source_sha", None):
        # An already published or legacy normalized branch needs no adoption.
        if getattr(history, "remote_lease_sha", None):
            push(root, branch, force_with_lease=history.remote_lease_sha)
        else:
            push(root, branch)
        return
    _require_clean(root)
    if (_git(root, "symbolic-ref", "-q", "HEAD").stdout.strip() != f"refs/heads/{branch}"
            or _optional_ref(root, f"refs/heads/{branch}") != history.source_sha):
        raise GitError("Feature changed before publication, rebuild the candidate")
    pending = _pending_ref(feature_id, history.tip_sha)
    _git(root, "update-ref", pending, history.source_sha)
    push(root, branch, source_revision=history.tip_sha, force_with_lease=history.remote_lease_sha or "")


def adopt_feature_publication(root: Path, feature_id: str, history: PublicationHistory) -> None:
    """After forge confirmation, adopt the reviewed tip and retain the original."""
    if not getattr(history, "ref_updates", None):
        return
    _require_clean(root)
    # Update the index and checkout only for an actual tree change, after
    # confirmation. Two-tree checkout refuses to overwrite local work.
    changed = _git(root, "diff", "--name-only", history.source_sha, history.tip_sha).stdout
    if changed:
        branch = integration_branch("feature", feature_id)
        if (_git(root, "symbolic-ref", "-q", "HEAD").stdout.strip() != f"refs/heads/{branch}"
                or _optional_ref(root, "HEAD") != history.source_sha):
            raise GitError("Feature changed before publication adoption")
        _git(root, "read-tree", "-m", "-u", history.source_sha, history.tip_sha)
    result = subprocess.run(
        ["git", "update-ref", "--stdin"], cwd=root,
        input=history.ref_updates, text=True, capture_output=True,
    )
    if result.returncode:
        if _git(root, "rev-parse", "HEAD").stdout.strip() != history.tip_sha:
            if changed:
                _git(root, "read-tree", "-m", "-u", history.tip_sha, history.source_sha)
            raise GitError(result.stderr.strip() or "publication ref transaction failed")
    _git(root, "update-ref", "-d", _pending_ref(feature_id, history.tip_sha))


def _prepare_delivered_repair(
    feature_id: str, root: Path, trunk: Path, base_sha: str, tip: str,
    remote_tip: str | None, task_ids: list[str], meta: WorkMeta,
    repair: Mapping[str, Any],
) -> PublicationHistory:
    """Keep the admitted repair's Git ancestry and verify its completed deliveries."""
    from cascade.feature.repair import feature_repair_actions, repair_event_authorizes
    from cascade.task_rollup import completed_repair_delivery
    from cascade.watchdog.events import read_events

    original = repair.get("source_head")
    target = repair.get("target_head")
    if (
        not isinstance(original, str) or not isinstance(target, str)
        or not _is_ancestor(root, original, tip)
        or remote_tip not in (None, original, tip)
        or not any(
            event.payload.get("action_id") == repair["action_id"]
            and repair_event_authorizes(meta, event, root=trunk)
            for event in read_events(feature_id, 0, root=trunk)[0]
        )
        or meta.approved_at is None
        or meta.approved_at.isoformat() != repair.get("approved_at")
    ):
        raise GitError("scoped repair prerequisite: current_introduction_authority")

    # The already published prefix is immutable. The repair Task and optional
    # verifier must have exact completed merge receipts on the current source.
    try:
        prefix = validate_feature_publication(
            feature_id, source_root=root, source_ref=original,
            base_ref=base_sha, expected_task_ids=None,
        )
        deliveries = dict(zip(prefix.task_ids, prefix.commits, strict=True))
    except GitError:
        # A previous repair can already have published a retained merge history.
        # Recover its explicitly validated Task set from the settled candidate.
        from cascade.review_validation import ExactValidationMaterial, match_review_validation_receipt

        deliveries = {}
        for prior in feature_repair_actions(feature_id, root=trunk):
            proof = prior.get("publication_receipt") or {}
            identity = proof.get("identity") or {}
            history = (identity.get("review") or {}).get("publication_history") or {}
            if (
                (identity.get("candidate") or {}).get("source_sha") != original
                or history.get("base_sha") != base_sha
                or not isinstance(proof.get("incident_id"), str)
                or not isinstance(proof.get("fingerprint"), str)
                or not isinstance(history.get("deliveries"), dict)
            ):
                continue
            if proof.get("kind") == "accepted_task":
                from cascade.review import _task_publication_recorded

                if _task_publication_recorded(proof, prior, root=trunk):
                    deliveries = dict(history["deliveries"])
                    break
                continue
            state, operation = match_review_validation_receipt(
                proof["incident_id"], ExactValidationMaterial(identity, proof["fingerprint"]), root=trunk,
            )
            if (state == "matching_green" and operation is not None
                    and operation.get("operation_id") == proof.get("operation_id")):
                deliveries = dict(history["deliveries"])
                break
        if not deliveries or not all(
            isinstance(sha, str) and _is_ancestor(root, sha, original)
            for sha in deliveries.values()
        ):
            raise GitError("scoped repair prerequisite: accepted_publication_history")
    last_merge = original
    repair_tasks = (
        (repair.get("reserved_task_id") or repair.get("task_id"), "delivery_receipt"),
        (repair.get("reserved_verifier_task_id"), "verifier_delivery_receipt"),
    )
    for task_id, key in repair_tasks:
        if not task_id:
            continue
        receipt = completed_repair_delivery(task_id, repair, root=trunk)
        if (
            receipt is None or receipt != repair.get(key)
            or not _is_ancestor(root, last_merge, receipt["merge_sha"])
            or not _is_ancestor(root, receipt["merge_sha"], tip)
        ):
            raise GitError("scoped repair prerequisite: exact_completed_task_delivery")
        last_merge = receipt["merge_sha"]
        deliveries[task_id] = last_merge
    if last_merge == original or set(deliveries) != set(task_ids):
        raise GitError("scoped repair prerequisite: complete_task_history")

    # Subsequent board checkpoints may record completion and closeout, but
    # product changes after the validated merge require fresh delivery.
    paths = _git(root, "diff", "--name-only", last_merge, tip).stdout.splitlines()
    if any(not path.startswith(_LIFECYCLE_PREFIXES) for path in paths):
        raise GitError("scoped repair prerequisite: exact_delivered_product_tree")
    from cascade.board.store import scan_physical_board

    board = scan_physical_board(root)
    required_paths = []
    for work_id in [feature_id, *task_ids]:
        record = board.by_id.get(work_id)
        expected_status = "active" if work_id == feature_id else "completed"
        if record is None or record.status != expected_status:
            raise GitError("scoped repair prerequisite: complete_task_history")
        required_paths.append(record.path.relative_to(root).as_posix())
    return PublicationHistory(
        base_sha, tip, tuple(deliveries), tuple(deliveries.values()),
        remote_lease_sha=original, required_source_paths=tuple(required_paths),
    )


def validate_feature_publication(
    feature_id: str,
    *,
    source_root: Path,
    source_ref: str,
    base_ref: str,
    expected_task_ids: list[str] | None,
) -> PublicationHistory:
    """Fail closed unless the publication range is one deliverable commit per Task."""

    root = Path(source_root).resolve()
    _require_clean(root)
    tip = _git(root, "rev-parse", "--verify", f"{source_ref}^{{commit}}").stdout.strip()
    base = _git(root, "rev-parse", "--verify", f"{base_ref}^{{commit}}").stdout.strip()
    from cascade.stacked_dispatch import _dispatch_record, read_feature_dispatch_selection

    trunk = locate_trunk(root)
    selection = read_feature_dispatch_selection(feature_id, root=trunk)
    retargeted = (_dispatch_record(trunk, feature_id) or {}).get("accepted_merge")
    if selection and (selection.predecessor_id or retargeted):
        entry = get_integration_worktree(trunk, "feature", feature_id)
        planning = _publication_root(trunk, entry.path if entry else root)
        owned = _completed_task_ids(feature_id, planning, root=trunk)
        target = _optional_ref(root, f"refs/heads/{selection.base_branch}")
        source = _optional_ref(root, f"refs/heads/{integration_branch('feature', feature_id)}")
        stack_publication_evidence(trunk, feature_id, (), owned, source or tip, target or base)
    merge_base = _git(root, "merge-base", "--all", base, tip, check=False)
    if merge_base.returncode != 0 or not merge_base.stdout.strip():
        raise GitError(f"{source_ref} has no merge base with {base_ref}")
    if len(merge_base.stdout.split()) != 1:
        raise GitError(f"{feature_id}: resolve ambiguous publication base for {source_ref} and {base_ref}")
    base_sha = merge_base.stdout.strip()
    commits = tuple(
        line
        for line in _git(root, "rev-list", "--reverse", f"{base_sha}..{tip}").stdout.splitlines()
        if line
    )
    trailer_ids = tuple(normalized_task_commit_id(root, sha) for sha in commits)
    if len(set(trailer_ids)) != len(trailer_ids):
        raise GitError("feature publication repeats a Cascade-Task trailer")
    if expected_task_ids is not None and set(trailer_ids) != set(expected_task_ids):
        raise GitError(
            "feature publication task mismatch: "
            f"expected {sorted(expected_task_ids)}, found {sorted(trailer_ids)}"
        )
    _require_clean(root)
    if (
        _git(root, "rev-parse", "--verify", f"{source_ref}^{{commit}}").stdout.strip() != tip
        or _git(root, "rev-parse", "--verify", f"{base_ref}^{{commit}}").stdout.strip() != base
    ):
        raise GitError(f"{feature_id}: publication refs moved, retry validation of {source_ref} and {base_ref}")
    return PublicationHistory(
        base_sha=base_sha,
        tip_sha=tip,
        task_ids=trailer_ids,
        commits=commits,
    )


def normalized_task_commit_id(root: Path, sha: str) -> str:
    """Read the identity of a single deliverable Task commit from Git."""
    parents = _git(root, "show", "-s", "--format=%P", sha).stdout.split()
    if len(parents) != 1:
        raise GitError(f"feature publication contains merge commit {sha[:12]}")
    task_ids = _task_trailers(_git(root, "show", "-s", "--format=%B", sha).stdout)
    if len(task_ids) != 1:
        raise GitError(f"feature publication commit {sha[:12]} needs exactly one Cascade-Task trailer")
    paths = _git(
        root, "diff-tree", "--no-commit-id", "--name-only", "-r", sha,
    ).stdout.splitlines()
    if not paths or all(path.startswith(_LIFECYCLE_PREFIXES) for path in paths):
        raise GitError(f"feature publication commit {sha[:12]} is lifecycle-only")
    return task_ids[0]


def _completed_task_ids(feature_id: str, feature_root: Path, *, root: Path) -> list[str]:
    from cascade.board.gitutil import head_sha
    from cascade.cancellation_feedback import cancellation_satisfies_closeout
    from cascade.review_limit_replacement import (
        review_limit_replacement_satisfies_closeout,
    )

    board = list_board(feature_root)
    try:
        feature = read_doc(feature_id, root=feature_root)
    except NotFound as exc:
        raise GitError(f"feature plan missing: {feature_id}") from exc
    ids = list(dict.fromkeys([*feature.meta.children, *(row.child_id for row in feature.meta.cancellation_feedback)]))
    for task_id, meta in board.by_id.items():
        if meta.tier == "task" and meta.parent == feature_id and task_id not in ids:
            ids.append(task_id)
    revision = head_sha(feature_root)
    completed = []
    for task_id in ids:
        meta = board.by_id.get(task_id)
        if meta is not None and meta.status == "cancelled":
            if cancellation_satisfies_closeout(meta, feature.meta, root=root):
                continue
            if revision is not None and review_limit_replacement_satisfies_closeout(
                meta,
                feature.meta,
                board,
                repo=root,
                evidence_root=feature_root,
                revision=revision,
            ):
                continue
        if meta is None or meta.status != "completed" or meta.path.parent.name != "3_completed":
            raise GitError(f"feature publication requires completed or reconciled child {task_id}")
        completed.append(task_id)
    if revision is None or head_sha(feature_root) != revision:
        raise GitError(f"{feature_id}: Feature owner moved during completed Task selection")
    return completed


def _task_deliverable_commit(root: Path, task_id: str) -> str:
    branch = integration_branch("task", task_id)
    candidates: list[str] = []
    result = _git(root, "log", "--format=%H", "--fixed-strings",
                  f"--grep={_TRAILER} {task_id}", branch, check=False)
    if result.returncode != 0:
        raise GitError(f"task branch missing: {branch}")
    for sha in result.stdout.splitlines():
        body = _git(root, "show", "-s", "--format=%B", sha).stdout
        if _task_trailers(body) == [task_id]:
            candidates.append(sha)
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        # Recovery is additive: preserve the original Task history, and fold
        # only the exact validated range into the Feature's publication commit.
        receipt_commit = _validated_receipt_deliverable(root, task_id, branch, aggregate=True)
        if receipt_commit is not None:
            return receipt_commit
    if not candidates:
        receipt_commit = _validated_receipt_deliverable(root, task_id, branch)
        if receipt_commit is None:
            receipt_commit = _validated_receipt_deliverable(root, task_id, branch, aggregate=True)
        if receipt_commit is not None:
            return receipt_commit
    if len(candidates) != 1:
        raise GitError(
            f"{branch} must contain exactly one commit with Cascade-Task: {task_id}; "
            f"found {len(candidates)}"
        )
    raise AssertionError("unreachable")


def _validated_receipt_deliverable(root: Path, task_id: str, branch: str, *, aggregate: bool = False) -> str | None:
    """Recover one legacy deliverable from durable final-validation evidence."""

    action = load_action(f"{task_id}:queued_merge", root=locate_trunk(root))
    if not isinstance(action, dict) or action.get("action_kind") != "queued_task_merge":
        return None
    metadata = action.get("metadata")
    evidence = metadata.get("final_validation") if isinstance(metadata, dict) else None
    if not isinstance(evidence, dict) or evidence.get("task_id") != task_id:
        return None
    validated_sha = evidence.get("deliverable_sha")
    feature_base_sha = evidence.get("feature_base_sha")
    if not isinstance(validated_sha, str) or not isinstance(feature_base_sha, str):
        return None
    if not _commit_exists(root, validated_sha) or not _commit_exists(root, feature_base_sha):
        return None
    if not _is_ancestor(root, validated_sha, branch):
        from cascade.workspace.branch_synchronization import same_delivery_commit

        live = _git(root, "rev-parse", "--verify", branch).stdout.strip()
        if not same_delivery_commit(root, validated_sha, live):
            return None
        validated_sha = live
    if not _is_ancestor(root, validated_sha, "HEAD"):
        return None

    if aggregate:
        if not _is_ancestor(root, feature_base_sha, validated_sha):
            return None
        paths = _git(root, "diff", "--name-only", feature_base_sha, validated_sha).stdout.splitlines()
        if not paths or all(path.startswith(_LIFECYCLE_PREFIXES) for path in paths):
            return None
        return validated_sha

    parents = _git(root, "show", "-s", "--format=%P", validated_sha).stdout.split()
    if len(parents) == 1:
        candidate = validated_sha
    elif len(parents) == 2 and parents.count(feature_base_sha) == 1:
        candidate = parents[0] if parents[1] == feature_base_sha else parents[1]
    else:
        return None
    candidate_parents = _git(root, "show", "-s", "--format=%P", candidate).stdout.split()
    if len(candidate_parents) != 1 or not _is_ancestor(root, candidate, branch):
        return None
    paths = [
        path
        for path in _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", candidate).stdout.splitlines()
        if path
    ]
    if not paths or all(path.startswith(_LIFECYCLE_PREFIXES) for path in paths):
        return None
    return candidate


def _commit_exists(root: Path, sha: str) -> bool:
    return _git(root, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode == 0


def _build_publication_tail(
    root: Path,
    *,
    base_sha: str,
    final_tree_ref: str,
    task_ids: list[str],
    task_commits: list[str],
) -> str:
    # Child numbering is planning order, not integration order. In particular,
    # a repaired Task's validated merge can already contain a sibling that
    # finished first. Replay ancestors first so its patch base is represented
    # and snapshot fallback never mistakes that sibling for unpublished work.
    deliveries = dict(zip(task_commits, task_ids, strict=True))
    if len(deliveries) != len(task_ids):
        raise GitError("publication tasks must have distinct deliverable commits")
    if any(not _is_ancestor(root, sha, final_tree_ref) for sha in deliveries):
        raise GitError("publication task deliverable is not integrated into the final Feature tree")
    predecessors = {
        sha: {other for other in deliveries if other != sha and _is_ancestor(root, other, sha)}
        for sha in deliveries
    }
    remaining = list(task_commits)
    ordered: list[str] = []
    while remaining:
        # Stable topological order: unrelated Tasks retain the existing replay
        # order, including its already-reviewed conflict-resolution snapshots.
        source = next(sha for sha in remaining if not predecessors[sha].intersection(remaining))
        ordered.append(source)
        remaining.remove(source)
    task_commits = ordered
    task_ids = [deliveries[sha] for sha in ordered]
    with tempfile.TemporaryDirectory(prefix="cascade-publish-") as tmp:
        index = str(Path(tmp) / "index")
        # Retries of a pushed candidate must recover the same commit IDs.
        stamp = _git(root, "show", "-s", "--format=%cI", final_tree_ref).stdout.strip()
        env = {**os.environ, "GIT_INDEX_FILE": index, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        _git_env(root, env, "read-tree", base_sha)
        parent = base_sha
        for position, (task_id, source_sha) in enumerate(zip(task_ids, task_commits, strict=True)):
            if position == len(task_ids) - 1:
                _git_env(root, env, "read-tree", final_tree_ref)
            else:
                action = load_action(f"{task_id}:queued_merge", root=locate_trunk(root)) or {}
                evidence = (action.get("metadata") or {}).get("final_validation") or {}
                if evidence.get("deliverable_sha") == source_sha and evidence.get("task_id") == task_id:
                    patch_base = evidence.get("feature_base_sha")
                    if not isinstance(patch_base, str) or not _is_ancestor(root, patch_base, source_sha):
                        raise GitError(f"task deliverable {source_sha[:12]} lacks its validated Feature base")
                else:
                    source_parent = _git(root, "show", "-s", "--format=%P", source_sha).stdout.split()
                    if len(source_parent) != 1:
                        raise GitError(f"task deliverable {source_sha[:12]} is not linear")
                    patch_base = source_parent[0]
                patch = subprocess.run(
                    ["git", "diff", "--binary", patch_base, source_sha],
                    cwd=root,
                    capture_output=True,
                )
                if patch.returncode != 0:
                    raise GitError("could not read task deliverable patch")
                applied = subprocess.run(
                    ["git", "apply", "--cached", "--3way", "-"],
                    cwd=root,
                    env=env,
                    input=patch.stdout,
                    capture_output=True,
                )
                if applied.returncode != 0:
                    # Concurrent Tasks may edit the same lines. The integration
                    # merge already contains the reviewed resolution, so use
                    # its tree instead of trying to resolve the patch again.
                    snapshot = _integration_merge_snapshot(
                        root, source_sha, final_tree_ref, task_commits[position + 1 :]
                    )
                    if snapshot is None:
                        raise GitError(
                            applied.stderr.decode(errors="replace").strip()
                            or f"could not fold {task_id} into publication history"
                        )
                    _git_env(root, env, "read-tree", "--reset", snapshot)
            tree = _git_env(root, env, "write-tree").stdout.strip()
            title = read_doc(task_id, root=root).meta.title
            message = f"task/{task_id}: {title}\n\n{_TRAILER} {task_id}\n"
            parent = _git_env(root, env, "commit-tree", tree, "-p", parent, "-m", message).stdout.strip()
        return parent


def _integration_merge_snapshot(
    root: Path,
    source_sha: str,
    final_ref: str,
    later_task_commits: list[str],
) -> str | None:
    """Find the merge that integrated a Task before any later Task landed."""

    merges = _git(root, "rev-list", "--merges", "--reverse", final_ref).stdout.splitlines()
    for merge_sha in merges:
        parents = _git(root, "show", "-s", "--format=%P", merge_sha).stdout.split()
        if len(parents) != 2:
            continue
        source_in_parents = [_is_ancestor(root, source_sha, parent) for parent in parents]
        if source_in_parents.count(True) != 1:
            continue
        if any(_is_ancestor(root, later_sha, merge_sha) for later_sha in later_task_commits):
            break
        return merge_sha
    # A fast-forward has no integration merge. Its validated source tree is
    # the integration snapshot, provided it precedes every later Task.
    if _is_ancestor(root, source_sha, final_ref) and not any(
        _is_ancestor(root, later_sha, source_sha) for later_sha in later_task_commits
    ):
        return source_sha
    return None


def _task_trailers(message: str) -> list[str]:
    return [line.removeprefix(_TRAILER).strip() for line in message.splitlines() if line.startswith(_TRAILER)]


def _require_clean(root: Path) -> None:
    dirty = _git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    if dirty:
        raise GitError("feature worktree has tracked changes; refusing publication rewrite")


def _optional_ref(root: Path, ref: str) -> str | None:
    result = _git(root, "show-ref", "--verify", "--hash", ref, check=False)
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else None


def _publication_pair(root: Path, prefix: str, base: str, current: str) -> tuple[str, str] | None:
    original = _optional_ref(root, prefix + "/original")
    normalized = _optional_ref(root, prefix + "/normalized")
    if not original or not normalized or not _is_ancestor(root, normalized, current):
        return None
    if not _is_ancestor(root, base, original):
        return None
    trees = _git(root, "rev-parse", f"{original}^{{tree}}", f"{normalized}^{{tree}}").stdout.split()
    return (original, normalized) if len(trees) == 2 and trees[0] == trees[1] else None


def publication_original_tip(
    feature_id: str, *, root: Path, active_path: Path | None = None,
) -> str | None:
    """Follow exact tree-preserving rewrites while the active path survives."""
    entry = get_integration_worktree(locate_trunk(root), "feature", feature_id)
    if entry is None or entry.path.resolve() != root.resolve():
        return None
    branch = f"refs/heads/{integration_branch('feature', feature_id)}"
    if _git(root, "symbolic-ref", "-q", "HEAD", check=False).stdout.strip() != branch:
        return None
    dispatch = f"refs/cascade/publication-dispatch/{feature_id}"
    current = _optional_ref(root, branch)
    prefix = dispatch
    seen = set()
    proven = None
    while current and current not in seen:
        seen.add(current)
        pair = _publication_pair(root, prefix, entry.base_sha, current)
        if not pair:
            break
        original, normalized = pair
        if current != normalized:
            if active_path is None:
                break
            # A merged Epic usually has only the backlog copy. Compare the
            # owner's path at each step on the actual Feature spine.
            lineage = _git(
                root, "rev-list", "--first-parent", "--parents", f"{normalized}..{current}",
            ).stdout.splitlines()
            if not lineage or lineage[-1].split()[1:2] != [normalized]:
                break
            changes = _git(
                root, "--literal-pathspecs", "log", "--first-parent", "--diff-merges=first-parent",
                "--no-renames", "--diff-filter=ADT", "--format=%H", "-1",
                f"{normalized}..{current}", "--", active_path.as_posix(),
            )
            if changes.stdout.strip():
                break
        proven = current = original
        prefix = f"{dispatch}/prior/{original}"
    return proven


def _recovery_ref(feature_id: str) -> str:
    return f"refs/cascade/publication-recovery/{feature_id}"


def _is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    return _git(root, "merge-base", "--is-ancestor", ancestor, descendant, check=False).returncode == 0


def _is_ordinary_checkpoint(
    root: Path, trunk: Path, feature_id: str, task_ids: list[str], base: str, tip: str
) -> bool:
    """Distinguish original integrated Task commits from a partial publication."""
    from cascade.review import review_record_for_feature

    tagged_commits: dict[str, list[str]] = {}
    # Fetch identities and full messages together. NUL separates records
    # even when a Task message contains blank lines or trailer-like text.
    log = _git(root, "log", "--no-show-signature", "-z", "--format=%H%x00%B", f"{base}..{tip}").stdout
    fields = log.split("\0")
    if fields.pop() or len(fields) % 2:
        return False
    for sha, message in zip(fields[::2], fields[1::2], strict=True):
        trailers = _task_trailers(message)
        if not trailers:
            continue
        if len(trailers) != 1 or trailers[0] not in task_ids:
            return False
        tagged_commits.setdefault(trailers[0], []).append(sha)
    if review_record_for_feature(feature_id, root=trunk) is not None:
        return False
    if not tagged_commits:
        return True

    for task_id, commits in tagged_commits.items():
        action = load_action(f"{task_id}:queued_merge", root=trunk) or {}
        if action.get("action_kind") != "queued_task_merge" or action.get("recovery_state") != "completed":
            return False
        evidence = (action.get("metadata") or {}).get("final_validation") or {}
        deliverable = evidence.get("deliverable_sha")
        feature_base = evidence.get("feature_base_sha")
        if (
            evidence.get("task_id") != task_id
            or not isinstance(deliverable, str)
            or not isinstance(feature_base, str)
            or not all(_is_ancestor(root, sha, deliverable) for sha in commits)
        ):
            return False
        # A matching successful delivery action binds the Task's validated
        # history to its actual Feature merge, which must be in the checkpoint.
        merges = {
            merge_sha for attempt in action.get("attempts", [])
            if attempt.get("outcome") == "succeeded"
            and (completion := attempt.get("completion_metadata") or {}).get("task_id") == task_id
            and completion.get("branch") == integration_branch("task", task_id)
            and completion.get("target_branch") == integration_branch("feature", feature_id)
            and isinstance(merge_sha := completion.get("merge_sha"), str)
            and _is_ancestor(root, feature_base, merge_sha)
            and _is_ancestor(root, deliverable, merge_sha)
            and _is_ancestor(root, merge_sha, tip)
        }
        if len(merges) != 1:
            return False
    return True


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8"
    )
    if check and result.returncode != 0:
        raise GitError((result.stderr or result.stdout).strip() or f"git {' '.join(args)} failed")
    return result


def _git_env(
    root: Path, env: dict[str, str], *args: str
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise GitError((result.stderr or result.stdout).strip() or f"git {' '.join(args)} failed")
    return result
