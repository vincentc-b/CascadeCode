"""Real Git application through Boss's pre-review and accepted-review gates."""

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

import pytest

from cascade.board.store import move_doc
from cascade.boss.epic_complete import _epic_finalization_blocker, _merged_epic_review_landed
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.review import (
    EpicReviewSnapshot, EpicTrunkPreflightError, _epic_merge_observation,
    epic_review_snapshot, persist_epic_review_snapshot, preflight_epic_review_trunk,
)
from cascade.task.action_recovery import create_or_load_action, load_action
from cascade.task.operator_decisions import decision_generation
from cascade.tracking import MergeRequest
from cascade.workspace import operator_checkout_application as application
from cascade.workspace.branch_synchronization import inspect_operator_trunk
from cascade.workspace.integration_worktree import create_integration_worktree
from cascade.workspace.operator_checkout_recovery import (
    capture_operator_checkout, reconstruct_operator_checkout, rehearse_operator_checkout,
)
from cascade.workspace.operator_decisions import publish_operator_request, submit_operator_answer
from tests.support import add_doc
from tests.test_epic_review_state import _green_post_merge_ci
from tests.workspace.test_closeout_workspace import _remote_operator
from tests.workspace.test_operator_checkout_recovery import commit, git

EPIC = "epic_001"
ACTION = "original-checkout-action"
OBJECTIVE = "Reconcile the Epic operator checkout"


def owner(root):
    add_doc(root, id=EPIC, tier="epic", title="Delivery", status="active")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    (root / "feature.txt").write_text("first\n" + "middle\n" * 10 + "last\n")
    base = commit(root, "admit Epic owner")
    git(root, "push", "-q", "origin", "main")
    entry = create_integration_worktree("epic", EPIC, branch=f"epic/{EPIC}", base_ref=base, trunk=root)
    return entry, base


def authorize(root, scope, *, gate=application.REVIEW_PREFLIGHT, accepted=None, answer=True):
    capture = capture_operator_checkout(
        root=root, inspection=inspect_operator_trunk(root=root, accepted_sha=accepted),
        owner_id=EPIC, objective=OBJECTIVE, original_gate=gate,
    )
    rehearsal = rehearse_operator_checkout(root=root, capture_id=capture.capture_id, scope_paths=scope)
    assert rehearsal.prerequisite is None
    action = create_or_load_action(
        ACTION, "checkout_fixture", root=root, attempt_bound=1,
        owning_team={"kind": "epic_team", "work_id": EPIC}, evidence={"affected_work_id": EPIC},
    )
    generation = decision_generation(action)
    evidence_ref = application.checkout_application_evidence(gate, capture.capture_id, rehearsal.rehearsal_id)
    published = publish_operator_request(
        ACTION, root=root, owner_id=EPIC, role="epic_manager", generation=generation,
        presentation={
            "objective": OBJECTIVE, "decision": "Apply the private checkout rehearsal?",
            "affected_ids": [EPIC], "evidence_ref": evidence_ref, "text_limit": 0,
            "choices": [{
                "id": "apply_checkout_rehearsal", "label": "Apply locally",
                "consequence": "Retain originals and apply the exact local checkout result.",
            }],
        },
    )
    assert published["status"] == "waiting", published
    if answer:
        accept(root, published["request"])
    return capture, rehearsal, published["request"]


def accept(root, request):
    result = submit_operator_answer(
        ACTION, request["request_id"], generation=request["generation"],
        evidence_ref=request["evidence_ref"], answer={"choice_id": "apply_checkout_rehearsal"},
        authenticated_human=AuthenticatedHuman("local:operator"), root=root,
    )
    assert result["status"] == "queued", result


def applications(root):
    return load_action(ACTION, root=root).get("checkout_applications", {})


def bytes_and_refs(root):
    return (
        git(root, "symbolic-ref", "HEAD"),
        git(root, "rev-parse", "HEAD"),
        git(root, "ls-files", "--stage", "-z"),
        (root / ".git/index").read_bytes(),
        git(root, "ls-remote", "--heads", "origin"),
    )


@pytest.fixture
def divergent(tmp_path):
    root = _remote_operator(tmp_path)
    _, base = owner(root)
    git(root, "switch", "-qc", "upstream")
    (root / "feature.txt").write_text("upstream first\n" + "middle\n" * 10 + "last\n")
    for i in range(6):
        (root / "upstream").write_text(str(i))
        target = commit(root, f"upstream {i}")
    git(root, "push", "-q", "origin", "upstream:main")
    git(root, "switch", "-q", "main")
    path = root / "README.md"
    original = path.read_bytes()
    for i in range(6):
        path.write_bytes(original if i % 2 else f"cancel {i}\n".encode())
        local = commit(root, f"local {i}")
    assert git(root, "diff", base, local) == b""
    (root / "unrelated.bin").write_bytes(b"retained\x00\xff")
    (root / "unrelated.bin").chmod(0o601)
    return root, base, local, target


def test_preflight_recovers_exact_six_by_six_after_process_exit(divergent):
    root, base, local, target = divergent
    before = bytes_and_refs(root)
    initial = inspect_operator_trunk(root=root)
    assert (initial.ahead, initial.behind) == (6, 6)
    capture, _, request = authorize(root, ("README.md",), answer=False)
    with pytest.raises(EpicTrunkPreflightError, match=capture.capture_id):
        preflight_epic_review_trunk(EPIC, root=root)
    assert bytes_and_refs(root) == before
    accept(root, request)
    child = subprocess.run([sys.executable, "-c", """
import os, sys
from pathlib import Path
from cascade.review import preflight_epic_review_trunk
from cascade.workspace import operator_checkout_application as app

write = app._remember
def stop(payload, action, row, intent, root):
    if intent["state"] == "applied":
        os._exit(19)
    write(payload, action, row, intent, root)

app._remember = stop
preflight_epic_review_trunk("epic_001", root=Path(sys.argv[1]))
""", str(root)], env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
       capture_output=True)
    assert child.returncode == 19, child.stderr.decode()
    assert applications(root)[request["request_id"]]["state"] == "intent"
    assert git(root, "rev-parse", "HEAD").strip().decode() == target
    assert git(root, "status", "--porcelain") == b""
    assert not (root / ".git/index.lock").exists()
    assert preflight_epic_review_trunk(EPIC, root=root).ok
    settled = applications(root)
    assert settled[request["request_id"]]["state"] == "applied"
    assert preflight_epic_review_trunk(EPIC, root=root).ok and applications(root) == settled
    assert git(root, "write-tree") == git(root, "rev-parse", f"{target}^{{tree}}")
    assert bytes_and_refs(root)[-1] == before[-1]
    assert git(capture.repository, "rev-list", f"{base}..{capture.recovery_ref}") == git(root, "rev-list", f"{base}..{local}")
    with reconstruct_operator_checkout(root=root, capture_id=capture.capture_id) as (_, restored):
        assert (restored / "unrelated.bin").read_bytes() == b"retained\x00\xff"
        assert (restored / "unrelated.bin").stat().st_mode & 0o777 == 0o601


def test_compatible_layers_remain_local_and_publication_waits(divergent):
    root, _, _, target = divergent
    path = root / "feature.txt"
    path.write_text("first\n" + "middle\n" * 10 + "staged last\n")
    git(root, "add", path.name)
    path.write_text("first\n" + "middle\n" * 10 + "working last\n")
    before = bytes_and_refs(root)
    capture, rehearsal, request = authorize(root, ("feature.txt",))
    with pytest.raises(EpicTrunkPreflightError, match="independent review authority"):
        preflight_epic_review_trunk(EPIC, root=root)
    assert applications(root)[request["request_id"]]["state"] == "applied"
    assert git(root, "rev-parse", "HEAD").strip().decode() == target
    assert git(root, "write-tree").strip().decode() == rehearsal.index_tree
    assert git(root, "show", ":feature.txt").endswith(b"staged last\n")
    assert path.read_bytes() == b"upstream first\n" + b"middle\n" * 10 + b"working last\n"
    assert not (root / "unrelated.bin").exists()
    assert bytes_and_refs(root)[-1] == before[-1]
    assert git(root, "for-each-ref", "refs/cascade/recovery") == b""
    with reconstruct_operator_checkout(root=root, capture_id=capture.capture_id) as (_, restored):
        assert git(restored, "ls-files", "--stage", "-z") == before[2]
        assert (restored / "feature.txt").read_bytes().endswith(b"working last\n")


@pytest.mark.parametrize("drift", ["remote", "index", "editor", "partial"])
def test_drift_retains_original_and_competing_work(divergent, monkeypatch, drift):
    root, _, local, target = divergent
    capture, _, request = authorize(root, ("README.md",))
    if drift == "remote":
        git(root, "push", "-q", "--force", "origin", "upstream~1:main")
    elif drift == "index":
        (root / "new").write_text("operator index\n")
        git(root, "add", "new")
    elif drift == "editor":
        original = application._rename

        def racing_rename(source_fd, source, destination_fd, destination, *, exchange=False):
            if exchange and destination == "feature.txt":
                for command in (("update-ref", "refs/heads/main", target), ("add", "feature.txt")):
                    competing_git = subprocess.run(
                        ["git", *command], cwd=root, capture_output=True,
                    )
                    assert competing_git.returncode and b".lock" in competing_git.stderr
                (root / destination).write_text("new editor bytes\n")
            original(source_fd, source, destination_fd, destination, exchange=exchange)

        monkeypatch.setattr(application, "_rename", racing_rename)
    else:
        original = application._apply_files

        def interrupted(*args):
            original(*args)
            raise KeyboardInterrupt

        with monkeypatch.context() as patch:
            patch.setattr(application, "_apply_files", interrupted)
            with pytest.raises(KeyboardInterrupt):
                preflight_epic_review_trunk(EPIC, root=root)
        assert applications(root)[request["request_id"]]["state"] == "intent"
    before = bytes_and_refs(root)
    with pytest.raises(EpicTrunkPreflightError, match=capture.capture_id):
        preflight_epic_review_trunk(EPIC, root=root)
    assert bytes_and_refs(root) == before
    assert git(root, "rev-parse", "HEAD").strip().decode() == local
    assert git(capture.repository, "rev-parse", capture.recovery_ref).strip().decode() == local
    if drift == "editor":
        escrow = next(capture.repository.parent.glob("application-*/displaced"))
        assert b"new editor bytes\n" in [item.read_bytes() for item in escrow.iterdir()]
    if drift == "index":
        assert git(root, "show", ":new") == b"operator index\n"
    if drift == "partial":
        assert applications(root)[request["request_id"]]["state"] == "waiting"
        assert git(root, "rev-parse", "refs/remotes/origin/main").strip().decode() == target


def test_boss_rechecks_merge_ci_after_successful_local_application(tmp_path, monkeypatch):
    root = _remote_operator(tmp_path)
    entry, base = owner(root)
    move_doc(EPIC, "completed", root=entry.path)
    source = git(entry.path, "rev-parse", "HEAD").strip().decode()
    git(root, "switch", "-qc", "accepted")
    git(root, "merge", "--no-ff", "--no-edit", entry.branch)
    target = git(root, "rev-parse", "HEAD").strip().decode()
    git(root, "push", "-q", "origin", "accepted:main")
    git(root, "switch", "-q", "main")
    assert git(root, "rev-parse", "HEAD").strip().decode() == base
    (root / "private.txt").write_text("retain locally\n")
    capture, _, request = authorize(root, (), gate=application.VERIFIED_CLOSEOUT, accepted=target)
    review = MergeRequest("https://github.example/pull/1", "1", "github", entry.branch, "main", False)
    accepted = EpicReviewSnapshot(
        stage="implementation_review_pending", review_url=review.url,
        source_branch=entry.branch, target_branch="main", forge_state="merged",
    )
    green = _green_post_merge_ci(target, target)
    live = dict(
        state="merged", url=review.url, source_branch=entry.branch, target_branch="main",
        merge_sha=target, source_revision=source, post_merge_ci={**green, "state": "pending"},
        accepted_merge_identity={
            "available": True, "review_url": review.url, "source_branch": entry.branch,
            "target_branch": "main", "merge_sha": target, "source_revision": source,
            "observed_target_head": target,
        },
    )

    def publish_observation():
        observed = replace(accepted, **_epic_merge_observation(accepted, live))
        assert persist_epic_review_snapshot(EPIC, observed, root=root)

    monkeypatch.setattr("cascade.review.merge_request_snapshot", lambda *args: live.copy())
    publish_observation()
    assert _merged_epic_review_landed(EPIC, review, root) is None
    assert git(root, "rev-parse", "HEAD").strip().decode() == base
    assert not applications(root)

    live["post_merge_ci"] = green
    publish_observation()
    remember = application._remember

    def ci_changed(*args):
        remember(*args)
        if args[3]["state"] == "applied":
            live["post_merge_ci"] = {**green, "state": "pending"}

    monkeypatch.setattr(application, "_remember", ci_changed)
    assert _merged_epic_review_landed(EPIC, review, root) is None
    assert git(root, "rev-parse", "HEAD").strip().decode() == target
    assert applications(root)[request["request_id"]]["state"] == "applied"
    assert not epic_review_snapshot(EPIC, root=root).verified_closure
    assert git(capture.repository, "rev-parse", capture.recovery_ref).strip().decode() == base

    live["post_merge_ci"] = green
    assert _merged_epic_review_landed(EPIC, review, root) is not None
    verified = epic_review_snapshot(EPIC, root=root)
    assert verified.verified_closure
    monkeypatch.setattr("cascade.review.epic_review_forge", lambda _: "github")
    assert _epic_finalization_blocker(EPIC, root, verified) is None
    live["post_merge_ci"] = {**green, "state": "pending"}
    blocker = _epic_finalization_blocker(EPIC, root, verified)
    assert blocker.blocker.code == "trunk_finalization_acceptance_evidence_changed"
    assert not epic_review_snapshot(EPIC, root=root).verified_closure
