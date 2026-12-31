"""Typed, read-only health observations for Task, Feature, and Epic work.

This module is deliberately separate from :mod:`cascade.watchdog.health`.
The latter is a periodic reconciliation sweep; the functions here only read
canonical board and lifecycle projections and are safe to use for auditing.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
import subprocess
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from threading import RLock
from typing import Any, Callable, Literal, Mapping, TypeAlias
from urllib.parse import urlsplit

from cascade.board.context import (
    get_project_context,
    resolve_root,
    resolve_tracking_root,
)
from cascade.board.errors import GitError, NotFound, SchemaError
from cascade.board.gitutil import _run, bounded_git_io, head_sha, last_commit_touching
from cascade.board.parse import parse_doc
from cascade.board.store import _scan_meta
from cascade.board.types import BoardIndex, WorkDoc, WorkMeta, WorkTier
from cascade.board.work_ids import parse_work_id_parts
from cascade.epic.plan_readiness import compute_epic_plan_readiness
from cascade.feature.readiness import compute_feature_readiness
from cascade.task.action_recovery import recovery_actions
from cascade.task.execution import execution_views
from cascade.task.lifecycle_lock import lifecycle_root
from cascade.watchdog.health import classify_child
from cascade.watchdog.incidents import capability_authority_fingerprint
from cascade.workspace.integration_worktree import git_root_for_path, merged_board_readonly

AuditClassification = Literal[
    "healthy", "expected_wait", "proven_incident", "unavailable_evidence"
]


class AuditIdentityError(ValueError):
    """Raised when fields from different audit identity domains are mixed."""


@dataclass(frozen=True, slots=True)
class _WorkId:
    value: str
    _tier: WorkTier

    def __post_init__(self) -> None:
        if type(self.value) is not str:  # reject another typed scalar
            raise AuditIdentityError("work ID must be an untyped string")
        try:
            actual = parse_work_id_parts(self.value).tier
        except Exception as exc:
            raise AuditIdentityError(f"invalid work ID: {self.value!r}") from exc
        if actual != self._tier:
            raise AuditIdentityError(
                f"{self.value!r} is a {actual} ID, not a {self._tier} ID"
            )

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True, init=False)
class TaskId(_WorkId):
    def __init__(self, value: str) -> None:
        _WorkId.__init__(self, value, "task")


@dataclass(frozen=True, slots=True, init=False)
class FeatureId(_WorkId):
    def __init__(self, value: str) -> None:
        _WorkId.__init__(self, value, "feature")


@dataclass(frozen=True, slots=True, init=False)
class EpicId(_WorkId):
    def __init__(self, value: str) -> None:
        _WorkId.__init__(self, value, "epic")


@dataclass(frozen=True, slots=True)
class DocumentRevision:
    value: str

    def __post_init__(self) -> None:
        _validate_hex_identity(self.value, "document revision")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class GitHead:
    value: str

    def __post_init__(self) -> None:
        _validate_hex_identity(self.value, "Git head")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class BranchName:
    value: str

    def __post_init__(self) -> None:
        if type(self.value) is not str or not self.value or self.value.startswith("-"):
            raise AuditIdentityError("branch must be a nonempty Git branch name")
        if any(char.isspace() for char in self.value) or ".." in self.value:
            raise AuditIdentityError("branch must be a valid single-line Git ref")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class AuditGeneration:
    value: str

    def __post_init__(self) -> None:
        if type(self.value) is not str or not self.value.startswith("sha256:"):
            raise AuditIdentityError("generation must be a sha256 identity")
        digest = self.value.removeprefix("sha256:")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise AuditIdentityError(
                "generation must contain a full lowercase sha256 digest"
            )

    def __str__(self) -> str:
        return self.value


def _validate_hex_identity(value: object, field: str) -> None:
    if type(value) is not str:
        raise AuditIdentityError(f"{field} must be an untyped string")
    if len(value) != 40 or any(char not in "0123456789abcdef" for char in value):
        raise AuditIdentityError(f"{field} must be a full lowercase Git object ID")


@dataclass(frozen=True, slots=True)
class AuditEvidence:
    tracking_repository: Path
    product_repository: Path
    status: str
    parent_id: str | None
    child_ids: tuple[str, ...]
    dependency_ids: tuple[str, ...]
    owners: tuple[str, ...]
    execution: Mapping[str, Any] | None
    gates: tuple[str, ...]
    unresolved_references: tuple[str, ...]
    errors: tuple[str, ...] = ()
    local_fingerprint: str | None = None
    parent_action: ParentActionEvidence | None = None


@dataclass(frozen=True, slots=True)
class ParentActionEvidence:
    """Exact parent-tier action considered by one authoritative observation."""

    responsible_work_id: str
    candidate_action: str
    state: Literal["observing", "executable", "gated"]
    reason: str
    observation_count: int = 1
    unchanged_for_seconds: float = 0.0
    required_interval_seconds: float = 0.0


@dataclass(slots=True)
class _ParentObservationEpisode:
    generation_inputs: str
    action: str
    first_seen: float
    count: int


_parent_observation_episodes: dict[tuple[Path, str], _ParentObservationEpisode] = {}
_parent_observation_lock = RLock()


def _snapshot_parent_observation_episodes(
) -> tuple[tuple[str, str, str, str, float, int], ...]:
    """Copy earned no-progress evidence for a bounded admission process."""

    with _parent_observation_lock:
        return tuple(
            (
                str(product),
                work_id,
                episode.generation_inputs,
                episode.action,
                episode.first_seen,
                episode.count,
            )
            for (product, work_id), episode in _parent_observation_episodes.items()
        )


def _restore_parent_observation_episodes(
    snapshot: tuple[tuple[str, str, str, str, float, int], ...],
) -> None:
    """Restore a supervisor snapshot before the child rereads authority."""

    with _parent_observation_lock:
        for product, work_id, generation_inputs, action, first_seen, count in snapshot:
            _parent_observation_episodes[(Path(product).resolve(), work_id)] = (
                _ParentObservationEpisode(
                    generation_inputs=generation_inputs,
                    action=action,
                    first_seen=first_seen,
                    count=count,
                )
            )


@dataclass(frozen=True, slots=True)
class _AuditIdentity:
    document_revision: DocumentRevision | None
    git_head: GitHead | None
    branch: BranchName | None
    generation: AuditGeneration

    def __post_init__(self) -> None:
        _require_optional_exact(
            self.document_revision, DocumentRevision, "document_revision"
        )
        _require_optional_exact(self.git_head, GitHead, "git_head")
        _require_optional_exact(self.branch, BranchName, "branch")
        _require_exact(self.generation, AuditGeneration, "generation")


@dataclass(frozen=True, slots=True)
class TaskAuditIdentity(_AuditIdentity):
    work_id: TaskId
    tier: Literal["task"] = "task"

    def __post_init__(self) -> None:
        super(TaskAuditIdentity, self).__post_init__()
        _require_exact(self.work_id, TaskId, "work_id")
        if self.tier != "task":
            raise AuditIdentityError("Task identity tier must be 'task'")


@dataclass(frozen=True, slots=True)
class FeatureAuditIdentity(_AuditIdentity):
    work_id: FeatureId
    tier: Literal["feature"] = "feature"

    def __post_init__(self) -> None:
        super(FeatureAuditIdentity, self).__post_init__()
        _require_exact(self.work_id, FeatureId, "work_id")
        if self.tier != "feature":
            raise AuditIdentityError("Feature identity tier must be 'feature'")


@dataclass(frozen=True, slots=True)
class EpicAuditIdentity(_AuditIdentity):
    work_id: EpicId
    tier: Literal["epic"] = "epic"

    def __post_init__(self) -> None:
        super(EpicAuditIdentity, self).__post_init__()
        _require_exact(self.work_id, EpicId, "work_id")
        if self.tier != "epic":
            raise AuditIdentityError("Epic identity tier must be 'epic'")


AuditIdentity: TypeAlias = TaskAuditIdentity | FeatureAuditIdentity | EpicAuditIdentity
AuditWorkId: TypeAlias = TaskId | FeatureId | EpicId


@dataclass(frozen=True, slots=True)
class CandidateBudget:
    """Hard bounds for one inventory pass.

    The coordinator's limits are part of the contract rather than trusted
    caller input.  Smaller limits are useful for tests and incremental work.
    """

    max_items: int = 100
    max_seconds: float = 60.0

    def __post_init__(self) -> None:
        if type(self.max_items) is not int or not 1 <= self.max_items <= 100:
            raise ValueError("candidate budget must contain 1 to 100 items")
        if (
            not isinstance(self.max_seconds, (int, float))
            or not 0 < self.max_seconds <= 60
        ):
            raise ValueError("candidate budget must contain at most 60 seconds")


@dataclass(frozen=True, slots=True)
class AuditCandidate:
    """One coalesced typed work reference selected for observation."""

    work_id: AuditWorkId
    tier: WorkTier
    reasons: tuple[str, ...]
    tracking_repository: Path
    product_repository: Path
    registered_worktree: Path | None = None
    evidence_available: bool = True
    evidence_errors: tuple[str, ...] = ()
    source_references: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CandidatePage:
    candidates: tuple[AuditCandidate, ...]
    next_cursor: str
    unavailable_evidence: tuple[str, ...] = ()
    continuation_cursors: tuple[str, ...] = ()
    deferred: bool = False


_CANDIDATE_CURSOR_VERSION = 2
_CANDIDATE_TIERS: tuple[WorkTier, ...] = ("task", "feature", "epic")
_CANDIDATE_POOLS = ("ongoing", "historical")
_UNRESOLVED_SOURCES = (
    ("action", "executions.json"),
    ("review", "reviews.json"),
    ("reconciliation", "resolution_actions.json"),
    ("cleanup", "orphan_delivery_recoveries.json"),
)
_TERMINAL_MARKERS = {
    "completed",
    "succeeded",
    "success",
    "merged",
    "closed",
    "repaired",
    "requeue_commit",
}
# A workspace can retain dozens of owned checkouts. Keep their inventories in
# the bounded cache together instead of evicting every checkout each pass.
_COMPLETED_CACHE_LIMIT = 128
_completed_cache_lock = RLock()
_completed_cache: OrderedDict[
    Path,
    tuple[
        tuple[tuple[int, int, int, int] | None, ...],
        dict[str, WorkMeta],
        date,
        dict[str, WorkMeta],
        dict[tuple[WorkTier, str], set[str]],
    ],
] = OrderedDict()


def _candidate_board(
    tracking: Path, cutoff: date
) -> tuple[
    dict[str, WorkMeta],
    dict[str, WorkMeta],
    dict[str, WorkMeta],
    dict[tuple[WorkTier, str], set[str]],
]:
    """Read live metadata and reuse completed metadata until a directory changes.

    Canonical board writes replace files, which changes the containing directory.
    A new process scans completed directories once; unchanged passes do not
    inspect every completed document again.
    """

    directories = tuple(
        tracking / "docs" / dirname / "3_completed"
        for dirname in ("tasks", "features", "epics")
    )

    def signature(path: Path) -> tuple[int, int, int, int] | None:
        if not path.is_dir():
            return None
        stat = path.stat()
        return stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns

    stamps = tuple(signature(path) for path in directories)
    with _completed_cache_lock:
        cached = _completed_cache.get(tracking)
        if cached is not None and cached[0] == stamps:
            _completed_cache.move_to_end(tracking)
            completed = cached[1]
            completed_malformed = cached[4]
            recent = (
                cached[3]
                if cached[2] == cutoff
                else {
                    work_id: meta
                    for work_id, meta in completed.items()
                    if meta.status == "completed" and meta.updated >= cutoff
                }
            )
        else:
            completed = {}
            completed_malformed = {}
            for directory in directories:
                _scan_candidate_directory(
                    directory, completed, completed_malformed
                )
            recent = {
                work_id: meta
                for work_id, meta in completed.items()
                if meta.status == "completed" and meta.updated >= cutoff
            }
            # A concurrent canonical write may have changed a directory while
            # it was scanned. Return this read, but do not cache it.
        if stamps == tuple(signature(path) for path in directories):
            _completed_cache[tracking] = (
                stamps,
                completed,
                cutoff,
                recent,
                completed_malformed,
            )
            _completed_cache.move_to_end(tracking)
            while len(_completed_cache) > _COMPLETED_CACHE_LIMIT:
                _completed_cache.popitem(last=False)

    live: dict[str, WorkMeta] = {}
    live_malformed: dict[tuple[WorkTier, str], set[str]] = {}
    for dirname in ("tasks", "features", "epics"):
        for column in ("1_backlog", "2_active"):
            _scan_candidate_directory(
                tracking / "docs" / dirname / column,
                live,
                live_malformed,
            )
    if live.keys() & completed.keys():
        duplicate = next(iter(live.keys() & completed.keys()))
        raise SchemaError(f"duplicate id {duplicate} in live and completed board")
    malformed = {**completed_malformed, **live_malformed}
    for meta in (*live.values(), *completed.values()):
        malformed.pop((meta.tier, meta.id), None)
    return live, completed, recent, malformed


def _scan_candidate_directory(
    directory: Path,
    output: dict[str, WorkMeta],
    malformed: dict[tuple[WorkTier, str], set[str]] | None = None,
) -> None:
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("*.md")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            meta = _scan_meta(path)
        except (SchemaError, OSError, UnicodeDecodeError):
            identity = _candidate_identity_from_filename(path.name)
            if malformed is not None and identity is not None:
                malformed.setdefault(identity, set()).add("malformed_document")
            continue
        if meta.id in output:
            raise SchemaError(
                f"duplicate id {meta.id} at {path} and {output[meta.id].path}"
            )
        output[meta.id] = meta


def _candidate_identity_from_filename(
    filename: str,
) -> tuple[WorkTier, str] | None:
    match = re.match(r"^(task|feat|epic)_([0-9]+)(?:_|\.md$)", filename)
    if match is None:
        return None
    prefix = match.group(1)
    tier: WorkTier = (
        "feature" if prefix == "feat" else "task" if prefix == "task" else "epic"
    )
    return tier, f"{prefix}_{match.group(2)}"


def _canonical_candidate_board(
    tracking: Path, cutoff: date
) -> tuple[
    dict[str, WorkMeta],
    dict[str, WorkMeta],
    dict[str, WorkMeta],
    dict[tuple[WorkTier, str], set[str]],
]:
    """Apply canonical checkout precedence while caching completed inventories.

    Only tracking checkouts own lifecycle documents in a split workspace.
    Product worktrees supply Git provenance separately, never stale plan copies.
    """
    from cascade.workspace.integration_worktree import (
        _meta_preference, is_trunk_pointer, load_registry_readonly,
    )
    from cascade.workspace.backlog_snapshot import read_provenance, snapshot_board

    live, completed, _recent, malformed = _candidate_board(tracking, cutoff)
    by_id = {**completed, **live}
    closed_epics = {
        work_id for work_id, meta in completed.items()
        if meta.tier == "epic" and meta.status == "completed"
        and not is_trunk_pointer(meta)
    }
    seen = {tracking.resolve()}
    for entry in load_registry_readonly(tracking):
        checkout = entry.path.resolve()
        if checkout in seen or not checkout.is_dir():
            continue
        seen.add(checkout)
        child_live, child_completed, _, child_malformed = _candidate_board(
            checkout, cutoff
        )
        for key, failures in child_malformed.items():
            malformed.setdefault(key, set()).update(failures)
        for work_id, meta in {**child_completed, **child_live}.items():
            current = by_id.get(work_id)
            if work_id not in closed_epics and (
                current is None or _meta_preference(meta) > _meta_preference(current)
            ):
                by_id[work_id] = meta
    if read_provenance(tracking) is not None:
        for work_id, meta in snapshot_board(tracking).by_id.items():
            if meta.tier != "epic":
                continue
            current = by_id.get(work_id)
            if current is None or (
                current.status == "backlog" and current.path.parent.name == "1_backlog"
            ):
                if meta.path.parent.name == "1_backlog" or meta.status == "cancelled":
                    by_id[work_id] = meta
    completed = {
        work_id: meta for work_id, meta in by_id.items()
        if meta.path.parent.name == "3_completed"
    }
    live = {work_id: meta for work_id, meta in by_id.items() if work_id not in completed}
    recent = {
        work_id: meta for work_id, meta in completed.items()
        if meta.status == "completed" and meta.updated >= cutoff
    }
    for meta in by_id.values():
        malformed.pop((meta.tier, meta.id), None)
    return live, completed, recent, malformed


def select_audit_candidates(
    cursor: str | None = None,
    budget: CandidateBudget | None = None,
    *,
    root: Path | None = None,
    today: date | None = None,
    monotonic: Callable[[], float] = time.monotonic,
    cancel_event: threading.Event | None = None,
) -> CandidatePage:
    """Return a bounded, fair, mutation-free page of canonical work refs.

    Cursor positions are independent per tier.  Selection rotates tiers and
    wraps each typed keyspace, so newly eligible lower IDs and older unresolved
    completed work are eventually admitted without a completed-document read.
    The caller owns persistence of the returned opaque cursor.
    """

    limit = budget or CandidateBudget()
    if cancel_event is not None and cancel_event.is_set():
        raise InterruptedError("audit candidate selection cancelled")
    with bounded_git_io(limit.max_seconds, cancel_event):
        return _select_audit_candidates(
            cursor,
            limit,
            root=root,
            today=today,
            monotonic=monotonic,
        )


def _select_audit_candidates(
    cursor: str | None,
    limit: CandidateBudget,
    *,
    root: Path | None,
    today: date | None,
    monotonic: Callable[[], float],
) -> CandidatePage:
    """Implementation kept inside the caller's whole-chain Git budget."""

    started = monotonic()
    product, tracking = _canonical_repositories(root)
    # ``merged_board`` acquires the product registry's file lock.  Candidate
    # selection needs lifecycle truth from tracking and reads product-worktree
    # provenance separately, so avoid even that incidental lock-file write.
    pool_states, ongoing_admissions = _decode_candidate_cursor(cursor)
    cutoff = (today or date.today()) - timedelta(days=7)
    live, completed, recent, malformed = _canonical_candidate_board(
        tracking, cutoff
    )
    reasons: dict[tuple[WorkTier, str], set[str]] = {}
    ongoing_keys: set[tuple[WorkTier, str]] = set()
    historical_keys: set[tuple[WorkTier, str]] = set()
    source_references: dict[tuple[WorkTier, str], list[str]] = {}
    errors: dict[tuple[WorkTier, str], set[str]] = {}

    for key, failures in malformed.items():
        reasons.setdefault(key, set()).add("malformed_document")
        errors.setdefault(key, set()).update(failures)
        ongoing_keys.add(key)

    for meta in live.values():
        key = (meta.tier, meta.id)
        if meta.status not in {"completed", "cancelled"}:
            reasons.setdefault(key, set()).add("nonterminal")
            ongoing_keys.add(key)
    for meta in recent.values():
        key = (meta.tier, meta.id)
        reasons.setdefault(key, set()).add("recently_completed")
        ongoing_keys.add(key)

    unresolved, unavailable = _unresolved_candidate_references(product)
    for ordinal, (source, work_id) in enumerate(unresolved):
        try:
            typed_id, tier = _typed_work_id(work_id)
        except AuditIdentityError:
            unavailable.append(f"{source}:invalid_work_id:{work_id}")
            continue
        key = (tier, str(typed_id))
        reasons.setdefault(key, set()).add(f"unresolved_{source}")
        source_references.setdefault(key, []).append(f"{source}:{ordinal}")
        historical_keys.add(key)
        meta = live.get(str(typed_id)) or completed.get(str(typed_id))
        if meta is not None and meta.status in {"completed", "cancelled"}:
            # An unresolved retained source is the scheduling obligation for a
            # terminal work item.  Route that identity through the historical
            # pool even if the document itself also falls in the recent window.
            reasons[key].discard("recently_completed")
            ongoing_keys.discard(key)
        if meta is None or meta.tier != tier:
            errors.setdefault(key, set()).add("canonical_document_unavailable")

    worktrees, worktree_errors = _registered_worktrees(product)
    unavailable.extend(worktree_errors)
    for key, path in worktrees.items():
        if not path.is_dir():
            errors.setdefault(key, set()).add("registered_worktree_unavailable")
            unavailable.append(f"worktree:{key[1]}:unavailable")
        meta = live.get(key[1]) or completed.get(key[1])
        if meta is None or meta.tier != key[0]:
            reasons.setdefault(key, set()).add("unresolved_cleanup")
            errors.setdefault(key, set()).add("canonical_document_unavailable")
            historical_keys.add(key)
        elif meta.status in {"completed", "cancelled"}:
            reasons.setdefault(key, set()).add("unresolved_cleanup")
            historical_keys.add(key)
    # A current work item can have many retained historical generations.  Keep
    # all of those references on its one candidate, but observe it through the
    # ongoing pool so the two pools remain disjoint within a pass.
    historical_keys.difference_update(ongoing_keys)
    pool_keys = {
        "ongoing": ongoing_keys,
        "historical": historical_keys,
    }
    lanes: dict[str, dict[WorkTier, list[str]]] = {
        pool: {
            tier: sorted(
                work_id for candidate_tier, work_id in keys if candidate_tier == tier
            )
            for tier in _CANDIDATE_TIERS
        }
        for pool, keys in pool_keys.items()
    }
    selected: list[AuditCandidate] = []
    continuation_cursors: list[str] = []
    selected_keys: set[tuple[WorkTier, str]] = set()
    while len(selected) < limit.max_items:
        if monotonic() - started >= limit.max_seconds:
            break
        ongoing_available = _pool_has_candidate(
            lanes["ongoing"], selected_keys
        )
        historical_available = _pool_has_candidate(
            lanes["historical"], selected_keys
        )
        if not ongoing_available and not historical_available:
            break
        pool = (
            "historical"
            if historical_available
            and (not ongoing_available or ongoing_admissions >= 3)
            else "ongoing"
        )
        tier, work_id = _next_pool_candidate(
            lanes[pool], pool_states[pool], selected_keys
        )
        if work_id is None:
            # The preferred pool wrapped entirely within this page.  The other
            # pool may still contain candidates not admitted in this pass.
            pool = "historical" if pool == "ongoing" else "ongoing"
            tier, work_id = _next_pool_candidate(
                lanes[pool], pool_states[pool], selected_keys
            )
            if work_id is None:
                break
        if pool == "historical":
            ongoing_admissions = 0
        elif historical_available:
            ongoing_admissions = min(3, ongoing_admissions + 1)
        key = (tier, work_id)
        selected_keys.add(key)
        typed_id, _ = _typed_work_id(work_id)
        candidate_errors = tuple(sorted(errors.get(key, ())))
        selected.append(
            AuditCandidate(
                work_id=typed_id,
                tier=tier,
                reasons=tuple(sorted(reasons[key])),
                tracking_repository=tracking,
                product_repository=product,
                registered_worktree=worktrees.get(key),
                evidence_available=not candidate_errors,
                evidence_errors=candidate_errors,
                source_references=tuple(source_references.get(key, ())),
            )
        )
        continuation_cursors.append(
            _encode_candidate_cursor(pool_states, ongoing_admissions)
        )
    return CandidatePage(
        candidates=tuple(selected),
        next_cursor=_encode_candidate_cursor(pool_states, ongoing_admissions),
        unavailable_evidence=tuple(sorted(set(unavailable))),
        continuation_cursors=tuple(continuation_cursors),
        deferred=len(selected_keys) < len(ongoing_keys | historical_keys),
    )


def select_candidates(
    cursor: str | None = None,
    budget: CandidateBudget | None = None,
    *,
    root: Path | None = None,
    today: date | None = None,
    monotonic: Callable[[], float] = time.monotonic,
) -> tuple[tuple[AuditCandidate, ...], str]:
    """Feature-contract spelling returning ``(work_refs, next_cursor)``."""

    page = select_audit_candidates(
        cursor, budget, root=root, today=today, monotonic=monotonic
    )
    return page.candidates, page.next_cursor


def _typed_work_id(value: str) -> tuple[AuditWorkId, WorkTier]:
    try:
        tier = parse_work_id_parts(value).tier
    except Exception as exc:
        raise AuditIdentityError(f"invalid work ID: {value!r}") from exc
    if tier == "task":
        return TaskId(value), tier
    if tier == "feature":
        return FeatureId(value), tier
    return EpicId(value), tier


def _next_candidate_id(
    lane: list[str],
    after: str | None,
    selected: set[tuple[WorkTier, str]],
    tier: WorkTier,
) -> str | None:
    if not lane:
        return None
    ordered = [item for item in lane if after is None or item > after]
    ordered.extend(item for item in lane if after is not None and item <= after)
    return next((item for item in ordered if (tier, item) not in selected), None)


def _pool_has_candidate(
    lanes: Mapping[WorkTier, list[str]],
    selected: set[tuple[WorkTier, str]],
) -> bool:
    return any(
        (tier, work_id) not in selected
        for tier, work_ids in lanes.items()
        for work_id in work_ids
    )


def _next_pool_candidate(
    lanes: Mapping[WorkTier, list[str]],
    state: dict[str, Any],
    selected: set[tuple[WorkTier, str]],
) -> tuple[WorkTier, str | None]:
    tier_index = state["next_tier"]
    for _ in _CANDIDATE_TIERS:
        tier = _CANDIDATE_TIERS[tier_index]
        tier_index = (tier_index + 1) % len(_CANDIDATE_TIERS)
        work_id = _next_candidate_id(
            lanes[tier], state["after"][tier], selected, tier
        )
        if work_id is not None:
            state["after"][tier] = work_id
            state["next_tier"] = tier_index
            return tier, work_id
    state["next_tier"] = tier_index
    return _CANDIDATE_TIERS[tier_index], None


def _encode_candidate_cursor(
    pool_states: Mapping[str, Mapping[str, Any]], ongoing_admissions: int
) -> str:
    payload = {
        "v": _CANDIDATE_CURSOR_VERSION,
        "pools": {
            pool: {
                "after": {
                    tier: pool_states[pool]["after"][tier]
                    for tier in _CANDIDATE_TIERS
                },
                "next_tier": pool_states[pool]["next_tier"],
            }
            for pool in _CANDIDATE_POOLS
        },
        "ongoing_admissions": ongoing_admissions,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _decode_candidate_cursor(
    cursor: str | None,
) -> tuple[dict[str, dict[str, Any]], int]:
    def empty_state() -> dict[str, dict[str, Any]]:
        return {
            pool: {
                "after": {tier: None for tier in _CANDIDATE_TIERS},
                "next_tier": 0,
            }
            for pool in _CANDIDATE_POOLS
        }

    if cursor is None:
        return empty_state(), 0
    if not isinstance(cursor, str) or not cursor:
        raise ValueError("candidate cursor must be a nonempty opaque string")
    if len(cursor) > 4096:
        raise ValueError("invalid candidate continuation cursor")
    try:
        padding = "=" * (-len(cursor) % 4)
        payload = json.loads(base64.urlsafe_b64decode(cursor + padding))
        version = payload["v"]
        if version == 1:
            # Version 1 had one position per tier.  Seed both new pools from
            # those positions so an upgrade neither replays the lowest IDs nor
            # loses unresolved historical work.
            after = _decode_cursor_positions(payload["after"])
            next_tier = _decode_cursor_tier(payload["next_tier"])
            states = empty_state()
            for pool in _CANDIDATE_POOLS:
                states[pool] = {"after": dict(after), "next_tier": next_tier}
            return states, 0
        if version != _CANDIDATE_CURSOR_VERSION:
            raise ValueError
        pools = payload["pools"]
        ongoing_admissions = payload["ongoing_admissions"]
        if type(ongoing_admissions) is not int or not 0 <= ongoing_admissions <= 3:
            raise ValueError
        states = {
            pool: {
                "after": _decode_cursor_positions(pools[pool]["after"]),
                "next_tier": _decode_cursor_tier(pools[pool]["next_tier"]),
            }
            for pool in _CANDIDATE_POOLS
        }
    except (
        KeyError,
        TypeError,
        ValueError,
        UnicodeDecodeError,
        binascii.Error,
        json.JSONDecodeError,
    ) as exc:
        raise ValueError("invalid candidate continuation cursor") from exc
    return states, ongoing_admissions


def _decode_cursor_positions(value: object) -> dict[WorkTier, str | None]:
    if not isinstance(value, Mapping):
        _raise_invalid_cursor()
    return {
        tier: value[tier]
        if value[tier] is None or isinstance(value[tier], str)
        else (_raise_invalid_cursor())
        for tier in _CANDIDATE_TIERS
    }


def _decode_cursor_tier(value: object) -> int:
    if type(value) is not int or not 0 <= value < len(_CANDIDATE_TIERS):
        _raise_invalid_cursor()
    return value


def _raise_invalid_cursor() -> None:
    raise ValueError("invalid cursor position")


def _read_json_source(path: Path, label: str) -> tuple[Any | None, str | None]:
    if not path.exists():
        return None, None
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None, f"{label}:unavailable"


def _unresolved_candidate_references(
    product: Path,
    sources: tuple[tuple[str, str], ...] = _UNRESOLVED_SOURCES,
    *,
    include_auditor_receipts: bool = True,
) -> tuple[list[tuple[str, str]], list[str]]:
    references: list[tuple[str, str]] = []
    unavailable: list[str] = []
    for label, filename in sources:
        from cascade.task.lifecycle_lock import lifecycle_root

        store_root = lifecycle_root(product) if label in {"action", "cleanup"} else product
        payload, error = _read_json_source(store_root / ".cascade" / filename, label)
        if error:
            unavailable.append(error)
            continue
        if payload is None:
            continue
        if not isinstance(payload, Mapping):
            unavailable.append(f"{label}:unavailable")
            continue
        _collect_unresolved_references(
            payload, label, references, include_auditor_receipts=include_auditor_receipts
        )
        if label == "reconciliation":
            reviews, review_error = _read_json_source(
                product / ".cascade" / "reviews.json", "review"
            )
            executions, execution_error = _read_json_source(
                lifecycle_root(product) / ".cascade" / "executions.json",
                "reconciliation",
            )
            execution_actions: Mapping[str, Any] | None = None
            if isinstance(executions, Mapping) and isinstance(
                executions.get("actions"), Mapping
            ):
                execution_actions = executions["actions"]
            elif executions is not None:
                execution_error = "reconciliation:unavailable"
            if review_error or (
                reviews is not None and not isinstance(reviews, Mapping)
            ):
                unavailable.append("reconciliation:unavailable")
            elif reviews is None:
                if _has_unresolved_resolution_review_identity(payload):
                    unavailable.append("reconciliation:unavailable")
            elif isinstance(reviews, Mapping):
                if not _collect_resolution_review_references(
                    payload,
                    reviews,
                    references,
                    execution_actions=execution_actions or {},
                    execution_unavailable=execution_error is not None,
                ):
                    unavailable.append("reconciliation:unavailable")
    return references, unavailable


def _has_unresolved_resolution_review_identity(value: Any) -> bool:
    """Return whether a live resolution row requires the review registry."""

    if isinstance(value, list):
        return any(_has_unresolved_resolution_review_identity(item) for item in value)
    if not isinstance(value, Mapping) or _reference_is_terminal(value):
        return False
    request = value.get("request")
    if isinstance(request, Mapping) and any(
        str(request.get(field) or "").strip()
        for field in ("review_id", "review_url")
    ):
        return True
    if _is_resolution_action_row(value):
        return True
    return any(
        _has_unresolved_resolution_review_identity(item)
        for item in value.values()
        if isinstance(item, (Mapping, list))
    )


def _collect_resolution_review_references(
    value: Any,
    reviews: Mapping[str, Any],
    references: list[tuple[str, str]],
    *,
    execution_actions: Mapping[str, Any],
    execution_unavailable: bool,
) -> bool:
    """Attribute real resolution-action rows through their review registry owner."""

    if isinstance(value, list):
        results = tuple(
            _collect_resolution_review_references(
                item,
                reviews,
                references,
                execution_actions=execution_actions,
                execution_unavailable=execution_unavailable,
            )
            for item in value
        )
        return all(results)
    if not isinstance(value, Mapping) or _reference_is_terminal(value):
        return True
    valid = True
    request = value.get("request")
    if isinstance(request, Mapping):
        review_id = str(request.get("review_id") or "").strip()
        review_url = str(request.get("review_url") or "").strip()
        id_matches: set[str] = set()
        url_matches: set[str] = set()
        for owner_id, record in reviews.items():
            if not isinstance(owner_id, str) or not isinstance(record, Mapping):
                continue
            number = str(record.get("number") or record.get("review_id") or "").strip()
            url = str(record.get("url") or record.get("review_url") or "").strip()
            # Epic close records retain the URL but may omit the numeric ID.
            # Recover only a recognized forge identity; never overwrite an
            # explicit (potentially conflicting) number in the registry.
            if not number:
                try:
                    parsed_url = urlsplit(url)
                    path = parsed_url.path if parsed_url.scheme in {"http", "https"} and parsed_url.netloc else ""
                except ValueError:
                    path = ""
                match = re.search(r"/(?:pull|merge_requests)/(\d+)/?$", path)
                if match:
                    number = match.group(1)
            if review_id and review_id == number:
                id_matches.add(owner_id)
            if review_url and review_url == url:
                url_matches.add(owner_id)
        identity_matches = [
            matches
            for identity, matches in (
                (review_id, id_matches),
                (review_url, url_matches),
            )
            if identity
        ]
        owners = {
            next(iter(matches))
            for matches in identity_matches
            if len(matches) == 1
        }
        owner_id = (
            next(iter(owners))
            if identity_matches
            and all(len(matches) == 1 for matches in identity_matches)
            and len(owners) == 1
            else None
        )
        if owner_id is not None and _looks_like_work_id(owner_id):
            if _is_resolution_action_row(value) and execution_unavailable:
                valid = False
            elif not _completed_resolution_execution(
                value, request, owner_id, reviews, execution_actions
            ):
                references.append(("reconciliation", owner_id))
        else:
            valid = False
        # An action is a record boundary. Its handoff repeats action_id, but
        # is not another persisted resolution action requiring its own request.
        return valid
    elif _is_resolution_action_row(value):
        return False
    for item in value.values():
        if isinstance(item, (Mapping, list)):
            valid = (
                _collect_resolution_review_references(
                    item,
                    reviews,
                    references,
                    execution_actions=execution_actions,
                    execution_unavailable=execution_unavailable,
                )
                and valid
            )
    return valid


def _completed_resolution_execution(
    admission: Mapping[str, Any],
    request: Mapping[str, Any],
    owner_id: str,
    reviews: Mapping[str, Any],
    execution_actions: Mapping[str, Any],
) -> bool:
    """Join a retained admission to its exact, authoritatively completed repair."""

    action_id = str(admission.get("action_id") or "").strip()
    execution = execution_actions.get(action_id)
    if not action_id or not isinstance(execution, Mapping):
        return False
    reconciliation = execution.get("completion_reconciliation")
    recovery = execution.get("recovery")
    if (
        execution.get("action_id") != action_id
        or execution.get("action_kind") not in {"review_health", "review_rebase"}
        or execution.get("recovery_state") != "completed"
        or not isinstance(reconciliation, Mapping)
        or reconciliation.get("reason") != "review_health_restored"
        or not isinstance(recovery, Mapping)
    ):
        return False
    owning_team = recovery.get("owning_team")
    evidence = recovery.get("evidence")
    if (
        not isinstance(owning_team, Mapping)
        or owning_team.get("work_id") != owner_id
        or not isinstance(evidence, Mapping)
        or evidence.get("affected_work_id") != owner_id
    ):
        return False
    registry_review = reviews.get(owner_id)
    if not isinstance(registry_review, Mapping):
        return False
    registry_url = str(
        registry_review.get("url") or registry_review.get("review_url") or ""
    ).strip()
    try:
        parsed_url = urlsplit(registry_url)
    except ValueError:
        return False
    if (
        parsed_url.scheme not in {"http", "https"}
        or not parsed_url.netloc
        or parsed_url.query
        or parsed_url.fragment
    ):
        return False
    match = re.fullmatch(
        r"/(?:[^/]+/){2,}(?:pull/(\d+)|-/merge_requests/(\d+))/?",
        parsed_url.path,
    )
    if match is None:
        return False
    url_review_id = next(group for group in match.groups() if group is not None)
    url_forge = "github" if match.group(1) is not None else "gitlab"
    supplied_forges = (
        str(identity.get("forge") or "").strip().lower()
        for identity in (registry_review, request, evidence)
    )
    if any(forge and forge != url_forge for forge in supplied_forges):
        return False
    registry_review_id = str(
        registry_review.get("number") or registry_review.get("review_id") or ""
    ).strip()
    if registry_review_id and registry_review_id != url_review_id:
        return False
    if any(
        str(identity.get("review_url") or "").strip() != registry_url
        for identity in (request, evidence)
    ):
        return False
    supplied_review_ids = (
        str(identity.get("review_id") or "").strip()
        for identity in (request, evidence)
    )
    return all(
        not supplied_review_id or supplied_review_id == url_review_id
        for supplied_review_id in supplied_review_ids
    )


def _is_resolution_action_row(value: Mapping[str, Any]) -> bool:
    """Distinguish a persisted action from its surrounding registry wrappers."""

    return any(value.get(field) is not None for field in ("action_id", "idempotency_key"))


def _reference_is_terminal(value: Mapping[str, Any]) -> bool:
    states = {
        str(value.get(field)).lower()
        for field in (
            "status",
            "state",
            "stage",
            "outcome",
            "recovery_state",
            "result",
            "decision",
        )
        if value.get(field) is not None
    }
    return (bool(states) and states.issubset(_TERMINAL_MARKERS)) or value.get(
        "closed"
    ) is True


def _collect_unresolved_references(
    value: Any,
    source: str,
    references: list[tuple[str, str]],
    *,
    inherited_id: str | None = None,
    include_auditor_receipts: bool = True,
) -> None:
    if isinstance(value, list):
        for item in value:
            _collect_unresolved_references(
                item, source, references, include_auditor_receipts=include_auditor_receipts
            )
        return
    if not isinstance(value, Mapping):
        return
    if not include_auditor_receipts and _auditor_receipt(value):
        return
    if _reference_is_terminal(value):
        return
    identity_fields = {
        "work_id",
        "affected_work_id",
        "task_id",
        "feature_id",
        "epic_id",
        "review_owner_id",
    }
    ids = {
        item
        for key, item in value.items()
        if (
            key in identity_fields
            or key.endswith("_work_id")
            or key == "owner_id"
            and isinstance(item, str)
            and _looks_like_work_id(item)
        )
        and isinstance(item, str)
    }
    if inherited_id is not None:
        ids.add(inherited_id)
    references.extend((source, item) for item in ids)
    for key, item in value.items():
        child_id = None
        if isinstance(key, str):
            if _looks_like_work_id(key):
                child_id = key
            else:
                prefix = key.partition(":")[0]
                child_id = prefix if _looks_like_work_id(prefix) else None
        if isinstance(item, (Mapping, list)):
            _collect_unresolved_references(
                item, source, references, inherited_id=child_id,
                include_auditor_receipts=include_auditor_receipts,
            )


def _auditor_receipt(row: Mapping[str, Any]) -> bool:
    """Audit bookkeeping is not a new authoritative lifecycle failure."""
    return row.get("action_kind") in {
        "health_auditor_capability_probe", "health_auditor_reservation"
    } or bool(row.get("reservation_id") and row.get("durable_store"))


def _looks_like_work_id(value: str) -> bool:
    try:
        parse_work_id_parts(value)
    except Exception:
        return False
    return True


def _registered_worktrees(
    product: Path,
) -> tuple[dict[tuple[WorkTier, str], Path], list[str]]:
    payload, error = _read_json_source(
        product / ".cascade" / "worktrees.json", "worktree_registry"
    )
    if error:
        return {}, [error]
    if payload is None:
        return {}, []
    entries = payload.get("entries") if isinstance(payload, Mapping) else None
    if not isinstance(entries, list):
        return {}, ["worktree_registry:unavailable"]
    result: dict[tuple[WorkTier, str], Path] = {}
    unavailable: list[str] = []
    for row in entries:
        if not isinstance(row, Mapping):
            unavailable.append("worktree_registry:invalid_entry")
            continue
        work_id, tier, raw_path = row.get("work_id"), row.get("kind"), row.get("path")
        if (
            not isinstance(work_id, str)
            or tier not in _CANDIDATE_TIERS
            or not isinstance(raw_path, str)
        ):
            unavailable.append("worktree_registry:invalid_entry")
            continue
        try:
            _, actual_tier = _typed_work_id(work_id)
        except AuditIdentityError:
            unavailable.append(f"worktree_registry:invalid_work_id:{work_id}")
            continue
        if actual_tier != tier:
            unavailable.append(f"worktree_registry:tier_mismatch:{work_id}")
            continue
        path = Path(raw_path)
        result[(actual_tier, work_id)] = (
            path.resolve() if path.is_absolute() else (product / path).resolve()
        )
    return result, unavailable


@dataclass(frozen=True, slots=True)
class AuditIncidentIdentity:
    identity: AuditIdentity
    failure_class: str
    evidence: AuditEvidence

    def __post_init__(self) -> None:
        if type(self.identity) not in {
            TaskAuditIdentity,
            FeatureAuditIdentity,
            EpicAuditIdentity,
        }:
            raise AuditIdentityError("incident identity must be a typed audit identity")
        if type(self.failure_class) is not str or not self.failure_class:
            raise AuditIdentityError("incident failure_class is required")
        _require_exact(self.evidence, AuditEvidence, "evidence")

    @property
    def work_id(self) -> TaskId | FeatureId | EpicId:
        return self.identity.work_id

    @property
    def tier(self) -> WorkTier:
        return self.identity.tier

    @property
    def document_revision(self) -> DocumentRevision | None:
        return self.identity.document_revision

    @property
    def git_head(self) -> GitHead | None:
        return self.identity.git_head

    @property
    def branch(self) -> BranchName | None:
        return self.identity.branch

    @property
    def generation(self) -> AuditGeneration:
        return self.identity.generation


@dataclass(frozen=True, slots=True)
class AuditObservation:
    identity: AuditIdentity
    classification: AuditClassification
    reason: str
    evidence: AuditEvidence
    incident: AuditIncidentIdentity | None = None

    def __post_init__(self) -> None:
        if self.classification not in {
            "healthy",
            "expected_wait",
            "proven_incident",
            "unavailable_evidence",
        }:
            raise AuditIdentityError("unknown audit classification")
        _require_exact(self.evidence, AuditEvidence, "evidence")
        if self.classification == "proven_incident":
            _require_exact(self.incident, AuditIncidentIdentity, "incident")
        elif self.incident is not None:
            raise AuditIdentityError(
                "only a proven incident may carry incident identity"
            )

    @property
    def work_id(self) -> TaskId | FeatureId | EpicId:
        return self.identity.work_id

    @property
    def tier(self) -> WorkTier:
        return self.identity.tier

    @property
    def document_revision(self) -> DocumentRevision | None:
        return self.identity.document_revision

    @property
    def git_head(self) -> GitHead | None:
        return self.identity.git_head

    @property
    def branch(self) -> BranchName | None:
        return self.identity.branch

    @property
    def generation(self) -> AuditGeneration:
        return self.identity.generation


def _require_exact(value: object, expected: type, field: str) -> None:
    if type(value) is not expected:
        raise AuditIdentityError(f"{field} must be {expected.__name__}")


def _require_optional_exact(value: object, expected: type, field: str) -> None:
    if value is not None:
        _require_exact(value, expected, field)


def project_audit_observation(
    work_id: str,
    *,
    root: Path | None = None,
    timeout_seconds: float | None = None,
    cancel_event: threading.Event | None = None,
    monotonic: Callable[[], float] = time.monotonic,
    board_snapshot: BoardIndex | None = None,
) -> AuditObservation:
    """Project one canonical work item without invoking any mutation path."""

    if timeout_seconds is not None and timeout_seconds <= 0:
        raise subprocess.TimeoutExpired("audit observation", timeout_seconds)
    if cancel_event is not None and cancel_event.is_set():
        raise InterruptedError("audit observation cancelled")
    if timeout_seconds is not None:
        with bounded_git_io(timeout_seconds, cancel_event):
            return _project_audit_observation(
                work_id,
                root=root,
                timeout_seconds=timeout_seconds,
                cancel_event=cancel_event,
                monotonic=monotonic,
                board_snapshot=board_snapshot,
            )
    return _project_audit_observation(
        work_id,
        root=root,
        timeout_seconds=timeout_seconds,
        cancel_event=cancel_event,
        monotonic=monotonic,
        board_snapshot=board_snapshot,
    )


def _project_audit_observation(
    work_id: str,
    *,
    root: Path | None,
    timeout_seconds: float | None,
    cancel_event: threading.Event | None,
    monotonic: Callable[[], float],
    board_snapshot: BoardIndex | None,
) -> AuditObservation:
    """Implementation kept inside the caller's whole-chain Git budget."""

    deadline = (
        None if timeout_seconds is None else monotonic() + timeout_seconds
    )
    product, tracking = _canonical_repositories(root)
    board = board_snapshot or merged_board_readonly(tracking)
    doc = _read_canonical_doc(work_id, board)
    return _project_doc(
        doc,
        board=board,
        product=product,
        tracking=tracking,
        deadline=deadline,
        cancel_event=cancel_event,
        monotonic=monotonic,
    )


def project_audit_observations(
    *, root: Path | None = None
) -> tuple[AuditObservation, ...]:
    """Project the canonical board in stable tier/ID order, without writes."""

    product, tracking = _canonical_repositories(root)
    board = merged_board_readonly(tracking)
    order = {"epic": 0, "feature": 1, "task": 2}
    docs = (
        _read_canonical_doc(meta.id, board)
        for meta in sorted(
            board.by_id.values(), key=lambda row: (order[row.tier], row.id)
        )
    )
    return tuple(
        _project_doc(doc, board=board, product=product, tracking=tracking)
        for doc in docs
    )


def _read_canonical_doc(work_id: str, board: BoardIndex) -> WorkDoc:
    """Read the fresh canonical path without a second, mutable registry lookup."""
    meta = board.by_id.get(work_id)
    if meta is None:
        raise NotFound(work_id)
    doc = parse_doc(meta.path)
    try:
        checkout = git_root_for_path(meta.path)
    except GitError:
        return doc
    doc.sha = last_commit_touching(checkout, meta.path.resolve().relative_to(checkout))
    return doc


def _canonical_repositories(root: Path | None) -> tuple[Path, Path]:
    requested = resolve_root(root)
    project = get_project_context()
    if project is not None and (
        requested in {project.target.root.resolve(), project.tracking.root.resolve()}
        or requested.is_relative_to(
            project.target.root.resolve() / ".cascade" / "worktrees"
        )
    ):
        product = project.target.root.resolve()
    else:
        product = requested
    return product, resolve_tracking_root(product)


def _project_doc(
    doc: WorkDoc,
    *,
    board: BoardIndex,
    product: Path,
    tracking: Path,
    deadline: float | None = None,
    cancel_event: threading.Event | None = None,
    monotonic: Callable[[], float] = time.monotonic,
) -> AuditObservation:
    local_error = None
    try:
        local_fingerprint = local_audit_fingerprint(doc.meta.id, root=product)
    except Exception as exc:
        local_fingerprint = None
        local_error = f"local_evidence:{type(exc).__name__}"
    worktrees, worktree_errors = _registered_worktrees(product)
    worktree = worktrees.get((doc.meta.tier, doc.meta.id))
    git_root = worktree if worktree is not None else product
    git_head = (
        head_sha(
            git_root,
            timeout=_remaining_audit_time(deadline, monotonic, cancel_event),
            cancel_event=cancel_event,
        )
        if git_root.is_dir()
        else None
    )
    branch = (
        _branch(
            git_root,
            timeout=_remaining_audit_time(deadline, monotonic, cancel_event),
            cancel_event=cancel_event,
        )
        if git_root.is_dir()
        else None
    )
    execution: Mapping[str, Any] | None = None
    gates: list[str] = []
    errors: list[str] = list(worktree_errors)
    if worktree is not None and not worktree.is_dir():
        errors.append("registered_worktree_unavailable")
    if doc.sha is None:
        errors.append("document_revision_unavailable")
    if git_head is None:
        errors.append("git_head_unavailable")
    if branch is None:
        errors.append("branch_unavailable")

    if doc.meta.tier == "task":
        execution = execution_views({doc.meta.id}, root=product).get(doc.meta.id)
        if execution is not None and execution.get("phase") in {
            "awaiting_merge",
            "merge_blocked",
        }:
            queued, queue_error = _task_delivery_queue_state(doc.meta.id, product)
            execution = {**execution, "delivery_queued": queued}
            if queue_error is not None:
                errors.append(queue_error)
    else:
        execution, runtime_error = _parent_runtime_evidence(doc, product=product)
        if runtime_error is not None:
            errors.append(runtime_error)
    protected_gates, gate_errors = _protected_gates(doc, board, tracking=tracking, product=product)
    gates.extend(protected_gates)
    errors.extend(gate_errors)
    review_gate, review_error = _review_gate(doc.meta.id, product)
    if review_gate is not None:
        gates.append(review_gate)
    if review_error is not None:
        errors.append(review_error)
    if doc.meta.tier == "feature":
        try:
            readiness = compute_feature_readiness(
                doc.meta.id, root=tracking, board=board,
                review_refusals={doc.meta.id: "blocking comments" if "review_threads_blocking" in gates else None},
            )
            if readiness is not None:
                gates.extend(readiness.blockers)
        except Exception as exc:
            errors.append(f"feature_readiness:{type(exc).__name__}")
    elif doc.meta.tier == "epic" and doc.meta.status not in {"completed", "cancelled"} and doc.meta.plan_approved_at is None:
        gates.append("plan_approval")
        if doc.meta.status == "active":
            try:
                readiness = compute_epic_plan_readiness(
                    doc.meta.id, root=tracking, board=board
                )
                if readiness is not None:
                    gates.extend(blocker.code for blocker in readiness.blockers)
            except Exception as exc:
                errors.append(f"epic_readiness:{type(exc).__name__}")

    unresolved, recovery_error = _unresolved_references(doc.meta.id, product)
    if recovery_error is not None:
        errors.append(recovery_error)
    if local_error is not None:
        errors.append(local_error)
    if (
        worktree is not None
        and doc.meta.tier == "task"
        and doc.meta.status in {"completed", "cancelled"}
    ):
        unresolved = (*unresolved, f"worktree:{doc.meta.id}")
    evidence = AuditEvidence(
        tracking_repository=tracking,
        product_repository=product,
        status=doc.meta.status,
        parent_id=doc.meta.parent,
        child_ids=tuple(doc.meta.children),
        dependency_ids=tuple(doc.meta.depends_on),
        owners=tuple(doc.meta.owners),
        execution=execution,
        gates=tuple(dict.fromkeys(gates)),
        unresolved_references=unresolved,
        errors=tuple(errors),
        local_fingerprint=local_fingerprint,
    )
    if doc.meta.tier in {"feature", "epic"}:
        evidence = replace(
            evidence,
            parent_action=_parent_action_evidence(
                doc,
                board=board,
                evidence=evidence,
                worktree_registered=worktree is not None,
                actual_branch=branch,
                monotonic=monotonic,
            ),
        )
    generation = _generation(doc, git_head, branch, evidence, board=board)
    identity = _identity(doc, git_head, branch, generation)
    classification, reason = _classification(doc, board, evidence)
    incident = (
        AuditIncidentIdentity(identity, incident_failure_class(doc.meta.tier, reason, evidence), evidence)
        if classification == "proven_incident"
        else None
    )
    try:
        unchanged = local_fingerprint is not None and local_audit_fingerprint(doc.meta.id, root=product) == local_fingerprint
    except Exception:
        unchanged = False
    if not unchanged and local_error is None:
        return AuditObservation(
            identity, "unavailable_evidence", "local_evidence_changed",
            replace(evidence, errors=(*evidence.errors, "local_evidence_changed")), None,
        )
    return AuditObservation(identity, classification, reason, evidence, incident)


def incident_failure_class(tier: WorkTier, reason: str, evidence: AuditEvidence) -> str:
    """Map observed symptoms to the existing owning recovery contract.

    Keep manual blockage and unknown evidence unclassified: neither authorizes
    a retry. Later adapters may register additional concrete incident classes.
    """
    if tier == "task":
        execution = evidence.execution or {}
        if reason == "blocked" and execution.get("outcome") == "failed":
            return "blocked_task_failed"
        if reason == "stale":
            return "stalled_execution"
        if reason == "merge_blocked":
            return "delivery_reconciliation"
        if reason == "validated_delivery_missing":
            return "validated_delivery_missing"
    if reason == "unresolved_recovery_reference":
        try:
            referenced = set(evidence.unresolved_references)
            if tier == "task" and any(
                row.get("action_kind") == "queued_task_merge"
                and row.get("action_id") in referenced
                and row.get("failure_classification")
                == "parent_lifecycle_mismatch"
                for row in recovery_actions(root=evidence.product_repository)
            ):
                return "parent_lifecycle_mismatch"
            if any(
                row.get("action_kind") == "integration_branch_update"
                and row.get("action_id") in referenced
                for row in recovery_actions(root=evidence.product_repository)
            ):
                return "integration_branch_update"
        except Exception:
            # Observation already reports store reachability separately.  Do
            # not infer executable authority from an unreadable recovery row.
            pass
    if tier in {"feature", "epic"} and evidence.parent_action is not None:
        action = evidence.parent_action.candidate_action
        if action == "resume_planning_owner":
            return "parent_owner_stalled"
        if action.startswith("restore_child_dispatch:"):
            return "child_dispatch_stalled"
        if action == "publish_integration_review":
            return "publication_stalled"
        if action == "reconcile_completion_rollup":
            return "completion_rollup_stalled"
    return reason


def local_audit_fingerprint(work_id: str, *, root: Path) -> str:
    """Fingerprint scoped local authority without subprocess or network I/O.

    Reservation compares this under the lifecycle lock. Include related plan
    content, comments, leases, review and action records, so a gate or child
    change between projection and admission invalidates the prepared evidence.
    Auditor receipts and clock-derived lease age are not authority changes.
    """
    product, tracking = _canonical_repositories(root)
    board = merged_board_readonly(tracking)
    owner = board.by_id[work_id]
    ids = {work_id, *owner.children, *owner.depends_on}
    # Ancestor comments (including an Epic thread affecting a Task through its
    # Feature) are protected inputs even when no ancestor document changed.
    parent_id = owner.parent
    while parent_id and parent_id not in ids:
        ids.add(parent_id)
        parent = board.by_id.get(parent_id)
        parent_id = parent.parent if parent is not None else None
    ids.update(meta.id for meta in board.by_id.values() if meta.parent == work_id)
    ids.update(
        dependency for meta in board.by_id.values() if meta.parent == work_id
        for dependency in meta.depends_on
    )
    documents = {}
    comments = {}
    from cascade.comments.store import sidecar_path

    for related_id in sorted(ids):
        meta = board.by_id.get(related_id)
        documents[related_id] = (
            (str(meta.path), hashlib.sha256(meta.path.read_bytes()).hexdigest())
            if meta is not None else None
        )
        path = sidecar_path(related_id, root=tracking, board=board, readonly=True)
        comments[related_id] = (str(path), hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None)
    views = execution_views({key for key in ids if key.startswith("task_")}, root=product)
    executions = {
        key: ({name: value for name, value in view.items() if name != "heartbeat_age_seconds"} if view is not None else None)
        for key, view in views.items()
    }
    delivery_queue, delivery_queue_error = _task_delivery_queue_membership(ids, product)
    if delivery_queue_error is not None:
        raise ValueError(delivery_queue_error)
    actions = [
        row for row in recovery_actions(root=product)
        if (row.get("affected_work_id") or ((row.get("recovery") or {}).get("evidence") or {}).get("affected_work_id")) in ids
        and row.get("action_kind") not in {"health_auditor_capability_probe", "health_auditor_reservation"}
        and ":health_" not in str(row.get("action_id", ""))
    ]
    reviews, review_error = _read_json_source(product / ".cascade" / "reviews.json", "review")
    if review_error:
        raise ValueError(review_error)
    worktrees, errors = _registered_worktrees(product)
    payload = {
        "documents": documents, "comments": comments, "executions": executions,
        "actions": sorted(actions, key=lambda row: str(row.get("action_id"))),
        "reviews": {key: reviews.get(key) for key in sorted(ids)} if isinstance(reviews, Mapping) else None,
        "worktrees": [(key, str(path), path.is_dir()) for key, path in sorted(worktrees.items()) if key[1] in ids],
        "registry_errors": errors,
        "delivery_queue": delivery_queue,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _dependency_gates(doc: WorkDoc, board: BoardIndex, *, root: Path) -> tuple[list[str], list[str]]:
    from cascade.dependency_evaluation import evaluate_dependencies

    evaluation = evaluate_dependencies(doc.meta, root=root, board=board)
    gates = [f"dependency:{row.work_id}" for row in evaluation.dependencies if not row.complete]
    errors = [
        f"dependency_status_unavailable:{row.work_id}"
        for row in evaluation.dependencies if row.outcome == "dependency_status_unavailable"
    ]
    return gates, errors


def _human_action_gates(work_id: str, *, root: Path) -> list[str]:
    """An explicit human decision is a wait, not a failed repair attempt."""
    return [
        f"human_gate:{row['action_id']}"
        for row in recovery_actions(root=root)
        if row.get("action_id") and not _auditor_receipt(row)
        and row.get("recovery_state") == "awaiting_human_gate"
        and (row.get("affected_work_id") or ((row.get("recovery") or {}).get("evidence") or {}).get("affected_work_id")) == work_id
    ]


def _protected_gates(
    doc: WorkDoc, board: BoardIndex, *, tracking: Path, product: Path
) -> tuple[list[str], list[str]]:
    """Shared hard waits for direct observations and derived child incidents."""
    from cascade.comments.gate import blocking_threads_for

    gates, errors = _dependency_gates(doc, board, root=tracking)
    try:
        if blocking_threads_for(doc.meta.id, root=tracking, board=board, readonly=True).blocked:
            gates.append("review_threads_blocking")
    except Exception as exc:
        errors.append(f"comment_evidence:{type(exc).__name__}")
    try:
        gates.extend(_human_action_gates(doc.meta.id, root=product))
    except Exception:
        errors.append("action_recovery_unavailable")
    return gates, errors


def _unresolved_references(
    work_id: str, product: Path
) -> tuple[tuple[str, ...], str | None]:
    try:
        actions = recovery_actions(root=product)
    except Exception:
        return (), "action_recovery_unavailable"
    references = {
        str(row.get("action_id"))
        for row in actions
        if row.get("recovery_state") != "completed"
        and not _auditor_receipt(row)
        and (
            row.get("affected_work_id") == work_id
            or ((row.get("recovery") or {}).get("evidence") or {}).get(
                "affected_work_id"
            )
            == work_id
        )
        and row.get("action_id")
    }
    unresolved, errors = _unresolved_candidate_references(
        product, _UNRESOLVED_SOURCES[2:], include_auditor_receipts=False
    )
    references.update(
        f"{source}:{work_id}"
        for source, candidate_id in unresolved
        if candidate_id == work_id and source in {"reconciliation", "cleanup"}
    )
    relevant_error = next(
        (
            error
            for error in errors
            if error.split(":", 1)[0] in {"reconciliation", "cleanup"}
        ),
        None,
    )
    return tuple(sorted(references)), relevant_error


def _review_gate(work_id: str, product: Path) -> tuple[str | None, str | None]:
    """An open review remains a human wait even after its work doc completes."""

    payload, error = _read_json_source(product / ".cascade" / "reviews.json", "review")
    if error is not None:
        return None, error
    if payload is None:
        return None, None
    if not isinstance(payload, Mapping):
        return None, "review:unavailable"
    record = payload.get(work_id)
    if record is None:
        return None, None
    if not isinstance(record, Mapping):
        return None, "review:unavailable"
    return ("review_pending", None) if not record.get("closed") else (None, None)


def _parent_runtime_evidence(
    doc: WorkDoc, *, product: Path
) -> tuple[Mapping[str, Any], str | None]:
    """Read parent owner/queue facts without creating a missing checkpoint."""

    from cascade.watchdog.queue_cursor import queue_byte_size
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    checkpoint = product / ".cascade" / "checkpoints" / f"{doc.meta.id}.sqlite"
    owner_live = graph_turn_owner_is_live(doc.meta.id)
    cursor = 0
    durable_inflight = False
    if checkpoint.is_file():
        try:
            from cascade.workspace.kickoff import (
                _graph_has_inflight_turn,
                _queue_offset,
            )

            cursor = _queue_offset(
                doc.meta.id,
                doc.meta.tier,
                root=product,
                feature_id=None,
            )
            durable_inflight = _graph_has_inflight_turn(
                doc.meta.id,
                doc.meta.tier,
                root=product,
                feature_id=None,
            )
        except Exception as exc:
            return {}, f"parent_runtime:{type(exc).__name__}"
    try:
        queued_bytes = queue_byte_size(doc.meta.id, root=product)
    except Exception as exc:
        return {}, f"parent_queue:{type(exc).__name__}"
    return {
        "owner_live": owner_live,
        "durable_inflight": durable_inflight,
        "queue_cursor": cursor,
        "queue_size": queued_bytes,
        "pending_input": queued_bytes > cursor,
    }, None


def _parent_action_evidence(
    doc: WorkDoc,
    *,
    board: BoardIndex,
    evidence: AuditEvidence,
    worktree_registered: bool,
    actual_branch: str | None,
    monotonic: Callable[[], float],
) -> ParentActionEvidence | None:
    """Classify a parent candidate, then require unchanged interval evidence."""

    runtime = evidence.execution or {}
    hard_gate = next(
        (gate for gate in evidence.gates if gate != "review_pending"), None
    )
    if hard_gate is not None:
        _clear_parent_episode(evidence.product_repository, doc.meta.id)
        return ParentActionEvidence(
            responsible_work_id=doc.meta.id,
            candidate_action=_gate_action(hard_gate),
            state="gated",
            reason=hard_gate,
        )
    if runtime.get("owner_live"):
        _clear_parent_episode(evidence.product_repository, doc.meta.id)
        return ParentActionEvidence(
            doc.meta.id, "resume_planning_owner", "gated", "live_owner"
        )
    if runtime.get("pending_input"):
        _clear_parent_episode(evidence.product_repository, doc.meta.id)
        return ParentActionEvidence(
            doc.meta.id, "deliver_pending_input", "gated", "pending_input"
        )
    if "review_pending" in evidence.gates:
        _clear_parent_episode(evidence.product_repository, doc.meta.id)
        return ParentActionEvidence(
            doc.meta.id, "await_review", "gated", "review_pending"
        )

    candidate: tuple[str, str] | None = None
    expected_branch = (
        f"{'feat' if doc.meta.tier == 'feature' else 'epic'}/{doc.meta.id}"
    )
    if worktree_registered and actual_branch != expected_branch:
        candidate = ("reconcile_integration_branch", "branch_discrepancy")
    elif doc.meta.status == "cancelling":
        candidate = ("resume_cancellation", "cancellation_incomplete")
    elif doc.meta.status == "cancelled" and worktree_registered:
        candidate = ("reconcile_cancellation_cleanup", "cancelled_worktree_retained")
    elif doc.meta.status == "completed" and worktree_registered:
        candidate = ("publish_integration_review", "local_integration_unpublished")
    elif doc.meta.status in {"backlog", "ready_to_plan"} and worktree_registered:
        candidate = ("reconcile_return_transition", "returned_worktree_retained")
    elif (
        doc.meta.status not in {"completed", "cancelled"}
        and _parent_revision_is_stale(doc, board)
    ) and not any(
        board.by_id.get(child_id) is not None
        and board.by_id[child_id].status == "active"
        for child_id in doc.meta.children
    ):
        candidate = ("resume_owner_with_fresh_parent", "stale_parent_revision")
    else:
        graph_problem = _child_graph_problem(doc, board)
        if graph_problem is not None:
            candidate = ("reconcile_child_graph", graph_problem)
        elif doc.meta.status == "active":
            gated_child = _gated_child_dispatch(doc, board, evidence)
            if gated_child is not None:
                action, gate = gated_child
                _clear_parent_episode(evidence.product_repository, doc.meta.id)
                return ParentActionEvidence(doc.meta.id, action, "gated", gate)
            candidate = _active_parent_candidate(doc, board, evidence)

    if candidate is None:
        _clear_parent_episode(evidence.product_repository, doc.meta.id)
        return None
    action, reason = candidate
    return _observe_parent_candidate(
        doc,
        evidence=evidence,
        action=action,
        reason=reason,
        now=monotonic(),
    )


def _gate_action(gate: str) -> str:
    if gate.startswith("dependency:") or gate.startswith("unmet_deps"):
        return "await_dependency"
    if gate in {"plan_approval", "not_approved"}:
        return "await_approval"
    if gate == "review_threads_blocking":
        return "await_comment_resolution"
    if gate.startswith("human_gate:"):
        return "await_human_decision"
    return "await_lifecycle_gate"


def _parent_revision_is_stale(doc: WorkDoc, board: BoardIndex) -> bool:
    if doc.meta.tier != "feature" or not doc.meta.parent or not doc.meta.parent_rev:
        return False
    parent = board.by_id.get(doc.meta.parent)
    if parent is None:
        return False
    return _read_canonical_doc(parent.id, board).sha != doc.meta.parent_rev


def _child_graph_problem(doc: WorkDoc, board: BoardIndex) -> str | None:
    for child_id in doc.meta.children:
        child = board.by_id.get(child_id)
        if child is None:
            return f"child_missing:{child_id}"
        if child.parent != doc.meta.id:
            return f"child_parent_mismatch:{child_id}"
        expected_tier = "task" if doc.meta.tier == "feature" else "feature"
        if child.tier != expected_tier:
            return f"child_tier_mismatch:{child_id}"
    return None


def _active_parent_candidate(
    doc: WorkDoc, board: BoardIndex, evidence: AuditEvidence
) -> tuple[str, str] | None:
    children = [board.by_id[child_id] for child_id in doc.meta.children]
    if any(child.status == "active" for child in children):
        return None
    if children and all(
        child.status in {"completed", "cancelled"} for child in children
    ):
        if any(child.status == "cancelled" for child in children):
            return "reconcile_child_cancellation", "cancelled_child_unreconciled"
        return "reconcile_completion_rollup", "completed_children_unrolled"
    dispatchable = _dispatchable_child(doc, children, board, evidence)
    if dispatchable is not None:
        return (
            f"restore_child_dispatch:{dispatchable}",
            f"dispatchable_child:{dispatchable}",
        )
    if not children or (evidence.execution or {}).get("durable_inflight"):
        return "resume_planning_owner", "planning_owner_absent"
    return None


def _dispatchable_child(
    doc: WorkDoc,
    children: list[WorkMeta],
    board: BoardIndex,
    evidence: AuditEvidence,
) -> str | None:
    for child in children:
        if child.status not in {"backlog", "ready_to_plan"}:
            continue
        if any(
            board.by_id.get(dependency) is None
            or board.by_id[dependency].status != "completed"
            for dependency in child.depends_on
        ):
            continue
        if doc.meta.tier == "feature":
            return child.id
        try:
            from cascade.feature.readiness import (
                compute_feature_readiness,
                feature_boss_dispatchable,
            )

            readiness = compute_feature_readiness(
                child.id, root=evidence.tracking_repository, board=board
            )
        except Exception:
            continue
        if readiness is not None and feature_boss_dispatchable(readiness):
            return child.id
    return None


def _gated_child_dispatch(
    doc: WorkDoc, board: BoardIndex, evidence: AuditEvidence
) -> tuple[str, str] | None:
    """Explain why a backlog direct report is not currently executable."""

    for child_id in doc.meta.children:
        child = board.by_id.get(child_id)
        if child is None or child.status not in {"backlog", "ready_to_plan"}:
            continue
        incomplete = next(
            (
                dependency
                for dependency in child.depends_on
                if board.by_id.get(dependency) is None
                or board.by_id[dependency].status != "completed"
            ),
            None,
        )
        if incomplete is not None:
            return f"restore_child_dispatch:{child_id}", f"dependency:{incomplete}"
        if doc.meta.tier == "epic":
            try:
                readiness = compute_feature_readiness(
                    child_id, root=evidence.tracking_repository, board=board
                )
            except Exception as exc:
                return (
                    f"restore_child_dispatch:{child_id}",
                    f"feature_readiness:{type(exc).__name__}",
                )
            if readiness is not None and readiness.blockers:
                return (
                    f"restore_child_dispatch:{child_id}",
                    readiness.blockers[0],
                )
    return None


def _observe_parent_candidate(
    doc: WorkDoc,
    *,
    evidence: AuditEvidence,
    action: str,
    reason: str,
    now: float,
) -> ParentActionEvidence:
    from cascade.watchdog.config import read_health_audit_config

    interval = float(
        read_health_audit_config(evidence.product_repository).interval_seconds
    )
    signature_payload = {
        "status": evidence.status,
        "children": evidence.child_ids,
        "dependencies": evidence.dependency_ids,
        "execution": evidence.execution,
        "gates": evidence.gates,
        "references": evidence.unresolved_references,
        "local": evidence.local_fingerprint,
        "action": action,
        "reason": reason,
    }
    signature = hashlib.sha256(
        json.dumps(signature_payload, sort_keys=True, default=str).encode()
    ).hexdigest()
    key = (evidence.product_repository.resolve(), doc.meta.id)
    with _parent_observation_lock:
        episode = _parent_observation_episodes.get(key)
        if (
            episode is None
            or episode.generation_inputs != signature
            or episode.action != action
        ):
            episode = _ParentObservationEpisode(signature, action, now, 1)
            _parent_observation_episodes[key] = episode
        else:
            episode.count += 1
        unchanged = max(0.0, now - episode.first_seen)
        executable = episode.count >= 2 and unchanged >= interval
        count = episode.count
    return ParentActionEvidence(
        responsible_work_id=doc.meta.id,
        candidate_action=action,
        state="executable" if executable else "observing",
        reason=reason if executable else f"observing:{reason}",
        observation_count=count,
        unchanged_for_seconds=unchanged,
        required_interval_seconds=interval,
    )


def _clear_parent_episode(product: Path, work_id: str) -> None:
    with _parent_observation_lock:
        _parent_observation_episodes.pop((product.resolve(), work_id), None)


def _classification(
    doc: WorkDoc, board: BoardIndex, evidence: AuditEvidence
) -> tuple[AuditClassification, str]:
    if evidence.errors:
        return "unavailable_evidence", evidence.errors[0]
    parent_action = evidence.parent_action
    hard_gates = tuple(gate for gate in evidence.gates if gate != "review_pending")
    if hard_gates:
        return "expected_wait", hard_gates[0]
    if "review_pending" in evidence.gates and all(
        reference.startswith("worktree:")
        for reference in evidence.unresolved_references
    ):
        # Retaining the source worktree until its review lands is intentional.
        return "expected_wait", "review_pending"
    if doc.meta.tier == "task" and doc.meta.status != "completed":
        try:
            from cascade.task_rollup import _parent_lifecycle_mismatch

            if _parent_lifecycle_mismatch(
                doc.meta.id, evidence.product_repository
            ) is not None:
                return "proven_incident", "parent_lifecycle_mismatch"
        except Exception:
            # The surrounding evidence projection reports unreadable stores or
            # Git facts separately. Do not invent repair authority here.
            pass
    if doc.meta.tier == "task" and evidence.execution is not None:
        phase = evidence.execution.get("phase")
        if phase == "awaiting_merge":
            if evidence.execution.get("delivery_queued") is True:
                return "expected_wait", "delivery_queued"
            return "proven_incident", "validated_delivery_missing"
        if phase == "merge_blocked":
            return "proven_incident", "merge_blocked"
    if evidence.unresolved_references:
        return "proven_incident", "unresolved_recovery_reference"
    if "review_pending" in evidence.gates:
        return "expected_wait", "review_pending"
    if parent_action is not None and doc.meta.status in {
        "completed",
        "cancelled",
        "cancelling",
        "backlog",
        "ready_to_plan",
    }:
        if parent_action.state == "executable":
            return "proven_incident", parent_action.candidate_action
        return "expected_wait", parent_action.reason
    if doc.meta.status in {"completed", "cancelled"}:
        return "healthy", "terminal"
    if evidence.gates:
        return "expected_wait", evidence.gates[0]
    if doc.meta.status in {"backlog", "ready_to_plan", "cancelling"}:
        return "expected_wait", "lifecycle_gate"
    if doc.meta.status == "blocked":
        return "proven_incident", "blocked"
    if doc.meta.tier == "task":
        execution = evidence.execution
        if execution is None:
            return "unavailable_evidence", "execution_evidence_missing"
        health = execution.get("health")
        outcome = execution.get("outcome")
        if outcome == "failed" or health in {"failed", "stale", "merge_blocked"}:
            return "proven_incident", str(health or "execution_failed")
        if outcome is None:
            return (
                "expected_wait",
                "live_owner" if health in {"healthy", "queued"} else str(health),
            )
        return "healthy", "execution_succeeded"

    child_wait = None
    for child_id in doc.meta.children:
        child = board.by_id.get(child_id)
        if child is None:
            return "unavailable_evidence", f"child_missing:{child_id}"
        child_doc = _read_canonical_doc(child_id, board)
        child_execution = None
        if child.tier == "task":
            child_execution = execution_views(
                {child_id}, root=evidence.product_repository
            ).get(child_id)
        child_health = classify_child(doc, child_doc, child_execution)
        if child_health.classification in {"remediation_eligible", "unresolved"}:
            child_gates, child_errors = _protected_gates(
                child_doc, board, tracking=evidence.tracking_repository,
                product=evidence.product_repository,
            )
            if child_errors:
                return "unavailable_evidence", f"child:{child_id}:{child_errors[0]}"
            if child_gates:
                child_wait = child_wait or f"child:{child_id}:{child_gates[0]}"
                continue
            return "proven_incident", f"child:{child_id}:{child_health.reason}"
    if child_wait:
        return "expected_wait", child_wait
    if parent_action is not None:
        if parent_action.state == "executable":
            return "proven_incident", parent_action.candidate_action
        return "expected_wait", parent_action.reason
    return "healthy", "authoritative_state_consistent"


def _task_delivery_queue_state(
    task_id: str, product: Path
) -> tuple[bool | None, str | None]:
    queued, error = _task_delivery_queue_membership({task_id}, product)
    return (task_id in queued if error is None else None), error


def _task_delivery_queue_membership(
    work_ids: set[str], product: Path
) -> tuple[tuple[str, ...], str | None]:
    """Read the canonical scheduling index without treating corruption as empty."""

    payload, error = _read_json_source(
        lifecycle_root(product) / ".cascade" / "pending-task-merges.json",
        "task_delivery_queue",
    )
    if error is not None:
        return (), error
    if payload is None:
        return (), None
    if not isinstance(payload, list) or any(not isinstance(item, str) for item in payload):
        return (), "task_delivery_queue:unavailable"
    return tuple(sorted(set(payload).intersection(work_ids))), None


def _identity(
    doc: WorkDoc,
    head: str | None,
    branch: str | None,
    generation: AuditGeneration,
) -> AuditIdentity:
    common = {
        "document_revision": (
            DocumentRevision(doc.sha) if doc.sha is not None else None
        ),
        "git_head": GitHead(head) if head is not None else None,
        "branch": BranchName(branch) if branch is not None else None,
        "generation": generation,
    }
    if doc.meta.tier == "task":
        return TaskAuditIdentity(**common, work_id=TaskId(doc.meta.id))
    if doc.meta.tier == "feature":
        return FeatureAuditIdentity(**common, work_id=FeatureId(doc.meta.id))
    return EpicAuditIdentity(**common, work_id=EpicId(doc.meta.id))


def _generation(
    doc: WorkDoc,
    head: str | None,
    branch: str | None,
    evidence: AuditEvidence,
    *,
    board: BoardIndex,
) -> AuditGeneration:
    payload = {
        "work_id": doc.meta.id,
        "tier": doc.meta.tier,
        "document_revision": doc.sha,
        "git_head": head,
        "branch": branch,
        "status": evidence.status,
        "gates": evidence.gates,
        # Elapsed age is derived from the observation clock, not a change to
        # the authoritative lease. Keep the heartbeat timestamp in the hash.
        "execution": (
            {
                key: value
                for key, value in evidence.execution.items()
                if key != "heartbeat_age_seconds"
            }
            if evidence.execution is not None
            else None
        ),
        "unresolved_references": evidence.unresolved_references,
        "errors": evidence.errors,
        "local_fingerprint": evidence.local_fingerprint,
        "parent_action": (
            {
                "responsible_work_id": evidence.parent_action.responsible_work_id,
                "candidate_action": evidence.parent_action.candidate_action,
                "reason": evidence.parent_action.reason.removeprefix("observing:"),
            }
            if evidence.parent_action is not None
            else None
        ),
        "capability_fingerprint": capability_authority_fingerprint(),
        "direct_reports": _direct_report_inputs(doc, board, evidence),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return AuditGeneration("sha256:" + hashlib.sha256(encoded.encode()).hexdigest())


def _direct_report_inputs(
    doc: WorkDoc, board: BoardIndex, evidence: AuditEvidence
) -> tuple[Mapping[str, Any], ...]:
    """Include the direct-report facts that can change a supervisor incident."""

    if doc.meta.tier == "task":
        return ()
    task_ids = {
        child_id
        for child_id in doc.meta.children
        if (meta := board.by_id.get(child_id)) is not None and meta.tier == "task"
    }
    task_views = (
        execution_views(task_ids, root=evidence.product_repository) if task_ids else {}
    )
    children = []
    for child_id in doc.meta.children:
        meta = board.by_id.get(child_id)
        if meta is None:
            children.append({"work_id": child_id, "missing": True})
            continue
        child = _read_canonical_doc(child_id, board)
        item: dict[str, Any] = {
            "work_id": child_id,
            "status": child.meta.status,
            "document_revision": child.sha,
        }
        if child.meta.tier == "task":
            view = task_views.get(child_id)
            item["execution"] = (
                {
                    key: value
                    for key, value in view.items()
                    if key != "heartbeat_age_seconds"
                }
                if view is not None
                else None
            )
        children.append(item)
    return tuple(children)


def _branch(
    root: Path,
    *,
    timeout: float | None = None,
    cancel_event: threading.Event | None = None,
) -> str | None:
    result = _run(
        ["symbolic-ref", "--quiet", "--short", "HEAD"],
        root,
        check=False,
        timeout=timeout,
        cancel_event=cancel_event,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _remaining_audit_time(
    deadline: float | None,
    monotonic: Callable[[], float],
    cancel_event: threading.Event | None,
) -> float | None:
    if cancel_event is not None and cancel_event.is_set():
        raise InterruptedError("audit observation cancelled")
    if deadline is None:
        return None
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired("audit observation", 0)
    return remaining
