"""Canonical accepted-selection runtime consumption and drift refusal."""

from __future__ import annotations

from pathlib import Path

import pytest

from cascade.agent.activation_readiness import activation_selection_fingerprint
from cascade.board.store import read_doc, write_doc
from cascade.board.types import MODEL_PREFERENCE_ROLES, ModelPreference
from cascade.epic.boot import install_epic_boot_hook
from cascade.epic.graph import ensure_epic_graph
from cascade.watchdog.hooks import clear_hooks, invoke_boot
from cascade.watchdog.model_resolve import ModelConfigError, resolve_accepted_backend
from tests.support import add_doc, make_repo


def _install_record(
    meta, *, config_identity: str = "config", inventory_identity: str = "inventory"
):
    models = {role: f"model-{role}" for role in MODEL_PREFERENCE_ROLES}
    reasoning = {role: "high" for role in MODEL_PREFERENCE_ROLES}
    meta.provider = "codex"
    meta.models = models
    meta.reasoning = reasoning
    meta.flex_mode = True
    meta.accepted_selection = {
        "schema": 1,
        "provider": "codex",
        "models": models,
        "reasoning": reasoning,
        "flex_mode": True,
        "document_revision": "document-revision",
        "inventory_identity": inventory_identity,
        "configuration_identity": config_identity,
        "selection_fingerprint": activation_selection_fingerprint(
            "codex", models, reasoning, True
        ),
    }


def test_runtime_loads_role_only_from_accepted_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, models=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    meta = read_doc("epic_001", root=root).meta
    _install_record(meta)
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.configuration_identity",
        lambda _value: "config",
    )
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.inventory_identity",
        lambda _value: "inventory",
    )
    monkeypatch.setattr(
        "cascade.agent.discovery.inventory.get_provider_inventory", lambda: object()
    )

    backend = resolve_accepted_backend("feature_architect", meta, root=root)

    assert backend.provider == "codex"
    assert backend.model.model_id == "model-feature_architect"
    assert backend.reasoning == "high"
    assert backend.flex_mode is True


def test_epic_boot_seeds_checkpoint_from_accepted_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, models=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    doc = read_doc("epic_001", root=root)
    _install_record(doc.meta)
    write_doc(doc, root=root)
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.configuration_identity",
        lambda _value: "config",
    )
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.inventory_identity",
        lambda _value: "inventory",
    )
    monkeypatch.setattr(
        "cascade.agent.discovery.inventory.get_provider_inventory", lambda: object()
    )
    clear_hooks()
    install_epic_boot_hook(root)

    invoke_boot("epic", "epic_001")

    state = (
        ensure_epic_graph("epic_001", root=root)
        .get_state({"configurable": {"thread_id": "epic_001"}})
        .values
    )
    assert state["model_ids"] == {
        "epic_manager": "model-epic_manager",
        "epic_architect": "model-epic_architect",
    }
    assert state["provider_ids"] == {
        "epic_manager": "codex",
        "epic_architect": "codex",
    }


@pytest.mark.parametrize(
    "field", ["selection_fingerprint", "configuration_identity", "inventory_identity"]
)
def test_runtime_fingerprint_drift_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    root = make_repo(tmp_path, models=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    meta = read_doc("epic_001", root=root).meta
    _install_record(meta)
    assert meta.accepted_selection is not None
    meta.accepted_selection[field] = "drift"
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.configuration_identity",
        lambda _value: "config",
    )
    monkeypatch.setattr(
        "cascade.agent.activation_readiness.inventory_identity",
        lambda _value: "inventory",
    )
    monkeypatch.setattr(
        "cascade.agent.discovery.inventory.get_provider_inventory", lambda: object()
    )

    with pytest.raises(ModelConfigError, match="accepted_selection_invalid"):
        resolve_accepted_backend("epic_manager", meta, root=root)


def test_preference_document_without_accepted_record_does_not_fall_back(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, models=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    meta = read_doc("epic_001", root=root).meta
    meta.model_preferences = {
        role: ModelPreference("medium") for role in MODEL_PREFERENCE_ROLES
    }

    with pytest.raises(ModelConfigError, match="accepted_selection_missing"):
        resolve_accepted_backend("epic_manager", meta, root=root)
