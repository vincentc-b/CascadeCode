"""Sole path to roster model turns (feat_014 kickoff gates)."""

from __future__ import annotations

import contextvars
import logging
import queue
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from cascade.board_changes import board_changed
from cascade.agent.errors import TurnCancelledForDrain
from cascade.board.context import resolve_root
from cascade.board.errors import NotFound
from cascade.board.store import read_doc
from cascade.board.types import WorkMeta
from cascade.watchdog.queue_cursor import queue_byte_size, resolve_last_queue_offset
from cascade.workspace.drain import is_draining
from cascade.workspace.types import KickoffReason

_log = logging.getLogger(__name__)

_model_turn_authorized: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "_model_turn_authorized",
    default=False,
)
_defer_turns: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "_defer_turns",
    default=False,
)

_default_root: Path | None = None

_COMMENT_KICKOFF_CONTENT_CAP = 2000
_COMMENT_KICKOFF_SIDECAR_NOTE = (
    "\n(Full text in the comment sidecar; use read_doc and thread comments.)"
)
_COMMENT_QUEUE_TYPES = frozenset({"CommentPosted", "CommentReplied", "CommentResolved"})
_graph_locks: dict[str, threading.RLock] = {}
_graph_queues: dict[str, "queue.Queue[Callable[[], None]]"] = {}
_pending_queue_delivery: set[str] = set()
_planning_handoffs: set[tuple[Path, str]] = set()
_failed_queue_delivery: dict[tuple[Path, str], tuple[str, str | None, int, float]] = {}
_registry_lock = threading.Lock()


def model_turn_authorized() -> bool:
    """True while ``kickoff_turn`` is executing a roster model invocation."""

    return _model_turn_authorized.get()


def install_kickoff(root: Path) -> None:
    """Remember repo root for kickoff calls that omit ``reason.root``."""

    global _default_root
    _default_root = Path(root).resolve()


def kickoff_turn(reason: KickoffReason) -> None:
    """Run or enqueue one serialized roster model turn for an authorized edge."""

    repo = resolve_root(reason.root or _default_root)
    if _defer_turns.get():
        _submit_background(reason.work_id, lambda: _run_background_kickoff(reason, repo))
        return
    _run_kickoff(reason, repo)


@contextmanager
def deferred_kickoffs() -> Iterator[None]:
    """Queue kickoff turns in the background while an HTTP request is active."""

    token = _defer_turns.set(True)
    try:
        yield
    finally:
        _defer_turns.reset(token)


def clear_kickoff_delivery_state() -> None:
    """Reset per-graph delivery dedupe (tests only)."""

    with _registry_lock:
        _pending_queue_delivery.clear()
        _planning_handoffs.clear()
        _failed_queue_delivery.clear()


def reset_kickoff_test_state() -> None:
    """Clear deferred-kickoff context leakage between tests."""

    _defer_turns.set(False)
    clear_kickoff_delivery_state()
    with _registry_lock:
        _graph_locks.clear()


def wait_for_background_kickoffs(timeout: float = 30.0) -> bool:
    """Wait until every queued background turn has finished."""

    deadline = time.monotonic() + timeout
    with _registry_lock:
        queues = list(_graph_queues.values())
    for pending in queues:
        while pending.unfinished_tasks:
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
    return True


def graph_turn_owner_is_live(work_id: str) -> bool:
    """Return process-local proof that a graph turn currently owns ``work_id``.

    A durable LangGraph ``next`` node survives a process crash, so it is not by
    itself proof of a live (possibly slow) owner. The lifecycle gate also
    sees the calling thread's own turn, which can reacquire its graph RLock.
    """
    from cascade.epic.lifecycle_gate import lifecycle_gate

    if not lifecycle_gate().turns_quiesced(work_id):
        return True
    with _registry_lock:
        pending = _graph_queues.get(work_id)
        if pending is not None and pending.unfinished_tasks:
            return True
        lock = _graph_locks.get(work_id)
    if lock is None:
        return False
    acquired = lock.acquire(blocking=False)
    if acquired:
        lock.release()
        return False
    return True


def live_graph_owners() -> tuple[str, ...]:
    """Snapshot process-local activity for board invalidation without opening graphs."""
    with _registry_lock:
        known = set(_graph_locks) | set(_graph_queues)
    return tuple(sorted(work_id for work_id in known if graph_turn_owner_is_live(work_id)))


def _graph_lock(work_id: str) -> threading.RLock:
    with _registry_lock:
        lock = _graph_locks.get(work_id)
        if lock is None:
            lock = threading.RLock()
            _graph_locks[work_id] = lock
        return lock


def submit_dependency_planning(reason: KickoffReason, receipt: Path) -> str:
    """Keep volatile deliveries replayable until the graph accepts the turn."""
    repo = resolve_root(reason.root or _default_root)
    if _defer_turns.get():
        accepted = _submit_background(
            reason.work_id, lambda: _run_background_kickoff(reason, repo, receipt)
        )
        return "queued" if accepted else "retry_required"
    _run_kickoff(reason, repo, receipt)
    return "submitted" if receipt.exists() else "retry_required"


def _run_kickoff(
    reason: KickoffReason, repo: Path, receipt: Path | None = None
) -> None:
    from cascade.epic.lifecycle_gate import LifecycleTurnRejected, lifecycle_gate

    # The lifecycle gate is checked before any graph turn can create or commit
    # active work.  A return transition keeps this admission closed through its
    # locked eligibility recheck.
    try:
        with lifecycle_gate().turn(reason.work_id), _graph_lock(reason.work_id):
            board_changed()
            from cascade.epic.return_graph import holds_turn
            if receipt is not None and receipt.exists():
                return
            if holds_turn(reason.work_id, root=repo):
                return
            token = _model_turn_authorized.set(True)
            try:
                from cascade.recovery_progress.live import live_observation

                observation_identity = {
                    "graph_id": reason.work_id,
                    "action_id": reason.action_id,
                    "action_generation": reason.action_generation,
                    "attempt_number": reason.attempt_number,
                    "claim_id": reason.claim_id,
                    "claim_expires_at": reason.claim_expires_at,
                }
                with live_observation("invocation", **observation_identity):
                    turn_handed_off = _kickoff_turn(reason, repo)
                if turn_handed_off and receipt is not None:
                    receipt.touch()
                if (
                    turn_handed_off
                    and reason.continuation_receipt_id is not None
                    and reason.continuation_handoff_id is not None
                ):
                    from cascade.provider_recovery_receipt import (
                        update_continuation_receipt,
                    )

                    update_continuation_receipt(
                        reason.continuation_receipt_id,
                        "completed",
                        root=repo,
                        handoff_id=reason.continuation_handoff_id,
                        evidence={
                            "retry_outcome": {"ok": True, "reason": None},
                            "turn_handoff": {
                                "work_id": reason.work_id,
                                "kind": reason.kind,
                                "recorded_at": time.time(),
                            }
                        },
                    )
            finally:
                _model_turn_authorized.reset(token)
    except LifecycleTurnRejected:
        _log.info("rejecting kickoff while lifecycle transition quiesces %s", reason.work_id)
    finally:
        board_changed()


def _submit_background(work_id: str, job: Callable[[], None]) -> bool:
    if is_draining():
        _log.info(
            "dropping background kickoff job for %s (worker draining)",
            work_id,
        )
        return False
    with _registry_lock:
        pending = _graph_queues.get(work_id)
        if pending is None:
            pending = queue.Queue()
            _graph_queues[work_id] = pending
            threading.Thread(
                target=_drain_background,
                args=(work_id, pending),
                name=f"kickoff-{work_id}",
                daemon=True,
            ).start()
    pending.put(job)
    board_changed()
    return True


def _drain_background(work_id: str, pending: "queue.Queue[Callable[[], None]]") -> None:
    while True:
        job = pending.get()
        try:
            if is_draining():
                _log.info(
                    "dropping background kickoff job for %s (worker draining)",
                    work_id,
                )
            else:
                job()
        except Exception:
            _log.exception("background kickoff job crashed for %s", work_id)
        finally:
            pending.task_done()
            board_changed()


def _run_background_kickoff(
    reason: KickoffReason, repo: Path, receipt: Path | None = None
) -> None:
    from cascade.workspace.supervisor_readiness import (
        note_recovery_turn_finished,
        note_recovery_turn_started,
    )

    note_recovery_turn_started(reason.work_id)
    try:
        if receipt is None:
            _run_kickoff(reason, repo)
        else:
            _run_kickoff(reason, repo, receipt)
    except TurnCancelledForDrain:
        _log.info(
            "background kickoff turn cancelled for drain work_id=%s",
            reason.work_id,
        )
    except Exception as exc:
        _log.exception("background kickoff turn failed for %s", reason.work_id)
        _report_background_failure(reason.work_id, exc, repo)
    finally:
        note_recovery_turn_finished(reason.work_id)


def _report_background_failure(work_id: str, exc: Exception, repo: Path) -> None:
    from cascade.workspace.supervisor_readiness import record_recovery_failure

    record_recovery_failure(
        work_id,
        code="background_error",
        message=str(exc),
    )
    if work_id.startswith("task_"):
        try:
            from cascade.task.failure import fail_task

            fail_task(work_id, "background_error", root=repo)
        except Exception:
            _log.exception("could not fail crashed background task %s", work_id)
        return
    if not work_id.startswith(("epic_", "feat_")):
        return
    try:
        from cascade.war_room.chat_store import append_transcript_message

        append_transcript_message(
            work_id,
            author="system",
            body=f"Team turn failed: {exc}",
            root=repo,
        )
    except Exception:
        _log.exception("could not record kickoff failure for %s", work_id)


def resume_inflight_graphs(root: Path) -> None:
    """Resume interrupted turns and catch up queue cursors via the delivery path."""

    repo = Path(root).resolve()
    from cascade.workspace.integration_worktree import merged_board

    from cascade.task.action_recovery import pending_recovery_team_ids

    from cascade.workspace.operator_decisions import replay_operator_answers

    replay_operator_answers(root=repo)
    board = merged_board(repo)
    from cascade.epic.return_graph import recover_returns
    recover_returns(root=repo)
    pending_recovery = pending_recovery_team_ids(root=repo)
    retained_deliveries = _retained_feature_deliveries(board, root=repo)
    for work_id in sorted(board.by_id):
        meta = board.by_id[work_id]
        retained_delivery = retained_deliveries.get(work_id)
        if not _team_accepts_queue_delivery(
            meta,
            pending_recovery=pending_recovery,
            retained_delivery=retained_delivery,
        ):
            continue
        if meta.tier not in ("epic", "feature", "task"):
            continue
        if meta.tier == "task":
            continue
        # Historical review evidence can predate the current delivery contract.
        # A completed Feature under a closed Epic may consequently project an
        # unresolved delivery even though its owning team has retired. Only
        # reopen its checkpoint on restart when there is actual recovery work.
        if retained_delivery is not None and work_id not in pending_recovery:
            parent = board.by_id.get(meta.parent)
            if (
                parent is not None
                and parent.status == "completed"
                and parent.path.parent.name == "3_completed"
                and not retained_delivery.get("actionable")
                and not queue_byte_size(work_id, root=repo)
            ):
                continue
        feature_id = meta.parent if meta.tier == "task" else None
        inflight = _graph_has_inflight_turn(
            work_id, meta.tier, root=repo, feature_id=feature_id
        )
        ahead = _queue_is_ahead(work_id, meta.tier, root=repo, feature_id=feature_id)
        if not inflight and not ahead and not _unanswered_staged_input(
            work_id, meta.tier, root=repo, feature_id=feature_id
        ):
            continue
        from cascade.workspace.supervisor_readiness import record_recovery_enqueued

        record_recovery_enqueued(work_id)
        _schedule_queue_delivery(work_id, meta.tier, repo, feature_id, retry_staged=True)


def kickoff_human_comment(doc_id: str, comment_id: str, *, root: Path) -> bool:
    """Start one comment-kind turn for a human comment on an active owning graph."""

    from cascade.comments.store import CommentStoreError, read_comments
    from cascade.workspace.integration_worktree import merged_board

    repo = Path(root).resolve()
    try:
        record = next(
            (row for row in read_comments(doc_id, root=repo) if row.id == comment_id),
            None,
        )
    except CommentStoreError:
        return False
    if record is None or record.author != "human":
        return False

    board = merged_board(repo)
    meta = board.by_id.get(doc_id)
    if meta is None or meta.path.parent.name != "2_active":
        return False
    if meta.tier not in ("epic", "feature"):
        return False

    message = {"role": "human", "content": _comment_kickoff_content(record)}
    kickoff_turn(
        KickoffReason(
            kind="comment",
            work_id=doc_id,
            by="watchdog",
            root=repo,
            message=message,
        )
    )
    return True


def deliver_planning_handoffs(root: Path) -> None:
    """Recheck completed planning turns after their graph writers release ownership."""
    root = root.resolve()
    with _registry_lock:
        owners = [owner for repo, owner in _planning_handoffs if repo == root]
    if not owners:
        return
    from cascade.watchdog.config import read_automation_config
    from cascade.watchdog.team_delivery import reconcile_owner_delivery

    if not read_automation_config(root).enabled:
        return
    for owner in sorted(owners):
        if graph_turn_owner_is_live(owner):
            continue
        with _registry_lock:
            _planning_handoffs.discard((root, owner))
        try:
            if owner.startswith("feat_"):
                from cascade.boss.orders import dispatch_feature_tasks
                from cascade.completion_reconcile import reconcile_completion_with_prompts
                from cascade.review import review_record_for_feature

                dispatch_feature_tasks(owner, root=root)
                if not review_record_for_feature(owner, root=root):
                    reconcile_completion_with_prompts(root=root, review_ids={owner})
            else:
                reconcile_owner_delivery(root, owner, handoff_only=True)
        except Exception:
            # The checkpoint remains available to the periodic planning sweep.
            _log.exception("Unable to recheck planning handoff for %s", owner)


def deliver_queue_kickoffs(root: Path) -> None:
    """Submit coalesced delivery jobs when a graph queue is ahead of its cursor."""

    repo = Path(root).resolve()
    from cascade.workspace.integration_worktree import merged_board

    from cascade.task.action_recovery import pending_recovery_team_ids

    from cascade.workspace.operator_decisions import replay_operator_answers

    replay_operator_answers(root=repo)
    board = merged_board(repo)
    from cascade.epic.return_graph import recover_returns
    recover_returns(root=repo)
    pending_recovery = pending_recovery_team_ids(root=repo)
    queued_ids = {
        work_id for work_id in board.by_id if queue_byte_size(work_id, root=repo)
    }
    retained_deliveries = _retained_feature_deliveries(board, root=repo, work_ids=queued_ids)
    for work_id in sorted(queued_ids):
        meta = board.by_id[work_id]
        retained_delivery = retained_deliveries.get(work_id)
        if not _team_accepts_queue_delivery(
            meta,
            pending_recovery=pending_recovery,
            retained_delivery=retained_delivery,
        ):
            continue
        if meta.tier not in ("epic", "feature", "task"):
            continue
        feature_id = meta.parent if meta.tier == "task" else None
        if not _queue_is_ahead(work_id, meta.tier, root=repo, feature_id=feature_id):
            if meta.tier != "feature" or meta.status != "active" or graph_turn_owner_is_live(work_id):
                continue
            if _graph_has_inflight_turn(work_id, "feature", root=repo, feature_id=None):
                continue
            if _unanswered_staged_input(work_id, "feature", root=repo, feature_id=None):
                continue
            from cascade.feature.task_review import nudge_idle_reviews

            active = {child.id for child in board.by_id.values()
                      if child.parent == work_id and child.status == "active"}
            if not nudge_idle_reviews(work_id, root=repo, active_tasks=active):
                continue
        _schedule_queue_delivery(work_id, meta.tier, repo, feature_id)


def retry_failed_queue_kickoffs(root: Path) -> None:
    """Retry failed deliveries from memory without scanning every graph queue."""

    repo = Path(root).resolve()
    now = time.monotonic()
    with _registry_lock:
        due = [
            (work_id, tier, feature_id)
            for (failed_root, work_id), (tier, feature_id, _attempts, retry_at)
            in _failed_queue_delivery.items()
            if failed_root == repo and retry_at <= now
        ]
    for work_id, tier, feature_id in due:
        _schedule_queue_delivery(work_id, tier, repo, feature_id, retry_staged=True)


def kickoff_graph_queue_event(
    work_id: str,
    *,
    root: Path | None = None,
    by: str = "watchdog",
) -> bool:
    """Schedule one delivery job when the graph queue is ahead of its cursor."""

    repo = resolve_root(root)
    from cascade.workspace.integration_worktree import merged_board

    meta = merged_board(repo).by_id.get(work_id)
    if meta is None or meta.tier not in ("epic", "feature", "task"):
        return False
    feature_id = meta.parent if meta.tier == "task" else None
    if not _queue_is_ahead(work_id, meta.tier, root=repo, feature_id=feature_id):
        return False
    _schedule_queue_delivery(work_id, meta.tier, repo, feature_id)
    return True


def _queue_is_ahead(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> bool:
    size = queue_byte_size(work_id, root=root)
    if not size:
        return False
    cursor = _queue_offset(work_id, tier, root=root, feature_id=feature_id)
    return size != cursor


def _schedule_queue_delivery(
    work_id: str,
    tier: str,
    repo: Path,
    feature_id: str | None,
    *,
    retry_staged: bool = False,
) -> None:
    if _defer_turns.get():
        _submit_queue_delivery(work_id, tier, repo, feature_id, retry_staged=retry_staged)
        return
    _run_queue_delivery(work_id, tier, repo, feature_id, retry_staged=retry_staged)


def _submit_queue_delivery(
    work_id: str,
    tier: str,
    repo: Path,
    feature_id: str | None,
    *,
    retry_staged: bool = False,
) -> None:
    with _registry_lock:
        if work_id in _pending_queue_delivery:
            return
        _pending_queue_delivery.add(work_id)

    def job() -> None:
        try:
            _run_queue_delivery(work_id, tier, repo, feature_id, retry_staged=retry_staged)
        except Exception:
            with _registry_lock:
                key = (repo, work_id)
                previous = _failed_queue_delivery.get(key)
                attempts = (previous[2] if previous else 0) + 1
                delay = min(60.0, 2.0 ** min(attempts, 6))
                _failed_queue_delivery[key] = (
                    tier, feature_id, attempts, time.monotonic() + delay
                )
            raise
        else:
            with _registry_lock:
                _failed_queue_delivery.pop((repo, work_id), None)
        finally:
            with _registry_lock:
                _pending_queue_delivery.discard(work_id)

    if not _submit_background(work_id, job):
        with _registry_lock:
            _pending_queue_delivery.discard(work_id)


def _run_queue_delivery(
    work_id: str,
    tier: str,
    repo: Path,
    feature_id: str | None,
    *,
    retry_staged: bool = False,
) -> None:
    with _graph_lock(work_id):
        token = _model_turn_authorized.set(True)
        try:
            _run_queue_delivery_locked(
                work_id, tier, repo, feature_id, retry_staged=retry_staged
            )
        finally:
            _model_turn_authorized.reset(token)


def _log_queue_delivery(
    work_id: str,
    *,
    cursor_before: int,
    cursor_after: int,
    queue_size: int,
    turn_started: bool,
) -> None:
    _log.info(
        "graph queue delivery work_id=%s cursor_before=%s cursor_after=%s "
        "queue_size=%s turn_started=%s",
        work_id,
        cursor_before,
        cursor_after,
        queue_size,
        turn_started,
        extra={
            "work_id": work_id,
            "cursor_before": cursor_before,
            "cursor_after": cursor_after,
            "queue_size": queue_size,
            "turn_started": turn_started,
        },
    )


def _resume_inflight_turn_if_needed(
    work_id: str,
    tier: str,
    repo: Path,
    feature_id: str | None,
) -> bool:
    """Re-read ``snapshot.next`` under the graph lock and resume at most once."""

    if not _graph_has_inflight_turn(work_id, tier, root=repo, feature_id=feature_id):
        return False
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=repo)
        config = thread_config(work_id)
    elif tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=repo)
        config = thread_config(work_id)
    else:
        from cascade.task.checkpoint import thread_config
        from cascade.task.graph import ensure_task_graph

        graph = ensure_task_graph(work_id, root=repo, feature_id=feature_id)
        config = thread_config(work_id)
    snapshot = graph.get_state(config)
    if not snapshot.next:
        return False
    if not _checkpoint_has_models(work_id, tier, root=repo, feature_id=feature_id):
        return False
    cursor_before = _queue_offset(work_id, tier, root=repo, feature_id=feature_id)
    queue_size = queue_byte_size(work_id, root=repo)
    _log_queue_delivery(
        work_id,
        cursor_before=cursor_before,
        cursor_after=cursor_before,
        queue_size=queue_size,
        turn_started=True,
    )
    _invoke_role_turn(
        work_id,
        tier,
        root=repo,
        feature_id=feature_id,
        resume=True,
    )
    return True


def _run_queue_delivery_locked(
    work_id: str,
    tier: str,
    repo: Path,
    feature_id: str | None,
    *,
    retry_staged: bool = False,
) -> None:
    from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, read_events
    from cascade.workspace.operator_checkout_decision import replay_checkout_decision
    from cascade.workspace.operator_decisions import operator_answer_event_ready

    retained_delivery: dict | None = None
    if tier == "task":
        from cascade.workspace.doc_root import read_doc_resolved

        try:
            task = read_doc_resolved(work_id, root=repo)
        except NotFound:
            return
        if not _task_can_start_turn(task.meta) or _repair_parent_busy(task.meta, repo):
            return
    elif tier in ("epic", "feature"):
        from cascade.task.action_recovery import pending_recovery_team_ids
        from cascade.workspace.integration_worktree import merged_board

        meta = merged_board(repo).by_id.get(work_id)
        pending_recovery = pending_recovery_team_ids(root=repo)
        retained_delivery = _retained_feature_delivery(meta, root=repo)
        if meta is None or not _team_accepts_queue_delivery(
            meta,
            pending_recovery=pending_recovery,
            retained_delivery=retained_delivery,
        ):
            return
    from cascade.epic.return_graph import holds_turn
    if holds_turn(work_id, root=repo):
        return
    resumed = _resume_inflight_turn_if_needed(work_id, tier, repo, feature_id)
    _service_child_deliveries_between_turns(work_id, tier, repo)

    retained_actionable = bool(
        retained_delivery and retained_delivery.get("actionable")
    )
    if retry_staged and _unanswered_staged_input(
        work_id, tier, root=repo, feature_id=feature_id,
        retained_only=retained_delivery is not None and not retained_actionable,
    ):
        kickoff_turn(
            KickoffReason(
                kind="queue_event",
                queue_batch_staged=True,
                work_id=work_id,
                by="watchdog",
                root=repo,
                feature_id=feature_id,
            )
        )
        _service_child_deliveries_between_turns(work_id, tier, repo)

    for _pass in range(2):
        before = _queue_offset(work_id, tier, root=repo, feature_id=feature_id)
        queue_size = queue_byte_size(work_id, root=repo)
        if queue_size <= before:
            return
        new_events, new_offset = read_events(work_id, before, root=repo, operator_answers="isolate")
        if not new_events:
            return
        if tier in {"epic", "feature"} and _mandatory_queue_refresh_pending(work_id, new_events, root=repo):
            # Leave the authority event unread. A later deterministic review
            # observation can refresh its material without replacing the
            # durable request, cursor, claim or paid-turn identity.
            return
        from cascade.workspace.queue_observability import (
            note_batch_delivered,
            warn_duplicate_kickoff_if_needed,
        )

        warn_duplicate_kickoff_if_needed(work_id, new_offset, root=repo)
        if tier in {"epic", "feature"}:
            from cascade.watchdog.team_delivery import filter_team_delivery_events
            new_events = filter_team_delivery_events(work_id, new_events, root=repo)
        if tier == "task" and resumed:
            # The checkpoint already ran this recovery. Consume the wake-up
            # with the batch, preserving real instructions and the byte cursor.
            new_events = [event for event in new_events if event.type != "TaskResumeRequested"]
        operator_event = new_events and new_events[0].type == OPERATOR_ANSWER_EVENT
        if operator_event:
            event = new_events[0]
            new_events = (
                [event] if not replay_checkout_decision(work_id, event, root=repo)
                and operator_answer_event_ready(work_id, event, root=repo) else []
            )
        if tier == "feature" and retained_delivery is None:
            from cascade.feature.graph import feature_turn_events

            new_events = feature_turn_events(work_id, new_events, root=repo)
        if retained_delivery is not None and not retained_actionable and not operator_event:
            # The Lead still owns open PR conflicts after Feature completion.
            # Generic traffic remains cursor-only until a repair is admitted.
            new_events = [event for event in new_events if event.type == "FeatureReviewConflict"]
        staged = _staged_messages_from_queue_events(new_events, repo)
        after = _commit_classified_queue_batch(
            work_id,
            tier,
            staged,
            current_offset=before,
            new_offset=new_offset,
            root=repo,
            feature_id=feature_id,
        )
        if after <= before:
            return
        note_batch_delivered(work_id, after)
        _log_queue_delivery(
            work_id,
            cursor_before=before,
            cursor_after=after,
            queue_size=queue_size,
            turn_started=bool(staged),
        )
        if staged:
            kickoff_turn(
                KickoffReason(
                    kind="queue_event",
                    queue_batch_staged=True,
                    work_id=work_id,
                    by="watchdog",
                    root=repo,
                    feature_id=feature_id,
                )
            )
            _service_child_deliveries_between_turns(work_id, tier, repo)


def _retained_feature_deliveries(
    board, *, root: Path, work_ids: set[str] | None = None
) -> dict[str, dict]:
    """Batch discovery; locked delivery still rechecks the individual owner."""
    from cascade.review import feature_delivery_views

    ids = {
        meta.id for meta in board.by_id.values()
        if meta.tier == "feature" and meta.status == "completed"
        and meta.path.parent.name == "3_completed"
        and (work_ids is None or meta.id in work_ids)
    }
    if not ids:
        return {}
    return {
        work_id: delivery for work_id, delivery in feature_delivery_views(
            ids, root=root, board_snapshot=board
        ).items()
        if delivery.get("phase") not in {"verified_integrated", "terminal_cancelled", "terminal_closed"}
    }


def _mandatory_queue_refresh_pending(work_id: str, events: list, *, root: Path) -> bool:
    """Keep a delayed mandatory repair event unread while its evidence expires."""
    from cascade.periodic_checks import current_failure_matches
    from cascade.review import review_record_for_feature
    from cascade.task.action_recovery import load_action

    for event in events:
        if event.type not in {"FeatureRepairAuthorized", "BranchActionRecoveryRequested"}:
            continue
        action_id = event.payload.get("action_id")
        if not isinstance(action_id, str):
            continue
        if event.type == "FeatureRepairAuthorized":
            from cascade.feature.repair import feature_repair_actions
            action = next((row for row in feature_repair_actions(work_id, root=root)
                           if row.get("action_id") == action_id), {})
            if action.get("phase") not in {"parent_enabled", "delivery_pending", "review_pending"}:
                continue
            request = (action.get("request_evidence") or {}).get("check_request")
        else:
            action = load_action(action_id, root=root) or {}
            if action.get("recovery_state") == "completed":
                continue
            recovery = action.get("recovery") or {}
            if (recovery.get("owning_team") or {}).get("work_id") != work_id:
                continue
            request = (recovery.get("evidence") or {}).get("check_request")
        if not isinstance(request, dict):
            continue
        record = review_record_for_feature(work_id, root=root) or {}
        observation = record.get("periodic_check") or {}
        generation = request.get("dedup_key")
        # A changed generation is handled by the normal supersession and
        # owner fences; only this same-material delay retains the queue batch.
        if (isinstance(generation, str) and isinstance(observation, dict)
                and observation.get("material_generation") == generation
                and not current_failure_matches(observation, generation)):
            return True
    return False


def _retained_feature_delivery(meta: WorkMeta | None, *, root: Path) -> dict | None:
    """Return the nonterminal delivery view for a completed Feature owner."""

    if (
        meta is None
        or meta.tier != "feature"
        or meta.status != "completed"
        or meta.path.parent.name != "3_completed"
    ):
        return None
    from cascade.review import feature_delivery_view

    delivery = feature_delivery_view(meta.id, root=root)
    if delivery.get("phase") in {
        "verified_integrated",
        "terminal_cancelled",
        "terminal_closed",
    }:
        return None
    return delivery


def _team_accepts_queue_delivery(
    meta: WorkMeta,
    *,
    pending_recovery: set[str],
    retained_delivery: dict | None,
) -> bool:
    """Share ordinary, startup and locked eligibility for graph delivery."""

    return bool(
        meta.path.parent.name == "2_active"
        or meta.id in pending_recovery
        or retained_delivery is not None
    )


def _service_child_deliveries_between_turns(work_id: str, tier: str, repo: Path) -> None:
    """Give validated child work a merge opportunity before another parent turn.

    The calling graph has finished its turn. A busy parent defers delivery and
    ordinary delivery guards still verify source, target and validation. Queue
    events generated by a merge are then included in the next planning batch.
    """
    if tier != "feature":
        return
    from cascade.task_rollup import pending_task_merges, retry_pending_task_merges

    if not pending_task_merges(repo) or _graph_has_inflight_turn(work_id, tier, root=repo, feature_id=None):
        return
    try:
        retry_pending_task_merges(repo, feature_id=work_id)
    except Exception:
        _log.exception("Child delivery opportunity failed for %s; normal retry remains pending", work_id)


def _comment_kickoff_content(record) -> str:
    blocking = " [blocking]" if record.blocking else ""
    header = f"{record.id} on {record.doc_id} #{record.section}{blocking}\n"
    body = record.body
    full = header + body
    if len(full) <= _COMMENT_KICKOFF_CONTENT_CAP:
        return full
    reserve = len(header) + len(_COMMENT_KICKOFF_SIDECAR_NOTE)
    max_body = _COMMENT_KICKOFF_CONTENT_CAP - reserve
    if max_body <= 0:
        return (header + _COMMENT_KICKOFF_SIDECAR_NOTE)[:_COMMENT_KICKOFF_CONTENT_CAP]
    trimmed = body[:max_body].rstrip()
    if len(body) > max_body:
        trimmed = f"{trimmed}…"
    return header + trimmed + _COMMENT_KICKOFF_SIDECAR_NOTE


def _staged_messages_from_queue_events(events: list, repo: Path) -> list[dict]:
    """Map one queue batch to graph input messages, preserving queue order."""

    from cascade.feature.graph import _event_message

    staged: list[dict] = []
    for event in events:
        if event.type in _COMMENT_QUEUE_TYPES:
            if event.type in ("CommentPosted", "CommentReplied"):
                if event.payload.get("author") == "human":
                    message = _human_message_from_comment_event(event, repo)
                    if message is not None:
                        staged.append(message)
            continue
        staged.append(_event_message(event))
    return staged


def _human_message_from_comment_event(event, repo: Path) -> dict | None:
    doc_id = event.payload.get("doc_id")
    comment_id = event.payload.get("comment_id")
    if not isinstance(doc_id, str) or not isinstance(comment_id, str):
        return None
    from cascade.comments.store import CommentStoreError, read_comments

    try:
        record = next(
            (row for row in read_comments(doc_id, root=repo) if row.id == comment_id),
            None,
        )
    except CommentStoreError:
        return None
    if record is None or record.author != "human":
        return None
    content = _comment_kickoff_content(record)
    purpose = event.payload.get("delivery_purpose")
    affected = event.payload.get("affected_work_ids")
    reason = event.payload.get("escalation_reason")
    if purpose == "initial_delivery" and event.dest != doc_id:
        content += f"\n\nRouted to {event.dest} for this unstaffed feature."
    elif purpose == "epic_impact_triage":
        content += "\n\nExplicit Epic impact-triage escalation."
    if isinstance(affected, list) and affected:
        content += "\nAffected work: " + ", ".join(str(item) for item in affected)
    if isinstance(reason, str) and reason:
        content += "\nEscalation reason: " + reason
    return {"role": "human", "content": content}


def _commit_classified_queue_batch(
    work_id: str,
    tier: str,
    messages: list[dict],
    *,
    current_offset: int,
    new_offset: int,
    root: Path,
    feature_id: str | None,
) -> int:
    """Advance the cursor for a batch and stage classified messages when needed."""

    resolved = resolve_last_queue_offset(
        work_id,
        current=current_offset,
        proposed=new_offset,
        root=root,
    )
    update: dict = {"last_queue_offset": resolved}
    if messages:
        update["messages"] = messages

    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        if not snapshot.values:
            update.setdefault("epic_id", work_id)
            if not messages:
                update.setdefault("messages", [])
        graph.update_state(config, update)
        return int(resolved)

    if tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        if not snapshot.values:
            update.setdefault("feature_id", work_id)
            if not messages:
                update.setdefault("messages", [])
        graph.update_state(config, update)
        return int(resolved)

    from cascade.task.checkpoint import thread_config
    from cascade.task.graph import ensure_task_graph

    graph = ensure_task_graph(work_id, root=root, feature_id=feature_id)
    config = thread_config(work_id)
    snapshot = graph.get_state(config)
    if not snapshot.values:
        update.setdefault("task_id", work_id)
        update.setdefault("feature_id", feature_id or "")
        update.setdefault("skill_playbooks", [])
        if not messages:
            update.setdefault("messages", [])
    graph.update_state(config, update)
    return int(resolved)


def _kickoff_turn(reason: KickoffReason, repo: Path) -> bool:
    from cascade.workspace.integration_worktree import doc_filesystem_root

    doc = None
    tier: str | None = None
    try:
        from cascade.board.errors import GitError
        from cascade.board.gitutil import has_git
        from cascade.workspace.integration_worktree import doc_filesystem_root

        if has_git(repo):
            doc_root = doc_filesystem_root(reason.work_id, trunk=repo)
        else:
            doc_root = repo
        doc = read_doc(reason.work_id, root=doc_root)
        tier = doc.meta.tier
    except (NotFound, GitError):
        tier = _tier_from_work_id(reason.work_id)
    if tier not in ("epic", "feature", "task"):
        return False
    if tier == "task" and (doc is None or not _task_can_start_turn(doc.meta)):
        return False

    feature_id = reason.feature_id or (doc.meta.parent if doc is not None else None)
    if tier == "task" and reason.kind == "dispatch" and _repair_parent_busy(doc.meta, repo):
        return False
    if reason.kind != "resume_inflight" and not reason.queue_batch_staged and not _graph_has_inflight_turn(
        reason.work_id,
        tier,
        root=repo,
        feature_id=feature_id,
    ):
        _ingest_queue_only(
            reason.work_id,
            tier,
            root=repo,
            feature_id=feature_id,
        )

    if reason.kind in ("human_message", "comment") and reason.message is not None:
        meta = doc.meta if doc is not None else None
        feature_id = reason.feature_id or (doc.meta.parent if doc else None)
        if _graph_has_inflight_turn(
            reason.work_id,
            tier,
            root=repo,
            feature_id=feature_id,
        ) and _checkpoint_has_models(
            reason.work_id,
            tier,
            root=repo,
            feature_id=feature_id,
        ):
            _invoke_role_turn(
                reason.work_id,
                tier,
                root=repo,
                feature_id=feature_id,
                model_id=reason.model_id,
                resume=True,
            )
        _stage_human_message(
            reason.work_id,
            tier,
            reason.message,
            root=repo,
            feature_id=feature_id,
            model_id=reason.model_id,
        )
        if not _ensure_role_models(
            reason.work_id,
            tier,
            meta,
            repo,
            reason.model_id,
            toast_on_failure=reason.kind in ("human_message", "comment"),
        ):
            return False
        _invoke_role_turn(
            reason.work_id,
            tier,
            root=repo,
            feature_id=reason.feature_id or (doc.meta.parent if doc else None),
            model_id=reason.model_id,
        )
        return True

    if reason.kind == "resume_inflight":
        if not _graph_has_inflight_turn(
            reason.work_id,
            tier,
            root=repo,
            feature_id=reason.feature_id or (doc.meta.parent if doc else None),
        ):
            return False
        if not _checkpoint_has_models(reason.work_id, tier, root=repo, feature_id=reason.feature_id):
            return False
        _invoke_role_turn(
            reason.work_id,
            tier,
            root=repo,
            feature_id=reason.feature_id or (doc.meta.parent if doc else None),
            model_id=reason.model_id,
            resume=True,
        )
        return True

    if doc is None:
        return False

    if reason.kind in ("activate", "dispatch", "queue_event"):
        if not _checkpoint_has_models(reason.work_id, tier, root=repo, feature_id=reason.feature_id):
            recover_active_task = (
                reason.kind == "queue_event"
                and tier == "task"
                and doc.meta.status == "active"
                and doc.meta.path.parent.name == "2_active"
            )
            if reason.kind in ("activate", "dispatch") or recover_active_task:
                if not _ensure_role_models(
                    reason.work_id,
                    tier,
                    doc.meta,
                    repo,
                    reason.model_id,
                    toast_on_failure=False,
                ):
                    return False
            else:
                return False
        if not _has_turn_input(
            reason.work_id,
            tier,
            root=repo,
            feature_id=reason.feature_id or doc.meta.parent,
        ):
            return False
        _invoke_role_turn(
            reason.work_id,
            tier,
            root=repo,
            feature_id=reason.feature_id or doc.meta.parent,
            model_id=reason.model_id,
        )
        return True
    return False


def _repair_parent_busy(meta: WorkMeta, root: Path) -> bool:
    """Leave the input unread for the next sweep while the parent owns the shared turn."""
    if not meta.parent or not graph_turn_owner_is_live(meta.parent):
        return False
    from cascade.feature.repair import current_feature_repair_record

    repair = current_feature_repair_record(meta.parent, root=root) or {}
    return bool(repair.get("incident_budget_id") and repair.get("reserved_task_id") == meta.id)


def _task_can_start_turn(meta: WorkMeta) -> bool:
    from cascade.task.worktree import get_task_run

    run = get_task_run(meta.id)
    return (
        meta.status == "active"
        and meta.path.parent.name == "2_active"
        and (run is None or run.state != "booting")
    )


def _tier_from_work_id(work_id: str) -> str | None:
    if work_id.startswith("epic_"):
        return "epic"
    if work_id.startswith("feat_"):
        return "feature"
    if work_id.startswith("task_"):
        return "task"
    return None


def _ensure_role_models(
    work_id: str,
    tier: str,
    meta,
    repo: Path,
    model_id: str | None,
    *,
    toast_on_failure: bool = False,
) -> bool:
    parent = meta.parent if meta is not None else None
    explicit_model = model_id is not None and str(model_id).strip()
    if _checkpoint_has_models(work_id, tier, root=repo, feature_id=parent):
        _refresh_runtime_flex_waivers(work_id, tier, meta, repo)
        return True
    if meta is None and not explicit_model:
        return False
    doc_meta = meta
    from cascade.watchdog.boot_model import toast_model_config_failure
    from cascade.watchdog.config import ConfigError
    from cascade.agent.errors import ProviderConfigError
    from cascade.watchdog.model_resolve import (
        ModelConfigError,
        ResolvedBackend,
        ResolvedModel,
        resolve_backend,
        resolve_project_provider,
    )

    explicit_model_id = str(model_id).strip() if explicit_model else None

    def _with_explicit_model(role: str, backend: ResolvedBackend) -> ResolvedBackend:
        if explicit_model_id is None:
            return backend
        return ResolvedBackend(
            provider=backend.provider,
            provider_source=backend.provider_source,
            model=ResolvedModel(role=role, model_id=explicit_model_id, source="document"),  # type: ignore[arg-type]
        )

    def _provider_only_backend(role: str) -> ResolvedBackend:
        provider, provider_source = resolve_project_provider(doc_meta, root=repo)
        return ResolvedBackend(
            provider=provider,
            provider_source=provider_source,
            model=ResolvedModel(
                role=role,  # type: ignore[arg-type]
                model_id=explicit_model_id or "",
                source="document",
            ),
        )

    def _resolve_role_backend(role: str) -> ResolvedBackend:
        try:
            return _with_explicit_model(role, resolve_backend(role, doc_meta, root=repo))  # type: ignore[arg-type]
        except ModelConfigError:
            if explicit_model_id is None:
                raise
            backend = _provider_only_backend(role)
            if not backend.model.model_id:
                raise
            return backend

    try:
        if tier == "epic":
            from cascade.epic.graph import seed_epic_role_models

            manager = _resolve_role_backend("epic_manager")
            architect = _resolve_role_backend("epic_architect")
            seed_epic_role_models(
                work_id,
                manager=manager,
                architect=architect,
                root=repo,
            )
        elif tier == "feature":
            from cascade.feature.graph import seed_feature_role_models

            lead = _resolve_role_backend("feature_lead")
            architect = _resolve_role_backend("feature_architect")
            seed_feature_role_models(
                work_id,
                lead=lead,
                architect=architect,
                root=repo,
            )
        else:
            from cascade.task.graph import seed_task_role_models

            swe = _resolve_role_backend("swe")
            seed_task_role_models(
                work_id,
                swe=swe,
                root=repo,
                feature_id=parent,
            )
    except (ModelConfigError, ProviderConfigError, ConfigError) as exc:
        if toast_on_failure:
            toast_model_config_failure(work_id, str(exc), root=repo)
        return False
    _refresh_runtime_flex_waivers(work_id, tier, meta, repo)
    return True


def _refresh_runtime_flex_waivers(work_id: str, tier: str, meta, repo: Path) -> None:
    """Refresh only effective Flex and waiver provenance on an existing graph."""

    if meta is None or tier not in ("epic", "feature", "task"):
        return
    from cascade.watchdog.model_resolve import resolve_effective_selections

    selections = resolve_effective_selections(meta, root=repo).selections
    selected = {item.role: item for item in selections}
    roles = {
        "epic": ("epic_manager", "epic_architect"),
        "feature": ("feature_lead", "feature_architect"),
        "task": ("swe",),
    }[tier]
    if any(role not in selected for role in roles):
        return
    payload = {
        "flex_modes": {role: selected[role].effective_flex_mode for role in roles},
        "flex_waiver_ids": {
            role: selected[role].flex_waiver_id
            for role in roles
            if selected[role].flex_waiver_id is not None
        },
        "flex_waiver_receipt_ids": {
            role: selected[role].flex_waiver_receipt_id
            for role in roles
            if selected[role].flex_waiver_receipt_id is not None
        },
        "flex_waiver_source_work_ids": {
            role: selected[role].flex_waiver_source_work_id
            for role in roles
            if selected[role].flex_waiver_source_work_id is not None
        },
    }
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph, config = ensure_epic_graph(work_id, root=repo), thread_config(work_id)
    elif tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph, config = ensure_feature_graph(work_id, root=repo), thread_config(work_id)
    else:
        from cascade.task.checkpoint import thread_config
        from cascade.task.graph import ensure_task_graph

        graph, config = ensure_task_graph(work_id, root=repo, feature_id=meta.parent), thread_config(work_id)
    graph.update_state(config, payload)


def _checkpoint_has_providers(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> bool:
    state = _graph_state(work_id, tier, root=root, feature_id=feature_id)
    if not state:
        return False
    provider_ids = state.get("provider_ids") or {}
    if tier == "epic":
        return bool(str(provider_ids.get("epic_manager") or "").strip()) and bool(
            str(provider_ids.get("epic_architect") or "").strip()
        )
    if tier == "feature":
        return bool(str(provider_ids.get("feature_lead") or "").strip()) and bool(
            str(provider_ids.get("feature_architect") or "").strip()
        )
    return bool(str(provider_ids.get("swe") or "").strip())


def _checkpoint_has_models(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> bool:
    if not _checkpoint_has_providers(work_id, tier, root=root, feature_id=feature_id):
        return False
    state = _graph_state(work_id, tier, root=root, feature_id=feature_id)
    if not state:
        return False
    if model_id_from_state(state) is not None:
        return True
    model_ids = state.get("model_ids") or {}
    if tier == "epic":
        return bool(str(model_ids.get("epic_manager") or "").strip()) and bool(
            str(model_ids.get("epic_architect") or "").strip()
        )
    if tier == "feature":
        return bool(str(model_ids.get("feature_lead") or "").strip()) and bool(
            str(model_ids.get("feature_architect") or "").strip()
        )
    return bool(str(model_ids.get("swe") or "").strip())


def model_id_from_state(state: dict) -> str | None:
    from cascade.agent.graph_turn import model_id_from_state as _from_graph

    return _from_graph(state)


def _has_turn_input(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> bool:
    from cascade.agent.graph_turn import latest_input

    state = _graph_state(work_id, tier, root=root, feature_id=feature_id)
    if not state:
        return False
    return latest_input(state.get("messages") or []) is not None


def _unanswered_staged_input(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
    retained_only: bool = False,
) -> bool:
    """True when the last checkpointed message is input with no role reply yet."""

    state = _graph_state(work_id, tier, root=root, feature_id=feature_id)
    if not state or not _checkpoint_has_models(
        work_id, tier, root=root, feature_id=feature_id
    ):
        return False
    messages = state.get("messages") or []
    if not messages:
        return False
    last = messages[-1]
    if retained_only:
        from cascade.watchdog.events import OPERATOR_ANSWER_EVENT

        return last.get("role") == "event" and last.get("name") in {
            OPERATOR_ANSWER_EVENT, "FeatureReviewConflict",
        }
    return last.get("role") in {"event", "human"}


def _queue_offset(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> int:
    state = _graph_state(work_id, tier, root=root, feature_id=feature_id)
    if not state:
        return 0
    return int(state.get("last_queue_offset") or 0)


def _ingest_queue_only(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> dict:
    if tier == "epic":
        from cascade.epic.graph import ingest_queue

        return dict(ingest_queue(work_id, root=root))
    if tier == "feature":
        from cascade.feature.graph import ingest_queue

        return dict(ingest_queue(work_id, root=root))
    from cascade.task.graph import ingest_queue

    return dict(ingest_queue(work_id, root=root, feature_id=feature_id))


def _graph_state(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> dict | None:
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=root)
        config = thread_config(work_id)
    elif tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=root)
        config = thread_config(work_id)
    else:
        from cascade.task.checkpoint import thread_config
        from cascade.task.graph import ensure_task_graph

        graph = ensure_task_graph(work_id, root=root, feature_id=feature_id)
        config = thread_config(work_id)
    values = graph.get_state(config).values
    return dict(values) if values else None


def _graph_has_inflight_turn(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
) -> bool:
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=root)
        config = thread_config(work_id)
        role_names = frozenset({"epic_manager", "epic_architect"})
    elif tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=root)
        config = thread_config(work_id)
        role_names = frozenset({"feature_lead", "feature_architect"})
    else:
        from cascade.task.checkpoint import thread_config
        from cascade.task.graph import ensure_task_graph

        graph = ensure_task_graph(work_id, root=root, feature_id=feature_id)
        config = thread_config(work_id)
        role_names = frozenset({"swe", "task_swe"})
    snapshot = graph.get_state(config)
    if not snapshot.next:
        return False
    if tier == "task" and "task_swe" in snapshot.next:
        # The first SWE turn has no prior role message. Its pending graph node
        # still owns the source checkout until the graph checkpoint completes.
        return True
    messages = (snapshot.values or {}).get("messages") or []
    # The first planning turn can persist tools after consuming its input
    # and before producing any role reply. Never resume from tool output alone.
    first_node = {"epic": "manager", "feature": "feature_lead"}.get(tier)
    if first_node in snapshot.next and messages and messages[-1].get("role") == "tool":
        if any(m.get("role") in {"event", "human"} for m in messages):
            return True
    return any(m.get("role") in role_names for m in messages)


def _stage_human_message(
    work_id: str,
    tier: str,
    message: dict,
    *,
    root: Path,
    feature_id: str | None,
    model_id: str | None,
) -> None:
    payload: dict = {"messages": [message]}
    if model_id is not None:
        payload["model_id"] = model_id
    if tier == "epic":
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        if not snapshot.values:
            payload["epic_id"] = work_id
            payload["last_queue_offset"] = resolve_last_queue_offset(
                work_id, current=0, proposed=0, root=root
            )
        graph.update_state(config, payload)
        return
    if tier == "feature":
        from cascade.feature.checkpoint import thread_config
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        if not snapshot.values:
            payload["feature_id"] = work_id
            payload["last_queue_offset"] = resolve_last_queue_offset(
                work_id, current=0, proposed=0, root=root
            )
        graph.update_state(config, payload)
        return
    from cascade.task.checkpoint import thread_config
    from cascade.task.graph import ensure_task_graph

    graph = ensure_task_graph(work_id, root=root, feature_id=feature_id)
    config = thread_config(work_id)
    snapshot = graph.get_state(config)
    if not snapshot.values:
        payload.update(
            {
                "task_id": work_id,
                "feature_id": feature_id or "",
                "last_queue_offset": resolve_last_queue_offset(
                    work_id, current=0, proposed=0, root=root
                ),
                "skill_playbooks": [],
            }
        )
    graph.update_state(config, payload)


def _invoke_role_turn(
    work_id: str,
    tier: str,
    *,
    root: Path,
    feature_id: str | None,
    model_id: str | None = None,
    resume: bool = False,
) -> None:
    if tier == "epic":
        from cascade.agent.graph_turn import clear_turn_model_override
        from cascade.epic.checkpoint import thread_config
        from cascade.epic.graph import ensure_epic_graph

        graph = ensure_epic_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        before = len((snapshot.values or {}).get("messages") or [])
        graph.invoke({}, config)
        after_snapshot = graph.get_state(config)
        after = after_snapshot.values or {}
        if after.get("architect_handoff") or (snapshot.values or {}).get("architect_handoff"):
            with _registry_lock:
                _planning_handoffs.add((root.resolve(), work_id))
        new_messages = (after.get("messages") or [])[before:]
        from cascade.war_room.planning_transcript import append_planning_turn_to_chat

        append_planning_turn_to_chat(
            work_id,
            new_messages,
            root=root,
            checkpoint_config=after_snapshot.config,
            message_offset=before,
        )
        if model_id is not None:
            clear_turn_model_override(graph, config)
        return
    if tier == "feature":
        from cascade.agent.graph_turn import clear_turn_model_override
        from cascade.feature.checkpoint import thread_config
        from cascade.agent.graph_turn import latest_input
        from cascade.feature.graph import ensure_feature_graph

        graph = ensure_feature_graph(work_id, root=root)
        config = thread_config(work_id)
        snapshot = graph.get_state(config)
        messages = (snapshot.values or {}).get("messages") or []
        before = len(messages)
        latest = latest_input(messages)
        graph.invoke({}, config)
        if latest and latest["kind"] == "event" and latest["text"].startswith("TaskMerged "):
            with _registry_lock:
                _planning_handoffs.add((root.resolve(), work_id))
        after_snapshot = graph.get_state(config)
        after = after_snapshot.values or {}
        new_messages = (after.get("messages") or [])[before:]
        from cascade.war_room.planning_transcript import append_planning_turn_to_chat

        append_planning_turn_to_chat(
            work_id,
            new_messages,
            root=root,
            checkpoint_config=after_snapshot.config,
            message_offset=before,
        )
        if model_id is not None:
            clear_turn_model_override(graph, config)
        return
    from cascade.agent.graph_turn import clear_turn_model_override
    from cascade.task.checkpoint import thread_config
    from cascade.task.graph import ensure_task_graph
    from cascade.task.failure import defer_task_teardown, flush_deferred_task_teardown
    from cascade.task.worktree import get_task_run
    from cascade.task.wiring import refresh_task_playbooks

    run = get_task_run(work_id)
    if run is not None and run.state in {"coding", "testing"}:
        if not refresh_task_playbooks(run, root=root):
            return

    graph = ensure_task_graph(work_id, root=root, feature_id=feature_id)
    config = thread_config(work_id)
    payload: dict = {}
    if model_id is not None:
        payload["model_id"] = model_id
    token = defer_task_teardown()
    try:
        graph.invoke(payload, config)
        if model_id is not None:
            clear_turn_model_override(graph, config)
    finally:
        flush_deferred_task_teardown(token)

    # Inside the SWE node the checkpoint still reports an active writer.
    if feature_id:
        deliver_validated_tasks(root, task_id=work_id)


def deliver_validated_tasks(repo: Path, *, task_id: str | None = None) -> None:
    """Offer queued work to its owner at turn completion and after restart."""
    from cascade.task_rollup import pending_task_merges
    from cascade.watchdog.config import read_automation_config
    from cascade.workspace.integration_worktree import merged_board

    pending = pending_task_merges(repo)
    if task_id is not None:
        pending = pending.intersection({task_id})
    if not pending or not read_automation_config(repo).enabled:
        return
    board = merged_board(repo)
    owners = {board.by_id[key].parent for key in pending if key in board.by_id}
    for owner in sorted(filter(None, owners)):
        _service_child_deliveries_between_turns(owner, "feature", repo)
        with deferred_kickoffs():
            kickoff_graph_queue_event(owner, root=repo)
