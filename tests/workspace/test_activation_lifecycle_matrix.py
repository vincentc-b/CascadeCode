"""Cross-cutting durable activation and replay invariants.

Successful worker-only and full-pair process replacement live in their focused
real-process suites.  This matrix exercises the shared journal boundary at each
interruptible stage and proves that adopting it cannot rewrite unrelated work
ownership state.
"""

from __future__ import annotations

import json
import multiprocessing
from datetime import datetime, timezone
from pathlib import Path
from typing import cast

import pytest

from cascade.workspace.lock import SupervisorLock
from cascade.workspace.supervisor_transition import (
    SupervisorTransitionWriter,
    read_supervisor_transition_projection,
)
from cascade.workspace.upgrade_candidate import PreparedCandidate
from cascade.board.store import read_doc
from cascade.task.action_recovery import (
    _claim_resume_attempt,
    create_or_load_action,
    load_action,
)
from cascade.task.execution import execution_view, mark_queued
from cascade.task.graph import ensure_task_graph, ingest_queue
from cascade.task.incident_budget import (
    bind_incident_budget,
    read_incident_budget,
    reserve_incident_operation,
)
from cascade.task.checkpoint import checkpoint_path, thread_config
from cascade.watchdog.events import append_event, read_events
from cascade.watchdog.types import Event
from tests.support import add_doc


_STAGES = ("prepared", "draining", "drained", "activating", "ready", "verified")
_TASK_ID = "task_001"
_FEATURE_ID = "feat_001"
_ACTION_ID = f"{_TASK_ID}:review-validation"
_INCIDENT_OPERATION_ID = "validator:upgrade-ownership"


def configure_split_tracking(product: Path, tracking: Path) -> None:
    config = product / "cascade.toml"
    text = config.read_text(encoding="utf-8")
    config.write_text(
        f'tracking_repository = "{tracking.resolve()}"\n{text}', encoding="utf-8"
    )


def seed_durable_upgrade_ownership(tracking: Path) -> dict[str, object]:
    """Seed canonical work stores which an upgrade must never adopt or rewrite."""

    for tier in ("epics", "features", "tasks"):
        for column in ("1_backlog", "2_active", "3_completed"):
            (tracking / "docs" / tier / column).mkdir(parents=True, exist_ok=True)
    add_doc(
        tracking,
        id="epic_001",
        title="Upgrade ownership epic",
        tier="epic",
        status="active",
        children=[_FEATURE_ID],
    )
    add_doc(
        tracking,
        id=_FEATURE_ID,
        title="Upgrade ownership feature",
        tier="feature",
        status="active",
        parent="epic_001",
        children=[_TASK_ID],
    )
    add_doc(
        tracking,
        id=_TASK_ID,
        title="Pending durable delivery",
        tier="task",
        status="blocked",
        parent=_FEATURE_ID,
    )

    append_event(
        _TASK_ID,
        Event(
            type="TaskDispatched",
            ts=datetime(2026, 11, 29, tzinfo=timezone.utc),
            payload={"task_id": _TASK_ID, "feature_id": _FEATURE_ID, "by": "boss"},
            dest=_TASK_ID,
        ),
        root=tracking,
    )
    ingested = ingest_queue(_TASK_ID, root=tracking, feature_id=_FEATURE_ID)
    append_event(
        _TASK_ID,
        Event(
            type="TeamMessage",
            ts=datetime(2026, 11, 29, 0, 0, 1, tzinfo=timezone.utc),
            payload={"instruction": "Retain this pending delivery."},
            dest=_TASK_ID,
        ),
        root=tracking,
    )
    mark_queued(_TASK_ID, root=tracking)

    action = create_or_load_action(
        _ACTION_ID,
        "review_validation",
        root=tracking,
        attempt_bound=2,
        owning_team={"kind": "feature_team", "work_id": _FEATURE_ID},
        evidence={"review_id": "review-ownership-1"},
    )
    budget = bind_incident_budget(
        _ACTION_ID,
        _ACTION_ID,
        action["incident"]["authoritative_generation"],
        {"review_id": "review-ownership-1"},
        root=tracking,
    )
    claimed = _claim_resume_attempt(_ACTION_ID, root=tracking)
    assert claimed is not None
    action = claimed[0]
    reservation = reserve_incident_operation(
        _ACTION_ID,
        _INCIDENT_OPERATION_ID,
        "validator",
        {"tool_attempts": 1, "process_seconds": 30},
        action["execution_claim"]["claim_id"],
        1,
        root=tracking,
    )
    assert reservation.admitted and reservation.permit is not None
    assert budget["incident_id"] == _ACTION_ID
    assert ingested["last_queue_offset"] > 0
    return durable_upgrade_ownership_snapshot(tracking)


def durable_upgrade_ownership_snapshot(tracking: Path) -> dict[str, object]:
    """Return stable identities and cursor positions from canonical stores."""

    graph = ensure_task_graph(_TASK_ID, root=tracking, feature_id=_FEATURE_ID)
    state = graph.get_state(thread_config(_TASK_ID)).values
    cursor = int(state["last_queue_offset"])
    pending, queue_end = read_events(_TASK_ID, cursor, root=tracking)
    action = load_action(_ACTION_ID, root=tracking)
    budget = read_incident_budget(_ACTION_ID, root=tracking)
    execution = execution_view(_TASK_ID, root=tracking)
    assert action is not None and budget is not None and execution is not None
    claim = action["execution_claim"]
    operation = budget["operations"][_INCIDENT_OPERATION_ID]
    owner = read_doc(_TASK_ID, root=tracking).meta.path
    assert checkpoint_path(_TASK_ID, root=tracking).is_file()
    return {
        "owner": str(owner.resolve()),
        "cursor": cursor,
        "queue_end": queue_end,
        "pending_types": [event.type for event in pending],
        "checkpoint_messages": len(state["messages"]),
        "execution": {
            key: execution[key] for key in ("task_id", "attempt", "phase", "outcome")
        },
        "action": {
            "action_id": action["action_id"],
            "attempt_count": action["attempt_count"],
            "recovery_state": action["recovery_state"],
            "claim_id": claim["claim_id"],
            "generation": action["incident"]["authoritative_generation"],
        },
        "incident": {
            "incident_id": budget["incident_id"],
            "operation_id": operation["operation_id"],
            "claim_id": operation["claim_id"],
            "state": operation["state"],
            "reserved": operation["reserved"],
        },
    }


def _candidate(root: Path) -> PreparedCandidate:
    target = root / "product"
    tracking = root / "tracking"
    target.mkdir(exist_ok=True)
    tracking.mkdir(exist_ok=True)
    return cast(
        PreparedCandidate,
        {
            "version": 1,
            "request_id": "matrix-activation",
            "kind": "source",
            "workspace_root": str(root.resolve()),
            "target_root": str(target.resolve()),
            "tracking_root": str(tracking.resolve()),
            "host": "127.0.0.1",
            "port": 8765,
            "configuration_digest": "c" * 64,
            "executable": "/usr/bin/python3",
            "executable_sha256": "e" * 64,
            "source_revision": "1" * 40,
            "source_digest": "s" * 64,
            "environment_root": None,
            "environment_digest": None,
            "artifact_digest": None,
            "import_closure_digest": None,
            "authority_reference": "authority-1",
            "activation_target": None,
            "candidate_offer": {"version": 1},
            "candidate_digest": "d" * 64,
            "preflight": {"source_root": str(target.resolve())},
            "compatibility": {"decision": "full_launcher_required"},
            "prepared_at": "2026-11-29T00:00:00+00:00",
            "deployment_verified": False,
        },
    )


def _interrupt_at(root_value: str, stage: str) -> None:
    import cascade.workspace.supervisor_transition as transitions

    root = Path(root_value)
    transitions.recheck_prepared_candidate = lambda _candidate, **_kwargs: None
    lock = SupervisorLock(root)
    lock.acquire(blocking=False)
    writer = SupervisorTransitionWriter(root, lock, launcher_incarnation="1" * 32)
    writer.request("matrix-activation", _candidate(root), {"manifest_id": "authority-1"})
    for next_stage in _STAGES[1 : _STAGES.index(stage) + 1]:
        if next_stage == "activating":
            writer.charge_activation_start()
        writer.persist_stage(next_stage)  # type: ignore[arg-type]
    # Process exit is the interruption.  The kernel releases the flock while
    # the journal and unrelated durable state remain on disk.


@pytest.mark.parametrize("interrupted_stage", _STAGES)
def test_process_interruption_replay_preserves_work_state_and_safe_projection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    interrupted_stage: str,
) -> None:
    tracking = tmp_path / "tracking"
    tracking.mkdir()
    before = seed_durable_upgrade_ownership(tracking)

    context = multiprocessing.get_context("fork")
    process = context.Process(target=_interrupt_at, args=(str(tmp_path), interrupted_stage))
    process.start()
    process.join(10)
    assert process.exitcode == 0

    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.recheck_prepared_candidate",
        lambda _candidate, **_kwargs: None,
    )
    lock = SupervisorLock(tmp_path)
    lock.acquire(blocking=False)
    try:
        writer = SupervisorTransitionWriter(
            tmp_path, lock, launcher_incarnation="2" * 32, generation=1
        )
        resumed = writer.adopt_for_resume("matrix-activation")
        assert resumed["stage"] == interrupted_stage
        assert resumed["candidate"]["target_root"] == str((tmp_path / "product").resolve())
        assert resumed["candidate"]["tracking_root"] == str((tmp_path / "tracking").resolve())
        assert resumed["candidate"]["host"] == "127.0.0.1"
        assert resumed["candidate"]["port"] == 8765
        assert resumed["candidate"]["configuration_digest"] == "c" * 64

        projection = read_supervisor_transition_projection(tmp_path)
        assert projection is not None
        assert projection["candidate_identity"] == "d" * 64
        assert projection["current_identity"] is None
        assert projection["stage"] == interrupted_stage
        assert projection["remaining_activation_starts"] == (
            2 if interrupted_stage in {"activating", "ready", "verified"} else 3
        )
        encoded = json.dumps(projection, sort_keys=True)
        for forbidden in ("receipts", "writer_fence", "authority-1", str(tmp_path)):
            assert forbidden not in encoded
    finally:
        lock.release()

    assert durable_upgrade_ownership_snapshot(tracking) == before
