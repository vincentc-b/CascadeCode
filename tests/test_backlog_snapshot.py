from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import pytest

from cascade.automation import reset_automation_memory, sync_briefs
from cascade.brief_edit_pr import BriefEditError, submit_brief_edit
from cascade.board.errors import GitError
from cascade.board.parse import render_doc
from cascade.board.store import read_doc, write_doc
from cascade.watchdog.dispatch import activate_epic
from cascade.workspace.doc_root import read_doc_resolved
from cascade.workspace.backlog_snapshot import (
    read_provenance,
    refresh_remote_backlog_snapshot,
    resolve_epic_brief_base_sha,
    resolve_validated_epic_activation_sha,
    snapshot_root,
)
from cascade.workspace.integration_worktree import (
    get_integration_worktree,
    integration_branch,
    merged_board,
)
from tests.support import add_doc, commit_board, make_repo


@pytest.fixture(autouse=True)
def _snapshot_tests_skip_provider_gate(monkeypatch) -> None:
    # These tests exercise remote brief provenance. Their older brief fixtures
    # intentionally have no complete role selection for capability preflight.
    monkeypatch.setattr(
        "cascade.watchdog.dispatch._provider_preflight_refusal",
        lambda *_args, **_kwargs: None,
    )


def _init_bare_remote(tmp_path: Path) -> Path:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
    return remote


def _connect_and_push(root: Path, remote: Path, *, branch: str = "main") -> None:
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("trunk\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "push", "-u", "origin", branch], cwd=root, check=True, capture_output=True)


def _seed_remote(tmp_path: Path) -> tuple[Path, Path]:
    remote = _init_bare_remote(tmp_path)
    upstream = make_repo(tmp_path / "upstream")
    _connect_and_push(upstream, remote)
    return upstream, remote


def _push_remote_brief(upstream: Path, epic_id: str, title: str) -> None:
    add_doc(upstream, id=epic_id, title=title, tier="epic", status="backlog")
    commit_board(upstream, f"brief {epic_id}")
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)


def _enable_automation(root: Path, remote: str = "origin") -> None:
    config = root / "cascade.toml"
    existing = config.read_text() if config.exists() else ""
    config.write_text(
        existing + f'[automation]\nenabled = true\npoll_seconds = 1\nremote = "{remote}"\n',
        encoding="utf-8",
    )


def test_refresh_publishes_snapshot_and_merged_board(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_010", "Remote epic")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "local.txt").write_text("cascade-only\n", encoding="utf-8")
    subprocess.run(["git", "add", "local.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)

    result = refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert result.unchanged is False
    provenance = read_provenance(root)
    assert provenance is not None
    assert len(provenance.sha) == 40
    assert (snapshot_root(root) / "docs/epics/1_backlog").is_dir()
    board = merged_board(root)
    assert "epic_010" in board.by_id
    assert resolve_epic_brief_base_sha("epic_010", trunk=root) == provenance.sha


def test_provenance_survives_restart(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_011", "Persist me")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    first = read_provenance(root)
    assert first is not None
    second = read_provenance(root)
    assert second == first


def test_missing_remote_ref_preserves_last_snapshot(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_012", "Keep me")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    good = read_provenance(root)
    with pytest.raises(GitError, match="has no branch 'missing'"):
        refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="missing")
    assert read_provenance(root) == good
    assert "epic_012" in merged_board(root).by_id


def test_fetch_failure_retains_snapshot(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_013", "Stable")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    before = read_provenance(root)

    def boom(args, root_path, check=True):
        if args[:2] == ["fetch", "origin"]:
            return subprocess.CompletedProcess(args, 1, "", "network down")
        raise AssertionError(args)

    monkeypatch.setattr("cascade.workspace.backlog_snapshot.git_run", boom)
    with pytest.raises(GitError, match="network down"):
        refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert read_provenance(root) == before


def test_malformed_remote_brief_keeps_prior_snapshot(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_014", "Valid")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    good = read_provenance(root)

    bad_path = upstream / "docs/epics/1_backlog/epic_015_bad.md"
    bad_path.write_text("not valid frontmatter\n", encoding="utf-8")
    subprocess.run(["git", "add", str(bad_path.relative_to(upstream))], cwd=upstream, check=True)
    subprocess.run(["git", "commit", "-m", "bad"], cwd=upstream, check=True, capture_output=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    with pytest.raises(GitError, match="malformed remote brief"):
        refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert read_provenance(root) == good


def test_duplicate_remote_ids_fail_closed(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    first = add_doc(upstream, id="epic_020", title="One", tier="epic", status="backlog")
    second_path = upstream / "docs/epics/1_backlog/epic_020_two.md"
    second_path.write_text(first.meta.path.read_text(encoding="utf-8"), encoding="utf-8")
    commit_board(upstream, "dup")
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    with pytest.raises(GitError, match="duplicate epic id epic_020"):
        refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert read_provenance(root) is None


def test_atomic_replace_swaps_snapshot_contents(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_021", "First")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    first_sha = read_provenance(root).sha  # type: ignore[union-attr]
    first_files = list((snapshot_root(root) / "docs/epics/1_backlog").glob("*.md"))

    _push_remote_brief(upstream, "epic_022", "Second")
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    second_sha = read_provenance(root).sha  # type: ignore[union-attr]
    second_files = list((snapshot_root(root) / "docs/epics/1_backlog").glob("*.md"))

    assert first_sha != second_sha
    assert {path.name for path in first_files} == {"epic_021_first.md"}
    assert {path.name for path in second_files} == {
        "epic_021_first.md",
        "epic_022_second.md",
    }


def test_failed_snapshot_swap_restores_previous_content(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_021", "First")
    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    before = read_provenance(root)
    assert before is not None

    _push_remote_brief(upstream, "epic_022", "Second")
    from cascade.workspace import backlog_snapshot

    real_replace = backlog_snapshot.os.replace

    def fail_staging_swap(source, target):
        if Path(source).name == ".backlog_snapshot.staging":
            raise OSError("replacement failed")
        return real_replace(source, target)

    monkeypatch.setattr(backlog_snapshot.os, "replace", fail_staging_swap)
    with pytest.raises(OSError, match="replacement failed"):
        refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert read_provenance(root) == before
    assert {path.name for path in (snapshot_root(root) / "docs/epics/1_backlog").glob("*.md")} == {
        "epic_021_first.md"
    }


def test_edit_rejects_newer_fetched_brief_even_with_stale_local_copy(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_024", "Original")
    source = "docs/epics/1_backlog/epic_024_original.md"
    original_revision = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", source],
        cwd=upstream, check=True, capture_output=True, text=True,
    ).stdout.strip()
    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    _enable_automation(root)
    (root / "local.txt").write_text("independent operator checkout\n", encoding="utf-8")
    subprocess.run(["git", "add", "local.txt"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local trunk"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    path = upstream / source
    path.write_text(path.read_text(encoding="utf-8").replace("Why this exists.", "Approved revision."), encoding="utf-8")
    subprocess.run(["git", "add", source], cwd=upstream, check=True)
    subprocess.run(["git", "commit", "-m", "approve newer brief"], cwd=upstream, check=True, capture_output=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    with pytest.raises(BriefEditError) as raised:
        submit_brief_edit(root, {
            "epic_id": "epic_024",
            "source_path": source,
            "source_revision": original_revision,
        })
    assert raised.value.code == "stale"
    assert raised.value.reload is True
    assert not subprocess.run(
        ["git", "branch", "--list", "cascade/brief-edit/*"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()


def test_local_epic_omits_conflicting_remote_brief(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_030", "Remote")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    add_doc(root, id="epic_030", title="Local active", tier="epic", status="active")
    result = refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    assert "epic_030" in result.omitted_ids
    assert "epic_030" in merged_board(root).by_id
    assert not list((snapshot_root(root) / "docs/epics/1_backlog").glob("epic_030*.md"))


def test_refresh_replaces_restored_backlog_copy_with_reviewed_provider_pins(
    tmp_path: Path,
) -> None:
    """A restored Epic stays on the normal approved-brief refresh path.

    The local copy represents preserved lifecycle history (including child
    work); it must not hide the provider/model changes approved on trunk.
    """

    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_028", "Credential recovery")
    source = read_doc("epic_028", root=upstream)
    source.meta.provider = "cursor"
    source.meta.models = {"swe": "cursor-old"}
    write_doc(source, root=upstream)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    # Model the durable return's preserved backlog brief.  Its child history
    # remains local evidence and must not become an alternate editor source.
    restored = read_doc("epic_028", root=root)
    restored.meta.children = ["feat_028_001"]
    restored.meta.provider = "cursor"
    restored.meta.models = {"swe": "cursor-old"}
    restored.meta.path = root / "docs/epics/1_backlog" / restored.meta.path.name
    restored.meta.path.write_text(render_doc(restored))
    commit_board(root, "restore previous backlog snapshot")

    reviewed = read_doc("epic_028", root=upstream)
    reviewed.meta.provider = "codex"
    reviewed.meta.models = {"swe": "gpt-new"}
    write_doc(reviewed, root=upstream)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    visible = merged_board(root).by_id["epic_028"]
    assert visible.path.is_relative_to(snapshot_root(root))
    assert visible.provider == "codex"
    assert visible.models == {"swe": "gpt-new"}


def test_cursor_failure_to_reviewed_codex_reactivation_journey(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed Cursor run can only resume from the reviewed Codex brief."""

    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_028", "Credential recovery")
    cursor_brief = read_doc("epic_028", root=upstream)
    cursor_brief.meta.provider = "cursor"
    cursor_brief.meta.models = {
        "epic_manager": "cursor-manager",
        "epic_architect": "cursor-architect",
    }
    write_doc(cursor_brief, root=upstream)
    source_path = cursor_brief.meta.path.relative_to(upstream).as_posix()
    cursor_revision = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", source_path],
        cwd=upstream,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "cascade.toml").write_text(
        '[automation]\nenabled = true\npoll_seconds = 1\nremote = "origin"\n\n'
        '[providers]\ndefault = "codex"\n[providers.codex]\nepic = "codex-fallback"\n',
        encoding="utf-8",
    )
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    from cascade.agent import CursorAgentError
    from cascade.agent.planning_turn import run_epic_planning_turn

    # Run the failed provider turn against the original writable checkout.
    # The recovery checkout still has only a read-only remote snapshot.
    attempted = []

    async def reject_cursor_credentials(turn):
        attempted.append(turn)
        raise CursorAgentError("Cursor credential rejected", retryable=False)

    monkeypatch.setattr("cascade.agent.planning_turn.run_role", reject_cursor_credentials)
    with pytest.raises(CursorAgentError, match="credential rejected"):
        asyncio.run(
            run_epic_planning_turn(
                "epic_manager",
                "cursor-manager",
                "plan the recovery",
                provider="cursor",
                epic_id="epic_028",
                root=upstream,
            )
        )
    assert attempted[0].provider == "cursor"
    assert attempted[0].model_id == "cursor-manager"

    # The restored local copy is lifecycle evidence, not an alternate source
    # for a subsequently merged brief edit.
    restored = read_doc("epic_028", root=root)
    restored.meta.provider = "cursor"
    restored.meta.models = {"epic_manager": "cursor-manager"}
    restored.meta.path = root / "docs/epics/1_backlog" / restored.meta.path.name
    restored.meta.path.write_text(render_doc(restored))
    commit_board(root, "restore previous backlog snapshot")

    reviewed = read_doc("epic_028", root=upstream)
    reviewed.meta.provider = "codex"
    reviewed.meta.models = {
        "epic_manager": "codex-manager",
        "epic_architect": "codex-architect",
    }
    write_doc(reviewed, root=upstream)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    # The normal MR editor refuses an already-reviewed (stale) draft.
    with pytest.raises(BriefEditError) as stale:
        submit_brief_edit(root, {
            "epic_id": "epic_028",
            "source_path": source_path,
            "source_revision": cursor_revision,
        })
    assert stale.value.code == "stale"
    assert stale.value.reload is True

    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    visible = merged_board(root).by_id["epic_028"]
    assert visible.provider == "codex"
    assert visible.models == reviewed.meta.models

    from cascade.epic.boot import install_epic_boot_hook
    from cascade.epic.checkpoint import checkpoint_path
    from cascade.epic.graph import ensure_epic_graph, seed_epic_role_models
    from cascade.watchdog.model_resolve import ResolvedBackend, ResolvedModel

    archived = ResolvedBackend(
        provider="cursor",
        provider_source="document",
        model=ResolvedModel("epic_manager", "cursor-manager", "document-role"),
    )
    seed_epic_role_models("epic_028", manager=archived, architect=archived, root=root)
    assert checkpoint_path("epic_028", root=root).is_file()

    # This journey checks reviewed provenance, not provider catalog contents.
    # Its synthetic Codex model IDs are intentionally absent from discovery.
    monkeypatch.setattr(
        "cascade.watchdog.dispatch._provider_preflight_refusal",
        lambda *_args, **_kwargs: None,
    )
    install_epic_boot_hook(root)
    activated = activate_epic("epic_028", "human", root=root)

    assert activated.ok
    assert activated.event is not None
    run_id = activated.event.payload["run_id"]
    assert isinstance(run_id, str) and run_id
    assert (
        root / ".cascade" / "checkpoints" / "archive" / "epic_028" / f"{run_id}.sqlite"
    ).is_file()
    from cascade.epic import boot as epic_boot
    assert epic_boot.last_epic_boot_model_failure() is None
    state = ensure_epic_graph("epic_028", root=root).get_state(
        {"configurable": {"thread_id": "epic_028"}}
    ).values
    assert state["provider_ids"] == {
        "epic_manager": "codex",
        "epic_architect": "codex",
    }
    assert state["model_ids"] == {
        "epic_manager": "codex-manager",
        "epic_architect": "codex-architect",
    }
    assert state["model_sources"] == {
        "epic_manager": "document-role",
        "epic_architect": "document-role",
    }

    # A restored graph with live child work cannot silently start a new run.
    child_root = make_repo(tmp_path / "child-work")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=child_root, check=True)
    refresh_remote_backlog_snapshot(child_root, remote="origin", trunk_branch="main")
    add_doc(
        child_root,
        id="feat_028_001",
        title="Existing child work",
        tier="feature",
        parent="epic_028",
        status="active",
    )
    refusal = activate_epic("epic_028", "human", root=child_root)
    assert refusal.ok is False
    assert refusal.reason == "existing_child_work"


def test_sync_briefs_reports_new_remote_epic_without_ff(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_040", "Imported")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    _enable_automation(root)
    reset_automation_memory()
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()

    payload = sync_briefs(root, force=True)

    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert head_before == head_after
    assert payload["new_briefs"] == ["epic_040"]
    repeat = sync_briefs(root, force=True)
    assert repeat["new_briefs"] == []


def test_activate_snapshot_only_epic_without_trunk_ff(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_050", "Activate me")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    provenance = read_provenance(root)
    assert provenance is not None

    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)

    branch_before = subprocess.run(
        ["git", "branch", "--show-current"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    remote_main = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    result = activate_epic("epic_050", "human", root=root)
    branch_after = subprocess.run(
        ["git", "branch", "--show-current"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()

    assert result.ok
    assert branch_before == branch_after == "main"
    assert head_after != remote_main
    from cascade.workspace.integration_worktree import get_integration_worktree

    epic_wt = get_integration_worktree(root, "epic", "epic_050")
    assert epic_wt is not None
    assert epic_wt.base_sha == provenance.sha


@pytest.mark.parametrize("interrupted", [False, True])
def test_activation_preserves_history_and_retries_after_duplicate_is_fixed(
    tmp_path: Path, monkeypatch, interrupted: bool,
) -> None:
    """An approved remote brief may share a tree with stale historical child copies."""
    from cascade.board.gitutil import head_sha
    from cascade.watchdog.events import read_events
    from cascade.workspace.integration_worktree import create_integration_worktree

    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_050", "Activate me")
    root = make_repo(tmp_path / "local")
    (root / "README.md").write_text("local\n")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    if interrupted:
        previous = read_provenance(root)
        assert previous is not None
        staged = create_integration_worktree(
            "epic", "epic_050", branch="epic/epic_050", base_ref=previous.sha, trunk=root,
        )
        assert head_sha(staged.path) == previous.sha

    # Deliberately reproduce the bad historical source tree. The snapshot
    # contains only reviewed Epic briefs, not the unrelated child copies.
    other = add_doc(upstream, id="epic_099", title="Old Epic", tier="epic", status="completed")
    feat = add_doc(upstream, id="feat_099", title="Old Feature", tier="feature", parent=other.meta.id)
    duplicate = upstream / "docs/features/3_completed" / feat.meta.path.name
    duplicate.write_text(feat.meta.path.read_text().replace("status: backlog", "status: completed"))
    subprocess.run(["git", "add", "docs"], cwd=upstream, check=True)
    subprocess.run(["git", "commit", "-m", "historical duplicate"], cwd=upstream, check=True, capture_output=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    latest = read_provenance(root)
    assert latest is not None
    before = head_sha(root)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)
    result = activate_epic("epic_050", "human", root=root)
    assert not result.ok and result.reason == "epic_checkout_history_refused"
    assert "feat_099" in result.detail
    assert head_sha(root) == before
    assert not read_events("epic_050", 0, root=root)[0]
    if interrupted:
        assert head_sha(staged.path) == previous.sha
    # Repair the corrupt input at its source. No manual cleanup of the
    # failed activation should be required before the next attempt.
    duplicate.unlink()
    subprocess.run(["git", "commit", "-am", "Remove duplicate"], cwd=upstream, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    latest = read_provenance(root)
    result = activate_epic("epic_050", "human", root=root)
    assert result.ok
    entry = get_integration_worktree(root, "epic", "epic_050")
    assert entry is not None and entry.base_sha == latest.sha
    if interrupted:
        assert entry.path == staged.path
    assert head_sha(root) == before
    assert not list((entry.path / "docs/features").rglob("*.md"))
    assert merged_board(root).by_id["epic_050"].status == "active"
    events, _ = read_events("epic_050", 0, root=root)
    assert sum(event.type == "EpicActivated" for event in events) == 1
    assert not activate_epic("epic_050", "human", root=root).ok


def test_activate_snapshot_brief_adds_missing_plan_sections(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    doc = add_doc(upstream, id="epic_051", title="Short brief", tier="epic", status="backlog")
    brief = doc.meta.path
    text = brief.read_text(encoding="utf-8")
    text = text[: text.index("## Macro-architecture")]
    brief.write_text(text + "## Required behavior\n\nPreserve this reviewed requirement.\n", encoding="utf-8")
    commit_board(upstream, "brief epic_051")
    subprocess.run(["git", "push", "origin", "main"], cwd=upstream, check=True, capture_output=True)

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)

    result = activate_epic("epic_051", "human", root=root)

    assert result.ok
    live = read_doc("epic_051", root=root)
    assert "## Required behavior\n\nPreserve this reviewed requirement." in live.body
    assert "## Macro-architecture" in live.body
    assert "## Amendment log" in live.body
    assert "## Macro-architecture" not in brief.read_text(encoding="utf-8")


def test_snapshot_only_epic_is_readable_from_trunk(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_060", "Readable")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    doc = read_doc("epic_060", root=root)
    assert doc.meta.title == "Readable"
    assert read_doc_resolved("epic_060", root=root).meta.id == "epic_060"


def test_merged_board_cache_observes_published_snapshot(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    warm = merged_board(root)
    assert "epic_070" not in warm.by_id

    _push_remote_brief(upstream, "epic_070", "Cached")
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    fresh = merged_board(root)
    assert fresh is not warm
    assert "epic_070" in fresh.by_id


def test_activate_snapshot_epic_after_restart_without_refresh(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_051", "Restart me")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "init local"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    provenance = read_provenance(root)
    assert provenance is not None

    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)

    result = activate_epic("epic_051", "human", root=root)
    assert result.ok
    epic_wt = get_integration_worktree(root, "epic", "epic_051")
    assert epic_wt is not None
    assert epic_wt.base_sha == provenance.sha


def test_activate_snapshot_epic_uses_provenance_not_local_head(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_052", "Provenance wins")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    provenance = read_provenance(root)
    assert provenance is not None
    local_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert local_head != provenance.sha
    assert resolve_validated_epic_activation_sha("epic_052", trunk=root) == provenance.sha

    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)

    result = activate_epic("epic_052", "human", root=root)
    assert result.ok
    epic_wt = get_integration_worktree(root, "epic", "epic_052")
    assert epic_wt is not None
    assert epic_wt.base_sha == provenance.sha


def test_activate_refuses_stale_snapshot_provenance(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_053", "Stale")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "init local"], cwd=root, check=True, capture_output=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    good_sha = read_provenance(root).sha  # type: ignore[union-attr]
    provenance_path = snapshot_root(root) / "provenance.json"
    raw = provenance_path.read_text(encoding="utf-8")
    provenance_path.write_text(raw.replace(good_sha, "0" * 40), encoding="utf-8")

    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)

    refused = activate_epic("epic_053", "human", root=root)
    assert refused.ok is False
    assert refused.reason == "brief_not_on_trunk"
    assert get_integration_worktree(root, "epic", "epic_053") is None


def test_activate_failure_leaves_existing_epic_worktree(tmp_path: Path, monkeypatch) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_001", "Original owner")
    _push_remote_brief(upstream, "epic_054", "Will fail")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    subprocess.run(["git", "commit", "--allow-empty", "-m", "local"], cwd=root, check=True)
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *args, **kwargs: None)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args, **_kwargs: None)

    assert activate_epic("epic_001", "human", root=root).ok
    existing = get_integration_worktree(root, "epic", "epic_001")
    assert existing is not None

    good_sha = read_provenance(root).sha  # type: ignore[union-attr]
    provenance_path = snapshot_root(root) / "provenance.json"
    raw = provenance_path.read_text(encoding="utf-8")
    provenance_path.write_text(raw.replace(good_sha, "0" * 40), encoding="utf-8")

    refused = activate_epic("epic_054", "human", root=root)
    assert refused.ok is False
    assert get_integration_worktree(root, "epic", "epic_001") == existing
    assert _branch_exists(root, integration_branch("epic", "epic_001"))


def _branch_exists(root: Path, branch: str) -> bool:
    result = subprocess.run(
        ["git", "show-ref", "--verify", f"refs/heads/{branch}"],
        cwd=root,
        capture_output=True,
    )
    return result.returncode == 0


def test_sync_briefs_reports_omitted_conflicts(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_080", "Remote")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    add_doc(root, id="epic_080", title="Local wins", tier="epic", status="active")
    _enable_automation(root)
    reset_automation_memory()

    payload = sync_briefs(root, force=True)

    assert payload["new_briefs"] == []
    assert payload["omitted_ids"] == ["epic_080"]
    assert any("epic_080" in item for item in payload["diagnostics"])
    assert merged_board(root).by_id["epic_080"].title == "Local wins"


def test_refresh_replaces_stale_local_backlog_with_approved_snapshot(tmp_path: Path) -> None:
    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_090", "Approved edit")

    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    add_doc(root, id="epic_090", title="Stale local copy", tier="epic", status="backlog")
    commit_board(root, "stale local epic")

    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")

    board = merged_board(root)
    assert board.by_id["epic_090"].title == "Approved edit"
    assert read_doc_resolved("epic_090", root=root).meta.title == "Approved edit"
    assert (
        resolve_validated_epic_activation_sha("epic_090", trunk=root)
        == read_provenance(root).sha  # type: ignore[union-attr]
    )


@pytest.mark.parametrize("local_copy", [False, True])
def test_confirmed_snapshot_activation_persists_selection_without_editing_snapshot(tmp_path, monkeypatch, local_copy):
    from cascade.agent.activation_readiness import resolve_activation_selection
    from cascade.workspace.backlog_snapshot import bind_snapshot_revision
    from tests.watchdog.test_activation_selection_transaction import _inventory
    from cascade.agent.discovery.types import ProviderCompatibilityEvidence
    from cascade.board.types import MODEL_PREFERENCE_ROLES

    upstream, remote = _seed_remote(tmp_path)
    _push_remote_brief(upstream, "epic_050", "Confirm snapshot")
    root = make_repo(tmp_path / "local")
    subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=root, check=True)
    (root / "README.md").write_text("local\n")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "local"], cwd=root, check=True, capture_output=True)
    if local_copy:
        add_doc(root, id="epic_050", title="Stale local copy", tier="epic")
        commit_board(root, "local brief")
    refresh_remote_backlog_snapshot(root, remote="origin", trunk_branch="main")
    doc = bind_snapshot_revision(read_doc_resolved("epic_050", root=root), trunk=root)
    assert doc.sha == read_provenance(root).sha
    snapshot_path = doc.meta.path
    original = snapshot_path.read_bytes()
    inventory = _inventory()
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr("cascade.agent.selection_preflight.probe_provider_compatibility", lambda _: ProviderCompatibilityEvidence(True, True, True))
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_a, **_k: None)
    monkeypatch.setattr("cascade.watchdog.hooks.invoke_boot", lambda *_a, **_k: None)
    models = dict.fromkeys(MODEL_PREFERENCE_ROLES, "accepted-model")
    selection = resolve_activation_selection(
        doc, root=root, inventory=inventory, provider="codex",
        legacy_replacement_models=models, selected_models=models,
        selected_reasoning=dict.fromkeys(MODEL_PREFERENCE_ROLES, "high"),
        selected_flex_mode=False,
    )
    result = activate_epic("epic_050", "human", root=root, accepted_selection=selection,
                           expected_document_revision=doc.sha)
    assert result.ok, result
    live = read_doc_resolved("epic_050", root=root)
    assert live.meta.status == "active"
    assert live.meta.models == models
    assert live.meta.accepted_selection["document_revision"] == doc.sha
    assert snapshot_path.read_bytes() == original
