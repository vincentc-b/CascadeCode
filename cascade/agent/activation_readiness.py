"""Pure activation mapping and typed fail-closed readiness contracts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from cascade.agent.discovery.inventory import (
    ProviderInventoryResult,
    project_inventory_freshness,
)
from cascade.agent.providers import ProviderId
from cascade.agent.selection_admission import (
    SelectionAdmissionError,
    admit_work_selection,
)
from cascade.board.types import ModelPreference, WorkDoc, WorkMeta
from cascade.watchdog.config import ProvidersConfig, read_providers_config

ActivationReadinessCode = Literal[
    "stale_document_revision",
    "inventory_stale",
    "stale_inventory_identity",
    "stale_configuration_identity",
    "provider_unavailable",
    "missing_mapping",
    "malformed_selection",
    "legacy_provider_replacement_required",
    "selection_not_admitted",
]


@dataclass(frozen=True)
class ActivationSelection:
    """Complete one-provider concrete selection produced for confirmation."""

    provider: ProviderId
    models: dict[str, str]
    reasoning: dict[str, str]
    flex_mode: bool
    inventory_identity: str
    configuration_identity: str
    document_revision: str | None = None
    selection_fingerprint: str = ""


def activation_selection_fingerprint(
    provider: ProviderId,
    models: dict[str, str],
    reasoning: dict[str, str],
    flex_mode: bool,
) -> str:
    """Return the canonical identity of concrete activation authority."""

    return _identity(
        {
            "version": 1,
            "provider": provider,
            "models": dict(sorted(models.items())),
            "reasoning": dict(sorted(reasoning.items())),
            "flex_mode": flex_mode,
        }
    )


class ActivationReadinessError(ValueError):
    """Credential-free refusal safe for API/document projection."""

    def __init__(
        self,
        code: ActivationReadinessCode,
        message: str,
        *,
        roles: tuple[str, ...] = (),
        admission: SelectionAdmissionError | None = None,
    ) -> None:
        self.code = code
        self.roles = roles
        self.admission = admission
        super().__init__(message)

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "code": self.code,
            "message": str(self),
            "roles": list(self.roles),
        }
        if self.admission is not None:
            payload["admission"] = self.admission.to_dict()
        return payload


def inventory_identity(inventory: ProviderInventoryResult) -> str:
    """Hash normalized capability evidence, independently of its refresh time.

    Freshness is checked separately at admission; identical catalog refreshes
    must not invalidate a confirmed selection across workers or cache expiry.
    """

    payload = {
        "providers": [
            {
                "provider": provider.provider_id,
                "flex": provider.supports_flex_mode,
                "models": [
                    {
                        "id": model.id,
                        "size": model.size,
                        "flex": model.supports_flex_mode,
                        "reasoning": None
                        if model.reasoning is None
                        else {
                            "default": model.reasoning.default_level,
                            "overrides": model.reasoning.override_levels,
                        },
                    }
                    for model in provider.models
                ],
            }
            for provider in inventory.providers
        ],
    }
    return _identity(payload)


def configuration_identity(config: ProvidersConfig) -> str:
    payload = {
        provider: {
            role: dict(sorted(mapping.items()))
            for role, mapping in sorted(table.size_roles.items())
        }
        for provider, table in sorted(config.tables.items())
    }
    return _identity(payload)


def resolve_activation_selection(
    doc: WorkDoc | WorkMeta,
    *,
    root: Path,
    inventory: ProviderInventoryResult,
    provider: ProviderId,
    expected_document_revision: str | None = None,
    expected_inventory_identity: str | None = None,
    expected_configuration_identity: str | None = None,
    config: ProvidersConfig | None = None,
    legacy_replacement_models: dict[str, str] | None = None,
    legacy_replacement_reasoning: dict[str, str] | None = None,
    legacy_replacement_flex_mode: bool | None = None,
    selected_models: dict[str, str] | None = None,
    selected_reasoning: dict[str, str] | None = None,
    selected_flex_mode: bool | None = None,
) -> ActivationSelection:
    """Map preferences and admit the complete candidate without persistence."""

    if expected_document_revision is not None and (
        not isinstance(doc, WorkDoc) or doc.sha != expected_document_revision
    ):
        raise ActivationReadinessError(
            "stale_document_revision",
            "The Epic document changed; refresh and confirm again",
        )

    fresh = project_inventory_freshness(inventory.freshness)
    if fresh.stale:
        raise ActivationReadinessError("inventory_stale", "Provider inventory is stale")
    observed_inventory = inventory_identity(inventory)
    if expected_inventory_identity not in (None, observed_inventory):
        raise ActivationReadinessError(
            "stale_inventory_identity",
            "Provider inventory changed; refresh and confirm again",
        )
    configured = config or read_providers_config(root)
    observed_config = configuration_identity(configured)
    if expected_configuration_identity not in (None, observed_config):
        raise ActivationReadinessError(
            "stale_configuration_identity",
            "Provider mapping changed; refresh and confirm again",
        )

    meta = doc.meta if isinstance(doc, WorkDoc) else doc
    preferences = meta.model_preferences
    if preferences is None:
        if meta.provider != provider:
            if legacy_replacement_models is None:
                raise ActivationReadinessError(
                    "legacy_provider_replacement_required",
                    "The unavailable legacy provider requires an explicit replacement selection",
                )
            models = dict(legacy_replacement_models)
            reasoning = dict(legacy_replacement_reasoning or {})
            flex_mode = bool(legacy_replacement_flex_mode)
        else:
            models = dict(meta.models or {})
            reasoning = dict(meta.reasoning or {})
            flex_mode = bool(meta.flex_mode)
    else:
        models = _map_preferences(preferences, provider, configured)
        reasoning = {
            role: preference.reasoning
            for role, preference in preferences.items()
            if preference.reasoning is not None
        }
        flex_mode = bool(meta.flex_preference)

    # Mapping supplies deterministic defaults.  An operator-confirmed choice is
    # allowed to replace those defaults, but still passes the same complete
    # inventory/capability admission below (there is no fallback).
    if selected_models is not None:
        models = dict(selected_models)
    if selected_reasoning is not None:
        reasoning = dict(selected_reasoning)
    if selected_flex_mode is not None:
        flex_mode = selected_flex_mode

    required = tuple(preferences or models)
    missing = tuple(role for role in required if not models.get(role, "").strip())
    providers = {item.provider_id for item in inventory.providers}
    if provider not in providers:
        code: ActivationReadinessCode = (
            "legacy_provider_replacement_required"
            if preferences is None
            else "provider_unavailable"
        )
        raise ActivationReadinessError(code, "The selected provider is unavailable")
    if missing or not required:
        raise ActivationReadinessError(
            "malformed_selection",
            "The activation selection is incomplete",
            roles=missing,
        )

    candidate_meta = replace(
        meta,
        provider=provider,
        models=models,
        reasoning=reasoning or None,
        flex_mode=flex_mode,
    )
    candidate = (
        replace(doc, meta=candidate_meta)
        if isinstance(doc, WorkDoc)
        else candidate_meta
    )
    try:
        admit_work_selection(
            candidate,
            root=root,
            inventory=inventory,
            action="activation_selection",
            expected_revision=doc.sha if isinstance(doc, WorkDoc) else None,
        )
    except SelectionAdmissionError as exc:
        raise ActivationReadinessError(
            "selection_not_admitted",
            str(exc),
            roles=exc.result.affected_roles,
            admission=exc,
        ) from exc
    return ActivationSelection(
        provider,
        models,
        reasoning,
        flex_mode,
        observed_inventory,
        observed_config,
        doc.sha if isinstance(doc, WorkDoc) else None,
        activation_selection_fingerprint(provider, models, reasoning, flex_mode),
    )


def _map_preferences(
    preferences: dict[str, ModelPreference],
    provider: ProviderId,
    config: ProvidersConfig,
) -> dict[str, str]:
    table = config.tables.get(provider)
    models: dict[str, str] = {}
    missing: list[str] = []
    for role, preference in preferences.items():
        model = table.size_roles.get(role, {}).get(preference.size) if table else None
        if model:
            models[role] = model
        else:
            missing.append(role)
    if missing:
        raise ActivationReadinessError(
            "missing_mapping",
            "No configured model mapping exists for every role and size",
            roles=tuple(missing),
        )
    return models


def _identity(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


__all__ = [
    "ActivationReadinessError",
    "ActivationSelection",
    "activation_selection_fingerprint",
    "configuration_identity",
    "inventory_identity",
    "resolve_activation_selection",
]
