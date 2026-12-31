"""Independent real-Git checkpoint recovery controls."""

import pytest

from cascade.board.errors import GitError
from cascade.feature.publication import prepare_feature_publication
from cascade.feature.repair import current_feature_repair_record
from cascade.review import review_record_for_feature
from cascade.task.action_recovery import load_action
from tests.feature.test_publication import (
    _completed_feature,
    _git,
    _isolation,
    _provider_inventory,
)


def test_legacy_single_pin_refuses_without_discarding_normalized_work(tmp_path, monkeypatch):
    # Stop at the explicit publication boundary, as in the mixed checkpoint
    # journey. Allow normalization to create its real lease and Git objects.
    monkeypatch.setattr("cascade.boss.rollup.on_task_merged", lambda *a, **kw: None)
    root, entry = _completed_feature(tmp_path, remote_state="mixed_checkpoint")
    remote_ref = "refs/remotes/origin/feat/feat_001"
    recovery = "refs/cascade/publication-recovery/feat_001"
    original = _git(entry.path, "rev-parse", "HEAD")
    action_id = "task_001:queued_merge"
    delivery = load_action(action_id, root=root)
    assert delivery["recovery_state"] == "completed"
    pair = delivery["metadata"]["final_validation"]
    assert pair["task_id"] == "task_001"
    assert "feature_repair" not in delivery["metadata"]
    assert current_feature_repair_record("feat_001", root=root) is None
    assert review_record_for_feature("feat_001", root=root) is None
    approval_file = root / ".cascade" / "feature_approvals.json"
    approval = approval_file.read_bytes()
    history = prepare_feature_publication("feat_001", root=root)
    assert history.remote_lease_sha == _git(entry.path, "rev-parse", remote_ref)
    assert history.tip_sha != original

    # The old implementation persisted only the remote lease. Reproduce that
    # durable shape after its locally successful but unpushed normalization.
    assert _git(entry.path, "rev-parse", "HEAD") == original
    _git(entry.path, "update-ref", recovery, history.remote_lease_sha)
    _git(entry.path, "update-ref", "refs/heads/feat/feat_001", history.tip_sha, original)
    # The reflog still identifies the exact old source in this fixture and
    # the completed Task still has its tested pair. Neither is a durable
    # publication authorization binding the original and normalized tips.
    assert _git(entry.path, "rev-parse", "feat/feat_001@{1}") == original
    before = _git(entry.path, "show-ref")
    for _ in range(2):
        with pytest.raises(GitError, match="publication recovery lacks exact checkpoint provenance"):
            prepare_feature_publication("feat_001", root=root)
        assert _git(entry.path, "show-ref") == before
        assert _git(entry.path, "rev-parse", "HEAD") == history.tip_sha
        assert _git(entry.path, "rev-parse", "HEAD^{tree}") == _git(
            entry.path, "rev-parse", f"{original}^{{tree}}"
        )
        assert _git(entry.path, "status", "--porcelain", "--untracked-files=no") == ""
        assert load_action(action_id, root=root) == delivery
        assert current_feature_repair_record("feat_001", root=root) is None
        assert review_record_for_feature("feat_001", root=root) is None
        assert approval_file.read_bytes() == approval
