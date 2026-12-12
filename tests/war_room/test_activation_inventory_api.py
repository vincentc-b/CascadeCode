"""Capability-aware Epic activation inventory and confirmation contract."""

from __future__ import annotations
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace
import pytest
from cascade.agent.activation_readiness import ActivationReadinessError, resolve_activation_selection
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
from cascade.board.types import (
    MODEL_PREFERENCE_ROLES,
    ModelPreference,
    WorkDoc,
    WorkMeta,
)
from cascade.war_room.brief_inventory_routes import (
    handle_get_brief_inventory,
    handle_post_brief_inventory_refresh,
    register_brief_inventory_routes,
)
from cascade.watchdog.config import ModelsTable, ProvidersConfig


class Handler:
    def __init__(self, root: Path, path: str = "") -> None:
        self.server, self.path, self.status, self.payload = (
            SimpleNamespace(root=root),
            path,
            None,
            None,
        )

    def _json_response(self, status, payload):
        self.status, self.payload = status, payload

    def _json_error(self, status, message):
        self.status, self.payload = status, {"error": message}


def inventory(model="gpt-medium", *, provider_flex=True, model_flex=True):
    now = time.time()
    return ProviderInventoryResult(
        (
            ProviderInventoryItem(
                "codex",
                "Codex",
                (
                    DiscoveredModel(
                        model,
                        "GPT medium",
                        size="medium",
                        reasoning=ReasoningCapability("medium", ("high",)),
                        supports_flex_mode=model_flex,
                    ),
                ),
                supports_flex_mode=provider_flex,
            ),
        ),
        (),
        InventoryFreshness(False, now, now + 60, 60),
    )


def config(model="gpt-medium"):
    return ProvidersConfig(
        "codex",
        {
            "codex": ModelsTable(
                size_roles={role: {"medium": model} for role in MODEL_PREFERENCE_ROLES}
            )
        },
    )


def epic(root, revision="doc-rev"):
    return WorkDoc(
        WorkMeta(
            id="epic_001",
            title="Epic",
            tier="epic",
            status="backlog",
            parent=None,
            children=[],
            depends_on=[],
            owners=["tester"],
            skills=[],
            parent_rev=None,
            created=date(2026, 12, 1),
            updated=date(2026, 12, 1),
            path=root / "epic.md",
            model_preferences={
                role: ModelPreference("medium", "high")
                for role in MODEL_PREFERENCE_ROLES
            },
            flex_preference=True,
        ),
        "# Epic",
        revision,
    )


@pytest.fixture(autouse=True)
def compatibility(monkeypatch):
    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _p: ProviderCompatibilityEvidence(True, True, True),
    )


@pytest.mark.parametrize(
    ("provider_flex", "model_flex", "default_flex"),
    [(True, True, True), (False, False, False), (True, False, False)],
)
def test_inventory_returns_defaults_capabilities_and_identities(
    tmp_path, monkeypatch, provider_flex, model_flex, default_flex,
):
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.read_doc_resolved",
        lambda *_a, **_k: epic(tmp_path),
    )
    available = inventory(provider_flex=provider_flex, model_flex=model_flex)
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.get_provider_inventory",
        lambda **_k: available,
    )
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.read_providers_config", lambda _r: config()
    )
    handler = Handler(tmp_path, "/api/brief/inventory?work_id=epic_001")
    handle_get_brief_inventory(handler)
    assert handler.status == 200
    assert handler.payload["document_revision"] == "doc-rev"
    assert handler.payload["inventory_identity"].startswith("sha256:")
    assert handler.payload["refusals"] == []
    provider, = handler.payload["providers"]
    assert provider["id"] == "codex"
    assert provider["supports_flex_mode"] is provider_flex
    assert provider["defaults"]["flex_mode"] is default_flex
    assert provider["defaults"]["models"] == dict.fromkeys(MODEL_PREFERENCE_ROLES, "gpt-medium")
    assert provider["models"][0]["reasoning"]["override_levels"] == ["high"]
    if not default_flex:
        with pytest.raises(ActivationReadinessError, match="Flex mode is not supported"):
            resolve_activation_selection(
                epic(tmp_path), root=tmp_path, provider="codex", config=config(),
                inventory=available, selected_flex_mode=True,
            )


def test_inventory_routes_do_not_replace_activation_transaction():
    routes = {}

    class Routes:
        @classmethod
        def register_get_route(cls, path, handler):
            routes[("GET", path)] = handler

        @classmethod
        def register_post_route(cls, path, handler):
            routes[("POST", path)] = handler

    register_brief_inventory_routes(Routes)
    assert routes[("GET", "/api/brief/inventory")] is handle_get_brief_inventory
    assert routes[("POST", "/api/brief/inventory/refresh")] is handle_post_brief_inventory_refresh
    assert ("POST", "/api/activate_epic") not in routes


def test_refresh_reloads_document_and_inventory_without_activation_side_effects(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.read_doc_resolved",
        lambda *_a, **_k: epic(tmp_path, "new-rev"),
    )
    called = []
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.get_provider_inventory",
        lambda **kwargs: called.append(kwargs) or inventory(),
    )
    monkeypatch.setattr(
        "cascade.war_room.brief_inventory_routes.read_providers_config", lambda _r: config()
    )
    handler = Handler(tmp_path)
    handle_post_brief_inventory_refresh(handler, {"work_id": "epic_001"})
    assert handler.status == 200
    assert handler.payload["document_revision"] == "new-rev"
    assert handler.payload["refresh"]["forced"] is True
    assert called == [{"force_refresh": True}]
    # Capability preflight may acquire its read-ledger lock, but it must not
    # persist an activation/event record or create a worktree.
    assert not list(tmp_path.rglob("provider_recoveries.json"))
    assert not list(tmp_path.rglob("events.jsonl"))
    assert not list(tmp_path.rglob("worktrees"))
