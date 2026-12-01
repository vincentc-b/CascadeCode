"""Integrated accepted-selection activation, handoff, and restart proof."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from cascade.agent.activation_readiness import (
    ActivationSelection,
    activation_selection_fingerprint,
    configuration_identity,
    inventory_identity,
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
from cascade.board.store import move_doc, read_doc, write_doc
from cascade.board.types import MODEL_PREFERENCE_ROLES
from cascade.epic.boot import install_epic_boot_hook
from cascade.epic.graph import ensure_epic_graph
from cascade.epic.mint import mint_feature
from cascade.feature.boot import install_feature_boot_hook
from cascade.feature.graph import ensure_feature_graph
from cascade.feature.mint import mint_task
from cascade.task.boot import install_task_boot_hook
from cascade.task.graph import ensure_task_graph
from cascade.watchdog.config import read_providers_config
from cascade.watchdog.dispatch import _activate_epic
from cascade.watchdog.events import read_events
from cascade.watchdog.hooks import clear_hooks, invoke_boot
from cascade.watchdog.model_resolve import ModelConfigError, resolve_accepted_backend
from tests.support import add_doc, declare_no_dependencies, make_repo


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


def _selection(root: Path, inventory: ProviderInventoryResult) -> ActivationSelection:
    models = {role: "accepted-model" for role in MODEL_PREFERENCE_ROLES}
    reasoning = {role: "high" for role in MODEL_PREFERENCE_ROLES}
    return ActivationSelection(
        provider="codex",
        models=models,
        reasoning=reasoning,
        flex_mode=False,
        inventory_identity=inventory_identity(inventory),
        configuration_identity=configuration_identity(read_providers_config(root)),
        selection_fingerprint=activation_selection_fingerprint(
            "codex", models, reasoning, False
        ),
    )


def _state(graph, work_id: str) -> dict[str, object]:
    return graph.get_state({"configurable": {"thread_id": work_id}}).values


def test_activation_handoff_boot_restart_and_drift_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False, models=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="ready_to_plan")
    inventory = _inventory()
    selection = _selection(root, inventory)
    monkeypatch.setattr("cascade.watchdog.dispatch.get_provider_inventory", lambda: inventory)
    monkeypatch.setattr(
        "cascade.agent.discovery.inventory.get_provider_inventory", lambda: inventory
    )
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )

    activated = _activate_epic(
        "epic_001", "human", root, accepted_selection=selection
    )
    assert activated.ok
    accepted = read_doc("epic_001", root=root).meta.accepted_selection
    assert accepted is not None
    assert [event.type for event in read_events("epic_001", 0, root=root)[0]] == [
        "EpicActivated"
    ]

    declare_no_dependencies("epic_001", root=root)
    feature_id = mint_feature("Accepted feature", epic_id="epic_001", root=root)
    move_doc(feature_id, "active", root=root)
    task_id = mint_task("Accepted task", feature_id=feature_id, root=root)
    assert read_doc(feature_id, root=root).meta.accepted_selection == accepted
    assert read_doc(task_id, root=root).meta.accepted_selection == accepted

    # Boot hooks are the real runtime consumers. Reinstalling and invoking them
    # models process restart without recreating authority from preferences.
    clear_hooks()
    install_epic_boot_hook(root)
    install_feature_boot_hook(root)
    install_task_boot_hook(root)
    invoke_boot("epic", "epic_001")
    invoke_boot("feature", feature_id)
    task = read_doc(task_id, root=root)
    task.meta.parent_rev = None
    write_doc(task, root=root)
    invoke_boot("task", task_id)

    assert _state(ensure_epic_graph("epic_001", root=root), "epic_001")[
        "model_ids"
    ] == {
        "epic_manager": "accepted-model",
        "epic_architect": "accepted-model",
    }
    assert _state(ensure_feature_graph(feature_id, root=root), feature_id)[
        "model_ids"
    ] == {
        "feature_lead": "accepted-model",
        "feature_architect": "accepted-model",
    }
    assert _state(ensure_task_graph(task_id, root=root), task_id)["model_ids"] == {
        "swe": "accepted-model"
    }

    before = read_events(feature_id, 0, root=root)[0]
    clear_hooks()
    install_epic_boot_hook(root)
    install_feature_boot_hook(root)
    install_task_boot_hook(root)
    invoke_boot("epic", "epic_001")
    invoke_boot("feature", feature_id)
    assert read_doc("epic_001", root=root).meta.accepted_selection == accepted
    assert read_doc(feature_id, root=root).meta.accepted_selection == accepted
    assert read_doc(task_id, root=root).meta.accepted_selection == accepted
    assert read_events(feature_id, 0, root=root)[0] == before

    drifted = read_doc(task_id, root=root)
    assert drifted.meta.accepted_selection is not None
    drifted.meta.accepted_selection["inventory_identity"] = "stale"
    with pytest.raises(ModelConfigError, match="inventory fingerprint drift"):
        resolve_accepted_backend("swe", drifted.meta, root=root)
    assert read_events(feature_id, 0, root=root)[0] == before

