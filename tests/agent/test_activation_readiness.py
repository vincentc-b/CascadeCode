"""Fresh deterministic activation mapping and refusal contracts."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    configuration_identity,
    inventory_identity,
    resolve_activation_selection,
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
from cascade.board.store import read_doc
from cascade.board.types import MODEL_PREFERENCE_ROLES, ModelPreference
from cascade.watchdog.config import ModelsTable, ProvidersConfig
from tests.support import add_doc, make_repo


def _config(model: str = "model-medium") -> ProvidersConfig:
    return ProvidersConfig(
        default="codex",
        tables={
            "cursor": ModelsTable(),
            "claude": ModelsTable(),
            "codex": ModelsTable(
                size_roles={
                    role: {"medium": model} for role in MODEL_PREFERENCE_ROLES
                }
            ),
        },
    )


def _inventory(*, model: str = "model-medium", stale: bool = False) -> ProviderInventoryResult:
    now = time.time()
    return ProviderInventoryResult(
        providers=(
            ProviderInventoryItem(
                "codex",
                "Codex",
                (
                    DiscoveredModel(
                        model,
                        "Medium",
                        size="medium",
                        reasoning=ReasoningCapability("medium", ("high",)),
                        supports_flex_mode=True,
                    ),
                ),
                supports_flex_mode=True,
            ),
        ),
        failures=(),
        freshness=InventoryFreshness(
            False,
            now - (20 if stale else 0),
            now - 10 if stale else now + 60,
            60,
        ),
    )


def _epic(root: Path):
    add_doc(root, id="epic_001", title="Epic", tier="epic")
    doc = read_doc("epic_001", root=root)
    doc.meta.model_preferences = {
        role: ModelPreference("medium", "high") for role in MODEL_PREFERENCE_ROLES
    }
    doc.meta.flex_preference = True
    return doc


@pytest.fixture(autouse=True)
def _compatible(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )


def test_maps_every_role_deterministically_and_admits_capabilities(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    doc = _epic(root)
    inventory = _inventory()
    config = _config()

    result = resolve_activation_selection(
        doc, root=root, inventory=inventory, provider="codex", config=config
    )

    assert result.models == {role: "model-medium" for role in MODEL_PREFERENCE_ROLES}
    assert result.reasoning == {role: "high" for role in MODEL_PREFERENCE_ROLES}
    assert result.flex_mode is True
    assert result.inventory_identity == inventory_identity(inventory)
    assert result.configuration_identity == configuration_identity(config)


def test_missing_mapping_is_typed_and_does_not_fall_back(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    doc = _epic(root)
    config = _config()
    config.tables["codex"].size_roles.pop("swe")

    with pytest.raises(ActivationReadinessError) as caught:
        resolve_activation_selection(
            doc, root=root, inventory=_inventory(), provider="codex", config=config
        )

    assert caught.value.code == "missing_mapping"
    assert caught.value.roles == ("swe",)


@pytest.mark.parametrize(
    ("inventory", "expected", "code"),
    [
        (_inventory(stale=True), None, "inventory_stale"),
        (_inventory(), "sha256:old", "stale_inventory_identity"),
    ],
)
def test_stale_inventory_refuses_activation(
    tmp_path: Path, inventory: ProviderInventoryResult, expected: str | None, code: str
) -> None:
    root = make_repo(tmp_path, git=False)
    with pytest.raises(ActivationReadinessError) as caught:
        resolve_activation_selection(
            _epic(root),
            root=root,
            inventory=inventory,
            provider="codex",
            config=_config(),
            expected_inventory_identity=expected,
        )
    assert caught.value.code == code


def test_stale_document_revision_refuses_before_selection_admission(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)

    with pytest.raises(ActivationReadinessError) as caught:
        resolve_activation_selection(
            _epic(root),
            root=root,
            inventory=_inventory(),
            provider="codex",
            config=_config(),
            expected_document_revision="sha256:stale",
        )

    assert caught.value.code == "stale_document_revision"


def test_capability_mismatch_preserves_typed_admission(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    with pytest.raises(ActivationReadinessError) as caught:
        resolve_activation_selection(
            _epic(root),
            root=root,
            inventory=_inventory(model="different-model"),
            provider="codex",
            config=_config(),
        )
    assert caught.value.code == "selection_not_admitted"
    assert caught.value.admission is not None
    assert caught.value.admission.result.reason_code == "model_not_offered"


def test_unavailable_legacy_provider_requires_explicit_replacement(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    doc = _epic(root)
    doc.meta.model_preferences = None
    doc.meta.provider = "claude"
    doc.meta.models = {role: "legacy" for role in MODEL_PREFERENCE_ROLES}

    with pytest.raises(ActivationReadinessError) as caught:
        resolve_activation_selection(
            doc, root=root, inventory=_inventory(), provider="codex", config=_config()
        )
    assert caught.value.code == "legacy_provider_replacement_required"

    replaced = resolve_activation_selection(
        doc,
        root=root,
        inventory=_inventory(),
        provider="codex",
        config=_config(),
        legacy_replacement_models={
            role: "model-medium" for role in MODEL_PREFERENCE_ROLES
        },
        legacy_replacement_reasoning={
            role: "high" for role in MODEL_PREFERENCE_ROLES
        },
        legacy_replacement_flex_mode=True,
    )
    assert replaced.provider == "codex"
    assert set(replaced.models) == set(MODEL_PREFERENCE_ROLES)


def test_inventory_identity_tracks_capabilities_not_refresh_time() -> None:
    from dataclasses import replace

    inventory = _inventory()
    freshness = replace(
        inventory.freshness,
        fetched_at=inventory.freshness.fetched_at + 120,
        expires_at=inventory.freshness.expires_at + 120,
    )
    assert inventory_identity(inventory) == inventory_identity(
        replace(inventory, freshness=freshness)
    )
    assert inventory_identity(inventory) != inventory_identity(_inventory(model="other"))
