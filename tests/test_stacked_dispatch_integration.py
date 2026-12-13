"""Stacked PR dispatch selection and durable PR identity (task_007_001_002)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import DiscoveredModel
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.stacked_dispatch import (
    FeatureDispatchSelection,
    persist_feature_dispatch_selection,
    read_feature_dispatch_selection,
    review_target_branch,
)
from cascade.war_room.room_settings import write_stacked_pr_enabled
from cascade.watchdog.dispatch import dispatch_feature
from cascade.watchdog.hooks import clear_hooks
from cascade.workspace.integration_worktree import integration_branch
from tests.support import add_doc as _add_doc, approve_board_feature, make_repo


@pytest.fixture(autouse=True)
def supported_inventory(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_hooks()
    now = time.time()
    inventory = ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                provider_id="codex",
                display_name="Codex",
                models=(DiscoveredModel(id="offered", display_name="Offered"),),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 300, 300),
    )
    monkeypatch.setattr("cascade.approvals.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    yield
    clear_hooks()


def add_doc(root: Path, **kwargs):
    doc = _add_doc(root, **kwargs)
    roles = {
        "epic": ("epic_manager", "epic_architect", "feature_lead", "feature_architect", "swe"),
        "feature": ("feature_lead", "feature_architect", "swe"),
        "task": ("swe",),
    }[doc.meta.tier]
    doc.meta.provider = "codex"
    doc.meta.models = {role: "offered" for role in roles}
    write_doc(doc, root=root)
    return read_doc(doc.meta.id, root=root)


def _activate_and_open_epic(root: Path, epic_id: str = "epic_001") -> None:
    from cascade.watchdog.dispatch import activate_epic

    add_doc(root, id=epic_id, title="Epic", tier="epic", status="ready_to_plan")
    assert activate_epic(epic_id, "human", root=root).ok


def _seed_predecessor_review(root: Path, feature_id: str, *, epic_id: str = "epic_001") -> None:
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    state: dict[str, object] = {}
    if path.is_file():
        state = json.loads(path.read_text(encoding="utf-8"))
    state[feature_id] = {
        "url": f"https://github.example/o/r/pull/{feature_id}",
        "number": "1",
        "forge": "github",
        "source_branch": integration_branch("feature", feature_id),
        "target_branch": integration_branch("epic", epic_id),
        "draft": False,
        "closed": False,
    }
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def test_disabled_path_retains_merge_gate(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", False, root=root)
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(root, id="feat_002", title="Second", tier="feature", parent="epic_001", depends_on=["feat_001"])
    _seed_predecessor_review(root, "feat_001")
    approve_board_feature(root, "feat_002")

    result = dispatch_feature("feat_002", "human", root=root)
    assert result.ok is False
    assert result.reason == "feature_awaiting_merge"


def test_stacked_allows_unmerged_predecessor_and_persists_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    _seed_predecessor_review(root, "feat_001")
    approve_board_feature(root, "feat_002")

    result = dispatch_feature("feat_002", "human", root=root)
    assert result.ok is True
    selection = read_feature_dispatch_selection("feat_002", root=root)
    assert selection is not None
    assert selection.predecessor_id == "feat_001"
    assert selection.base_branch == integration_branch("feature", "feat_001")


def test_first_feature_uses_epic_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    add_doc(root, id="feat_001", title="First", tier="feature", parent="epic_001")
    approve_board_feature(root, "feat_001")

    assert dispatch_feature("feat_001", "human", root=root).ok
    selection = read_feature_dispatch_selection("feat_001", root=root)
    assert selection is not None
    assert selection.predecessor_id is None
    assert selection.base_branch == integration_branch("epic", "epic_001")


def test_unpublished_stack_targets_epic_if_predecessor_merges_before_review(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    add_doc(root, id="feat_001", title="First", tier="feature", status="completed", parent="epic_001")
    add_doc(root, id="feat_002", title="Second", tier="feature", status="active", parent="epic_001")
    _seed_predecessor_review(root, "feat_001")
    persist_feature_dispatch_selection(
        FeatureDispatchSelection("feat_002", "feat/feat_001", "feat_001"), root=root
    )
    reviews_path = root / ".cascade" / "reviews.json"
    reviews = json.loads(reviews_path.read_text(encoding="utf-8"))
    reviews["feat_001"]["closed"] = True
    reviews_path.write_text(json.dumps(reviews) + "\n", encoding="utf-8")

    assert review_target_branch("feat_002", "epic_001", root=root) == "epic/epic_001"
    assert read_feature_dispatch_selection("feat_002", root=root) == FeatureDispatchSelection(
        "feat_002", "epic/epic_001", None
    )


def test_published_stack_keeps_review_target_after_predecessor_merges(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    add_doc(root, id="feat_001", title="First", tier="feature", status="completed", parent="epic_001")
    add_doc(root, id="feat_002", title="Second", tier="feature", status="active", parent="epic_001")
    _seed_predecessor_review(root, "feat_001")
    _seed_predecessor_review(root, "feat_002")
    persist_feature_dispatch_selection(
        FeatureDispatchSelection("feat_002", "feat/feat_001", "feat_001"), root=root
    )
    reviews_path = root / ".cascade" / "reviews.json"
    reviews = json.loads(reviews_path.read_text(encoding="utf-8"))
    reviews["feat_001"]["closed"] = True
    reviews_path.write_text(json.dumps(reviews) + "\n", encoding="utf-8")

    assert review_target_branch("feat_002", "epic_001", root=root) == "feat/feat_001"
    assert read_feature_dispatch_selection("feat_002", root=root) == FeatureDispatchSelection(
        "feat_002", "feat/feat_001", "feat_001"
    )


def test_merged_predecessor_falls_back_to_epic_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    path = root / ".cascade" / "reviews.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "feat_001": {
                    "url": "https://github.example/o/r/pull/1",
                    "number": "1",
                    "forge": "github",
                    "source_branch": integration_branch("feature", "feat_001"),
                    "target_branch": integration_branch("epic", "epic_001"),
                    "draft": False,
                    "closed": True,
                }
            }
        )
        + "\n",
        encoding="utf-8",
    )
    approve_board_feature(root, "feat_002")

    assert dispatch_feature("feat_002", "human", root=root).ok
    selection = read_feature_dispatch_selection("feat_002", root=root)
    assert selection is not None
    assert selection.predecessor_id is None
    assert selection.base_branch == integration_branch("epic", "epic_001")


def test_fan_in_fails_closed(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    for fid in ("feat_001", "feat_002"):
        add_doc(
            root,
            id=fid,
            title=fid,
            tier="feature",
            status="completed",
            parent="epic_001",
        )
        _seed_predecessor_review(root, fid)
    add_doc(
        root,
        id="feat_003",
        title="Join",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001", "feat_002"],
    )
    approve_board_feature(root, "feat_003")

    result = dispatch_feature("feat_003", "human", root=root)
    assert result.ok is False
    assert result.reason == "unsupported_topology"


def test_fan_in_with_merged_predecessors_uses_epic_base(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    for fid in ("feat_001", "feat_002"):
        add_doc(
            root,
            id=fid,
            title=fid,
            tier="feature",
            status="completed",
            parent="epic_001",
        )
        _seed_predecessor_review(root, fid)
    path = root / ".cascade" / "reviews.json"
    reviews = json.loads(path.read_text(encoding="utf-8"))
    for fid in ("feat_001", "feat_002"):
        reviews[fid]["closed"] = True
    path.write_text(json.dumps(reviews), encoding="utf-8")
    add_doc(
        root,
        id="feat_003",
        title="Join",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001", "feat_002"],
    )
    approve_board_feature(root, "feat_003")

    assert dispatch_feature("feat_003", "human", root=root).ok
    selection = read_feature_dispatch_selection("feat_003", root=root)
    assert selection is not None
    assert selection.predecessor_id is None
    assert selection.base_branch == integration_branch("epic", "epic_001")


def test_missing_predecessor_identity_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    approve_board_feature(root, "feat_002")

    result = dispatch_feature("feat_002", "human", root=root)
    assert result.ok is False
    assert result.reason == "missing_predecessor_pr_identity"


def test_completion_rejects_without_pr_link(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from cascade.board.errors import SchemaError

    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Feature",
        tier="feature",
        status="active",
        parent="epic_001",
    )
    monkeypatch.setattr("cascade.review.review_enabled", lambda _root: True)

    with pytest.raises(SchemaError, match="feature_pull_request_required"):
        move_doc("feat_001", "completed", root=root)


def test_dispatch_selection_idempotent_on_retry(tmp_path: Path) -> None:
    from cascade.board.types import BoardIndex
    from cascade.stacked_dispatch import ensure_feature_dispatch_selection

    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    add_doc(root, id="feat_001", title="First", tier="feature", parent="epic_001")
    meta = read_doc("feat_001", root=root).meta
    epic_meta = read_doc("epic_001", root=root).meta
    board = BoardIndex(by_id={"feat_001": meta, "epic_001": epic_meta})

    first = ensure_feature_dispatch_selection("feat_001", meta, board, root=root)
    second = ensure_feature_dispatch_selection("feat_001", meta, board, root=root)
    assert first.ok and second.ok
    assert first.selection == second.selection


def test_automatic_dispatch_resumes_retained_feature_after_predecessor_merge(tmp_path, monkeypatch):
    import subprocess
    from cascade.automation import reconcile_approval_dispatch
    from cascade.feature.readiness_evidence import read_dispatch_attempt
    from cascade.workspace.integration_worktree import create_integration_worktree, get_integration_worktree

    root = make_repo(tmp_path)
    _activate_and_open_epic(root)
    epic = get_integration_worktree(root, "epic", "epic_001")
    add_doc(epic.path, id="feat_001", title="First", tier="feature", status="completed", parent="epic_001")
    add_doc(epic.path, id="feat_002", title="Retained copy", tier="feature", parent="epic_001",
            depends_on=["feat_001"])
    for work_id in ("feat_001", "feat_002"):
        create_integration_worktree(
            "feature", work_id, branch=f"feat/{work_id}", base_ref=epic.branch, trunk=root,
        )
    owner = get_integration_worktree(root, "feature", "feat_002")
    owned = read_doc("feat_002", root=owner.path)
    owned.body += "\nThe Feature owner's resumed plan.\n"
    write_doc(owned, root=owner.path)
    worktree_file = owner.path / "kept-local-evidence"
    worktree_file.write_text("kept")

    _seed_predecessor_review(root, "feat_001")
    review_file = root / ".cascade/reviews.json"
    reviews = json.loads(review_file.read_text())
    reviews["feat_001"]["closed"] = True
    review_file.write_text(json.dumps(reviews))
    monkeypatch.setattr("cascade.review.feature_delivery_view", lambda *a, **kw: {"phase": "verified_integrated"})
    write_stacked_pr_enabled("epic_001", True, root=root)
    approve_board_feature(root, "feat_002")
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    previous = FeatureDispatchSelection("feat_002", "feat/feat_001", "feat_001")
    persist_feature_dispatch_selection(previous, root=root)

    def git(checkout, *args):
        return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()

    git(epic.path, "commit", "--allow-empty", "-m", "Accept predecessor into Epic")
    assert reconcile_approval_dispatch(root)["features"] == []
    assert read_dispatch_attempt("feat_002", root=root)["reason_code"] == "stale_dispatch_selection"
    assert read_feature_dispatch_selection("feat_002", root=root) == previous

    git(owner.path, "merge", "--no-edit", epic.branch)
    assert reconcile_approval_dispatch(root)["features"] == ["feat_002"]
    current = read_doc("feat_002", root=owner.path)
    assert current.meta.status == "active"
    assert "The Feature owner's resumed plan." in current.body
    assert worktree_file.read_text() == "kept"
    assert read_feature_dispatch_selection("feat_002", root=root) == FeatureDispatchSelection(
        "feat_002", epic.branch, None,
    )
    assert reconcile_approval_dispatch(root)["features"] == []


def test_feature_room_override_disables_stacked(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    write_stacked_pr_enabled("feat_002", False, root=root)
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        status="completed",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    _seed_predecessor_review(root, "feat_001")
    approve_board_feature(root, "feat_002")

    result = dispatch_feature("feat_002", "human", root=root)
    assert result.ok is False
    assert result.reason == "feature_awaiting_merge"


@pytest.mark.parametrize('shape', ['chain', 'divergent', 'missing'])
@pytest.mark.parametrize('automatic', [False, True])
def test_multiple_predecessors_require_a_git_base_containing_their_work(tmp_path, shape, automatic):
    import subprocess
    from cascade.workspace.integration_worktree import get_integration_worktree

    root = make_repo(tmp_path)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled('epic_001', True, root=root)
    for fid in ('feat_001', 'feat_002'):
        add_doc(root, id=fid, title=fid, tier='feature', status='completed', parent='epic_001')
        _seed_predecessor_review(root, fid)
    add_doc(root, id='feat_003', title='Join', tier='feature', parent='epic_001',
            depends_on=['feat_001', 'feat_002'])
    approve_board_feature(root, 'feat_003')

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()

    initial_branch = git('branch', '--show-current')
    base = git('rev-parse', 'HEAD')
    git('checkout', '-b', 'feat/feat_001')
    (root / 'first.py').write_text('FIRST = True\n')
    git('add', 'first.py')
    git('commit', '-m', 'first predecessor')
    first = git('rev-parse', 'HEAD')
    git('checkout', '-b', 'feat/feat_002', base if shape == 'divergent' else first)
    (root / 'second.py').write_text('SECOND = True\n')
    git('add', 'second.py')
    git('commit', '-m', 'second predecessor')
    git('checkout', initial_branch)
    if shape == 'missing':
        git('branch', '-D', 'feat/feat_001')
    if automatic:
        from cascade.automation import reconcile_approval_dispatch
        from cascade.feature.readiness_evidence import read_dispatch_attempt

        (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
        released = reconcile_approval_dispatch(root)
        attempt = read_dispatch_attempt("feat_003", root=root)
        assert attempt is not None
        assert ("feat_003" in released["features"]) == (shape == "chain")
        from types import SimpleNamespace
        result = SimpleNamespace(ok=attempt["outcome"] == "started", reason=attempt["reason_code"])
    else:
        result = dispatch_feature('feat_003', 'human', root=root)
    if shape in ('divergent', 'missing'):
        assert not result.ok
        assert result.reason == 'unsupported_topology'
        assert read_feature_dispatch_selection('feat_003', root=root) is None
    else:
        assert result.ok, result.reason
        selection = read_feature_dispatch_selection('feat_003', root=root)
        assert selection.predecessor_id == 'feat_002'
        assert selection.base_branch == 'feat/feat_002'
        owned = get_integration_worktree(root, 'feature', 'feat_003')
        assert (owned.path / 'first.py').is_file()
        assert (owned.path / 'second.py').is_file()


def test_mixed_closed_and_open_predecessors_require_accepted_epic_ancestry(tmp_path):
    import subprocess
    from cascade.stacked_dispatch import _covering_predecessor

    root = make_repo(tmp_path)
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()
    git('commit', '--allow-empty', '-m', 'base')
    base = git('rev-parse', 'HEAD')
    tree = git('rev-parse', 'HEAD^{tree}')
    accepted = git('commit-tree', tree, '-p', base, '-m', 'accepted predecessor')
    stacked = git('commit-tree', tree, '-p', accepted, '-m', 'open stack')
    git('branch', 'epic/epic_001', accepted)
    git('branch', 'feat/feat_002', stacked)
    assert _covering_predecessor({'feat_002': 'feat/feat_002'},
        epic_branch='epic/epic_001', require_epic=True, root=root) == 'feat_002'
    newer = git('commit-tree', tree, '-p', accepted, '-m', 'another accepted predecessor')
    git('update-ref', 'refs/heads/epic/epic_001', newer)
    assert _covering_predecessor({'feat_002': 'feat/feat_002'},
        epic_branch='epic/epic_001', require_epic=True, root=root) is None
