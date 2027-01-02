"""Return proposed work and failed attempts to the owning Feature team."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from cascade.board.errors import NotFound
from cascade.board.store import list_board, read_doc, save_doc, write_doc
from cascade.board.types import WorkDoc
from cascade.cancellation_feedback import review_replacement
from cascade.feature.checkout import feature_checkout_root
from cascade.task.execution import (
    _read, _write, mark_awaiting_merge, mark_stall_recovery_queued, mark_terminal, repair_blocker,
)
from cascade.task.lifecycle_lock import task_lifecycle_lock
from cascade.watchdog.config import read_automation_config
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import Event


def pending_task_reviews(feature_id: str, *, root: Path) -> list[dict]:
    """Retain unresolved requests even after queue consumption or transcript trimming."""
    return _pending_reviews(feature_id, _read(root))


def _pending_reviews(feature_id: str, records: dict) -> list[dict]:
    return [
        row["task_review"] for row in records.values()
        if row.get("phase") == "reviewing" and not repair_blocker(row)
        and row.get("task_review", {}).get("feature_id") == feature_id
        and row["task_review"].get("decision") == "pending"
    ]


def nudge_idle_reviews(feature_id: str, *, root: Path, active_tasks: set[str]) -> bool:
    """Give an idle Architect one reminder per consumed, undecided request."""
    if not active_tasks or not read_automation_config(root).enabled:
        return False
    with task_lifecycle_lock(root=root):
        records = _read(root)
        pending = [
            review for review in _pending_reviews(feature_id, records)
            if review.get("task_id") in active_tasks and not review.get("needs_attention")
        ]
        if not pending:
            return False
        # The append-only Feature queue is also the retry receipt across restarts.
        events, _ = read_events(feature_id, 0, root=root)
        queued = changed = False
        for review in pending:
            requests = [
                event for event in events if event.type == "TaskReviewRequested"
                and event.payload.get("review_id") == review["review_id"]
            ]
            if len(requests) == 1:
                payload = dict(requests[0].payload)
                payload["instruction"] = (
                    "The last turn ended without a recorded decision. Reuse your findings "
                    "and submit the decision for this same review. " + payload.get("instruction", "")
                )
                append_event(feature_id, Event(
                    type="TaskReviewRequested", ts=datetime.now(timezone.utc),
                    dest=feature_id, payload=payload,
                ), root=root)
                queued = True
            elif len(requests) > 1:
                review["needs_attention"] = True
                changed = True
        if changed:
            _write(root, records)
        return queued


def replacement_context(feature_id: str, *, root: Path) -> str:
    """Report the running supervisor's view, even on an older product branch."""
    from cascade.boss.rollup import _all_child_tasks_completed
    from cascade.workspace.integration_worktree import merged_board

    board = merged_board(root)
    feature = board.by_id.get(feature_id)
    if not feature:
        return ""
    pairs = [
        f"{child.id} → {replacement}"
        for child in board.by_id.values()
        if child.parent == feature_id and (replacement := review_replacement(child, feature))
    ]
    if not pairs:
        return ""
    complete = _all_child_tasks_completed(feature_id, board, repo=root)
    return (
        "Live Cascade supervisor — review replacements: " + ", ".join(pairs) + ". "
        "These are handoffs, not operator cancellations. Each successor owns the work. "
        + ("Child delivery is complete. Proceed to Feature review. " if complete else
           "Child delivery is incomplete. Check remaining children with list_children. ")
        + "The product checkout may contain a different Cascade revision. Use this supervisor "
        "result for orchestration. Do not mint Tasks to fix a discrepancy from running "
        "checkout-local closeout code. Report it separately to the Epic team."
    )


def _predecessor(task: WorkDoc, records: dict, root: Path) -> str | None:
    """Recognize existing replacements as well as those created by this worker."""
    for task_id, row in records.items():
        review = row.get("task_review") or {}
        if review.get("feature_id") == task.meta.parent and review.get("replacement_id") == task.meta.id:
            return task_id
    # A committed handoff survives ledger rotation or an interrupted decision.
    from cascade.workspace.integration_worktree import merged_board

    board = merged_board(root)
    parent = board.by_id.get(task.meta.parent)
    if parent:
        for child in board.by_id.values():
            if child.parent == parent.id and review_replacement(child, parent) == task.meta.id:
                return child.id
    return None


def _can_focus(review: dict) -> bool:
    """One extra correction for a validated original at its positive revision limit."""
    return bool(
        review.get("evidence") and not review.get("replacement_of")
        and not review.get("focused_revision_used")
        and review["round"] == review["limit"] > 0
    )


def _check_correction(task_id: str, correction: str, feature_id: str, records: dict, root: Path) -> None:
    """Reject cycles through either declared dependencies or existing review waits."""
    from cascade.feature.recovery import _owned_task

    pending = [correction]
    seen = set()
    while pending:
        child = pending.pop()
        if child == task_id:
            raise ValueError("A correction cannot depend on the waiting Task.")
        if child in seen:
            continue
        seen.add(child)
        meta = _owned_task(child, feature_id=feature_id, root=root).meta
        if child == correction and meta.status in {"completed", "cancelling", "cancelled"}:
            raise ValueError("Choose an unfinished correction Task.")
        if meta.status == "completed":
            continue
        pending.extend(meta.depends_on)
        row = records.get(child, {})
        review = row.get("task_review") or {}
        if row.get("phase") == "reviewing" and review.get("decision") == "wait_for_correction":
            pending.append(review["correction_task_id"])


def correction_pending(review: dict, *, root: Path) -> bool:
    """Hold the validated pair until the named sibling lands on this Feature."""
    from cascade.board.gitutil import _run
    from cascade.feature.recovery import _owned_task

    feature_id = review["feature_id"]
    correction = review["correction_task_id"]
    try:
        target = _owned_task(correction, feature_id=feature_id, root=root).meta
        if successor := review_replacement(target):
            target = _owned_task(successor, feature_id=feature_id, root=root).meta
    except ValueError:
        target = None
    if target is None or target.status == "cancelled" or target.id != correction:
        # A handoff or disappearance can race a sweep. Only change this wait.
        with task_lifecycle_lock(root=root):
            records = _read(root)
            row = records.get(review["task_id"], {})
            if row.get("phase") != "reviewing" or row.get("task_review") != review:
                return True
            if target and target.status != "cancelled":
                row["task_review"]["correction_task_id"] = target.id
            else:
                row["task_review"].update(
                    review_id=uuid4().hex, decision="pending",
                    needs_attention=True, correction_unavailable=True,
                )
            _write(root, records)
        return True
    if target.status != "completed":
        return True
    events, _ = read_events(feature_id, 0, root=root)
    branch = f"feat/{feature_id}"
    for event in reversed(events):
        payload = event.payload
        if (event.type == "TaskMerged" and payload.get("task_id") == correction
                and payload.get("branch") == f"task/{correction}" and payload.get("target_branch") == branch):
            sha = payload.get("merge_sha")
            if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
                return True
            return _run(
                ["merge-base", "--is-ancestor", sha, f"refs/heads/{branch}"], root, check=False,
            ).returncode != 0
    return True


def request_task_review(
    task_id: str, *, root: Path, evidence: dict | None = None, failure: str | None = None,
) -> bool:
    """Coalesce retries while the Feature reviews one delivery or failure."""
    config = read_automation_config(root)
    if not config.enabled:
        return False
    from cascade.task_rollup import invalidate_task_merge, pending_task_merges

    with task_lifecycle_lock(root=root):
        try:
            task = read_doc(task_id, root=root)
        except NotFound:
            return False
        if task.meta.status != "active" or not task.meta.parent or task.meta.tier != "task":
            return False
        if evidence and task_id not in pending_task_merges(root):
            return True
        records = _read(root)
        row = records.setdefault(task_id, {"task_id": task_id})
        previous = row.get("task_review", {})
        if row.get("phase") == "reviewing" and previous.get("decision") == "wait_for_correction":
            return True
        if previous and previous.get("evidence") == evidence and previous.get("failure") == failure:
            if previous["decision"] == "accept":
                return False
            if previous["decision"] == "pending" and row.get("phase") == "reviewing":
                return True
        if failure:
            invalidate_task_merge(task_id, root=root)
        review = {
            "feature_id": task.meta.parent,
            "review_id": uuid4().hex, "task_id": task_id, "evidence": evidence, "failure": failure,
            "round": row.get("revision_count", 0), "limit": config.task_review_rounds,
            "decision": "pending",
        }
        if row.get("focused_revision_used"):
            review["focused_revision_used"] = True
        predecessor = _predecessor(task, records, root)
        if predecessor:
            review.update(replacement_of=predecessor, round=review["limit"])
        prompt = (
            "Inspect the Task plan and git diff {feature_base_sha}...{deliverable_sha} "
            "in your checkout. Accept only if satisfactory. ".format(**evidence)
            if evidence else "The Task attempt failed and cannot be accepted. "
        )
        prompt += "Call review_task with task_id, review_id and decision. "
        if evidence:
            prompt += (
                "If verification depends on an unfinished sibling, choose wait_for_correction "
                "with correction_task_id and feedback describing the checks to repeat after merge. "
            )
        if predecessor:
            prompt += (
                "This is the replacement. Further automatic revisions and replacements are "
                "exhausted. If unsatisfied, investigate and replan the same Task with a "
                "different approach in feedback. Escalate unresolved scope to the Epic team."
            )
        elif review["round"] >= review["limit"]:
            if _can_focus(review):
                prompt += (
                    "If the revisions are converging and a specific correction remains, "
                    "choose focused_revision once to keep this Task and explain the gap. "
                )
            prompt += "Choosing request_changes now replaces the Task. Explain the required change."
        else:
            prompt += "For request_changes, explain the unmet requirement and how to reproduce it."
        if (evidence and previous.get("evidence") == evidence
                and previous.get("decision") in {"request_changes", "focused_revision", "replan"}):
            # Revalidation alone cannot resolve the team's last objection.
            # Retain an actionable review without scheduling another paid turn.
            review.update(needs_attention=True, feedback=previous["feedback"])
            if previous["decision"] == "replan":
                review["unchanged_after_replan"] = True
            else:
                review["unchanged_after_feedback"] = True
        else:
            append_event(task.meta.parent, Event(
                type="TaskReviewRequested", ts=datetime.now(timezone.utc), dest=task.meta.parent,
                payload={**review, "instruction": prompt},
            ), root=root)
        row.update(task_review=review, phase="reviewing", owner_pid=None, owner_start_token=None,
                   last_error=failure, outcome=None)
        _write(root, records)
        return True


def review_task(
    task_id: str, review_id: str, decision: str, feedback: str = "", *,
    feature_id: str, root: Path, correction_task_id: str | None = None,
) -> dict:
    """Record one scoped Architect decision for the current review."""
    from cascade.feature.recovery import _owned_task
    from cascade.task.wiring import invalidate_validated_delivery
    from cascade.task_rollup import delivery_evidence_is_current, pending_delivery_evidence

    if decision not in {"accept", "request_changes", "focused_revision", "replan", "wait_for_correction"}:
        raise ValueError("Choose accept, request_changes, focused_revision, replan or wait_for_correction.")
    if decision != "wait_for_correction" and correction_task_id is not None:
        raise ValueError("Only wait_for_correction takes a correction_task_id.")
    if decision != "accept" and not feedback.strip():
        raise ValueError("Include specific feedback for the correction.")
    with task_lifecycle_lock(root=root):
        task = _owned_task(task_id, feature_id=feature_id, root=root)
        records = _read(root)
        row = records.get(task_id, {})
        review = row.get("task_review", {})
        if not review or review["review_id"] != review_id:
            raise ValueError("This Task review is stale.")
        if review["decision"] != "pending":
            return review
        if task.meta.status != "active" or row["phase"] != "reviewing" or repair_blocker(row):
            raise ValueError("This Task has moved on.")
        evidence = review["evidence"]
        if evidence and (
            evidence != pending_delivery_evidence(task_id, root=root)
            or not delivery_evidence_is_current(task_id, evidence, root=root)
        ):
            raise ValueError("The delivery changed. Cascade will request review after revalidation.")
        if decision == "wait_for_correction":
            if not evidence or not correction_task_id:
                raise ValueError("Waiting requires a validated delivery and a correction_task_id.")
            _check_correction(task_id, correction_task_id, feature_id, records, root)
            for flag in ("needs_attention", "unchanged_after_feedback", "unchanged_after_replan", "correction_unavailable"):
                review.pop(flag, None)
            review.update(decision=decision, feedback=feedback, correction_task_id=correction_task_id)
            _write(root, records)
            return review
        if decision == "accept" and not evidence:
            raise ValueError("Only a validated change can be accepted.")
        if decision != "accept":
            predecessor = review.get("replacement_of") or _predecessor(task, records, root)
            if predecessor and decision != "replan":
                raise ValueError(
                    "Automatic review budget exhausted. Replan this Task with a different approach "
                    "using decision=replan or escalate the scope to the Epic team."
                )
            if decision == "replan":
                if not predecessor:
                    raise ValueError("Replan is reserved for a replacement Task.")
                prior = records.get(predecessor, {}).get("task_review", {})
                if feedback.strip() in {prior.get("feedback", "").strip(), row.get("last_replan", "")}:
                    raise ValueError("Provide a new implementation approach or contact the Epic team.")
                row["last_replan"] = feedback.strip()
            if decision == "focused_revision":
                if not _can_focus(review):
                    raise ValueError(
                        "A focused revision requires a validated original at its positive "
                        "revision limit with the extra correction unused."
                    )
                row["focused_revision_used"] = True
            if decision == "request_changes" and review["round"] >= review["limit"]:
                replacement = _replace_task(task, feedback, root=root)
                review["replacement_id"] = replacement
            else:
                append_event(task_id, Event(
                    type="TaskChangesRequested", ts=datetime.now(timezone.utc), dest=task_id,
                    payload={"task_id": task_id, "review_id": review_id, "feedback": feedback},
                ), root=root)
                if decision == "request_changes":
                    row["revision_count"] = review["round"] + 1
            invalidate_validated_delivery(task_id, root=root)
        review.pop("needs_attention", None)
        review.update(decision=decision, feedback=feedback)
        _write(root, records)
        if decision == "accept":
            mark_awaiting_merge(task_id, root=root)
        elif review.get("replacement_id"):
            from cascade.task.failure import schedule_task_teardown

            mark_terminal(task_id, "failed", error="replaced", root=root)
            schedule_task_teardown(task_id)
        else:
            mark_stall_recovery_queued(task_id, root=root)
        return review


def _replace_task(task: WorkDoc, feedback: str, *, root: Path) -> str:
    """Keep the original branch for reference. Redirect outstanding dependencies."""
    from cascade.feature.mint import _depends_on_section, _mint_task
    from cascade.feature.repair import current_feature_repair_record

    feature_id = task.meta.parent
    assert feature_id
    checkout = feature_checkout_root(feature_id, trunk=root)
    old = task.meta.id
    repair = current_feature_repair_record(feature_id, root=root) or {}
    verifier = old == repair.get("reserved_verifier_task_id")
    new = _mint_task(
        task.meta.title, depends_on=task.meta.depends_on,
        skills=[str(path) for path in task.meta.skills], body_stub=feedback,
        feature_id=feature_id, root=root, replacing=task, repair_verifier=verifier,
        repair_request_id=repair.get("request_id"),
    )
    for child in list_board(checkout).by_id.values():
        if child.parent == feature_id and old in child.depends_on and child.status in {"backlog", "ready_to_plan"}:
            sibling = read_doc(child.id, root=checkout)
            sibling.meta.depends_on = [new if dep == old else dep for dep in child.depends_on]
            sibling.body = sibling.body.replace(
                _depends_on_section(child.depends_on), _depends_on_section(sibling.meta.depends_on), 1
            )
            write_doc(sibling, root=checkout)
    previous = task.meta.path
    task.meta.path = previous.parent.parent / "3_completed" / previous.name
    task.meta.status = "cancelled"
    task.meta.cancellation_reason = f"Feature requested replacement by {new}. {feedback}"
    task.meta.cancelled_at = datetime.now(timezone.utc)
    task.meta.cancellation_step = "complete"
    task.meta.cancellation_request_id = f"task-review:{new}"
    save_doc(task, previous_path=previous, root=checkout)
    return new
