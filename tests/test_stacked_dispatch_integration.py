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
def supported_inventory(compatible_provider_cli, monkeypatch: pytest.MonkeyPatch) -> None:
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
        if automatic:
            assert 'Feature team' in attempt['detail']
            assert 'feat/feat_001' in attempt['detail']
            assert 'feat/feat_002' in attempt['detail']
            reconcile_approval_dispatch(root)
            assert read_dispatch_attempt('feat_003', root=root) == attempt
            if shape == 'missing':
                git('branch', 'feat/feat_001', first)
                assert reconcile_approval_dispatch(root)['features'] == ['feat_003']
                assert not reconcile_approval_dispatch(root)['features']
                return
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


def test_stack_coverage_requires_verified_relocation_and_no_product_changes(tmp_path):
    import subprocess
    from cascade.board.types import BoardIndex
    from cascade.stacked_dispatch import _covering_predecessor
    from cascade.workspace.integration_worktree import create_integration_worktree

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    card = add_doc(root, id="feat_002", title="Second", tier="feature", parent="epic_001")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    git("checkout", "-b", "feat/feat_001")
    git("add", ".")
    git("commit", "--allow-empty", "-m", "first implementation")
    checkout = create_integration_worktree(
        "feature", "feat_002", branch="feat/feat_002", base_ref="HEAD", trunk=root,
    )
    move_doc("feat_002", "active", root=checkout.path)
    active = read_doc("feat_002", root=checkout.path).meta
    git("rm", str(card.meta.path))
    git("commit", "-m", "docs: relocate feat_002")

    def select(owners):
        return _covering_predecessor(
            {"feat_001": "feat/feat_001", "feat_002": "feat/feat_002"},
            epic_branch="epic/epic_001", require_epic=False, root=root,
            board=BoardIndex(by_id=owners),
        )

    assert select({}) is None
    assert select({"feat_002": active}) == "feat_002"
    (root / "product.py").write_text("change = True\n")
    git("add", "product.py")
    git("commit", "--amend", "--no-edit")
    assert select({"feat_002": active}) is None


@pytest.mark.parametrize("conflict", [False, True])
def test_parallel_reviews_dispatch_with_all_published_inputs(tmp_path, conflict, monkeypatch):
    """Exercise the automation sweep, Git worktrees, Task delivery and PR preparation."""
    import subprocess
    from cascade.automation import reconcile_approval_dispatch
    from cascade.boss.merge import merge_task_branch
    from cascade.boss.rollup import write_closeout
    from cascade.feature.publication import prepare_feature_publication
    from cascade.feature.readiness_evidence import read_dispatch_attempt
    from cascade.task.git_tools import swe_commit
    from cascade.task.worktree import get_task_run
    from cascade.watchdog import dispatch_task
    from cascade.workspace.integration_worktree import get_integration_worktree

    root = make_repo(tmp_path)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    _activate_and_open_epic(root)
    epic = get_integration_worktree(root, "epic", "epic_001")
    write_stacked_pr_enabled("epic_001", True, root=root)
    deps = ["feat_001", "feat_002", "feat_003"]
    for pred in deps:
        add_doc(root, id=pred, title=pred, tier="feature", status="completed", parent="epic_001")
        _seed_predecessor_review(root, pred)
    add_doc(root, id="feat_004", title="Join", tier="feature", parent="epic_001", depends_on=deps)
    approve_board_feature(root, "feat_004")
    start = git("branch", "--show-current")
    base = git("rev-parse", "HEAD")
    registry = root / ".cascade" / "reviews.json"
    reviews = json.loads(registry.read_text())
    for pred in deps:
        git("checkout", "-b", reviews[pred]["source_branch"], base)
        filename = "shared.py" if conflict else pred + ".py"
        (root / filename).write_text(f"VALUE = '{pred}'\n")
        git("add", filename)
        git("commit", "-m", pred)
        reviews[pred]["source_head"] = git("rev-parse", "HEAD")
        (root / "private.txt").write_text("unpublished")
        git("add", "private.txt")
        git("commit", "-m", "private notes")
    git("checkout", start)
    before = {b: git("rev-parse", b) for b in [epic.branch, *["feat/" + p for p in deps]]}
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    # Simulate a queued Feature refused on the previous sweep.
    assert not reconcile_approval_dispatch(root)["features"]
    assert read_dispatch_attempt("feat_004", root=root)["reason_code"] == "unsupported_topology"
    registry.write_text(json.dumps(reviews))
    released = reconcile_approval_dispatch(root)["features"]
    attempt = read_dispatch_attempt("feat_004", root=root)
    assert {b: git("rev-parse", b) for b in before} == before
    assert json.loads(registry.read_text()) == reviews
    assert "cascade-stack-" not in git("worktree", "list")
    entry = get_integration_worktree(root, "feature", "feat_004")
    if conflict:
        assert not released and entry is None
        assert attempt["reason_code"] == "stack_merge_conflict"
        assert "shared.py" in attempt["detail"]
        assert read_feature_dispatch_selection("feat_004", root=root) is None
        assert read_doc("feat_004", root=root).meta.status == "backlog"

        # The prerequisite teams publish a consistent resolution of shared.py.
        resolved_tree = reviews[deps[0]]["source_head"] + "^{tree}"
        for pred in deps[1:]:
            review_row = reviews[pred]
            tip = git("commit-tree", resolved_tree, "-p", review_row["source_head"], "-m", "Resolve shared.py")
            git("branch", "-f", review_row["source_branch"], tip)
            review_row["source_head"] = tip
        registry.write_text(json.dumps(reviews))
        assert reconcile_approval_dispatch(root)["features"] == ["feat_004"]
        assert not reconcile_approval_dispatch(root)["features"]
        entry = get_integration_worktree(root, "feature", "feat_004")
        assert (entry.path / "shared.py").read_text() == "VALUE = 'feat_001'\n"
        assert json.loads(registry.read_text()) == reviews
        return
    assert released == ["feat_004"], attempt
    assert not reconcile_approval_dispatch(root)["features"]
    assert entry and not (entry.path / "private.txt").exists()
    selection = read_feature_dispatch_selection("feat_004", root=root)
    assert selection.base_branch == epic.branch and not selection.predecessor_id
    assert dict(selection.stack_heads) == {
        epic.branch: before[epic.branch],
        **{reviews[p]["source_branch"]: reviews[p]["source_head"] for p in deps},
    }
    for branch, revision in selection.stack_heads:
        git("merge-base", "--is-ancestor", revision, entry.base_sha)
    for pred in deps:
        assert (entry.path / (pred + ".py")).exists()
    assert review_target_branch("feat_004", "epic_001", root=root, refresh=True) == epic.branch

    # A human drives the Task handoff after the automated Feature start.
    (root / "cascade.toml").write_text("[automation]\nenabled = false\n")
    add_doc(entry.path, id="task_001", title="Verify", tier="task", parent="feat_004")
    assert dispatch_task("task_001", "human", root=root).ok
    run = get_task_run("task_001")
    (run.worktree / "verification.py").write_text("VERIFIED = True\n")
    swe_commit("verify integration", task_id="task_001", task_run=run, root=root)
    assert merge_task_branch("task_001", root=root).ok
    write_closeout("feat_004", "Verified all inputs.", root=entry.path)
    publication = prepare_feature_publication("feat_004", root=root)
    assert publication.base_sha == entry.base_sha
    assert publication.task_ids == ("task_001",)
    assert len(publication.commits) == 1

    import cascade.review as review
    from cascade.tracking import MergeRequest

    reviews_created = []

    def create(_root, **kwargs):
        reviews_created.append(kwargs)
        return MergeRequest(
            url="https://example.test/pull/4", number="4", forge="github", draft=False,
            source_branch=kwargs["source_branch"], target_branch=kwargs["target_branch"],
        )

    monkeypatch.setattr(review, "review_enabled", lambda _: True)
    monkeypatch.setattr(review, "push_branch", lambda *args, **kwargs: None)
    monkeypatch.setattr(review, "find_merge_request", lambda *args, **kwargs: None)
    monkeypatch.setattr(review, "create_merge_request", create)
    assert review.ensure_feature_review("feat_004", root=root).target_branch == epic.branch
    assert len(reviews_created) == 1
    for pred in deps:
        assert reviews[pred]["source_branch"] in reviews_created[0]["body"]
        assert reviews[pred]["source_head"][:12] in reviews_created[0]["body"]


def test_parallel_siblings_start_while_declared_predecessor_still_blocks(tmp_path):
    root = make_repo(tmp_path, git=False)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    for i in range(1, 4):
        key = f"feat_00{i}"
        add_doc(root, id=key, title=key, tier="feature", parent="epic_001",
                depends_on=["feat_001"] if i == 3 else [])
        approve_board_feature(root, key)
    assert dispatch_feature("feat_001", "human", root=root).ok
    assert dispatch_feature("feat_002", "human", root=root).ok
    assert not dispatch_feature("feat_003", "human", root=root).ok
    assert read_feature_dispatch_selection("feat_002", root=root).base_branch == "epic/epic_001"


@pytest.mark.parametrize("shape", ["published", "private_only", "stale_pin"])
def test_join_uses_published_stack_despite_private_tails(tmp_path, shape):
    """Two independent siblings published in reverse order, then completed locally."""
    import subprocess

    from cascade.automation import reconcile_approval_dispatch
    from cascade.feature.readiness_evidence import read_dispatch_attempt
    from cascade.workspace.integration_worktree import get_integration_worktree

    root = make_repo(tmp_path)
    _activate_and_open_epic(root)
    write_stacked_pr_enabled("epic_001", True, root=root)
    siblings = ["feat_001", "feat_002"]
    for fid in siblings:
        add_doc(root, id=fid, title=fid, tier="feature", status="completed", parent="epic_001")
        _seed_predecessor_review(root, fid)
    add_doc(root, id="feat_003", title="Cards", tier="feature", parent="epic_001",
            depends_on=siblings)
    approve_board_feature(root, "feat_003")
    registry = root / ".cascade" / "reviews.json"
    reviews = json.loads(registry.read_text())

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    def commit(path, content):
        (root / path).write_text(content)
        git("add", path)
        git("commit", "-m", path)
        return git("rev-parse", "HEAD")

    original = git("branch", "--show-current")
    base = git("rev-parse", "HEAD")
    git("checkout", "-b", "feat/feat_002")
    first = commit("reconcile.py", "READY = True\n")
    private = commit("local.md", "private closeout")
    git("checkout", "-b", "feat/feat_001", base if shape == "private_only" else first)
    second = commit("submit.py", "READY = True\n")
    if shape == "private_only":
        git("merge", "--no-edit", private)
    commit("notes.md", "private planning")
    git("checkout", original)
    reviews["feat_002"]["source_head"] = first
    reviews["feat_001"].update(source_head=private if shape == "stale_pin" else second,
                               target_branch="feat/feat_002" if shape != "private_only" else "epic/epic_001")
    registry.write_text(json.dumps(reviews))
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    released = reconcile_approval_dispatch(root)
    if shape == "stale_pin":
        assert released["features"] == []
        assert read_dispatch_attempt("feat_003", root=root)["reason_code"] == "unsupported_topology"
        return
    assert released["features"] == ["feat_003"]
    selected = read_feature_dispatch_selection("feat_003", root=root)
    entry = get_integration_worktree(root, "feature", "feat_003")
    if shape == "published":
        assert selected.base_branch == "feat/feat_001"
        assert selected.predecessor_id == "feat_001"
        assert entry.base_sha == second
    else:
        assert selected.base_branch == "epic/epic_001" and selected.stack_heads
    for path in ("submit.py", "reconcile.py"):
        assert (entry.path / path).exists()
    for path in ("local.md", "notes.md"):
        assert not (entry.path / path).exists()
    assert not reconcile_approval_dispatch(root)["features"]
