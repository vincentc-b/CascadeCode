"""Feature draft-MR lifecycle and review-comment delivery."""

from __future__ import annotations

import fcntl
import json
import hashlib
import logging
import math
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Literal, Mapping
from urllib.parse import urlsplit

from cascade.board_changes import board_changed
from cascade.board.errors import BoardError, GitError, GitSynchronizationError, NotFound, SchemaError
from cascade.board.gitutil import commit_paths, head_sha, read_blob
from cascade.board.store import (
    list_board,
    move_doc,
    read_doc,
    read_doc_in_worktree,
    save_doc,
)
from cascade.board.types import BoardIndex, WorkDoc, WorkMeta, WorkStatus
from cascade.periodic_checks import (
    CheckObservation, material_generation, review_outcome, validate_observation,
)
from cascade.tracking import (
    MergeRequest,
    ReviewNotFound,
    create_merge_request,
    detect_forge,
    find_merge_request,
    fast_forward_branch,
    forge_ready,
    merge_request_snapshot,
    push_branch,
    reconcile_review_observation,
    reply_to_merge_request,
)
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.lock import process_lock
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import (
    get_integration_worktree,
    integration_branch,
    is_trunk_pointer,
    load_registry,
    locate_trunk,
    merged_board,
)

if TYPE_CHECKING:
    from cascade.feature.publication import PublicationHistory
    from cascade.workspace.closeout import VerifiedTrunkWorkspace

_LOG = logging.getLogger(__name__)

_REVIEW_EVIDENCE_MAX_BYTES = 32 * 1024
_REVIEW_EVIDENCE_MAX_IDENTITY_BYTES = 256
_REVIEW_EVIDENCE_MAX_INTEGER_DIGITS = 64
_REVIEW_EVIDENCE_MAX_CHECK_ROWS = 20
_REVIEW_EVIDENCE_UNAVAILABLE = "review_evidence_out_of_bounds"


@dataclass(frozen=True)
class OpenReviewContext:
    feature_id: str | None
    epic_id: str | None
    feature_title: str | None
    epic_title: str | None


@dataclass(frozen=True)
class OpenReview:
    """Read-model row for one open entry in the durable review registry."""

    id: str
    url: str
    state: str
    context: OpenReviewContext
    details: dict[str, object]


# Feature ID to (registry record, forge snapshot) for one scheduled sweep.
ReviewObservations = dict[str, tuple[dict[str, object], dict[str, object]]]

EpicCloseStage = Literal["implementation_review_pending", "completed", "blocked"]
ForgeReviewState = Literal["open", "merged", "closed", "unknown"]


@dataclass(frozen=True)
class EpicCloseBlocker:
    """Operator-actionable reason an epic close cannot currently advance."""

    code: str
    message: str
    retryable: bool
    owner: str | None = None
    prerequisite: str | None = None

    def __post_init__(self) -> None:
        if not self.code.strip() or any(char.isspace() for char in self.code):
            raise ValueError(
                "epic close blocker code must be non-blank and contain no whitespace"
            )
        if not self.message.strip() or "\n" in self.message or "\r" in self.message:
            raise ValueError(
                "epic close blocker message must be a non-blank single line"
            )
        if not isinstance(self.retryable, bool):
            raise ValueError("epic close blocker retryable must be boolean")
        for label, value in (
            ("owner", self.owner),
            ("prerequisite", self.prerequisite),
        ):
            if value is not None and (
                not value.strip() or "\n" in value or "\r" in value
            ):
                raise ValueError(
                    f"epic close blocker {label} must be a non-blank single line"
                )


@dataclass(frozen=True)
class EpicReviewSnapshot:
    """Durable state for the one implementation review that closes an epic."""

    stage: EpicCloseStage
    review_url: str | None = None
    source_branch: str | None = None
    target_branch: str | None = None
    forge_state: ForgeReviewState = "unknown"
    blocker: EpicCloseBlocker | None = None
    generation: int = 0
    observation_identity: str | None = None
    accepted_merge_sha: str | None = None
    observed_target_sha: str | None = None
    post_merge_ci: dict[str, object] = field(default_factory=dict)
    board_fingerprint: str | None = None
    sync_receipt: dict[str, object] = field(default_factory=dict)
    verified_closure: bool = False
    tracking_revision: str | None = None
    # Source revision reported by the forge, when available.
    landed_source_sha: str | None = None

    def __post_init__(self) -> None:
        if self.stage not in {"implementation_review_pending", "completed", "blocked"}:
            raise ValueError(f"invalid epic close stage: {self.stage!r}")
        if self.forge_state not in {"open", "merged", "closed", "unknown"}:
            raise ValueError(f"invalid forge review state: {self.forge_state!r}")
        if self.review_url is not None:
            validate_review_url(self.review_url)
        if self.tracking_revision is not None and not re.fullmatch(r"[0-9a-f]{40,64}", self.tracking_revision):
            raise ValueError("invalid Epic review tracking revision")
        for label, branch in (
            ("source", self.source_branch),
            ("target", self.target_branch),
        ):
            if branch is not None and (
                not branch.strip() or "\n" in branch or "\r" in branch
            ):
                raise ValueError(f"{label} branch must be a non-blank single line")
        if self.stage == "implementation_review_pending":
            if not self.review_url or not self.source_branch or not self.target_branch:
                raise ValueError(
                    "pending epic review requires URL, source branch, and target branch"
                )
            if self.blocker is not None:
                raise ValueError("pending epic review cannot also have a blocker")
        if self.stage == "blocked" and self.blocker is None:
            raise ValueError("blocked epic close requires actionable blocker details")
        if self.stage != "blocked" and self.blocker is not None:
            raise ValueError("epic close blocker is only valid for the blocked stage")
        if isinstance(self.generation, bool) or self.generation < 0:
            raise ValueError("epic review generation must be nonnegative")
        if (
            self.verified_closure
            and not epic_verified_closure_evidence_complete(self)
        ):
            raise ValueError(
                "verified epic closure requires a completed, merged review observation"
            )


def epic_post_merge_ci_evidence_complete(snapshot: EpicReviewSnapshot) -> bool:
    """Return whether green CI is complete and bound to the accepted merge."""

    merge_sha = snapshot.accepted_merge_sha
    target_sha = snapshot.observed_target_sha
    post_merge = snapshot.post_merge_ci
    policy = post_merge.get("required_check_policy")
    results = post_merge.get("required_check_results")
    if (
        not isinstance(merge_sha, str)
        or re.fullmatch(r"[0-9a-f]{40}", merge_sha) is None
        or not isinstance(target_sha, str)
        or re.fullmatch(r"[0-9a-f]{40}", target_sha) is None
        or post_merge.get("state") != "green"
        or post_merge.get("merge_sha") != merge_sha
        or post_merge.get("observed_target_sha") != target_sha
        or not isinstance(policy, Mapping)
        or policy.get("available") is not True
        or policy.get("source_head") != merge_sha
        or policy.get("target_head") != target_sha
        or not isinstance(results, Mapping)
        or results.get("available") is not True
        or results.get("source_head") != merge_sha
        or results.get("target_head") != target_sha
    ):
        return False
    required = policy.get("required")
    statuses = results.get("statuses")
    checks = results.get("checks")
    if (
        not isinstance(required, list)
        or not all(isinstance(name, str) and name for name in required)
        or (not required and policy.get("confirmed_empty") is not True)
        or not isinstance(statuses, Mapping)
        or not isinstance(checks, Mapping)
    ):
        return False
    return all(
        statuses.get(name) == "success"
        and isinstance(checks.get(name), Mapping)
        and checks[name].get("status") == "success"
        and checks[name].get("source_head") == merge_sha
        and checks[name].get("generation") not in (None, "")
        and not isinstance(checks[name].get("generation"), bool)
        for name in required
    )


def epic_sync_evidence_complete(snapshot: EpicReviewSnapshot) -> bool:
    """Check the heads from the sync attempt, which may postdate the merge."""

    sync = snapshot.sync_receipt
    target_sha = sync.get("remote_sha")
    return bool(
        isinstance(target_sha, str)
        and re.fullmatch(r"[0-9a-f]{40}", target_sha) is not None
        and sync.get("ok") is True
        and sync.get("local_sha") == target_sha
        and sync.get("board_fingerprint")
    )


def epic_verified_closure_evidence_complete(snapshot: EpicReviewSnapshot) -> bool:
    """Completion belongs to the registered review. Diagnostics are optional."""
    return bool(
        snapshot.stage == "completed"
        and snapshot.forge_state == "merged"
        and snapshot.review_url
        and snapshot.source_branch
        and snapshot.target_branch
    )


def validate_review_url(url: str) -> None:
    """Reject non-web, relative, or credential-bearing review links."""

    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        raise ValueError(
            "review URL must be an absolute HTTP(S) URL without credentials"
        )


def epic_review_snapshot(epic_id: str, *, root: Path) -> EpicReviewSnapshot | None:
    """Load an epic snapshot, accepting records written before typed fields existed."""

    return epic_review_snapshot_from_record(_load(locate_trunk(root)).get(epic_id))


def epic_review_snapshots(
    epic_ids: Iterable[str], *, root: Path
) -> dict[str, EpicReviewSnapshot | None]:
    """Decode board Epic snapshots from a single persisted registry revision."""
    records = _load(locate_trunk(root))
    return {
        epic_id: epic_review_snapshot_from_record(records.get(epic_id))
        for epic_id in epic_ids
    }


def epic_review_snapshot_from_record(record: object) -> EpicReviewSnapshot | None:
    """Decode a stored Epic receipt without reading another registry revision."""
    if not isinstance(record, dict):
        return None
    kind = record.get("kind")
    if kind not in (None, "epic_close"):
        return None
    # Legacy epic records contained only MergeRequest fields. Infer the new
    # fields rather than making a rolling upgrade destructive.
    stage = str(record.get("stage") or "implementation_review_pending")
    forge_state = str(
        record.get("forge_state") or ("merged" if record.get("closed") else "open")
    )
    blocker_raw = record.get("blocker")
    blocker = None
    if isinstance(blocker_raw, dict):
        blocker = EpicCloseBlocker(
            code=str(blocker_raw.get("code") or ""),
            message=str(blocker_raw.get("message") or ""),
            retryable=blocker_raw.get("retryable"),  # type: ignore[arg-type]
            owner=str(blocker_raw.get("owner") or "") or None,
            prerequisite=str(blocker_raw.get("prerequisite") or "") or None,
        )
    snapshot = EpicReviewSnapshot(
        stage=stage,  # type: ignore[arg-type]
        review_url=str(record.get("review_url") or record.get("url") or "") or None,
        source_branch=str(record.get("source_branch") or "") or None,
        target_branch=str(record.get("target_branch") or "") or None,
        forge_state=forge_state,  # type: ignore[arg-type]
        blocker=blocker,
        generation=(
            int(record.get("current_generation") or 0)
            if not isinstance(record.get("current_generation"), bool)
            else 0
        ),
        observation_identity=(
            str(record.get("observation_identity"))
            if record.get("observation_identity")
            else None
        ),
        accepted_merge_sha=(
            str(record.get("accepted_merge_sha"))
            if record.get("accepted_merge_sha")
            else None
        ),
        observed_target_sha=(
            str(record.get("observed_target_sha"))
            if record.get("observed_target_sha")
            else None
        ),
        post_merge_ci=(
            dict(record.get("post_merge_ci"))
            if isinstance(record.get("post_merge_ci"), Mapping)
            else {}
        ),
        board_fingerprint=(
            str(record.get("board_fingerprint"))
            if record.get("board_fingerprint")
            else None
        ),
        sync_receipt=(
            dict(record.get("sync_receipt"))
            if isinstance(record.get("sync_receipt"), Mapping)
            else {}
        ),
        verified_closure=False,
        tracking_revision=record.get("tracking_revision"),
        landed_source_sha=record.get("landed_source_sha"),
    )
    if (
        record.get("verified_closure") is True
        and epic_verified_closure_evidence_complete(snapshot)
    ):
        return replace(snapshot, verified_closure=True)
    return snapshot


def epic_delivery_status(
    meta: WorkMeta, snapshot: EpicReviewSnapshot | None, *, staged: bool,
) -> WorkStatus:
    """The registered merge decides delivery. An unpublished checkout is still active."""
    if meta.status not in {"active", "completed"}:
        return meta.status
    if snapshot and snapshot.verified_closure:
        return "completed"
    if staged:
        return "active"
    # Before review generations, a merged record and an already promoted
    # document established closure. It cannot promote an active document.
    if snapshot and (snapshot.generation or snapshot.stage != "completed" or snapshot.forge_state != "merged"):
        return "active"
    return meta.status


def epic_close_document_staged(meta: WorkMeta, *, root: Path) -> bool:
    """True when a completed epic document still belongs to its review worktree."""

    return epic_close_documents_staged([meta], root=root).get(meta.id, False)


def epic_close_documents_staged(
    metas: list[WorkMeta], *, root: Path
) -> dict[str, bool]:
    """Project completed epic staging from one request-local registry snapshot."""

    candidates = [
        meta
        for meta in metas
        if meta.tier == "epic"
        and meta.status == "completed"
        and meta.path.parent.name == "3_completed"
    ]
    if not candidates:
        return {}
    entries = {}
    for entry in load_registry(locate_trunk(root)):
        if entry.kind == "epic":
            # Match get_integration_worktree's first-record semantics.
            entries.setdefault(entry.work_id, entry)
    return {
        meta.id: (entry := entries.get(meta.id)) is not None
        and meta.path.resolve().is_relative_to(entry.path.resolve())
        for meta in candidates
    }


def persist_epic_review_snapshot(
    epic_id: str,
    snapshot: EpicReviewSnapshot,
    *,
    root: Path,
    expected: EpicReviewSnapshot | None = None,
) -> bool:
    """Atomically persist an epic snapshot, optionally fencing a stale writer.

    Long-running closeout checks pass the snapshot they observed before doing
    forge, Git, board, and synchronization work.  The registry update then
    succeeds only while that exact review generation, route, and observation
    remain current.
    """

    blocker = snapshot.blocker
    record: dict[str, object] = {
        "kind": "epic_close",
        "stage": snapshot.stage,
        "review_url": snapshot.review_url,
        # Keep ``url`` for existing registry consumers and rolling upgrades.
        "url": snapshot.review_url,
        "source_branch": snapshot.source_branch,
        "target_branch": snapshot.target_branch,
        "forge_state": snapshot.forge_state,
        "current_generation": snapshot.generation,
        "observation_identity": snapshot.observation_identity,
        "accepted_merge_sha": snapshot.accepted_merge_sha,
        "observed_target_sha": snapshot.observed_target_sha,
        "post_merge_ci": snapshot.post_merge_ci,
        "board_fingerprint": snapshot.board_fingerprint,
        "sync_receipt": snapshot.sync_receipt,
        "verified_closure": snapshot.verified_closure,
        "landed_source_sha": snapshot.landed_source_sha,
        "closed": snapshot.stage == "completed",
        # Explicitly clear a prior lookup blocker when a later refresh works.
        "blocker": None,
    }
    if snapshot.tracking_revision is not None:
        record["tracking_revision"] = snapshot.tracking_revision
    if blocker is not None:
        record["blocker"] = {
            "code": blocker.code,
            "message": blocker.message,
            "retryable": blocker.retryable,
            "owner": blocker.owner,
            "prerequisite": blocker.prerequisite,
        }
    return (
        _update_record(
            locate_trunk(root),
            epic_id,
            record,
            create=expected is None,
            expected_epic_snapshot=expected,
        )
        is not None
    )


def epic_review_forge(root: Path):
    """Resolve the forge for the currently configured product remote."""
    from cascade.watchdog.config import ConfigError, read_automation_config

    try:
        remote = read_automation_config(root).remote
    except ConfigError:
        return None
    return detect_forge(root) if remote == "origin" else detect_forge(root, remote)


def refresh_epic_review_snapshot(
    epic_id: str, *, root: Path,
    observed_review: tuple[dict[str, object], dict[str, object]] | None = None,
) -> EpicReviewSnapshot | None:
    """Refresh a durable epic review from the forge without creating a review.

    The persisted URL is the review identity.  Lookup failures deliberately
    retain that identity and branch context so a later retry cannot fall back
    to publication and accidentally create a replacement review.
    """

    trunk = locate_trunk(root)
    record = _load(trunk).get(epic_id)
    current = epic_review_snapshot_from_record(record)
    if current is None or current.verified_closure:
        return current
    if observed_review and record != observed_review[0]:
        return current
    if current.review_url is None:
        if current.blocker and current.blocker.code.startswith("trunk_preflight_"):
            return current
        return _persist_epic_review_blocker(
            epic_id,
            current,
            root=trunk,
            code="review_identity_missing",
            message="Restore the stored review URL before retrying epic close.",
            retryable=False,
        )
    forge = None if observed_review else epic_review_forge(trunk)
    if not observed_review and forge is None:
        return _persist_epic_review_blocker(
            epic_id,
            current,
            root=trunk,
            code="review_lookup_failed",
            message="Retry after configuring a supported forge remote.",
            retryable=True,
        )
    try:
        if observed_review:
            live = observed_review[1]
        else:
            review = MergeRequest(
                url=current.review_url, number=None, forge=forge,
                source_branch=current.source_branch or "", target_branch=current.target_branch or "",
                draft=False,
            )
            live = merge_request_snapshot(trunk, review, state_only=True)
    except (NotFound, ReviewNotFound):
        return _persist_epic_review_blocker(
            epic_id,
            current,
            root=trunk,
            code="review_missing",
            message="Restore access to the existing forge review or verify that it still exists.",
            retryable=False,
        )
    except (GitError, OSError, ValueError):
        return _persist_epic_review_blocker(
            epic_id,
            current,
            root=trunk,
            code="review_lookup_failed",
            message="Retry after restoring forge connectivity and credentials.",
            retryable=True,
        )

    raw_state = str(live.get("state") or "").lower()
    if raw_state == "opened":
        raw_state = "open"
    route = {
        "url": current.review_url,
        "source_branch": current.source_branch,
        "target_branch": current.target_branch,
    }
    if (current.source_branch != integration_branch("epic", epic_id)
            or not current.target_branch
            or any(live.get(key) != value for key, value in route.items()
                   if raw_state == "merged" or live.get(key) is not None)):
        return _persist_epic_review_blocker(
            epic_id, current, root=trunk, code="review_route_changed",
            message="Restore the original Epic review route.", retryable=False,
        )

    forge_state: ForgeReviewState = (
        raw_state if raw_state in {"open", "merged", "closed"} else "unknown"
    )  # type: ignore[assignment]
    if forge_state == "merged":
        refreshed = replace(
            current, stage="completed", forge_state="merged", blocker=None,
            verified_closure=True, sync_receipt={}, board_fingerprint=None, **_epic_merge_observation(current, live),
        )
    elif forge_state == "open":
        refreshed = replace(current, stage="implementation_review_pending", forge_state="open", blocker=None)
    else:
        code = "review_closed" if forge_state == "closed" else "review_state_unknown"
        message = (
            "Reopen the existing forge review before retrying epic close."
            if forge_state == "closed"
            else "Retry after the forge reports a recognized review state."
        )
        refreshed = EpicReviewSnapshot(
            stage="blocked",
            review_url=current.review_url,
            source_branch=current.source_branch,
            target_branch=current.target_branch,
            forge_state=forge_state,
            blocker=EpicCloseBlocker(
                code=code,
                message=message,
                retryable=forge_state == "unknown",
            ),
            tracking_revision=current.tracking_revision, generation=current.generation,
        )
    if persist_epic_review_snapshot(epic_id, refreshed, root=trunk, expected=current):
        return refreshed
    return epic_review_snapshot(epic_id, root=trunk)


def _persist_epic_review_blocker(
    epic_id: str,
    current: EpicReviewSnapshot,
    *,
    root: Path,
    code: str,
    message: str,
    retryable: bool,
) -> EpicReviewSnapshot | None:
    blocked = EpicReviewSnapshot(
        stage="blocked",
        review_url=current.review_url,
        source_branch=current.source_branch,
        target_branch=current.target_branch,
        forge_state="unknown",
        blocker=EpicCloseBlocker(code=code, message=message, retryable=retryable),
        generation=current.generation,
        observation_identity=current.observation_identity,
        accepted_merge_sha=current.accepted_merge_sha,
        observed_target_sha=current.observed_target_sha,
        post_merge_ci=dict(current.post_merge_ci),
        board_fingerprint=current.board_fingerprint,
        sync_receipt=dict(current.sync_receipt),
        tracking_revision=current.tracking_revision,
    )
    if persist_epic_review_snapshot(epic_id, blocked, root=root, expected=current):
        return blocked
    return epic_review_snapshot(epic_id, root=root)


def _epic_merge_observation(
    current: EpicReviewSnapshot, live: Mapping[str, object]
) -> dict[str, object]:
    """Identify the merged review independently of later CI and target movement."""
    def sha(value: object) -> str | None:
        return value if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) else None

    merge_sha = sha(live.get("merge_sha"))
    source = sha(live.get("source_revision"))
    material = [current.review_url, current.source_branch, current.target_branch, source, merge_sha]
    identity = hashlib.sha256(json.dumps(material).encode()).hexdigest()
    ci = live.get("post_merge_ci")
    ci = dict(ci) if isinstance(ci, Mapping) and merge_sha and ci.get("merge_sha") == merge_sha else {}
    return {
        "generation": current.generation + (identity != current.observation_identity),
        "observation_identity": identity,
        "accepted_merge_sha": merge_sha,
        "landed_source_sha": source,
        "observed_target_sha": sha(live.get("target_revision")) or sha(ci.get("observed_target_sha")),
        "post_merge_ci": ci,
    }


def list_open_reviews(*, root: Path, limit: int | None = None) -> list[OpenReview]:
    """Return open registry rows without mutating durable review state."""

    if limit is not None and limit < 0:
        raise ValueError("open review limit cannot be negative")

    trunk = locate_trunk(root)
    state = _load(trunk)
    from cascade.workspace.integration_worktree import merged_board_readonly

    board = merged_board_readonly(trunk)
    open_ids = [
        feature_id
        for feature_id in sorted(state)
        if isinstance(state[feature_id], dict)
        and not state[feature_id].get("closed")
        and state[feature_id].get("forge_state") not in {"closed", "merged"}
        and state[feature_id].get("stage") != "completed"
        and state[feature_id].get("observed_review_state") not in {"closed", "merged"}
        and _stacked_acceptance(state[feature_id]) is None
        and _forge_acceptance(state[feature_id]) is None
        and str(state[feature_id].get("url") or "").strip()
    ]
    if limit is not None:
        open_ids = open_ids[:limit]
    projections = feature_review_views(open_ids, root=trunk, board_snapshot=board)
    rows: list[OpenReview] = []
    for feature_id in open_ids:
        record = state[feature_id]
        url = str(record.get("url") or "").strip()
        is_epic = record.get("kind") == "epic_close"
        epic_id = feature_id if is_epic else _review_target_epic(record)
        feature_meta = None if is_epic else board.by_id.get(feature_id)
        epic_meta = board.by_id.get(epic_id) if epic_id else None
        projection = projections.get(feature_id) or {}
        if is_epic:
            url = str(projection.get("url") or "")
        rows.append(
            OpenReview(
                id=feature_id,
                url=url,
                state=str(projection.get("state") or "awaiting_review"),
                context=OpenReviewContext(
                    feature_id=None if is_epic else feature_id,
                    epic_id=epic_id,
                    feature_title=feature_meta.title if feature_meta else None,
                    epic_title=epic_meta.title if epic_meta else None,
                ),
                details=projection,
            )
        )
    return rows


def _state_path(root: Path) -> Path:
    return Path(root) / ".cascade" / "reviews.json"


def review_record_for_feature(
    feature_id: str, *, root: Path
) -> dict[str, object] | None:
    trunk = locate_trunk(root)
    record = _load(trunk).get(feature_id)
    return dict(record) if isinstance(record, dict) else None


def _review_evidence_name(value: object) -> str:
    """Return one exact check identity or refuse the complete observation."""

    if not isinstance(value, str):
        raise ValueError("check name must be a string")
    if len(value.encode("utf-8")) > _REVIEW_EVIDENCE_MAX_IDENTITY_BYTES:
        raise ValueError("check name exceeds the UTF-8 byte limit")
    return value


def _review_evidence_generation(
    value: object,
) -> str | int | dict[str, str | int | None] | None:
    """Keep an authoritative scalar or compound generation within strict bounds."""

    if value is None:
        return None
    if isinstance(value, Mapping):
        if len(value) > 4:
            raise ValueError("compound check generation has too many fields")
        normalized: dict[str, str | int | None] = {}
        for key, item in value.items():
            name = _review_evidence_name(key)
            normalized[name] = _review_evidence_generation_scalar(item)
        return normalized
    return _review_evidence_generation_scalar(value)


def _review_evidence_generation_scalar(value: object) -> str | int | None:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError("check generation must be a string or integer")
    if isinstance(value, str):
        if len(value.encode("utf-8")) > _REVIEW_EVIDENCE_MAX_IDENTITY_BYTES:
            raise ValueError("string check generation exceeds the UTF-8 byte limit")
        return value
    if len(str(abs(value))) > _REVIEW_EVIDENCE_MAX_INTEGER_DIGITS:
        raise ValueError("integer check generation exceeds the decimal-digit limit")
    return value


def _review_evidence_identity(value: object, *, fallback: str) -> dict[str, object]:
    raw = value if isinstance(value, Mapping) else {"name": fallback}
    if len(raw) > 6:
        raise ValueError("check identity has too many fields")
    identity: dict[str, object] = {}
    for key, item in raw.items():
        name = _review_evidence_name(key)
        if item is None:
            identity[name] = None
        elif isinstance(item, bool) or not isinstance(item, (str, int)):
            raise ValueError("check identity value must be a string or integer")
        elif isinstance(item, str):
            identity[name] = _review_evidence_name(item)
        elif len(str(abs(item))) > _REVIEW_EVIDENCE_MAX_INTEGER_DIGITS:
            raise ValueError("check identity integer exceeds the digit limit")
        else:
            identity[name] = item
    identity.setdefault("name", fallback)
    return identity


def _review_evidence_unavailable_marker(observed_at: str) -> dict[str, object]:
    return {
        "review_health": {
            "state": "unavailable",
            "reason": _REVIEW_EVIDENCE_UNAVAILABLE,
            "checks": [],
            "checks_omitted": 0,
        },
        "required_check_policy": {
            "available": False,
            "error": _REVIEW_EVIDENCE_UNAVAILABLE,
            "source_head": None,
            "target_head": None,
            "required": [],
            "required_omitted": 0,
        },
        "required_check_results": {
            "available": False,
            "error": _REVIEW_EVIDENCE_UNAVAILABLE,
            "source_head": None,
            "generation": None,
            "statuses": {},
            "checks": {},
            "checks_omitted": 0,
        },
        "review_feedback": {
            "available": False,
            "error": _REVIEW_EVIDENCE_UNAVAILABLE,
            "approval_state": None,
            "actionable": False,
            "actionable_count": 0,
        },
        "prospective_result": {
            "state": "unavailable",
            "source_sha": None,
            "observed_target_sha": None,
        },
        "accepted_merge_identity": {
            "available": False,
            "reason": _REVIEW_EVIDENCE_UNAVAILABLE,
        },
        "post_merge_ci": {
            "state": "unknown",
            "reason": _REVIEW_EVIDENCE_UNAVAILABLE,
            "merge_sha": None,
            "observed_target_sha": None,
            "required_check_policy": {"available": False},
            "required_check_results": {"available": False},
        },
        "observed_target_sha": None,
        "review_observed_at": observed_at,
        "periodic_check": None,
        "review_poll_enabled": None,
    }


def _review_evidence_payload_within_bound(value: object) -> bool:
    """Return whether one legacy/fallback evidence payload is safely normalizable."""

    try:
        serialized = json.dumps(
            value, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        return False
    return len(serialized) <= _REVIEW_EVIDENCE_MAX_BYTES


def _observe_external_merge(
    record: Mapping[str, object], snapshot: Mapping[str, object], root: Path,
) -> dict[str, object] | None:
    """Recover native merge evidence from local objects and a fresh forge observation."""
    original, source = record.get("source_head"), snapshot.get("source_revision")
    merge = snapshot.get("merge_sha")
    accepted = snapshot.get("accepted_merge_identity")
    if snapshot.get("state") != "merged" or source == original or not isinstance(accepted, Mapping):
        return None
    target = accepted.get("observed_target_head")
    if not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha)
               for sha in (original, source, merge, target)):
        return None
    try:
        row = subprocess.check_output(
            ["git", "show", "-s", "--format=%P %T", merge], cwd=root,
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).split()
        if len(row) != 3 or row[1] != source:
            return None
        for ancestor, descendant in ((original, source), (merge, target)):
            if subprocess.run(
                ["git", "merge-base", "--is-ancestor", ancestor, descendant],
                cwd=root, capture_output=True, timeout=5,
            ).returncode:
                return None
    except (OSError, subprocess.SubprocessError):
        return None
    return {
        "review_url": record.get("url"), "review_forge": record.get("forge"),
        "source_ref": record.get("source_branch"), "target_ref": record.get("target_branch"),
        "original_source_sha": original, "observed_source_sha": source,
        "merge_sha": merge, "first_parent_sha": row[0], "tree_sha": row[2],
        "source_lineage": True, "target_reachable": True,
        "evidence_references": [record["url"]],
    }


def _external_source_observation(
    record: Mapping[str, object],
    snapshot: Mapping[str, object],
    evidence: Mapping[str, object],
    *,
    observed_at: str,
) -> dict[str, object]:
    """Normalize one explicit externally advanced review-source observation.

    The stored review pin remains immutable.  This row records why the forge's
    merged source can differ from it; later acceptance still applies its own CI,
    approval, architecture, and closeout gates.
    """

    def sha(field: str) -> str:
        value = evidence.get(field)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{40}", value) is None:
            raise ValueError(f"external source {field} must be a full Git SHA")
        return value

    references_raw = evidence.get("evidence_references", [])
    if not isinstance(references_raw, list) or len(references_raw) > _REVIEW_EVIDENCE_MAX_CHECK_ROWS:
        raise ValueError("external source evidence references are out of bounds")
    references: list[str] = []
    for value in references_raw:
        if not isinstance(value, str):
            raise ValueError("external source evidence reference must be text")
        normalized = " ".join(value.split())
        if not normalized or len(normalized.encode("utf-8")) > 512:
            raise ValueError("external source evidence reference is out of bounds")
        references.append(normalized)

    row: dict[str, object] = {
        "review_url": evidence.get("review_url"),
        "review_forge": evidence.get("review_forge"),
        "source_ref": evidence.get("source_ref"),
        "target_ref": evidence.get("target_ref"),
        "original_source_sha": sha("original_source_sha"),
        "observed_source_sha": sha("observed_source_sha"),
        "merge_sha": sha("merge_sha"),
        "first_parent_sha": sha("first_parent_sha"),
        "tree_sha": sha("tree_sha"),
        "source_lineage": evidence.get("source_lineage") is True,
        "target_reachable": evidence.get("target_reachable") is True,
        "evidence_references": references,
        "review_generation": int(record.get("current_generation") or 0),
        "observed_at": observed_at,
    }
    expected = {
        "review_url": record.get("url"),
        "review_forge": record.get("forge"),
        "source_ref": record.get("source_branch"),
        "target_ref": record.get("target_branch"),
        "original_source_sha": record.get("source_head"),
        "observed_source_sha": snapshot.get("source_revision"),
        "merge_sha": snapshot.get("merge_sha"),
    }
    if any(row.get(field) != value for field, value in expected.items()):
        raise ValueError("external source evidence does not match the original review")
    if (
        row["original_source_sha"] == row["observed_source_sha"]
        or row["source_lineage"] is not True
        or row["target_reachable"] is not True
        or snapshot.get("state") != "merged"
    ):
        raise ValueError("external source advancement is not proven")
    accepted = snapshot.get("accepted_merge_identity")
    if isinstance(accepted, Mapping) and any(
        accepted.get(field) != value
        for field, value in {
            "review_url": row["review_url"],
            "source_branch": row["source_ref"],
            "target_branch": row["target_ref"],
            "source_revision": row["observed_source_sha"],
            "merge_sha": row["merge_sha"],
        }.items()
    ):
        raise ValueError("accepted merge identity differs from external source evidence")
    digest_payload = {key: value for key, value in row.items() if key != "observed_at"}
    digest = hashlib.sha256(
        json.dumps(digest_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    supplied_digest = evidence.get("evidence_digest")
    if supplied_digest is not None and supplied_digest != digest:
        raise ValueError("external source evidence digest changed")
    row["evidence_digest"] = digest
    if not _review_evidence_payload_within_bound(row):
        raise ValueError("external source observation exceeds the byte limit")
    return row


def registered_review_checkouts(feature_id: str, target_ref: str, *, root: Path) -> tuple[Path, Path]:
    """Resolve the actual review checkout pair independently of parent authority."""
    from cascade.workspace.integration_worktree import resolve_mutation_owner
    from cascade.stacked_dispatch import read_feature_dispatch_selection

    try:
        registry = load_registry(root, strict=True)
    except (BoardError, OSError) as exc:
        raise GitError("review_checkout_registry_unavailable") from exc
    board = merged_board(root)
    feature = board.by_id.get(feature_id)
    if feature is None or feature.tier != "feature" or not feature.parent:
        raise GitError("feature_review_owner_missing")
    if target_ref == f"epic/{feature.parent}":
        target_id, tier = feature.parent, "epic"
    elif target_ref.startswith("feat/"):
        target_id, tier = target_ref.removeprefix("feat/"), "feature"
        predecessor = board.by_id.get(target_id)
        selection = read_feature_dispatch_selection(feature_id, root=root)
        if (target_id == feature_id or predecessor is None or predecessor.parent != feature.parent
            or predecessor.tier != "feature" or selection is None
            or selection.predecessor_id != target_id or selection.base_branch != target_ref):
            raise GitError("review_target_not_registered_predecessor")
    else:
        raise GitError("review_target_not_accountable")
    paths = []
    for kind, identifier in (("feature", feature_id), (tier, target_id)):
        entry = next((row for row in registry if row.kind == kind and row.work_id == identifier), None)
        branch = integration_branch(kind, identifier)
        has_ref = subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
            cwd=root, capture_output=True, timeout=5,
        ).returncode == 0
        if entry is None and (registry or tier == "feature" or has_ref):
            raise GitError("review_checkout_missing")
        try:
            owner = resolve_mutation_owner(identifier, trunk=root)
            paths.append(entry.path if entry is not None else owner)
        except BoardError as exc:
            raise GitError("review_checkout_unavailable") from exc
    return paths[0], paths[1]


def coordination_descendant(root: Path, original: object, current: object, counterpart: object) -> bool:
    """Prove ancestry and no unique material tree changes against the other side.

    Exact shared blobs include inherited role playbooks. Lifecycle moves must
    preserve the complete document apart from status and updated date.
    """
    if not _git_ancestor(root, original, current):
        return False
    if original == current:
        return True
    if not isinstance(counterpart, str) or not re.fullmatch(r"[0-9a-f]{40}", counterpart):
        return False

    def git(*args: str) -> bytes:
        return subprocess.check_output(
            ["git", "--literal-pathspecs", *args], cwd=root, stderr=subprocess.DEVNULL, timeout=5,
        )
    try:
        paths = git("diff", "--name-only", "--no-renames", "-z", original, current).split(b"\0")
        unmatched = []
        shared_deletions = set()
        for raw in filter(None, paths):
            path = raw.decode("utf-8")
            entry = git("ls-tree", current, "--", path)
            if entry == git("ls-tree", counterpart, "--", path):
                if not entry:
                    shared_deletions.add(path)
                continue
            unmatched.append(path)
        # A predecessor may never have contained this active card. Its
        # absence on both sides must not hide half of the completion move.
        for name in tuple(unmatched):
            path = Path(name)
            if path.parent.name == "3_completed":
                prior = (path.parent.parent / "2_active" / path.name).as_posix()
                if prior in shared_deletions:
                    unmatched.append(prior)
        # Only a paired lifecycle move of the identical document is permitted.
        while unmatched:
            old = unmatched.pop()
            path = Path(old)
            if path.suffix != ".md" or path.parent.parent.as_posix() not in {
                "docs/features", "docs/tasks", "docs/epics",
            }:
                return False
            peers = [p for p in unmatched if Path(p).name == path.name
                     and Path(p).parent.parent == path.parent.parent]
            if len(peers) != 1:
                return False
            new = peers[0]
            unmatched.remove(new)
            if not git("ls-tree", original, "--", old):
                old, new = new, old
            if (Path(old).parent.name != "2_active" or Path(new).parent.name != "3_completed"
                or git("ls-tree", current, "--", old) or git("ls-tree", original, "--", new)
                or not git("ls-tree", original, "--", old).startswith(b"100644 blob ")
                or not git("ls-tree", current, "--", new).startswith(b"100644 blob ")):
                return False
            before, after = (git("show", f"{rev}:{name}").decode("utf-8")
                             for rev, name in ((original, old), (current, new)))
            parts = before.split("---", 2)
            updated = after.split("---", 2)
            if len(parts) != 3 or len(updated) != 3:
                return False
            before_header = parts[1].replace("\nstatus: active\n", "\nstatus: completed\n", 1)
            if before_header == parts[1] or "\nstatus: completed\n" not in updated[1]:
                return False
            if (parts[0] != updated[0] or parts[2] != updated[2]
                or re.sub(r"(?m)^updated: .*?$", "updated:", before_header)
                != re.sub(r"(?m)^updated: .*?$", "updated:", updated[1])):
                return False
        return True
    except (OSError, subprocess.SubprocessError, UnicodeError, ValueError):
        return False


def clean_review_pins(feature_id: str, route: Mapping[str, object], *, root: Path) -> dict[str, str]:
    """Capture checked-out heads and prove any unpublished delta is coordination."""
    source, target = registered_review_checkouts(feature_id, str(route.get("target_branch")), root=root)
    pins = {}
    for role, checkout in (("source", source), ("target", target)):
        pathspec = ["--", ".", ":(exclude).cascade", ":(exclude)docs/_queue", ":(exclude)docs/_comments"] if checkout == root else []
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", *pathspec],
            cwd=checkout, capture_output=True, text=True, timeout=5,
        )
        if status.returncode or status.stdout:
            raise GitError("repair_checkout_dirty_or_unreadable")
        head = head_sha(checkout)
        if not head:
            raise GitError("review_checkout_missing")
        pins[f"local_{role}_head"] = head
    for role, other in (("source", "target"), ("target", "source")):
        observed = route.get(f"{role}_head")
        pinned = pins[f"local_{role}_head"]
        if not isinstance(observed, str) or not _git_ancestor(root, observed, pinned):
            raise GitError(f"stale_{role}_head")
        if coordination_descendant(root, observed, pinned, route.get(f"{other}_head")):
            continue
        target_ref = str(route.get("target_branch"))
        if role == "target" and target_ref.startswith("feat/"):
            # Apply the same predecessor closeout proof used at publication.
            # The dependent must still carry the exact original completion.
            meta = read_doc(feature_id, root=source).meta
            if _completion_delta(source, target_ref.removeprefix("feat/"), observed, pinned,
                                 f"epic/{meta.parent}", relocated=meta):
                continue
        raise GitError(f"material_{role}_change")
    return pins


def _open_source_observation(
    feature_id: str, record: Mapping[str, object], snapshot: Mapping[str, object], *, root: Path,
) -> dict[str, object] | None:
    """Refresh a published coordination descendant only with exact local proof."""
    if (snapshot.get("state") not in {"open", "opened"}
        or snapshot.get("observation_prerequisite")
        or record.get("closed") or record.get("forge_acceptance") or record.get("stacked_acceptance")
        or record.get("candidate_proof_required") or record.get("exact_candidate_proof")
        or record.get("publication_action_id")
        or any(snapshot.get(key) != record.get(key) for key in ("url", "source_branch", "target_branch"))
        or snapshot.get("source_revision") == record.get("source_head")):
        return None
    source, target = snapshot.get("source_revision"), snapshot.get("target_revision")
    if not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (source, target)):
        return None
    identity = snapshot.get("review_identity")
    if not isinstance(identity, Mapping) or any(identity.get(k) != record.get(k) for k in (
        "url", "forge", "source_branch", "target_branch", "number"
    )):
        return None
    try:
        source_checkout, _ = registered_review_checkouts(feature_id, str(record.get("target_branch")), root=root)
        feature = read_doc_in_worktree(feature_id, source_checkout).meta
        parent = merged_board(root).by_id.get(feature.parent)
        if feature.approved_at is None or parent is None or parent.status != "active":
            return None
        pins = clean_review_pins(feature_id, {**record, "source_head": source, "target_head": target}, root=root)
    except (BoardError, OSError, ValueError, subprocess.SubprocessError):
        return None
    if (pins["local_source_head"] != source
        or not coordination_descendant(root, record.get("source_head"), source, record.get("target_head"))
        or not coordination_descendant(root, record.get("target_head"), target, record.get("source_head"))):
        return None
    policy, results = snapshot.get("required_check_policy"), snapshot.get("required_check_results")
    if any(not isinstance(row, Mapping) or row.get("available") is not True
           or row.get("source_head") != source or row.get("target_head") != target
           for row in (policy, results)):
        return None
    try:
        base = subprocess.check_output(
            ["git", "merge-base", source, target], cwd=root, text=True,
            stderr=subprocess.DEVNULL, timeout=5,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return {"original_source_head": record.get("source_head"), "original_target_head": record.get("target_head"),
            "source_head": source, "target_head": target, "merge_base": base, **pins}


def record_feature_review_evidence(
    feature_id: str, snapshot: Mapping[str, object], *, root: Path,
    expected_review: Mapping[str, object] | None = None,
    intended_target: str | None = None,
    external_source: Mapping[str, object] | None = None,
) -> bool:
    """Persist a bounded normalized forge observation in the review registry.

    Forge access belongs to the review-health worker.  Read APIs consume this
    current observation later and therefore never need transport authority.
    """

    def text(value: object, limit: int = 160) -> str | None:
        if not isinstance(value, str):
            return None
        value = " ".join(value.split())
        return value[:limit] if value else None

    observed_at = datetime.now(timezone.utc).isoformat()
    trunk = locate_trunk(root)
    records = _load(trunk)
    expected = records.get(feature_id)
    if not isinstance(expected, dict):
        return False
    expected_generation = int(expected.get("current_generation") or 0)
    expected_evidence_revision = int(expected.get("review_evidence_revision") or 0)
    identity_fields = {key: expected.get(key) for key in (
        "url", "number", "forge", "source_branch", "target_branch", "source_head",
        "target_head", "current_generation", "closed", "forge_acceptance", "stacked_acceptance",
    )}
    if expected_review is not None and any(expected_review.get(k) != v for k, v in identity_fields.items()):
        return False
    if expected_review is not None:
        revision = int(expected_review.get("review_evidence_revision") or 0)
        if revision != expected_evidence_revision:
            # The atomic writer can coalesce an identical external merge
            # observation without replacing more recent review evidence.
            if external_source is None or revision > expected_evidence_revision:
                return False
            expected_evidence_revision = revision
    open_advance = None
    if expected_review is not None and snapshot.get("state") in {"open", "opened"}:
        open_advance = _open_source_observation(feature_id, expected, snapshot, root=trunk)
    if open_advance:
        # An exact new source run and content-equivalent target movement can
        # supersede the old pair's unproven-target marker.
        snapshot = reconcile_review_observation(
            {**snapshot, "unproven_target_source": None},
            {**expected, **open_advance, "unproven_target_source": None},
            intended_target=intended_target,
        )
        from cascade.tracking import _review_health
        snapshot["review_health"] = _review_health(snapshot)
    else:
        snapshot = reconcile_review_observation(snapshot, expected, intended_target=intended_target)
    live_target = snapshot.get("target_branch")
    live_head = snapshot.get("target_revision")
    continuing = None
    if (feature_id.startswith("feat_") and expected_review is not None
            and ((snapshot.get("review_health") or {}).get("reason") in {
                "github_base_revision_mismatch", "current_candidate_pair_unproven"
            } or (live_head != expected.get("target_head")
                  and (snapshot.get("review_health") or {}).get("state") == "failed"))):
        from cascade.feature.repair import current_feature_repair_record
        from cascade.review_health import repair_source_failure

        writer = current_feature_repair_record(feature_id, root=trunk)
        if health := repair_source_failure(snapshot, writer):
            continuing = writer
            snapshot = {**snapshot, "review_health": health, "observation_prerequisite": None}
    refresh_target = (
        expected_review is not None and snapshot.get("state") in {"open", "opened"}
        and not snapshot.get("observation_prerequisite")
        and not expected.get("closed") and not expected.get("forge_acceptance")
        and not expected.get("stacked_acceptance")
        and snapshot.get("source_branch") == expected.get("source_branch")
        and (open_advance or snapshot.get("source_revision") == expected.get("source_head"))
        and isinstance(live_target, str)
        and live_target in {expected.get("target_branch"), intended_target}
        and isinstance(live_head, str) and re.fullmatch(r"[0-9a-f]{40}", live_head)
    )
    if (refresh_target and not open_advance and feature_id.startswith("feat_")
        and get_integration_worktree(trunk, "feature", feature_id) is not None
        and (live_target != expected.get("target_branch") or live_head != expected.get("target_head"))):
        try:
            if continuing:
                # The repair owns unpublished Task documents. Only the
                # registered target needs to advance at this point.
                _, target = registered_review_checkouts(feature_id, live_target, root=trunk)
                pins = {"local_target_head": head_sha(target)}
            else:
                pins = clean_review_pins(feature_id, {
                    **expected, "target_branch": live_target, "target_head": live_head,
                    "source_head": snapshot.get("source_revision"),
                }, root=trunk)
        except (GitError, OSError, ValueError, subprocess.SubprocessError):
            refresh_target = False
        else:
            # A conflict repair validates the newly merged tree. The target
            # may contain real changes since the last poll or native retarget.
            old_target = expected.get("target_head")
            refresh_target = (
                live_target != expected.get("target_branch")
                or coordination_descendant(trunk, old_target, live_head, expected.get("source_head"))
                or ((continuing or (snapshot.get("review_health") or {}).get("reason") == "merge_conflict")
                    and pins["local_target_head"] == live_head
                    and _git_ancestor(trunk, old_target, live_head))
            )
        # A reported conflict remains visible even if local changes prevent
        # advancing the writer's target pin. Never credit CI on that basis.
        if not refresh_target and (snapshot.get("review_health") or {}).get("reason") != "merge_conflict":
            return False
    external_observation: dict[str, object] | None = None
    if external_source is None:
        external_source = _observe_external_merge(expected, snapshot, trunk)
    if external_source is not None:
        try:
            external_observation = _external_source_observation(
                expected, snapshot, external_source, observed_at=observed_at
            )
        except (TypeError, ValueError, UnicodeError):
            return False
    expected_route = {
        "url": expected.get("url"),
        "source_branch": expected.get("source_branch"),
        "target_branch": live_target if refresh_target else expected.get("target_branch"),
        "source_revision": (
            external_observation["observed_source_sha"]
            if external_observation is not None
            else open_advance["source_head"] if open_advance else expected.get("source_head")
        ),
    }
    if any(
        snapshot.get(field) is not None and snapshot.get(field) != value
        for field, value in expected_route.items()
        if isinstance(value, str) and value
    ):
        return False
    try:
        health_raw = snapshot.get("review_health")
        health_raw = health_raw if isinstance(health_raw, Mapping) else {}
        health_checks_raw = health_raw.get("checks")
        if health_checks_raw is not None and not isinstance(health_checks_raw, list):
            raise ValueError("health checks must be a list")
        health_names = (
            [_review_evidence_name(name) for name in health_checks_raw]
            if isinstance(health_checks_raw, list)
            else []
        )
        health = {
            "state": text(health_raw.get("state"), 64) or "unknown",
            "reason": text(health_raw.get("reason"), 160),
            "checks": health_names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS],
            "checks_omitted": max(
                0, len(health_names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS
            ),
        }

        policy_raw = snapshot.get("required_check_policy")
        policy_raw = policy_raw if isinstance(policy_raw, Mapping) else {}
        required_raw = policy_raw.get("required")
        if required_raw is not None and not isinstance(required_raw, list):
            raise ValueError("required checks must be a list")
        required_names = (
            [_review_evidence_name(name) for name in required_raw]
            if isinstance(required_raw, list)
            else []
        )
        visible_required = required_names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]
        if "project_policy" in policy_raw:
            # Retain mandatory blocker identities ahead of optional rows while
            # keeping the existing sorted, bounded projection.
            required_set = set(required_names)
            prioritized = sorted(required_set & set(health_names)) + sorted(required_set - set(health_names))
            visible_required = sorted(prioritized[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS])
        policy = {
            "available": policy_raw.get("available") is True,
            "error": text(policy_raw.get("error")),
            "source_head": text(policy_raw.get("source_head"), 80),
            "target_head": text(policy_raw.get("target_head"), 80),
            "required": visible_required,
            "required_omitted": max(
                0, len(required_names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS
            ),
        }

        if "project_policy" in policy_raw:
            for key in ("forge_policy", "project_policy", "project_config_identity", "reason"):
                policy[key] = text(policy_raw.get(key))
            for key in ("forge_required", "project_required"):
                raw_names = policy_raw.get(key, [])
                if not isinstance(raw_names, list):
                    raise ValueError("invalid policy provenance")
                policy[key] = [_review_evidence_name(name) for name in raw_names]
            constraints = policy_raw.get("producer_constraints", {})
            if not isinstance(constraints, Mapping) or any(type(v) is not int for v in constraints.values()):
                raise ValueError("invalid producer constraints")
            policy["producer_constraints"] = {_review_evidence_name(k): v for k, v in constraints.items()}

        results_raw = snapshot.get("required_check_results")
        results_raw = results_raw if isinstance(results_raw, Mapping) else {}
        statuses_raw = results_raw.get("statuses")
        if statuses_raw is not None and not isinstance(statuses_raw, Mapping):
            raise ValueError("check statuses must be a mapping")
        statuses_raw = statuses_raw if isinstance(statuses_raw, Mapping) else {}
        check_results_raw = results_raw.get("checks")
        if check_results_raw is not None and not isinstance(check_results_raw, Mapping):
            raise ValueError("check results must be a mapping")
        check_results_raw = (
            check_results_raw if isinstance(check_results_raw, Mapping) else {}
        )
        status_names = [_review_evidence_name(name) for name in statuses_raw]
        check_names = [_review_evidence_name(name) for name in check_results_raw]
        normalized_generations: dict[str, object] = {}
        normalized_identities: dict[str, dict[str, object]] = {}
        for name, raw_check in check_results_raw.items():
            if not isinstance(raw_check, Mapping):
                raise ValueError("check result must be a mapping")
            normalized_generations[name] = _review_evidence_generation(
                raw_check.get("generation")
            )
            normalized_identities[name] = _review_evidence_identity(
                raw_check.get("identity"), fallback=name
            )
        all_names = sorted(set(status_names) | set(check_names))
        names = all_names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]
        if "project_policy" in policy_raw:
            priority = set(health_names) & set(all_names)
            mandatory = set(required_names) & set(all_names)
            prioritized = sorted(priority) + sorted(mandatory - priority) + sorted(set(all_names) - mandatory - priority)
            names = sorted(prioritized[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS])
            if health["state"] == "failed" and not set(health_names) <= set(names):
                raise ValueError("mandatory failure identities exceed the evidence bound")
        checks: dict[str, object] = {}
        statuses: dict[str, object] = {}
        for name in names:
            check = check_results_raw.get(name)
            check = check if isinstance(check, Mapping) else {}
            status = text(
                statuses_raw.get(name)
                or check.get("status")
                or check.get("conclusion"),
                40,
            )
            statuses[name] = status or "unknown"
            checks[name] = {
                "status": status or "unknown",
                "actual_pass": check.get("actual_pass") is True,
                "generation": normalized_generations.get(name),
                "identity": normalized_identities.get(name, {"name": name}),
                "source_head": text(check.get("source_head"), 80),
                "observed_at": text(check.get("observed_at"), 64),
                **({"binding": text(check.get("binding"), 40)} if "binding" in check else {}),
                **({"details_url": text(check.get("details_url"), 512)} if check.get("details_url") else {}),
            }
        results = {
            "available": results_raw.get("available") is True,
            "error": text(results_raw.get("error") or results_raw.get("reason")),
            "source_head": text(results_raw.get("source_head"), 80),
            "target_head": text(results_raw.get("target_head"), 80),
            "generation": _review_evidence_generation(results_raw.get("generation")),
            "statuses": statuses,
            "checks": checks,
            "checks_omitted": max(0, len(all_names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS),
        }

        feedback_raw = snapshot.get("review_feedback")
        feedback_raw = feedback_raw if isinstance(feedback_raw, Mapping) else {}
        actionable_raw = feedback_raw.get("actionable_feedback")
        feedback = {
            "available": feedback_raw.get("available") is True,
            "error": text(feedback_raw.get("error")),
            "approval_state": text(feedback_raw.get("approval_state"), 40),
            "approval_source_head": text(
                feedback_raw.get("approval_source_head"), 80
            ),
            "actionable": feedback_raw.get("actionable") is True,
            "actionable_count": len(actionable_raw[:100])
            if isinstance(actionable_raw, list)
            else 0,
        }
        post_raw = snapshot.get("post_merge_ci")
        post_raw = post_raw if isinstance(post_raw, Mapping) else {}
        post_policy_raw = post_raw.get("required_check_policy")
        post_policy_raw = (
            post_policy_raw if isinstance(post_policy_raw, Mapping) else {}
        )
        post_required_raw = post_policy_raw.get("required")
        if post_required_raw is not None and not isinstance(post_required_raw, list):
            raise ValueError("post-merge required checks must be a list")
        post_required = (
            [_review_evidence_name(name) for name in post_required_raw]
            if isinstance(post_required_raw, list)
            else []
        )
        post_policy = {
            "available": post_policy_raw.get("available") is True,
            "reason": text(
                post_policy_raw.get("reason") or post_policy_raw.get("error")
            ),
            "source_head": text(post_policy_raw.get("source_head"), 80),
            "target_head": text(post_policy_raw.get("target_head"), 80),
            "required": post_required[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS],
            "required_omitted": max(
                0, len(post_required) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS
            ),
        }
        post_results_raw = post_raw.get("required_check_results")
        post_results_raw = (
            post_results_raw if isinstance(post_results_raw, Mapping) else {}
        )
        post_statuses_raw = post_results_raw.get("statuses")
        post_statuses_raw = (
            post_statuses_raw if isinstance(post_statuses_raw, Mapping) else {}
        )
        post_checks_raw = post_results_raw.get("checks")
        if post_checks_raw is not None and not isinstance(post_checks_raw, Mapping):
            raise ValueError("post-merge check results must be a mapping")
        post_checks_raw = (
            post_checks_raw if isinstance(post_checks_raw, Mapping) else {}
        )
        post_names = sorted(
            {
                *(_review_evidence_name(name) for name in post_statuses_raw),
                *(_review_evidence_name(name) for name in post_checks_raw),
            }
        )
        post_statuses: dict[str, object] = {}
        post_checks: dict[str, object] = {}
        for name in post_names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]:
            raw_check = post_checks_raw.get(name)
            raw_check = raw_check if isinstance(raw_check, Mapping) else {}
            status = text(
                post_statuses_raw.get(name)
                or raw_check.get("status")
                or raw_check.get("conclusion"),
                40,
            )
            post_statuses[name] = status or "unknown"
            post_checks[name] = {
                "status": status or "unknown",
                "generation": _review_evidence_generation(raw_check.get("generation")),
                "identity": _review_evidence_identity(
                    raw_check.get("identity"), fallback=name
                ),
                "source_head": text(raw_check.get("source_head"), 80),
                "observed_at": text(raw_check.get("observed_at"), 64),
            }
        post_results = {
            "available": post_results_raw.get("available") is True,
            "reason": text(
                post_results_raw.get("reason") or post_results_raw.get("error")
            ),
            "source_head": text(post_results_raw.get("source_head"), 80),
            "target_head": text(post_results_raw.get("target_head"), 80),
            "statuses": post_statuses,
            "checks": post_checks,
            "checks_omitted": max(0, len(post_names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS),
        }
        merge_identity_raw = snapshot.get("accepted_merge_identity")
        merge_identity_raw = (
            merge_identity_raw if isinstance(merge_identity_raw, Mapping) else {}
        )
        accepted_identity = {
            "available": merge_identity_raw.get("available") is True,
            "reason": text(merge_identity_raw.get("reason")),
            "review_url": text(merge_identity_raw.get("review_url"), 512),
            "source_branch": text(merge_identity_raw.get("source_branch"), 256),
            "target_branch": text(merge_identity_raw.get("target_branch"), 256),
            "source_revision": text(merge_identity_raw.get("source_revision"), 80),
            "merge_sha": text(merge_identity_raw.get("merge_sha"), 80),
            "observed_target_head": text(
                merge_identity_raw.get("observed_target_head"), 80
            ),
        }
        post_merge_ci = {
            "state": text(post_raw.get("state"), 20) or "unknown",
            "reason": text(post_raw.get("reason")),
            "merge_sha": text(post_raw.get("merge_sha"), 80),
            "observed_target_sha": text(post_raw.get("observed_target_sha"), 80),
            "required_check_policy": post_policy,
            "required_check_results": post_results,
        }
        observation = {
            "review_health": health,
            "required_check_policy": policy,
            "required_check_results": results,
            "prospective_result": {
                "state": health["state"],
                "source_sha": text(snapshot.get("source_revision"), 80),
                "observed_target_sha": text(snapshot.get("target_revision"), 80),
            },
            "accepted_merge_identity": accepted_identity,
            "post_merge_ci": post_merge_ci,
            "observed_target_sha": text(snapshot.get("target_revision"), 80),
            "review_feedback": feedback,
            "review_observed_at": observed_at,
            "review_evidence_revision": expected_evidence_revision + 1,
        }
        if "project_policy" in policy_raw:
            from cascade.watchdog.config import ConfigError, read_automation_config
            try:
                config = read_automation_config(trunk)
                cadence = review_poll_interval(
                    trunk, config.poll_seconds, records=records,
                    state=review_poll_state({**expected, **observation}),
                )
            except (ConfigError, OSError):
                raise ValueError("review observation cadence unavailable")
            if not math.isfinite(cadence) or cadence < 1:
                raise ValueError("invalid review observation cadence")
            now = datetime.fromisoformat(observed_at)
            reason = str(health["reason"] or health["state"])
            common: CheckObservation = {
                "check_id": "open_review.delivery",
                "work_id": feature_id,
                "scope": str(expected.get("url") or "")[:512],
                "owner_tier": "epic" if feature_id.startswith("epic_") else "feature",
                "owner_id": feature_id,
                "observed_at": observed_at,
                "fresh_until": (now + timedelta(seconds=2 * cadence)).isoformat(),
                "next_check_at": (now + timedelta(seconds=cadence)).isoformat(),
                "outcome": review_outcome(str(health["state"]), reason),
                "reason": reason,
                "evidence_ref": f"reviews.json:{feature_id}:{expected_generation}:{expected_evidence_revision + 1}",
                "material_generation": material_generation({
                    "review_generation": expected_generation,
                    "identity": snapshot.get("review_identity"),
                    "policy": {k: v for k, v in policy_raw.items() if k not in {"reason", "error"}},
                    "results": {
                        "source_head": results_raw.get("source_head"),
                        "target_head": results_raw.get("target_head"),
                        "checks": {name: check_results_raw.get(name)
                                   for name in (health_names if health["state"] == "failed" else required_names)},
                    },
                    "health": dict(health_raw),
                }),
                "success_predicate": "open_review.current_mandatory_checks_green",
            }
            observation["periodic_check"] = validate_observation(common)
            observation["review_poll_enabled"] = config.enabled
            observation["unproven_target_source"] = snapshot.get("unproven_target_source")
        elif expected.get("periodic_check") is not None:
            observation["periodic_check"] = None
            observation["review_poll_enabled"] = None
            observation["unproven_target_source"] = None
        if external_observation is not None:
            observation["external_source_observations"] = [external_observation]
        serialized = json.dumps(
            observation, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
        if len(serialized) > _REVIEW_EVIDENCE_MAX_BYTES:
            raise ValueError("normalized review observation exceeds the byte limit")
    except (TypeError, ValueError, UnicodeError, OverflowError):
        _update_record(
            trunk,
            feature_id,
            {
                **_review_evidence_unavailable_marker(observed_at),
                "review_evidence_revision": expected_evidence_revision + 1,
            },
            expected_generation=expected_generation,
            expected_url=expected.get("url"),
            expected_evidence_revision=expected_evidence_revision,
        )
        return False
    if refresh_target:
        observation.update(target_branch=live_target, target_head=live_head)
    if open_advance:
        observation.update(
            source_head=open_advance["source_head"],
            original_open_source_head=expected.get("original_open_source_head", expected.get("source_head")),
            original_open_target_head=expected.get("original_open_target_head", expected.get("target_head")),
            open_source_observation=open_advance,
        )
    # Epic review records initially have only the original route. Pin the
    # first complete observation without replacing an existing source pin.
    live_identity = snapshot.get("review_identity")
    if (
        expected.get("kind") == "epic_close"
        and snapshot.get("state") in {"open", "opened"}
        and not snapshot.get("observation_prerequisite")
        and snapshot.get("url") == expected.get("url")
        and snapshot.get("source_branch") == expected.get("source_branch")
        and live_target == expected.get("target_branch")
        and isinstance(live_identity, Mapping)
        and live_identity.get("forge") in {"github", "gitlab"}
        and (not expected.get("forge") or expected.get("forge") == live_identity.get("forge"))
        and all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha)
                for sha in (snapshot.get("source_revision"), live_head))
        and not expected.get("source_head")
    ):
        observation.update(source_head=snapshot["source_revision"], target_head=live_head,
                           forge=live_identity["forge"], number=live_identity.get("number"))
    if open_advance:
        from cascade.task.action_recovery import _actions, _read_payload, ActionRecoveryUnavailable
        from cascade.task.lifecycle_lock import task_lifecycle_lock

        with task_lifecycle_lock(root=trunk):
            try:
                actions = _actions(_read_payload(trunk))
                events, _ = read_events(feature_id, 0, root=trunk)
            except (ActionRecoveryUnavailable, OSError, ValueError):
                return False
            queued = {event.payload.get("action_id") for event in events
                      if event.type == "FeatureRepairAuthorized"}
            if any(
                action.get("feature_id") == feature_id
                and action.get("phase") not in {"verified", "superseded_unexecuted", "refused"}
                and (action.get("action_id") in queued or any(action.get(field) for field in (
                    "authority_event_id", "incident_budget_id", "claim_id", "claim_owner",
                    "introduction_commit", "reserved_task_id", "reserved_verifier_task_id",
                )))
                for action in actions.values()
            ):
                return False
            if _open_source_observation(feature_id, expected, snapshot, root=trunk) != open_advance:
                return False
            return _update_record(
                trunk, feature_id, observation, expected_generation=expected_generation,
                expected_url=expected.get("url"), expected_evidence_revision=expected_evidence_revision,
                expected_identity=identity_fields,
            ) is not None
    persisted = _update_record(
        trunk, feature_id, observation,
        expected_generation=expected_generation,
        expected_url=expected.get("url"),
        expected_evidence_revision=expected_evidence_revision,
        expected_identity=identity_fields,
    ) is not None
    if persisted and accepted_identity["available"]:
        _observe_merge_attempt(trunk, feature_id, expected, accepted_identity)
    return persisted


def _load(root: Path) -> dict[str, dict[str, object]]:
    path = _state_path(root)
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


_GENERATION_CONTAINER_FIELDS = frozenset(
    {"schema_version", "generations", "current_generation"}
)


def _generation_projection(record: dict[str, object]) -> dict[str, object]:
    return {
        key: value
        for key, value in record.items()
        if key not in _GENERATION_CONTAINER_FIELDS
    }


def _versioned_review_record(
    record: dict[str, object],
    *,
    generation: int,
    action_id: str | None = None,
) -> dict[str, object]:
    """Add immutable-generation storage while retaining compatibility fields."""

    updated = dict(record)
    generations_raw = updated.get("generations")
    generations = dict(generations_raw) if isinstance(generations_raw, dict) else {}
    current_raw = updated.get("current_generation")
    seeded_legacy = False
    if not generations and current_raw is None and record:
        legacy = _generation_projection(record)
        legacy.setdefault("generation", 0)
        legacy.setdefault("action_id", None)
        legacy.setdefault(
            "reconciliation_status",
            "accepted"
            if legacy.get("closed") is True
            and all(
                legacy.get(field)
                for field in (
                    "accepted_merge_sha",
                    "accepted_source_head",
                    "accepted_target_head",
                )
            )
            else "legacy_unverified"
            if legacy.get("closed") is True
            else "pending",
        )
        generations["0"] = legacy
        seeded_legacy = True
    projection = (
        dict(generations["0"])
        if seeded_legacy and generation == 0
        else _generation_projection(record)
    )
    projection["generation"] = generation
    projection["action_id"] = action_id
    projection.setdefault("publication_action_id", action_id)
    projection.setdefault("reconciliation_status", "pending")
    generations[str(generation)] = projection
    updated.update(projection)
    updated["schema_version"] = 2
    updated["generations"] = generations
    updated["current_generation"] = generation
    return updated


def feature_review_generation(
    feature_id: str, generation: int, *, root: Path
) -> dict[str, object] | None:
    """Read one immutable review generation without accepting its projection."""

    record = review_record_for_feature(feature_id, root=root)
    if record is None:
        return None
    generations = record.get("generations")
    if isinstance(generations, dict):
        row = generations.get(str(generation))
        return dict(row) if isinstance(row, dict) else None
    if generation == 0:
        return _generation_projection(record)
    return None


def review_callback_is_current(
    feature_id: str,
    record: dict[str, object],
    *,
    root: Path,
    snapshot: dict[str, object] | None = None,
) -> bool:
    """Fence forge observations to the generation and URL they observed."""

    current = review_record_for_feature(feature_id, root=root)
    if current is None:
        return False
    from cascade.feature.repair import current_feature_repair_record

    repair = current_feature_repair_record(feature_id, root=root)
    if repair and repair.get("repair_route") == "open_review" and (
        current.get("current_generation") != repair.get("generation")
        or current.get("publication_action_id") != repair.get("action_id")
    ):
        return False
    matches = (
        int(current.get("current_generation") or 0)
        == int(record.get("current_generation") or 0)
        and current.get("url") == record.get("url")
        and current.get("source_branch") == record.get("source_branch")
        and current.get("target_branch") == record.get("target_branch")
    )
    if (
        not matches
        or snapshot is None
        or int(current.get("current_generation") or 0) == 0
    ):
        return matches
    return bool(
        snapshot.get("merge_sha")
        and snapshot.get("source_revision") == current.get("source_head")
    )


def _actual_accepted_merge_identity(
    record: Mapping[str, object], snapshot: Mapping[str, object], *, root: Path
) -> dict[str, object] | None:
    """Return complete forge acceptance identity; never infer it from Git ancestry."""

    if snapshot.get("state") != "merged":
        return None
    observed = snapshot.get("accepted_merge_identity")
    if isinstance(observed, Mapping):
        if observed.get("available") is not True:
            return None
        identity = dict(observed)
    else:
        identity = {
            "available": True,
            "review_url": snapshot.get("url"),
            "source_branch": snapshot.get("source_branch"),
            "target_branch": snapshot.get("target_branch"),
            "source_revision": snapshot.get("source_revision"),
            "merge_sha": snapshot.get("merge_sha"),
            "observed_target_head": snapshot.get("target_revision"),
        }
    accepted_source = record.get("source_head")
    observations = record.get("external_source_observations")
    external: Mapping[str, object] | None = None
    if isinstance(observations, list):
        external = next(
            (
                row
                for row in reversed(observations)
                if isinstance(row, Mapping)
                and row.get("observed_source_sha") == identity.get("source_revision")
                and row.get("merge_sha") == identity.get("merge_sha")
            ),
            None,
        )
    if external is not None:
        accepted_source = external.get("observed_source_sha")
        if not _external_merge_history_is_current(external, identity, root=root):
            return None
    expected = {
        "review_url": record.get("url"),
        "source_branch": record.get("source_branch"),
        "target_branch": record.get("target_branch"),
        "source_revision": accepted_source,
    }
    if any(identity.get(key) != value for key, value in expected.items()):
        return None
    if any(
        not isinstance(identity.get(field), str) or not identity.get(field)
        for field in ("review_url", "source_branch", "target_branch", "source_revision")
    ):
        return None
    if any(
        not isinstance(identity.get(field), str)
        or not re.fullmatch(r"[0-9a-f]{40}", str(identity[field]))
        for field in ("source_revision", "merge_sha", "observed_target_head")
    ):
        return None
    identity["review_generation"] = int(record.get("current_generation") or 0)
    if external is not None:
        identity["external_source_evidence_digest"] = external.get("evidence_digest")
        identity["first_parent_sha"] = external.get("first_parent_sha")
        identity["tree_sha"] = external.get("tree_sha")
    return identity


def _external_merge_history_is_current(
    observation: Mapping[str, object],
    identity: Mapping[str, object],
    *,
    root: Path,
) -> bool:
    """Re-read the exact external merge object instead of trusting saved booleans."""

    merge_sha = observation.get("merge_sha")
    first_parent = observation.get("first_parent_sha")
    tree_sha = observation.get("tree_sha")
    target_head = identity.get("observed_target_head")
    if any(
        not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{40}", value) is None
        for value in (merge_sha, first_parent, tree_sha, target_head)
    ):
        return False
    verified = _observe_external_merge(
        {"source_head": observation.get("original_source_sha"), "url": identity.get("review_url")},
        {"state": "merged", "source_revision": identity.get("source_revision"),
         "merge_sha": merge_sha, "accepted_merge_identity": identity}, root,
    )
    return bool(verified and verified["first_parent_sha"] == first_parent
                and verified["tree_sha"] == tree_sha)



def _lifecycle_only_source_advance(
    feature_id: str,
    record: Mapping[str, object],
    accepted: Mapping[str, object],
    *,
    root: Path,
) -> bool:
    """Prove an ordinary published source changed only by its completion move.

    This is not a new code or plan approval. Keep the original immutable
    review pin and native merge proof, and require the ordinary closeout gate.
    Scoped repair/candidate proofs must still match their exact published SHA.
    """
    if (
        not accepted.get("external_source_evidence_digest")
        or int(record.get("current_generation") or 0) != 0
        or record.get("candidate_proof_required")
        or record.get("exact_candidate_proof")
        or record.get("publication_action_id")
        or record.get("source_branch") != f"feat/{feature_id}"
        or accepted.get("review_url") != record.get("url")
        or accepted.get("target_branch") != record.get("target_branch")
    ):
        return False
    original = record.get("source_head")
    source = accepted.get("source_revision")
    if not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha)
               for sha in (original, source)) or original == source:
        return False
    return _completion_delta(root, feature_id, original, source, record.get("target_branch"))


def _completion_delta(
    root: Path, feature_id: str, original: str, source: str, epic_branch: object,
    *, relocated: WorkMeta | None = None,
) -> bool:
    """Check the entire delta. Only a dependent may also have left this checkout."""
    from cascade.board.parse import parse_text

    if not _git_ancestor(root, original, source):
        return False
    try:
        def blob(rev: object, path: Path) -> str:
            ref = f"{rev}:{path.as_posix()}"
            size = int(subprocess.check_output(
                ["git", "cat-file", "-s", ref], cwd=root, timeout=5,
            ))
            if size > 1024 * 1024:
                raise ValueError("oversized lifecycle document")
            return subprocess.check_output(
                ["git", "show", ref], cwd=root, timeout=5,
            ).decode("utf-8")

        raw = subprocess.check_output(
            ["git", "diff", "--raw", "--no-renames", "-z", original, source],
            cwd=root, stderr=subprocess.DEVNULL, timeout=5,
        ).split(b"\0")
        if len(raw) not in (5, 7) or raw[-1]:
            return False
        changes = {}
        for header, path in zip(raw[::2], raw[1::2]):
            fields = header.split()
            if len(fields) != 5 or fields[-1] not in (b"A", b"D"):
                return False
            if fields[-1] == b"D" and fields[:2] != [b":100644", b"000000"]:
                return False
            if fields[-1] == b"A" and fields[:2] != [b":000000", b"100644"]:
                return False
            card = Path(path.decode("utf-8"))
            if (relocated and fields[-1] == b"D"
                    and card == Path("docs/features/1_backlog") / relocated.path.name):
                prior = parse_text(blob(original, card), card).meta
                if (prior.id != relocated.id or prior.parent != relocated.parent
                        or prior.tier != "feature" or prior.status not in {"backlog", "ready_to_plan"}):
                    return False
                continue
            if fields[-1] in changes:
                return False
            changes[fields[-1]] = card
        if set(changes) != {b"A", b"D"}:
            return False
        old, new = changes[b"D"], changes[b"A"]
        if (
            old.parent != Path("docs/features/2_active")
            or new.parent != Path("docs/features/3_completed")
            or old.name != new.name
            or not old.name.startswith(feature_id + "_")
            or old.suffix != ".md"
        ):
            return False

        before, after = blob(original, old), blob(source, new)
        old_doc, new_doc = parse_text(before, old), parse_text(after, new)
        if (
            old_doc.meta.id != feature_id or new_doc.meta.id != feature_id
            or old_doc.meta.tier != "feature" or new_doc.meta.tier != "feature"
            or old_doc.meta.status != "active" or new_doc.meta.status != "completed"
            or not old_doc.meta.parent
            or epic_branch != f"epic/{old_doc.meta.parent}"
        ):
            return False
        # Only the exact status line in frontmatter may change. Compare the
        # entire blob, not a scope digest that omits delegated or unknown fields.
        parts = before.split("---", 2)
        if len(parts) != 3 or parts[0] or parts[1].count("\nstatus: active\n") != 1:
            return False
        parts[1] = parts[1].replace("\nstatus: active\n", "\nstatus: completed\n", 1)
        completed = "---".join(parts)
        if completed == after:
            return True
        # The predecessor may finish its notes after the dependent forks.
        # Only tolerate those local edits when the dependent still carries
        # the exact completion move and cannot publish the subsequent text.
        if relocated is None:
            return False
        common = subprocess.check_output(
            ["git", "merge-base", "--all", source, "HEAD"], cwd=root, timeout=5, text=True,
        ).split()
        if (len(common) != 1 or blob(common[0], new) != completed
                or blob("HEAD", new) != completed):
            return False

        def signed_text(text: str) -> list[str]:
            return [
                section for section in re.split(r"(?m)(?=^## )", text)
                if not section.startswith(("## Risks & upward questions\n", "## Closeout\n"))
            ]

        return signed_text(completed) == signed_text(after)
    except (BoardError, OSError, subprocess.SubprocessError, UnicodeError, ValueError):
        return False


def _registered_stack_advance(
    feature_id: str, record: Mapping[str, object], accepted: Mapping[str, object], root: Path,
) -> bool:
    """Recognize a native sibling merge that adds exactly its published tree."""
    if (record.get("current_generation") or record.get("candidate_proof_required")
            or record.get("publication_action_id") or record.get("exact_candidate_proof")
            or record.get("source_branch") != integration_branch("feature", feature_id)):
        return False
    source = accepted.get("source_revision")
    if not isinstance(source, str) or not re.fullmatch(r"[0-9a-f]{40}", source):
        return False
    for child_id, child in _load(root).items():
        if not isinstance(child, dict):
            continue
        receipt = _stacked_acceptance(child)
        if (not receipt or receipt.get("merge_sha") != source
                or receipt.get("target_branch") != record["source_branch"]
                or child.get("source_branch") != f"feat/{child_id}"
                or child.get("target_head") != record.get("source_head")
                or child.get("forge") != record.get("forge")
                or child.get("source_head") != receipt.get("source_revision")
                or child.get("current_generation") or child.get("candidate_proof_required")
                or child.get("publication_action_id") or child.get("exact_candidate_proof")):
            continue
        board = merged_board(root)
        owner, sibling = board.by_id.get(feature_id), board.by_id.get(child_id)
        if (not owner or not sibling or not owner.parent or owner.parent != sibling.parent
                or record.get("target_branch") != integration_branch("epic", owner.parent)):
            return False
        try:
            # The original parent must be the first parent, and the second
            # parent's published tree must survive without any extra edits.
            parents = subprocess.check_output(
                ["git", "--no-replace-objects", "show", "-s", "--format=%P", source],
                cwd=root, text=True, timeout=5,
            ).split()
            return (parents == [record["source_head"], child["source_head"]]
                    and subprocess.run(
                        ["git", "--no-replace-objects", "diff", "--quiet", source + "^2", source, "--"],
                        cwd=root, timeout=5,
                    ).returncode == 0)
        except (OSError, subprocess.SubprocessError):
            return False
    return False


def _external_review_approval_is_exact(
    record: Mapping[str, object],
    snapshot: Mapping[str, object],
    accepted: Mapping[str, object],
    feature_id: str, root: Path,
) -> bool:
    """Require an authentic approval binding for an externally advanced source."""

    if accepted.get("external_source_evidence_digest") is None:
        return True
    if _lifecycle_only_source_advance(feature_id, record, accepted, root=root):
        return True
    feedback = snapshot.get("review_feedback")
    if not isinstance(feedback, Mapping):
        return False
    if record.get("url") != accepted.get("review_url"):
        return False
    if feedback.get("operator_delivery_approval_allowed") is True:
        if _registered_stack_advance(feature_id, record, accepted, root):
            return True
        from cascade.feature.readiness_evidence import delivered_revision_approved
        try:
            return delivered_revision_approved(
                feature_id, merge_sha=str(accepted.get("merge_sha") or ""),
                source_sha=str(accepted.get("source_revision") or ""),
                review_url=str(accepted.get("review_url") or ""), root=root,
            )
        except (BoardError, OSError, ValueError):
            return False
    approved_source = feedback.get("approval_source_head")
    return bool(
        feedback.get("available") is True
        and feedback.get("approval_state") == "approved"
        and isinstance(approved_source, str)
        and approved_source == accepted.get("source_revision")
        and record.get("url") == accepted.get("review_url")
    )


def _scoped_repair_authority(repair: Mapping[str, object]) -> dict[str, object]:
    """Material scope and approval pinned by a scoped validation operation."""
    return {
        field: repair.get(field) for field in (
            "generation", "request_digest", "approval_reference", "scope_reference",
            "approved_at", "introduction_commit", "introduction_blob", "classification",
            "delivery_receipt", "verifier_delivery_receipt", "owner_delivery_receipt",
        )
    }


def _publication_checkpoint_matches(
    anchor: str, checkpoint_id: str, refs: dict, shas: dict, *, root: Path,
) -> bool:
    from cascade.task.action_recovery import load_action

    action = load_action(anchor, root=root) or {}
    return any(
        row.get("checkpoint_id") == checkpoint_id
        and row.get("refs") == refs and row.get("shas") == shas
        for row in action.get("checkpoints", [])
    )


def _task_publication_recorded(proof: Mapping, repair: Mapping, *, root: Path) -> bool:
    """A push checkpoint binds a Task delivery to one pair of review heads."""
    from cascade.review_validation import exact_material_fingerprint

    identity = proof["identity"]
    fingerprint = exact_material_fingerprint(identity)
    candidate = identity["candidate"]
    if (not repair.get("delivery_receipt") or not (repair.get("request_evidence") or {}).get("check_request")
            or proof["incident_id"] != repair.get("incident_budget_id")
            or proof["fingerprint"] != fingerprint
            or proof.get("operation_id") != f"accepted-task:{fingerprint}"
            or identity["review"].get("action_id") != repair.get("action_id")
            or identity["review"].get("repair_authority") != _scoped_repair_authority(repair)
            or candidate.get("target_sha") != repair.get("target_head")
            or not candidate.get("source_sha")):
        return False
    return _publication_checkpoint_matches(
        proof["incident_id"], f"source-publication:{proof['operation_id']}",
        {"source": repair["source_ref"], "target": repair["target_ref"]},
        {"source": repair["source_head"], "target": repair["target_head"], "candidate": candidate["source_sha"]},
        root=root,
    )


def matching_exact_result_receipt(
    record: Mapping[str, object], snapshot: Mapping[str, object], *, root: Path
) -> dict[str, object] | None:
    """Match the candidate proof using the same receipt reader as publication."""

    proof = record.get("exact_candidate_proof")
    if not isinstance(proof, Mapping):
        return None if record.get("candidate_proof_required") is True else {}
    incident_id = proof.get("incident_id")
    identity = proof.get("identity")
    fingerprint = proof.get("fingerprint")
    if not isinstance(incident_id, str) or not isinstance(identity, dict):
        return None
    from cascade.review_validation import (
        ExactValidationMaterial,
        exact_material_fingerprint,
        match_review_validation_receipt,
    )

    if (
        not isinstance(fingerprint, str)
        or exact_material_fingerprint(identity) != fingerprint
    ):
        return None
    review_identity = identity.get("review")
    candidate = identity.get("candidate")
    if not isinstance(review_identity, Mapping) or not isinstance(candidate, Mapping):
        return None
    expected_route = {
        "review_url": record.get("url"),
        "source_ref": record.get("source_branch"),
        "target_ref": record.get("target_branch"),
    }
    if any(review_identity.get(key) != value for key, value in expected_route.items()):
        return None
    if any(
        snapshot.get(observed) != record.get(stored)
        for observed, stored in (
            ("url", "url"),
            ("source_branch", "source_branch"),
            ("target_branch", "target_branch"),
        )
    ):
        return None
    if candidate.get("source_sha") != snapshot.get("source_revision") or candidate.get(
        "target_sha"
    ) != record.get("target_head"):
        return None
    repair_authority = review_identity.get("repair_authority")
    if repair_authority is not None:
        from cascade.feature.repair import feature_repair_actions
        from cascade.review_validation import (
            approved_review_validation_profile, review_validation_environment, _optional_file_revision,
        )

        feature_id = str(record.get("source_branch") or "").removeprefix("feat/")
        repair = next((action for action in feature_repair_actions(feature_id, root=root)
                       if action.get("action_id") == review_identity.get("action_id")
                       and action.get("generation") == record.get("current_generation")), None)
        if repair is None or _scoped_repair_authority(repair) != repair_authority:
            return None
        request = repair.get("request_evidence") or {}
        scope = request.get("repair_scope") if isinstance(request, Mapping) else None
        verifier_id = repair.get("reserved_verifier_task_id")
        if verifier_id or (isinstance(scope, Mapping) and scope.get("independent_task_acceptance") is True):
            verifier = repair.get("verifier_delivery_receipt")
            if (not isinstance(verifier_id, str) or not verifier_id
                    or verifier_id == repair.get("reserved_task_id")
                    or not isinstance(verifier, Mapping)
                    or not isinstance(verifier.get("final_validation"), Mapping)
                    or verifier["final_validation"].get("task_id") != verifier_id
                    or verifier["final_validation"] != repair.get("verifier_final_validation")):
                return None
        if review_identity.get("owner_policy_revision") != _optional_file_revision(root / "cascade.toml"):
            return None
        try:
            approved_at = read_doc(feature_id, root=root).meta.approved_at
        except (BoardError, OSError, ValueError):
            return None
        if repair.get("approved_at") and (
            approved_at is None or approved_at.isoformat() != repair["approved_at"]
        ):
            return None
        if proof.get("kind") == "accepted_task":
            return dict(proof) if _task_publication_recorded(proof, repair, root=root) else None
        try:
            profile = approved_review_validation_profile(root)
        except (BoardError, OSError, ValueError):
            return None
        if identity.get("profile") != {
            "id": profile.profile_id, "argv": list(profile.command),
            "coverage_class": profile.coverage_class, "policy_owner": profile.policy_owner,
            "approval_revision": profile.approval_version, "timeout_seconds": profile.timeout_seconds,
            "attempt_budget": profile.attempt_budget,
        }:
            return None
        runtime = identity.get("runtime")
        if not isinstance(runtime, Mapping) or any(
            runtime.get(key) != value for key, value in review_validation_environment().items()
        ):
            return None
    state, receipt = match_review_validation_receipt(
        incident_id,
        ExactValidationMaterial(identity, fingerprint),
        root=root,
    )
    if state != "matching_green" or not isinstance(receipt, dict):
        return None
    operation_id = proof.get("operation_id")
    if operation_id is not None and receipt.get("operation_id") != operation_id:
        return None
    return {
        "incident_id": incident_id,
        "operation_id": receipt.get("operation_id"),
        "fingerprint": fingerprint,
        "identity": identity,
    }


def record_exact_candidate_proof(
    feature_id: str,
    incident_id: str,
    operation_id: str,
    material: object,
    *,
    root: Path,
) -> bool:
    """Attach a settled publication proof to its current immutable review route."""

    identity = getattr(material, "identity", None)
    fingerprint = getattr(material, "fingerprint", None)
    if not isinstance(identity, dict) or not isinstance(fingerprint, str):
        return False
    from cascade.review_validation import match_review_validation_receipt

    state, receipt = match_review_validation_receipt(incident_id, material, root=root)
    if (
        state != "matching_green"
        or not isinstance(receipt, dict)
        or receipt.get("operation_id") != operation_id
    ):
        return False
    current = review_record_for_feature(feature_id, root=root)
    review_identity = identity.get("review")
    if not isinstance(current, dict) or not isinstance(review_identity, Mapping):
        return False
    if any(
        review_identity.get(field) != current.get(record_field)
        for field, record_field in (
            ("review_url", "url"),
            ("source_ref", "source_branch"),
            ("target_ref", "target_branch"),
        )
    ):
        return False
    proof = {
        "incident_id": incident_id,
        "operation_id": operation_id,
        "fingerprint": fingerprint,
        "identity": identity,
    }
    from cascade.feature.repair import current_feature_repair_record

    repair = current_feature_repair_record(feature_id, root=root)
    candidate = identity.get("candidate")
    if repair and repair.get("repair_route") == "open_review":
        if (not isinstance(candidate, Mapping) or current.get("closed")
            or not repair.get("final_validation") or not (repair.get("reserved_task_id") or repair.get("task_id"))):
            return False
        try:
            _require_open_review_repair_identity(repair, current, _record_to_mr(current))
            if candidate.get("target_sha") != repair.get("target_head"):
                return False
            if current.get("current_generation") != repair.get("generation"):
                from cascade.review_validation import exact_review_identity

                expected = exact_review_identity(
                    str(review_identity.get("action_id") or ""),
                    str(review_identity.get("review_id") or ""),
                    str(repair["source_ref"]), str(repair["target_ref"]),
                    str(repair["source_head"]), str(repair["target_head"]), repair,
                )
                if expected != review_identity:
                    return False
                # This route has already lease-published the exact validated SHA.
                # Persist its repair identity and proof together or not at all.
                projection = {key: current.get(key) for key in (
                    "url", "number", "forge", "source_branch", "target_branch", "draft",
                    "seen_comments", "toast_notified",
                )}
                projection.update(
                    source_head=candidate.get("source_sha"),
                    target_head=candidate.get("target_sha"),
                    closed=False, accepted_merge_sha=None,
                    route="refresh", previous_generation=current.get("current_generation"),
                    previous_review_url=current.get("url"),
                    candidate_proof_required=True, exact_candidate_proof=proof,
                )
                _store_review_generation(root, feature_id, projection,
                    generation=int(repair["generation"]), action_id=str(repair["action_id"]),
                    expected_record=current)
                return True
            if candidate.get("source_sha") != current.get("source_head"):
                return False
        except (GitError, KeyError, ValueError):
            return False
    return _update_record(
        root,
        feature_id,
        {
            "candidate_proof_required": True,
            "exact_candidate_proof": proof,
        },
        expected_identity={key: current.get(key) for key in (
            "current_generation", "url", "source_head", "target_head", "closed"
        )},
    ) is not None


def _accept_current_review_generation(
    feature_id: str,
    record: dict[str, object],
    snapshot: dict[str, object],
    *,
    root: Path,
    integration_target: str | None = None,
    integration_sha: str | None = None,
) -> bool:
    if not review_callback_is_current(feature_id, record, root=root, snapshot=snapshot):
        return False
    accepted_identity = _exact_accepted_observation(record, snapshot, root)
    exact_proof = matching_exact_result_receipt(record, snapshot, root=root)
    if accepted_identity is None or exact_proof is None:
        return False
    if not _external_review_approval_is_exact(record, snapshot, accepted_identity, feature_id, root):
        return False
    if accepted_identity.get("external_source_evidence_digest") is not None:
        from cascade.watchdog.incident_postcheck import _acceptance_policy_prerequisite
        if not _lifecycle_only_source_advance(feature_id, record, accepted_identity, root=root):
            if _acceptance_policy_prerequisite(feature_id, root, accepted_identity) is not None:
                return False
        else:
            # Ordinary review closeout still enforces the existing lifecycle
            # gates; the stricter externally changed implementation policy is
            # not a second approval requirement for Cascade's status move.
            from cascade.lifecycle_review_gate import require_lifecycle_review_gate
            from cascade.workspace.architecture_review import ArchitectureProposalError
            try:
                require_lifecycle_review_gate(feature_id, "closeout", root=root)
            except ArchitectureProposalError:
                return False
    merge_sha = accepted_identity["merge_sha"]
    source_revision = snapshot.get("source_revision")
    updated = _update_record(
        root,
        feature_id,
        {
            "closed": True,
            "accepted_merge_sha": merge_sha if isinstance(merge_sha, str) else None,
            "accepted_source_head": (
                source_revision
                if isinstance(source_revision, str)
                else record.get("source_head")
            ),
            "accepted_target_head": record.get("target_head"),
            "accepted_merge_identity": accepted_identity,
            "accepted_candidate_proof": exact_proof or None,
            "post_merge_ci": {},
            "observed_target_sha": accepted_identity.get("observed_target_head"),
            "reconciliation_status": "accepted",
            "acceptance_wait": None,
            **(
                {
                    "integration_target_branch": integration_target,
                    "stack_integration_sha": integration_sha,
                }
                if integration_target
                else {}
            ),
        },
        expected_generation=int(record.get("current_generation") or 0),
        expected_url=record.get("url"),
        expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
        expected_identity={
            field: record.get(field)
            for field in (
                "source_branch",
                "target_branch",
                "source_head",
                "target_head",
            )
        },
    )
    return updated is not None


def _save(root: Path, state: dict[str, dict[str, object]]) -> None:
    path = _state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".reviews.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_name = handle.name
            handle.write(json.dumps(state, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        temp_name = None
        board_changed()
    finally:
        if temp_name is not None:
            Path(temp_name).unlink(missing_ok=True)


@contextmanager
def _registry_write_lock(root: Path):
    """Serialize short read-modify-write steps across worker and CLI processes."""

    lock_path = _state_path(root).with_suffix(".lock")
    with process_lock:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("a+b") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _update_record(
    root: Path,
    feature_id: str,
    changes: dict[str, object],
    *,
    create: bool = False,
    only_if_absent: bool = False,
    expected_generation: int | None = None,
    expected_url: object = None,
    expected_evidence_revision: int | None = None,
    expected_identity: Mapping[str, object] | None = None,
    expected_epic_snapshot: EpicReviewSnapshot | None = None,
) -> dict[str, object] | None:
    """Merge one feature's fields into the latest registry without losing peers."""

    with _registry_write_lock(root):
        state = _load(root)
        existing = state.get(feature_id)
        if not isinstance(existing, dict):
            if not create:
                return None
            existing = {}
        elif only_if_absent and existing:
            return dict(existing)
        # A stale writer cannot undo an accepted merge, even if it did not
        # supply an expected snapshot. CI and maintenance remain writable.
        if expected_epic_snapshot is not None or existing.get("verified_closure") is True:
            current = epic_review_snapshot_from_record(existing)
            if expected_epic_snapshot is not None and current != expected_epic_snapshot:
                return None
            if current and current.verified_closure:
                terminal = {
                    "kind": "epic_close", "stage": "completed", "verified_closure": True,
                    "forge_state": "merged", "closed": True, "url": current.review_url,
                    "review_url": current.review_url, "source_branch": current.source_branch,
                    "target_branch": current.target_branch, "accepted_merge_sha": current.accepted_merge_sha,
                }
                if any(changes.get(k, value) != value for k, value in terminal.items()):
                    return None
        if expected_generation is not None and (
            int(existing.get("current_generation") or 0) != expected_generation
            or existing.get("url") != expected_url
        ):
            return None
        if expected_identity is not None and any(
            existing.get(field) != value for field, value in expected_identity.items()
        ):
            return None
        if (
            expected_evidence_revision is not None
            and int(existing.get("review_evidence_revision") or 0)
            != expected_evidence_revision
        ):
            incoming_external = changes.get("external_source_observations")
            stored_external = existing.get("external_source_observations")
            incoming_digests = {
                row.get("evidence_digest")
                for row in incoming_external
                if isinstance(row, Mapping)
            } if isinstance(incoming_external, list) else set()
            stored_digests = {
                row.get("evidence_digest")
                for row in stored_external
                if isinstance(row, Mapping)
            } if isinstance(stored_external, list) else set()
            # Concurrent identical external observations coalesce.  They do
            # not replace the newer normalized review evidence.
            if not incoming_digests or not incoming_digests <= stored_digests:
                return None
            return dict(existing)
        if existing.get("observed_review_state") and any(
            field in changes and changes[field] != existing.get(field)
            for field in ("url", "source_branch", "target_branch")
        ):
            changes = {"observed_review_state": None, **changes}
        if existing.get("kind") == "epic_close" and "review_observed_at" in changes:
            # The closeout writer binds these fields to the exact Epic observation.
            # A bounded health poll can report a newer target or incomplete CI.
            ci = changes.get("post_merge_ci") or {}
            update_ci = (
                existing.get("verified_closure") and existing.get("accepted_merge_sha")
                and ci.get("merge_sha") == existing.get("accepted_merge_sha")
                and changes.get("observed_target_sha") == ci.get("observed_target_sha")
                and existing.get("observed_target_sha") in (None, ci.get("observed_target_sha"))
            )
            if update_ci:
                changes["observed_target_sha"] = ci.get("observed_target_sha")
            else:
                changes = {key: value for key, value in changes.items()
                           if key not in {"post_merge_ci", "observed_target_sha"}}
        if existing.get("closed") and "review_evidence_revision" in changes and "accepted_merge_identity" in changes:
            # Health polls report the current target head. The signed-off merge
            # identity, including its generation and original tree, is historical.
            receipt = _forge_acceptance(existing) or {}
            verified = receipt.get("accepted_merge_identity") or existing.get("accepted_merge_identity")
            if (isinstance(verified, Mapping)
                and verified.get("review_generation") == int(existing.get("current_generation") or 0)
                and verified.get("merge_sha") == existing.get("accepted_merge_sha")
                and verified.get("source_revision") == existing.get("accepted_source_head")):
                changes = {**changes, "accepted_merge_identity": dict(verified)}
        if (
            changes.keys() == {"candidate_proof_required", "exact_candidate_proof"}
            and all(existing.get(key) == value for key, value in changes.items())
        ):
            return dict(existing)
        updated = dict(existing)
        updated.update(changes)
        if "external_source_observations" in changes:
            previous_rows = existing.get("external_source_observations")
            previous_rows = previous_rows if isinstance(previous_rows, list) else []
            incoming_rows = changes.get("external_source_observations")
            incoming_rows = incoming_rows if isinstance(incoming_rows, list) else []
            rows: list[object] = list(previous_rows)
            known = {
                row.get("evidence_digest")
                for row in rows
                if isinstance(row, Mapping)
            }
            for row in incoming_rows:
                digest = row.get("evidence_digest") if isinstance(row, Mapping) else None
                if digest not in known:
                    rows.append(row)
                    known.add(digest)
            updated["external_source_observations"] = rows
        if "seen_comments" in changes:
            previous_seen = existing.get("seen_comments")
            previous_seen = previous_seen if isinstance(previous_seen, list) else []
            incoming_seen = changes["seen_comments"]
            incoming_seen = incoming_seen if isinstance(incoming_seen, list) else []
            updated["seen_comments"] = sorted(
                {str(row) for row in previous_seen}
                | {str(row) for row in incoming_seen}
            )
        generations_raw = updated.get("generations")
        current_generation = updated.get("current_generation")
        if isinstance(generations_raw, dict) and isinstance(current_generation, int):
            generations = dict(generations_raw)
            current = generations.get(str(current_generation))
            if isinstance(current, dict):
                current = dict(current)
                current.update(
                    {
                        key: value
                        for key, value in changes.items()
                        if key not in _GENERATION_CONTAINER_FIELDS
                    }
                )
                if "external_source_observations" in changes:
                    current["external_source_observations"] = updated[
                        "external_source_observations"
                    ]
                generations[str(current_generation)] = current
                updated["generations"] = generations
        if updated != existing:
            state[feature_id] = updated
            _save(root, state)
        return updated


def record_epic_check_publication(
    root: Path, epic_id: str, record: Mapping[str, object], *,
    source_head: str, action_id: str | None,
) -> dict[str, object] | None:
    """Advance the observed Epic PR head, preserving the prior generation."""
    with _registry_write_lock(root):
        state = _load(root)
        if state.get(epic_id) != record or record.get("closed"):
            return None
        previous = int(record.get("current_generation") or 0)
        base = dict(record)
        generations = dict(base.get("generations") or {})
        generations.setdefault(str(previous), _generation_projection(base))
        base["generations"] = generations
        base.update(_review_evidence_unavailable_marker(datetime.now(timezone.utc).isoformat()))
        base.update(source_head=source_head, publication_action_id=action_id)
        updated = _versioned_review_record(base, generation=previous + 1, action_id=action_id)
        state[epic_id] = updated
        _save(root, state)
        return updated


def _store_review_generation(
    root: Path,
    feature_id: str,
    projection: dict[str, object],
    *,
    generation: int,
    action_id: str | None,
    expected_record: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Atomically advance the current projection without rewriting history."""

    from cascade.task.lifecycle_lock import task_lifecycle_lock

    fence = task_lifecycle_lock(root=root) if expected_record is not None else nullcontext()
    with fence, _registry_write_lock(root):
        if expected_record is not None:
            from cascade.feature.repair import current_feature_repair_record

            repair = current_feature_repair_record(feature_id, root=root)
            if (repair is None or repair.get("action_id") != action_id
                or repair.get("generation") != generation):
                raise GitError("repair owner changed before publication receipt")
        state = _load(root)
        existing = state.get(feature_id)
        base = dict(existing) if isinstance(existing, dict) else {}
        if expected_record is not None and any(
            base.get(key) != expected_record.get(key)
            for key in ("url", "source_branch", "target_branch", "source_head", "target_head",
                        "current_generation", "action_id", "closed", "forge_acceptance")
        ):
            raise GitError("review generation changed before publication receipt")
        if int(base.get("current_generation") or 0) > generation:
            raise GitError("cannot replace a newer review generation")
        legacy_upgrade = bool(base) and not isinstance(base.get("generations"), dict)
        if legacy_upgrade:
            base = _versioned_review_record(base, generation=0, action_id=None)
        if legacy_upgrade and generation == 0 and action_id is None:
            state[feature_id] = base
            _save(root, state)
            return base
        exact_projection = {
            key: value
            for key, value in projection.items()
            if key not in _GENERATION_CONTAINER_FIELDS
        }
        if int(base.get("current_generation") or 0) != generation:
            exact_projection.pop("external_source_observations", None)
        updated = _versioned_review_record(
            {**base, **exact_projection}, generation=generation, action_id=action_id
        )
        # ``_versioned_review_record`` seeds the new row from compatibility
        # fields. Replace it with the exact new projection; prior rows remain.
        generations = dict(updated.get("generations") or {})
        generation_row = dict(exact_projection)
        generation_row.update(
            generation=generation,
            action_id=action_id,
            publication_action_id=action_id,
            reconciliation_status="pending",
        )
        generations[str(generation)] = generation_row
        updated.update(generation_row)
        for field in (
            "forge_acceptance",
            "observed_review_state",
            "stacked_acceptance",
            "integration_target_branch",
            "stack_integration_sha",
            "candidate_proof_required",
            "exact_candidate_proof",
            "accepted_merge_identity",
            "accepted_candidate_proof",
            "prospective_result",
            "post_merge_ci",
            "observed_target_sha",
            "review_evidence_revision",
            "periodic_check",
            "review_poll_enabled",
            "unproven_target_source",
            "accepted_source_head",
            "accepted_target_head",
            "closeout_blocker",
            "review_health",
            "required_check_policy",
            "required_check_results",
            "review_feedback",
            "review_observed_at",
            "external_source_observations",
        ):
            if field not in generation_row:
                updated.pop(field, None)
        updated["generations"] = generations
        updated["current_generation"] = generation
        updated["schema_version"] = 2
        state[feature_id] = updated
        _save(root, state)
        return updated


def review_enabled(root: Path) -> bool:
    return forge_ready(locate_trunk(root))


def feature_review_pending(feature_id: str, *, root: Path) -> bool:
    """True while a completed source branch still awaits its forge merge."""

    trunk = locate_trunk(root)
    record = _load(trunk).get(feature_id)
    if record is not None:
        if record.get("acceptance_wait"):
            return True
        from cascade.feature.repair import latest_feature_repair_records

        repair = latest_feature_repair_records([feature_id], root=trunk).get(feature_id)
        if repair and repair.get("phase") not in {"verified", "superseded", "superseded_unexecuted", "refused", "blocked"}:
            return True
        if record.get("closed") and record.get("external_source_observations"):
            # Accepting the forge generation is not the independent postcheck
            # and completion event. Keep the parent closeout fenced between
            # those durable stages, including after a supervisor restart.
            return not feature_delivery_satisfies_integration(
                feature_delivery_view(feature_id, root=trunk)
            )
        return not bool(record.get("closed"))
    # Closing the plan precedes publication. Treat that preparation window as
    # pending too, so a sibling cannot dispatch if normalization or MR creation
    # fails before reviews.json is written.
    if not review_enabled(trunk):
        return False
    entry = get_integration_worktree(trunk, "feature", feature_id)
    if entry is None or not entry.path.is_dir():
        return False
    try:
        doc = read_doc(feature_id, root=entry.path)
    except NotFound:
        return False
    return doc.meta.status == "completed" and doc.meta.path.parent.name == "3_completed"


def _forge_acceptance(record: dict[str, object]) -> dict[str, object] | None:
    receipt = record.get("forge_acceptance")
    if (
        isinstance(receipt, dict)
        and receipt.get("url") == record.get("url")
        and receipt.get("target_branch") == record.get("target_branch")
        and receipt.get("generation") == int(record.get("current_generation") or 0)
        and receipt.get("merge_sha")
    ):
        return receipt
    return None


def _record_forge_acceptance(
    feature_id: str,
    record: dict[str, object],
    snapshot: dict[str, object],
    *,
    root: Path,
) -> None:
    accepted_identity = _exact_accepted_observation(record, snapshot, root)
    exact_proof = matching_exact_result_receipt(record, snapshot, root=root)
    if accepted_identity is None or exact_proof is None:
        return
    merge_sha = accepted_identity["merge_sha"]
    source = accepted_identity["source_revision"]
    if not review_callback_is_current(feature_id, record, root=root, snapshot=snapshot):
        return
    receipt = {
        "url": record.get("url"),
        "target_branch": record.get("target_branch"),
        "generation": int(record.get("current_generation") or 0),
        "merge_sha": merge_sha,
        "source_revision": source,
        "accepted_merge_identity": accepted_identity,
        "accepted_candidate_proof": exact_proof or None,
        "observed_target_sha": accepted_identity.get("observed_target_head"),
    }
    if _forge_acceptance(record) != receipt:
        _update_record(
            root, feature_id, {"forge_acceptance": receipt},
            expected_generation=receipt["generation"], expected_url=record.get("url"),
            expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
            expected_identity={key: record.get(key) for key in (
                "target_branch", "source_branch", "source_head", "target_head",
            )},
        )


def _stacked_acceptance(record: dict[str, object]) -> dict[str, object] | None:
    receipt = record.get("stacked_acceptance")
    if (
        isinstance(receipt, dict)
        and receipt.get("url") == record.get("url")
        and receipt.get("target_branch") == record.get("target_branch")
        and receipt.get("generation") == int(record.get("current_generation") or 0)
        and str(record.get("target_branch") or "").startswith("feat/")
        and receipt.get("merge_sha")
    ):
        return receipt
    return None


def _observe_review_state(
    feature_id: str, record: dict[str, object], snapshot: dict[str, object], *, root: Path
) -> None:
    """Record the remote review disposition independently of delivery verification."""
    # The poll queried this exact review URL. A deleted source branch can be
    # absent from the reply. Require the target and reject conflicting identity.
    if (
        not record.get("url")
        or not record.get("target_branch")
        or snapshot.get("target_branch") != record["target_branch"]
        or any(snapshot.get(key) not in (None, record.get(key)) for key in ("url", "source_branch"))
    ):
        return
    state = snapshot.get("state")
    if state not in {"open", "opened", "merged", "closed"}:
        return
    disposition = state if state in {"merged", "closed"} else None
    if disposition == record.get("observed_review_state"):
        return
    _update_record(
        root, feature_id, {"observed_review_state": disposition},
        expected_generation=int(record.get("current_generation") or 0),
        expected_url=record.get("url"),
        expected_identity={key: record.get(key) for key in (
            "source_branch", "target_branch", "source_head", "closed", "observed_review_state"
        )},
    )


def _feature_review_projection(
    record: dict[str, object], state: dict[str, dict[str, object]]
) -> dict[str, object]:
    receipt = _stacked_acceptance(record)
    observed = record.get("observed_review_state")
    if record.get("closed"):
        review_state = "merged"
    elif receipt or (observed == "merged" and not _review_target_epic(record)):
        review_state = "awaiting_integration"
    elif _forge_acceptance(record) or observed == "merged":
        review_state = "awaiting_closeout"
    elif observed == "closed":
        review_state = "closed_unmerged"
    else:
        review_state = "awaiting_review"
    result = {
        "state": review_state,
        "url": str(record.get("url") or ""),
        "number": record.get("number"),
        "draft": bool(record.get("draft", False)),
    }
    if observed == "merged" or record.get("closed"):
        result["closeout_step"] = record.get("acceptance_wait") or review_state
        if not record.get("completion_receipt"):
            result["blocker_owner"] = "boss"
    if receipt and not record.get("closed"):
        predecessor = str(receipt["target_branch"]).removeprefix("feat/")
        result["integration_feature_id"] = predecessor
        upstream = state.get(predecessor, {})
        if upstream.get("draft") is False:
            result["integration_review_url"] = str(upstream.get("url") or "")
    if result["state"] == "awaiting_closeout" and isinstance(
        record.get("closeout_blocker"), dict
    ):
        result["closeout_blocker"] = record["closeout_blocker"]
    return result


FeatureDeliveryPhase = Literal[
    "implementation_ready",
    "review_pending",
    "repair_requested",
    "repair_in_progress",
    "merge_verification_pending",
    "verified_integrated",
    "terminal_cancelled",
    "terminal_closed",
]


def _accepted_current_generation(record: dict[str, object]) -> bool:
    """Require the exact accepted heads of the current compatibility row."""

    accepted_source = record.get("accepted_source_head")
    source_matches = accepted_source == record.get("source_head")
    observations = record.get("external_source_observations")
    if not source_matches and isinstance(observations, list):
        source_matches = any(
            isinstance(row, Mapping)
            and row.get("observed_source_sha") == accepted_source
            and row.get("merge_sha") == record.get("accepted_merge_sha")
            and row.get("review_generation")
            == int(record.get("current_generation") or 0)
            and row.get("source_lineage") is True
            and row.get("target_reachable") is True
            for row in observations
        )
    accepted = bool(
        record.get("closed") is True
        and record.get("reconciliation_status") == "accepted"
        and record.get("accepted_merge_sha")
        and source_matches
        and record.get("accepted_target_head") == record.get("target_head")
    )
    if not accepted:
        return False
    generations = record.get("generations")
    if not isinstance(generations, dict):
        return int(record.get("current_generation") or 0) == 0
    current = generations.get(str(int(record.get("current_generation") or 0)))
    if not isinstance(current, dict):
        return False
    fenced_fields = (
        "url",
        "source_branch",
        "target_branch",
        "source_head",
        "target_head",
        "accepted_merge_sha",
        "accepted_source_head",
        "accepted_target_head",
        "reconciliation_status",
    )
    return all(current.get(field) == record.get(field) for field in fenced_fields)


def _feature_completion_recorded(
    feature_id: str, parent_id: str | None, root: Path
) -> bool:
    if not parent_id:
        return False
    events, _ = read_events(parent_id, 0, root=root)
    return any(
        event.type == "FeatureCompleted"
        and event.payload.get("feature_id") == feature_id
        for event in events
    )


def _git_ref_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    """Read local Git ancestry without fetching or changing refs."""

    try:
        return (
            subprocess.run(
                ["git", "merge-base", "--is-ancestor", ancestor, descendant],
                cwd=root,
                capture_output=True,
                timeout=5,
                check=False,
            ).returncode
            == 0
        )
    except (OSError, subprocess.SubprocessError):
        return False


def _supported_terminal_phase(
    meta, record: dict[str, object] | None, board
) -> FeatureDeliveryPhase | None:
    """Recognize only existing, explicit terminal evidence."""

    if (
        meta is not None
        and meta.status == "cancelled"
        and meta.path.parent.name == "3_completed"
        and meta.cancellation_step == "complete"
        and meta.cancellation_error is None
        and meta.cancelled_at is not None
        and meta.cancellation_reason
    ):
        parent = board.by_id.get(meta.parent) if meta.parent else None
        feedback = (
            [item for item in parent.cancellation_feedback if item.child_id == meta.id]
            if parent is not None
            else []
        )
        if len(feedback) == 1:
            disposition = feedback[0]
            if (
                disposition.child_tier == "feature"
                and disposition.parent_id == parent.id
                and disposition.cancelled_at == meta.cancelled_at
                and disposition.reason == meta.cancellation_reason
                and disposition.disposition == "continue_reduced_scope"
                and disposition.resolved_at is not None
            ):
                return "terminal_cancelled"
    disposition = record.get("terminal_disposition") if record else None
    generations = record.get("generations") if record else None
    if isinstance(generations, dict):
        current = generations.get(str(int(record.get("current_generation") or 0)))
        if (
            not isinstance(current, dict)
            or current.get("terminal_disposition") != disposition
        ):
            disposition = None
    if disposition in {"closed", "terminal_closed"}:
        return "terminal_closed"
    if disposition in {"cancelled", "terminal_cancelled"}:
        return "terminal_cancelled"
    return None


def _completion_identity(record: dict[str, object]) -> dict[str, object]:
    return {key: record.get(key) for key in (
        "current_generation", "url", "target_branch", "accepted_merge_sha",
        "accepted_source_head", "accepted_target_head", "stack_integration_sha",
    )}


def _completed_direct_review(
    feature_id: str, record: dict, board: BoardIndex, trunk: Path, *, observed_target: str | None = None,
) -> bool:
    """Retired direct deliveries no longer need a publication or a live repair owner."""
    from cascade.feature.repair import latest_feature_repair_records

    feature = board.by_id.get(feature_id)
    if (not feature or feature.status != "completed" or not feature.parent
            or record.get("target_branch") != integration_branch("epic", feature.parent)
            or record.get("source_branch") != integration_branch("feature", feature_id)
            or record.get("completion_receipt") != _completion_identity(record)
            or not _accepted_current_generation(record)
            or get_integration_worktree(trunk, "feature", feature_id) is not None):
        return False
    repair = latest_feature_repair_records([feature_id], root=trunk).get(feature_id)
    if repair and (repair.get("phase") != "verified" or repair.get("action_id") != record.get("action_id")):
        return False
    # Later Epic commits can intentionally evolve delivered files. The
    # accepted merge must still belong to that Epic's history.
    entry = get_integration_worktree(trunk, "epic", feature.parent)
    tip = head_sha(entry.path) if entry else None
    if not tip:
        return False
    if observed_target and not _git_ref_ancestor(trunk, observed_target, tip):
        return False
    return _git_ref_ancestor(trunk, record["accepted_merge_sha"], observed_target or tip)


def _record_feature_closeout(feature_id: str, record: dict[str, object], trunk: Path) -> None:
    current = review_record_for_feature(feature_id, root=trunk)
    if not current or not _accepted_current_generation(current):
        return
    parent = _review_target_epic(current)
    if not parent or not _feature_completion_recorded(feature_id, parent, trunk):
        return
    identity = _completion_identity(current)
    _update_record(
        trunk, feature_id, {"completion_receipt": identity, "closeout_blocker": None},
        expected_generation=int(record.get("current_generation") or 0),
        expected_url=record.get("url"), expected_identity=identity,
    )


def stacked_release_current(record: dict, epic_id: str, trunk: Path) -> bool:
    """Bind the original generation to the accepted merge and its one Epic."""
    receipt = _stacked_acceptance(record)
    return bool(
        receipt and not record.get("acceptance_wait")
        and receipt.get("source_revision") == record.get("source_head") == record.get("accepted_source_head")
        and receipt.get("merge_sha") == record.get("accepted_merge_sha")
        and record.get("stack_integration_sha")
        and _review_target_epic(record) == epic_id
        and _proven_acceptance(record, trunk)
    )


def _delivery_projection(
    feature_id: str,
    *,
    trunk: Path,
    board,
    reviews: dict[str, dict[str, object]],
    repair: dict[str, object] | None,
    reviews_enabled: bool,
) -> dict[str, object]:
    """Derive one Feature delivery row from already-persisted local evidence."""

    record = reviews.get(feature_id)
    meta = board.by_id.get(feature_id)
    parent_id = (
        str(meta.parent) if meta is not None and meta.parent is not None else None
    )
    record_generation = int(record.get("current_generation") or 0) if record else 0
    repair_generation = int(repair.get("generation") or 0) if repair else 0
    generation = max(record_generation, repair_generation)
    review_url = str(record.get("url") or "") if record else ""
    terminal = _supported_terminal_phase(meta, record, board)

    phase: FeatureDeliveryPhase
    evidence_status: str
    blocker: str | None
    next_prerequisite: str | None

    if terminal is not None:
        phase = terminal
        evidence_status = "explicit_terminal_disposition"
        blocker = None
        next_prerequisite = None
    else:
        repair_phase = str(repair.get("phase") or "") if repair else ""
        exact_generation = bool(
            record
            and not record.get("acceptance_wait")
            and record_generation == generation
            and _accepted_current_generation(record)
            and (not record.get("stacked_acceptance") or stacked_release_current(record, parent_id, trunk))
        )
        target_branch = f"epic/{parent_id}" if parent_id else ""
        integration_anchor = (
            str(
                record.get("stack_integration_sha")
                or record.get("accepted_merge_sha")
                or ""
            )
            if record
            else ""
        )
        target_integrated = bool(
            exact_generation
            and target_branch
            and integration_anchor
            and _git_ref_ancestor(trunk, integration_anchor, target_branch)
        )
        completed_event = bool(
            target_integrated and meta and meta.status == "completed"
            and record.get("target_branch") == target_branch
            and record.get("completion_receipt") == _completion_identity(record)
        )
        # The Epic branch and queue can both disappear after closure. Its
        # verified merge remains the durable integration target for this PR.
        if exact_generation and meta and meta.status == "completed" and not (target_integrated and completed_event):
            parent_review = reviews.get(parent_id) or {}
            parent_merge = parent_review.get("accepted_merge_sha")
            if (parent_review.get("kind") == "epic_close"
                and parent_review.get("stage") == "completed"
                and parent_review.get("verified_closure") is True
                and _review_target_epic(record) == parent_id
                and isinstance(parent_merge, str)
                and _git_ref_ancestor(trunk, integration_anchor, parent_merge)):
                target_integrated = completed_event = True
        local_integrated = bool(
            record is None
            and parent_id
            and _git_ref_ancestor(
                trunk, integration_branch("feature", feature_id), target_branch
            )
        )

        if not completed_event and (target_integrated or local_integrated):
            completed_event = _feature_completion_recorded(feature_id, parent_id, trunk)

        if record and record.get("acceptance_wait"):
            phase = "merge_verification_pending"
            evidence_status = "review_evidence_missing"
            blocker = "accepted_merge_evidence_pending"
            next_prerequisite = str(record["acceptance_wait"])
        elif (repair and repair.get("repair_route") == "open_review"
            and repair_phase != "verified" and record and record.get("closed")):
            phase = "merge_verification_pending"
            evidence_status = "forge_acceptance_observed"
            blocker = "review_generation_changed" if record_generation != repair_generation else "repair_verification_pending"
            if record_generation != repair_generation:
                next_prerequisite = "refresh_current_review_generation"
            else:
                next_prerequisite = "verify_current_review_repair"
        elif (
            target_integrated
            or (record is None and not reviews_enabled and local_integrated)
        ) and completed_event:
            phase = "verified_integrated"
            evidence_status = (
                "accepted_current_generation"
                if target_integrated
                else "local_integration"
            )
            blocker = None
            next_prerequisite = None
        elif target_integrated:
            # The accepted repair has left the publication phase even when its
            # repair receipt is still awaiting Boss's terminal acknowledgement.
            # Boss owns the missing completion event, so expose that exact last
            # prerequisite instead of projecting the older delivery phase.
            phase = "merge_verification_pending"
            evidence_status = "accepted_current_generation"
            blocker = "completion_event_missing"
            next_prerequisite = "record_feature_completion"
        elif (repair and repair_phase == "review_pending"
              and repair.get("repair_route") == "open_review" and not repair.get("publication_receipt")):
            phase = "repair_in_progress"
            evidence_status = "repair_generation_active"
            blocker = "repair_publication_pending"
            next_prerequisite = "publish_repair_review"
        elif repair and repair_phase in {"prepared", "authority_recorded"}:
            phase = "repair_requested"
            evidence_status = "repair_admitted"
            blocker = "repair_not_started"
            next_prerequisite = str(
                repair.get("next_action") or "resume_admitted_repair"
            )
        elif repair and (
            record is None
            or record_generation != repair_generation
            or repair_phase in {"parent_enabled", "delivery_pending"}
        ):
            phase = "repair_in_progress"
            evidence_status = "repair_generation_active"
            blocker = "repair_delivery_incomplete"
            next_prerequisite = str(
                repair.get("next_action") or "publish_repair_review"
            )
        elif (
            exact_generation
            or _forge_acceptance(record or {})
            or _stacked_acceptance(record or {})
        ):
            phase = "merge_verification_pending"
            evidence_status = (
                "accepted_current_generation"
                if exact_generation
                else "forge_acceptance_observed"
            )
            blocker = (
                "completion_event_missing"
                if target_integrated
                else "intended_target_not_verified"
            )
            next_prerequisite = (
                "record_feature_completion"
                if target_integrated
                else "verify_intended_target_integration"
            )
        elif record and record.get("observed_review_state") == "merged":
            phase = "merge_verification_pending"
            evidence_status = "forge_merge_observed"
            blocker = "accepted_current_generation_missing"
            next_prerequisite = "verify_intended_target_integration"
        elif record is not None and (
            record.get("observed_review_state") == "closed"
            or record.get("closed") is True
            or str(record.get("state") or "").lower() in {"closed", "merged"}
        ):
            phase = "merge_verification_pending"
            if (
                record_generation == 0
                and not record.get("accepted_merge_sha")
                and record.get("observed_review_state") != "closed"
            ):
                evidence_status = "legacy_unverified"
            else:
                evidence_status = "closed_unmerged"
            blocker = "accepted_current_generation_missing"
            next_prerequisite = "restore_review_evidence_or_record_terminal_disposition"
        elif record is not None:
            phase = "review_pending"
            evidence_status = "open" if review_url else "unknown_review_evidence"
            blocker = (
                "review_acceptance_pending" if review_url else "review_evidence_missing"
            )
            next_prerequisite = (
                "await_current_review_acceptance" if review_url else "publish_review"
            )
        else:
            children_complete = bool(meta is not None) and all(
                child_id in board.by_id
                and board.by_id[child_id].status == "completed"
                and board.by_id[child_id].path.parent.name == "3_completed"
                for child_id in meta.children
            )
            source_completed = bool(
                meta is not None
                and meta.status == "completed"
                and meta.path.parent.name == "3_completed"
            )
            phase = "implementation_ready"
            if source_completed and children_complete:
                evidence_status = "review_evidence_missing"
                blocker = (
                    "review_not_published"
                    if reviews_enabled
                    else "local_integration_pending"
                )
                next_prerequisite = (
                    "publish_review" if reviews_enabled else "integrate_locally"
                )
            else:
                evidence_status = "implementation_incomplete"
                blocker = "implementation_not_ready"
                next_prerequisite = "complete_child_delivery"

    actionable = bool(
        repair
        and str(repair.get("phase") or "")
        in {"prepared", "authority_recorded", "parent_enabled", "delivery_pending"}
        and (repair.get("classification") or {}).get("lane") != "mechanical"
    )
    return {
        "feature_id": feature_id,
        "accountable_owner": f"feature_team:{feature_id}",
        "phase": phase,
        "review_url": review_url,
        "generation": generation,
        # The active repair generation can advance before its review receipt.
        # Keep publication evidence separate from the projected obligation.
        "published_generation": record_generation if record is not None else None,
        "evidence_status": evidence_status,
        "blocker": blocker,
        "next_prerequisite": next_prerequisite,
        "actionable": actionable,
    }


_REPAIR_ACTIVE_PHASES = frozenset(
    {
        "prepared",
        "authority_recorded",
        "parent_enabled",
        "delivery_pending",
        "review_pending",
        "integration_pending",
        "retirement_pending",
    }
)


def _bounded_text(value: object, *, limit: int = 160) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.split())
    return normalized[:limit] if normalized else None


def _delivery_identity(value: object, *, limit: int = 80) -> str | None:
    """Return one exact bounded identity or reject it without truncation."""

    if value is None:
        return None
    if (
        not isinstance(value, str)
        or not value
        or "\n" in value
        or "\r" in value
        or len(value.encode("utf-8")) > limit
    ):
        raise ValueError("delivery identity is malformed or exceeds its bound")
    return value


def _delivery_sha(value: object) -> str | None:
    sha = _delivery_identity(value, limit=80)
    if sha is not None and re.fullmatch(r"[0-9a-f]{40}", sha) is None:
        raise ValueError("delivery revision must be a full lowercase Git SHA")
    return sha


def _post_merge_delivery_projection(
    record: Mapping[str, object],
    repair: Mapping[str, object] | None,
    delivery: Mapping[str, object],
) -> dict[str, object]:
    """Project bounded persisted delivery evidence without observing Git or forge."""

    # A proof can contain an entire board history. Only its bounded candidate
    # SHAs and fingerprint below are part of the operator response.
    raw = {
        "prospective_result": record.get("prospective_result"),
        "accepted_merge_identity": record.get("accepted_merge_identity"),
        "observed_target_sha": record.get("observed_target_sha"),
    }
    unavailable = False
    try:
        if not _review_evidence_payload_within_bound(raw):
            raise ValueError("delivery evidence exceeds the normalized byte limit")
        generation = record.get("current_generation", 0)
        if type(generation) is not int or generation < 0:
            raise ValueError("review generation must be a non-negative integer")
        repair_generation = repair.get("generation", 0) if repair else 0
        if type(repair_generation) is not int or repair_generation < 0:
            raise ValueError("repair generation must be a non-negative integer")

        prospective_raw = record.get("prospective_result")
        prospective_raw = (
            prospective_raw if isinstance(prospective_raw, Mapping) else {}
        )
        proof_raw = record.get("exact_candidate_proof")
        proof_raw = proof_raw if isinstance(proof_raw, Mapping) else {}
        proof_identity = proof_raw.get("identity")
        proof_identity = proof_identity if isinstance(proof_identity, Mapping) else {}
        candidate = proof_identity.get("candidate")
        candidate = candidate if isinstance(candidate, Mapping) else {}
        prospective_state = _bounded_text(prospective_raw.get("state"), limit=40)
        prospective = {
            "state": prospective_state or "pending",
            "source_sha": _delivery_sha(
                prospective_raw.get("source_sha") or candidate.get("source_sha")
            ),
            "target_sha": _delivery_sha(
                prospective_raw.get("observed_target_sha")
                or candidate.get("target_sha")
            ),
            "result_sha": _delivery_sha(
                candidate.get("result_commit") or candidate.get("result_sha")
            ),
            "result_tree": _delivery_sha(
                candidate.get("result_tree") or candidate.get("tree_sha")
            ),
            "validation_fingerprint": _delivery_identity(
                proof_raw.get("fingerprint"), limit=128
            ),
        }
        if proof_raw.get("kind") == "accepted_task":
            # A published Task does not claim a green prospective merge.
            prospective["validation_fingerprint"] = None
        elif proof_raw and not all(
            prospective.get(field)
            for field in (
                "source_sha",
                "target_sha",
                "result_sha",
                "result_tree",
                "validation_fingerprint",
            )
        ):
            prospective["state"] = "unavailable"
        elif not prospective_state and proof_raw:
            prospective["state"] = "green"

        accepted_raw = record.get("accepted_merge_identity")
        accepted_raw = accepted_raw if isinstance(accepted_raw, Mapping) else {}
        accepted_generation = accepted_raw.get("review_generation")
        if accepted_generation is not None and (
            type(accepted_generation) is not int or accepted_generation < 0
        ):
            raise ValueError("accepted generation must be a non-negative integer")
        accepted_sha = _delivery_sha(
            accepted_raw.get("merge_sha") or record.get("accepted_merge_sha")
        )
        stale = (bool(accepted_sha) and repair_generation > generation) or (
            accepted_generation is not None and accepted_generation != generation
        )
        accepted_state = (
            "stale"
            if stale
            else "unavailable"
            if accepted_sha and generation > 0 and accepted_generation is None
            else "accepted"
            if accepted_sha
            else "unavailable"
            if record.get("closed") is True
            else "pending"
        )
        accepted = {
            "state": (
                accepted_state
            ),
            "merge_sha": accepted_sha,
            "observed_target_sha": _delivery_sha(
                accepted_raw.get("observed_target_head")
                or record.get("observed_target_sha")
            ),
            "generation": accepted_generation,
        }

        # The Epic PR owns integration CI. Historical branch runs have no
        # bearing on the identity or freshness of a merged Feature.
        merge_ci = {"state": "not_applicable", "reason": "epic_pr",
                    "merge_sha": None, "observed_target_sha": None}
    except (TypeError, ValueError, UnicodeError):
        unavailable = True
        generation = 0
        stale = False
        prospective = {
            "state": "unavailable",
            "source_sha": None,
            "target_sha": None,
            "result_sha": None,
            "result_tree": None,
            "validation_fingerprint": None,
        }
        accepted = {
            "state": "unavailable",
            "merge_sha": None,
            "observed_target_sha": None,
            "generation": None,
        }
        merge_ci = {
            "state": "unavailable",
            "reason": "delivery_evidence_out_of_bounds",
            "merge_sha": None,
            "observed_target_sha": None,
        }

    phase = str(delivery.get("phase") or "")
    closure_state = (
        "unavailable"
        if unavailable
        else "stale"
        if stale
        else "verified"
        if phase == "verified_integrated"
        and accepted.get("state") == "accepted"
        else "pending"
    )
    prerequisite = (
        "refresh_review_observation"
        if unavailable or stale
        else _bounded_text(delivery.get("next_prerequisite"), limit=160)
    )
    return {
        "generation": generation,
        "freshness": "unavailable" if unavailable else "stale" if stale else "current",
        "prospective_validation": prospective,
        "accepted_merge": accepted,
        "merge_ci": merge_ci,
        # Feature delivery is integrated into its Epic target. Product-trunk
        # convergence and physical-board proof belong to the Epic close receipt.
        "trunk_sync": {
            "state": "unavailable",
            "local_sha": None,
            "remote_sha": accepted.get("observed_target_sha"),
            "result": None,
        },
        "physical_board": {"state": "unavailable", "fingerprint": None},
        "repair": {
            "owner": _bounded_text(delivery.get("accountable_owner"), limit=160),
            "prerequisite": prerequisite,
        },
        "verified_closure": {
            "state": closure_state,
            "verified": closure_state == "verified",
        },
        "next_prerequisite": prerequisite,
    }


def _review_evidence_projection(
    record: Mapping[str, object], repair: Mapping[str, object] | None
) -> dict[str, object]:
    """Expose bounded persisted health facts without consulting forge authority."""

    source = "review_registry"
    health = record.get("review_health")
    policy = record.get("required_check_policy")
    results = record.get("required_check_results")
    feedback = record.get("review_feedback")
    observed_at = record.get("review_observed_at") or record.get("observed_at")
    bounded_payload: object = {
        "review_health": health,
        "required_check_policy": policy,
        "required_check_results": results,
        "review_feedback": feedback,
        "review_observed_at": observed_at,
    }

    if repair is not None and record.get("periodic_check") is None:
        postcheck = repair.get("verification_postcheck")
        request_evidence = repair.get("request_evidence")
        request_health = (
            request_evidence.get("review_health")
            if isinstance(request_evidence, Mapping)
            else None
        )
        observation = (
            request_health.get("observation")
            if isinstance(request_health, Mapping)
            else None
        )
        if isinstance(postcheck, Mapping):
            source = "verification_postcheck"
            bounded_payload = postcheck
            health = {"state": "green"} if postcheck.get("verified") else health
            policy = postcheck.get("required_check_policy") or policy
            results = postcheck.get("required_check_results") or results
            observed_at = postcheck.get("verified_at") or repair.get("verified_at")
        elif isinstance(observation, Mapping):
            source = "repair_request"
            bounded_payload = observation
            health = {
                "state": observation.get("health_state"),
                "reason": observation.get("reason"),
            }
            blocker = observation.get("blocker")
            if isinstance(blocker, Mapping):
                policy = blocker.get("policy") or policy
                checks = blocker.get("checks")
                if checks is not None:
                    results = {"available": True, "checks": checks}
            observed_at = (
                request_health.get("observed_at")
                if isinstance(request_health, Mapping)
                else observed_at
            )

    health = health if isinstance(health, Mapping) else {}
    policy = policy if isinstance(policy, Mapping) else {}
    results = results if isinstance(results, Mapping) else {}
    feedback = feedback if isinstance(feedback, Mapping) else {}
    health_state = _bounded_text(health.get("state")) or "unknown"
    health_reason = _bounded_text(health.get("reason"))

    common = None
    common_invalid = False
    common_expired = False
    if source == "review_registry" and record.get("periodic_check") is not None:
        try:
            common = validate_observation(record["periodic_check"])
            if (common["check_id"] != "open_review.delivery"
                or common["scope"] != record.get("url")
                or common["observed_at"] != observed_at
                or common["outcome"] != review_outcome(health_state, health_reason or health_state)):
                raise ValueError("periodic check is stale or mismatched")
            common_expired = datetime.now(timezone.utc) > datetime.fromisoformat(common["fresh_until"])
        except (TypeError, ValueError, UnicodeError):
            common = None
            common_invalid = True

    raw_checks = results.get("checks")
    check_rows: list[dict[str, object]] = []
    evidence_unavailable = False
    omitted = 0
    try:
        if common_invalid or not _review_evidence_payload_within_bound(bounded_payload):
            raise ValueError("review evidence exceeds the normalized byte limit or is malformed")
        health_checks = health.get("checks")
        if health_checks is not None:
            if not isinstance(health_checks, list):
                raise ValueError("health checks must be a list")
            for name in health_checks:
                _review_evidence_name(name)
        required = policy.get("required")
        if required is not None:
            if not isinstance(required, list):
                raise ValueError("required checks must be a list")
            for name in required:
                _review_evidence_name(name)
        _review_evidence_generation(results.get("generation"))
        raw_statuses = results.get("statuses")
        if isinstance(raw_statuses, Mapping):
            for name, status in raw_statuses.items():
                _review_evidence_name(name)
                if not isinstance(status, str):
                    raise ValueError("check status must be a string")
        elif raw_statuses is not None:
            raise ValueError("check statuses must be a mapping")
        if isinstance(raw_checks, Mapping):
            names = sorted(_review_evidence_name(name) for name in raw_checks)
            normalized_generations = {}
            for name, raw_check in raw_checks.items():
                if not isinstance(raw_check, Mapping):
                    raise ValueError("check result must be a mapping")
                normalized_generations[name] = _review_evidence_generation(
                    raw_check.get("generation")
                )
                if raw_check.get("status") is not None and not isinstance(
                    raw_check.get("status"), str
                ):
                    raise ValueError("check result status must be a string")
                if raw_check.get("conclusion") is not None and not isinstance(
                    raw_check.get("conclusion"), str
                ):
                    raise ValueError("check result conclusion must be a string")
            omitted = max(0, len(names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS)
            for name in names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]:
                check = raw_checks[name]
                check = check if isinstance(check, Mapping) else {}
                check_rows.append(
                    {
                        "name": name,
                        "status": _bounded_text(
                            check.get("status") or check.get("conclusion"), limit=40
                        )
                        or "unknown",
                        "generation": normalized_generations[name],
                        "observed_at": _bounded_text(
                            check.get("observed_at"), limit=64
                        ),
                    }
                )
        elif isinstance(raw_checks, list):
            names = [_review_evidence_name(name) for name in raw_checks]
            omitted = max(0, len(names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS)
            check_rows = [
                {"name": name, "status": "unknown"}
                for name in names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]
            ]
        elif raw_checks is not None:
            raise ValueError("check results must be a mapping or list")
        persisted_omitted = results.get("checks_omitted")
        if persisted_omitted is not None:
            normalized_omitted = _review_evidence_generation(persisted_omitted)
            if type(normalized_omitted) is not int or normalized_omitted < 0:
                raise ValueError("omitted check count must be a non-negative integer")
            omitted = max(omitted, normalized_omitted)
        if health_state == "green" and (
            policy.get("available") is not True or results.get("available") is not True
        ):
            raise ValueError("green evidence requires available policy and results")
    except (TypeError, ValueError, UnicodeError):
        evidence_unavailable = True
        check_rows = []
        omitted = 0

    if evidence_unavailable:
        health_state = "unavailable"
        health_reason = _REVIEW_EVIDENCE_UNAVAILABLE
        policy = {"available": False}
        results = {"available": False}

    if common_expired:
        health_state, health_reason = "unavailable", "periodic_check_expired"
    stale = common_expired or (health_state == "conflict_or_moving_target" and health_reason != "merge_conflict") or bool(
        health_reason and "stale" in health_reason
    )
    observed = _bounded_text(observed_at, limit=64)
    freshness = (
        "unknown"
        if evidence_unavailable
        else "stale"
        if stale
        else "current"
        if observed
        else "unknown"
    )
    policy_status = (
        "available"
        if policy.get("available") is True
        else "unavailable"
        if policy.get("available") is False
        else "unknown"
    )
    results_status = (
        "available"
        if results.get("available") is True
        else "unavailable"
        if results.get("available") is False
        else "unknown"
    )
    feedback_status = (
        "available"
        if feedback.get("available") is True
        else "unavailable"
        if feedback.get("available") is False
        else "unknown"
    )
    if health_state == "actionable_human_feedback":
        feedback_status = "available"

    return {
        "source": source,
        **({"common_outcome": "unavailable" if common_expired or evidence_unavailable else common["outcome"],
            "check_id": common["check_id"]} if common else {}),
        "health_state": health_state,
        "health_reason": health_reason,
        "ci": {
            "policy_status": policy_status,
            "results_status": results_status,
            "checks": check_rows,
            "truncated": omitted > 0,
            "omitted": omitted,
        },
        "feedback": {
            "status": feedback_status,
            "approval_state": _bounded_text(feedback.get("approval_state"), limit=40),
            "actionable": health_state == "actionable_human_feedback"
            or feedback.get("actionable") is True,
        },
        "observed_at": observed,
        "freshness": freshness,
        "next_prerequisite": (
            "refresh_review_observation" if evidence_unavailable or common_expired else None
        ),
    }


def review_recheck_token(record: Mapping[str, object]) -> str:
    """Bind a human recheck to the displayed registry identity/revision."""
    return material_generation({key: record.get(key) for key in (
        "url", "forge", "source_branch", "target_branch", "source_head",
        "target_head", "current_generation", "review_evidence_revision",
    )})


def _periodic_review_projection(
    work_id: str, record: Mapping[str, object], evidence: Mapping[str, object],
    action: Mapping[str, object] | None,
) -> dict[str, object]:
    """Project the latest check, not historical request evidence or delivery proof."""
    view: dict[str, object] = {
        "check_id": "open_review.delivery", "work_id": work_id,
        "owner_id": work_id, "owner_tier": "epic" if work_id.startswith("epic_") else "feature",
        "scope": _bounded_text(record.get("url"), limit=512),
        "outcome": "unavailable", "reason": "periodic_check_evidence_missing",
        "freshness": "unknown", "recheck_token": review_recheck_token(record),
        "next_prerequisite": "refresh_review_observation",
        "restoration": {"state": "not_observed"},
    }
    try:
        common = validate_observation(record.get("periodic_check"))
        if (common["work_id"] != work_id or common["owner_id"] != work_id
            or common["owner_tier"] != view["owner_tier"]
            or common["check_id"] != view["check_id"]
            or common["scope"] != record.get("url")
            or common["success_predicate"] != "open_review.current_mandatory_checks_green"
            or common["evidence_ref"] != f"reviews.json:{work_id}:{record.get('current_generation') or 0}:{record.get('review_evidence_revision')}"
            or datetime.fromisoformat(common["observed_at"]) > datetime.now(timezone.utc)
            or evidence.get("check_id") != common["check_id"]
            or evidence.get("health_reason") == _REVIEW_EVIDENCE_UNAVAILABLE):
            raise ValueError("mismatched periodic review")
        policy = record.get("required_check_policy")
        results = record.get("required_check_results")
        if not isinstance(policy, Mapping) or not isinstance(results, Mapping):
            raise ValueError("missing policy or results")
        if not _review_evidence_payload_within_bound({"check": common, "policy": policy, "results": results}):
            raise ValueError("oversized periodic check")
        if policy.get("forge_policy") not in {"known_empty", "known_required", "unknown"} or policy.get("project_policy") not in {"declared", "invalid"}:
            raise ValueError("missing policy provenance")
        provenance = {}
        for key in ("required", "project_required", "forge_required"):
            names = policy.get(key, [])
            if not isinstance(names, list):
                raise ValueError("malformed policy names")
            names = [_review_evidence_name(name) for name in names]
            count = policy.get("required_omitted", 0) if key == "required" else 0
            if type(count) is not int or count < 0:
                raise ValueError("malformed required count")
            provenance[key] = names[:_REVIEW_EVIDENCE_MAX_CHECK_ROWS]
            provenance[key + "_omitted"] = count + max(0, len(names) - _REVIEW_EVIDENCE_MAX_CHECK_ROWS)
        from cascade.tracking import _current_run_identity, _diagnostic_url
        raw_checks = results.get("checks")
        if not isinstance(raw_checks, Mapping):
            raise ValueError("missing current run details")
        if common["outcome"] == "healthy" or evidence.get("health_state") == "approval_only_wait":
            if (policy.get("forge_policy") == "unknown" or policy.get("project_policy") != "declared"
                or policy.get("available") is not True or results.get("available") is not True
                or any(part.get(key) != record.get(key) for part in (policy, results)
                       for key in ("source_head", "target_head"))):
                raise ValueError("green check without current effective policy")
            if not provenance["required_omitted"] and set(policy.get("required", [])) != (
                set(policy.get("project_required", [])) | set(policy.get("forge_required", []))
            ):
                raise ValueError("incomplete mandatory policy")
            for name in policy.get("required", []):
                run = raw_checks.get(name)
                if (not isinstance(run, Mapping) or run.get("status") != "success"
                    or run.get("source_head") != record.get("source_head")
                    or not _current_run_identity(name, run, run.get("generation"))):
                    raise ValueError("missing current green mandatory run")
        rows = []
        for row in evidence["ci"]["checks"]:
            raw = raw_checks.get(row["name"], {})
            rows.append({**row,
                "identity": {k: v for k, v in _review_evidence_identity(
                    raw.get("identity"), fallback=row["name"]).items()
                    if k in {"name", "producer", "producer_id", "run_id", "pipeline_id", "job_id", "stage"}},
                "binding": _bounded_text(raw.get("binding"), limit=40),
                "source_head": _bounded_text(raw.get("source_head"), limit=80),
                "details_url": _diagnostic_url(raw.get("details_url")),
            })
        view.update(common)
        view.update(
            freshness=evidence.get("freshness"),
            schedule_enabled=record.get("review_poll_enabled") if type(record.get("review_poll_enabled")) is bool else None,
            cadence_seconds=(datetime.fromisoformat(common["next_check_at"]) -
                             datetime.fromisoformat(common["observed_at"])).total_seconds(),
            policy={**provenance, "available": policy.get("available") is True,
                    "forge_policy": policy["forge_policy"], "project_policy": policy["project_policy"],
                    "project_config_identity": _bounded_text(policy.get("project_config_identity")),
                    "reason": _bounded_text(policy.get("reason") or policy.get("error"))},
            checks=rows, checks_omitted=evidence["ci"]["omitted"],
            next_prerequisite=None,
        )
        if evidence.get("freshness") != "current" or evidence.get("common_outcome") == "unavailable":
            view.update(outcome="unavailable", reason=evidence.get("health_reason") or common["reason"],
                        next_prerequisite="refresh_review_observation")
        elif common["outcome"] == "passive_wait":
            view["next_prerequisite"] = common["reason"]
        receipt = action.get("check_restoration") if action else None
        if isinstance(receipt, Mapping):
            current = (action.get("action_id") == record.get("publication_action_id")
                and receipt.get("source_head") == record.get("source_head")
                and receipt.get("target_head") == record.get("target_head")
                and receipt.get("check_generation") == common["material_generation"]
                and (receipt.get("restored") is not True or receipt.get("actual_pass") is True)
                and view["freshness"] == "current" and view["outcome"] != "unavailable")
            view["restoration"] = {
                "state": ("restored" if receipt.get("restored") is True else "pending") if current else "stale",
                "reason": _bounded_text(receipt.get("reason")) if current else "refresh_check_restoration",
                "delivery_verified": False,
            }
    except (TypeError, ValueError, UnicodeError, KeyError, AttributeError, OverflowError):
        if record.get("periodic_check") is not None:
            view.update(outcome="unavailable", reason="periodic_check_evidence_invalid",
                        freshness="unknown", next_prerequisite="refresh_review_observation")
    return view


def _repair_projection(repair: Mapping[str, object] | None) -> dict[str, object]:
    if repair is None:
        return {
            "request_id": None,
            "action_id": None,
            "generation": 0,
            "phase": None,
            "requested": False,
            "admitted": False,
            "acknowledged": False,
            "executing": False,
            "verified": False,
            "waiting": False,
            "refused": False,
            "next_prerequisite": None,
        }
    phase = str(repair.get("phase") or "")
    generation = repair.get("generation")
    generation = generation if type(generation) is int and generation >= 0 else 0
    return {
        "request_id": _bounded_text(repair.get("request_id"), limit=160),
        "action_id": _bounded_text(repair.get("action_id"), limit=160),
        "generation": generation,
        "phase": phase or None,
        "owner_stage": repair.get("owner_stage"),
        "requested": True,
        "admitted": phase in _REPAIR_ACTIVE_PHASES or phase == "verified",
        "acknowledged": True,
        "executing": phase
        in {"delivery_pending", "review_pending", "integration_pending"},
        "verified": phase == "verified",
        "waiting": phase == "waiting",
        "refused": phase == "refused",
        "next_prerequisite": _bounded_text(repair.get("next_action"), limit=160),
    }


def _accountable_review_projection(
    feature_id: str,
    record: dict[str, object],
    *,
    meta: WorkMeta | None,
    delivery: dict[str, object],
    repair: dict[str, object] | None,
    repair_view: dict[str, object],
    state: dict[str, dict[str, object]],
) -> dict[str, object]:
    projection = _feature_review_projection(record, state)
    evidence = _review_evidence_projection(record, repair)
    post_merge_delivery = _post_merge_delivery_projection(record, repair, delivery)
    epic_id = _review_target_epic(record) or (
        str(meta.parent) if meta and meta.parent else None
    )
    next_prerequisite = (
        evidence.get("next_prerequisite")
        or post_merge_delivery.get("next_prerequisite")
        or repair_view.get("next_prerequisite")
        or (_review_recovery_prerequisite(evidence) if evidence.get("health_state") != "unknown" else None)
        or delivery.get("next_prerequisite")
    )
    if record.get("closed") and delivery.get("blocker") in {
        "review_generation_changed", "repair_verification_pending"
    }:
        projection["state"] = "awaiting_closeout"
        projection["closeout_blocker"] = {
            "code": delivery["blocker"],
            "message": "Merged; current repair generation is not independently verified",
        }
        next_prerequisite = delivery.get("next_prerequisite")
    if repair and not record.get("closed") and any(
        repair.get(action_key) is not None and repair.get(action_key) != record.get(record_key)
        for action_key, record_key in (
            ("review_url", "url"), ("source_ref", "source_branch"),
            ("target_ref", "target_branch"), ("review_generation", "current_generation"),
            ("source_head", "source_head"), ("target_head", "target_head"),
        )
    ):
        evidence = _review_evidence_projection(record, None)
        repair_view = {**repair_view, "verified": False, "executing": False,
                       "admitted": False, "waiting": True,
                       "next_prerequisite": "refresh_review_observation"}
        next_prerequisite = "refresh_review_observation"
    # The periodic open-PR check expires after completion. Its freshness
    # does not invalidate an already integrated repair.
    integrated = delivery.get("phase") == "verified_integrated"
    if not integrated and evidence.get("health_state") == "unavailable" and repair_view.get("verified"):
        repair_view = {
            **repair_view,
            "verified": False,
            "waiting": True,
            "next_prerequisite": "refresh_review_observation",
        }
    periodic = _periodic_review_projection(feature_id, record, evidence, repair)
    if not integrated and record.get("periodic_check") is not None and periodic["outcome"] == "unavailable":
        if repair_view.get("verified") and periodic["freshness"] != "current":
            repair_view = {**repair_view, "verified": False, "waiting": True}
        next_prerequisite = periodic.get("next_prerequisite") or next_prerequisite
    # Keep CI freshness independent of the local team's ability to run.
    # This view has no authority to advance the underlying delivery.
    if repair and (blocker := repair.get("repair_blocker")) and not record.get("closed"):
        next_prerequisite = blocker["reason"]
        repair_view = {**repair_view, "executing": False, "waiting": True,
                       "blocker": blocker, "next_prerequisite": next_prerequisite}
        delivery = {**delivery, "phase": "repair_blocked", "blocker": next_prerequisite,
                    "next_prerequisite": next_prerequisite, "actionable": False}
    if integrated:
        next_prerequisite = None
    recovery = {}
    if repair and repair.get("repair_route") == "open_review":
        updated = repair.get("updated_at")
        if isinstance(updated, str) and len(updated) <= 64:
            try:
                stamp = datetime.fromisoformat(updated)
            except ValueError:
                pass
            else:
                if stamp.tzinfo is not None:
                    recovery["updated_at"] = stamp.isoformat()
        operation = repair_view.get("next_prerequisite")
        if delivery.get("blocker") in {"repair_publication_pending", "repair_verification_pending"}:
            operation = delivery.get("next_prerequisite")
        if repair_view.get("phase") == "verified" or next_prerequisite == "refresh_review_observation":
            operation = None
        if isinstance(operation, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,159}", operation):
            recovery["operation"] = operation
    projection.update(
        {
            "periodic_check": periodic,
            "recovery": recovery,
            "original_review": {
                "url": str(record.get("url") or ""),
                "number": record.get("number"),
            },
            "accountable_feature_id": feature_id,
            "accountable_epic_id": epic_id,
            # Publishing the original review is durable evidence that its
            # implementation reached review, even when a repair temporarily
            # moves the Feature document back to the active column.
            "implementation_status": "completed",
            "implementation_complete": True,
            "work_status": meta.status if meta is not None else "unknown",
            "delivery_status": delivery.get("phase"),
            "delivery": delivery,
            "post_merge_delivery": post_merge_delivery,
            "evidence": evidence,
            "repair": repair_view,
            "repair_identity": {
                "review_url": _bounded_text(record.get("url"), limit=2048),
                "review_forge": _bounded_text(record.get("forge"), limit=80),
                "source_ref": _bounded_text(record.get("source_branch"), limit=256),
                "target_ref": _bounded_text(record.get("target_branch"), limit=256),
                "observed_source_head": _bounded_text(
                    record.get("source_head"), limit=160
                ),
                "observed_target_head": _bounded_text(
                    record.get("target_head"), limit=160
                ),
                "observed_review_generation": int(
                    record.get("current_generation") or 0
                ),
            },
            "next_prerequisite": next_prerequisite,
        }
    )
    return projection


def feature_delivery_view(feature_id: str, *, root: Path) -> dict[str, object]:
    """Return the read-only delivery lifecycle for one Feature."""

    return feature_delivery_views([feature_id], root=root)[feature_id]


def feature_delivery_satisfies_integration(
    delivery: Mapping[str, object],
) -> bool:
    """True only when current evidence permits integration-required execution."""

    return delivery.get("phase") in {
        "verified_integrated",
        "terminal_cancelled",
        "terminal_closed",
    }


def feature_delivery_views(
    feature_ids: list[str] | tuple[str, ...] | set[str],
    *,
    root: Path,
    board_snapshot: BoardIndex | None = None,
) -> dict[str, dict[str, object]]:
    """Project delivery rows while sharing one review and board snapshot."""

    if not feature_ids:
        return {}
    trunk = locate_trunk(root)
    state = _load(trunk)
    from cascade.feature.repair import (
        current_feature_repair_record,
        current_feature_repair_records,
    )
    from cascade.workspace.integration_worktree import merged_board_readonly

    ids = set(feature_ids)
    board = board_snapshot or merged_board_readonly(trunk)
    # Single-owner admission remains a fresh check. Multi-row projections read
    # the atomic action sidecar once, not once per Feature.
    if len(ids) == 1:
        work_id = next(iter(ids))
        repairs = {work_id: current_feature_repair_record(work_id, root=trunk)}
    else:
        repairs = current_feature_repair_records(ids, root=trunk)
    reviews_enabled = review_enabled(trunk)
    return {
        feature_id: _delivery_projection(
            feature_id,
            trunk=trunk,
            board=board,
            reviews=state,
            repair=repairs.get(feature_id),
            reviews_enabled=reviews_enabled,
        )
        for feature_id in feature_ids
    }


def feature_review_view(feature_id: str, *, root: Path) -> dict[str, object] | None:
    """Return operator-facing review state without polling the forge."""

    return feature_review_views([feature_id], root=root)[feature_id]


def _epic_owner_stage(action, root):
    """Describe the existing owner without admitting work or polling the forge."""
    from cascade.task.action_recovery import ActionRecoveryError
    from cascade.task.incident_budget import read_incident_budget
    from cascade.task.operator_decisions import has_current_operator_request
    from cascade.workspace.kickoff import graph_turn_owner_is_live

    recovery = action["recovery"]
    phase = action.get("recovery_state")
    if phase == "completed":
        return "waiting_for_ci", "independent_review_verification"
    if recovery.get("human_blocker") or has_current_operator_request(action):
        return "operator_decision_required", "answer_open_operator_decision"
    if phase == "running":
        generations = action.get("review_publication_generations") or []
        candidate = generations and (generations[-1].get("identity") or {}).get("source_head")
        if candidate and any(
            str(row.get("checkpoint_id")).startswith("source-publication:")
            and (row.get("shas") or {}).get("candidate") == candidate
            for row in action.get("checkpoints", []) if isinstance(row, Mapping)
        ):
            return "publishing", "confirm_source_publication"
        return "validating", "await_candidate_validation"
    if action.get("incident_budget_id"):
        try:
            budget = read_incident_budget(action["incident_budget_id"], root=root)
        except ActionRecoveryError:
            budget = None
        if not budget:
            return "allowance_unavailable", "reconcile_original_incident_budget"
        if budget["status"] == "exhausted":
            return "allowance_exhausted", "extend_original_incident_budget"
        if budget.get("next_eligible_at"):
            return "waiting_for_retry", "wait_for_incident_backoff"
    if phase == "blocked":
        return "publication_blocked", "inspect_repair_attempts"
    if graph_turn_owner_is_live(recovery["owning_team"]["work_id"]):
        return "investigating", "owner_review_resolution"
    return "repair_requested", "owner_review_resolution"


def _epic_recovery_projection(
    epic_id: str, record: Mapping[str, object], actions: list[dict], *, root: Path,
) -> dict[str, object]:
    """Show the owner across target refreshes. Admission still needs the exact pair."""
    evidence = _review_evidence_projection(record, None)
    identity = {
        "review_url": record.get("url"),
        "review_forge": record.get("forge"),
        "source_ref": record.get("source_branch"),
        "target_ref": record.get("target_branch"),
        "observed_source_head": record.get("source_head"),
        "observed_target_head": record.get("target_head"),
        "observed_review_generation": record.get("current_generation", 0),
    }
    # Exact identities must never be shortened into a different review route.
    malformed_identity = False
    for key, limit in (
        ("review_url", 2048), ("review_forge", 32),
        ("source_ref", 256), ("target_ref", 256),
        ("observed_source_head", 40), ("observed_target_head", 40),
    ):
        try:
            identity[key] = _delivery_identity(identity[key], limit=limit)
        except (ValueError, UnicodeError):
            identity[key] = None
            malformed_identity = True
    generation = identity["observed_review_generation"]
    if type(generation) is not int or not 0 <= generation <= 2**63 - 1:
        identity["observed_review_generation"] = None
        malformed_identity = True
    pair = {key: identity[field] for key, field in (
        ("review_url", "review_url"), ("source_ref", "source_ref"),
        ("target_ref", "target_ref"), ("source_sha", "observed_source_head"),
        ("target_sha", "observed_target_head"),
    )}
    complete = (
        not malformed_identity
        and all(isinstance(value, str) and value for value in pair.values())
        and all(re.fullmatch(r"[0-9a-f]{40}", str(pair[key])) for key in ("source_sha", "target_sha"))
        and type(identity["observed_review_generation"]) is int
        and identity["observed_review_generation"] >= 0
    )
    matched = []
    if complete:
        for action in actions:
            recovery = action.get("recovery") or {}
            if not isinstance(recovery, Mapping):
                continue
            facts = recovery.get("evidence") or {}
            owner = recovery.get("owning_team") or {}
            if not all(isinstance(item, Mapping) for item in (recovery, facts, owner)):
                continue
            if (action.get("action_kind") == "review_rebase"
                and owner.get("work_id") == epic_id
                and owner.get("kind") == "epic_team"
                and facts.get("affected_work_id") == epic_id
                and type(facts.get("review_generation")) is int
                and facts.get("review_generation") == identity["observed_review_generation"]
                and isinstance(action.get("action_id"), str) and 0 < len(action["action_id"]) <= 512
                and all(facts.get(key) == value for key, value in pair.items() if key != "target_sha")
                and re.fullmatch(r"[0-9a-f]{40}", str(facts.get("target_sha")))):
                if facts["target_sha"] == pair["target_sha"] or action.get("recovery_state") != "completed":
                    matched.append(action)
    repair = _repair_projection(None)
    prerequisite = _review_recovery_prerequisite(evidence)
    if (len(matched) == 1 and evidence.get("freshness") == "current"
        and (evidence.get("health_reason") == "merge_conflict"
             or evidence.get("health_state") == "failed")):
        action = matched[0]
        phase = action.get("recovery_state")
        repair.update(action_id=action.get("action_id"), generation=identity["observed_review_generation"],
                      phase=phase, requested=True,
                      admitted=action["recovery"]["evidence"]["target_sha"] == pair["target_sha"],
                      executing=phase == "running", waiting=phase != "running")
        repair["owner_stage"], prerequisite = _epic_owner_stage(action, root)
    elif not complete or len(matched) > 1 or evidence.get("freshness") != "current":
        prerequisite = "refresh_review_observation"
    elif evidence.get("health_reason") == "merge_conflict":
        prerequisite = "await_owner_admission"
    prospective = record.get("prospective_result")
    if isinstance(prospective, Mapping) and (
        prospective.get("source_sha") != pair["source_sha"]
        or prospective.get("observed_target_sha") != pair["target_sha"]
    ):
        evidence = {**evidence, "freshness": "stale", "health_state": "unknown"}
        repair = _repair_projection(None)
        prerequisite = "refresh_review_observation"
    if malformed_identity:
        evidence = {**evidence, "freshness": "unknown", "health_state": "unknown"}
    publication = next((a for a in actions if a.get("action_id") == record.get("publication_action_id")
                        and isinstance(a.get("recovery"), Mapping)
                        and a["recovery"].get("owning_team") == {"kind": "epic_team", "work_id": epic_id}), None)
    periodic = _periodic_review_projection(epic_id, record, evidence, publication)
    if not repair["requested"] and publication and periodic["restoration"]["state"] in {"restored", "pending"}:
        repair.update(action_id=publication["action_id"], generation=identity["observed_review_generation"],
                      requested=True, admitted=True, phase=publication.get("recovery_state"))
    if not repair.get("owner_stage") and evidence.get("health_state") == "pending":
        repair["owner_stage"] = "waiting_for_ci"
    if record.get("periodic_check") is not None and (periodic["outcome"] == "unavailable" or not prerequisite):
        prerequisite = periodic.get("next_prerequisite") or prerequisite
    completed = record.get("stage") == "completed" and record.get("verified_closure") is True
    if completed:
        prerequisite = None
        state, delivery = "merged", "verified_integrated"
    elif record.get("forge_state") == "merged":
        state, delivery = "awaiting_closeout", "merge_verification_pending"
    else:
        state, delivery = "awaiting_review", "review_pending"
    repair["next_prerequisite"] = prerequisite
    return {
        "periodic_check": periodic,
        "state": state,
        "url": identity["review_url"],
        "original_review": {"url": identity["review_url"], "number": _bounded_text(record.get("number"), limit=32)},
        "accountable_feature_id": None, "accountable_epic_id": epic_id,
        "implementation_status": "completed", "implementation_complete": True,
        "delivery_status": delivery,
        "repair_identity": identity,
        "evidence": evidence, "repair": repair, "next_prerequisite": prerequisite,
    }


def _review_recovery_prerequisite(evidence: Mapping[str, object]) -> str | None:
    """Explain passive waits without turning observations into admission."""
    state, reason = evidence.get("health_state"), evidence.get("health_reason")
    if reason == "merge_conflict":
        return "owner_review_resolution"
    if state in {"green", "failed", "actionable_human_feedback"}:
        return None
    if state in {"unknown", "unavailable", "transient_outage", "conflict_or_moving_target"}:
        return "refresh_review_observation"
    return str(reason or state or "refresh_review_observation")


def feature_review_views(
    feature_ids: list[str] | tuple[str, ...] | set[str],
    *,
    root: Path,
    board_snapshot: BoardIndex | None = None,
) -> dict[str, dict[str, object] | None]:
    """Build multiple operator review views with one registry/sidecar load."""

    trunk = locate_trunk(root)
    state = _load(trunk)
    ids = list(feature_ids)
    from cascade.feature.repair import latest_feature_repair_records
    from cascade.workspace.integration_worktree import load_registry_readonly, merged_board_readonly

    board = board_snapshot or merged_board_readonly(trunk)
    repairs = latest_feature_repair_records([key for key in ids if key.startswith("feat_")], root=trunk)
    epic_actions = []
    # A terminal Epic has no live review repair. Its receipt already supplies
    # the merged state, so historical cards need no Task lifecycle lock.
    live_epics = {
        work_id for work_id in ids
        if isinstance(state.get(work_id), dict)
        and state[work_id].get("kind") == "epic_close"
        and state[work_id].get("stage") != "completed"
    }
    if live_epics:
        from cascade.task.action_recovery import recovery_actions, ActionRecoveryUnavailable
        try:
            epic_actions = recovery_actions(root=trunk)
        except ActionRecoveryUnavailable:
            pass
    missing = [feature_id for feature_id in ids if feature_id not in state]
    reviews_enabled = bool(missing) and review_enabled(trunk)
    enabled = bool(missing) and reviews_enabled
    entries = {
        entry.work_id: entry
        for entry in (load_registry_readonly(trunk) if enabled else ())
        if entry.kind == "feature" and entry.work_id in missing
    }
    views: dict[str, dict[str, object] | None] = {}
    for feature_id in ids:
        record = state.get(feature_id)
        if isinstance(record, dict) and record.get("kind") == "epic_close":
            views[feature_id] = _epic_recovery_projection(
                feature_id, record, epic_actions if feature_id in live_epics else [], root=trunk
            )
            continue
        if isinstance(record, dict):
            repair = repairs.get(feature_id)
            repair_view = _repair_projection(repair)
            if repair and repair.get("phase") in {"superseded_unexecuted", "superseded"}:
                # The request remains visible in history. The original review
                # owns acceptance, CI and the current delivery generation.
                repair = None
                repair_view["next_prerequisite"] = None
            delivery = _delivery_projection(
                feature_id,
                trunk=trunk,
                board=board,
                reviews=state,
                repair=repair,
                reviews_enabled=reviews_enabled,
            )
            views[feature_id] = _accountable_review_projection(
                feature_id,
                record,
                meta=board.by_id.get(feature_id),
                delivery=delivery,
                repair=repair,
                repair_view=repair_view,
                state=state,
            )
            continue
        entry = entries.get(feature_id)
        pending = False
        if entry is not None and entry.path.is_dir():
            try:
                doc = read_doc(feature_id, root=entry.path)
            except NotFound:
                pass
            else:
                pending = (
                    doc.meta.status == "completed"
                    and doc.meta.path.parent.name == "3_completed"
                )
        views[feature_id] = (
            {
                "state": "preparing_review",
                "url": "",
                "number": None,
                "draft": False,
            }
            if pending
            else None
        )
    from cascade import tracking

    # Bind both consumers to the same registered route, including stacked targets.
    for owner, projection in views.items():
        record = state.get(owner)
        if not projection or not record or not record.get("url") or record["url"] != projection.get("url"):
            continue
        identity = _merge_identity(owner, record)
        projection["merge_identity"] = identity
        projection["merge_token"] = _merge_token(identity, record)
        try:
            receipt = _merge_attempt(_merge_path(trunk, identity))
        except (OSError, ValueError):
            # Losing the receipt cannot authorize another submission.
            receipt = {"disposition": "uncertain"}
        if receipt and (not isinstance(receipt, dict) or any(
            receipt.get(key) != value for key, value in identity.items()
        )):
            receipt = {"disposition": "uncertain"}
        projection["merge_attempt"] = receipt or None
        projection["merge_supported"] = (
            tracking.conditional_merge_adapter(record.get("forge")) is not None
        )
        projection["host_merged"] = record.get("observed_review_state") == "merged"
    return views


def epic_has_pending_feature_review(epic_id: str, *, root: Path) -> bool:
    """True when any child feature is prepared for or awaiting forge review."""

    trunk = locate_trunk(root)
    from cascade.workspace.integration_worktree import merged_board

    for meta in merged_board(trunk).by_id.values():
        if meta.tier != "feature" or meta.parent != epic_id:
            continue
        if feature_review_pending(meta.id, root=trunk):
            return True
    return False


class EpicTrunkPreflightError(GitError):
    """Publication was refused with a durable trunk reconciliation receipt."""


def preflight_epic_review_trunk(
    epic_id: str, *, root: Path, expected_remote_sha: str | None = None,
    expected_generation: str | None = None,
):
    """Replay a legacy local checkout decision. New PRs never request this."""
    from cascade.workspace.branch_synchronization import inspect_operator_trunk
    from cascade.workspace.operator_checkout_decision import (
        REVIEW_PREFLIGHT, reconcile_checkout_decision, record_checkout_gate,
    )

    current = epic_review_snapshot(epic_id, root=root)
    if current and current.review_url:
        raise EpicTrunkPreflightError("Epic review already published")
    inspection = inspect_operator_trunk(
        root=root, expected_remote_sha=expected_remote_sha,
        target=current.target_branch if current else None,
        accepted_sha=current.accepted_merge_sha if current else None,
    )
    application = None
    if expected_generation is None and (current is None or current.review_url is None):
        application = reconcile_checkout_decision(
            root=locate_trunk(root), owner_id=epic_id, gate=REVIEW_PREFLIGHT, inspection=inspection,
        )
        if application is not None:
            inspection = inspect_operator_trunk(
                root=root, target=inspection.target, expected_remote_sha=inspection.remote_sha,
            )
            if application.status != "applied":
                inspection = replace(inspection, reason="checkout_recovery_wait",
                                     prerequisite=application.prerequisite)
            elif not inspection.ok:
                inspection = replace(inspection, prerequisite=(
                    f"{inspection.prerequisite}. Local recovery {application.recovery_ref} is retained. "
                    "Use independent review authority for any recovered correction."
                ))
    if inspection.ok and expected_generation is not None and inspection.generation != expected_generation:
        inspection = replace(inspection, reason="checkout_changed",
                             prerequisite="Preserve the changed checkout and recheck publication prerequisites.")
    if not inspection.ok:
        blocker = EpicCloseBlocker(
            "trunk_preflight_" + str(inspection.reason),
            inspection.prerequisite, True, inspection.owner, inspection.prerequisite,
        )
        base = current or EpicReviewSnapshot(stage="blocked", blocker=blocker,
                                             target_branch=inspection.target or None,
                                             source_branch=f"epic/{epic_id}")
        persist_epic_review_snapshot(
            epic_id, replace(base, stage="blocked", blocker=blocker,
                             verified_closure=False,
                             sync_receipt={"ok": False, "inspection": inspection.receipt(),
                                           "reason": inspection.reason, "owner": inspection.owner,
                                           "prerequisite": inspection.prerequisite}),
            root=root, expected=current,
        )
        raise EpicTrunkPreflightError(inspection.prerequisite)
    if application and application.status == "applied":
        record_checkout_gate(locate_trunk(root), epic_id, REVIEW_PREFLIGHT,
                             application.recovery_ref, inspection.remote_sha)
    return inspection


def ensure_epic_review(epic_id: str, *, root: Path) -> MergeRequest | None:
    """Publish a completed epic line to the product trunk for human review."""

    trunk = locate_trunk(root)
    from cascade.watchdog.config import ConfigError, read_automation_config

    try:
        remote = read_automation_config(trunk).remote
    except ConfigError as exc:
        raise GitError("configured Epic review remote is unavailable") from exc
    if not (review_enabled(trunk) if remote == "origin" else forge_ready(trunk, remote)):
        return None
    from cascade.workspace.closeout import create_verified_trunk_workspace

    entry = get_integration_worktree(trunk, "epic", epic_id)
    if entry is None or not entry.path.is_dir():
        raise GitError(f"epic worktree missing: {epic_id}")
    doc = read_doc(epic_id, root=entry.path)
    if doc.meta.tier != "epic":
        raise NotFound(epic_id)
    source = integration_branch("epic", epic_id)
    # The PR targets the fetched product branch. Local checkout synchronization
    # belongs to accepted-merge closeout, even on retry of a legacy refusal.
    with create_verified_trunk_workspace(trunk, remote=remote) as workspace:
        target = workspace.target
        if doc.meta.status == "active" and doc.meta.path.parent.name == "2_active":
            move_doc(epic_id, "completed", root=entry.path)
        elif doc.meta.status != "completed" or doc.meta.path.parent.name != "3_completed":
            raise GitError(f"{epic_id} must be active or completed before review")
        _restore_unrelated_specs_for_epic_review(entry.path, workspace, epic_id)
    tracking_revision = None
    if doc.meta.cancellation_feedback:
        from cascade.board.context import resolve_tracking_root
        from cascade.board.gitutil import head_sha
        from cascade.boss.epic_complete import _incomplete_child_feature_ids, _incomplete_epic_review_children
        from cascade.workspace.integration_worktree import merged_board_readonly

        tracking = resolve_tracking_root(trunk)
        current = epic_review_snapshot(epic_id, root=trunk)
        source_revision = head_sha(entry.path)
        if tracking != trunk:
            tracking_revision = current.tracking_revision if current and current.review_url else head_sha(tracking)
            if not tracking_revision:
                raise GitError("the Epic review has no pinned tracking board for child closeout")
        board = merged_board_readonly(trunk)
        if (
            source_revision is None
            or _incomplete_child_feature_ids(epic_id, board, repo=trunk) != set()
            or _incomplete_epic_review_children(
                epic_id, board, repo=trunk, checkout=entry.path, revision=source_revision,
                tracking_revision=tracking_revision,
            )
        ):
            raise GitError("the Epic review has unproved child closeout evidence")
        push_branch(entry.path, source, remote=remote, source_revision=source_revision)
    else:
        push_branch(entry.path, source, remote=remote)
    review = find_merge_request(
        entry.path, source_branch=source, target_branch=target, remote=remote
    )
    if review is None:
        review = create_merge_request(
            entry.path,
            title=f"{epic_id}: {doc.meta.title}",
            body=f"Delivers `{epic_id}` to `{target}`. Review the completed epic before merging.",
            source_branch=source,
            target_branch=target,
            draft=False,
            remote=remote,
        )
    persist_epic_review_snapshot(
        epic_id,
        EpicReviewSnapshot(
            stage="implementation_review_pending",
            review_url=review.url,
            source_branch=review.source_branch,
            target_branch=review.target_branch,
            forge_state="open",
            tracking_revision=tracking_revision,
        ),
        root=trunk,
    )
    return review


def _restore_unrelated_specs_for_epic_review(
    epic_root: Path, workspace: VerifiedTrunkWorkspace, epic_id: str
) -> None:
    """Keep activation's spec scrub from deleting remote trunk's other specs."""

    def git(args: list[str], cwd: Path) -> str:
        result = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8"
        )
        if result.returncode != 0:
            raise GitError((result.stderr or result.stdout).strip() or "git failed")
        return result.stdout.strip()

    if git(["status", "--porcelain", "--untracked-files=no"], epic_root):
        raise GitError(f"epic worktree has uncommitted changes: {epic_id}")
    # Similar Feature templates can look like a rename. Keep both paths so
    # the unrelated remote document is still restored before publication.
    changed = git(
        [
            "diff",
            "--no-renames",
            "--name-only",
            workspace.revision,
            "HEAD",
            "--",
            "docs/features",
            "docs/tasks",
        ],
        epic_root,
    ).splitlines()
    number = epic_id.removeprefix("epic_")
    restore = [
        path
        for path in changed
        if not Path(path).name.startswith((f"feat_{number}_", f"task_{number}_"))
        and (workspace.path / path).is_file()
    ]
    if not restore:
        return
    git(
        [
            "restore",
            f"--source={workspace.revision}",
            "--staged",
            "--worktree",
            "--",
            *restore,
        ],
        epic_root,
    )
    git(
        [
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            f"docs: preserve unrelated specs for {epic_id} review",
            "--",
            *restore,
        ],
        epic_root,
    )


def _scoped_repair_publication_pending(
    record: Mapping[str, object], repair: Mapping[str, object]
) -> bool:
    """Distinguish binding the repair generation from publishing its candidate."""
    return bool(
        repair.get("repair_route") == "open_review"
        and not repair.get("delivery_prerequisite")
        and (repair.get("delivery_receipt") or repair.get("owner_delivery_receipt")
             or (repair.get("classification") or {}).get("lane") == "mechanical")
        and (
            record.get("current_generation") != repair.get("generation")
            or (
                record.get("action_id") == repair.get("action_id")
                and record.get("source_head") == repair.get("source_head")
                and not record.get("exact_candidate_proof")
            )
        )
    )


def _stacked_target_matches(
    trunk: Path, checkout: Path, meta: WorkMeta, target: str, advertised: str, local: str,
    *, publication_base: str | None = None,
) -> bool:
    """Only shared history enters the PR. Ignore the owner's private working tail."""
    from cascade.stacked_dispatch import read_feature_dispatch_selection

    selection = read_feature_dispatch_selection(meta.id, root=trunk)
    if not selection or not selection.predecessor_id or selection.base_branch != target:
        return False
    predecessor = selection.predecessor_id
    record = review_record_for_feature(predecessor, root=trunk)
    if not record:
        return advertised == local
    if (target != integration_branch("feature", predecessor)
            or record.get("closed") or record.get("accepted_merge_sha")
            or not record.get("target_branch") or record.get("source_branch") != target
            or (record.get("source_head") or local) != advertised
            or not record.get("url") or not record.get("forge")
            or not _git_ancestor(checkout, advertised, head_sha(checkout))):
        return False
    from cascade.review_rebase import _git as git

    shared = git(checkout, "merge-base", "--all", local, "HEAD")
    if not shared or (shared != advertised and publication_base != advertised and not _completion_delta(
            checkout, predecessor, advertised, shared, f"epic/{meta.parent}", relocated=meta)):
        return False
    observed = merge_request_snapshot(trunk, _record_to_mr(record))
    return (
        isinstance(observed, dict) and observed.get("state") in {"open", "opened"}
        and observed.get("url") == record["url"]
        and observed.get("source_branch") == target
        and observed.get("target_branch") == record.get("target_branch")
        and observed.get("source_revision") == advertised
        and review_record_for_feature(predecessor, root=trunk) == record
        and read_feature_dispatch_selection(meta.id, root=trunk) == selection
    )


def ensure_feature_review(feature_id: str, *, root: Path) -> MergeRequest | None:
    """Push a completed feature line and open one MR to its epic line."""

    trunk = locate_trunk(root)
    if not review_enabled(trunk):
        return None
    if feature_id not in _load(trunk):
        # Only first publication elects the stack tip. Serialize selection
        # through registration so two finishers cannot choose the same parent.
        # A competing finisher retries on the next rollup with the new tip.
        import fcntl

        path = trunk / ".cascade" / "first-publication.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return None
            return _publish_feature_review(feature_id, trunk)
    return _publish_feature_review(feature_id, trunk)


def _publish_feature_review(feature_id: str, trunk: Path) -> MergeRequest | None:
    state = _load(trunk)
    existing = state.get(feature_id)
    from cascade.feature.repair import (
        continue_mechanical_review_repair, reconcile_feature_repair_delivery,
        scoped_repair_publication_authorized,
    )

    continue_mechanical_review_repair(feature_id, root=trunk)
    repair = reconcile_feature_repair_delivery(feature_id, root=trunk)
    generation = int(repair.get("generation") or 0) if repair else 0
    action_id = str(repair.get("action_id")) if repair else None
    existing_generation = (
        int(existing.get("current_generation") or 0) if existing else None
    )
    publication_pending = bool(
        existing and repair and _scoped_repair_publication_pending(existing, repair)
    )
    if (repair and repair.get("repair_route") == "open_review"
            and not (existing or {}).get("exact_candidate_proof")
            and (repair.get("final_validation") or repair.get("owner_delivery_receipt"))
            and repair.get("delivery_prerequisite")):
        raise GitError(f"scoped repair prerequisite: {repair['delivery_prerequisite']}")
    if existing and existing_generation == generation and not publication_pending:
        if "schema_version" not in existing:
            existing = _store_review_generation(
                trunk,
                feature_id,
                _generation_projection(existing),
                generation=generation,
                action_id=action_id,
            )
        mr = _record_to_mr(existing)
        if generation > 0:
            if repair and repair.get("repair_route") == "open_review":
                _require_open_review_repair_identity(repair, existing, mr)
                if existing.get("observed_review_state") == "merged":
                    # Publication is done. Only merge reconciliation can accept
                    # this generation and verify CI against its new target.
                    return mr
            snapshot = merge_request_snapshot(trunk, mr)
            if repair and repair.get("repair_route") == "open_review":
                _require_open_review_repair_identity(
                    repair, existing, mr, snapshot=snapshot
                )
            _require_repair_review_route(existing, snapshot, mr)
            if repair and repair.get("repair_route") == "open_review" and existing.get("exact_candidate_proof"):
                from cascade.feature.repair import mark_feature_repair_publication

                mark_feature_repair_publication(feature_id, existing, snapshot, root=trunk)
            if snapshot.get("state") not in {"open", "opened"}:
                if repair and repair.get("repair_route") == "open_review":
                    raise GitError("scoped repair review is no longer open")
                if snapshot.get("state") == "merged":
                    return mr
                raise GitError("current repair review is not open or merged")
        _ensure_opened_toast(feature_id, mr, existing, root=trunk)
        return mr
    if publication_pending and repair and repair.get("delivery_prerequisite"):
        raise GitError(f"scoped repair prerequisite: {repair['delivery_prerequisite']}")
    if publication_pending and repair and not (repair.get("delivery_receipt") or repair.get("owner_delivery_receipt")):
        raise GitError("scoped repair prerequisite: exact_completed_task_delivery")
    if publication_pending and repair and repair.get("reserved_verifier_task_id") and not repair.get("verifier_delivery_receipt"):
        raise GitError("scoped repair prerequisite: exact_completed_verifier_delivery")
    if repair and repair.get("repair_route") == "open_review" and (
        not repair.get("owner_delivery_receipt")
        and (not repair.get("final_validation") or not (repair.get("reserved_task_id") or repair.get("task_id")))
    ):
        # Binding the still-open original review to the admitted generation is
        # a persistence step, not repair publication. No source push, candidate
        # proof, or execution claim occurs until the child is validated.
        if existing is None:
            raise GitError("scoped repair requires its recorded original review")
        reuse = _record_to_mr(existing)
        _require_open_review_repair_identity(repair, existing, reuse)
        snapshot = merge_request_snapshot(trunk, reuse)
        _require_open_review_repair_identity(repair, existing, reuse, snapshot=snapshot)
        if snapshot.get("state") not in {"open", "opened"}:
            raise GitError("scoped repair review is no longer open")
        _require_repair_review_route(existing, snapshot, reuse)
        projection = {
            **_generation_projection(existing),
            "route": "refresh",
            "previous_generation": existing_generation,
            "previous_review_url": reuse.url,
            "source_head": repair["source_head"],
            "target_head": repair["target_head"],
            "closed": False,
        }
        # An earlier generation's proof cannot authorize the new candidate.
        projection.pop("exact_candidate_proof", None)
        projection.pop("candidate_proof_required", None)
        refreshed = _store_review_generation(
            trunk,
            feature_id,
            projection,
            generation=generation,
            action_id=action_id,
            expected_record=existing,
        )
        _ensure_opened_toast(feature_id, reuse, refreshed, root=trunk)
        return reuse

    entry = get_integration_worktree(trunk, "feature", feature_id)
    if entry is None:
        raise GitError(f"feature worktree missing: {feature_id}")
    scoped = bool(repair and repair.get("repair_route") == "open_review")
    owner_delivery = repair.get("owner_delivery_receipt") if scoped else None
    if scoped:
        from cascade.feature.publication import _require_clean

        _require_clean(entry.path)
    if repair and not owner_delivery:
        # A validated Task cut from the superseded completed generation can
        # carry that old parent path back onto the repaired Feature branch.
        # Normalize the exact paths named by the durable repair receipt before
        # pinning and publishing the source revision.
        from cascade.boss.merge import _remove_superseded_feature_copy

        _remove_superseded_feature_copy(entry.path, feature_id, trunk)
    from cascade.board.context import get_project_context

    project = get_project_context()
    planning_root = (
        project.tracking.root
        if project is not None
        and project.target.root.resolve() != project.tracking.root.resolve()
        and trunk.resolve() == project.target.root.resolve()
        else entry.path
    )
    doc = read_doc(feature_id, root=planning_root)
    if doc.meta.tier != "feature" or not doc.meta.parent:
        raise NotFound(feature_id)
    ready_for_review = (
        doc.meta.status == "completed" and doc.meta.path.parent.name == "3_completed"
    )
    if scoped and repair.get("classification") and not scoped_repair_publication_authorized(doc.meta, repair, root=trunk):
        raise GitError("scoped repair prerequisite: current_repair_authority")
    if scoped and repair.get("approved_at") and (
        doc.meta.approved_at is None or doc.meta.approved_at.isoformat() != repair["approved_at"]
    ):
        raise GitError("scoped repair prerequisite: feature_approval_changed")
    if not ready_for_review:
        if doc.meta.status != "active" or doc.meta.path.parent.name != "2_active":
            raise GitError(
                f"{feature_id} must be completed on its source branch before review"
            )
        from cascade.boss.rollup import _rollup_gates_pass

        if not owner_delivery and not _rollup_gates_pass(
            feature_id, doc.body, merged_board(trunk), trunk,
            repair_delivery=bool(scoped and repair.get("delivery_receipt")),
        ):
            raise GitError(f"{feature_id} is not ready for review publication")
    source = integration_branch("feature", feature_id)
    from cascade.stacked_dispatch import _dispatch_record, review_target_branch

    if existing is None and not repair:
        from cascade.feature.publication_stack import prepare_stack

        if not prepare_stack(doc.meta, entry.path, root=trunk):
            return None
    target = (str(repair["target_ref"]) if scoped else
              review_target_branch(feature_id, doc.meta.parent, root=trunk, refresh=True))
    dispatch = _dispatch_record(trunk, feature_id) if not scoped and existing is None else None
    # The target must exist remotely for a stacked feature MR.
    epic_entry = get_integration_worktree(trunk, "epic", doc.meta.parent)
    if epic_entry is None:
        raise GitError(f"epic worktree missing: {doc.meta.parent}")
    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication, push_candidate

    prior: dict[str, object] | None = None
    reuse: MergeRequest | None = None
    route = "initial" if existing is None else "follow_up"
    if repair and repair.get("repair_route") == "open_review" and existing is None:
        raise GitError("scoped repair requires its recorded original review")
    if existing is not None:
        prior = _generation_projection(existing)
        prior_mr = _record_to_mr(prior)
        if repair and repair.get("repair_route") == "open_review":
            _require_open_review_repair_identity(repair, existing, prior_mr)
        snapshot = merge_request_snapshot(trunk, prior_mr)
        if repair and repair.get("repair_route") == "open_review":
            _require_open_review_repair_identity(
                repair, existing, prior_mr, snapshot=snapshot
            )
        if not scoped:
            _require_repair_review_route(prior, snapshot, prior_mr, intended_target=target)
        state_name = snapshot.get("state")
        if state_name in {"open", "opened"}:
            reuse = prior_mr
            route = "refresh"
        elif repair and repair.get("repair_route") == "open_review":
            raise GitError("scoped repair review is no longer open")
        elif state_name != "merged":
            raise GitError("historical review state is unknown or conflicting")

    if scoped and repair.get("reserved_verifier_task_id"):
        verifier_id = repair["reserved_verifier_task_id"]
        from cascade.watchdog.events import read_events

        verifier = merged_board(trunk).by_id.get(verifier_id)
        events, _ = read_events(feature_id, 0, root=trunk)
        if (
            not repair.get("verifier_child_persisted")
            or not repair.get("verifier_final_validation")
            or verifier is None
            or verifier.status != "completed"
            or verifier.path.parent.name != "3_completed"
            or not any(
                event.type == "TaskMerged" and event.payload.get("task_id") == verifier_id
                for event in events
            )
        ):
            raise GitError("scoped repair independent verifier delivery is pending")

    # Task delivery preparation checks the immutable repair history on every
    # sweep. Exact validation below reuses the settled matching receipt.
    proof = None
    publication = None
    if not owner_delivery:
        publication = prepare_feature_publication(feature_id, root=trunk)
    source_head = head_sha(entry.path)
    target_head = head_sha(epic_entry.path)
    if scoped:
        assert repair is not None and existing is not None and reuse is not None
        from cascade.review_health import repair_source_failure

        target_head = str(repair["target_head"])
        if owner_delivery and owner_delivery["material"]["source_head"] != source_head:
            raise GitError("scoped repair prerequisite: exact_bounded_owner_delivery")
        if (
            snapshot.get("state") not in {"open", "opened"}
            or (snapshot.get("observation_prerequisite") and not repair_source_failure(snapshot, repair))
            or snapshot.get("url") != reuse.url
            or snapshot.get("source_branch") != source
            or snapshot.get("target_branch") != target
            or snapshot.get("target_revision") != target_head
            or snapshot.get("source_revision") not in {repair["source_head"], source_head}
        ):
            raise GitError("scoped repair publication observation changed")
        proof = _scoped_repair_candidate_proof(
            feature_id, repair, entry.path, source_head, target_head, root=trunk, publication=publication,
        )
        if proof is None:
            raise GitError("scoped repair exact candidate proof unavailable")
    from contextlib import nullcontext
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    # The costly validation runs before the final publication fence. Re-read
    # the registry and lease under the existing lifecycle lock to serialize the
    # source push with its receipt across concurrent supervisor sweeps.
    with task_lifecycle_lock(root=trunk) if scoped else nullcontext():
        if scoped:
            # No automatic push of the Epic owner's local commits. The original
            # remote target and source lease are the exact validated review pair.
            latest = review_record_for_feature(feature_id, root=trunk)
            if latest and latest.get("current_generation") == generation and latest.get("action_id") == action_id:
                if latest.get("exact_candidate_proof") == proof:
                    existing_mr = _record_to_mr(latest)
                    from cascade.feature.repair import mark_feature_repair_publication

                    mark_feature_repair_publication(
                        feature_id, latest, merge_request_snapshot(trunk, existing_mr), root=trunk,
                    )
                    return existing_mr
                if latest.get("exact_candidate_proof"):
                    raise GitError("scoped repair publication proof changed")
            if latest is None or latest.get("closed"):
                raise GitError("scoped repair review registry changed")
            from cascade.review_health import original_check_failure_current, review_check_obligations
            from cascade.review_rebase import _git as _git_simple, _remote_head
            from cascade.tracking import publish_leased_review_source
            from cascade.workspace.branch_synchronization import _worktree_cleanliness

            _require_open_review_repair_identity(repair, latest, reuse)
            current_repair = reconcile_feature_repair_delivery(feature_id, root=trunk)
            if current_repair != repair:
                raise GitError("scoped repair prerequisite: current_delivery_and_acceptance")
            current_doc = read_doc(feature_id, root=planning_root)
            if repair.get("classification") and not scoped_repair_publication_authorized(current_doc.meta, repair, root=trunk):
                raise GitError("scoped repair prerequisite: current_repair_authority")
            if _scoped_repair_candidate_proof(
                feature_id, repair, entry.path, source_head, target_head, root=trunk,
                publication=publication, reuse_only=True,
            ) != proof:
                raise GitError("scoped repair prerequisite: exact_candidate_changed")
            fresh = merge_request_snapshot(trunk, reuse)
            _require_open_review_repair_identity(repair, latest, reuse, snapshot=fresh)
            obligations = (repair.get("classification") or {}).get("acceptance_obligations") or {}
            if ("required_check_policy" in obligations
                and review_check_obligations(fresh.get("required_check_policy"))
                != review_check_obligations(obligations["required_check_policy"])):
                raise GitError("scoped repair prerequisite: refresh_independent_acceptance")
            if ((fresh.get("observation_prerequisite") and not repair_source_failure(fresh, repair))
                or fresh.get("state") not in {"open", "opened"}
                or any(fresh.get(k) != snapshot.get(k) for k in (
                    "url", "source_branch", "target_branch", "target_revision",
                ))
                or fresh.get("source_revision") not in {repair["source_head"], source_head}):
                raise GitError("scoped repair heads changed after exact validation")
            mandatory = obligations.get("mandatory_check_request")
            if (isinstance(mandatory, Mapping) and fresh.get("source_revision") == repair["source_head"]
                and not original_check_failure_current(fresh, mandatory)):
                raise GitError("scoped repair prerequisite: refresh_independent_acceptance")
            current_entry = get_integration_worktree(trunk, "feature", feature_id)
            if (current_entry is None or current_entry.path != entry.path or current_entry.branch != source
                or _worktree_cleanliness(entry.path) is not None
                or _git_simple(entry.path, "branch", "--show-current") != source
                or head_sha(entry.path) != source_head):
                raise GitError("scoped repair prerequisite: clean_registered_checkout")
            remote_source = _remote_head(entry.path, "origin", source)
            if (remote_source != fresh.get("source_revision")
                or _remote_head(entry.path, "origin", target) != target_head):
                raise GitError("scoped repair prerequisite: remote_heads_changed_or_unavailable")
            from cascade.task.action_recovery import record_action_checkpoint
            from cascade.task.incident_budget import read_incident_budget

            budget = read_incident_budget(proof["incident_id"], root=trunk) or {}
            anchor = budget.get("original_action_id")
            if not isinstance(anchor, str):
                raise GitError("scoped repair prerequisite: original_publication_claim")
            checkpoint_id = f"source-publication:{proof['operation_id']}"
            refs = {"source": source, "target": target}
            shas = {"source": repair["source_head"], "target": target_head, "candidate": source_head}
            if remote_source == source_head and source_head != repair["source_head"]:
                if not _publication_checkpoint_matches(anchor, checkpoint_id, refs, shas, root=trunk):
                    raise GitError("scoped repair prerequisite: exact_publication_checkpoint")
            elif remote_source != source_head:
                with _registry_write_lock(trunk):
                    if review_record_for_feature(feature_id, root=trunk) != latest:
                        raise GitError("scoped repair prerequisite: current_review_generation")
                    if any(latest.get(flag) is False for flag in (
                        "resolution_permitted", "permissions_available", "can_resolve",
                    )):
                        raise GitError("scoped repair prerequisite: publication_write_denied")
                    if any(latest.get(flag) is False for flag in (
                        "credentials_available", "credential_available", "push_credentials_available",
                    )):
                        raise GitError("scoped repair prerequisite: push_credentials_unavailable")
                    record_action_checkpoint(
                        anchor, checkpoint_id, root=trunk, refs=refs, shas=shas,
                        resume_instructions="Confirm the candidate on the original review before retrying.",
                    )
                    if (head_sha(entry.path) != source_head
                        or _worktree_cleanliness(entry.path) is not None
                        or _git_simple(entry.path, "branch", "--show-current") != source):
                        raise GitError("scoped repair prerequisite: clean_registered_checkout")
                    failure = publish_leased_review_source(
                        entry.path, source, remote="origin", expected_sha=remote_source,
                        candidate_sha=source_head,
                    )
                    if failure:
                        raise GitError(f"scoped repair prerequisite: {failure}")

        elif target == integration_branch("epic", doc.meta.parent):
            if dispatch and dispatch.get("integrated_predecessor"):
                from cascade.review_rebase import _remote_head

                if (target_head != dispatch.get("selected_head")
                        or _remote_head(entry.path, "origin", target) != dispatch.get("observed_head")
                        or review_target_branch(feature_id, doc.meta.parent, root=trunk, refresh=True) != target
                        or _dispatch_record(trunk, feature_id) != dispatch
                        or head_sha(entry.path) != source_head or head_sha(epic_entry.path) != target_head):
                    raise GitError("refresh_stack_heads: review selection changed before publication")
            push_branch(epic_entry.path, target)
        else:
            # A dependent Feature has no authority to publish or recreate
            # its predecessor. Pin the original review to the advertised
            # stack head, never the owning Epic's unrelated worktree HEAD.
            from cascade.review_rebase import _git as _git_simple, _remote_head

            target_head = _remote_head(entry.path, "origin", target)
            target_ref = f"refs/heads/{target}"
            local = _git_simple(entry.path, "rev-parse", "--verify", target_ref)
            if (not target_head or not local
                    or not _stacked_target_matches(
                        trunk, entry.path, doc.meta, target, target_head, local,
                        publication_base=getattr(publication, "base_sha", None),
                    )
                    or (target_head != local and (
                        _git_simple(entry.path, "rev-parse", "--verify", target_ref) != local
                        or _remote_head(entry.path, "origin", target) != target_head
                        or head_sha(entry.path) != source_head
                    ))):
                raise GitError(f"Refresh {target} and verify the predecessor review before publication")
        if not scoped:
            push_candidate(entry.path, feature_id, source, publication, push_branch)
            source_head = getattr(publication, "tip_sha", source_head)
        found = (
            find_merge_request(entry.path, source_branch=source, target_branch=target)
            if reuse is None
            else None
        )
        mr = reuse or found
        if mr is None:
            stack_note = ""
            if dispatch and dispatch.get("stack_heads"):
                inputs = ", ".join(
                    f"`{branch}` (`{sha[:12]}`)"
                    for branch, sha in dispatch["stack_heads"] if branch != target
                )
                stack_note = (
                    f"\n\nThis Feature builds on {inputs}. The diff against the Epic includes "
                    "those changes until their reviews land. Review the prerequisites separately."
                )
            mr = create_merge_request(
                entry.path,
                title=f"{feature_id}: {doc.meta.title}",
                body=(
                    f"Implements `{feature_id}` for `{doc.meta.parent}`. This review is managed by "
                    f"Cascade. Review comments go to the Feature Team.{stack_note}"
                ),
                source_branch=source,
                target_branch=target,
                draft=False,
            )
        projection = {
            "url": mr.url,
            "number": mr.number,
            "forge": mr.forge,
            "source_branch": source,
            "target_branch": target,
            "draft": False,
            "seen_comments": list(existing.get("seen_comments") or []) if scoped and existing else [],
            "toast_notified": False,
            "source_head": source_head,
            "target_head": target_head,
            "accepted_merge_sha": None,
            "closed": False,
            "route": route,
            "previous_generation": (
                existing.get("previous_generation")
                if existing and existing_generation == generation
                else existing_generation
            ),
            "previous_review_url": prior.get("url") if prior is not None else None,
        }
        if proof is not None:
            projection.update(candidate_proof_required=True, exact_candidate_proof=proof)
        if found is not None:
            # A prior process may have published the exact ref and opened the
            # review before it could persist this generation. Re-read both forge
            # heads before converting that remote effect into a local receipt;
            # finding a route-shaped review is not authoritative evidence that its
            # source and target still match this publication attempt.
            snapshot = merge_request_snapshot(trunk, found)
            _require_repair_review_route(projection, snapshot, found)
            if snapshot.get("state") not in {"open", "opened"}:
                raise GitError("recovered review is not open")
            if snapshot.get("target_revision") != projection["target_head"]:
                raise GitError("recovered review target changed before receipt persistence")
        if not scoped:
            adopt_feature_publication(entry.path, feature_id, publication)
        record = _store_review_generation(
            trunk,
            feature_id,
            projection,
            generation=generation,
            action_id=action_id,
            expected_record=latest if scoped else None,
        )
    recorded_mr = _record_to_mr(record)
    if scoped and proof is not None:
        from cascade.feature.repair import mark_feature_repair_publication

        published_snapshot = merge_request_snapshot(trunk, recorded_mr)
        mark_feature_repair_publication(feature_id, record, published_snapshot, root=trunk)
    _ensure_opened_toast(feature_id, recorded_mr, record, root=trunk)
    return mr if recorded_mr.url == mr.url else recorded_mr


def _scoped_repair_candidate_proof(
    feature_id: str, repair: Mapping[str, object], checkout: Path,
    source_head: str | None, target_head: str, *, root: Path,
    publication: PublicationHistory | None = None,
    reuse_only: bool = False,
) -> dict[str, object] | None:
    """Bind an accepted CI repair or validate a scoped merge under its allowance."""
    from cascade.review_validation import (
        approved_review_validation_profile, exact_review_identity,
        inspect_exact_validation_material, match_review_validation_receipt,
        reserve_review_validation, review_validation_environment,
        reconcile_interrupted_review_validation, settle_interrupted_review_validation, settle_unused_review_validation,
        validate_exact_merge_candidate, _optional_file_revision,
    )
    from cascade.task.action_recovery import create_or_load_action, admit_review_publication_generation, load_action
    from cascade.task.incident_budget import bind_incident_budget, read_incident_budget

    if not repair.get("owner_delivery_receipt") and (
        not repair.get("final_validation") or not (repair.get("reserved_task_id") or repair.get("task_id"))
    ):
        raise GitError("scoped repair has not delivered its validated child")
    incident_id = repair.get("incident_budget_id")
    identity = exact_review_identity(
        str(repair["action_id"]), str(repair["review_url"]),
        str(repair["source_ref"]), str(repair["target_ref"]),
        str(repair["source_head"]), str(repair["target_head"]), repair,
    )
    if identity is None:
        raise GitError("scoped repair review identity unavailable")
    identity["repair_authority"] = _scoped_repair_authority(repair)
    identity["owner_policy_revision"] = _optional_file_revision(root / "cascade.toml")
    if publication is not None:
        if publication.tip_sha != source_head:
            raise GitError("scoped repair prerequisite: publication_source_changed")
        identity["publication_history"] = {
            "base_sha": publication.base_sha,
            "deliveries": dict(zip(publication.task_ids, publication.commits, strict=True)),
        }
        identity["required_source_paths"] = list(publication.required_source_paths)
    elif repair.get("owner_delivery_receipt"):
        lane = (repair.get("classification") or {}).get("lane")
        path = repair.get("prior_document_path" if lane == "mechanical" else "intended_active_path")
        if not isinstance(path, str):
            raise GitError("scoped repair prerequisite: current_owner_document")
        identity["required_source_paths"] = [path]
    profile = approved_review_validation_profile(root)
    inspection = inspect_exact_validation_material(
        checkout, source_head, target_head, profile=profile, review_identity=identity,
    )
    material = inspection.material
    if material is None:
        raise GitError(f"scoped repair candidate unavailable: {inspection.reason}")
    # Keep the board and terminal-history checks above. An accepted CI
    # repair needs no second local test run before the forge can retest it.
    if (publication is not None and isinstance(incident_id, str) and repair.get("delivery_receipt")
            and (repair.get("request_evidence") or {}).get("check_request")):
        return {
            "kind": "accepted_task", "incident_id": incident_id,
            "operation_id": f"accepted-task:{material.fingerprint}",
            "identity": material.identity, "fingerprint": material.fingerprint,
        }
    claim_id = repair.get("claim_id")
    if incident_id is None:
        # Use one stable accounting action per repair generation; the exact
        # operation ledger, not admission of the accounting action, proves success.
        incident_id = f"{repair['action_id']}:publication-budget"
        claim_id = f"{incident_id}:validator"
        create_or_load_action(
            incident_id, "review_repair_validation", root=root,
            attempt_bound=3,
            owning_team={"kind": "feature_team", "work_id": feature_id},
            evidence={"repair_action_id": repair["action_id"], "repair_generation": repair["generation"]},
        )
    if not isinstance(incident_id, str) or not isinstance(claim_id, str):
        raise GitError("scoped repair incident claim unavailable")
    budget = read_incident_budget(incident_id, root=root)
    if budget is None and repair.get("incident_budget_id") is not None:
        raise GitError("original repair incident budget unavailable")
    if not reuse_only:
        reconcile_interrupted_review_validation(incident_id, claim_id, root=root)
    state, receipt = match_review_validation_receipt(incident_id, material, root=root)
    if budget is None:
        state = "admission_required"
    if state != "matching_green":
        if reuse_only:
            return None
        if state != "admission_required":
            raise GitError(f"scoped repair validation waiting: {state}")
        anchor_id = str(budget.get("original_action_id")) if budget else incident_id
        anchor = load_action(anchor_id, root=root)
        if not anchor or anchor.get("action_kind") not in {"review_rebase", "review_repair_validation"}:
            raise GitError("original incident cannot admit exact review validation")
        material_generation = {"exact_validation_material": material.identity,
                               "exact_validation_fingerprint": material.fingerprint}
        anchor, admitted = admit_review_publication_generation(anchor_id, material_generation, root=root)
        if not admitted:
            raise GitError("scoped repair validator material not admitted")
        generation = anchor["incident"]["authoritative_generation"]
        budget = bind_incident_budget(incident_id, anchor_id, generation, {}, root=root)
        count = len(budget.get("operations") or {})
        digest = hashlib.sha256(json.dumps(material_generation, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        operation_id = f"review-validator:{anchor_id}:{digest}:{count + 1}"
        decision, operation = reserve_review_validation(
            incident_id, claim_id, operation_id, root=root,
            timeout=profile.timeout_seconds, environment_revision=review_validation_environment(),
            profile=profile, material=material,
        )
        if operation is None:
            raise GitError(f"scoped repair validator admission refused: {decision.reason}")
        try:
            validation = validate_exact_merge_candidate(
                checkout, source_head, target_head, command=profile.command,
                timeout=profile.timeout_seconds, operation=operation,
            )
        except BaseException:
            settle_interrupted_review_validation(operation)
            raise
        else:
            settle_unused_review_validation(operation)
        if validation.outcome != "passed":
            raise GitError(f"scoped repair exact validation {validation.outcome}: {validation.owner_action}")
        state, receipt = match_review_validation_receipt(incident_id, material, root=root)
    if state != "matching_green" or not isinstance(receipt, dict):
        raise GitError("scoped repair exact validation receipt unavailable")
    return {
        "incident_id": incident_id, "operation_id": receipt["operation_id"],
        "fingerprint": material.fingerprint, "identity": material.identity,
    }


def _require_repair_review_route(
    record: dict[str, object],
    snapshot: dict[str, object],
    mr: MergeRequest,
    *,
    intended_target: str | None = None,
) -> None:
    """Fail closed unless fresh forge facts confirm the recorded review route."""

    target = intended_target or str(record.get("target_branch") or "")
    observed_target = str(snapshot.get("target_branch") or "")
    observed_source = str(snapshot.get("source_branch") or "")
    expected_source_head = str(record.get("source_head") or "")
    observed_source_head = str(snapshot.get("source_revision") or "")
    if (
        not target
        or not expected_source_head
        or mr.target_branch != target
        or record.get("source_branch") != mr.source_branch
        or record.get("target_branch") != mr.target_branch
        or observed_source != mr.source_branch
        or observed_target != target
        or observed_source_head != expected_source_head
        or snapshot.get("url") != mr.url
    ):
        raise GitError("review route conflicts with authoritative forge facts")


def _require_open_review_repair_identity(
    repair: dict[str, object],
    record: dict[str, object],
    mr: MergeRequest,
    *,
    snapshot: dict[str, object] | None = None,
) -> None:
    """Bind scoped publication to the exact review admitted for repair.

    Before the first refresh the registry still projects the observed review
    generation and heads.  After checkpointing it projects the repair
    generation and newly pushed source head, so replay instead joins through
    the durable publication action ID.  Both cases retain the same review URL,
    forge, and source/target route.
    """

    repair_generation = int(repair.get("generation") or 0)
    record_generation = int(record.get("current_generation") or 0)
    expected = {
        "url": repair.get("review_url"),
        "forge": repair.get("review_forge"),
        "source_branch": repair.get("source_ref"),
        "target_branch": repair.get("target_ref"),
    }
    actual = {
        "url": record.get("url"),
        "forge": record.get("forge"),
        "source_branch": record.get("source_branch"),
        "target_branch": record.get("target_branch"),
    }
    if expected != actual or any(value in {None, ""} for value in expected.values()):
        raise GitError("scoped repair review identity changed after admission")
    if (
        mr.url != expected["url"]
        or mr.forge != expected["forge"]
        or mr.source_branch != expected["source_branch"]
        or mr.target_branch != expected["target_branch"]
    ):
        raise GitError("scoped repair review identity changed after admission")
    if snapshot is not None and snapshot.get("target_revision") != record.get(
        "target_head"
    ):
        raise GitError("scoped repair review target head changed")
    if record_generation == repair_generation:
        if record.get("action_id") != repair.get("action_id"):
            raise GitError("scoped repair publication action changed")
        return
    observed_generation = repair.get("review_generation")
    if (
        type(observed_generation) is not int
        or record_generation != observed_generation
        or record.get("source_head") != repair.get("source_head")
        or record.get("target_head") != repair.get("target_head")
    ):
        raise GitError("scoped repair review observation is stale")


def _ensure_opened_toast(
    feature_id: str,
    mr: MergeRequest,
    record: dict[str, object],
    *,
    root: Path,
) -> None:
    """Deliver the linked review notification at least once across restarts."""

    if record.get("toast_notified") is True:
        return
    append_event(
        "war_room",
        Event(
            type="Toast",
            ts=datetime.now(timezone.utc),
            payload={
                "kind": "feature_review_opened",
                "id": feature_id,
                "url": mr.url,
                "message": f"Review opened for {feature_id}",
            },
            dest="war_room",
        ),
        root=root,
    )
    _update_record(root, feature_id, {"toast_notified": True})


def _read_merge_observation(trunk: Path, record: dict[str, object]) -> dict[str, object] | None:
    if not record.get("url") or not record.get("target_branch") or not record.get("source_branch"):
        return None
    try:
        result = merge_request_snapshot(trunk, _record_to_mr(record))
        return result if isinstance(result, dict) else None
    except (GitError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def _exact_accepted_observation(
    record: Mapping[str, object], snapshot: Mapping[str, object], trunk: Path,
) -> dict[str, object] | None:
    """Bind Feature delivery to the original review and its actual merge."""
    identity = _actual_accepted_merge_identity(record, snapshot, root=trunk)
    receipt = _forge_acceptance(dict(record))
    if (
        identity is None or snapshot.get("state") != "merged"
        or (receipt is not None and (
            receipt.get("source_revision") != identity["source_revision"]
            or receipt.get("merge_sha") != identity["merge_sha"]
        ))
        or identity["source_revision"] != snapshot.get("source_revision")
        or identity["merge_sha"] != snapshot.get("merge_sha")
        or identity["observed_target_head"] != snapshot.get("target_revision", identity["observed_target_head"])
        or snapshot.get("number", record.get("number")) != record.get("number")
        or snapshot.get("forge", record.get("forge")) != record.get("forge")
        or any(snapshot.get(key, record.get(key)) != record.get(key)
               for key in ("url", "source_branch", "target_branch"))
        or record.get("accepted_merge_sha") not in (None, identity["merge_sha"])
        or record.get("accepted_source_head") not in (None, identity["source_revision"])
    ):
        return None
    return identity


def _proven_acceptance(record: dict[str, object], trunk: Path) -> bool:
    identity = record.get("accepted_merge_identity")
    return (
        _accepted_current_generation(record)
        and isinstance(identity, dict)
        and identity.get("review_generation") == int(record.get("current_generation") or 0)
        and identity.get("source_revision") == record.get("accepted_source_head")
        and identity.get("merge_sha") == record.get("accepted_merge_sha")
        and _actual_accepted_merge_identity(
            record, {"state": "merged", "accepted_merge_identity": identity}, root=trunk
        ) == identity
        and record.get("observed_target_sha") == identity["observed_target_head"]
        and (not record.get("candidate_proof_required") or bool(record.get("accepted_candidate_proof")))
    )


def _retired_feature_review(
    trunk: Path, board: BoardIndex, registered: set[str], feature_id: str, record: dict,
) -> bool:
    """Skip closed direct or integrated stacked history already on operator trunk."""
    if record.get("closed") is not True or feature_id in registered:
        return False
    feature = board.by_id.get(feature_id)
    epic = board.by_id.get(feature.parent) if feature and feature.parent else None
    if (not epic or epic.tier != "epic" or epic.id in registered
            or (record.get("integration_target_branch") or record.get("target_branch")) != integration_branch("epic", epic.id)
            or _review_target_epic(record) != epic.id
            or record.get("source_branch") != integration_branch("feature", feature_id)):
        return False
    return all(
        meta.status == "completed" and meta.path.parent.name == "3_completed"
        and meta.path.parents[3].resolve() == trunk and not is_trunk_pointer(meta)
        for meta in (feature, epic)
    )


def _retained_terminal_reviews(
    trunk: Path, board: BoardIndex, registered: set[str], rows: dict[str, dict],
) -> set[str]:
    """A retained checkout alone does not keep a completed trunk delivery live."""
    from cascade.feature.repair import current_feature_repair_records

    candidates = set()
    for fid, record in rows.items():
        feature = board.by_id[fid]
        epic = board.by_id.get(feature.parent)
        if (epic and (fid in registered or epic.id in registered)
                and feature.status == epic.status == "completed" and record.get("closed") is True):
            candidates.add(fid)
    if not candidates or not (trunk / ".git").exists():
        return set()
    # Unfinished children and current repairs still need observations. Do
    # not use the projection as permission to complete or retire anything.
    candidates.difference_update(
        meta.parent for meta in board.by_id.values()
        if meta.tier == "task" and meta.status not in {"completed", "cancelled"}
    )
    from cascade.task.action_recovery import ActionRecoveryUnavailable

    try:
        candidates.difference_update(current_feature_repair_records(candidates, root=trunk, strict=True))
    except ActionRecoveryUnavailable:
        return set()
    if not candidates:
        return set()
    try:
        physical = list_board(trunk)
        paths = {}
        for fid in candidates:
            if not _retired_feature_review(trunk, physical, set(), fid, rows[fid]):
                continue
            feature = physical.by_id[fid]
            if feature.parent != board.by_id[fid].parent:
                continue
            paths[fid] = {meta.path.relative_to(trunk).as_posix()
                          for meta in (feature, physical.by_id[feature.parent])}
        if not paths:
            return set()

        def names(*args: str) -> set[str]:
            raw = subprocess.check_output(
                ["git", *args, "--", "docs/epics", "docs/features"],
                cwd=trunk, stderr=subprocess.DEVNULL, timeout=5,
            )
            return set(os.fsdecode(raw).split("\0"))

        clean = names("ls-files", "-z") - names("diff", "--name-only", "-z", "HEAD")
        clean -= names("diff", "--cached", "--name-only", "-z", "HEAD")
        return {fid for fid, pair in paths.items() if pair <= clean}
    except (BoardError, OSError, ValueError, subprocess.SubprocessError):
        return set()


def reconcile_feature_review_completions(
    root: Path, *, feature_ids: set[str] | None = None,
    observed: ReviewObservations | None = None, review_ids: set[str] | None = None,
) -> list[str]:
    """Observe once per Feature, then replay guarded writes in stable order."""
    from concurrent.futures import ThreadPoolExecutor
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    trunk = locate_trunk(root)
    state = _load(trunk)
    # On restart the initial inventory can encounter the overlap before
    # observations run. Only an already accepted review can repair it here.
    seen_conflicts = set()
    while True:
        try:
            inventory = merged_board(trunk)
            break
        except SchemaError as conflict:
            match = re.match(r"duplicate id (feat_[0-9_]+) at ", str(conflict))
            if not match:
                raise
            fid = match[1]
            row = state.get(fid)
            if not isinstance(row, dict) or not row.get("closed") or not _review_target_epic(row):
                raise
            # A different Feature's merge can reintroduce several siblings.
            # Recover the already accepted tree before reading the board again.
            epic_id = _review_target_epic(row)
            entry = get_integration_worktree(trunk, "epic", epic_id)
            if entry is not None:
                latest = subprocess.check_output(
                    ["git", "log", "--first-parent", "--merges", "-1", "--format=%H"],
                    cwd=entry.path, text=True,
                ).strip()
                landed = next((r for r in state.values() if r.get("closed")
                               and r.get("accepted_merge_sha") == latest and _review_target_epic(r) == epic_id), None)
                if landed and _retire_reintroduced_feature_copies(entry.path, landed):
                    continue
            if feature_ids is not None and fid not in feature_ids:
                return []
            with task_lifecycle_lock(root=trunk):
                if review_record_for_feature(fid, root=trunk) != row:
                    return []
                try:
                    _closed_review_has_incomplete_target(fid, row, trunk=trunk)
                except SchemaError:
                    _set_acceptance_wait(trunk, fid, row, "resolve_conflicting_feature_documents")
                    return []
                # An unrelated checkout must never trigger a retry loop.
                if fid in seen_conflicts:
                    raise
                seen_conflicts.add(fid)
    rows = {
        fid: state[fid] for fid in sorted(state)
        if fid.startswith("feat_") and isinstance(state[fid], dict)
        and fid in inventory.by_id and inventory.by_id[fid].tier == "feature"
        and state[fid].get("kind") != "epic_close"
        and (feature_ids is None or fid in feature_ids)
        and (review_ids is None or fid in review_ids)
    }
    observed = observed or {}
    if feature_ids is None and rows:
        from cascade.workspace.integration_worktree import load_registry_readonly

        registered = {entry.work_id for entry in load_registry_readonly(trunk)}
        retained = _retained_terminal_reviews(trunk, inventory, registered, rows)
        rows = {
            fid: row for fid, row in rows.items()
            if fid in observed or (
                fid not in retained and not _retired_feature_review(trunk, inventory, registered, fid, row)
            )
        }
    # An explicitly supplied observation still needs to be checked. A stacked
    # child also needs its predecessor's observation in the same pass.
    predecessors = {str(row["target_branch"]).removeprefix("feat/") for row in rows.values()
                    if str(row.get("target_branch", "")).startswith("feat/")}
    rows = {
        fid: row for fid, row in rows.items()
        if fid in observed or fid in predecessors or row.get("acceptance_wait")
        or row.get("closeout_blocker") or not _completed_direct_review(fid, row, inventory, trunk)
    }
    if not rows:
        return []
    with ThreadPoolExecutor(max_workers=4) as pool:
        observations = {
            fid: pool.submit(_read_merge_observation, trunk, row)
            for fid, row in rows.items()
            if fid not in observed
        }
    snapshots = {fid: future.result() for fid, future in observations.items()}
    for fid, (expected, snapshot) in observed.items():
        if snapshot.get("state") in ("open", "opened"):
            # Monitoring may already have refreshed the evidence revision.
            # An open review cannot authorize completion or a stack release.
            rows.pop(fid, None)
        elif rows.get(fid) == expected:
            snapshots[fid] = snapshot
        elif fid in rows and str(rows[fid].get("target_branch") or "").startswith("feat/"):
            snapshots[fid] = None
        else:
            rows.pop(fid, None)
    with task_lifecycle_lock(root=trunk):
        return _apply_review_observations(trunk, rows, snapshots)


def _set_acceptance_wait(trunk, feature_id, record, prerequisite):
    if record.get("acceptance_wait") == prerequisite:
        return record
    return _update_record(
        trunk, feature_id, {"acceptance_wait": prerequisite},
        expected_generation=int(record.get("current_generation") or 0),
        expected_url=record.get("url"),
        expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
        expected_identity={key: record.get(key) for key in (
            "source_head", "target_head", "target_branch", "accepted_merge_sha", "closed",
        )},
    )


def _apply_review_observations(trunk, state, observations) -> list[str]:
    """Finalize merged feature reviews from durable registry state; idempotent."""

    # Queue retention is not durable completion evidence: terminal Epic feeds
    # are pruned. Inspect the operator checkout once, without preferring a
    # completed source worktree over an incomplete target copy.
    trunk_board = list_board(trunk)
    source_board = None
    finalized: list[str] = []
    from cascade.boss.rollup import feature_completed_recorded, try_complete_feature
    from cascade.stacked_review_recovery import (
        persist_if_stacked_review_integration_gap,
    )

    for feature_id, record in state.items():
        current = review_record_for_feature(feature_id, root=trunk)
        if current != record:
            if (current and not current.get("completion_receipt")
                    and str(current.get("target_branch") or "").startswith("feat/")):
                _set_acceptance_wait(trunk, feature_id, current, "refresh_merge_observation")
            continue
        if record.get("source_branch") != integration_branch("feature", feature_id):
            _set_acceptance_wait(trunk, feature_id, record, "restore_review_source_route")
            continue
        snapshot = observations.get(feature_id)
        if snapshot is None:
            if record.get("closed") or str(record.get("target_branch") or "").startswith("feat/"):
                if not _review_target_epic(record) and not record.get("source_head"):
                    persist_if_stacked_review_integration_gap(
                        feature_id, record, root=trunk, accepted=True
                    )
                _set_acceptance_wait(trunk, feature_id, record, "refresh_merge_observation")
            continue
        if record.get("closed") and (
            record.get("stack_integration_sha") or record.get("stacked_acceptance")
            or str(record.get("target_branch") or "").startswith("feat/")
        ):
            # Replay must prove the original base even after a crash between
            # generation acceptance and the Epic event.
            receipt = _stacked_acceptance(record)
            if not receipt or snapshot.get("state") != "merged":
                _set_acceptance_wait(trunk, feature_id, record, "verify_original_merge")
                continue
            predecessor_id = str(receipt["target_branch"]).removeprefix("feat/")
            predecessor = state.get(predecessor_id)
            parent_snapshot = observations.get(predecessor_id)
            if (not predecessor or not parent_snapshot
                    or review_record_for_feature(predecessor_id, root=trunk) != predecessor
                    or _exact_accepted_observation(predecessor, parent_snapshot, trunk) is None
                    or matching_exact_result_receipt(predecessor, parent_snapshot, root=trunk) is None):
                _set_acceptance_wait(trunk, feature_id, record, "verify_stack_predecessor")
                continue
            epic_id = _review_target_epic(record)
            before = epic_id and feature_completed_recorded(feature_id, epic_id, root=trunk)
            if (_reconcile_stacked_acceptance(feature_id, record, snapshot, trunk=trunk)
                    and epic_id and not before and feature_completed_recorded(feature_id, epic_id, root=trunk)):
                finalized.append(feature_id)
            continue
        if record.get("closed"):
            if snapshot.get("state") != "merged":
                _set_acceptance_wait(trunk, feature_id, record, "verify_original_merge")
                continue
            if not _proven_acceptance(record, trunk):
                if _exact_accepted_observation(record, snapshot, trunk) is None:
                    _set_acceptance_wait(trunk, feature_id, record, "restore_exact_merge_evidence")
                    continue
                # A closed registry flag can precede actual integration.
                record = {**record, "closed": False}
            else:
                identity = _exact_accepted_observation(record, snapshot, trunk)
                if (identity is not None and record.get("completion_receipt")
                        and _completed_direct_review(feature_id, record, merged_board(trunk), trunk,
                                                     observed_target=identity["observed_target_head"])):
                    # An exact replay may refresh the Epic tip or clear an old
                    # publication wait. Never re-run a retired owner's postcheck.
                    if (record.get("acceptance_wait") or record.get("closeout_blocker")
                            or record.get("observed_target_sha") != identity["observed_target_head"]):
                        _update_record(
                            trunk, feature_id, {
                                "acceptance_wait": None, "closeout_blocker": None,
                                "observed_target_sha": identity["observed_target_head"],
                                "accepted_merge_identity": identity,
                            },
                            expected_generation=record.get("current_generation", 0),
                            expected_url=record.get("url"), expected_identity=_completion_identity(record),
                            expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
                        )
                    continue
                if (
                    identity is None
                    or matching_exact_result_receipt(record, snapshot, root=trunk) is None
                    or not _external_review_approval_is_exact(record, snapshot, identity, feature_id, trunk)
                ):
                    _set_acceptance_wait(trunk, feature_id, record, "restore_exact_merge_evidence")
                    continue
        epic_id = _review_target_epic(record)
        if record.get("closed") and epic_id:
            owner = merged_board(trunk).by_id.get(feature_id)
            if owner is None or owner.parent != epic_id:
                _set_acceptance_wait(trunk, feature_id, record, "restore_original_epic_route")
                continue
            entry = get_integration_worktree(trunk, "epic", epic_id)
            anchor = record.get("stack_integration_sha") or record.get("accepted_merge_sha")
            if (
                entry is None or not _git_ancestor(trunk, anchor, head_sha(entry.path))
                or (not record.get("stack_integration_sha") and not _git_ancestor(
                    trunk, identity["observed_target_head"], head_sha(entry.path)
                ))
            ):
                _set_acceptance_wait(trunk, feature_id, record, "verify_epic_integration")
                continue
            # A lifecycle push can advance the observed target after acceptance.
            # Refresh the observed target before the independent postcheck.
            if (not record.get("stack_integration_sha")
                    and identity["observed_target_head"] != record.get("observed_target_sha")):
                if not _accept_current_review_generation(feature_id, record, snapshot, root=trunk):
                    _set_acceptance_wait(trunk, feature_id, record, "restore_exact_merge_evidence")
                    continue
                record = review_record_for_feature(feature_id, root=trunk)
                if record is None:
                    continue
        if record.get("closed") and not epic_id:
            record = {**record, "closed": False}
        try:
            incomplete = record.get("closed") and _closed_review_has_incomplete_target(
                feature_id, record, trunk=trunk
            )
        except SchemaError:
            _set_acceptance_wait(trunk, feature_id, record, "resolve_conflicting_feature_documents")
            continue
        if record.get("closed") and record.get("acceptance_wait"):
            record = _set_acceptance_wait(trunk, feature_id, record, None)
            if record is None:
                continue
        if incomplete:
            # Target lifecycle repair is part of accepting the immutable merge,
            # and must run before stacked-review recovery can short-circuit the
            # sweep for an already accepted generation.
            try:
                effective_record = (
                    {**record, "target_branch": integration_branch("epic", epic_id)}
                    if epic_id
                    else record
                )
                mr = _record_to_mr(effective_record)
            except (GitError, ValueError, KeyError):
                continue
            before = bool(
                epic_id and feature_completed_recorded(feature_id, epic_id, root=trunk)
            )
            if _finalize_merged_review_record(
                feature_id, effective_record, mr, trunk=trunk
            ):
                if (
                    epic_id
                    and not before
                    and feature_completed_recorded(feature_id, epic_id, root=trunk)
                ):
                    finalized.append(feature_id)
            continue
        if (
            not (snapshot and snapshot.get("state") == "merged" and snapshot.get("merge_sha"))
            and _stacked_acceptance(record) is None
            and persist_if_stacked_review_integration_gap(
                feature_id, record, root=trunk, accepted=bool(record.get("closed"))
            )
        ):
            continue
        if record.get("closed"):
            feature = trunk_board.by_id.get(feature_id)
            epic = trunk_board.by_id.get(epic_id) if epic_id else None
            terminal_epic = (
                epic is not None
                and epic.tier == "epic"
                and epic.status == "completed"
                and epic.path.parent.name == "3_completed"
                and not is_trunk_pointer(epic)
            )
            if terminal_epic and feature is None and feature_id in epic.children:
                # Legacy squash merges may retain the completed child document
                # only in its source checkout. The closed review and terminal
                # parent's explicit child list bind that historical copy.
                if source_board is None:
                    source_board = merged_board(trunk)
                feature = source_board.by_id.get(feature_id)
            if (
                terminal_epic
                and feature is not None
                and feature.tier == "feature"
                and feature.parent == epic_id
                and feature.status == "completed"
                and feature.path.parent.name == "3_completed"
            ):
                # This acknowledges an already terminal parent's history; it
                # neither emits completion nor changes lifecycle state. Target
                # repair and stacked integration gaps retain priority above.
                continue
            if epic_id and not feature_completed_recorded(feature_id, epic_id, root=trunk):
                # A local completion move can commit before its push fails.
                # An already synchronized Epic or verified stack has no
                # remaining target publication to replay.
                if record.get("stack_integration_sha") or head_sha(entry.path) == record.get("observed_target_sha"):
                    complete = try_complete_feature(feature_id, root=trunk, review_merged=True)
                    if complete:
                        _record_feature_closeout(feature_id, record, trunk)
                else:
                    complete = _finalize_merged_review_record(
                        feature_id, record, _record_to_mr(record), trunk=trunk
                    )
                if complete:
                    finalized.append(feature_id)
            elif record.get("completion_receipt") != _completion_identity(record):
                _record_feature_closeout(feature_id, record, trunk)
            continue
        if snapshot.get("target_branch", record.get("target_branch")) != record.get("target_branch"):
            owner = merged_board(trunk).by_id.get(feature_id)
            if (
                not owner or not owner.parent
                or not str(record.get("target_branch") or "").startswith("feat/")
                or snapshot.get("target_branch") != integration_branch("epic", owner.parent)
                or snapshot.get("url", record.get("url")) != record.get("url")
                or snapshot.get("source_branch", record.get("source_branch")) != record.get("source_branch")
            ):
                continue
        _observe_review_state(feature_id, record, snapshot, root=trunk)
        if snapshot.get("state") != "merged":
            continue
        record = _merged_review_record(feature_id, record, snapshot, trunk=trunk)
        if snapshot.get("target_branch", record.get("target_branch")) != record.get("target_branch"):
            continue
        from cascade.feature.repair import retire_obsolete_review_request

        retire_obsolete_review_request(feature_id, record, snapshot, root=trunk)
        if not review_callback_is_current(feature_id, record, root=trunk, snapshot=snapshot):
            continue
        _record_forge_acceptance(feature_id, record, snapshot, root=trunk)
        if str(record.get("target_branch") or "").startswith("feat/"):
            feature = merged_board(trunk).by_id.get(feature_id)
            parent_id = feature.parent if feature else None
            before_stack = bool(
                parent_id
                and feature_completed_recorded(feature_id, parent_id, root=trunk)
            )
            predecessor_id = str(record["target_branch"]).removeprefix("feat/")
            if predecessor_id in state and state[predecessor_id].get("closed"):
                predecessor = review_record_for_feature(predecessor_id, root=trunk)
                parent_snapshot = observations.get(predecessor_id)
                if (
                    not predecessor or not parent_snapshot
                    or predecessor != state[predecessor_id]
                    or _exact_accepted_observation(predecessor, parent_snapshot, trunk) is None
                    or matching_exact_result_receipt(predecessor, parent_snapshot, root=trunk) is None
                ):
                    _set_acceptance_wait(trunk, feature_id, record, "verify_stack_predecessor")
                    continue
            if _reconcile_stacked_acceptance(feature_id, record, snapshot, trunk=trunk):
                if (
                    parent_id
                    and not before_stack
                    and feature_completed_recorded(feature_id, parent_id, root=trunk)
                ):
                    finalized.append(feature_id)
            continue
        feature = merged_board(trunk).by_id.get(feature_id)
        if (
            not feature or not feature.parent
            or record.get("target_branch") != integration_branch("epic", feature.parent)
        ):
            continue
        mr = _record_to_mr(record)
        epic_id = _review_target_epic(record)
        before = (
            feature_completed_recorded(feature_id, epic_id, root=trunk)
            if epic_id
            else True
        )
        if _finalize_merged_review_record(
            feature_id, record, mr, trunk=trunk, snapshot=snapshot
        ):
            if (
                epic_id
                and not before
                and feature_completed_recorded(feature_id, epic_id, root=trunk)
            ):
                finalized.append(feature_id)
    return finalized


def _retire_reintroduced_feature_copies(root: Path, record: Mapping[str, object]) -> bool:
    """Undo only redundant active copies that distinguish a forge merge from its validated tree."""
    from cascade.workspace.integration_worktree import invalidate_merged_board

    proof = record.get("exact_candidate_proof") or {}
    candidate = (proof.get("identity") or {}).get("candidate") or {}
    expected = candidate.get("result_tree")
    merge = record.get("accepted_merge_sha")
    if not expected or not merge:
        return False

    def git(*args, env=None):
        return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

    with process_lock:
        tip = head_sha(root)
        if not _git_ancestor(root, merge, tip) or git("rev-parse", f"{merge}^{{tree}}") == expected:
            return False
        directory = root / "docs/features"
        names = git("ls-tree", "-r", "--name-only", "HEAD", "--", "docs/features/2_active").splitlines()
        paths = [root / name for name in names
                 if (root / name).parent == directory / "2_active" and Path(name).match("feat_*.md")
                 and (directory / "3_completed" / Path(name).name).is_file()]
        if not paths:
            return False
        # A scratch index proves the entire result, including all completed
        # documents, before touching any checkout file or its real index.
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
            git("read-tree", merge, env=env)
            git("update-index", "--force-remove", "--", *paths, env=env)
            if git("write-tree", env=env) != expected:
                return False
        copies = paths + [directory / "3_completed" / p.name for p in paths]
        if (head_sha(root) != tip or any(p.is_symlink() for p in copies)
                or git("diff", "--name-only", merge, tip, "--", *copies)
                or git("status", "--porcelain", "--", *copies)):
            return False
        originals = {p: p.read_bytes() for p in paths}
        try:
            for path in paths:
                path.unlink()
            commit_paths(root, paths, "docs: retire duplicate active Features restored by merge")
        except Exception:
            if head_sha(root) == tip:
                for path, data in originals.items():
                    if not path.exists():
                        path.write_bytes(data)
            raise
        finally:
            invalidate_merged_board(locate_trunk(root))
        return True


def _review_target_doc(
    feature_id: str, epic_id: str, root: Path, record: dict[str, object]
) -> WorkDoc:
    from cascade.workspace.integration_worktree import invalidate_merged_board

    with process_lock:
        try:
            return read_doc_in_worktree(feature_id, root)
        except SchemaError as conflict:
            done, active = _repair_merge_documents(feature_id, epic_id, root, record, conflict)
        path = active.meta.path
        original = path.read_bytes()
        path.unlink()
        try:
            commit_paths(root, [path], f"docs: retire stale active copy of {feature_id}")
        except GitSynchronizationError:
            raise
        except Exception:
            path.write_bytes(original)
            raise
        finally:
            invalidate_merged_board(locate_trunk(root))
        return done


def _repair_merge_documents(
    feature_id: str, epic_id: str, root: Path, record: dict[str, object], conflict: SchemaError
) -> tuple[WorkDoc, WorkDoc]:
    # A repair merge can re-add the active path after the Epic moved it.
    # Require both unchanged parent blobs and identical non-lifecycle data.
    merge = str(record.get("accepted_merge_sha") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", merge) or not _git_ancestor(root, merge, head_sha(root)):
        raise conflict
    try:
        done = read_doc_in_worktree(feature_id, root, merge + "^1")
        active = read_doc_in_worktree(feature_id, root, merge + "^2")
        if (done.meta.id != feature_id or done.meta.parent != epic_id
                or done.meta.tier != "feature" or done.meta.status != "completed"
                or done.meta.path.parent.name != "3_completed"
                or active.meta.status != "active" or active.meta.path.parent.name != "2_active"
                or active.meta.path.name != done.meta.path.name
                or replace(active.meta, status="completed", path=done.meta.path) != done.meta
                or active.body != done.body):
            raise conflict
        if str(conflict) != f"duplicate id {feature_id} at {done.meta.path} and {active.meta.path}":
            raise conflict
        if subprocess.run(
            ["git", "diff", "--cached", "--quiet", "HEAD", "--",
             str(done.meta.path), str(active.meta.path)], cwd=root,
        ).returncode:
            raise conflict
        for doc in (done, active):
            path = doc.meta.path
            rel = path.relative_to(root).as_posix()
            original = read_blob(root, doc.sha, rel)
            if path.is_symlink() or path.read_bytes() != original.encode() or read_blob(root, "HEAD", rel) != original:
                raise conflict
        return done, active
    except (BoardError, OSError, ValueError) as exc:
        if exc is conflict:
            raise
        raise conflict from exc


def _closed_review_has_incomplete_target(
    feature_id: str, record: dict[str, object], *, trunk: Path
) -> bool:
    epic_id = _review_target_epic(record)
    entry = get_integration_worktree(trunk, "epic", epic_id) if epic_id else None
    if entry is None or not entry.path.is_dir():
        return False
    try:
        meta = _review_target_doc(feature_id, epic_id, entry.path, record).meta
    except NotFound:
        return False
    return (
        meta.tier == "feature"
        and meta.parent == epic_id
        and meta.path.parent.name in ("1_backlog", "2_active")
    )


def _review_target_epic(record: dict[str, object]) -> str | None:
    target = str(
        record.get("integration_target_branch")
        if record.get("closed") and record.get("integration_target_branch")
        else record.get("target_branch") or ""
    )
    prefix = "epic/"
    if target.startswith(prefix):
        return target.removeprefix(prefix)
    return None


def _merged_review_record(
    feature_id: str,
    record: dict[str, object],
    snapshot: dict[str, object],
    *,
    trunk: Path,
) -> dict[str, object]:
    """Use the forge's accepted base after native retargeting of a stack."""

    live_target = str(snapshot.get("target_branch") or "").strip()
    if (
        not live_target or live_target == record.get("target_branch")
        or not str(record.get("target_branch") or "").startswith("feat/")
    ):
        return record
    if (not _native_route_matches(record, snapshot)
            or not _actual_accepted_merge_identity({**record, "target_branch": live_target}, snapshot, root=trunk)
            or not _native_heads_stable(record, snapshot, trunk)):
        _set_acceptance_wait(trunk, feature_id, record, "refresh_stack_identity")
        return record
    feature = merged_board(trunk).by_id.get(feature_id)
    if (
        feature is not None
        and feature.tier == "feature"
        and feature.parent is not None
        and live_target == integration_branch("epic", feature.parent)
    ):
        current = _update_record(
            trunk, feature_id, {
                "target_branch": live_target,
                "original_target_branch": record.get("original_target_branch") or record.get("target_branch"),
            },
            expected_generation=int(record.get("current_generation") or 0),
            expected_url=record.get("url"),
            expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
            expected_identity={field: record.get(field) for field in (
                "target_branch", "source_branch", "source_head", "target_head", "stacked_acceptance",
                "forge_acceptance", "closed", "accepted_merge_sha",
            )},
        )
        if current is not None:
            _observe_review_state(feature_id, current, snapshot, root=trunk)
            return current
    return record


def _git_ancestor(root: Path, ancestor: object, descendant: object) -> bool:
    if not isinstance(ancestor, str) or not isinstance(descendant, str):
        return False
    if not all(re.fullmatch(r"[0-9a-f]{40}", item) for item in (ancestor, descendant)):
        return False
    try:
        return (
            subprocess.run(
                ["git", "merge-base", "--is-ancestor", ancestor, descendant],
                cwd=root,
                capture_output=True,
                timeout=5,
            ).returncode
            == 0
        )
    except (OSError, subprocess.SubprocessError):
        return False


def _reconcile_stacked_acceptance(
    feature_id: str,
    record: dict[str, object],
    snapshot: dict[str, object],
    *,
    trunk: Path,
) -> bool:
    """Acknowledge a merged child review without confusing it with Epic delivery."""
    from cascade.stacked_dispatch import registered_stack_route

    target = str(record.get("target_branch") or "")
    if not target.startswith("feat/"):
        return False
    merge_sha = snapshot.get("merge_sha")
    source = snapshot.get("source_revision")
    if snapshot.get("state") != "merged":
        _set_acceptance_wait(trunk, feature_id, record, "verify_original_merge")
        return False
    if not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (source, merge_sha)):
        _set_acceptance_wait(trunk, feature_id, record, "verify_stack_merge")
        return False
    if snapshot.get("target_branch") != target:
        _set_acceptance_wait(trunk, feature_id, record, "refresh_stack_identity")
        return False
    feature = merged_board(trunk).by_id.get(feature_id)
    predecessor_id = target.removeprefix("feat/")
    if (
        not feature
        or feature.tier != "feature"
        or not feature.parent
        or not registered_stack_route(feature, predecessor_id, record, root=trunk)
    ):
        _set_acceptance_wait(trunk, feature_id, record, "restore_original_epic_route")
        return False
    predecessor = review_record_for_feature(predecessor_id, root=trunk)
    predecessor_meta = merged_board(trunk).by_id.get(predecessor_id)
    if (
        not predecessor or predecessor.get("source_branch") != target
        or predecessor_meta is None or predecessor_meta.parent != feature.parent
    ):
        _set_acceptance_wait(trunk, feature_id, record, "verify_stack_predecessor")
        return False
    receipt = {
        "url": record.get("url"),
        "target_branch": target,
        "generation": int(record.get("current_generation") or 0),
        "merge_sha": merge_sha,
        "source_revision": source,
    }
    from cascade.workspace.branch_synchronization import stack_objects_current

    # GitHub may delete the intermediate branch before the first poll.
    # A verified forge receipt establishes the parent's source even before
    # local closeout. Final delivery still requires proven parent acceptance.
    parent_receipt = _forge_acceptance(predecessor) or {}
    if (snapshot.get("target_branch_missing") is True
            and snapshot.get("target_revision") is None
            and snapshot.get("accepted_merge_identity") == {
                "available": False, "reason": "accepted_observed_target_head_unavailable",
            }
            and _review_target_epic(predecessor) == feature.parent
            and ((predecessor.get("accepted_source_head") == merge_sha
                  and _proven_acceptance(predecessor, trunk))
                 or (parent_receipt.get("source_revision") == merge_sha
                     and _git_ancestor(trunk, merge_sha, parent_receipt.get("merge_sha"))
                     and _git_ancestor(trunk, parent_receipt.get("merge_sha"),
                                       parent_receipt.get("observed_target_sha"))))):
        snapshot = {**snapshot, "target_revision": merge_sha}
        del snapshot["accepted_merge_identity"]  # Validate the original PR fields below.
    identity = _exact_accepted_observation(record, snapshot, trunk)
    if (
        identity is None or source != record.get("source_head")
        or record.get("stacked_acceptance") not in (None, receipt)
        or (record.get("forge_acceptance") is not None and _forge_acceptance(record) is None)
        or any(snapshot.get(key) != record.get(key) for key in ("url", "source_branch"))
        or snapshot.get("target_revision") != identity["observed_target_head"]
        or not stack_objects_current(trunk, source, merge_sha, identity["observed_target_head"], target)
    ):
        _set_acceptance_wait(trunk, feature_id, record, "verify_stack_merge")
        return False
    if record.get("stacked_acceptance") is None:
        record = _update_record(
            trunk, feature_id, {"stacked_acceptance": receipt},
            expected_generation=receipt["generation"], expected_url=record.get("url"),
            expected_identity={key: record.get(key) for key in (
                "target_branch", "target_head", "source_head", "source_branch", "stacked_acceptance", "closed",
            )},
            expected_evidence_revision=int(record.get("review_evidence_revision") or 0),
        )
        if record is None:
            return False
    if not _proven_acceptance(predecessor, trunk):
        _set_acceptance_wait(trunk, feature_id, record, "verify_stack_predecessor")
        return True

    if (
        matching_exact_result_receipt(record, snapshot, root=trunk) is None
        or not _external_review_approval_is_exact(record, snapshot, identity, feature_id, trunk)
    ):
        _set_acceptance_wait(trunk, feature_id, record, "restore_exact_merge_evidence")
        return False
    epic_branch = integration_branch("epic", feature.parent)
    epic = get_integration_worktree(trunk, "epic", feature.parent)
    if epic is None or not epic.path.is_dir():
        _set_acceptance_wait(trunk, feature_id, record, "verify_epic_integration")
        return False
    epic_head = head_sha(epic.path)
    anchor = merge_sha
    if (_review_target_epic(predecessor) != feature.parent or predecessor.get("acceptance_wait")
            or not _git_ancestor(trunk, predecessor.get("accepted_merge_sha"), epic_head)):
        _set_acceptance_wait(trunk, feature_id, record, "verify_stack_predecessor")
        return False
    if not _git_ancestor(trunk, merge_sha, epic_head):
        # Squash of the parent may omit the child's commit from Epic ancestry.
        # Its exact accepted source must contain the child merge, and the
        # parent's accepted integration commit must be on the Epic line.
        anchor = predecessor.get("stack_integration_sha") or predecessor.get(
            "accepted_merge_sha"
        )
        if not _git_ancestor(
            trunk, merge_sha, predecessor.get("accepted_source_head")
        ) or not _git_ancestor(trunk, anchor, epic_head):
            _set_acceptance_wait(trunk, feature_id, record, "verify_epic_integration")
            return False
    predecessor_merge = predecessor["accepted_merge_sha"]
    if (not stack_objects_current(trunk, predecessor_merge, predecessor_merge, epic_head, epic_branch)
            or head_sha(epic.path) != epic_head
            or not stack_objects_current(trunk, source, merge_sha, identity["observed_target_head"], target)):
        _set_acceptance_wait(trunk, feature_id, record, "refresh_stack_heads")
        return False
    if (review_record_for_feature(feature_id, root=trunk) != record
            or review_record_for_feature(predecessor_id, root=trunk) != predecessor):
        _set_acceptance_wait(trunk, feature_id, record, "refresh_stack_heads")
        return False
    # Keep the original review URL/base immutable; only the local completion
    # operation targets the Epic. No second PR or unreviewed merge is created.
    if record.get("closed") and record.get("stack_integration_sha") and (
        record.get("integration_target_branch") != epic_branch
        or record.get("stack_integration_sha") != anchor
    ):
        _set_acceptance_wait(trunk, feature_id, record, "verify_epic_integration")
        return False
    if not _accept_current_review_generation(
        feature_id,
        record,
        snapshot,
        root=trunk,
        integration_target=epic_branch,
        integration_sha=anchor,
    ):
        return False
    accepted = review_record_for_feature(feature_id, root=trunk)
    if (not accepted or accepted.get("stacked_acceptance") != receipt
            or accepted.get("integration_target_branch") != epic_branch
            or accepted.get("stack_integration_sha") != anchor
            or not _proven_acceptance(accepted, trunk)):
        return False
    if (record.get("closed") and feature.status == "completed"
            and record.get("completion_receipt") == _completion_identity(accepted)):
        _record_feature_closeout(feature_id, accepted, trunk)
        return True
    integrated = {**accepted, "target_branch": epic_branch}
    _finalize_merged_review_record(feature_id, accepted, _record_to_mr(integrated), trunk=trunk)
    return True


def _finalize_merged_review_record(
    feature_id: str,
    record: dict[str, object],
    mr: MergeRequest,
    *,
    trunk: Path,
    snapshot: dict[str, object] | None = None,
) -> bool:
    from cascade.boss.rollup import try_complete_feature

    if snapshot is not None:
        owner = merged_board(trunk).by_id.get(feature_id)
        if (
            owner is None or not owner.parent
            or mr.target_branch != integration_branch("epic", owner.parent)
            or _exact_accepted_observation(record, snapshot, trunk) is None
        ):
            return False
    try:
        landed = _sync_merged_target(trunk, mr)
        if snapshot is not None and (
            not _git_ancestor(trunk, snapshot.get("merge_sha"), snapshot.get("target_revision"))
            or not _git_ancestor(trunk, snapshot.get("target_revision"), landed)
        ):
            return False
        if snapshot is not None and not _accept_current_review_generation(
            feature_id, record, snapshot, root=trunk
        ):
            return False
        if snapshot is not None:
            # Acceptance just persisted the merge pin used by target replay.
            record = {**record, "accepted_merge_sha": snapshot["merge_sha"]}
            entry = get_integration_worktree(trunk, "epic", owner.parent)
            if entry is not None:
                _retire_reintroduced_feature_copies(entry.path, record)
        from cascade.feature.repair import latest_feature_repair_records
        from cascade.watchdog.incident_postcheck import reconcile_open_review_repair

        repair = latest_feature_repair_records([feature_id], root=trunk).get(feature_id)
        requires_postcheck = bool(record.get("external_source_observations")) or (
            repair is not None
            and not str(repair.get("phase") or "").startswith(
                ("refused", "blocked", "superseded")
            )
        )
        if requires_postcheck:
            postcheck = reconcile_open_review_repair(feature_id, root=trunk)
            if postcheck.get("verified") is not True:
                _update_record(trunk, feature_id, {"closeout_blocker": {
                    "code": postcheck.get("reason") or "repair_verification_pending",
                    "message": "Merged; independent repair verification is pending",
                }})
                return False
        if record.get("stack_integration_sha"):
            # Only the canonical lifecycle owner can supply terminal evidence.
            epic_id = _review_target_epic(record)
            entry = get_integration_worktree(trunk, "epic", epic_id) if epic_id else None
            try:
                meta = _review_target_doc(feature_id, epic_id, entry.path, record).meta if entry else None
            except NotFound:
                meta = None
            # The Feature may have committed its completion move only after
            # publishing. Carry that exact lifecycle change onto the Epic.
            if (entry and meta and meta.status == "active" and meta.parent == epic_id
                    and _stack_completion_matches(trunk, entry.path, meta, record, mr.target_branch)):
                _close_merged_feature_on_target(feature_id, record, trunk=trunk)
                push_branch(entry.path, mr.target_branch)
                meta = _review_target_doc(feature_id, epic_id, entry.path, record).meta
            if (not meta or meta.tier != "feature" or meta.parent != epic_id
                    or meta.status != "completed" or meta.path.parent.name != "3_completed"):
                _set_acceptance_wait(trunk, feature_id, record, "complete_canonical_feature")
                return False
        else:
            epic_root = _close_merged_feature_on_target(feature_id, record, trunk=trunk)
            # Direct review closeout owns publication of the terminal document.
            push_branch(epic_root, mr.target_branch)
        complete = try_complete_feature(
            feature_id,
            root=trunk,
            review_merged=True,
            review_generation=int(record.get("current_generation") or 0),
            stacked_review=record if record.get("stack_integration_sha") else None,
        )
        if not complete:
            from cascade.lifecycle_review_gate import require_lifecycle_review_gate
            from cascade.workspace.architecture_review import ArchitectureProposalError

            blocker = {
                "code": "closeout_pending",
                "message": "Merged; lifecycle closeout is pending",
            }
            try:
                require_lifecycle_review_gate(feature_id, "closeout", root=trunk)
            except ArchitectureProposalError as exc:
                blocker = {"code": exc.code, "message": str(exc)}
            _update_record(trunk, feature_id, {"closeout_blocker": blocker})
        else:
            _record_feature_closeout(feature_id, record, trunk)
        return complete
    except (BoardError, OSError) as exc:
        _LOG.warning("could not finalize merged review for %s: %s", feature_id, exc)
        return False


def _stack_completion_matches(
    trunk: Path, epic: Path, meta: WorkMeta, record: Mapping[str, object], branch: str,
) -> bool:
    """Only mirror the published card's exact, locally committed completion move."""
    source = get_integration_worktree(trunk, "feature", meta.id)
    published = record.get("accepted_source_head")
    if not source or not isinstance(published, str) or not _completion_delta(
        trunk, meta.id, published, head_sha(source.path), branch,
    ):
        return False
    try:
        return subprocess.run(
            ["git", "diff", "--quiet", published, "HEAD", "--", meta.path.relative_to(epic).as_posix()],
            cwd=epic, timeout=5,
        ).returncode == 0
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def _close_merged_feature_on_target(
    feature_id: str, record: dict[str, object], *, trunk: Path
) -> Path:
    """Persist completion on the epic line after its accepted review merge.

    The source feature doc is moved locally after initial MR publication. That
    local lifecycle commit is not part of the forge merge, so the accepted epic
    tree can still contain the active copy. Complete that copy before recording
    the review as closed or releasing dependent Features.
    """

    epic_id = _review_target_epic(record)
    entry = get_integration_worktree(trunk, "epic", epic_id) if epic_id else None
    if entry is None or not entry.path.is_dir():
        raise GitError(f"epic worktree missing for merged feature {feature_id}")
    doc = _review_target_doc(feature_id, epic_id, entry.path, record)
    if doc.meta.tier != "feature" or doc.meta.parent != epic_id:
        raise GitError(f"merged feature target mismatch: {feature_id}")
    if doc.meta.status == "completed" and doc.meta.path.parent.name == "3_completed":
        return entry.path
    if (doc.meta.status, doc.meta.path.parent.name) not in (
        ("backlog", "1_backlog"),
        ("active", "2_active"),
    ):
        raise GitError(f"merged feature is not open on epic branch: {feature_id}")
    previous_path = doc.meta.path
    doc.meta.status = "completed"
    doc.meta.path = (
        entry.path / "docs/features/3_completed" / previous_path.name
    ).resolve()
    save_doc(doc, previous_path=previous_path, root=entry.path)
    return entry.path


def review_poll_state(record: Mapping[str, object]) -> str:
    """The forge can mark a PR terminal while the merge commit is still testing."""
    health = record.get("review_health") or {}
    if record.get("kind") == "epic_close" and (record.get("post_merge_ci") or {}).get("state") == "pending":
        return "pending"
    if health.get("reason") == "merged" and not record.get("closed") and record.get("stage") != "completed":
        return "pending"
    return str(health.get("state") or "")


def review_poll_interval(
    root: Path, configured: float, *, records: Mapping[str, dict[str, object]] | None = None,
    state: str = "",
) -> float:
    """Use the same cadence for scheduling, freshness and operator projections."""
    if records is None:
        records = _load(locate_trunk(root))
    github = [row for row in records.values() if isinstance(row, dict) and
              (row.get("forge") == "github" or "github.com/" in str(row.get("url")))]
    if not github:
        return configured
    live = sum(not row.get("closed") and row.get("stage") != "completed" for row in github)
    # Leave room for the two rotating post-merge slots on large boards.
    interval = 1800 if state in {"green", "approval_only_wait", "terminal"} else (
        600 if state == "transient_outage" else 300
    )
    return max(configured, interval, 15 * (live + 2))


def poll_feature_reviews(root: Path, review_ids: set[str] | None = None) -> ReviewObservations:
    """Deliver comments and return the open snapshots for this sweep only."""
    observed = {}
    trunk = locate_trunk(root)
    state = _load(trunk)
    from cascade.stacked_review_recovery import (
        persist_if_stacked_review_integration_gap,
    )

    for feature_id, record in list(state.items()):
        if review_ids is not None and feature_id not in review_ids:
            continue
        if record.get("closed") or record.get("kind") == "epic_close":
            continue
        try:
            mr = _record_to_mr(record)
            snapshot = merge_request_snapshot(trunk, mr)
        except (GitError, OSError, ValueError, KeyError):
            continue
        _observe_review_state(feature_id, record, snapshot, root=trunk)
        seen = {str(item) for item in record.get("seen_comments", [])}
        for row in snapshot.get("comments", []):
            if not isinstance(row, dict):
                continue
            comment_id = str(
                row.get("id") or row.get("databaseId") or row.get("created_at") or ""
            )
            body = str(row.get("body") or row.get("note") or "").strip()
            author_raw = row.get("author") or row.get("user") or {}
            author = (
                str(author_raw.get("login") or author_raw.get("username") or "reviewer")
                if isinstance(author_raw, dict)
                else str(author_raw)
            )
            if not comment_id or comment_id in seen or not body:
                continue
            seen.add(comment_id)
            if "<!-- cascade-agent-reply -->" in body:
                continue
            append_event(
                feature_id,
                Event(
                    type="MergeRequestComment",
                    ts=datetime.now(timezone.utc),
                    payload={
                        "feature_id": feature_id,
                        "comment_id": comment_id,
                        "author": author,
                        "body": body,
                        "merge_request_url": mr.url,
                        "instruction": "Assess holistically, mint fixer tasks when code changes are needed, and reply through reply_merge_request_comment.",
                    },
                    dest=feature_id,
                ),
                root=trunk,
            )
        # Persist deliveries before any later publication/finalization failure.
        # Merge with the latest record so parallel reviews cannot be reopened.
        if seen != set(record.get("seen_comments", [])):
            _update_record(trunk, feature_id, {"seen_comments": sorted(seen)})
        if snapshot.get("state") == "merged":
            from cascade.feature.repair import retire_obsolete_review_request

            record = _merged_review_record(feature_id, record, snapshot, trunk=trunk)
            retire_obsolete_review_request(feature_id, record, snapshot, root=trunk)
            if not review_callback_is_current(
                feature_id, record, root=trunk, snapshot=snapshot
            ):
                continue
            _record_forge_acceptance(feature_id, record, snapshot, root=trunk)
            if str(record.get("target_branch") or "").startswith("feat/"):
                if not _reconcile_stacked_acceptance(feature_id, record, snapshot, trunk=trunk):
                    persist_if_stacked_review_integration_gap(
                        feature_id, record, root=trunk, accepted=True
                    )
                continue
            mr = _record_to_mr(record)
            if persist_if_stacked_review_integration_gap(
                feature_id, record, root=trunk, accepted=True
            ):
                continue
            if not _finalize_merged_review_record(
                feature_id, record, mr, trunk=trunk, snapshot=snapshot
            ):
                # Do not acknowledge completion until the local epic worktree
                # contains the exact tree accepted by the forge.
                continue
        elif snapshot.get("state") in {"open", "opened"}:
            current = review_record_for_feature(feature_id, root=trunk)
            if current is None or current.get("closed"):
                continue
            if all(current.get(key) == record.get(key) for key in (
                "current_generation", "url", "source_branch", "target_branch", "source_head", "target_head",
            )):
                observed[feature_id] = (current, snapshot)
            from cascade.feature.repair import reconcile_feature_repair_delivery

            repair = reconcile_feature_repair_delivery(feature_id, root=trunk)
            if repair and repair.get("repair_route") == "open_review":
                # The generic refresh must never publish a corrected source
                # under the old review generation. The scoped publisher owns
                # exact validation, source lease, and the generation receipt.
                from cascade.workspace.kickoff import graph_turn_owner_is_live

                if current.get("exact_candidate_proof"):
                    from cascade.feature.repair import mark_feature_repair_publication

                    mark_feature_repair_publication(feature_id, current, snapshot, root=trunk)
                if (
                    _scoped_repair_publication_pending(current, repair)
                    and not graph_turn_owner_is_live(feature_id)
                ):
                    try:
                        ensure_feature_review(feature_id, root=trunk)
                    except GitError as exc:
                        _LOG.info("scoped Feature review %s publication waiting: %s", feature_id, exc)
                continue
            entry = get_integration_worktree(trunk, "feature", feature_id)
            if entry is not None:
                try:
                    from cascade.feature.publication import adopt_feature_publication, prepare_feature_publication, push_candidate

                    if snapshot.get("source_revision") and head_sha(entry.path) == snapshot["source_revision"]:
                        continue
                    publication = prepare_feature_publication(feature_id, root=trunk)
                    push_candidate(entry.path, feature_id, mr.source_branch, publication, push_branch)
                    adopt_feature_publication(entry.path, feature_id, publication)
                except GitError:
                    # Fail closed: never publish checkpoint/merge noise after the
                    # initial review was opened.
                    continue

    return observed


def _sync_merged_target(trunk: Path, mr: MergeRequest) -> str:
    prefix = "epic/"
    if not mr.target_branch.startswith(prefix):
        raise GitError(f"unexpected feature review target: {mr.target_branch}")
    epic_id = mr.target_branch.removeprefix(prefix)
    entry = get_integration_worktree(trunk, "epic", epic_id)
    if entry is None or not entry.path.is_dir():
        raise GitError(f"epic worktree missing: {epic_id}")
    return fast_forward_branch(entry.path, mr.target_branch)


def reply_feature_review(feature_id: str, body: str, *, root: Path) -> str:
    state = _load(locate_trunk(root))
    record = state.get(feature_id)
    if record is None:
        raise NotFound(f"no merge request for {feature_id}")
    mr = _record_to_mr(record)
    reply_to_merge_request(
        locate_trunk(root),
        mr.url,
        body.rstrip() + "\n\n<!-- cascade-agent-reply -->",
    )
    return mr.url


def _record_to_mr(record: dict[str, object]) -> MergeRequest:
    return MergeRequest(
        url=str(record["url"]),
        number=str(record["number"]) if record.get("number") is not None else None,
        forge=str(record["forge"]),  # type: ignore[arg-type]
        source_branch=str(record["source_branch"]),
        target_branch=str(record["target_branch"]),
        draft=bool(record.get("draft", True)),
    )


def _native_route_matches(record: Mapping[str, object], snapshot: Mapping[str, object]) -> bool:
    """A base change cannot transfer an existing acceptance to another route."""
    if snapshot.get("state") not in ("open", "opened", "merged"):
        return False
    if snapshot.get("observation_prerequisite") and not (
        snapshot.get("state") == "open"
        and snapshot["observation_prerequisite"] == "github_base_revision_mismatch"
    ):
        return False
    if any(record.get(key) for key in ("closed", "stacked_acceptance", "forge_acceptance", "accepted_merge_sha")):
        return False
    identity = snapshot.get("review_identity", {})
    if not isinstance(identity, Mapping) or any(
        item.get(key, record.get(key)) != record.get(key)
        for item in (identity, snapshot) for key in ("url", "number", "forge", "source_branch")
    ):
        return False
    # The adapter records the requested route in review_identity. During
    # a native move only the top-level target reflects the live PR base.
    if identity.get("target_branch", snapshot.get("target_branch")) not in (
        record.get("target_branch"), snapshot.get("target_branch")
    ):
        return False
    if record.get("source_head"):
        return (
            all(re.fullmatch(r"[0-9a-f]{40}", str(snapshot.get(field) or ""))
                for field in ("source_revision", "target_revision"))
            and snapshot.get("source_revision") == record["source_head"]
            and snapshot.get("url") == record.get("url")
            and snapshot.get("source_branch") == record.get("source_branch")
        )
    return False


def _native_heads_stable(
    record: dict[str, object], snapshot: dict[str, object], trunk: Path,
) -> bool:
    refreshed = _read_merge_observation(trunk, record)
    return bool(refreshed and _native_route_matches(record, refreshed) and all(
        refreshed.get(field) == snapshot.get(field)
        for field in ("state", "source_revision", "target_branch", "target_revision", "merge_sha")
    ))


def live_merge_request_target_branch(
    record: dict[str, object], *, root: Path, observation: dict[str, object] | None = None,
) -> str | None:
    snapshot = _read_merge_observation(locate_trunk(root), record)
    if not snapshot or not _native_route_matches(record, snapshot):
        return None
    if observation is not None:
        observation.update(snapshot)
    return str(snapshot.get("target_branch") or "").strip() or None


def persist_review_target_branch(
    feature_id: str, target_branch: str, *, root: Path, expected: dict[str, object], observed: dict[str, object],
) -> bool:
    """Fence a native move against a concurrent registry or forge change."""
    if observed.get("target_branch") != target_branch or not _native_heads_stable(expected, observed, root):
        return False
    return _update_record(
        root, feature_id, {
            "target_branch": target_branch,
            "original_target_branch": expected.get("original_target_branch") or expected.get("target_branch"),
        },
        expected_generation=int(expected.get("current_generation") or 0),
        expected_url=expected.get("url"),
        expected_evidence_revision=int(expected.get("review_evidence_revision") or 0),
        expected_identity={key: expected.get(key) for key in (
            "target_branch", "source_branch", "source_head", "target_head", "closed",
            "stacked_acceptance", "forge_acceptance", "accepted_merge_sha",
        )},
    ) is not None


def persist_stacked_reconciliation_review(
    feature_id: str,
    mr: MergeRequest,
    *,
    action_id: str,
    originating_review: dict[str, object],
    root: Path,
) -> dict[str, object]:
    """Replace a stranded stacked-review record with its Epic-targeted review.

    A review registry has one current review per Feature.  Keep the accepted
    predecessor-targeted review as explicit provenance while making the new
    Epic-targeted review the one that the normal poller can reconcile.
    """

    trunk = locate_trunk(root)
    provenance = dict(originating_review)
    reconciliation = {
        "action_id": action_id,
        "originating_review": provenance,
    }
    current = review_record_for_feature(feature_id, root=trunk)
    if current is not None:
        prior = current.get("stacked_reconciliation")
        if isinstance(prior, dict) and prior.get("action_id") not in (None, action_id):
            raise GitError(
                f"{feature_id} already has a different stacked reconciliation"
            )
        if (
            current.get("url") == mr.url
            and current.get("target_branch") == mr.target_branch
        ):
            return current
    record = _update_record(
        trunk,
        feature_id,
        {
            "url": mr.url,
            "number": mr.number,
            "forge": mr.forge,
            "source_branch": mr.source_branch,
            "target_branch": mr.target_branch,
            "draft": mr.draft,
            "closed": False,
            "seen_comments": [],
            "toast_notified": False,
            "stacked_reconciliation": reconciliation,
            "observed_review_state": None,
            "forge_acceptance": None,
            "stacked_acceptance": None,
            "integration_target_branch": None,
            "stack_integration_sha": None,
        },
        create=True,
    )
    assert record is not None
    return record


def _merge_identity(owner: str, record: Mapping[str, object]) -> dict[str, object]:
    return {"work_id": owner, **{key: record.get(key) for key in (
        "forge", "url", "number", "source_branch", "source_head",
        "target_branch", "target_head", "current_generation",
    )}}


def _merge_token(identity: dict, record: dict) -> str:
    return material_generation({"identity": identity, "revision": review_recheck_token(record)})


def _merge_path(root: Path, identity: dict[str, object]) -> Path:
    return _state_path(root).parent / "merge-attempts" / (material_generation(identity) + ".json")


def _merge_attempt(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _merge_result(identity: dict, disposition: str, reason: str) -> dict:
    return {**identity, "disposition": disposition, "reason": reason}


def persist_merge_attempt(root: Path, identity: dict, result: dict, *, expected: dict | None = None) -> dict | None:
    """Compare under the registry lock. Keep attempt receipts independent of publication writes."""
    from cascade.board.store import _atomic_write_text

    path = _merge_path(root, identity)
    with _registry_write_lock(root):
        current = _load(root).get(identity["work_id"])
        if not current or _merge_identity(identity["work_id"], current) != identity:
            return _merge_result(identity, "changed", "refresh_review")
        prior = _merge_attempt(path)
        if expected is not None and current != expected:
            return _merge_result(identity, "changed", "refresh_review")
        if prior:
            if expected is not None or prior["disposition"] not in ("queued", "uncertain"):
                return prior
            if prior["disposition"] == "queued" and result["disposition"] == "uncertain":
                return prior
        _atomic_write_text(path, json.dumps(result))
        return None if expected is not None else result


def _observe_merge_attempt(root: Path, owner: str, record: dict, accepted: dict) -> None:
    """Reuse verified host facts from periodic or manual Recheck without a mutation."""
    identity = _merge_identity(owner, record)
    if (not _merge_path(root, identity).exists()
            or any(accepted.get(field) != identity[key] for field, key in (
                ("review_url", "url"), ("source_revision", "source_head"),
                ("source_branch", "source_branch"), ("target_branch", "target_branch")))
            or not re.fullmatch(r"[0-9a-f]{40}", str(accepted.get("merge_sha")))):
        return
    result = _merge_result(identity, "confirmed", "await_controller_reconciliation")
    result["merge_sha"] = accepted["merge_sha"]
    persist_merge_attempt(root, identity, result)


def request_review_merge(root: Path, owner: str, token: str) -> dict:
    from cascade import tracking
    from cascade.workspace.integration_worktree import merged_board_readonly

    root = locate_trunk(root)
    record = _load(root).get(owner)
    if not record:
        return {"work_id": owner, "disposition": "changed", "reason": "refresh_review"}
    identity = _merge_identity(owner, record)
    if not all(isinstance(record.get(key), str) and 0 < len(record[key]) <= limit
               for key, limit in (("url", 512), ("source_branch", 256), ("target_branch", 256), ("forge", 10))):
        return {"work_id": owner, "disposition": "refused", "reason": "verify_registration"}
    mr = _record_to_mr({**record, "draft": record.get("draft", False)})
    if not tracking.guarded_review_route(root, mr):
        return {"work_id": owner, "disposition": "refused", "reason": "verify_origin"}
    changed = _merge_result(identity, "changed", "refresh_review")
    if token != _merge_token(identity, record):
        return changed
    path = _merge_path(root, identity)
    prior = _merge_attempt(path)
    adapter = tracking.conditional_merge_adapter(mr.forge)
    if prior and (prior["disposition"] not in ("uncertain", "queued") or not adapter):
        return prior
    if not prior:
        from cascade.feature.repair import latest_feature_repair_records

        board = merged_board_readonly(root)
        meta = board.by_id.get(owner)
        epic = record.get("kind") == "epic_close"
        refused = _merge_result(identity, "refused", "check_delivery_prerequisites")
        if (not meta or meta.tier != ("epic" if epic else "feature")
                or meta.status != "completed" or mr.draft or record.get("closed")
                or record.get("stage") == "completed" or record.get("acceptance_wait")
                or record.get("accepted_merge_sha") or _stacked_acceptance(record) or _forge_acceptance(record)
                or not all(_delivery_sha(record.get(key)) for key in ("source_head", "target_head"))):
            return refused
        if epic:
            if (record.get("blocker") or record.get("stage") != "implementation_review_pending"
                    or epic_has_pending_feature_review(owner, root=root)):
                return refused
        else:
            repair = latest_feature_repair_records([owner], root=root).get(owner)
            delivery = _delivery_projection(owner, trunk=root, board=board, reviews={owner: record},
                                            repair=repair, reviews_enabled=True)
            if delivery["phase"] != "review_pending":
                return refused
        try:
            snapshot = tracking.reconcile_review_observation(
                tracking.merge_request_snapshot(root, mr), record
            )
        except (GitError, ValueError, OSError, subprocess.SubprocessError):
            return _merge_result(identity, "refused", "refresh_host_observation")
        if any(snapshot.get(key) != record.get(field) for key, field in (
            ("url", "url"), ("source_branch", "source_branch"), ("target_branch", "target_branch"),
            ("source_revision", "source_head"), ("target_revision", "target_head"),
        )):
            for key, field in (("source_revision", "source_head"), ("target_revision", "target_head"),
                               ("target_branch", "target_branch"), ("source_branch", "source_branch")):
                changed[field] = _bounded_text(snapshot.get(key), limit=256)
            return changed
        if (snapshot.get("state") not in ("open", "opened") or snapshot.get("draft") is not False
                or snapshot.get("observation_prerequisite")
                or snapshot.get("mergeability") != "mergeable"
                or (snapshot.get("review_health") or tracking._review_health(snapshot)).get("state") != "green"
                or matching_exact_result_receipt(record, snapshot, root=root) is None):
            return _merge_result(identity, "refused", "resolve_checks_and_reviews")
        if not adapter:
            return _merge_result(identity, "unsupported", "open_host_review_destination_guard_unavailable")
        pending = _merge_result(identity, "uncertain", "observe_host_review")
        # Only the caller that created the claim may issue the mutation.
        existing = persist_merge_attempt(root, identity, pending, expected=record)
        if existing:
            return existing
    try:
        disposition, sha = tracking.submit_guarded_merge(adapter, identity, observe=bool(prior))
    except (OSError, ValueError, subprocess.SubprocessError):
        disposition, sha = "uncertain", None
    reasons = {
        "confirmed": "await_controller_reconciliation", "queued": "await_host_merge",
        "uncertain": "observe_host_review", "changed": "refresh_review",
        "refused": "check_host_policy", "unsupported": "open_host_review_destination_guard_unavailable",
    }
    result = _merge_result(identity, disposition, reasons[disposition])
    if sha:
        result["merge_sha"] = sha
    saved = persist_merge_attempt(root, identity, result)
    if record.get("kind") == "epic_close" and saved and saved["disposition"] == "confirmed":
        from cascade.automation import wake_selected_review

        # A guarded confirmation covers this exact registered route and pair.
        # Queued and uncertain attempts remain with the ordinary monitor.
        wake_selected_review(root, owner, record, {
            "state": "merged", "url": mr.url, "source_branch": mr.source_branch,
            "target_branch": mr.target_branch, "source_revision": record["source_head"],
            "merge_sha": saved.get("merge_sha"),
        })
    return saved
