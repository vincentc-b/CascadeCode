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
    from cascade.war_room.operator_requests import ANSWER_PATH, REQUEST_PATH
    from cascade.workspace import kickoff
    from tests.war_room.test_open_reviews_api import _get_json, _post_json
    from tests.war_room.test_operator_request_journey import _answer, _board_row, _query
    from tests.war_room.test_team_delivery_ui import AUTH, server_for

    root = _remote_operator(tmp_path)
    entry, base = owner(root)
    move_doc(EPIC, "completed", root=entry.path)
    source = git(entry.path, "rev-parse", "HEAD").strip().decode()
    git(root, "switch", "-qc", "accepted")
    path = root / "feature.txt"
    path.write_bytes(path.read_bytes().replace(b"first", b"accepted first"))
    commit(root, "target edits the same line")
    git(root, "merge", "--no-ff", "--no-edit", entry.branch)
    target = git(root, "rev-parse", "HEAD").strip().decode()
    git(root, "push", "-q", "origin", "accepted:main")
    git(root, "switch", "-q", "main")
    assert git(root, "rev-parse", "HEAD").strip().decode() == base
    path.write_bytes(path.read_bytes().replace(b"first", b"private first"))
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
    assert not load_action(f"{EPIC}:{application.VERIFIED_CLOSEOUT}:operator_checkout", root=root)

    live["post_merge_ci"] = green
    publish_observation()
    assert _merged_epic_review_landed(EPIC, review, root) is None
    monkeypatch.setattr("cascade.review.epic_review_forge", lambda _: "github")
    monkeypatch.setattr(kickoff, "kickoff_graph_queue_event", lambda *args, **kwargs: None)
    remember = application._remember

    def ci_changed(*args):
        remember(*args)
        if args[3]["state"] == "applied":
            live["post_merge_ci"] = {**green, "state": "pending"}

    monkeypatch.setattr(application, "_remember", ci_changed)
    with server_for(root) as base_url:
        summary = _board_row(base_url, "epics", EPIC)["operator_requests"][0]
        request_url = base_url + REQUEST_PATH + "?" + _query(summary)
        request = _get_json(request_url)[1]["request"]
        assert "Boss" in request["objective"]
        answer = _answer(request, {"choice_id": "apply_checkout_rehearsal"})
        assert _post_json(base_url + ANSWER_PATH, answer, token=AUTH)[1]["queued"]
        kickoff._run_queue_delivery(EPIC, "epic", root, None)
        assert git(root, "rev-parse", "HEAD").strip().decode() == target
        assert not epic_review_snapshot(EPIC, root=root).verified_closure
        assert _get_json(request_url)[1]["checkout_outcome"] == {
            "local_result": "applied", "review_prerequisite": "waiting", "boss_verification": "pending",
        }
        capture = request["evidence_ref"].split(":")[2]
        with reconstruct_operator_checkout(root=root, capture_id=capture) as (_, restored):
            assert (restored / "feature.txt").read_bytes().startswith(b"private first\n")

        live["post_merge_ci"] = green
        live["accepted_merge_identity"]["merge_sha"] = "d" * 40
        assert _merged_epic_review_landed(EPIC, review, root) is None
        assert epic_review_snapshot(EPIC, root=root).accepted_merge_sha == target
        live["accepted_merge_identity"]["merge_sha"] = target
        assert _merged_epic_review_landed(EPIC, review, root) is not None
        verified = epic_review_snapshot(EPIC, root=root)
        assert verified.verified_closure
        outcome = _post_json(base_url + ANSWER_PATH, answer, token=AUTH)[1]["checkout_outcome"]
        assert outcome == {
            "local_result": "applied", "review_prerequisite": "accepted_review_verified",
            "boss_verification": "verified",
        }

    assert _epic_finalization_blocker(EPIC, root, verified) is None
    live["post_merge_ci"] = {**green, "state": "pending"}
    blocker = _epic_finalization_blocker(EPIC, root, verified)
    assert blocker.blocker.code == "trunk_finalization_acceptance_evidence_changed"
    assert not epic_review_snapshot(EPIC, root=root).verified_closure


@pytest.mark.parametrize("interruption", ["answer", "queue"])
def test_conflict_decision_from_boss_through_http_and_owner_replay(divergent, monkeypatch, interruption):
    from cascade.task.action_recovery import _path
    from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, read_events
    from cascade.war_room.operator_requests import ANSWER_PATH, REQUEST_PATH
    from cascade.workspace import kickoff, operator_decisions
    from tests.war_room.test_open_reviews_api import _get_json, _post_json
    from tests.war_room.test_operator_request_journey import _answer, _board_row, _query
    from tests.war_room.test_team_delivery_ui import AUTH, server_for

    root, _, local, target = divergent
    path = root / "feature.txt"
    path.write_bytes(b"private staged first\n" + path.read_bytes().split(b"\n", 1)[1])
    git(root, "add", path.name)
    path.write_bytes(path.read_bytes().replace(b"private staged", b"private working"))
    before = bytes_and_refs(root)
    staged = git(root, "show", ":feature.txt")
    working = path.read_bytes()

    def detect(base):
        with pytest.raises(EpicTrunkPreflightError, match="Review and respond"):
            preflight_epic_review_trunk(EPIC, root=root)
        summary = _board_row(base, "epics", EPIC)["operator_requests"][0]
        return _get_json(base + REQUEST_PATH + "?" + _query(summary))[1]["request"]

    monkeypatch.setattr(kickoff, "kickoff_graph_queue_event", lambda *args, **kwargs: None)
    def forbid_provider(*args, **kwargs):
        pytest.fail("checkout owner replay attempted a provider turn")
    monkeypatch.setattr(kickoff, "kickoff_turn", forbid_provider)
    with server_for(root) as base:
        initial = detect(base)
        request_url = base + REQUEST_PATH + "?" + _query(initial)
        ledger = _path(root).read_bytes()
        with monkeypatch.context() as guard:
            def forbidden(*args, **kwargs):
                pytest.fail("passive request read attempted Git or a wakeup")
            guard.setattr(subprocess, "run", forbidden)
            guard.setattr(kickoff, "kickoff_graph_queue_event", forbidden)
            detail = _get_json(request_url)[1]
        assert _path(root).read_bytes() == ledger
        assert not read_events(EPIC, 0, root=root)[0]
        assert detail["current"] and not detail["saved"]
        assert bytes_and_refs(root) == before
        assert "feature.txt · conflicting · staged, working" in initial["checkout_evidence"]["safe_diff"]
        assert "private staged" not in str(detail) and "private working" not in str(detail)
        assert "unrelated.bin" not in str(detail)
        first_answer = _answer(initial, {"choice_id": "apply_checkout_rehearsal"})
        assert _post_json(base + ANSWER_PATH, first_answer)[0] == 401
        path.write_bytes(working + b"new local bytes\n")
        assert _post_json(base + ANSWER_PATH, first_answer, token=AUTH)[0] == 409
        assert not _get_json(request_url)[1]["saved"]
        current = detect(base)
        assert current["action_id"] == initial["action_id"]
        assert current["request_id"] != initial["request_id"]

        # Save the answer with one of the two queue handoff steps interrupted.
        answer = _answer(current, {"choice_id": "apply_checkout_rehearsal"})
        with monkeypatch.context() as stop:
            def interrupted(*args, **kwargs):
                raise OSError("interrupted handoff")
            attribute = "append_event" if interruption == "answer" else "record_operator_queue_receipt"
            stop.setattr(operator_decisions, attribute, interrupted)
            assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[0] == 503
        detail = _get_json(base + REQUEST_PATH + "?" + _query(current))[1]
        assert detail["saved"] and not detail["queued"]
        assert git(root, "rev-parse", "HEAD").strip().decode() == local

    def events():
        return [event for event in read_events(EPIC, 0, root=root)[0]
                if event.type == OPERATOR_ANSWER_EVENT]

    assert len(events()) == (interruption == "queue")
    operator_decisions.replay_operator_answers(root=root)
    assert len(events()) == 1
    with server_for(root) as base:
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[1]["queued"]
        other_choice = answer | {"answer": {"choice_id": "leave_checkout_in_place"}}
        assert _post_json(base + ANSWER_PATH, other_choice, token=AUTH)[0] == 409

        expected_working = working + b"new local bytes\n"
        if interruption == "answer":
            upstream = root.parent / "upstream-writer"
            git(root, "worktree", "add", "-qb", "next-target", str(upstream), "upstream")
            (upstream / "later").write_text("a new target\n")
            target = commit(upstream, "advance target")
            git(upstream, "push", "-q", "origin", "HEAD:main")
        else:
            # Returning to an older checkout capture still needs a new decision.
            expected_working = working
            path.write_bytes(expected_working)
        kickoff._run_queue_delivery(EPIC, "epic", root, None)
        assert path.read_bytes() == expected_working
        assert git(root, "show", ":feature.txt") == staged
        successor = detect(base)
        assert successor["request_id"] not in {current["request_id"], initial["request_id"]}
        if interruption == "queue":
            assert successor["evidence_ref"] == initial["evidence_ref"]
        assert successor["checkout_evidence"]["target"] == target
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[1]["checkout_outcome"]["local_result"] == "fresh_decision_required"
        assert len(events()) == 1

        answer = _answer(successor, {"choice_id": "apply_checkout_rehearsal"})
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[1]["queued"]
        assert len(events()) == 2
        with pytest.raises(EpicTrunkPreflightError):
            preflight_epic_review_trunk(EPIC, root=root)
        kickoff._run_queue_delivery(EPIC, "epic", root, None)
        assert preflight_epic_review_trunk(EPIC, root=root).ok
        final = _get_json(base + REQUEST_PATH + "?" + _query(successor))[1]
        assert final["checkout_outcome"] == {
            "local_result": "applied", "review_prerequisite": "preflight_passed",
            "boss_verification": "not_applicable",
        }
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[1]["checkout_outcome"] == final["checkout_outcome"]
        assert len(events()) == 2
    assert git(root, "status", "--porcelain") == b""
    assert git(root, "rev-parse", "HEAD").strip().decode() == target
    assert git(root, "ls-remote", "--heads", "origin").splitlines() == [f"{target}\trefs/heads/main".encode()]
    capture = successor["evidence_ref"].split(":")[2]
    with reconstruct_operator_checkout(root=root, capture_id=capture) as (_, restored):
        assert git(restored, "show", ":feature.txt") == staged
        assert (restored / "feature.txt").read_bytes() == expected_working
