"""Bounded review-rebase turn preflight (task_035_002_001)."""

import json
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from cascade.resolution_actions import admit_resolution_action, normalize_operator_request
from cascade.resolution_actions import resolution_action
import sys

import cascade.review_rebase as review_rebase
from cascade.review_rebase import (
    check_and_publish_review_rebase,
    execute_review_rebase,
    prepare_review_rebase_turn,
    recover_and_execute_review_rebase,
)
from cascade.review_validation import ExactValidationMaterial, exact_material_fingerprint
from cascade.task.action_recovery import create_or_load_action, load_action, start_attempt
from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry
from tests.test_resolution_actions import _admission_ready_root


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def _ready_action(tmp_path: Path) -> tuple[Path, str]:
    root, payload = _admission_ready_root(tmp_path)
    remote = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", "feat/feat_035_001", "epic/epic_035")
    admitted = admit_resolution_action(normalize_operator_request(payload), root=root)
    assert admitted.action["status"] == "mutation_ready"
    return root, admitted.action_id


def test_preflight_returns_only_bounded_capabilities_after_fetch(tmp_path: Path) -> None:
    root, action_id = _ready_action(tmp_path)

    result = prepare_review_rebase_turn(action_id, root=root)

    assert result.blocker is None
    assert result.turn is not None
    assert result.turn.worktree == root
    assert result.turn.allowed_operations == (
        "rebase_owned_source",
        "edit_conflicted_owned_paths",
        "run_repository_checks",
        "push_source_with_force_with_lease",
    )
    assert result.turn.initial_state.dirty_paths == ()
    assert result.turn.fetched_remote_shas == (
        result.turn.observed_source_sha,
        result.turn.observed_target_sha,
    )


def test_preflight_preserves_dirty_user_work_and_does_not_fetch(tmp_path: Path) -> None:
    root, action_id = _ready_action(tmp_path)
    (root / "operator-notes.txt").write_text("do not discard\n", encoding="utf-8")

    result = prepare_review_rebase_turn(action_id, root=root)

    assert result.turn is None
    assert result.blocker is not None
    assert result.blocker.code == "dirty_unrelated_paths"
    assert (root / "operator-notes.txt").read_text(encoding="utf-8") == "do not discard\n"


def test_preflight_stops_when_durable_review_authorization_changes(tmp_path: Path) -> None:
    root, action_id = _ready_action(tmp_path)
    path = root / ".cascade" / "reviews.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    records["feat_035_001"]["target_branch"] = "epic/other"
    path.write_text(json.dumps(records), encoding="utf-8")

    result = prepare_review_rebase_turn(action_id, root=root)

    assert result.turn is None
    assert result.blocker is not None
    assert result.blocker.code == "authorization_changed"


def test_preflight_stops_when_fetched_remote_head_changes(tmp_path: Path) -> None:
    root, action_id = _ready_action(tmp_path)
    remote = _git(root, "remote", "get-url", "origin")
    updater = tmp_path / "updater"
    _git(tmp_path, "clone", remote, str(updater))
    _git(updater, "config", "user.email", "test@example.com")
    _git(updater, "config", "user.name", "Test User")
    _git(updater, "checkout", "feat/feat_035_001")
    (updater / "remote-change.txt").write_text("advance\n", encoding="utf-8")
    _git(updater, "add", "remote-change.txt")
    _git(updater, "commit", "-m", "advance remote source")
    _git(updater, "push", "origin", "HEAD:feat/feat_035_001")

    result = prepare_review_rebase_turn(action_id, root=root)

    assert result.turn is None
    assert result.blocker is not None
    assert result.blocker.code == "remote_heads_changed"


def _execution_ready_turn(tmp_path: Path, *, conflict: bool = False):
    root, payload = _admission_ready_root(tmp_path)
    remote = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
    _git(root, "remote", "add", "origin", str(remote))

    if conflict:
        (root / "unrelated-user-work.txt").write_text("keep this work\n", encoding="utf-8")
        _git(root, "add", "unrelated-user-work.txt")
        _git(root, "commit", "-m", "preserve unrelated user work")
        _git(root, "branch", "-f", "feat/feat_035_001", "HEAD")
        _git(root, "branch", "-f", "epic/epic_035", "HEAD")

    _git(root, "checkout", "epic/epic_035")
    changed_path = "shared.txt" if conflict else "target.txt"
    (root / changed_path).write_text("target\n", encoding="utf-8")
    _git(root, "add", changed_path)
    _git(root, "commit", "-m", "target change")
    target_sha = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "feat/feat_035_001")
    changed_path = "shared.txt" if conflict else "source.txt"
    (root / changed_path).write_text("source\n", encoding="utf-8")
    _git(root, "add", changed_path)
    _git(root, "commit", "-m", "source change")
    source_sha = _git(root, "rev-parse", "HEAD")
    _git(root, "push", "origin", "feat/feat_035_001", "epic/epic_035")

    records_path = root / ".cascade" / "reviews.json"
    records_path.parent.mkdir(exist_ok=True)
    records = {
        "feat_035_001": {
            "url": "https://forge.example/repo/pull/147",
            "number": "147",
            "source_branch": "feat/feat_035_001",
            "target_branch": "epic/epic_035",
            "source_head": source_sha,
            "target_head": target_sha,
            "credentials_available": True,
            "resolution_permitted": True,
        }
    }
    records_path.write_text(json.dumps(records), encoding="utf-8")
    save_registry(
        root,
        [IntegrationWorktree("feature", "feat_035_001", "feat/feat_035_001", root, source_sha)],
    )
    payload.update(observed_source_head=source_sha, observed_target_head=target_sha)
    admitted = admit_resolution_action(normalize_operator_request(payload), root=root)
    preflight = prepare_review_rebase_turn(admitted.action_id, root=root)
    assert preflight.turn is not None
    return root, preflight.turn


def test_execution_rebases_only_owned_changed_paths(tmp_path: Path) -> None:
    root, turn = _execution_ready_turn(tmp_path)

    result = execute_review_rebase(turn, authorized_paths=("source.txt",))

    assert result.rebased is True
    assert result.blocker is None
    assert result.modified_paths == ("source.txt",)
    assert _git(root, "merge-base", "--is-ancestor", turn.observed_target_sha, "HEAD") == ""


def test_execution_preserves_unauthorized_conflict_without_a_resolution(tmp_path: Path) -> None:
    root, turn = _execution_ready_turn(tmp_path, conflict=True)

    result = execute_review_rebase(turn, authorized_paths=("other.txt",))

    assert result.rebased is False
    assert result.blocker is not None
    assert result.blocker.code == "conflict_path_not_authorized"
    assert result.conflicted_paths == ("shared.txt",)
    assert (root / ".git" / "rebase-merge").is_dir() or (root / ".git" / "rebase-apply").is_dir()


def test_execution_stops_authorized_semantic_conflict_for_human_decision(tmp_path: Path) -> None:
    root, turn = _execution_ready_turn(tmp_path, conflict=True)

    result = execute_review_rebase(turn, authorized_paths=("shared.txt",))

    assert result.rebased is False
    assert result.blocker is not None
    assert result.blocker.code == "semantic_conflict_requires_decision"
    assert result.conflicted_paths == ("shared.txt",)
    assert "<<<<<<<" in (root / "shared.txt").read_text(encoding="utf-8")


def test_checks_then_publishes_same_source_with_explicit_lease(tmp_path: Path, monkeypatch) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    rebased = execute_review_rebase(turn, authorized_paths=("source.txt",))
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", ""))

    publication = check_and_publish_review_rebase(turn, rebased)

    assert publication.published is True
    assert publication.blocker is None
    assert publication.observed_remote_source_sha == turn.observed_source_sha
    assert publication.checks[0].returncode == 0
    assert _git(root, "rev-parse", "origin/feat/feat_035_001") == rebased.source_head
    assert _git(root, "rev-parse", "origin/epic/epic_035") == turn.observed_target_sha


def test_failed_checks_preserve_rebased_work_and_skip_publication(tmp_path: Path, monkeypatch) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    rebased = execute_review_rebase(turn, authorized_paths=("source.txt",))
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", "raise SystemExit(1)"))

    publication = check_and_publish_review_rebase(turn, rebased)

    assert publication.published is False
    assert publication.blocker is not None
    assert publication.blocker.code == "repository_checks_failed"
    assert publication.checks[0].returncode == 1
    assert _git(root, "rev-parse", "origin/feat/feat_035_001") == turn.observed_source_sha
    assert _git(root, "rev-parse", "HEAD") == rebased.source_head


def test_changed_remote_source_after_checks_stops_before_lease_push(tmp_path: Path, monkeypatch) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    rebased = execute_review_rebase(turn, authorized_paths=("source.txt",))
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", ""))
    remote = _git(root, "remote", "get-url", "origin")
    updater = tmp_path / "updater-after-rebase"
    _git(tmp_path, "clone", remote, str(updater))
    _git(updater, "config", "user.email", "test@example.com")
    _git(updater, "config", "user.name", "Test User")
    _git(updater, "checkout", turn.source_ref)
    (updater / "concurrent.txt").write_text("advance\n", encoding="utf-8")
    _git(updater, "add", "concurrent.txt")
    _git(updater, "commit", "-m", "concurrent source advance")
    advanced = _git(updater, "rev-parse", "HEAD")
    _git(updater, "push", "origin", f"HEAD:{turn.source_ref}")

    publication = check_and_publish_review_rebase(turn, rebased)

    assert publication.published is False
    assert publication.blocker is not None
    assert publication.blocker.code == "source_remote_changed"
    assert publication.observed_remote_source_sha == advanced
    assert _git(root, "rev-parse", "HEAD") == rebased.source_head


def test_exact_receipt_runtime_drift_refuses_publication(
    tmp_path: Path, monkeypatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    rebased = execute_review_rebase(turn, authorized_paths=("source.txt",))
    command = (sys.executable, "-c", "")
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: command)
    profile = review_rebase.approved_review_validation_profile(root, command=command)
    current = resolution_action(turn.action_id, root=root)
    review_identity = review_rebase.exact_review_identity(
        turn.action_id,
        turn.review_id,
        turn.source_ref,
        turn.target_ref,
        turn.observed_source_sha,
        turn.observed_target_sha,
        current["request"],
    )
    assert review_identity is not None
    inspected = review_rebase.inspect_exact_validation_material(
        root,
        rebased.source_head,
        turn.observed_target_sha,
        profile=profile,
        review_identity=review_identity,
    )
    assert inspected.material is not None
    original_inspect = review_rebase.inspect_exact_validation_material

    def drifted(*args, **kwargs):
        result = original_inspect(*args, **kwargs)
        assert result.material is not None
        identity = dict(result.material.identity)
        runtime = dict(identity["runtime"])
        runtime["dependency_revision"] = "drifted"
        identity["runtime"] = runtime
        material = ExactValidationMaterial(identity, exact_material_fingerprint(identity))
        return replace(result, material=material)

    monkeypatch.setattr(review_rebase, "inspect_exact_validation_material", drifted)
    publication = check_and_publish_review_rebase(
        turn, rebased, validation_material=inspected.material
    )

    assert publication.published is False
    assert publication.blocker is not None
    assert publication.blocker.code == "validation_material_changed"
    assert _git(root, "rev-parse", f"origin/{turn.source_ref}") == turn.observed_source_sha


def test_end_to_end_clean_owned_rebase_records_evidence_and_updates_only_review_source(
    tmp_path: Path, monkeypatch
) -> None:
    """Exercise admission through publication against a disposable bare remote."""

    root, turn = _execution_ready_turn(tmp_path)
    commands: list[tuple[str, ...]] = []
    authorization_calls = 0
    run = subprocess.run
    authorized_action = review_rebase._authorized_action

    def record_command(command, *args, **kwargs):
        if isinstance(command, list):
            commands.append(tuple(command))
        return run(command, *args, **kwargs)

    def record_authorization(*args, **kwargs):
        nonlocal authorization_calls
        authorization_calls += 1
        return authorized_action(*args, **kwargs)

    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", ""))
    monkeypatch.setattr(review_rebase.subprocess, "run", record_command)
    monkeypatch.setattr(review_rebase, "_authorized_action", record_authorization)

    execution = execute_review_rebase(turn, authorized_paths=("source.txt",))
    publication = check_and_publish_review_rebase(turn, execution)

    assert execution.rebased is True
    assert publication.published is True
    assert turn.initial_state.remote_shas == (turn.observed_source_sha, turn.observed_target_sha)
    assert turn.fetched_remote_shas == (turn.observed_source_sha, turn.observed_target_sha)
    assert authorization_calls == 1  # publication revalidates the admitted authorization
    assert publication.checks and publication.checks[0].returncode == 0
    assert publication.observed_remote_source_sha == turn.observed_source_sha
    assert _git(root, "ls-remote", "origin", f"refs/heads/{turn.source_ref}").split()[0] == execution.source_head
    assert _git(root, "ls-remote", "origin", f"refs/heads/{turn.target_ref}").split()[0] == turn.observed_target_sha
    assert (
        "git",
        "push",
        "--porcelain",
        "--no-follow-tags",
        "origin",
        f"--force-with-lease=refs/heads/{turn.source_ref}:{turn.observed_source_sha}",
        f"{publication.source_head}:refs/heads/{turn.source_ref}",
    ) in commands


def test_end_to_end_semantic_conflict_stops_with_recoverable_owned_work(tmp_path: Path) -> None:
    """An owned conflict is not guessed at and neither remote review ref moves."""

    root, turn = _execution_ready_turn(tmp_path, conflict=True)

    execution = execute_review_rebase(turn, authorized_paths=("shared.txt",))

    assert execution.rebased is False
    assert execution.blocker is not None
    assert execution.blocker.code == "semantic_conflict_requires_decision"
    assert execution.conflicted_paths == ("shared.txt",)
    assert (root / "shared.txt").read_text(encoding="utf-8").startswith("<<<<<<<")
    assert (root / "unrelated-user-work.txt").read_text(encoding="utf-8") == "keep this work\n"
    assert _git(root, "rev-parse", f"refs/heads/{turn.source_ref}") == turn.observed_source_sha
    assert _git(root, "ls-remote", "origin", f"refs/heads/{turn.source_ref}").split()[0] == turn.observed_source_sha
    assert _git(root, "ls-remote", "origin", f"refs/heads/{turn.target_ref}").split()[0] == turn.observed_target_sha
    assert (root / ".git" / "rebase-merge").is_dir() or (root / ".git" / "rebase-apply").is_dir()


def test_recovery_workflow_publishes_once_and_reconciles_completed_action(
    tmp_path: Path, monkeypatch
) -> None:
    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", ""))
    pushes: list[tuple[str, ...]] = []
    run = subprocess.run

    def record_push(command, *args, **kwargs):
        if isinstance(command, list) and command[:2] == ["git", "push"]:
            pushes.append(tuple(command))
        return run(command, *args, **kwargs)

    monkeypatch.setattr(review_rebase.subprocess, "run", record_push)
    first = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("source.txt",)
    )
    second = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("source.txt",)
    )

    assert first.outcome == second.outcome == "completed"
    assert len(pushes) == 1
    action = load_action(turn.action_id, root=root)
    assert action is not None and action["recovery_state"] == "completed"
    assert action["checkpoint"]["shas"]["published_head"] == _git(root, "rev-parse", "HEAD")


def test_recovery_workflow_persists_semantic_conflict_as_owner_blocker(tmp_path: Path) -> None:
    root, turn = _execution_ready_turn(tmp_path, conflict=True)

    result = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("shared.txt",)
    )

    assert result.outcome == "blocked"
    assert result.blocker is not None
    assert result.blocker.code == "semantic_conflict_requires_decision"
    action = load_action(turn.action_id, root=root)
    assert action is not None
    assert action["recovery_state"] == "awaiting_owner_decision"
    assert action["checkpoint"]["affected_paths"] == ["shared.txt"]
    assert action["owner_decisions"][0]["owner"] == "feature_team"

    restarted = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("shared.txt",), reclaim_running=True
    )

    assert restarted.outcome == "blocked"
    reloaded = load_action(turn.action_id, root=root)
    assert reloaded is not None
    assert reloaded["recovery_state"] == "awaiting_owner_decision"
    assert len(reloaded["owner_decisions"]) == 1
    assert reloaded["checkpoint"]["refs"] == {
        "source": turn.source_ref,
        "target": turn.target_ref,
    }
    assert reloaded["checkpoint"]["shas"] == {
        "source_head": turn.observed_source_sha,
        "target_head": turn.observed_target_sha,
    }
    assert reloaded["checkpoint"]["resume_instructions"]


@pytest.mark.parametrize("checkpoint", ["rebased", "remote_only", "published"])
def test_recovery_resumes_interrupted_checkpoint_without_duplicate_publication(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, checkpoint: str
) -> None:
    """A restarted process uses the durable checkpoint instead of repeating Git effects."""

    root, turn = _execution_ready_turn(tmp_path)
    monkeypatch.setattr(review_rebase, "validation_command", lambda root: (sys.executable, "-c", ""))
    pushes: list[tuple[str, ...]] = []
    run = subprocess.run

    def record_push(command, *args, **kwargs):
        if isinstance(command, list) and command[:2] == ["git", "push"]:
            pushes.append(tuple(command))
        return run(command, *args, **kwargs)

    monkeypatch.setattr(review_rebase.subprocess, "run", record_push)
    create_or_load_action(turn.action_id, "review_rebase", root=root, attempt_bound=3)
    execution = execute_review_rebase(turn, authorized_paths=("source.txt",))
    assert execution.rebased is True
    review_rebase._record_rebase_checkpoint(
        turn.action_id, "rebased", turn, root=root, affected_paths=execution.modified_paths,
        command_summary="git rebase completed", test_summary="not run",
        resume_instructions="Run the repository checks and publish the rebased source with its recorded lease.",
        rebased_head=execution.source_head,
    )
    if checkpoint in {"remote_only", "published"}:
        publication = check_and_publish_review_rebase(turn, execution)
        assert publication.published is True
    if checkpoint == "published":
        review_rebase._record_rebase_checkpoint(
            turn.action_id, "published", turn, root=root, affected_paths=execution.modified_paths,
            command_summary="git push --force-with-lease completed", test_summary="passed",
            resume_instructions="Reconcile publication; do not publish again.",
            rebased_head=execution.source_head, published_head=publication.source_head,
        )

    # This is the durable state a new supervisor sees after its predecessor
    # died between a checkpoint write and attempt finalization.
    start_attempt(turn.action_id, root=root)
    recovered = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("source.txt",), reclaim_running=True
    )

    assert recovered.outcome == "completed"
    assert len(pushes) == 1
    assert _git(root, "rev-parse", "HEAD") == execution.source_head
    assert _git(root, "ls-remote", "origin", f"refs/heads/{turn.source_ref}").split()[0] == execution.source_head
    action = load_action(turn.action_id, root=root)
    assert action is not None
    assert action["recovery_state"] == "completed"
    assert [attempt["outcome"] for attempt in action["attempts"]] == ["cancelled", "succeeded"]


def test_recovery_blocks_a_remote_target_race_without_publication(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A changed base after durable admission is evidenced rather than retried."""

    root, turn = _execution_ready_turn(tmp_path)
    pushes: list[tuple[str, ...]] = []
    run = subprocess.run

    def record_push(command, *args, **kwargs):
        if isinstance(command, list) and command[:2] == ["git", "push"]:
            pushes.append(tuple(command))
        return run(command, *args, **kwargs)

    monkeypatch.setattr(review_rebase.subprocess, "run", record_push)
    create_or_load_action(turn.action_id, "review_rebase", root=root, attempt_bound=3)
    review_rebase._record_rebase_checkpoint(
        turn.action_id, "admitted", turn, root=root, affected_paths=(),
        command_summary="admitted review rebase; mutation has not started",
        test_summary="not run", resume_instructions="Refresh the admission before retrying.",
    )
    remote = _git(root, "remote", "get-url", "origin")
    updater = tmp_path / "target-race"
    _git(tmp_path, "clone", remote, str(updater))
    _git(updater, "config", "user.email", "test@example.com")
    _git(updater, "config", "user.name", "Test User")
    _git(updater, "checkout", turn.target_ref)
    (updater / "target-race.txt").write_text("advance base\n", encoding="utf-8")
    _git(updater, "add", "target-race.txt")
    _git(updater, "commit", "-m", "advance target during recovery")
    advanced_target = _git(updater, "rev-parse", "HEAD")
    _git(updater, "push", "origin", f"HEAD:{turn.target_ref}")

    recovered = recover_and_execute_review_rebase(
        turn.action_id, root=root, authorized_paths=("source.txt",)
    )

    assert recovered.outcome == "blocked"
    assert recovered.reconciliation is not None
    assert (recovered.reconciliation.outcome, recovered.reconciliation.reason) == (
        "blocker", "remote_head_changed"
    )
    assert recovered.reconciliation.remote_head == advanced_target
    assert not any(command[-1].endswith(f":refs/heads/{turn.source_ref}") for command in pushes)
    action = load_action(turn.action_id, root=root)
    assert action is not None
    assert action["last_reconciliation"] == recovered.reconciliation.as_dict()


def test_publication_rechecks_effective_scoped_validation_policy(tmp_path: Path, monkeypatch) -> None:
    """Affected-test selection must not look like a policy change after checks."""
    from dataclasses import replace

    root, turn = _execution_ready_turn(tmp_path)
    rebased = execute_review_rebase(turn, authorized_paths=("source.txt",))
    with (root / ".git/info/exclude").open("a") as excludes:
        excludes.write("\n__pycache__/\n.pytest_cache/\n")
    tests = root / "tests"
    tests.mkdir()
    (tests / "test_source.py").write_text("def test_source():\n    assert True\n")
    _git(root, "add", "tests/test_source.py")
    _git(root, "commit", "-m", "Add affected validation fixture")
    rebased = replace(rebased, source_head=_git(root, "rev-parse", "HEAD"),
                      modified_paths=("tests/test_source.py",))
    monkeypatch.setattr(review_rebase, "validation_command",
                        lambda root: ("python3", "-m", "pytest", "-q"))

    publication = check_and_publish_review_rebase(turn, rebased)

    assert publication.published is True, (publication.blocker, publication.checks)
    assert publication.checks[0].command[-1] == "tests/test_source.py"
    assert _git(root, "rev-parse", "origin/feat/feat_035_001") == rebased.source_head

@pytest.mark.parametrize("kind", ["epic", "feature"])
@pytest.mark.parametrize("interrupted", [False, "validated", "published", "owner_exited"])
def test_owned_resolution_conflict_and_restart(tmp_path, kind, interrupted, monkeypatch):
    from datetime import datetime, timezone
    from cascade.board import read_doc, write_doc
    from cascade.workspace.integration_worktree import integration_worktree_path
    from cascade.team_review_recovery import local_review_resolution_ready
    from tests.support import make_repo, add_doc

    root = make_repo(tmp_path)
    owner = "epic_035" if kind == "epic" else "feat_035_001"
    source = "epic/epic_035" if kind == "epic" else "feat/feat_035_001"
    target = "main" if kind == "epic" else "epic/epic_035"
    add_doc(root, id="epic_035", title="Epic", tier="epic", status="active")
    if kind == "feature":
        add_doc(root, id=owner, title="Feature", tier="feature", parent="epic_035", status="active")
    doc = read_doc(owner, root=root)
    setattr(doc.meta, "plan_approved_at" if kind == "epic" else "approved_at", datetime.now(timezone.utc))
    write_doc(doc, root=root)
    (root / "shared.txt").write_text("base\n")
    _git(root, "add", "shared.txt")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    if target != _git(root, "branch", "--show-current"):
        _git(root, "checkout", "-b", target)
    (root / "shared.txt").write_text("target\n")
    _git(root, "commit", "-am", "target")
    target_sha = _git(root, "rev-parse", "HEAD")
    checkout = integration_worktree_path(kind, owner, trunk=root)
    checkout.parent.mkdir(parents=True, exist_ok=True)
    _git(root, "worktree", "add", "-b", source, str(checkout), base)
    (checkout / "shared.txt").write_text("source\n")
    _git(checkout, "commit", "-am", "source")
    source_sha = _git(checkout, "rev-parse", "HEAD")
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "origin", source, target)
    save_registry(root, [IntegrationWorktree(kind, owner, source, checkout, base)])
    url = "https://forge.example/repo/pull/147"
    (root / ".cascade" / "reviews.json").write_text(json.dumps({owner: {
        "url": url, "number": "147", "source_branch": source, "target_branch": target,
        "source_head": source_sha, "target_head": target_sha, "resolution_permitted": True,
    }}))
    action = admit_resolution_action(normalize_operator_request({
        "review_id": "147", "review_url": url, "source_ref": source, "target_ref": target,
        "observed_source_head": source_sha, "observed_target_head": target_sha,
        "requester": "operator:test", "assignee": f"{kind}:{owner}",
    }), root=root)
    assert action.action["status"] == "mutation_ready"
    if kind == "epic":
        from cascade.epic.review_recovery import publish_review_resolution
    else:
        from cascade.feature.review_recovery import publish_review_resolution
    kwargs = {f"{kind}_id": owner, "root": root}
    from cascade.agent.mcp_stdio import _handle_message
    from cascade.agent.mcp_wrappers import ToolEffectCollector, build_planning_mcp_servers
    from cascade.agent.planning_sandbox import PlanningSandbox

    scratch = tmp_path / "owner-mcp"
    scratch.mkdir()
    role = "epic_manager" if kind == "epic" else "feature_lead"
    server = build_planning_mcp_servers(PlanningSandbox(
        scratch_dir=scratch, repo_root=root, tier=kind, scope_id=owner,
        role=role, workspace_dir=checkout,
    ))["cascade"]
    config = json.loads(Path(server["env"]["CASCADE_MCP_CONFIG"]).read_text())
    assert config["scope_id"] == owner and config["role"] == role
    assert "publish_review_resolution" in config["tool_names"]
    assert "dispatch_task" not in config["tool_names"]

    def owner_call(*, caller_role=role, expected_error=None, **arguments):
        result = _handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "publish_review_resolution", "arguments": {
                    "action_id": action.action_id, **arguments,
                },
            }}, kind, owner, root, config["tool_names"], ToolEffectCollector(), role=caller_role,
        )["result"]
        if expected_error is not None:
            assert result["isError"] and expected_error in result["content"][0]["text"], result
            return None
        assert not result["isError"], result
        return json.loads(result["content"][0]["text"])

    def resolve(paths):
        return owner_call(authorized_paths=paths)
    wrong_role = "feature_lead" if kind == "epic" else "epic_manager"
    owner_call(caller_role=wrong_role, expected_error="owning planning role required")
    owner_call(expected_error="caller scope overrides", **{f"{kind}_id": "other"})
    assert publish_review_resolution(action.action_id, authorized_paths=["shared.txt"],
                                     **{**kwargs, f"{kind}_id": "other"})["reason"] == "owner_authority_changed"
    (checkout / "dirty.txt").write_text("preserve")
    assert resolve(["shared.txt"])["reason"] == "preserve_unresolved_or_dirty_work"
    assert (checkout / "dirty.txt").read_text() == "preserve"
    (checkout / "dirty.txt").unlink()
    _git(checkout, "checkout", "--detach")
    assert resolve(["shared.txt"])["reason"] == "owner_authority_changed"
    _git(checkout, "checkout", source)
    _git(root, "push", "origin", f"{source_sha}:refs/heads/{target}", "--force")
    assert resolve(["shared.txt"])["reason"] == "remote_heads_changed"
    _git(root, "push", "origin", f"{target_sha}:refs/heads/{target}", "--force")
    owner_path = checkout / doc.meta.path.relative_to(root)
    original = owner_path.read_text()
    owner_path.write_text(original.replace("status: active", "status: cancelling"))
    assert resolve(["shared.txt"])["reason"] == "owner_authority_changed"
    owner_path.write_text(original)
    assert resolve(["other.txt"])["reason"] == "conflict_path_not_authorized"
    assert _git(checkout, "status", "--porcelain") == ""
    assert resolve(["shared.txt"])["reason"] == "semantic_conflict_requires_decision"
    (checkout / "shared.txt").write_text("semantic resolution\n")
    assert resolve(["shared.txt"])["reason"] == "preserve_unresolved_or_dirty_work"
    assert (checkout / "shared.txt").read_text() == "semantic resolution\n"
    _git(checkout, "add", "shared.txt")
    _git(checkout, "commit", "-m", "resolve")
    assert local_review_resolution_ready(action.action_id, team_kind=f"{kind}_team", team_id=owner, root=root)
    assert resolve(["shared.txt"])["recovery_state"] == "local_resolution_ready"
    assert _git(checkout, "rev-parse", "HEAD^1") == source_sha
    assert _git(checkout, "rev-parse", "HEAD^2") == target_sha
    (checkout / "unrelated.txt").write_text("unrelated")
    _git(checkout, "add", "unrelated.txt")
    _git(checkout, "commit", "-m", "unrelated")
    assert not local_review_resolution_ready(action.action_id, team_kind=f"{kind}_team", team_id=owner, root=root)

    # Return to the exact semantic resolution, then exercise its publication.
    _git(checkout, "reset", "--hard", "HEAD^")
    resolved = _git(checkout, "rev-parse", "HEAD")
    (root / "cascade.toml").write_text(
        '[validation]\nreview_command = ["python3", "-c", "assert open(\'shared.txt\').read().strip() == \'semantic resolution\'"]\n'
        'review_timeout_seconds = 10\n'
    )
    _git(root, "push", "origin", f"{source_sha}:refs/heads/{target}", "--force")
    assert owner_call()["reason"] == "local_resolution_not_ready"
    _git(root, "push", "origin", f"{target_sha}:refs/heads/{target}", "--force")
    if interrupted:
        import multiprocessing
        import os

        from cascade import team_review_recovery, tracking
        from cascade.task.action_recovery import load_action
        from cascade.task.incident_budget import read_incident_budget
        original_publish = team_review_recovery.check_and_publish_review_rebase

        def stop_after_push(*args, **kwargs):
            result = original_publish(*args, **kwargs)
            assert result.published, result
            os._exit(73)

        with monkeypatch.context() as crash:
            if interrupted == "validated":
                def stop_before_push(*_args, **_kwargs):
                    os._exit(73)
                crash.setattr(tracking, "publish_leased_review_source", stop_before_push)
            else:
                crash.setattr(team_review_recovery, "check_and_publish_review_rebase", stop_after_push)
            owner_process = multiprocessing.get_context("fork").Process(target=owner_call)
            owner_process.start()
            owner_process.join(timeout=90)
            if owner_process.is_alive():
                owner_process.kill()
                owner_process.join()
            assert owner_process.exitcode == 73
        before = load_action(action.action_id, root=root)
        assert before["recovery_state"] == "running"
        budget = read_incident_budget(action.action_id, root=root)
        if interrupted == "owner_exited":
            from cascade.task.action_recovery import reconcile_abandoned_review_publications

            assert reconcile_abandoned_review_publications(root=root) == 1
            assert load_action(action.action_id, root=root)["recovery_state"] == "awaiting_owner_decision"
        observed = owner_call()
        assert observed["recovery_state"] == "completed", observed
        assert load_action(action.action_id, root=root)["recovery_state"] == "completed"
        if interrupted in {"published", "owner_exited"}:
            assert observed["reason"] == "remote_publication_observed", observed
            assert observed["published_head"] == resolved
        assert load_action(action.action_id, root=root)["attempt_count"] == (
            before["attempt_count"] + int(interrupted == "validated")
        )
        resumed_budget = read_incident_budget(action.action_id, root=root)
        assert resumed_budget["operations"] == budget["operations"]
        assert resumed_budget["charged"]["tool_attempts"] == budget["charged"]["tool_attempts"]
    else:
        published = owner_call()
        assert published["recovery_state"] == "completed", published
    assert _git(root, "ls-remote", "origin", f"refs/heads/{source}").split()[0] == resolved
    assert _git(root, "ls-remote", "origin", f"refs/heads/{target}").split()[0] == target_sha
    if not interrupted:
        assert owner_call()["replayed"] is True
