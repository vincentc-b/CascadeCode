"""Stacked feature dispatch: base selection, durable state, and completion gates (feat_007_001)."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path

from cascade.board.types import BoardIndex, WorkMeta
from cascade.dependency_evaluation import evaluate_dependencies
from cascade.war_room.room_settings import effective_stacked_pr_enabled
from cascade.workspace.integration_worktree import (
    integration_branch,
    locate_trunk,
    merged_board,
)
from cascade.watchdog.lock import process_lock


@dataclass(frozen=True)
class FeatureDispatchSelection:
    feature_id: str
    base_branch: str
    predecessor_id: str | None
    # A parallel stack targets the Epic for review but starts at a local
    # combination of this Epic revision and the published Feature revisions.
    stack_heads: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class FeatureDispatchPlan:
    ok: bool
    reason: str | None = None
    selection: FeatureDispatchSelection | None = None
    detail: str | None = None
    checkout_sha: str | None = None


@dataclass(frozen=True)
class FeatureDispatchBlockers:
    """Feature identities currently occupying serial dispatch gates.

    Execution and review are deliberately separate: an active sibling is work
    in progress, while a completed/backlog feature with an open review is
    waiting for merge/review.  ``pending_review_ids`` can also contain a
    declared feature dependency outside this Epic because that review is a
    canonical merge gate, but only same-Epic IDs appear in
    ``pending_sibling_review_ids``.
    """

    active_execution_ids: tuple[str, ...] = ()
    pending_review_ids: tuple[str, ...] = ()
    pending_sibling_review_ids: tuple[str, ...] = ()

    @property
    def blocking_sibling_ids(self) -> tuple[str, ...]:
        return tuple(
            sorted(set(self.active_execution_ids) | set(self.pending_sibling_review_ids))
        )


def _state_path(trunk: Path) -> Path:
    return trunk / ".cascade" / "feature_dispatch.json"


def _load(trunk: Path) -> dict[str, dict[str, object]]:
    path = _state_path(trunk)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    features = raw.get("features")
    if not isinstance(features, dict):
        return {}
    out: dict[str, dict[str, object]] = {}
    for key, value in features.items():
        if isinstance(key, str) and isinstance(value, dict):
            out[key] = dict(value)
    return out


def _save(trunk: Path, features: dict[str, dict[str, object]]) -> None:
    path = _state_path(trunk)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"features": features}
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(path)


def read_feature_dispatch_selection(
    feature_id: str, *, root: Path
) -> FeatureDispatchSelection | None:
    trunk = locate_trunk(root)
    record = _load(trunk).get(feature_id)
    if not record:
        return None
    base = str(record.get("base_branch") or "").strip()
    if not base:
        return None
    predecessor = record.get("predecessor_id")
    pred_id = str(predecessor).strip() if isinstance(predecessor, str) and predecessor else None
    return FeatureDispatchSelection(
        feature_id=feature_id,
        base_branch=base,
        predecessor_id=pred_id,
        stack_heads=tuple(
            (pin[0], pin[1]) for pin in (record.get("stack_heads") or [])
            if isinstance(pin, list) and len(pin) == 2 and all(isinstance(part, str) for part in pin)
        ),
    )


def persist_feature_dispatch_selection(
    selection: FeatureDispatchSelection, *, root: Path
) -> None:
    trunk = locate_trunk(root)
    with process_lock:
        features = _load(trunk)
        features[selection.feature_id] = {
            "predecessor_id": selection.predecessor_id,
            "base_branch": selection.base_branch,
        }
        if selection.stack_heads:
            features[selection.feature_id]["stack_heads"] = list(selection.stack_heads)
        _save(trunk, features)


def feature_pull_request_linked(feature_id: str, *, root: Path) -> bool:
    from cascade.review import review_record_for_feature

    record = review_record_for_feature(feature_id, root=root)
    if record is None:
        return False
    url = str(record.get("url") or "").strip()
    return bool(url)


def refusal_if_feature_completion_without_pr(feature_id: str, *, root: Path) -> str | None:
    from cascade.review import review_enabled

    from cascade.board.context import get_project_context

    trunk = locate_trunk(root)
    # In a split workspace the planning card lives in tracking, while the
    # product checkout owns the forge connection and its review records.
    project = get_project_context()
    if project and trunk == project.tracking.root.resolve():
        trunk = project.target.root.resolve()
    if not review_enabled(trunk):
        return None
    if feature_pull_request_linked(feature_id, root=trunk):
        return None
    return "feature_pull_request_required"


def direct_feature_predecessors(meta: WorkMeta, board: BoardIndex) -> list[str]:
    preds: list[str] = []
    for dep_id in meta.depends_on:
        dep = board.by_id.get(dep_id)
        if dep is not None and dep.tier == "feature":
            preds.append(dep_id)
    return preds


def registered_stack_route(
    feature: WorkMeta, predecessor_id: str, record: dict[str, object], *, root: Path,
) -> bool:
    """A publication stack can order independent siblings after both started."""
    if predecessor_id in feature.depends_on:
        return True
    from cascade.review import _git_ancestor

    saved = _dispatch_record(locate_trunk(root), feature.id) or {}
    target = integration_branch("feature", predecessor_id)
    base = saved.get("publication_base")
    return bool(
        feature.id != predecessor_id
        and saved.get("predecessor_id") == predecessor_id
        and saved.get("base_branch") == target == record.get("target_branch")
        and record.get("source_branch") == integration_branch("feature", feature.id)
        and base == record.get("target_head")
        and _git_ancestor(root, base, record.get("source_head"))
    )


def feature_dependency_ready(meta: WorkMeta, board: BoardIndex, *, root: Path) -> bool:
    return evaluate_dependencies(meta, root=root, board=board).satisfied


def epic_blocks_feature_dispatch(
    blocking_meta: WorkMeta,
    *,
    root: Path,
    epic_id: str,
    dispatching_feature_id: str | None = None,
    pending_review_ids: frozenset[str] | None = None,
) -> bool:
    """True when this sibling feature prevents another feature dispatch in the epic."""

    if blocking_meta.tier != "feature" or blocking_meta.parent != epic_id:
        return False
    if blocking_meta.path.parent.name == "2_active" and blocking_meta.status != "completed":
        return not effective_stacked_pr_enabled(dispatching_feature_id or blocking_meta.id, epic_id, root=root)
    pending = (
        blocking_meta.id in pending_review_ids
        if pending_review_ids is not None
        else _feature_delivery_blocks_execution(blocking_meta, root=root)
    )
    if pending:
        candidate = dispatching_feature_id or blocking_meta.id
        return not effective_stacked_pr_enabled(candidate, epic_id, root=root)
    return False


def feature_merge_gated(
    meta: WorkMeta,
    board: BoardIndex,
    *,
    root: Path,
    pending_review_ids: frozenset[str] | None = None,
) -> bool:
    """True when merge-gated dispatch rules block this feature (stacked opt-in off)."""

    if not meta.parent:
        return True
    return bool(
        feature_dispatch_blockers(
            meta, board, root=root, pending_review_ids=pending_review_ids
        ).pending_review_ids
    )


def feature_dispatch_blockers(
    meta: WorkMeta,
    board: BoardIndex,
    *,
    root: Path,
    pending_review_ids: frozenset[str] | None = None,
) -> FeatureDispatchBlockers:
    """Return all feature IDs blocking serial execution or merge/review.

    A caller-owned review snapshot avoids repeated registry reads during board
    polling.  This projection performs no Git ancestry or provider probes.
    """

    epic_id = meta.parent or ""
    if not epic_id:
        return FeatureDispatchBlockers()

    siblings = tuple(
        feature
        for feature in board.by_id.values()
        if feature.id != meta.id
        and feature.tier == "feature"
        and feature.parent == epic_id
    )
    active_ids = tuple(
        sorted(
            feature.id
            for feature in siblings
            if feature.path.parent.name == "2_active" and feature.status != "completed"
        )
    )

    if effective_stacked_pr_enabled(meta.id, epic_id, root=root):
        # Declared dependencies still gate execution. Independent teams may
        # work in parallel, even when their reviews will form one chain.
        return FeatureDispatchBlockers()

    candidates = {feature.id: feature for feature in siblings}
    candidates.setdefault(meta.id, meta)
    for dep_id in meta.depends_on:
        dep = board.by_id.get(dep_id)
        if dep is not None and dep.tier == "feature" and dep.id != meta.id:
            candidates.setdefault(dep.id, dep)

    if pending_review_ids is None:
        from cascade.review import (
            feature_delivery_satisfies_integration,
            feature_delivery_views,
        )

        deliveries = feature_delivery_views(set(candidates), root=root)
        review_ids = {
            feature_id
            for feature_id, candidate in candidates.items()
            if not feature_delivery_satisfies_integration(deliveries[feature_id])
            and (
                candidate.status in {"completed", "cancelled"}
                or deliveries[feature_id].get("phase") != "implementation_ready"
            )
        }
    else:
        review_ids = set(candidates).intersection(pending_review_ids)

    # An executing sibling's primary wait is execution.  Do not describe the
    # same identity a second time as a review wait until execution has ended.
    review_ids.difference_update(active_ids)
    sibling_ids = {feature.id for feature in siblings}
    return FeatureDispatchBlockers(
        active_execution_ids=active_ids,
        pending_review_ids=tuple(sorted(review_ids)),
        pending_sibling_review_ids=tuple(sorted(review_ids.intersection(sibling_ids))),
    )


def _feature_delivery_blocks_execution(meta: WorkMeta, *, root: Path) -> bool:
    """Project the serial gate without changing the explicit stacked exception."""

    from cascade.review import (
        feature_delivery_satisfies_integration,
        feature_delivery_view,
    )

    delivery = feature_delivery_view(meta.id, root=root)
    return not feature_delivery_satisfies_integration(delivery) and (
        meta.status in {"completed", "cancelled"}
        or delivery.get("phase") != "implementation_ready"
    )


def feature_dispatch_blocked_by_sibling(
    meta: WorkMeta,
    board: BoardIndex,
    *,
    root: Path,
    pending_review_ids: frozenset[str] | None = None,
) -> bool:
    if not meta.parent:
        return True
    blockers = feature_dispatch_blockers(
        meta, board, root=root, pending_review_ids=pending_review_ids
    )
    return bool(blockers.blocking_sibling_ids)


def plan_feature_dispatch(
    feature_id: str, meta: WorkMeta, board: BoardIndex, *, root: Path
) -> FeatureDispatchPlan:
    epic_id = meta.parent or ""
    if not epic_id:
        return FeatureDispatchPlan(ok=False, reason="bad_state")

    stacked = effective_stacked_pr_enabled(feature_id, epic_id, root=root)
    preds = direct_feature_predecessors(meta, board)
    bases = {
        pred_id: _stacked_predecessor_base(pred_id, board, root=root)
        for pred_id in preds
    } if stacked else {}
    if "missing_predecessor_pr_identity" in bases.values():
        return FeatureDispatchPlan(ok=False, reason="missing_predecessor_pr_identity")
    open_bases = {pred_id: branch for pred_id, branch in bases.items() if branch is not None}
    if stacked and any(
        branch != integration_branch("feature", pred)
        for pred, branch in open_bases.items()
    ):
        return FeatureDispatchPlan(
            ok=False, reason="unsupported_topology",
            detail=f"Feature team must verify original predecessor branches for {feature_id}: {open_bases}",
        )
    stack_heads = ()
    checkout_sha: str | None = None
    if stacked and len(preds) > 1 and open_bases:
        # Multiple declarations may describe one existing stack (A -> B,
        # C depends on A and B). Only select a head that actually contains all
        # required work; dependency declarations alone are not Git evidence.
        from cascade.review import review_record_for_feature

        reviews = {pred: review_record_for_feature(pred, root=root) for pred in open_bases}
        heads: dict[str, str] = {}
        covering = _covering_predecessor(
            open_bases, observed=heads, board=board, reviews=reviews,
            epic_branch=integration_branch("epic", epic_id),
            require_epic=len(open_bases) < len(bases),
            root=root,
        )
        if covering is not None:
            # Fork at the proven commit, never the private tail of that branch.
            checkout_sha = _published_head(reviews[covering], open_bases[covering])
            open_bases = {covering: open_bases[covering]}
        else:
            stack_heads = _parallel_stack_heads(open_bases, epic_id, board, reviews, root=root)
            if not stack_heads:
                observed = ", ".join(f"{name} {sha or 'unavailable'}" for name, sha in sorted(heads.items()))
                return FeatureDispatchPlan(
                    ok=False, reason="unsupported_topology",
                    detail=f"Feature team must refresh the published prerequisite revisions for "
                           f"{feature_id}. Check predecessor heads: {observed}",
                )
            open_bases = {}

    if not feature_dependency_ready(meta, board, root=root):
        return FeatureDispatchPlan(ok=False, reason="unmet_deps")

    epic_branch = integration_branch("epic", epic_id)
    predecessor_id: str | None = None
    base_branch = epic_branch

    if open_bases:
        predecessor_id, base_branch = next(iter(open_bases.items()))

    return FeatureDispatchPlan(
        ok=True,
        checkout_sha=checkout_sha,
        selection=FeatureDispatchSelection(
            feature_id=feature_id,
            base_branch=base_branch,
            predecessor_id=predecessor_id,
            stack_heads=stack_heads,
        ),
    )


def _before_feature_relocations(
    repo: Path, head: str, board: BoardIndex, epic_branch: str,
) -> str:
    """Peel only single-parent backlog removals with a live destination owner."""
    from cascade.board.errors import SchemaError
    from cascade.board.parse import parse_text
    from cascade.board.paths import filename_work_id
    from cascade.workspace.integration_worktree import get_integration_worktree

    seen: set[str] = set()
    while True:
        log = subprocess.check_output(
            ["git", "log", "-1", "--format=%P%n%s", "--name-status", "--no-renames", head],
            cwd=repo, text=True, timeout=5,
        ).splitlines()
        if len(log) != 4 or len(log[0].split()) != 1 or not log[3].startswith("D\t"):
            return head
        path = Path(log[3][2:])
        if path.parent != Path("docs/features/1_backlog") or path.suffix != ".md":
            return head
        moved = filename_work_id(path)
        if not moved or moved in seen or log[1] != f"docs: relocate {moved}":
            return head
        owner = board.by_id.get(moved)
        if (not owner or owner.tier != "feature" or owner.status not in {"active", "completed"}
                or not owner.parent or integration_branch("epic", owner.parent) != epic_branch):
            return head
        checkout = get_integration_worktree(repo, "feature", moved)
        if not checkout or not owner.path.is_relative_to(checkout.path) or not owner.path.is_file():
            return head
        original = subprocess.check_output(
            ["git", "show", f"{log[0]}:{path}"], cwd=repo, text=True, timeout=5,
        )
        try:
            prior = parse_text(original, path).meta
        except SchemaError:
            return head
        if (prior.id, prior.tier, prior.parent, prior.status) != (
            moved, "feature", owner.parent, "backlog",
        ):
            return head
        seen.add(moved)
        head = log[0]


def _published_head(record: dict[str, object] | None, branch: str) -> str | None:
    if (not record or record.get("closed") or not record.get("url")
            or record.get("source_branch") != branch):
        return None
    sha = record.get("source_head")
    return sha if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", sha) else None


def _covering_predecessor(
    branches: dict[str, str], *, epic_branch: str, require_epic: bool, root: Path,
    observed: dict[str, str] | None = None, board: BoardIndex | None = None,
    reviews: dict[str, dict[str, object] | None] | None = None,
) -> str | None:
    """Prove coverage from published commits while retaining local heads for race checks."""
    repo = locate_trunk(root)

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, text=True, timeout=5,
        )

    try:
        heads: dict[str, str] = {}
        required = list(branches.values())
        if require_epic:
            # Closed reviews live on the Epic. Do not pick an open stack that
            # predates accepted work from another declared predecessor.
            required.append(epic_branch)
        refs = git("for-each-ref", "--format=%(refname) %(objectname)",
                   *(f"refs/heads/{name}" for name in required))
        if refs.returncode:
            return None
        found = dict(line.split(" ", 1) for line in refs.stdout.splitlines())
        heads = {name: found.get(f"refs/heads/{name}", "") for name in required}
        if observed is not None:
            observed.update(heads)
        if not all(heads.values()) or len(set(branches.values())) != len(branches):
            return None
        # Completion and private notes can diverge after publication. Only
        # legacy stacks without any pins may rely on local branch ancestry.
        pinned = reviews is not None and any(
            (reviews.get(pred) or {}).get("source_head") is not None for pred in branches
        )
        if pinned and reviews is not None:
            for pred, name in branches.items():
                row = reviews.get(pred) or {}
                sha = _published_head(row, name)
                if (not sha or row.get("observed_review_state") == "merged"
                        or (board and board.by_id[pred].parent != epic_branch.removeprefix("epic/"))
                        or git("merge-base", "--is-ancestor", sha, heads[name]).returncode):
                    return None
                heads[name] = sha
        # Git returns the minimal set of heads unreachable from any other.
        # Only one independent head can cover the entire declared stack.
        independent = git("merge-base", "--independent", *heads.values())
        if independent.returncode:
            return None
        if not pinned and len(independent.stdout.split()) > 1 and board is not None:
            # Activation moves a sibling card out of its old checkout after
            # the next branch was cut. Keep the actual branch for dispatch.
            for name in branches.values():
                heads[name] = _before_feature_relocations(repo, heads[name], board, epic_branch)
            independent = git("merge-base", "--independent", *heads.values())
        if independent.returncode or len(independent.stdout.split()) != 1:
            return None
        candidates = [pred for pred, name in branches.items()
                      if heads[name] == independent.stdout.strip()]
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    return candidates[0] if len(candidates) == 1 else None


def _parallel_stack_heads(
    branches: dict[str, str], epic_id: str, board: BoardIndex,
    reviews: dict[str, dict[str, object] | None], *, root: Path,
) -> tuple[tuple[str, str], ...]:
    """Use published commits, excluding private work above each review."""

    repo = locate_trunk(root)
    epic = integration_branch("epic", epic_id)
    try:
        base = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"refs/heads/{epic}"],
            cwd=repo, text=True, stderr=subprocess.DEVNULL, timeout=5,
        ).strip()
        pins = [(epic, base)]
        for pred, branch in sorted(branches.items()):
            sha = _published_head(reviews.get(pred), branch)
            if board.by_id[pred].parent != epic_id or not sha:
                return ()
            if subprocess.run(
                ["git", "merge-base", "--is-ancestor", sha, f"refs/heads/{branch}"],
                cwd=repo, capture_output=True, timeout=5,
            ).returncode:
                return ()
            pins.append((branch, sha))
        return tuple(pins)
    except (OSError, subprocess.SubprocessError):
        return ()


def _combine_stack_heads(plan: FeatureDispatchPlan, *, root: Path) -> FeatureDispatchPlan:
    """Merge in a disposable detached checkout. Only the dependent takes the result."""
    assert plan.selection and plan.selection.stack_heads
    (_, epic_sha), *sources = plan.selection.stack_heads
    repo = locate_trunk(root)

    def git(path: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "-c", "rerere.enabled=false",
             "-c", "commit.gpgSign=false", "-c", "user.name=Cascade",
             "-c", "user.email=cascade@localhost", *args],
            cwd=path, capture_output=True, text=True, check=check, timeout=60,
        )

    try:
        with tempfile.TemporaryDirectory(prefix="cascade-stack-") as tmp:
            checkout = Path(tmp) / "join"
            git(repo, "worktree", "add", "--detach", str(checkout), epic_sha)
            try:
                for branch, sha in sources:
                    merge = git(checkout, "merge", "--no-ff", "-m",
                                f"Stack {branch} for {plan.selection.feature_id}", sha, check=False)
                    if merge.returncode:
                        paths = git(checkout, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
                        if paths:
                            return FeatureDispatchPlan(
                                False, "stack_merge_conflict",
                                detail=f"Resolve conflicts with {branch} in " + ", ".join(paths),
                            )
                        raise subprocess.CalledProcessError(merge.returncode, merge.args)
                tip = git(checkout, "rev-parse", "HEAD").stdout.strip()
                return replace(plan, checkout_sha=tip)
            finally:
                git(repo, "worktree", "remove", "--force", str(checkout))
    except (OSError, subprocess.SubprocessError):
        return FeatureDispatchPlan(
            False, "stack_merge_failed",
            detail="Could not combine the published prerequisite commits in a temporary checkout.",
        )


def ensure_feature_dispatch_selection(
    feature_id: str, meta: WorkMeta, board: BoardIndex, *, root: Path
) -> FeatureDispatchPlan:
    existing = read_feature_dispatch_selection(feature_id, root=root)
    plan = plan_feature_dispatch(feature_id, meta, board, root=root)
    if plan.ok and plan.selection is not None:
        if existing is not None and existing != plan.selection:
            from cascade.workspace.integration_worktree import get_integration_worktree

            # A persisted choice alone is not proof that a checkout was created.
            # Replan before branch creation; never silently change an existing
            # worktree's base after an interrupted activation.
            if get_integration_worktree(root, "feature", feature_id) is not None:
                return FeatureDispatchPlan(ok=False, reason="stale_dispatch_selection")
        if plan.checkout_sha and plan_feature_dispatch(feature_id, meta, board, root=root) != plan:
            return FeatureDispatchPlan(ok=False, reason="stale_dispatch_selection")
        if plan.selection.stack_heads:
            plan = _combine_stack_heads(plan, root=root)
            if not plan.ok:
                return plan
            if plan_feature_dispatch(feature_id, meta, board, root=root).selection != plan.selection:
                return FeatureDispatchPlan(ok=False, reason="stale_dispatch_selection")
        if existing != plan.selection:
            persist_feature_dispatch_selection(plan.selection, root=root)
    return plan


def _verified_unpublished_target(
    selection: FeatureDispatchSelection, epic_id: str, *, root: Path,
) -> str:
    """Resolve a direct predecessor without treating a closed flag as merge evidence."""
    from cascade.board.errors import GitError
    from cascade.board.parse import is_board_evidence, parse_text
    from cascade.review import (
        _exact_accepted_observation, _git_ancestor, _read_merge_observation,
        review_record_for_feature,
    )
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    trunk = locate_trunk(root)
    predecessor = selection.predecessor_id
    assert predecessor is not None
    before = review_record_for_feature(predecessor, root=trunk)
    if not before:
        if (_dispatch_record(trunk, selection.feature_id) or {}).get("integrated_predecessor"):
            raise GitError("refresh_stack_identity: restore the accepted predecessor before publishing")
        return selection.base_branch
    target = integration_branch("epic", epic_id)
    recorded = before.get("accepted_merge_sha") or before.get("closed") or before.get("forge_acceptance")
    if not recorded and (_dispatch_record(trunk, selection.feature_id) or {}).get("integrated_predecessor"):
        raise GitError("refresh_stack_identity: restore the accepted predecessor before publishing")
    if not recorded and before.get("target_branch") != target:
        return selection.base_branch
    if before.get("target_branch") != target:
        raise GitError(f"Verify {predecessor} integration into {target} before changing the review target")

    def git(*args: str) -> str:
        try:
            return subprocess.check_output(
                ["git", *args], cwd=trunk, stderr=subprocess.DEVNULL, timeout=5, text=True,
            ).strip()
        except (OSError, subprocess.SubprocessError) as exc:
            raise GitError(f"Refresh the local {target} branch and verify {predecessor} delivery") from exc

    selected_head = git("rev-parse", "--verify", f"refs/heads/{target}")
    observed = _read_merge_observation(trunk, before)
    if not recorded and (not observed or observed.get("state") != "merged"):
        return selection.base_branch
    evidence_record = before
    identity = _exact_accepted_observation(before, observed, trunk) if observed else None
    if (not identity and observed and observed.get("state") == "merged"
            and not before.get("current_generation") and not before.get("publication_action_id")
            and not before.get("candidate_proof_required") and not before.get("exact_candidate_proof")):
        from datetime import datetime, timezone
        from cascade.review import _external_source_observation, _observe_external_merge

        evidence = _observe_external_merge(before, observed, trunk)
        if evidence:
            external = _external_source_observation(
                before, observed, evidence, observed_at=datetime.now(timezone.utc).isoformat(),
            )
            evidence_record = {**before, "external_source_observations": [external]}
            identity = _exact_accepted_observation(evidence_record, observed, trunk)
    if not identity or before.get("source_branch") != selection.base_branch:
        raise GitError(f"Refresh the accepted source and merge for {predecessor} on {target}")

    from cascade.workspace.branch_synchronization import stack_objects_current

    if not stack_objects_current(trunk, identity["source_revision"], identity["merge_sha"],
                                 identity["observed_target_head"], target):
        raise GitError(f"Refresh the remote {target} and accepted commits before publishing")
    fresh = _read_merge_observation(trunk, before)
    if not fresh or _exact_accepted_observation(evidence_record, fresh, trunk) != identity:
        raise GitError("Predecessor evidence changed. Refresh before publishing.")
    with task_lifecycle_lock(root=trunk):
        current = read_feature_dispatch_selection(selection.feature_id, root=trunk)
        saved = _dispatch_record(trunk, selection.feature_id) or {}
        replay = (
            current == FeatureDispatchSelection(selection.feature_id, target, None)
            and saved.get("integrated_predecessor") == predecessor
            and saved.get("accepted_merge") == identity["merge_sha"]
            and saved.get("predecessor_url") == before.get("url")
            and saved.get("predecessor_generation") == int(before.get("current_generation") or 0)
            and saved.get("accepted_source") == identity["source_revision"]
        )
        if ((current != selection and not replay) or feature_pull_request_linked(selection.feature_id, root=trunk)
                or review_record_for_feature(predecessor, root=trunk) != before):
            raise GitError("Review selection changed during predecessor verification. Refresh before publishing.")
        head = git("rev-parse", "--verify", f"refs/heads/{target}")
        merge = identity["merge_sha"]
        if not (_git_ancestor(trunk, identity["source_revision"], merge)
                and _git_ancestor(trunk, merge, head)
                and _git_ancestor(trunk, merge, identity["observed_target_head"])):
            raise GitError(f"Verify that {target} includes the accepted {predecessor} source and merge")
        paths = [
            Path(name) for name in git("ls-tree", "-r", "--name-only", head, "--", "docs/features").splitlines()
            if Path(name).name.startswith(predecessor + "_") and name.endswith(".md")
        ]
        # Planning prose can carry the same ID prefix as the completed card.
        # Check the pinned bytes so a misplaced card still prevents retargeting.
        paths = [path for path in paths if path.parent != Path("docs/features/2_active/_planning")
                 or not is_board_evidence(path, git("show", f"{head}:{path}"))]
        if len(paths) != 1 or paths[0].parent != Path("docs/features/3_completed"):
            raise GitError(f"Reconcile the completed {predecessor} document on {target}")
        meta = parse_text(git("show", f"{head}:{paths[0]}") + "\n", paths[0]).meta
        if (head != selected_head or meta.id != predecessor or meta.parent != epic_id or meta.status != "completed"
                or git("rev-parse", "--verify", f"refs/heads/{target}") != head):
            raise GitError(f"Recheck {predecessor} completion against the current {target}")
        records = _load(trunk)
        records[selection.feature_id] = {
            "base_branch": target, "predecessor_id": None,
            "integrated_predecessor": predecessor, "accepted_merge": merge,
            "selected_head": head, "observed_head": identity["observed_target_head"],
            "predecessor_url": before.get("url"), "accepted_source": identity["source_revision"],
            "predecessor_generation": int(before.get("current_generation") or 0),
        }
        _save(trunk, records)
        return target


def review_target_branch(
    feature_id: str, epic_id: str, *, root: Path, refresh: bool = False,
) -> str:
    selection = read_feature_dispatch_selection(feature_id, root=root)
    if selection is not None:
        # Dispatch can precede the upstream merge by hours. If that merge lands
        # before this feature opens its review, GitHub has no open PR to retarget.
        # Refresh only the unpublished choice; an existing PR keeps its own
        # durable target and is handled by native-retarget reconciliation.
        if refresh and not selection.predecessor_id and not feature_pull_request_linked(feature_id, root=root):
            saved = _dispatch_record(locate_trunk(root), feature_id) or {}
            predecessor = saved.get("integrated_predecessor")
            if isinstance(predecessor, str):
                original = FeatureDispatchSelection(feature_id, integration_branch("feature", predecessor), predecessor)
                return _verified_unpublished_target(original, epic_id, root=root)
        if not selection.predecessor_id or feature_pull_request_linked(feature_id, root=root):
            return selection.base_branch
        if refresh:
            return _verified_unpublished_target(selection, epic_id, root=root)
        # Inspection cannot observe the forge or authorize retargeting.
        # Preserve the board-only mode for repositories without Git.
        if not (locate_trunk(root) / ".git").exists() and _predecessor_review_merged(
            selection.predecessor_id, root=root
        ):
            base = integration_branch("epic", epic_id)
            persist_feature_dispatch_selection(
                FeatureDispatchSelection(feature_id, base, None), root=root
            )
            return base
        return selection.base_branch
    return integration_branch("epic", epic_id)


def _stacked_predecessor_base(
    predecessor_id: str, board: BoardIndex, *, root: Path
) -> str | None:
    """Return epic base (None), predecessor branch name, or a failure reason token."""

    pred = board.by_id.get(predecessor_id)
    if pred is None:
        return "missing_predecessor_pr_identity"
    from cascade.review import review_enabled, review_record_for_feature

    record = review_record_for_feature(predecessor_id, root=root)
    if record is not None and record.get("closed"):
        return None
    if record is None:
        if not review_enabled(locate_trunk(root)):
            return None
        return "missing_predecessor_pr_identity"
    branch = str(record.get("source_branch") or "").strip()
    if not branch:
        return "missing_predecessor_pr_identity"
    return branch


def _predecessor_head_branch(predecessor_id: str, *, root: Path) -> str | None:
    from cascade.review import review_record_for_feature

    record = review_record_for_feature(predecessor_id, root=root)
    if record is None:
        return None
    branch = str(record.get("source_branch") or "").strip()
    return branch or None


def _dispatch_record(trunk: Path, feature_id: str) -> dict[str, object] | None:
    record = _load(trunk).get(feature_id)
    return dict(record) if isinstance(record, dict) else None


def _set_dispatch_record(trunk: Path, feature_id: str, record: dict[str, object]) -> None:
    with process_lock:
        features = _load(trunk)
        features[feature_id] = record
        _save(trunk, features)


def _predecessor_review_merged(predecessor_id: str, *, root: Path) -> bool:
    from cascade.review import review_record_for_feature

    record = review_record_for_feature(predecessor_id, root=root)
    if record is None:
        return False
    return bool(record.get("closed"))


def feature_stacked_dispatch_view(feature_id: str, *, root: Path) -> dict[str, object] | None:
    """Operator-facing stacked dispatch and native-retarget reconciliation state."""

    trunk = locate_trunk(root)
    record = _dispatch_record(trunk, feature_id)
    if record is None:
        return None
    base = str(record.get("base_branch") or "").strip()
    if not base:
        return None
    predecessor = record.get("predecessor_id")
    pred_id = str(predecessor).strip() if isinstance(predecessor, str) and predecessor else None
    retarget = record.get("retarget")
    view: dict[str, object] = {
        "base_branch": base,
        "predecessor_id": pred_id,
    }
    if record.get("stack_heads"):
        view["stack_heads"] = record["stack_heads"]
    if isinstance(retarget, dict):
        state = str(retarget.get("state") or "").strip()
        if state:
            view["retarget_state"] = state
        expected = str(retarget.get("expected_base") or "").strip()
        actual = str(retarget.get("actual_base") or "").strip()
        if expected:
            view["retarget_expected_base"] = expected
        if actual:
            view["retarget_actual_base"] = actual
    return view


def reconcile_stacked_native_retargeting(root: Path, *, review_ids: set[str] | None = None) -> dict[str, list[str]]:
    """Verify forge-native base retargeting after a stacked predecessor merges.

    Does not edit pull requests on the provider. Updates durable dispatch state
    and local review registry only when the live PR base matches the epic line.
    """

    trunk = locate_trunk(root)
    board = merged_board(trunk)
    reconciled: list[str] = []
    stale: list[str] = []
    blocked: list[str] = []
    from cascade.review import (
        _load as load_reviews,
        live_merge_request_target_branch,
        persist_review_target_branch,
    )

    reviews = load_reviews(trunk)
    for feature_id, record in _load(trunk).items():
        if review_ids is not None and feature_id not in review_ids:
            continue
        predecessor_id = record.get("predecessor_id")
        if not isinstance(predecessor_id, str) or not predecessor_id.strip():
            continue
        predecessor_id = predecessor_id.strip()
        review_record = reviews.get(feature_id)
        # A closed PR cannot change its base. Preserve the original route
        # for completion replay without re-reading closed reviews from GitHub.
        if review_record and review_record.get("closed"):
            continue
        if not reviews.get(predecessor_id, {}).get("closed"):
            continue

        meta = board.by_id.get(feature_id)
        epic_id = meta.parent if meta is not None else None
        if not epic_id:
            blocked.append(feature_id)
            record = dict(record)
            record["retarget"] = {
                "state": "missing_pr_identity",
                "expected_base": "",
                "actual_base": "",
            }
            _set_dispatch_record(trunk, feature_id, record)
            continue

        expected_base = integration_branch("epic", epic_id)
        if review_record is None or not str(review_record.get("url") or "").strip():
            blocked.append(feature_id)
            record = dict(record)
            record["retarget"] = {
                "state": "missing_pr_identity",
                "expected_base": expected_base,
                "actual_base": "",
            }
            _set_dispatch_record(trunk, feature_id, record)
            continue

        observation: dict[str, object] = {}
        predecessor_base = integration_branch("feature", predecessor_id)
        if (review_record.get("target_branch") not in (predecessor_base, expected_base)
                or review_record.get("original_target_branch", predecessor_base) != predecessor_base
                or review_record.get("source_branch") != integration_branch("feature", feature_id)):
            blocked.append(feature_id)
            record["retarget"] = {
                "state": "refresh_stack_identity", "expected_base": expected_base,
                "actual_base": review_record.get("target_branch"),
            }
            _set_dispatch_record(trunk, feature_id, record)
            continue
        actual_base = live_merge_request_target_branch(review_record, root=trunk, observation=observation)
        if not actual_base:
            blocked.append(feature_id)
            record = dict(record)
            record["retarget"] = {
                "state": "missing_pr_identity",
                "expected_base": expected_base,
                "actual_base": "",
            }
            _set_dispatch_record(trunk, feature_id, record)
            continue

        if actual_base != expected_base:
            stale.append(feature_id)
            record = dict(record)
            record["retarget"] = {
                "state": "stale_base",
                "expected_base": expected_base,
                "actual_base": actual_base,
            }
            _set_dispatch_record(trunk, feature_id, record)
            continue

        persisted = persist_review_target_branch(
            feature_id, expected_base, root=trunk, expected=review_record,
            observed=observation,
        )
        with process_lock:
            if _dispatch_record(trunk, feature_id) != record:
                blocked.append(feature_id)
                continue
            if not persisted:
                blocked.append(feature_id)
                record["retarget"] = {
                    "state": "refresh_stack_identity", "expected_base": expected_base, "actual_base": actual_base,
                }
                _set_dispatch_record(trunk, feature_id, record)
                continue
            record["predecessor_id"] = None
            record["base_branch"] = expected_base
            record["retarget"] = {
                "state": "reconciled", "expected_base": expected_base, "actual_base": actual_base,
            }
            _set_dispatch_record(trunk, feature_id, record)
        reconciled.append(feature_id)

    return {"reconciled": reconciled, "stale": stale, "blocked": blocked}
