"""War Room integration coverage for human dependency actions."""

from __future__ import annotations

import pytest
import json
import socket
import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from cascade.epic.dependency_approvals import read_installation_approvals
from cascade.epic.dependency_bootstrap import (
    BootstrapEntryScope,
    BootstrapLimits,
    BootstrapScope,
    FeasibilityArtifact,
    create_bootstrap,
    read_bootstrap,
)
from cascade.epic.dependency_manifests import (
    DependencyEntry,
    DependencyManifestDraft,
    EnvironmentIdentity,
    InstallationBinding,
    write_dependency_manifest,
)
from cascade.epic.dependency_runner import (
    OperationFailure,
    OperationObservation,
    OperationRequest,
)
from cascade.war_room.server import serve
from cascade.war_room.dependency_routes import INSTALLATION_APPROVAL_PATH
from tests.support import add_doc, make_repo


class Executor:
    def __init__(self, observations: list[OperationObservation]) -> None:
        self.observations = observations
        self.requests: list[OperationRequest] = []

    def execute(self, request: OperationRequest) -> OperationObservation:
        self.requests.append(request)
        return self.observations.pop(0)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def _server(
    root: Path,
    *,
    executor: Executor | None = None,
) -> Iterator[str]:
    server = serve(
        root=root,
        host="127.0.0.1",
        port=_free_port(),
        dependency_executor=executor,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _post(
    base: str,
    path: str,
    body: dict,
    origin: str | None = None,
) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if origin:
        headers["Origin"] = origin
    request = urllib.request.Request(
        base + path,
        method="POST",
        data=json.dumps(body).encode(),
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def _target() -> EnvironmentIdentity:
    return EnvironmentIdentity(
        "api-ci",
        "container",
        "linux",
        "x86_64",
        runner="api-runner",
        repository="example/cascade",
        worktree="/work/cascade",
        sandbox="container",
        runtime="python-3.12",
        container_digest="sha256:api-runner",
    )


def _prepare(root: Path) -> tuple[DependencyEntry, BootstrapScope]:
    target = _target()
    entry = DependencyEntry(
        dependency_id="dep_tool",
        version="1.2.3",
        source="https://tool.example/1.2.3/tool.tgz",
        digest="sha256:tool",
        target_environment=target,
        install_scope="project-local",
        install_destination=".tools/tool",
        operation="install tool 1.2.3 into .tools/tool",
        cleanup_plan="remove .tools/tool",
        verification_recipe=".tools/tool --version",
        expected_verification_result="tool 1.2.3",
        feasibility_proof_requirements=("adapter_probe",),
        feasibility_proof_references=("adapter_probe",),
        lock_references=("adapter_probe",),
    )
    manifest = write_dependency_manifest(
        "epic_001",
        DependencyManifestDraft(target, None, False, (entry,)),
        root=root,
        expected_revision=0,
    )
    scope = BootstrapScope(
        manifest.revision,
        (
            BootstrapEntryScope(
                entry.dependency_id,
                entry.source,
                entry.integrity_reference or entry.digest,
                entry.operation,
                entry.verification_recipe,
                (entry.install_destination or ".tools/tool",),
                entry.install_destination or ".tools/tool",
                entry.cleanup_plan,
            ),
        ),
        (
            FeasibilityArtifact(
                "adapter_probe",
                "python bootstrap/probe.py",
                target,
                ("bootstrap/probe.py",),
                (".cascade/bootstrap/result.json",),
                "remove probe output",
            ),
        ),
        BootstrapLimits(10, 3, 4096),
    )
    create_bootstrap("epic_001", scope, root=root)
    return entry, scope


def _observation(
    *, failure: OperationFailure | None = None, output: str = "tool 1.2.3"
) -> OperationObservation:
    return OperationObservation(
        _target(),
        1 if failure else 0,
        output,
        "1.2.3",
        "sha256:tool",
        failure,
    )


def test_local_actions_reject_incomplete_or_changed_selection(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Active", tier="epic", status="active")
    entry, _ = _prepare(root)
    binding = InstallationBinding.from_entry(entry).to_dict()
    row = {"dependency_id": entry.dependency_id, "binding": binding}
    body = {"epic_id": "epic_001", "manifest_revision": 1, "entries": [row]}
    executor = Executor([])
    with _server(root, executor=executor) as base:
        assert _post(base, INSTALLATION_APPROVAL_PATH, body, "https://foreign.example")[0] == 403
        assert not read_installation_approvals("epic_001", root=root)
        assert not executor.requests
        assert _post(base, "/api/local_human_session", {})[0] == 404
        for field in binding:
            incomplete = binding.copy()
            del incomplete[field]
            for value in (incomplete, binding | {field: "changed"}):
                status, result = _post(base, INSTALLATION_APPROVAL_PATH, body | {
                    "entries": [row | {"binding": value}]
                })
                assert status in (400, 409)
                assert result["refusal"]["code"]
        for change in ({"entries": []}, {"entries": [row, row]}, {"manifest_revision": 2},
                       {"approver_id": "forged"}):
            assert _post(base, INSTALLATION_APPROVAL_PATH, body | change)[0] in (400, 409)
        assert not read_installation_approvals("epic_001", root=root)


@pytest.mark.parametrize("interrupt", [False, True])
def test_approval_automatically_verifies_and_duplicate_retry_is_deduplicated(
    tmp_path: Path, monkeypatch, interrupt
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Active", tier="epic", status="active")
    entry, scope = _prepare(root)
    executor = Executor(
        [
            _observation(failure=OperationFailure.COMMAND_FAILED),
            _observation(),
            _observation(),
            _observation(output="adapter succeeded"),
        ]
    )
    kickoffs = []
    from cascade.workspace import kickoff

    def run_turn(reason, repo):
        kickoffs.append(reason)
        return True

    monkeypatch.setattr(kickoff, "_kickoff_turn", run_turn)
    monkeypatch.setattr(kickoff, "is_draining", lambda: interrupt)

    with _server(root, executor=executor) as base:
        bootstrap = read_bootstrap("epic_001", root=root)
        assert bootstrap is not None
        review = {
            "epic_id": "epic_001",
            "bootstrap_revision": bootstrap.revision,
            "scope_fingerprint": scope.fingerprint,
            "scope": scope.to_dict(),
        }
        for change in ({"bootstrap_revision": bootstrap.revision + 1},
                       {"scope_fingerprint": "stale"}, {"scope": {}},
                       {"scope": scope.to_dict() | {"manifest_revision": 2}}):
            rejected, refusal = _post(base, "/api/review_dependency_bootstrap", review | change)
            assert rejected in (400, 409)
            assert refusal["refusal"]["code"]
            assert read_bootstrap("epic_001", root=root) == bootstrap
            assert not executor.requests
        review_status, reviewed = _post(
            base,
            "/api/review_dependency_bootstrap",
            review,
        )
        assert review_status == 200
        assert reviewed["dependency_status"]["dependencies"][0][
            "installation_approval"
        ]["state"] == "missing"

        binding = InstallationBinding.from_entry(entry).to_dict()
        approval_status, approved = _post(
            base,
            "/api/approve_dependency_installations",
            {
                "epic_id": "epic_001",
                "manifest_revision": 1,
                "entries": [
                    {"dependency_id": entry.dependency_id, "binding": binding}
                ],
            },
        )
        assert approval_status == 200
        assert approved["dependency_status"]["package_review"]["state"] == "incomplete"
        assert approved["continuation"]["ready"]
        assert approved["continuation"]["planning_status"] == (
            "retry_required" if interrupt else "queued"
        )
        assert not approved["continuation"]["planning_resumed"]
        assert kickoff.wait_for_background_kickoffs()
        assert len(kickoffs) == int(not interrupt)
        interrupt = False
        assert len(executor.requests) == 4  # No separate ping required.
        approval = approved["approvals"][0]
        assert approval["approver_id"] == "local:operator"

    with _server(root, executor=executor) as base:
        status, replay = _post(base, INSTALLATION_APPROVAL_PATH, {
            "epic_id": "epic_001", "manifest_revision": 1,
            "entries": [{"dependency_id": entry.dependency_id, "binding": binding}],
        }, origin=base)
        assert status == 200
        assert replay["approvals"] == [approval]
        assert len(executor.requests) == 4
        assert kickoff.wait_for_background_kickoffs()
        assert len(kickoffs) == 1
        assert len(list((root / ".cascade" / "dependency_operation_locks").glob("*.handed-off"))) == 1
        status, repeated = _post(base, "/api/approve_dependency_installations", {
            "epic_id": "epic_001", "manifest_revision": 1,
            "entries": [{"dependency_id": entry.dependency_id, "binding": binding}],
        }, origin=base)
        assert status == 200
        assert repeated["continuation"]["planning_status"] == "submitted"
        assert repeated["approvals"] == [approval]
        assert kickoff.wait_for_background_kickoffs()
        assert len(kickoffs) == 1
        ping_body = {
            "epic_id": "epic_001",
            "request_id": "ping-api-1",
            "approval_references": {
                entry.dependency_id: approval["approval_id"]
            },
        }
        ping_status, pinged = _post(
            base, "/api/ping_dependency_team", ping_body
        )
        duplicate_status, duplicate = _post(
            base, "/api/ping_dependency_team", ping_body
        )

    assert kickoff.wait_for_background_kickoffs()
    assert ping_status == duplicate_status == 200
    assert pinged["ping"]["ready"] is True
    assert duplicate["ping"]["deduplicated"] is True
    assert len(executor.requests) == 4
    assert len(kickoffs) == 2  # Approval continuation and explicit later retry.
