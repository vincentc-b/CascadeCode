"""Launcher ownership routing for prepared supervisor transitions."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import cast

import pytest

from cascade.workspace.launcher import (
    LauncherTransitionRequest,
    activate_launcher_transition,
)
from cascade.workspace.launcher_protocol import ProtocolOffer
from cascade.workspace.runtime_identity import RuntimeAuthority
from cascade.workspace.upgrade_candidate import PreparedCandidate


@pytest.mark.parametrize("decision", ["worker_only", "full_launcher_required"])
@pytest.mark.parametrize("resume", [False, True])
def test_live_launcher_routes_supported_request_or_resume_to_compatible_coordinator(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decision: str,
    resume: bool,
) -> None:
    candidate = cast(
        PreparedCandidate,
        {
            "request_id": "route-1",
            "workspace_root": str(tmp_path.resolve()),
            "candidate_offer": {"version": 1},
        },
    )
    request = LauncherTransitionRequest(
        prepared_candidate=candidate, authority={"manifest_id": "authority-1"}, resume=resume
    )
    calls: list[tuple[str, object]] = []
    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.request_supervisor_transition",
        lambda request_id, prepared, authority, **kwargs: calls.append(("request", request_id)),
    )
    monkeypatch.setattr(
        "cascade.workspace.supervisor_transition.resume_supervisor_transition",
        lambda request_id, **kwargs: calls.append(
            ("resume", (request_id, kwargs["authority"]))
        ),
    )
    monkeypatch.setattr(
        "cascade.workspace.launcher.assess_protocol_compatibility",
        lambda launcher, prepared: {
            "decision": decision,
            "prerequisite_code": None,
            "message": decision,
        },
    )
    sentinel = object()
    monkeypatch.setattr(
        "cascade.workspace.worker_activation.activate_worker_only",
        lambda **kwargs: calls.append(
            ("worker", (kwargs["prepared_candidate"], kwargs["resume"]))
        ) or sentinel,
    )
    monkeypatch.setattr(
        "cascade.workspace.full_pair_activation.activate_full_pair",
        lambda **kwargs: calls.append(
            ("full", (kwargs["prepared_candidate"], kwargs["resume"]))
        ) or sentinel,
    )

    result = activate_launcher_transition(
        request,
        workspace_root=tmp_path,
        listen_fd=17,
        lock=cast(object, object()),
        lock_token=str(tmp_path / ".cascade" / "supervisor.lock"),
        old_worker=cast(subprocess.Popen[bytes], object()),
        old_process_group=99,
        launcher_offer=cast(ProtocolOffer, {"version": 1}),
        runtime_authority=cast(RuntimeAuthority, {"manifest_id": "authority-1"}),
        runtime_authority_key=tmp_path / "authority.key",
        expected_capability_generation="generation-1",
    )

    assert result is sentinel
    assert calls[0] == (
        ("resume", ("route-1", request.authority))
        if resume
        else ("request", "route-1")
    )
    assert calls[1][0] == ("worker" if decision == "worker_only" else "full")
    assert calls[1][1] == (candidate, resume)


def test_live_launcher_refuses_activation_without_current_authority(tmp_path: Path) -> None:
    candidate = cast(
        PreparedCandidate,
        {
            "request_id": "route-1",
            "workspace_root": str(tmp_path.resolve()),
            "candidate_offer": {"version": 1},
        },
    )
    with pytest.raises(Exception, match="current runtime authority"):
        activate_launcher_transition(
            LauncherTransitionRequest(candidate, authority={}),
            workspace_root=tmp_path,
            listen_fd=17,
            lock=cast(object, object()),
            lock_token="lock",
            old_worker=cast(subprocess.Popen[bytes], object()),
            old_process_group=99,
            launcher_offer=cast(ProtocolOffer, {"version": 1}),
            runtime_authority=None,
            runtime_authority_key=None,
            expected_capability_generation="generation-1",
        )
