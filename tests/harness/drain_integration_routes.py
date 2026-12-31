"""Optional War Room routes for feat_018_002 drain integration (subprocess install only)."""

from __future__ import annotations

import os
import time
from http import HTTPStatus
from pathlib import Path


def inventory():
    from cascade.agent.discovery.inventory import (
        InventoryFreshness, ProviderInventoryItem, ProviderInventoryResult,
    )
    from cascade.agent.discovery.types import DiscoveredModel

    models = tuple(DiscoveredModel(name, name) for name in ("fast", "drain-replay"))
    now = time.time()
    return ProviderInventoryResult(
        providers=(ProviderInventoryItem("fake", "Fake", models),), failures=(),
        freshness=InventoryFreshness(False, now, now + 300, 300),
    )


def install() -> None:
    # This module exists only in the disposable subprocess install.
    from cascade import approvals
    from cascade.agent import execution_preflight, selection_preflight
    from cascade.agent.discovery import evidence
    from cascade.agent.discovery.types import ProviderCompatibilityEvidence
    from cascade.war_room import server
    from cascade.watchdog import dispatch

    evidence.supports_discovery_adapter = lambda provider: provider == "fake"
    selection_preflight.probe_provider_compatibility = lambda _: ProviderCompatibilityEvidence(True, True, True)
    server.get_provider_inventory = approvals.get_provider_inventory = inventory
    dispatch.get_provider_inventory = execution_preflight.refresh_provider_inventory = inventory

    if not os.environ.get("CASCADE_DRAIN_INTEGRATION"):
        return

    # This route deliberately spans a full source preflight before responding.
    server.REQUEST_DEADLINE_S = 45
    from cascade.war_room.server import WarRoomRequestHandler

    def slow_write(handler, body: dict) -> None:
        root = handler.server.root
        started = Path(os.environ["CASCADE_DRAIN_SLOW_STARTED"])
        started.parent.mkdir(parents=True, exist_ok=True)
        started.write_text("started\n", encoding="utf-8")
        # The test releases the writer after observing drain. Source preflight
        # duration depends on the host and can exceed a fixed sleep.
        deadline = time.monotonic() + 40
        while started.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        token = str(body.get("token", ""))
        done = root / ".cascade" / "drain_slow_write.done"
        done.parent.mkdir(parents=True, exist_ok=True)
        done.write_text(token + "\n", encoding="utf-8")
        handler._json_response(HTTPStatus.OK, {"ok": True, "token": token})

    WarRoomRequestHandler.register_post_route("/api/drain_test_slow_write", slow_write)
