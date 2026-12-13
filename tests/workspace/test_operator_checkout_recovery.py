"""Real Git evidence for operator checkout preservation and private replay."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from cascade.workspace import operator_checkout_recovery as recovery
from cascade.workspace.branch_synchronization import inspect_operator_trunk
from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD").strip().decode()


@pytest.fixture
def divergence(tmp_path):
    root = tmp_path / "operator"
    forge = tmp_path / "forge.git"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(tmp_path, "init", "-q", "--bare", str(forge))
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.test")
    git(root, "remote", "add", "origin", str(forge))
    (root / ".gitignore").write_text(".cascade/**\n!.cascade/worktrees.json\n")
    (root / "cascade.toml").write_text('[automation]\nremote = "origin"\n')
    (root / ".cascade").mkdir()
    (root / ".cascade/worktrees.json").write_text('{"entries": []}\n')
    for path in ("toggle", "delivered", "conflicting", "deleted", "index-deleted", "executable"):
        (root / path).write_text("base\n")
    (root / "merge.txt").write_text("top\n" + "middle\n" * 10 + "bottom\n")
    base = commit(root, "base")

    git(root, "switch", "-qc", "upstream")
    (root / "delivered").write_text("delivered\n")
    (root / "conflicting").write_text("remote\n")
    (root / "merge.txt").write_text("remote top\n" + "middle\n" * 10 + "bottom\n")
    for i in range(6):
        (root / "upstream").write_text(str(i))
        target = commit(root, f"upstream {i}")
    git(root, "push", "-q", "origin", "upstream:main")
    git(root, "switch", "-q", "main")
    originals = []
    for i in range(6):
        (root / "toggle").write_text("base\n" if i % 2 else f"local {i}\n")
        originals.append(commit(root, f"local {i}"))
    assert git(root, "diff", base, "HEAD") == b""

    owner = root / ".cascade/worktrees/epic_epic_001"
    git(root, "worktree", "add", "-qb", "epic/epic_001", str(owner), base)
    save_registry(root, [IntegrationWorktree("epic", "epic_001", "epic/epic_001", owner, base)])
    git(root, "add", ".cascade/worktrees.json")
    with (root / ".cascade/worktrees.json").open("ab") as stream:
        stream.write(b" \n")
    git(root, "rm", "-q", "index-deleted")
    (root / "deleted").unlink()
    (root / "executable").chmod(0o751)
    (root / "amendment one.diff").write_bytes(b"amendment one\x00\xff")
    (root / "amendment two.diff").write_bytes(b"amendment two")
    (root / "amendment two.diff").chmod(0o600)
    return root, base, target, originals


def capture(root):
    return recovery.capture_operator_checkout(
        root=root, inspection=inspect_operator_trunk(root=root), owner_id="epic_001",
        objective="Review the registered Epic", original_gate="epic_review_preflight",
    )


def checkout_evidence(root):
    return (
        git(root, "symbolic-ref", "HEAD"), git(root, "rev-parse", "HEAD"),
        git(root, "ls-files", "--stage", "-z"), (root / ".git/index").read_bytes(),
        (root / ".cascade/worktrees.json").read_bytes(), (root / "amendment one.diff").read_bytes(),
        (root / "amendment two.diff").read_bytes(), (root / "executable").stat().st_mode,
        (root / "amendment two.diff").stat().st_mode,
        (root / "deleted").exists(), (root / "index-deleted").exists(),
        git(root, "worktree", "list", "--porcelain"),
    )


def test_capture_reconstructs_six_by_six_and_reopens_in_new_process(divergence):
    root, base, target, originals = divergence
    inspection = inspect_operator_trunk(root=root)
    assert (inspection.ahead, inspection.behind) == (6, 6)
    before = checkout_evidence(root)
    saved = capture(root)
    assert git(root, "show", ":.cascade/worktrees.json") != before[4]
    assert (saved.merge_base, saved.target_sha, saved.local_sha) == (base, target, originals[-1])
    assert git(saved.repository, "remote") == b""
    for revision in originals:
        git(saved.repository, "merge-base", "--is-ancestor", revision, saved.recovery_ref)
    assert git(root, "for-each-ref", "refs/cascade/recovery") == b""
    manifest = recovery._load(saved.repository.parent, saved.capture_id)
    assert manifest["owner"]["branch"] == "epic/epic_001"
    assert manifest["original_gate"] == "epic_review_preflight"
    assert manifest["state"]["operations"] == []
    with recovery.reconstruct_operator_checkout(root=root, capture_id=saved.capture_id) as (reopened, restored):
        assert reopened == saved
        assert git(restored, "ls-files", "--stage", "-z") == before[2]
        assert git(restored, "show", ":.cascade/worktrees.json") == git(root, "show", ":.cascade/worktrees.json")
        assert (restored / ".cascade/worktrees.json").read_bytes() == before[4]
        assert not (restored / "deleted").exists()
        assert not (restored / "index-deleted").exists()
        assert (restored / "executable").stat().st_mode & 0o777 == 0o751
        assert (restored / "amendment one.diff").read_bytes() == b"amendment one\x00\xff"
        assert (restored / "amendment two.diff").stat().st_mode & 0o777 == 0o600

    reopened = subprocess.check_output([
        sys.executable, "-c",
        "from pathlib import Path; import sys; "
        "from cascade.workspace.operator_checkout_recovery import open_checkout_capture; "
        "print(open_checkout_capture(root=Path(sys.argv[1]), capture_id=sys.argv[2]).repository)",
        str(root), saved.capture_id,
    ], env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])})
    assert reopened.decode().strip() == str(saved.repository)
    assert capture(root) == saved
    assert checkout_evidence(root) == before


def test_private_rehearsal_classifies_intent_and_fences_target(divergence):
    root, _, target, _ = divergence
    (root / "delivered").write_text("delivered\n")
    (root / "conflicting").write_text("local\n")
    (root / "merge.txt").write_text("top\n" + "middle\n" * 10 + "local bottom\n")
    before = checkout_evidence(root)
    saved = capture(root)

    def rehearse(*paths):
        return recovery.rehearse_operator_checkout(root=root, capture_id=saved.capture_id, scope_paths=paths)

    blocked = rehearse("delivered", "conflicting", "toggle", ".cascade/worktrees.json", "merge.txt")
    assert blocked.prerequisite == "conflicting_intent"
    assert blocked.working_tree is None
    assert dict(blocked.intents) == {
        ".cascade/worktrees.json": "compatible", "amendment one.diff": "unrelated",
        "amendment two.diff": "unrelated", "conflicting": "conflicting", "deleted": "unrelated",
        "delivered": "already_delivered", "executable": "unrelated", "index-deleted": "unrelated",
        "merge.txt": "compatible", "toggle": "cancelling",
    }
    assert recovery.rehearse_operator_checkout(root=root, capture_id=saved.capture_id).working_tree is None
    result = rehearse("delivered", "toggle", ".cascade/worktrees.json", "merge.txt", "amendment one.diff")
    assert result.prerequisite is None
    assert result.committed_tree == git(root, "rev-parse", f"{target}^{{tree}}").strip().decode()
    assert git(saved.repository, "show", f"{result.index_tree}:.cascade/worktrees.json") == git(root, "show", ":.cascade/worktrees.json")
    assert git(saved.repository, "show", f"{result.working_tree}:.cascade/worktrees.json") == before[4]
    assert git(saved.repository, "show", f"{result.working_tree}:merge.txt") == (
        b"remote top\n" + b"middle\n" * 10 + b"local bottom\n"
    )
    assert git(saved.repository, "show", f"{result.working_tree}:amendment one.diff") == b"amendment one\x00\xff"
    assert b"amendment two.diff" not in git(saved.repository, "ls-tree", "-rz", result.working_tree)
    result_ref = f"refs/cascade/recovery/rehearsal/{result.rehearsal_id}/working"
    assert git(saved.repository, "rev-parse", result_ref).strip().decode() == result.working_tree
    assert rehearse("merge.txt", "amendment one.diff", "delivered", "toggle", ".cascade/worktrees.json") == result
    assert checkout_evidence(root) == before

    git(root, "push", "-q", "--force", "origin", "upstream~1:main")
    with pytest.raises(recovery.CheckoutRecoveryHold, match="target_changed"):
        rehearse("toggle")
    assert recovery.open_checkout_capture(root=root, capture_id=saved.capture_id) == saved


def test_capture_interruption_and_mutation_leave_operator_evidence_intact(divergence, monkeypatch):
    root, _, _, _ = divergence
    before = checkout_evidence(root)
    copy_objects = recovery._copy_objects

    def interrupt(*args):
        copy_objects(*args)
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(recovery, "_copy_objects", interrupt)
        with pytest.raises(KeyboardInterrupt):
            capture(root)
    assert checkout_evidence(root) == before
    assert not list(recovery._storage(root).iterdir())

    (root / ".git/MERGE_HEAD").write_text(git(root, "rev-parse", "HEAD").decode())
    with pytest.raises(recovery.CheckoutRecoveryHold, match="unsupported_git_operation"):
        capture(root)
    assert checkout_evidence(root) == before
    (root / ".git/MERGE_HEAD").unlink()

    def move(*args):
        copy_objects(*args)
        (root / "amendment two.diff").write_bytes(b"new bytes")

    with monkeypatch.context() as patch:
        patch.setattr(recovery, "_copy_objects", move)
        with pytest.raises(recovery.CheckoutRecoveryHold, match="checkout_changed"):
            capture(root)
    expected = list(before)
    expected[6] = b"new bytes"
    assert checkout_evidence(root) == tuple(expected)
    saved = capture(root)
    (saved.repository.parent / "index").write_bytes(b"incomplete")
    with pytest.raises(recovery.CheckoutRecoveryHold, match="restore_unproved"):
        recovery.rehearse_operator_checkout(root=root, capture_id=saved.capture_id)


def test_capture_retains_material_beyond_preview_and_rejects_hidden_index_flags(divergence):
    root, _, _, _ = divergence
    for i in range(23):
        (root / f"extra-{i:02}").write_bytes(bytes([i, 255]))
    (root / "nested link").symlink_to("nonexistent-target")
    inspection = inspect_operator_trunk(root=root)
    assert len(inspection.paths) == 20 and inspection.omitted_paths > 0
    assert "extra-22" not in {path for _, path in inspection.paths}

    git(root, "update-index", "--skip-worktree", "executable")
    before = checkout_evidence(root)
    with pytest.raises(recovery.CheckoutRecoveryHold, match="unsupported_index_flags"):
        capture(root)
    assert checkout_evidence(root) == before
    git(root, "update-index", "--no-skip-worktree", "executable")

    saved = capture(root)
    with recovery.reconstruct_operator_checkout(root=root, capture_id=saved.capture_id) as (_, restored):
        assert (restored / "extra-22").read_bytes() == bytes([22, 255])
        assert os.readlink(restored / "nested link") == "nonexistent-target"
    replay = recovery.rehearse_operator_checkout(
        root=root, capture_id=saved.capture_id, scope_paths=("executable", "nested link"),
    )
    assert replay.prerequisite is None
    assert replay.working_modes == (("executable", 0o751),)
    assert git(saved.repository, "show", f"{replay.working_tree}:nested link") == b"nonexistent-target"
    assert recovery.rehearse_operator_checkout(
        root=root, capture_id=saved.capture_id, scope_paths=("missing",),
    ).prerequisite == "ambiguous_intent"
