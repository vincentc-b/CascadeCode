"""Accepted activation selection persistence and side-effect ordering."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    ActivationSelection,
    activation_selection_fingerprint,
)
from cascade.agent.discovery.inventory import (
    InventoryFreshness,
    ProviderInventoryItem,
    ProviderInventoryResult,
)
from cascade.agent.discovery.types import (
    DiscoveredModel,
    ProviderCompatibilityEvidence,
    ReasoningCapability,
)
from cascade.board.store import read_doc, write_doc
from cascade.board.types import MODEL_PREFERENCE_ROLES
from cascade.epic.checkpoint import checkpoint_path
from cascade.watchdog.dispatch import _activate_epic, _persist_activation_selection
from cascade.watchdog.events import read_events
from tests.support import add_doc, make_repo


def _inventory(model: str = "accepted-model") -> ProviderInventoryResult:
    now = time.time()
    return ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                "codex",
                "Codex",
                (
                    DiscoveredModel(
                        model,
                        "Accepted",
                        reasoning=ReasoningCapability("medium", ("high",)),
                    ),
                ),
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(False, now, now + 60, 60),
    )


def _selection(*, model: str = "accepted-model") -> ActivationSelection:
    models = {role: model for role in MODEL_PREFERENCE_ROLES}
    reasoning = {role: "high" for role in MODEL_PREFERENCE_ROLES}
    return ActivationSelection(
        provider="codex",
        models=models,
        reasoning=reasoning,
        flex_mode=False,
        inventory_identity="sha256:inventory",
        configuration_identity="sha256:configuration",
        selection_fingerprint=activation_selection_fingerprint(
            "codex", models, reasoning, False
        ),
    )


@pytest.fixture(autouse=True)
def _provider_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", _inventory)
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )


def test_selection_is_persisted_before_activation_event(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")

    result = _activate_epic("epic_001", "human", root, accepted_selection=_selection())

    assert result.ok
    persisted = read_doc("epic_001", root=root)
    assert persisted.meta.provider == "codex"
    assert persisted.meta.models == _selection().models
    assert persisted.meta.reasoning == _selection().reasoning
    assert persisted.meta.accepted_selection == {
        "schema": 1,
        "provider": "codex",
        "models": _selection().models,
        "reasoning": _selection().reasoning,
        "flex_mode": False,
        "document_revision": None,
        "inventory_identity": "sha256:inventory",
        "configuration_identity": "sha256:configuration",
        "selection_fingerprint": _selection().selection_fingerprint,
    }
    events, _ = read_events("epic_001", 0, root=root)
    assert [event.type for event in events] == ["EpicActivated"]


def test_capability_refusal_leaves_no_selection_or_activation_side_effect(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")

    with pytest.raises(ActivationReadinessError) as caught:
        _activate_epic(
            "epic_001", "human", root, accepted_selection=_selection(model="missing")
        )

    assert caught.value.code == "selection_not_admitted"
    persisted = read_doc("epic_001", root=root)
    assert persisted.meta.provider is None
    assert persisted.meta.models is None
    assert persisted.meta.status == "ready_to_plan"
    assert not checkpoint_path("epic_001", root=root).exists()
    assert read_events("epic_001", 0, root=root)[0] == []


def test_stale_revision_refuses_and_exact_retry_is_idempotent(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    original = read_doc("epic_001", root=root)
    stale_revision = original.sha
    original.body += "\nConcurrent edit.\n"
    write_doc(original, root=root)

    with pytest.raises(ActivationReadinessError) as caught:
        _persist_activation_selection(
            "epic_001",
            _selection(),
            expected_document_revision=stale_revision,
            root=root,
        )
    assert caught.value.code == "stale_document_revision"
    assert read_doc("epic_001", root=root).meta.models is None

    current = read_doc("epic_001", root=root)
    _persist_activation_selection(
        "epic_001",
        _selection(),
        expected_document_revision=current.sha,
        root=root,
    )
    persisted_sha = read_doc("epic_001", root=root).sha
    _persist_activation_selection(
        "epic_001",
        _selection(),
        expected_document_revision=current.sha,
        root=root,
    )
    assert read_doc("epic_001", root=root).sha == persisted_sha


def test_malformed_selection_fingerprint_refuses_before_write(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    selection = _selection()
    malformed = ActivationSelection(
        **{**selection.__dict__, "selection_fingerprint": "sha256:wrong"}
    )

    with pytest.raises(ActivationReadinessError) as caught:
        _persist_activation_selection(
            "epic_001", malformed, expected_document_revision=None, root=root
        )
    assert caught.value.code == "malformed_selection"
    assert read_doc("epic_001", root=root).meta.models is None


def test_automated_activation_keeps_operator_head_index_and_brief(tmp_path: Path) -> None:
    import subprocess

    from cascade.board.store import move_doc, read_doc_in_worktree
    from cascade.workspace.integration_worktree import get_integration_worktree

    root = make_repo(tmp_path)
    brief = add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    (root / "cascade.toml").write_text("[automation]\nenabled = true\n")
    (root / ".gitignore").write_text(".cascade/\ndocs/_queue/\n")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)
    git("add", "cascade.toml", ".gitignore")
    git("commit", "-m", "configure automation")
    # Both staged and unstaged operator changes survive activation.
    (root / "operator.txt").write_text("staged")
    git("add", "operator.txt")
    (root / "operator.txt").write_text("unstaged")
    head = git("rev-parse", "HEAD")
    index = git("write-tree")
    brief_bytes = brief.meta.path.read_bytes()

    assert _activate_epic("epic_001", "human", root, accepted_selection=_selection()).ok
    entry = get_integration_worktree(root, "epic", "epic_001")
    assert entry is not None
    live = read_doc("epic_001", root=root)
    assert live.meta.path.is_relative_to(entry.path)
    assert live.meta.accepted_selection is not None
    assert read_doc_in_worktree("epic_001", root).meta.status == "ready_to_plan"
    move_doc("epic_001", "completed", root=root)
    assert read_doc("epic_001", root=root).meta.status == "completed"
    assert git("rev-parse", "HEAD") == head
    assert git("write-tree") == index
    assert (root / "operator.txt").read_text() == "unstaged"
    assert brief.meta.path.read_bytes() == brief_bytes
    assert not list((root / "docs/epics/2_active").glob("*.md"))
