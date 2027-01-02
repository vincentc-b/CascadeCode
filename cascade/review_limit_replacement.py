"""Shared proof for automatic Task review-limit replacement."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cascade.board.errors import BoardError, GitError
from cascade.board.store import read_doc_in_worktree
from cascade.watchdog.events import read_events


def review_limit_replacement_satisfies_closeout(
    child,
    parent,
    board,
    *,
    repo: Path,
    evidence_root: Path | None = None,
    revision: str | None = None,
    retirement: bool = False,
) -> bool:
    """Prove one automatic review-limit replacement at a pinned owner tree.

    This is deliberately separate from operator cancellation disposition.  Both
    Boss closeout and Feature publication call this exact proof so a cancelled
    original is omitted from publication only when its reviewed replacement is
    physically complete and its delivery remains in the pinned Feature tree.
    """
    from cascade.board.gitutil import has_git, head_sha
    from cascade.workspace.integration_worktree import resolve_mutation_owner

    request_id = child.cancellation_request_id or ""
    prefix = "task-review:"
    replacement_id = request_id[len(prefix):] if request_id.startswith(prefix) else ""
    replacement = board.by_id.get(replacement_id)
    expected_root = evidence_root
    try:
        if expected_root is None:
            expected_root = resolve_mutation_owner(
                parent.id, trunk=repo, tier="feature", readonly=True,
            )
        pinned = revision or head_sha(expected_root)
        if (
            not replacement_id
            or request_id != f"{prefix}{replacement_id}"
            or replacement_id == child.id
            or child.tier != "task"
            or child.parent != parent.id
            or child.status != "cancelled"
            or child.path.parent.name != "3_completed"
            or child.cancellation_step != "complete"
            or child.cancellation_error is not None
            or not (child.cancellation_reason or "").startswith(
                f"Feature requested replacement by {replacement_id}."
            )
            or replacement is None
            or replacement.tier != "task"
            or replacement.parent != parent.id
            or replacement.status != "completed"
            or replacement.path.parent.name != "3_completed"
            or pinned is None
            or not has_git(expected_root)
        ):
            return False

        committed_parent = read_doc_in_worktree(parent.id, expected_root, rev=pinned).meta
        committed_child = read_doc_in_worktree(child.id, expected_root, rev=pinned).meta
        committed_replacement = read_doc_in_worktree(
            replacement_id, expected_root, rev=pinned,
        ).meta
        if any(
            (
                observed.id,
                observed.tier,
                observed.parent,
                observed.status,
                observed.cancellation_request_id,
                observed.cancellation_step,
                observed.cancellation_error,
                observed.cancellation_reason,
                observed.cancelled_at,
                observed.path.resolve(),
            )
            != (
                committed.id,
                committed.tier,
                committed.parent,
                committed.status,
                committed.cancellation_request_id,
                committed.cancellation_step,
                committed.cancellation_error,
                committed.cancellation_reason,
                committed.cancelled_at,
                committed.path.resolve(),
            )
            for observed, committed in (
                (parent, committed_parent),
                (child, committed_child),
                (replacement, committed_replacement),
            )
        ):
            return False

        events, offset = read_events(parent.id, 0, root=repo)
        if retirement and not events and not offset:
            # Watchdog prunes a completed Feature's queue after its checkout
            # retires. Never substitute a receipt for a live or partial trail.
            return _retired_feature_delivery(
                repo, parent, board, committed_child, committed_replacement,
                expected_root, pinned,
            )

        terminal_review = None
        mint_index = None
        replacement_review = None
        merge_event = None
        for index, event in enumerate(events):
            payload = event.payload
            if (
                event.type == "TaskReviewRequested"
                and payload.get("feature_id") == parent.id
                and payload.get("task_id") == child.id
                and isinstance(payload.get("round"), int)
                and isinstance(payload.get("limit"), int)
                and payload["limit"] >= 0
                and payload["round"] == payload["limit"]
                and (
                    (payload.get("evidence") or {}).get("task_id") == child.id
                    # Failed attempts have no validated commit to review.
                    or (payload.get("failure") and not payload.get("evidence"))
                )
            ):
                terminal_review = index
            elif (
                event.type == "TasksMinted"
                and payload.get("feature_id") == parent.id
                and payload.get("task_ids") == [replacement_id]
                and terminal_review is not None
                and index > terminal_review
            ):
                if mint_index is not None:
                    return False
                mint_index = index
            elif (
                event.type == "TaskReviewRequested"
                and payload.get("feature_id") == parent.id
                and payload.get("task_id") == replacement_id
                and (payload.get("evidence") or {}).get("task_id") == replacement_id
                and mint_index is not None
                and index > mint_index
            ):
                replacement_review = (index, payload["evidence"])
            elif event.type == "TaskMerged" and payload.get("task_id") == replacement_id:
                if merge_event is not None:
                    return False
                merge_event = (index, payload)

        if (
            terminal_review is None
            or mint_index is None
            or replacement_review is None
            or merge_event is None
            or not (terminal_review < mint_index < replacement_review[0] < merge_event[0])
        ):
            return False
        evidence = replacement_review[1]
        payload = merge_event[1]
        base = evidence.get("feature_base_sha")
        source = evidence.get("deliverable_sha")
        merge = payload.get("merge_sha")
        if (
            payload.get("branch") != f"task/{replacement_id}"
            or payload.get("target_branch") != f"feat/{parent.id}"
            or not all(
                isinstance(value, str)
                and len(value) == 40
                and all(char in "0123456789abcdef" for char in value)
                for value in (base, source, merge)
            )
        ):
            return False
        parents = subprocess.run(
            ["git", "show", "-s", "--format=%P", merge],
            cwd=expected_root,
            text=True,
            capture_output=True,
            check=False,
        )
        retained = subprocess.run(
            ["git", "merge-base", "--is-ancestor", merge, pinned],
            cwd=expected_root,
            text=True,
            capture_output=True,
            check=False,
        )
        if parents.returncode != 0 or parents.stdout.strip().split() != [base, source]:
            return False
        delivery_retained = _reviewed_delivery_retained(
            expected_root,
            original_base=base,
            original_merge=merge,
            pinned=pinned,
        )
        return delivery_retained and (
            retained.returncode == 0
            or _normalized_review_delivery_retained(
                expected_root,
                replacement_id=replacement_id,
                original_base=base,
                original_merge=merge,
                pinned=_publication_tip(repo, parent, pinned),
            )
        )
    except (AttributeError, BoardError, OSError, TypeError, ValueError, KeyError):
        return False


def _retired_feature_delivery(
    repo: Path, feature, board, child, replacement, root: Path, pinned: str,
) -> bool:
    """Recheck a retired Feature's accepted publication during Epic cleanup."""
    from cascade.feature.publication import _LIFECYCLE_PREFIXES, _git, validate_feature_publication
    from cascade.review import _completed_direct_review, _git_ref_ancestor, review_record_for_feature

    record = review_record_for_feature(feature.id, root=repo)
    if (
        not record
        or not _completed_direct_review(
            feature.id, record, board, repo, observed_target=record.get("observed_target_sha"),
        )
        or not _git_ref_ancestor(repo, record["accepted_source_head"], record["accepted_merge_sha"])
        or not _git_ref_ancestor(repo, record["accepted_merge_sha"], pinned)
    ):
        return False
    publication = validate_feature_publication(
        feature.id, source_root=root, source_ref=record["accepted_source_head"],
        base_ref=record["accepted_target_head"], expected_task_ids=None,
    )
    if replacement.id not in publication.task_ids or child.id in publication.task_ids:
        return False
    cards = [doc.path.relative_to(root).as_posix() for doc in (child, replacement)]
    if _git(
        root, "--literal-pathspecs", "diff", "--quiet", publication.tip_sha, pinned, "--", *cards,
        check=False,
    ).returncode:
        return False

    # Without the original review events, require exact retention of every
    # delivered path, including deletions. Board changes cannot mask a revert.
    commit = publication.commits[publication.task_ids.index(replacement.id)]
    changed = _git(root, "diff", "--name-only", "--no-renames", "-z", f"{commit}^", commit)
    paths = [
        path for path in changed.stdout.split("\0")
        if path and not path.startswith(_LIFECYCLE_PREFIXES)
    ]
    return bool(paths) and _git(
        root, "--literal-pathspecs", "diff", "--quiet", commit, pinned, "--", *paths, check=False,
    ).returncode == 0


def _publication_tip(repo: Path, feature, pinned: str) -> str:
    """Find the Feature's first-parent history when checking a downstream tree."""
    from cascade.review import _git_ref_ancestor, _proven_acceptance, review_record_for_feature

    review = review_record_for_feature(feature.id, root=repo)
    if (
        review and review.get("source_branch") == f"feat/{feature.id}"
        and review.get("target_branch") == f"epic/{feature.parent}"
        and _proven_acceptance(review, repo)
        and _git_ref_ancestor(repo, review["accepted_source_head"], review["accepted_merge_sha"])
        and _git_ref_ancestor(repo, review["accepted_merge_sha"], pinned)
    ):
        # The native PR merge puts the published Task commits on a side branch.
        # Board and retention checks still use the actual destination revision.
        return review["accepted_source_head"]
    return pinned


def _stable_patch_id(root: Path, before: str, after: str) -> str | None:
    from cascade.feature.publication import _LIFECYCLE_PREFIXES

    # Publication folds board updates into the last Task commit. Compare the
    # deliverable on both sides using the publisher's definition of lifecycle
    # paths. The pinned board documents are verified separately above.
    exclusions = [f":(top,exclude,literal){path}" for path in _LIFECYCLE_PREFIXES]
    diff = subprocess.run(
        ["git", "diff", "--binary", before, after, "--", *exclusions],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if diff.returncode != 0 or not diff.stdout:
        return None
    patch = subprocess.run(
        ["git", "patch-id", "--stable"],
        cwd=root,
        input=diff.stdout,
        capture_output=True,
        check=False,
    )
    fields = patch.stdout.decode().split()
    return fields[0] if patch.returncode == 0 and len(fields) == 2 else None


def _reviewed_delivery_retained(
    root: Path,
    *,
    original_base: str,
    original_merge: str,
    pinned: str,
) -> bool:
    reverse = subprocess.run(
        ["git", "merge-tree", original_merge, pinned, original_base],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return reverse.returncode == 0 and bool(reverse.stdout)


def _normalized_review_delivery_retained(
    root: Path,
    *,
    replacement_id: str,
    original_base: str,
    original_merge: str,
    pinned: str,
) -> bool:
    from cascade.feature.publication import normalized_task_commit_id

    patch_id = _stable_patch_id(root, original_base, original_merge)
    common = subprocess.run(
        ["git", "merge-base", original_base, pinned],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if patch_id is None or common.returncode != 0 or not common.stdout.strip():
        return False
    history = subprocess.run(
        [
            "git", "rev-list", "--first-parent", "--reverse",
            f"{common.stdout.strip()}..{pinned}",
        ],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if history.returncode != 0:
        return False
    matches: list[str] = []
    for sha in history.stdout.splitlines():
        try:
            task_id = normalized_task_commit_id(root, sha)
        except GitError:
            continue
        parent = subprocess.run(
            ["git", "rev-parse", f"{sha}^"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )
        if (
            task_id == replacement_id
            and parent.returncode == 0
            and _stable_patch_id(root, parent.stdout.strip(), sha) == patch_id
        ):
            matches.append(sha)
    return len(matches) == 1
