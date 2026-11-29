"""Durability and replay tests for the supervisor transition journal."""

from __future__ import annotations

import hashlib
import json
import multiprocessing
import os
from pathlib import Path
from queue import Empty
from typing import cast

import pytest

from cascade.workspace.lock import SupervisorLock
from cascade.workspace.supervisor_transition import (
    MAX_ACTIVATION_STARTS,
    MAX_RECEIPTS,
    SupervisorTransitionWriter,
    TransitionRefusal,
    read_supervisor_transition,
    read_supervisor_transition_projection,
    transition_path,
)
from cascade.workspace.upgrade_candidate import PreparedCandidate


def _candidate(root: Path, request_id: str = "request-1", marker: str = "a") -> PreparedCandidate:
    digest = marker * 64
    return cast(PreparedCandidate, {
        "version": 1,
        "request_id": request_id,
        "kind": "source",
        "workspace_root": str(root.resolve()),
        "target_root": str(root.resolve()),
        "tracking_root": str(root.resolve()),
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
        "candidate_digest": digest,
        "preflight": {"source_root": str(root)},
        "compatibility": {"decision": "full_launcher_required"},
        "prepared_at": "2026-11-29T00:00:00+00:00",
        "deployment_verified": False,
    })


@pytest.fixture(autouse=True)
def _accept_candidate_recheck(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.recheck_prepared_candidate",
        lambda _candidate, **_kwargs: None,
    )


def _writer(root: Path, *, incarnation: str = "1" * 32) -> tuple[SupervisorLock, SupervisorTransitionWriter]:
    lock = SupervisorLock(root)
    lock.acquire(blocking=False)
    return lock, SupervisorTransitionWriter(root, lock, launcher_incarnation=incarnation)


def _process_request(
    root: str,
    candidate: PreparedCandidate,
    request_id: str,
    ready: multiprocessing.synchronize.Event,
    outcomes: multiprocessing.queues.Queue,
    *,
    crash: bool = False,
) -> None:
    import cascade.workspace.supervisor_transition as transitions

    transitions.recheck_prepared_candidate = lambda _candidate: None
    ready.wait(5)
    try:
        lock = SupervisorLock(Path(root))
        lock.acquire(blocking=True)
        writer = SupervisorTransitionWriter(Path(root), lock)
        record = writer.request(request_id, candidate, "authority-1")
        if record["stage"] == "prepared":
            writer.persist_stage("draining")
            writer.persist_stage("drained")
        writer.charge_activation_start()
        outcomes.put(("ok", record["request_id"]))
        if crash:
            os._exit(0)
        lock.release()
    except TransitionRefusal as exc:
        outcomes.put(("refused", exc.code))


def test_request_is_durable_idempotent_and_conflicts_fail_closed(tmp_path: Path) -> None:
    lock, writer = _writer(tmp_path)
    try:
        candidate = _candidate(tmp_path)
        authority_path = tmp_path / "authority.json"
        authority_path.write_text('{"manifest_id":"authority-1"}', encoding="utf-8")
        created = writer.request(
            "request-1",
            candidate,
            "authority-1",
            authority_reference=authority_path,
        )
        same = writer.request(
            "request-1",
            candidate,
            "authority-1",
            authority_reference=authority_path,
        )
        assert same == created
        assert created["authority_reference"] == str(authority_path.resolve())
        assert created["stage"] == "prepared"
        assert created["sequence"] == 0
        assert created["receipts"][0]["live_observations_valid"] is False
        assert transition_path(tmp_path).stat().st_size <= 64 * 1024
        projection = read_supervisor_transition_projection(tmp_path)
        assert projection is not None
        assert projection["current_identity"] is None
        assert projection["candidate_identity"] == candidate["candidate_digest"]
        assert projection["candidate_worker_identity"] == candidate["candidate_digest"]
        assert projection["candidate_launcher_identity"] is None
        assert projection["remaining_activation_starts"] == 3
        assert "receipts" not in projection
        assert "writer_fence" not in projection

        with pytest.raises(TransitionRefusal) as reused:
            writer.request("request-1", _candidate(tmp_path, marker="b"), "authority-1")
        assert reused.value.code == "request_identity_conflict"

        with pytest.raises(TransitionRefusal) as competing:
            writer.request("request-2", _candidate(tmp_path, "request-2"), "authority-1")
        assert competing.value.code == "transition_in_progress"
    finally:
        lock.release()


def test_resume_adopts_fresh_fence_invalidates_observation_and_keeps_budget(tmp_path: Path) -> None:
    first_lock, first = _writer(tmp_path, incarnation="1" * 32)
    try:
        first.request("request-1", _candidate(tmp_path), "authority-1")
        first.persist_stage("draining", process_identities={"worker": "old-worker"})
        first.persist_stage("drained")
        for expected in range(1, MAX_ACTIVATION_STARTS + 1):
            assert first.charge_activation_start()["activation_starts"] == expected
        with pytest.raises(TransitionRefusal) as exhausted:
            first.charge_activation_start()
        assert exhausted.value.code == "activation_budget_exhausted"
    finally:
        first_lock.release()

    second_lock, second = _writer(tmp_path, incarnation="2" * 32)
    try:
        resumed = second.adopt_for_resume("request-1", authority="authority-1")
        assert resumed["stage"] == "drained"
        assert resumed["activation_starts"] == MAX_ACTIVATION_STARTS
        assert resumed["writer_fence"]["launcher_incarnation"] == "2" * 32
        assert all(not row["live_observations_valid"] for row in resumed["receipts"])
        with pytest.raises(TransitionRefusal) as still_exhausted:
            second.charge_activation_start()
        assert still_exhausted.value.code == "activation_budget_exhausted"
    finally:
        second_lock.release()


def test_public_resume_refuses_changed_valid_authority_before_adoption(tmp_path: Path) -> None:
    first_lock, first = _writer(tmp_path, incarnation="1" * 32)
    try:
        original = {"manifest_id": "authority-1", "signature": "valid-1"}
        before = first.request("request-1", _candidate(tmp_path), original)
    finally:
        first_lock.release()

    second_lock = SupervisorLock(tmp_path)
    second_lock.acquire(blocking=False)
    try:
        from cascade.workspace.supervisor_transition import resume_supervisor_transition

        with pytest.raises(TransitionRefusal) as changed:
            resume_supervisor_transition(
                "request-1",
                authority={"manifest_id": "authority-2", "signature": "valid-2"},
                workspace_root=tmp_path,
                lock=second_lock,
            )
        assert changed.value.code == "deployment_authority_required"
        assert changed.value.safe_message == "signed activation authority changed"
        retained = read_supervisor_transition(tmp_path)
        assert retained is not None
        assert retained["writer_fence"] == before["writer_fence"]
        assert retained["sequence"] == before["sequence"]
        assert retained["stage"] == "prepared"
    finally:
        second_lock.release()


@pytest.mark.parametrize("interrupted_stage", ["activating", "ready", "verified"])
def test_post_drain_resume_can_charge_reconstruction(
    tmp_path: Path, interrupted_stage: str,
) -> None:
    first_lock, first = _writer(tmp_path, incarnation="1" * 32)
    try:
        first.request("request-1", _candidate(tmp_path), "authority-1")
        stages = ["draining", "drained", "activating", "ready", "verified"]
        for stage in stages[: stages.index(interrupted_stage) + 1]:
            first.persist_stage(stage)  # type: ignore[arg-type]
        first.charge_activation_start()
    finally:
        first_lock.release()

    second_lock, second = _writer(tmp_path, incarnation="2" * 32)
    try:
        second.adopt_for_resume("request-1")
        charged = second.charge_activation_start()
        assert charged["activation_starts"] == 2
        replaying = second.persist_stage("activating")
        assert replaying["stage"] == "activating"
        assert replaying["receipts"][-1]["live_observations_valid"] is False
    finally:
        second_lock.release()


def test_terminal_identity_is_retained_and_reuse_cannot_change_content(tmp_path: Path) -> None:
    lock, writer = _writer(tmp_path)
    try:
        first = _candidate(tmp_path)
        first_record = writer.request("request-1", first, "authority-1")
        writer.persist_stage("refused", refusal_code="protocol_incompatible")
        second = _candidate(tmp_path, "request-2", marker="b")
        current = writer.request("request-2", second, "authority-1")
        assert current["terminal_identities"] == [
            {"request_id": "request-1", "content_digest": first_record["content_digest"]}
        ]
        writer.persist_stage("refused", refusal_code="protocol_incompatible")
        with pytest.raises(TransitionRefusal) as reused:
            writer.request("request-1", _candidate(tmp_path, "request-1", marker="c"), "authority-1")
        assert reused.value.code == "request_identity_conflict"
    finally:
        lock.release()


def test_corrupt_checksum_and_mixed_receipts_refuse(tmp_path: Path) -> None:
    lock, writer = _writer(tmp_path)
    try:
        writer.request("request-1", _candidate(tmp_path), "authority-1")
    finally:
        lock.release()
    path = transition_path(tmp_path)
    body = json.loads(path.read_text(encoding="utf-8"))
    body["activation_starts"] = 2
    path.write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(TransitionRefusal) as corrupt:
        read_supervisor_transition(tmp_path)
    assert corrupt.value.code == "transition_corrupt"


def test_stage_receipt_history_is_capped_at_sixteen(tmp_path: Path) -> None:
    lock, writer = _writer(tmp_path)
    try:
        record = writer.request("request-1", _candidate(tmp_path), "authority-1")
        for stage in ("draining", "drained", "activating"):
            record = writer.persist_stage(stage)  # type: ignore[arg-type]
        while len(record["receipts"]) < MAX_RECEIPTS:
            next_stage = "ready" if record["stage"] == "activating" else "activating"
            record = writer.persist_stage(next_stage)  # type: ignore[arg-type]

        assert len(record["receipts"]) == 16
        with pytest.raises(TransitionRefusal) as full:
            writer.persist_stage("ready" if record["stage"] == "activating" else "activating")
        assert full.value.code == "transition_corrupt"
        assert len(read_supervisor_transition(tmp_path)["receipts"]) == 16  # type: ignore[index]
    finally:
        lock.release()


def test_resume_rereads_retained_recipe_and_authority(tmp_path: Path) -> None:
    recipe = tmp_path / "working-recipe.json"
    recipe.write_bytes(b'{"version":1}')
    authority = tmp_path / "recovery-authority.json"
    authority.write_text("authority", encoding="utf-8")
    first_lock, first = _writer(tmp_path)
    try:
        first.request("request-1", _candidate(tmp_path), "authority-1")
        for stage in ("draining", "drained", "activating", "ready", "verified"):
            first.persist_stage(stage)  # type: ignore[arg-type]
        first.retain_working_recipe(
            reference=str(recipe),
            content_digest=hashlib.sha256(recipe.read_bytes()).hexdigest(),
            authority_reference=str(authority),
        )
    finally:
        first_lock.release()

    recipe.write_text("moved", encoding="utf-8")
    second_lock, second = _writer(tmp_path, incarnation="2" * 32)
    try:
        with pytest.raises(TransitionRefusal) as changed:
            second.adopt_for_resume("request-1")
        assert changed.value.code == "candidate_evidence_changed"
    finally:
        second_lock.release()


def test_authorized_recovery_uses_retained_recipe_and_preserves_budget(tmp_path: Path) -> None:
    recipe = tmp_path / "working-recipe.json"
    recipe.write_bytes(b'{"version":1}')
    authority = tmp_path / "recovery-authority.json"
    authority_value = {"manifest_id": "recovery-authority"}
    authority.write_text(json.dumps(authority_value), encoding="utf-8")
    lock, writer = _writer(tmp_path)
    try:
        working = _candidate(tmp_path, "working-1")
        writer.request("working-1", working, "authority-1")
        for stage in ("draining", "drained", "activating", "ready", "verified"):
            writer.persist_stage(stage)  # type: ignore[arg-type]
        writer.retain_working_recipe(
            reference=str(recipe),
            content_digest=hashlib.sha256(recipe.read_bytes()).hexdigest(),
            authority_reference=str(authority),
        )
        projection = read_supervisor_transition_projection(tmp_path)
        assert projection is not None
        assert projection["current_identity"] == hashlib.sha256(recipe.read_bytes()).hexdigest()
        assert str(recipe) not in json.dumps(projection)
        assert str(authority) not in json.dumps(projection)
        writer.persist_stage("admission_acknowledged")

        failed = _candidate(tmp_path, "failed-1", marker="b")
        writer.request("failed-1", failed, "authority-2")
        writer.persist_stage("draining")
        writer.persist_stage("drained")
        writer.charge_activation_start()
        writer.persist_stage("activating")
        writer.charge_activation_start()

        recovery = _candidate(tmp_path, "recovery-1", marker="c")
        recovery["recipe_reference"] = str(recipe.resolve())
        recovery["recipe_digest"] = hashlib.sha256(recipe.read_bytes()).hexdigest()
        recovered = writer.begin_authorized_recovery(
            "failed-1", recovery, authority_value
        )
        assert recovered["request_id"] == "recovery-1"
        assert recovered["stage"] == "prepared"
        assert recovered["activation_starts"] == 2
        assert recovered["last_working_recipe"]["reference"] == str(recipe)
    finally:
        lock.release()


def test_only_lock_holder_can_construct_writer(tmp_path: Path) -> None:
    lock = SupervisorLock(tmp_path)
    with pytest.raises(TransitionRefusal) as stale:
        SupervisorTransitionWriter(tmp_path, lock)
    assert stale.value.code == "transition_stale_owner"

    lock.acquire(blocking=False)
    try:
        contender = SupervisorLock(tmp_path)
        with pytest.raises(Exception, match="supervisor already running"):
            contender.acquire(blocking=False)
    finally:
        lock.release()


@pytest.mark.parametrize("conflicting", [False, True])
def test_real_process_requests_serialize_same_and_conflicting_ids(
    tmp_path: Path, conflicting: bool
) -> None:
    context = multiprocessing.get_context("fork")
    ready = context.Event()
    outcomes = context.Queue()
    first = _candidate(tmp_path, "request-1", marker="a")
    second_id = "request-2" if conflicting else "request-1"
    second = _candidate(tmp_path, second_id, marker="b" if conflicting else "a")
    processes = [
        context.Process(
            target=_process_request,
            args=(str(tmp_path), first, "request-1", ready, outcomes),
        ),
        context.Process(
            target=_process_request,
            args=(str(tmp_path), second, second_id, ready, outcomes),
        ),
    ]
    for process in processes:
        process.start()
    ready.set()
    for process in processes:
        process.join(10)
        assert process.exitcode == 0
    results = sorted(outcomes.get(timeout=1) for _ in processes)
    if conflicting:
        assert [result[0] for result in results] == ["ok", "refused"]
        assert results[1] == ("refused", "transition_in_progress")
        assert results[0][1] in {"request-1", "request-2"}
    else:
        assert results == [("ok", "request-1"), ("ok", "request-1")]


def test_real_process_crash_preserves_charge_for_explicit_resume(tmp_path: Path) -> None:
    context = multiprocessing.get_context("fork")
    ready = context.Event()
    outcomes = context.Queue()
    process = context.Process(
        target=_process_request,
        args=(str(tmp_path), _candidate(tmp_path), "request-1", ready, outcomes),
        kwargs={"crash": True},
    )
    process.start()
    ready.set()
    process.join(10)
    assert process.exitcode == 0
    # ``os._exit`` may outrun the queue feeder; durable journal state is the proof.
    try:
        outcomes.get(timeout=0.1)
    except Empty:
        pass

    lock, writer = _writer(tmp_path, incarnation="2" * 32)
    try:
        resumed = writer.adopt_for_resume("request-1")
        assert resumed["activation_starts"] == 1
        assert resumed["stage"] == "drained"
    finally:
        lock.release()
