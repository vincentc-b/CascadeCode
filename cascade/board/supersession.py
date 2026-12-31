"""Durable direct-child supersession admission under the dispatch lock."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, TypedDict

from cascade.board.context import get_project_context
from cascade.board.errors import BoardError, SchemaError
from cascade.board.gitutil import _run, head_sha, read_blob
from cascade.board.paths import column_dir, column_for_status
from cascade.board.store import _atomic_write_text, read_doc_in_worktree
from cascade.board.types import WorkDoc, WorkTier
from cascade.board.work_ids import tier_of_work_id, validate_work_id_identity
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.task.lifecycle_lock import lifecycle_root, task_lifecycle_lock
from cascade.task.operator_decisions import bounded_text, read_operator_decisions
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.integration_worktree import (
    _listed_worktree_state,
    automated_product_checkout,
    integration_branch,
    integration_worktree_path,
    load_registry,
    locate_trunk,
    resolve_mutation_owner,
)

ParentTier = Literal["epic", "feature"]
_OPEN = {"backlog", "ready_to_plan"}
_CLEANUP = {"cancelling", "cancelled"}


@dataclass(frozen=True)
class SupersessionAdmission:
    request_id: str
    parent_id: str
    parent_tier: str
    child_id: str
    child_tier: str
    parent_revision: str
    child_revision: str
    owner_root: str
    reason: str
    authority: str
    action_id: str | None
    decision_ref: str | None
    replacement_id: str | None
    replacement_revision: str | None
    accepted_delivery: str | None


class SupersessionOutcome(TypedDict):
    status: Literal["admitted", "replayed", "refused"]
    owner: str
    owner_root: str | None
    child_id: str
    request_id: str | None
    evidence_ref: str | None
    dispatch_fenced: bool
    cleanup: Literal["not_started", "pending", "complete"]
    feedback: dict | None
    prerequisite: str | None


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _path(child_id: str, root: Path) -> Path:
    return (
        lifecycle_root(root)
        / ".cascade"
        / "supersession-admissions"
        / f"{child_id}.json"
    )


def supersession_admission_exists(child_id: str, *, root: Path) -> bool:
    if tier_of_work_id(child_id) not in {"feature", "task"}:
        return False
    path = _path(child_id, root)
    return path.is_symlink() or path.exists()


def read_supersession_admission(
    child_id: str, *, root: Path
) -> SupersessionAdmission | None:
    """Read the retained generation by child ID. Unreadable evidence fails closed."""
    if tier_of_work_id(child_id) not in {"feature", "task"}:
        raise SchemaError("supersession requires a Feature or Task")
    path = _path(child_id, root)
    if path.is_symlink():
        raise SchemaError(f"unproved supersession admission for {child_id}")
    try:
        with path.open(encoding="utf-8") as stream:
            row = json.loads(stream.read(16385))
    except FileNotFoundError:
        return None
    try:
        admission = SupersessionAdmission(**row)
        fields = {key: value for key, value in row.items() if key != "request_id"}
        if admission.child_id == child_id and admission.request_id == _digest(fields):
            return admission
    except (TypeError, AttributeError):
        pass
    raise SchemaError(f"invalid supersession admission for {child_id}")


def supersession_evidence_ref(
    parent_id: str,
    child_id: str,
    parent_revision: str,
    reason: str,
    *,
    replacement_id: str | None = None,
    replacement_revision: str | None = None,
    accepted_delivery: str | None = None,
) -> str:
    """Bind the displayed decision to all material arguments of the proposed action."""
    return "supersession:" + _digest(
        [
            parent_id,
            child_id,
            parent_revision,
            reason.strip(),
            replacement_id,
            replacement_revision,
            accepted_delivery,
        ]
    )


def _authority(
    root: Path,
    parent_id: str,
    child_id: str,
    evidence_ref: str,
    action_id: str | None,
    decision_ref: str | None,
    human: AuthenticatedHuman | None,
) -> str:
    if (
        isinstance(human, AuthenticatedHuman)
        and bounded_text(human.subject, 256)
        and action_id is None
        and decision_ref is None
    ):
        return f"operator_instruction:{human.subject}"
    if (
        bounded_text(action_id, 128)
        and bounded_text(decision_ref, 128)
        and human is None
    ):
        rows = read_operator_decisions(
            root=root,
            owner_id=parent_id,
            action_id=action_id,
            request_id=decision_ref,
        )
        if len(rows) == 1:
            row = rows[0]
            request = row.get("request", {})
            answer = row.get("answer", {})
            choice = answer.get("choice_id")
            if (
                row.get("current")
                and row.get("saved")
                and bounded_text(answer.get("principal"), 256)
                and choice in {"accept_supersession", "supersede_child"}
                and request.get("evidence_ref") == evidence_ref
                and set(request.get("affected_ids", [])) == {parent_id, child_id}
            ):
                return f"{choice}:{answer['principal']}"
    raise SchemaError(
        "provide an authenticated instruction or an exact accepted supersession decision"
    )


def read_canonical_lifecycle_doc(
    work_id: str, root: Path, *, tier: WorkTier, parent: str | None = None,
    cancellation_resume: bool = False, readonly: bool = False,
) -> tuple[Path, WorkDoc]:
    from cascade.board.gitutil import has_git
    from cascade.task.lifecycle_lock import lifecycle_root

    owner = (
        resolve_mutation_owner(
            work_id, trunk=root, tier=tier, parent=parent,
            cancellation_resume=cancellation_resume, readonly=readonly,
        )
        if has_git(root) else lifecycle_root(root)
    )
    doc = read_doc_in_worktree(work_id, owner)
    validate_work_id_identity(doc.meta.id, tier=tier, parent=doc.meta.parent)
    if doc.meta.tier != tier or (parent is not None and doc.meta.parent != parent):
        raise SchemaError(f"unexpected tier or parent for {work_id}")
    path = doc.meta.path
    if not path.is_relative_to(owner) or path.resolve() != path or path.is_symlink():
        raise SchemaError(f"unproved physical document for {work_id}")
    if path.parent != owner / column_dir(tier, column_for_status(doc.meta.status)):
        raise SchemaError(f"wrong lifecycle column for {work_id}")
    rel = path.relative_to(owner).as_posix()
    if has_git(owner) and (
        not doc.sha
        or read_blob(owner, doc.sha, rel) != path.read_text(encoding="utf-8")
        or _run(["diff", "--cached", "--quiet", "--", rel], owner, check=False).returncode
    ):
        raise SchemaError(
            f"commit the canonical document for {work_id} before retrying"
        )
    return owner, doc


def require_unstarted_child(child: WorkDoc, owner: Path, root: Path) -> None:
    from cascade.task.execution import ExecutionStoreUnavailable, execution_view
    from cascade.watchdog.events import read_events
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    meta = child.meta
    if graph_turn_owner_is_live(meta.id):
        raise SchemaError(
            "wait for the live child owner and obtain explicit active-work authority"
        )
    entries = [row for row in load_registry(root) if row.work_id == meta.id]
    if len(entries) > 1 or (entries and entries[0].kind != meta.tier):
        raise SchemaError("reconcile conflicting child checkout registrations")
    entry = entries[0] if entries else None
    if entry is not None and entry.path.is_dir():
        if _run(["--no-optional-locks", "status", "--porcelain", "--untracked-files=all"], entry.path).stdout:
            raise SchemaError(
                "preserve and reconcile the dirty child checkout before retrying"
            )
    if _run(["--no-optional-locks", "status", "--porcelain", "--untracked-files=all"], owner).stdout:
        raise SchemaError(
            "preserve and reconcile the dirty document owner before retrying"
        )
    work_roots = {root, lifecycle_root(root), owner}
    if entry is not None:
        work_roots.add(entry.path)
    events = [
        event
        for checkout in work_roots
        for event in read_events(meta.id, 0, root=checkout)[0]
    ]
    try:
        execution = execution_view(meta.id, root=root) if meta.tier == "task" else None
        # A refused dispatch records eligibility diagnostics even when the
        # supersession fence prevented the Task from ever running.
        has_task_execution = execution is not None and (
            not execution.get("dispatch_observations")
            or "phase" in execution or "attempt" in execution
        )
    except ExecutionStoreUnavailable as exc:
        raise SchemaError("reconcile the unavailable Task execution ledger") from exc
    if (
        any(event.type in {"FeatureReadyToPlan", "TaskDispatched"} for event in events)
        or any(
            (directory / f"{meta.id}.sqlite").exists()
            or (directory / "archive" / meta.id).exists()
            for directory in (
                checkout / ".cascade" / "checkpoints" for checkout in work_roots
            )
        )
        or has_task_execution
    ):
        raise SchemaError(
            "child has dispatch or execution history and requires active-work authority"
        )
    if entry is not None:
        # A Task's checkout can be provisioned before its active document and
        # dispatch event. Only the original clean base proves it was unused.
        if (
            meta.tier != "task"
            or entry.kind != "task"
            or (entry.path.is_dir() and (
                _listed_worktree_state(root, entry.path) != (True, False)
                or head_sha(entry.path) != entry.base_sha
            ))
            or (not entry.path.is_dir() and (
                meta.status != "cancelling" or _run(
                    ["rev-parse", "--verify", "--quiet", f"refs/heads/{entry.branch}"],
                    root, check=False,
                ).stdout.strip() not in {"", entry.base_sha}
            ))
        ):
            raise SchemaError(
                "reconcile the registered child checkout before proving it unstarted"
            )
    else:
        path = integration_worktree_path(meta.tier, meta.id, trunk=root)
        branch = integration_branch(meta.tier, meta.id)
        ref = _run(
            ["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
            root,
            check=False,
        )
        if path.exists() or ref.returncode != 1:
            raise SchemaError(
                "reconcile the unproved child checkout or branch before retrying"
            )


def require_supersession_replacement(
    root: Path,
    parent: WorkDoc,
    child: WorkDoc,
    replacement_id: str | None,
    replacement_revision: str | None,
    accepted_delivery: str | None,
    *,
    readonly: bool = False,
    retained_parent_revision: str | None = None,
) -> None:
    if (
        replacement_id is None
        and replacement_revision is None
        and accepted_delivery is None
    ):
        return
    if (
        not replacement_id
        or replacement_id == child.meta.id
        or not replacement_revision
    ):
        raise SchemaError(
            "provide a distinct direct replacement with its exact document revision"
        )
    _, replacement = read_canonical_lifecycle_doc(
        replacement_id,
        root,
        tier=child.meta.tier,
        parent=parent.meta.id, readonly=readonly,
    )
    if replacement.sha != replacement_revision or replacement.meta.status in _CLEANUP:
        raise SchemaError("replacement document revision or lifecycle changed")
    if accepted_delivery is None:
        return
    if replacement.meta.status != "completed" or not re.fullmatch(
        r"[0-9a-f]{40}", accepted_delivery
    ):
        raise SchemaError(
            "accepted delivery requires a completed replacement and exact merge SHA"
        )
    project = get_project_context()
    product = locate_trunk(project.target.root if project is not None else root)
    parent_branch = integration_branch(parent.meta.tier, parent.meta.id)
    if _run(
        [
            "merge-base",
            "--is-ancestor",
            accepted_delivery,
            retained_parent_revision or f"refs/heads/{parent_branch}",
        ],
        product,
        check=False,
    ).returncode:
        raise SchemaError(
            "replacement delivery is absent from the owning integration branch"
        )
    if child.meta.tier == "feature":
        from cascade.review import feature_review_view

        review = feature_review_view(replacement_id, root=product) or {}
        delivery = review.get("post_merge_delivery") or {}
        proof = delivery.get("accepted_merge") or {}
        verified = (
            review.get("delivery_status") == "verified_integrated"
            and delivery.get("freshness") == "current"
            and proof.get("state") == "accepted"
            and proof.get("merge_sha") == accepted_delivery
        )
    else:
        from cascade.watchdog.events import read_events

        events, _ = read_events(parent.meta.id, 0, root=root)
        verified = any(
            event.type == "TaskMerged"
            and event.payload.get("task_id") == replacement_id
            and event.payload.get("merge_sha") == accepted_delivery
            and event.payload.get("target_branch") == parent_branch
            for event in events
        )
    if not verified:
        raise SchemaError("replacement delivery lacks matching acceptance evidence")


def admit_child_supersession(
    child_id: str,
    parent_revision: str,
    reason: str,
    *,
    parent_id: str,
    parent_tier: ParentTier,
    root: Path,
    action_id: str | None = None,
    decision_ref: str | None = None,
    replacement_id: str | None = None,
    replacement_revision: str | None = None,
    accepted_delivery: str | None = None,
    authenticated_human: AuthenticatedHuman | None = None,
) -> SupersessionOutcome:
    """Persist once, then join canonical cancellation with the admitted generation."""
    from cascade.cancellation import cancel_work_item

    outcome = SupersessionOutcome(
        status="refused",
        owner=parent_id,
        owner_root=None,
        child_id=child_id,
        request_id=None,
        evidence_ref=None,
        dispatch_fenced=False,
        cleanup="not_started",
        feedback=None,
        prerequisite=None,
    )
    try:
        if (
            parent_tier not in {"epic", "feature"}
            or tier_of_work_id(parent_id) != parent_tier
            or not bounded_text(reason, 2048)
            or not bounded_text(parent_revision, 64)
        ):
            raise SchemaError(
                "provide the exact owning parent revision and a bounded reason"
            )
        reason = reason.strip()
        child_tier = "feature" if parent_tier == "epic" else "task"
        validate_work_id_identity(child_id, tier=child_tier, parent=parent_id)
        project = get_project_context()
        product = locate_trunk(project.target.root if project is not None else root)
        with task_lifecycle_lock(root=root):
            owner, parent = read_canonical_lifecycle_doc(parent_id, root, tier=parent_tier)
            child_owner, child = read_canonical_lifecycle_doc(
                child_id, root, tier=child_tier, parent=parent_id, cancellation_resume=True
            )
            outcome["owner_root"] = str(owner)
            admission = read_supersession_admission(child_id, root=root)
            if admission is not None:
                cleanup = {"cancelled": "complete", "cancelling": "pending"}.get(
                    child.meta.status, "not_started"
                )
                outcome.update(
                    request_id=admission.request_id,
                    dispatch_fenced=True,
                    cleanup=cleanup,
                )
            if child.meta.status not in _OPEN | (_CLEANUP if admission else set()):
                raise SchemaError(
                    "child lifecycle requires separate active-work authority or is terminal"
                )
            if (
                owner != child_owner
                or automated_product_checkout(owner)
                or (parent.meta.status != "active" and child.meta.status != "cancelled")
            ):
                raise SchemaError(
                    "prove the active parent owns the child's lifecycle document"
                )

            evidence_ref = supersession_evidence_ref(
                parent_id,
                child_id,
                parent_revision,
                reason,
                replacement_id=replacement_id,
                replacement_revision=replacement_revision,
                accepted_delivery=accepted_delivery,
            )
            outcome["evidence_ref"] = evidence_ref
            if (
                admission is not None
                and authenticated_human is None
                and action_id is not None
                and action_id == admission.action_id
                and decision_ref == admission.decision_ref
            ):
                authority = admission.authority
            else:
                authority = _authority(
                    root,
                    parent_id,
                    child_id,
                    evidence_ref,
                    action_id,
                    decision_ref,
                    authenticated_human,
                )
            fields = dict(
                parent_id=parent_id,
                parent_tier=parent_tier,
                child_id=child_id,
                child_tier=child_tier,
                parent_revision=parent_revision,
                child_revision=admission.child_revision if admission else child.sha,
                owner_root=str(owner),
                reason=reason,
                authority=authority,
                action_id=action_id,
                decision_ref=decision_ref,
                replacement_id=replacement_id,
                replacement_revision=replacement_revision,
                accepted_delivery=accepted_delivery,
            )
            request = SupersessionAdmission(request_id=_digest(fields), **fields)
            if admission is not None and admission != request:
                raise SchemaError(
                    "conflicting supersession request; retry the admitted generation"
                )
            if (
                child.meta.status in _CLEANUP
                and child.meta.cancellation_reason != reason
            ):
                raise SchemaError(
                    "persisted child cancellation does not match the admitted reason"
                )
            if child.meta.status in _OPEN:
                if parent.sha != parent_revision or child.sha != request.child_revision:
                    raise SchemaError("canonical parent or child revision changed")
                require_unstarted_child(child, owner, product)
                require_supersession_replacement(
                    root,
                    parent,
                    child,
                    replacement_id,
                    replacement_revision,
                    accepted_delivery,
                )
            if admission is None:
                _atomic_write_text(
                    _path(child_id, root),
                    json.dumps(asdict(request), sort_keys=True) + "\n",
                )
            outcome.update(
                status="replayed" if admission else "admitted",
                request_id=request.request_id,
                dispatch_fenced=True,
                cleanup="pending",
            )
            result = cancel_work_item(
                child_id, reason, root=product, supersession_id=request.request_id
            )
            outcome.update(
                cleanup="complete" if result.complete else "pending",
                feedback=result.feedback,
                prerequisite=result.cleanup_error or (result.feedback or {}).get("prerequisite"),
            )
    except (BoardError, WorkspaceError, OSError, ValueError, TypeError) as exc:
        outcome["prerequisite"] = str(exc)
    return outcome
