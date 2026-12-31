"""Draft planning evidence must be visible before formal publication."""
import subprocess

from cascade.board.store import read_doc, write_doc
from cascade.war_room.plan_comparison import brief_comparison, plan_comparison, compare_document
from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry
from tests.support import make_repo, add_doc


def git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, text=True).strip()


def commit(root, message):
    git(root, 'add', '.')
    git(root, 'commit', '-qm', message)
    return git(root, 'rev-parse', 'HEAD')


def test_draft_keeps_full_context_and_all_designs_across_multiple_commits(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    (root / 'DESIGN.md').write_text('# Existing design\n\nUnchanged context.\n')
    (root / 'old').mkdir()
    (root / 'old/DESIGN.md').write_text('Retired component\n')
    (root / 'stable').mkdir()
    (root / 'stable/DESIGN.md').write_text('Stable design\n')
    base = commit(root, 'baseline')
    # A registered owner is sufficient; no architecture publication is created.
    save_registry(root, [IntegrationWorktree('epic', 'epic_001', git(root, 'branch', '--show-current'), root, base)])
    doc = read_doc('epic_001', root=root)
    doc.body += '\n## Recovery policy\n\nPreserve history.\n'
    write_doc(doc, root=root)
    (root / 'DESIGN.md').write_text('# Existing design\n\nUnchanged context.\n\nNew requirement.\n')
    commit(root, 'first planning changes')
    (root / 'new').mkdir()
    (root / 'new/DESIGN.md').write_text('# New component\n')
    (root / 'old/DESIGN.md').unlink()
    proposed = commit(root, 'second planning changes')
    # Working tree edits cannot silently enter a revision-pinned comparison.
    (root / 'DESIGN.md').write_text('Uncommitted draft\n')
    from cascade.war_room import plan_comparison as comparison
    read_blob = comparison._blob

    def changed_blob(root, revision, path):
        assert path != "stable/DESIGN.md"
        return read_blob(root, revision, path)

    sides = []

    def plan_side(root, revision, path):
        assert path and path.startswith("docs/epics/")
        sides.append(revision)
        return read_blob(root, revision, path)

    monkeypatch.setattr(comparison, "_blob", plan_side)
    brief = comparison.brief_comparison(root, "epic_001")
    assert sides == [base, proposed]
    assert "designs" not in brief and "design_tree" not in brief
    assert not brief["plan"]["current"].startswith("---")
    monkeypatch.setattr(comparison, "_blob", changed_blob)
    result = plan_comparison(root, 'epic_001')
    assert brief["plan"] == result["plan"]
    assert result['state'] == 'draft'
    assert result['current_revision'] == base
    assert result['proposed_revision'] == proposed
    assert 'Preserve history.' in result['plan']['proposed']
    assert 'Preserve history.' not in result['plan']['current']
    designs = {d['path']: d for d in result['designs']}
    assert set(designs) == {'DESIGN.md', 'new/DESIGN.md', 'old/DESIGN.md'}
    assert 'Unchanged context.' in designs['DESIGN.md']['current']
    assert 'New requirement.' in designs['DESIGN.md']['proposed']
    assert 'Uncommitted' not in designs['DESIGN.md']['proposed']
    assert designs['new/DESIGN.md']['current'] == ''
    assert designs['old/DESIGN.md']['proposed'] == ''
    assert designs['DESIGN.md']['added_lines'] == [4, 5]
    assert {row['path']: row['state'] for row in result['design_tree']} == {
        'DESIGN.md': 'changed', 'new/DESIGN.md': 'added',
        'old/DESIGN.md': 'removed', 'stable/DESIGN.md': 'unchanged',
    }


def test_undispatched_feature_uses_owning_epic_branch(tmp_path):
    root = make_repo(tmp_path)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    base = commit(root, 'baseline')
    save_registry(root, [IntegrationWorktree('epic', 'epic_001', git(root, 'branch', '--show-current'), root, base)])
    feature = add_doc(root, id='feat_001_001', title='Repair', tier='feature', parent='epic_001')
    git(root, "rm", "--cached", str(feature.meta.path.relative_to(root)))
    git(root, "commit", "-qm", "leave brief only in checkout")
    assert brief_comparison(root, "feat_001_001")["state"] == "unavailable"
    commit(root, 'feature brief')
    result = plan_comparison(root, 'feat_001_001')
    assert result['state'] == 'draft'
    assert result['owner_work_id'] == 'epic_001'
    assert result['plan']['current'] == ''
    assert result['plan']['added_lines']


def test_missing_branch_is_unavailable_not_no_changes(tmp_path):
    root = make_repo(tmp_path)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    result = plan_comparison(root, 'epic_001')
    assert result['state'] == 'unavailable'
    assert 'registered planning branch' in result['message']


def test_changed_line_ranges_preserve_unchanged_document_context():
    result = compare_document('DESIGN.md', 'heading\nold\ncontext\n', 'heading\nnew\ncontext\n')
    assert result['removed_lines'] == [2]
    assert result['added_lines'] == [2]
    assert result['current'].endswith('context\n')


def test_draft_diagram_polling_keeps_snapshot_pair_when_planning_advances(tmp_path):
    from cascade.war_room.plan_comparison import draft_diagrams
    from cascade.workspace.architecture_snapshots import ArchitectureSnapshotStore
    from cascade.workspace.types import ProjectContext

    root = make_repo(tmp_path)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    base = commit(root, 'baseline')
    checkout = root / '.cascade/worktrees/epic_epic_001'
    checkout.parent.mkdir(parents=True, exist_ok=True)
    git(root, 'worktree', 'add', '-b', 'epic/epic_001', str(checkout))
    save_registry(root, [IntegrationWorktree('epic', 'epic_001', 'epic/epic_001', checkout, base)])
    (checkout / 'proposal.txt').write_text('first proposal\n')
    first_head = commit(checkout, 'first proposal')
    first = draft_diagrams(root, 'epic_001')
    assert first['state'] == 'missing_mapping'  # An unavailable model is explicit.
    (checkout / 'proposal.txt').write_text('later proposal\n')
    commit(checkout, 'later proposal')
    polled = draft_diagrams(root, 'epic_001', snapshot_ids=first['snapshot_ids'])
    assert polled['snapshot_ids'] == first['snapshot_ids']
    assert polled['approval_context'] is None
    with ArchitectureSnapshotStore(ProjectContext.colocated(root), root) as store:
        assert store.get(polled['snapshot_ids']['proposed']).descriptor['revisions']['code'] == first_head


def test_project_projection_preserves_current_main_and_applies_proposal_without_checkout_changes(tmp_path):
    from cascade.war_room.plan_comparison import project_projection_revision

    root = make_repo(tmp_path)
    (root / 'architecture.txt').write_text('existing project\n')
    base = commit(root, 'project baseline')
    git(root, 'branch', 'proposal', base)
    (root / 'landed.txt').write_text('already delivered on main\n')
    current = commit(root, 'unrelated work lands')
    branch = root.parent / 'proposal'
    git(root, 'worktree', 'add', str(branch), 'proposal')
    (branch / 'architecture.txt').write_text('expected project after completion\n')
    proposal = commit(branch, 'proposed architecture')
    (root / 'architecture.txt').write_text('local uncommitted work must survive\n')
    status = git(root, 'status', '--porcelain')
    index_tree = git(root, 'write-tree')
    result = project_projection_revision(root, current, proposal)
    assert result not in {current, proposal}
    assert git(root, 'show', result + ':landed.txt') == 'already delivered on main'
    assert git(root, 'show', result + ':architecture.txt') == 'expected project after completion'
    assert git(root, 'rev-parse', 'HEAD') == current
    assert git(branch, 'rev-parse', 'HEAD') == proposal
    assert git(root, 'write-tree') == index_tree
    assert git(root, 'status', '--porcelain') == status
    assert (root / 'architecture.txt').read_text() == 'local uncommitted work must survive\n'
    assert project_projection_revision(root, current, proposal) == result


def test_project_projection_reports_conflicts_instead_of_removing_current_work(tmp_path):
    import pytest
    from cascade.war_room.plan_comparison import ProjectProjectionConflict, project_projection_revision

    root = make_repo(tmp_path)
    (root / 'architecture.txt').write_text('original\n')
    base = commit(root, 'baseline')
    git(root, 'branch', 'proposal', base)
    (root / 'architecture.txt').write_text('already delivered change\n')
    current = commit(root, 'main change')
    branch = root.parent / 'proposal'
    git(root, 'worktree', 'add', str(branch), 'proposal')
    (branch / 'architecture.txt').write_text('conflicting proposal\n')
    proposal = commit(branch, 'proposal change')
    with pytest.raises(ProjectProjectionConflict, match='conflicts with the current project.*architecture.txt'):
        project_projection_revision(root, current, proposal)
    assert (root / 'architecture.txt').read_text() == 'already delivered change\n'
    assert git(root, 'rev-parse', 'HEAD') == current
    assert git(root, 'status', '--porcelain') == ''


def test_diagram_current_is_latest_project_not_work_item_starting_revision(tmp_path):
    from cascade.war_room.plan_comparison import draft_diagrams
    from cascade.workspace.architecture_snapshots import ArchitectureSnapshotStore
    from cascade.workspace.types import ProjectContext

    root = make_repo(tmp_path)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    base = commit(root, 'baseline')
    checkout = root / '.cascade/worktrees/epic_epic_001'
    checkout.parent.mkdir(parents=True, exist_ok=True)
    git(root, 'worktree', 'add', '-b', 'epic/epic_001', str(checkout))
    save_registry(root, [IntegrationWorktree('epic', 'epic_001', 'epic/epic_001', checkout, base)])
    (checkout / 'planned.txt').write_text('proposed change\n')
    proposal = commit(checkout, 'proposal')
    (root / 'already-delivered.txt').write_text('current project\n')
    current = commit(root, 'project advances after epic starts')
    result = draft_diagrams(root, 'epic_001')
    assert result['project_revisions']['current'] == current != base
    assert result['project_revisions']['proposal_source'] == proposal
    with ArchitectureSnapshotStore(ProjectContext.colocated(root), root) as store:
        baseline = store.get(result['snapshot_ids']['current'])
        projected = store.get(result['snapshot_ids']['proposed'])
        assert baseline.descriptor['revisions']['code'] == current
        revision = projected.descriptor['revisions']['code']
        assert git(root, 'show', revision + ':already-delivered.txt') == 'current project'
        assert git(root, 'show', revision + ':planned.txt') == 'proposed change'
    (root / 'next.txt').write_text('next integration\n')
    commit(root, 'project advances during rendering')
    pinned = draft_diagrams(root, 'epic_001', snapshot_ids=result['snapshot_ids'])
    assert pinned['newer_revision_available'] is True
    assert pinned['project_revisions'] == result['project_revisions']


def test_project_target_colors_cover_both_sides_renames_and_moves():
    from types import SimpleNamespace
    from cascade.war_room.plan_comparison import project_target_changes
    from cascade.workspace.c4_diff import C4IdentityChange, C4ContainmentChange

    diff = SimpleNamespace(
        identities=(
            C4IdentityChange('element', 'added', 'added'),
            C4IdentityChange('element', 'removed', 'removed'),
            C4IdentityChange('element', 'modified', 'changed'),
            C4IdentityChange('relationship', 'edge', 'changed'),
            C4IdentityChange('element', 'new-id', 'changed', previous_semantic_id='old-id'),
            C4IdentityChange('element', 'moved', 'unchanged'),
            C4IdentityChange('element', 'stable', 'unchanged'),
        ),
        containment=(C4ContainmentChange('moved', 'old-parent', 'new-parent'),),
    )
    colors = project_target_changes(diff)
    assert colors['added'] == 'added'  # proposed-only green
    assert colors['removed'] == 'removed'  # current-only red
    assert colors['modified'] == colors['edge'] == 'changed'  # amber on both sides
    assert colors['old-id'] == colors['new-id'] == 'changed'
    assert colors['moved'] == 'changed'
    assert colors['stable'] == 'unchanged'


def test_comparison_metadata_exposes_pinned_semantic_details(tmp_path):
    import hashlib
    import json
    from types import SimpleNamespace
    from cascade.war_room.plan_comparison import comparison_metadata
    workspace = {'model': {'softwareSystems': [{
        'id': '1', 'name': 'Project', 'properties': {'cascade.semanticId': 'element.project'},
        'containers': [{'id': '2', 'name': 'Service', 'description': 'Runs jobs',
                        'technology': 'Python', 'tags': 'Worker',
                        'properties': {'cascade.semanticId': 'element.service', 'decision': 'local'}}],
    }]}}
    path = tmp_path / 'workspace.json'
    raw = json.dumps(workspace).encode()
    path.write_bytes(raw)
    artifact = SimpleNamespace(render=SimpleNamespace(
        semantic_workspace=path, semantic_workspace_sha256=hashlib.sha256(raw).hexdigest()))
    metadata = comparison_metadata(artifact)['element.service']
    assert metadata['type'] == 'Container'
    assert metadata['parent'] == 'element.project'
    assert metadata['description'] == 'Runs jobs'
    assert metadata['technology'] == 'Python'
    assert metadata['properties']['decision'] == 'local'


def test_preview_inventory_and_pinned_selection(tmp_path, monkeypatch):
    import json
    import pytest
    from cascade.war_room.plan_comparison import draft_diagrams
    from cascade.workspace import ArchitectureSnapshotStore, C4RenderScheduler
    from cascade.workspace.c4_scheduler import C4ScheduledRenderOperation
    from tests.workspace.test_architecture_snapshots import _CountingRealRenderer
    from tests.workspace.test_c4_comparison import view
    from cascade.workspace import ProjectContext, resolve_design_ownership
    from cascade.workspace.c4_comparison import comparison_source, comparison_targets

    root = make_repo(tmp_path)
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    diagram = view()
    diagram["combined_targets"] = comparison_targets(diagram)
    project.editable_architecture_root.mkdir(parents=True, exist_ok=True)
    comparison_source([diagram], project.editable_architecture_root, owner="epic_001",
                      evidence="example", repository_key=project.target_repository_key)
    add_doc(root, id='epic_001', title='Recovery', tier='epic')
    base = commit(root, 'baseline')
    checkout = root / '.cascade/worktrees/epic_epic_001'
    checkout.parent.mkdir(parents=True, exist_ok=True)
    git(root, 'worktree', 'add', '-b', 'epic/epic_001', str(checkout))
    save_registry(root, [IntegrationWorktree('epic', 'epic_001', 'epic/epic_001', checkout, base)])
    (checkout / 'proposal.txt').write_text('code only')
    proposal = commit(checkout, 'proposal')
    renderer = _CountingRealRenderer(tmp_path / 'cache')
    from tests.workspace.test_c4_scheduler import _closure

    def request(**kwargs):
        return draft_diagrams(root, 'epic_001', scheduler=scheduler, **kwargs)

    with C4RenderScheduler(root, renderer=renderer, max_active=1, max_pending=0,
                           start_worker=False) as scheduler:
        blocker = scheduler.admit(_closure(tmp_path, "blocker"), owner="feature", snapshot_id="busy")
        first = request(resource="inventory")
        pair = first["snapshot_ids"]
        assert first["state"] == "render_unavailable", first["summary"]
        blocked = request(resource="inventory", snapshot_ids=pair, retry=True)
        assert blocked["state"] == "render_unavailable", blocked["summary"]
        assert blocker.cancel()
    (checkout / "later.txt").write_text("advance HEAD")
    commit(checkout, "later revision")
    with C4RenderScheduler(root, renderer=renderer, max_active=1, max_pending=0) as scheduler:
        resumed = request(resource="inventory", snapshot_ids=pair, retry=True)
        assert resumed["snapshot_ids"] == pair
        assert resumed["newer_revision_available"]
        assert resumed["project_revisions"]["proposal_source"] == proposal
        with ArchitectureSnapshotStore(project, root, scheduler=scheduler) as store:
            operation = store.get(pair['current']).render_operation_id
            assert operation, first["summary"]
            assert C4ScheduledRenderOperation(scheduler, operation).wait(timeout=185).status == 'ready'
        inventory = request(resource='inventory', snapshot_ids=pair)
        assert inventory['state'] == 'ready', inventory['summary']
        assert inventory['changed_views'] == []
        assert len(json.dumps(inventory).encode()) < 8192
        with pytest.raises(ValueError, match='snapshot pair'):
            request(resource='inventory', snapshot_ids={})
        with pytest.raises(ValueError, match='different project or proposal'):
            request(resource='inventory', snapshot_ids={'current': pair['proposed'], 'proposed': pair['current']})
        assert renderer.submissions == 1
        assert all('current' not in v and 'proposed' not in v and 'combined' not in v
                   for v in inventory['views'])
        code, = inventory['views']
        with pytest.raises(ValueError, match='view or level'):
            request(resource='view', snapshot_ids=pair, view_key=code['key'], level='invalid')
        assert renderer.submissions == 1
        selection = dict(resource='view', snapshot_ids=pair, view_key=code['key'], level=code['level'])
        detail = request(**selection)
        assert len(detail['views']) == 1
        assert detail['views'][0]['key'] == code['key']
        assert detail['views'][0]['current']['revision'] == base
        assert detail['views'][0]['proposed']['revision'] != base
        operation = detail['comparison_render_operation_id']
        assert C4ScheduledRenderOperation(scheduler, operation).wait(timeout=185).status == 'ready'
    with C4RenderScheduler(root, renderer=renderer, start_worker=False) as scheduler:
        ready = draft_diagrams(root, 'epic_001', scheduler=scheduler, **selection)
        assert ready['views'][0]['combined']['svg'].startswith('<')
        assert ready['comparison_render_operation_id'] == operation
        assert renderer.submissions == 2

    model = checkout / project.editable_architecture_root.relative_to(root)
    (model / "views.dsl").write_text("\n")
    contract_path = model / "workspace.contract.json"
    contract = json.loads(contract_path.read_text())
    contract["views"] = []
    contract_path.write_text(json.dumps(contract))
    commit(checkout, "remove final view")
    with C4RenderScheduler(root, renderer=renderer) as scheduler:
        from tests.workspace.test_c4_scheduler import _RecordingRenderer

        with monkeypatch.context() as transient:
            failure = _RecordingRenderer(tmp_path / "failure", fail=True)
            transient.setattr(renderer, "submit", failure.submit)
            removed_pair = request(resource="inventory")["snapshot_ids"]
            with ArchitectureSnapshotStore(project, root, scheduler=scheduler) as store:
                failed_op = store.get(removed_pair["proposed"]).render_operation_id
                assert C4ScheduledRenderOperation(scheduler, failed_op).wait(timeout=10).status == "failed"
            assert request(resource="inventory", snapshot_ids=removed_pair)["state"] == "render_failed"
        assert request(resource="inventory", snapshot_ids=removed_pair, retry=True)["snapshot_ids"] == removed_pair
        with ArchitectureSnapshotStore(project, root, scheduler=scheduler) as store:
            empty_op = store.get(removed_pair["proposed"]).render_operation_id
            assert empty_op == failed_op
            assert C4ScheduledRenderOperation(scheduler, empty_op).wait(timeout=185).status == "empty"
        removed = request(resource="inventory", snapshot_ids=removed_pair)
        expected = dict(code, state="removed", proposed_state="absent")
        del expected["proposed_members"]
        assert removed["views"] == [expected]
        detail = request(**{**selection, "snapshot_ids": removed_pair})
        assert detail["views"][0]["current"]["targets"]
        assert detail["views"][0]["proposed"] is None
        layout = detail["comparison_render_operation_id"]
        assert C4ScheduledRenderOperation(scheduler, layout).wait(timeout=185).status == "ready"
        assert request(**{**selection, "snapshot_ids": removed_pair})["views"][0]["combined"]["svg"]
    git(root, "merge", "--ff-only", "epic/epic_001")
    with C4RenderScheduler(root, renderer=renderer) as scheduler:
        empty = request(resource="inventory")
        assert empty["state"] == "empty", empty
        assert empty["views"] == []


def test_inventory_keeps_nearest_tied_parents_across_revisions():
    from cascade.war_room.architecture_routes import _inventory_views
    from cascade.war_room.plan_comparison import _inventory_parents

    workspace = {"views": {"customViews": [
        {"key": "code", "properties": {"cascade.codeComponent": "worker"}}
    ]}}
    levels = {"context": "systemContextViews", "one": "componentViews",
              "two": "componentViews", "code": "codeViews"}
    rows = {key: {"targets": [{"semantic_id": "worker"}]} for key in levels}
    views = _inventory_views(workspace, rows, levels)
    current = {(view["key"], view["level"]): view for view in views}
    member = ("code", "codeViews")
    assert _inventory_parents({"current": current, "proposed": {}}, *member) == [
        {"key": "one", "level": "componentViews"}, {"key": "two", "level": "componentViews"}]
    proposed = {member: {"parents": [("two", "componentViews"), ("three", "componentViews")]}}
    parents = _inventory_parents({"current": current, "proposed": proposed}, *member)
    assert [parent["key"] for parent in parents] == ["one", "three", "two"]


def test_pinned_inventory_and_selected_work(tmp_path):
    from cascade.war_room import plan_comparison as api
    from unittest.mock import patch
    import pytest

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Review", tier="epic")

    def design(folder, text):
        path = root / folder / "DESIGN.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
        return path

    original = design("original", "move")
    for name in ("one", "two", "stable"):
        design(name, "duplicate")
    changed = design("source", "same\nold\nsame\n")
    mode = design("mode", "same")
    design("gone", "retired")
    replaced = design("link", "source/DESIGN.md")
    edited = design("prior", "draft")
    base = commit(root, "base")
    save_registry(root, [IntegrationWorktree(
        "epic", "epic_001", git(root, "branch", "--show-current"), root, base
    )])
    odd = "a b\t文\n"
    original.rename(design(odd, ""))
    for name in ("one", "two", "gone"):
        (root / name / "DESIGN.md").unlink()
    design("duplicate", "duplicate")
    replaced.unlink()
    replaced.symlink_to("source/DESIGN.md")
    edited.unlink()
    design("later", "draft edited")
    mode.chmod(0o755)
    design("blank", "")
    design("huge", "x" * (api.MAX_TEXT_BYTES + 1))
    design("repeated", "x\n" * 100001)
    design("escaped", "文" * 400000)
    design("binary", "a\0b")
    (root / "DESIGN.md").symlink_to("source/DESIGN.md")
    intermediate = commit(root, "moves")
    changed.write_text("same\nnew\nsame\n")
    revision = commit(root, "change")
    sha = read_doc("epic_001", root=root).sha
    args = root, "epic_001", sha
    with patch.object(api, "_bounded_git", wraps=api._bounded_git) as calls:
        inventory = api.design_inventory(*args)
        assert [call.args[1] for call in calls.call_args_list] == [
            "rev-parse", "rev-parse", "rev-parse", "ls-tree", "ls-tree"
        ]
        rows = {row["path"]: row for row in inventory["entries"]}
        link = rows["link/DESIGN.md"]
        assert link["current"]["object_id"] == link["proposed"]["object_id"]
        assert (link["current"]["mode"], link["proposed"]["mode"]) == ("100644", "120000")
        assert link["status"] == "changed" and not link["selectable"]
        assert rows["prior/DESIGN.md"]["status"] == "removed"
        assert rows["later/DESIGN.md"]["status"] == "added"
        assert rows[odd + "/DESIGN.md"]["current"]["path"] == "original/DESIGN.md"
        assert {name: rows[name + "/DESIGN.md"]["status"] for name in
                (odd, "one", "two", "duplicate", "stable", "mode", "blank", "gone")} == {
            odd: "moved", "one": "removed", "two": "removed", "duplicate": "added",
            "stable": "unchanged", "mode": "changed", "blank": "added", "gone": "removed",
        }
        pair = inventory["comparison_id"]

        def select(path):
            return api.design_comparison(*args, pair, rows[path]["entry_id"])

        assert api.design_comparison(*args, pair, "0" * 64)["state"] == "unavailable"
        assert select("DESIGN.md")["state"] == "unsupported"
        result = select("source/DESIGN.md")
        assert result["added_lines"] == result["removed_lines"] == [2]
        assert select("source/DESIGN.md") == result
        assert [call.args[1] for call in calls.call_args_list if call.args[1] not in ("ls-tree", "rev-parse")] == [
            "cat-file", "cat-file", "diff"
        ]
        assert select("blank/DESIGN.md")["proposed_side"]["present"]
        assert not select("gone/DESIGN.md")["proposed_side"]["present"]
        assert select("binary/DESIGN.md")["state"] == "unsupported"
        for name in ("huge", "repeated", "escaped"):
            assert select(name + "/DESIGN.md")["state"] == "oversized"
    forged = intermediate + "." + api._identity(
        args[1], sha, "epic_001", git(root, "branch", "--show-current"),
        inventory["repository_id"], inventory["mapping_id"], base, intermediate, base, intermediate)
    with pytest.raises(ValueError, match="identity"):
        api.design_inventory(*args, forged)
    changed.write_text("later")
    commit(root, "advance")
    api._selected_text.cache_clear()
    pinned = select("source/DESIGN.md")
    assert pinned["newer_revision_available"] and pinned["proposed_revision"] == revision
    assert pinned["proposed"] == result["proposed"]
    assert api.design_inventory(*args)["comparison_id"] != pair
    (root / ".git/cascade-design.key").unlink()
    with pytest.raises(ValueError, match="identity"):
        select("source/DESIGN.md")
    save_registry(root, [])
    with pytest.raises(ValueError, match="registered"):
        select("source/DESIGN.md")


def test_tracking_design_inventory_is_confined_to_target_key(tmp_path, monkeypatch, request):
    from cascade.war_room import plan_comparison as api
    from cascade.workspace import ProjectContext
    import pytest

    root = make_repo(tmp_path / "tracking")
    target = make_repo(root / ".cascade/target")
    (root / ".git/info/exclude").write_text("/.cascade/target/\n")
    project = ProjectContext.split(target, root, architecture_destination="tracking")
    add_doc(root, id="epic_001", title="Review", tier="epic")
    key = project.target_repository_key
    project.design_ownership_path.parent.mkdir(exist_ok=True)
    project.design_ownership_path.write_text(
        '{"version":1,"target_repository_key":"' + key + '","designs":{}}'
    )
    commit(target, "mapping")
    base = commit(root, "baseline")
    save_registry(root, [IntegrationWorktree(
        "epic", "epic_001", git(root, "branch", "--show-current"), root, base
    )])
    for directory in (root, root / "design/target-other", root / "design" / key):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "DESIGN.md").write_text(directory.name)
    commit(root, "tracking designs")
    args = root, "epic_001", read_doc("epic_001", root=root).sha
    from cascade.board.context import set_project_context, get_project_context
    request.addfinalizer(lambda: set_project_context(previous))
    previous = get_project_context()
    set_project_context(project)
    inventory = api.design_inventory(*args)
    entry, = inventory["entries"]
    assert entry["path"] == f"design/{key}/DESIGN.md"
    selection = (*args, inventory["comparison_id"], entry["entry_id"])
    assert api.design_comparison(*selection)["proposed"] == key
    # The registered product branch can also map to a distinct pair of tracking commits.
    import json
    from dataclasses import replace
    from pathlib import Path
    from cascade.workspace.architecture_review import PromotionHeads, PromotionJournal, PromotionSide
    from cascade.workspace.errors import WorkspaceError

    product_base = git(target, "rev-parse", "HEAD")
    (target / "code").write_text("change")
    product_tip = commit(target, "implementation")
    tracking_tip = git(root, "rev-parse", "HEAD")
    journal = PromotionJournal(
        "operation", "main", None, "unit", "a" * 64, project.target.repository_key,
        project.tracking.repository_key, "tracking", Path("."),
        PromotionHeads(product_base, base, product_tip, tracking_tip),
        PromotionSide(), PromotionSide(), "reserved",
    )
    evidence = target / "architecture/review-units.json"
    payload = json.dumps(dict(version=1, review_units={}, lineages={},
                              promotions={"operation": journal.to_dict()}))
    evidence.write_text(payload)
    commit(target, "record endpoints")
    branch = git(target, "branch", "--show-current")
    assert api._documentation_pair(project, target, product_base, product_tip) == (root, base, tracking_tip)
    runtime = target / ".cascade/architecture-review-units.json"
    runtime.parent.mkdir(exist_ok=True)
    runtime.write_text(payload)
    git(target, "checkout", "-b", "proposal", product_tip)
    owner = IntegrationWorktree(
        "epic", "epic_001", "proposal", target, product_base
    )
    save_registry(root, [owner])
    _verify_split_http(project, args, product_base, product_tip, base, tracking_tip)
    split = api.design_inventory(*args)
    assert split["proposed_revision"] == product_tip
    assert split["proposed_documentation_revision"] == tracking_tip
    retained = (*args, split["comparison_id"], entry["entry_id"])
    assert api.design_comparison(*retained)["proposed"] == key
    monkeypatch.setattr(api, "MAX_EVIDENCE_BYTES", len(payload))
    runtime.write_text(payload + " ")
    with pytest.raises(OverflowError, match="evidence"):
        api.design_comparison(*retained)
    git(target, "config", "core.filemode", "true")
    runtime.unlink()
    evidence.write_text(payload)
    commit(target, "retain legacy proof on proposal")
    assert api.design_comparison(*retained)["proposed"] == key
    evidence.chmod(0o755)
    with pytest.raises(ValueError, match="Dirty legacy evidence"):
        api.design_comparison(*retained)
    evidence.chmod(0o644)
    assert api.design_comparison(*retained)["proposed"] == key
    git(target, "checkout", branch)
    evidence.write_text(payload + " ")
    commit(target, "oversized legacy evidence")
    monkeypatch.setattr(api, "load_registry_readonly", lambda _: [replace(owner, branch=branch)])
    with pytest.raises(OverflowError, match="Git output"):
        api.design_inventory(*args)
    git(target, "checkout", "proposal")
    monkeypatch.setattr(api, "load_registry_readonly", lambda _: [owner])
    runtime.write_text(payload)
    valid = project.design_ownership_path.read_text()
    project.design_ownership_path.write_text(valid, encoding="utf-8-sig")
    commit(target, "mapping with byte order mark")
    with pytest.raises(json.JSONDecodeError):
        api.design_inventory(*args)
    with pytest.raises(json.JSONDecodeError):
        api.design_comparison(*retained)
    invalid = json.loads(valid)
    invalid["designs"] = {".": {}}
    project.design_ownership_path.write_text(json.dumps(invalid))
    commit(target, "invalid row")
    with pytest.raises(WorkspaceError, match="ownership mapping"):
        api.design_inventory(*args)
    with pytest.raises(WorkspaceError, match="ownership mapping"):
        api.design_comparison(*retained)
    project.design_ownership_path.write_text(valid)
    commit(target, "restore mapping")
    assert api.design_inventory(*args, split["comparison_id"])["state"] == "ready"
    assert api.design_comparison(*retained)["proposed"] == key
    project.design_ownership_path.write_text(project.design_ownership_path.read_text() + "\n")
    with pytest.raises(ValueError):
        api.design_comparison(*args, split["comparison_id"], entry["entry_id"])
    small = project.design_ownership_path.read_bytes()
    project.design_ownership_path.write_bytes(small + b" " * api.MAX_TEXT_BYTES)
    commit(target, "oversized committed mapping")
    project.design_ownership_path.write_bytes(small)
    with pytest.raises(OverflowError, match="Git output"):
        api.design_inventory(*args)


def test_design_owner_follows_committed_child(tmp_path):
    from cascade.war_room.plan_comparison import design_inventory

    root = make_repo(tmp_path)
    for epic in ("epic_001", "epic_002"):
        add_doc(root, id=epic, title="Review", tier="epic")
    child = add_doc(root, id="feat_001_001", title="Child", tier="feature", parent="epic_001")
    base = commit(root, "owners")
    save_registry(root, [
        IntegrationWorktree("epic", epic, git(root, "branch", "--show-current"), root, base)
        for epic in ("epic_001", "epic_002")
    ])
    sha = read_doc(child.meta.id, root=root).sha
    path = child.meta.path
    path.write_text(path.read_text().replace("epic_001", "epic_002"))
    assert read_doc(child.meta.id, root=root).meta.parent == "epic_002"
    assert design_inventory(root, child.meta.id, sha)["owner_work_id"] == "epic_001"


def test_git_interhunk_configuration_preserves_context(monkeypatch):
    from cascade.war_room.plan_comparison import _line_changes

    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "diff.interHunkContext")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "2")
    assert _line_changes("a\nb\nc\n", "x\nb\ny\n") == ([1, 3], [1, 3])


def _verify_split_http(project, args, product_base, product_tip, base, tracking_tip):
    import threading
    from cascade.war_room.server import serve
    from tests.war_room.test_http_read import _get

    root, work, sha = args
    with serve(root=root, port=0) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            plan = f"http://127.0.0.1:{server.server_port}/api/plan/{work}/"
            query = "?document_sha=" + sha
            inventory = _get(plan + "design-inventory" + query)[1]
            assert inventory["state"] == "ready", inventory
            assert inventory["current_revision"] == product_base != base
            assert inventory["proposed_revision"] == product_tip != tracking_tip
            assert inventory["current_documentation_revision"] == base
            assert inventory["proposed_documentation_revision"] == tracking_tip
            entry, = inventory["entries"]
            assert entry["path"] == f"design/{project.target_repository_key}/DESIGN.md"
            url = plan + "design-comparison" + query + "&comparison_id=" + inventory["comparison_id"]
            selected = _get(url + "&entry_id=" + entry["entry_id"])[1]
            assert selected["proposed"] == project.target_repository_key
            from cascade.war_room.plan_comparison import _identity

            sibling = "design/target-other/DESIGN.md"
            oid = git(root, "rev-parse", tracking_tip + ":" + sibling)
            sibling_id = _identity(
                dict(present=False, path=None, mode=None, object_id=None),
                dict(present=True, path=sibling, mode="100644", object_id=oid),
            )
            denied = _get(url + "&entry_id=" + sibling_id)[1]
            assert denied["state"] == "unavailable" and "proposed" not in denied
        finally:
            server.shutdown()
            thread.join()
