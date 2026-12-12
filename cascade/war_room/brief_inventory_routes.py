"""War Room HTTP routes for brief provider/model inventory (task_006_001_003)."""

from __future__ import annotations

import urllib.parse
from functools import partial
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    configuration_identity,
    inventory_identity,
    resolve_activation_selection,
)
from cascade.agent.discovery.inventory import get_provider_inventory
from cascade.board.types import MODEL_PREFERENCE_ROLES
from cascade.board.errors import BoardError
from cascade.briefs import fetch_brief_provider_inventory
from cascade.war_room.serialize import provider_inventory_item_to_dict
from cascade.watchdog.config import ConfigError, read_providers_config
from cascade.workspace.doc_root import read_doc_resolved
from cascade.workspace.backlog_snapshot import bind_snapshot_revision

if TYPE_CHECKING:
    from cascade.war_room.server import WarRoomRequestHandler


def register_brief_inventory_routes(handler_cls: type[WarRoomRequestHandler]) -> None:
    handler_cls.register_get_route("/api/brief/inventory", handle_get_brief_inventory)
    handler_cls.register_post_route(
        "/api/brief/inventory/refresh", handle_post_brief_inventory_refresh
    )


def handle_get_brief_inventory(handler: WarRoomRequestHandler) -> None:
    work_id = _query_work_id(handler.path)
    if work_id:
        _activation_inventory(handler, work_id=work_id, force_refresh=False)
        return
    payload = fetch_brief_provider_inventory(handler.server.root)
    handler._json_response(HTTPStatus.OK, payload)


def handle_post_brief_inventory_refresh(
    handler: WarRoomRequestHandler, body: dict[str, Any]
) -> None:
    work_id = body.get("work_id") or body.get("id")
    if isinstance(work_id, str) and work_id.strip():
        _activation_inventory(handler, work_id=work_id.strip(), force_refresh=True)
        return
    payload = fetch_brief_provider_inventory(handler.server.root, force_refresh=True)
    handler._json_response(HTTPStatus.OK, payload)


def _query_work_id(path: str) -> str:
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    value = (query.get("work_id") or query.get("id") or [""])[0]
    return value.strip()


def _activation_inventory(
    handler: WarRoomRequestHandler, *, work_id: str, force_refresh: bool
) -> None:
    """Project activation defaults through the existing read-only inventory API."""

    try:
        doc = bind_snapshot_revision(
            read_doc_resolved(work_id, root=handler.server.root), trunk=handler.server.root
        )
        inventory = get_provider_inventory(force_refresh=force_refresh)
        config = read_providers_config(handler.server.root)
    except (OSError, ValueError, ConfigError, BoardError) as exc:
        handler._json_error(HTTPStatus.CONFLICT, str(exc))
        return

    providers: list[dict[str, Any]] = []
    refusals: list[dict[str, Any]] = []
    available_provider_ids = {item.provider_id for item in inventory.providers}
    legacy_replacement_required = (
        doc.meta.model_preferences is None
        and doc.meta.provider not in available_provider_ids
    )
    for item in inventory.providers:
        replacement = None
        if doc.meta.model_preferences is None and doc.meta.provider != item.provider_id:
            replacement = {
                role: item.models[0].id for role in MODEL_PREFERENCE_ROLES
            }
        resolve_defaults = partial(
            resolve_activation_selection,
            doc,
            root=handler.server.root,
            inventory=inventory,
            provider=item.provider_id,
            config=config,
            legacy_replacement_models=replacement,
            selected_models=replacement,
        )
        try:
            try:
                selection = resolve_defaults()
            except ActivationReadinessError as exc:
                if (
                    exc.admission is None
                    or "continue_without_flex" not in exc.admission.result.remedies
                ):
                    raise
                # Offer a confirmable default. The activation POST still
                # validates and persists the operator's explicit selection.
                selection = resolve_defaults(selected_flex_mode=False)
        except ActivationReadinessError as exc:
            refusals.append({"provider": item.provider_id, **exc.to_dict()})
            continue
        projected = provider_inventory_item_to_dict(item)
        projected["defaults"] = {
            "models": selection.models,
            "reasoning": selection.reasoning,
            "flex_mode": selection.flex_mode,
        }
        providers.append(projected)

    handler._json_response(
        HTTPStatus.OK,
        {
            "work_id": work_id,
            "document_revision": doc.sha,
            "inventory_identity": inventory_identity(inventory),
            "configuration_identity": configuration_identity(config),
            "providers": providers,
            "refusals": refusals,
            "unavailable_providers": [
                failure.provider_id for failure in inventory.failures
            ],
            "freshness": {
                "from_cache": inventory.freshness.from_cache,
                "fetched_at": inventory.freshness.fetched_at,
                "expires_at": inventory.freshness.expires_at,
                "ttl_seconds": inventory.freshness.ttl_seconds,
            },
            "refresh": {"forced": force_refresh, "failed": False, "error": None},
            "legacy_replacement_required": legacy_replacement_required,
        },
    )


def brief_inventory_api_path_exists(path: str) -> bool:
    return path in ("/api/brief/inventory", "/api/brief/inventory/refresh")
