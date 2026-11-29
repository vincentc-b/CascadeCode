"""Cross-cutting durable activation and replay invariants.

Successful worker-only and full-pair process replacement live in their focused
real-process suites.  This matrix exercises the shared journal boundary at each
interruptible stage and proves that adopting it cannot rewrite unrelated work
ownership state.
"""

from __future__ import annotations

import json
import multiprocessing
from pathlib import Path
from typing import cast

import pytest

from cascade.workspace.lock import SupervisorLock
from cascade.workspace.supervisor_transition import (
    SupervisorTransitionWriter,
    read_supervisor_transition_projection,
)
from cascade.workspace.upgrade_candidate import PreparedCandidate


_STAGES = ("prepared", "draining", "drained", "activating", "ready", "verified")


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
    transitions.recheck_prepared_candidate = lambda _candidate: None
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
    durable = {
        "queue.jsonl": b'{"task":"task-1","cursor":7}\n',
        "graph-checkpoint.json": b'{"next":"review","ordinal":4}\n',
        "executions.json": b'{"claim":"claim-1","attempt":2}\n',
        "incidents.json": b'{"incident":"incident-1","state":"open"}\n',
    }
    state = tmp_path / ".cascade"
    state.mkdir()
    for name, payload in durable.items():
        (state / name).write_bytes(payload)

    context = multiprocessing.get_context("fork")
    process = context.Process(target=_interrupt_at, args=(str(tmp_path), interrupted_stage))
    process.start()
    process.join(10)
    assert process.exitcode == 0

    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.recheck_prepared_candidate",
        lambda _candidate: None,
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

    for name, payload in durable.items():
        assert (state / name).read_bytes() == payload
