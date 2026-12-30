"""Read cascade.toml settings. Planning agents must not use this to self-start."""

from __future__ import annotations

import hashlib
import logging
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from cascade.agent.errors import ProviderConfigError
from cascade.agent.providers import (
    ALL_PROVIDER_IDS,
    ProviderId,
    fake_provider_enabled,
    parse_provider_id,
)
from cascade.agent.types import ProviderPermissionMode
from cascade.board.types import MODEL_PREFERENCE_ROLES, ModelSize

_log = logging.getLogger(__name__)

_DEFAULT_WORKER_DRAIN_SECONDS = 120.0
_DEFAULT_CONVERGENCE_STALL_THRESHOLD_SECONDS = 600.0
_DEFAULT_TURN_PROGRESS_NO_PROGRESS_DEADLINE_SECONDS = 600.0
_DEFAULT_SUPERVISOR_HEALTH_SWEEP_SECONDS = 60.0
_DEFAULT_HEALTH_AUDIT_INTERVAL_SECONDS = 30 * 60
_MIN_HEALTH_AUDIT_INTERVAL_SECONDS = 60
_MAX_HEALTH_AUDIT_INTERVAL_SECONDS = 24 * 60 * 60
_HEALTH_AUDIT_INTERVAL_RE = re.compile(r"([1-9][0-9]*)([smhd])")
_DURATION_UNIT_SECONDS = {"s": 1, "m": 60, "h": 60 * 60, "d": 24 * 60 * 60}

_TIER_KEYS = ("epic", "feature", "task", "boss")
_DEFAULT_COMPLETED_EPIC_DISPLAY_LIMIT = 10


class ConfigError(Exception):
    """cascade.toml is present but invalid or has a bad value."""


@dataclass(frozen=True)
class ModelsTable:
    """Project model defaults from cascade.toml [models]."""

    epic: str | None = None
    feature: str | None = None
    task: str | None = None
    boss: str | None = None
    roles: dict[str, str] = field(default_factory=dict)
    # Stable activation defaults, keyed by role and explicit size.
    size_roles: dict[str, dict[ModelSize, str]] = field(default_factory=dict)


@dataclass(frozen=True)
class ProvidersConfig:
    """Per-provider model tables and project default provider."""

    default: ProviderId
    tables: dict[ProviderId, ModelsTable]


@dataclass(frozen=True)
class AutomationConfig:
    """Continuous workflow settings; new workspaces opt in through cascade.toml."""

    enabled: bool = True
    poll_seconds: float = 15.0
    remote: str = "origin"
    task_review_rounds: int = 2


@dataclass(frozen=True)
class HealthAuditConfig:
    """Periodic health-audit settings, independent of workflow automation."""

    enabled: bool = True
    interval_seconds: int = _DEFAULT_HEALTH_AUDIT_INTERVAL_SECONDS


def provider_permission_mode(root: Path, provider: ProviderId) -> ProviderPermissionMode:
    """Return the optional provider launch permission mode.

    Missing configuration deliberately means that Cascade supplies no optional
    permission flag and leaves the provider's own default intact.
    """

    data = _load_cascade_toml(root)
    providers = data.get("providers")
    if not isinstance(providers, dict):
        return "default"
    provider_table = providers.get(provider)
    if not isinstance(provider_table, dict):
        return "default"
    launch = provider_table.get("launch")
    if launch is None:
        return "default"
    if not isinstance(launch, dict):
        raise ConfigError(f"[providers.{provider}.launch] must be a table")
    value = launch.get("permissions", "default")
    if value not in ("default", "yolo"):
        raise ConfigError(
            f"providers.{provider}.launch.permissions must be 'default' or 'yolo', "
            f"got {value!r}"
        )
    return value


def worker_drain_seconds(root: Path) -> float:
    """Turn drain window before cancellation, capped at five minutes."""

    data = _load_cascade_toml(root)
    worker = data.get("worker")
    if not isinstance(worker, dict):
        return _DEFAULT_WORKER_DRAIN_SECONDS
    if "drain_seconds" not in worker:
        return _DEFAULT_WORKER_DRAIN_SECONDS
    value = worker["drain_seconds"]
    if isinstance(value, bool):
        _log.warning(
            "cascade.toml [worker].drain_seconds must be a positive number; using %.1f",
            _DEFAULT_WORKER_DRAIN_SECONDS,
        )
        return _DEFAULT_WORKER_DRAIN_SECONDS
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 0:
            return min(seconds, 300.0)
    _log.warning(
        "cascade.toml [worker].drain_seconds must be a positive number; using %.1f",
        _DEFAULT_WORKER_DRAIN_SECONDS,
    )
    return _DEFAULT_WORKER_DRAIN_SECONDS


def completed_epic_display_limit(root: Path) -> int:
    """War Room cap on completed epics shown. Missing or invalid values default to 10."""

    data = _load_cascade_toml(root)
    war_room = data.get("war_room")
    if not isinstance(war_room, dict):
        return _DEFAULT_COMPLETED_EPIC_DISPLAY_LIMIT
    if "completed_epic_display_limit" not in war_room:
        return _DEFAULT_COMPLETED_EPIC_DISPLAY_LIMIT
    value = war_room["completed_epic_display_limit"]
    if isinstance(value, bool):
        return _DEFAULT_COMPLETED_EPIC_DISPLAY_LIMIT
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, float) and value.is_integer() and int(value) > 0:
        return int(value)
    return _DEFAULT_COMPLETED_EPIC_DISPLAY_LIMIT


def turn_progress_no_progress_deadline_seconds(root: Path) -> float:
    """Monotonic seconds without useful turn progress before the watchdog may act."""

    data = _load_cascade_toml(root)
    turn_progress = data.get("turn_progress")
    if not isinstance(turn_progress, dict):
        return _DEFAULT_TURN_PROGRESS_NO_PROGRESS_DEADLINE_SECONDS
    if "no_progress_deadline_seconds" not in turn_progress:
        return _DEFAULT_TURN_PROGRESS_NO_PROGRESS_DEADLINE_SECONDS
    value = turn_progress["no_progress_deadline_seconds"]
    if isinstance(value, bool):
        return _DEFAULT_TURN_PROGRESS_NO_PROGRESS_DEADLINE_SECONDS
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 0:
            return seconds
    return _DEFAULT_TURN_PROGRESS_NO_PROGRESS_DEADLINE_SECONDS


def convergence_stall_threshold_seconds(root: Path) -> float:
    """Seconds without durable progress before a dispatchable item is stalled."""

    data = _load_cascade_toml(root)
    convergence = data.get("convergence")
    if not isinstance(convergence, dict):
        return _DEFAULT_CONVERGENCE_STALL_THRESHOLD_SECONDS
    if "stall_threshold_seconds" not in convergence:
        return _DEFAULT_CONVERGENCE_STALL_THRESHOLD_SECONDS
    value = convergence["stall_threshold_seconds"]
    if isinstance(value, bool):
        return _DEFAULT_CONVERGENCE_STALL_THRESHOLD_SECONDS
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 0:
            return seconds
    return _DEFAULT_CONVERGENCE_STALL_THRESHOLD_SECONDS


def supervisor_health_sweep_seconds(root: Path) -> float:
    """Seconds between direct-report health sweeps; invalid values use 60s."""

    data = _load_cascade_toml(root)
    health = data.get("supervisor_health")
    if not isinstance(health, dict):
        return _DEFAULT_SUPERVISOR_HEALTH_SWEEP_SECONDS
    value = health.get("sweep_seconds", _DEFAULT_SUPERVISOR_HEALTH_SWEEP_SECONDS)
    if isinstance(value, bool):
        return _DEFAULT_SUPERVISOR_HEALTH_SWEEP_SECONDS
    if isinstance(value, (int, float)) and float(value) > 0:
        return float(value)
    return _DEFAULT_SUPERVISOR_HEALTH_SWEEP_SECONDS


def task_parallelism(root: Path) -> int:
    """Return the cap. Missing file or missing key defaults to 4.

    A non-integer value raises ConfigError. It does not fall open to unlimited work.
    """

    path = Path(root) / "cascade.toml"
    if not path.exists():
        return 4
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid cascade.toml: {exc}") from exc
    if "task_parallelism" not in data:
        return 4
    value = data["task_parallelism"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(f"task_parallelism must be an integer >= 1, got {value!r}")
    return value


def read_automation_config(root: Path) -> AutomationConfig:
    data = _load_cascade_toml(root)
    if "automation" not in data:
        # Existing workspaces keep their manual lifecycle until the operator
        # opts into the new flow. `cascade init` writes the enabled table.
        return AutomationConfig(enabled=False)
    raw = data.get("automation", {})
    if not isinstance(raw, dict):
        raise ConfigError("[automation] must be a table")
    enabled = raw.get("enabled", True)
    poll_seconds = raw.get("poll_seconds", 15.0)
    remote = raw.get("remote", "origin")
    if not isinstance(enabled, bool):
        raise ConfigError("automation.enabled must be a boolean")
    if isinstance(poll_seconds, bool) or not isinstance(poll_seconds, (int, float)) or poll_seconds < 1:
        raise ConfigError("automation.poll_seconds must be a number >= 1")
    if not isinstance(remote, str) or not remote.strip():
        raise ConfigError("automation.remote must be a non-blank string")
    rounds = raw.get("task_review_rounds", 2)
    if type(rounds) is not int or rounds < 0:
        raise ConfigError("automation.task_review_rounds must be a non-negative integer")
    return AutomationConfig(enabled=enabled, poll_seconds=float(poll_seconds), remote=remote.strip(),
                            task_review_rounds=rounds)


@dataclass(frozen=True)
class MandatoryReviewPolicy:
    names: tuple[str, ...]
    config_identity: str


def read_mandatory_review_policy(root: Path) -> MandatoryReviewPolicy:
    """Read the trunk declaration separately from unrelated automation lanes."""
    path = Path(root) / "cascade.toml"
    try:
        with path.open("rb") as handle:
            content = handle.read(1024 * 1024 + 1)
    except FileNotFoundError:
        return MandatoryReviewPolicy((), "absent")
    if len(content) > 1024 * 1024:
        raise ConfigError("project configuration exceeds review policy bound")
    try:
        data = tomllib.loads(content.decode("utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise ConfigError("invalid project configuration") from exc
    automation = data.get("automation", {})
    if not isinstance(automation, dict):
        raise ConfigError("[automation] must be a table")
    value = automation.get("mandatory_review_checks", [])
    if (
        not isinstance(value, list) or len(value) > 100
        or any(not isinstance(name, str) or not name or name != name.strip()
               or len(name.encode("utf-8")) > 256
               or any(ord(c) < 32 or ord(c) == 127 for c in name)
               for name in value)
        or len(set(value)) != len(value)
    ):
        raise ConfigError("automation.mandatory_review_checks must contain unique exact check names")
    return MandatoryReviewPolicy(tuple(sorted(value)), hashlib.sha256(content).hexdigest())


def read_health_audit_config(root: Path) -> HealthAuditConfig:
    """Return strict ``[automation.health_audit]`` settings and defaults.

    This reader deliberately does not consult ``automation.enabled``. Health audits
    have their own lifecycle and remain available in otherwise manual workspaces.
    """

    data = _load_cascade_toml(root)
    automation = data.get("automation")
    if not isinstance(automation, dict):
        return HealthAuditConfig()
    raw = automation.get("health_audit")
    if raw is None:
        return HealthAuditConfig()
    if not isinstance(raw, dict):
        raise ConfigError("[automation.health_audit] must be a table")

    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ConfigError("automation.health_audit.enabled must be a boolean")

    interval = raw.get("interval", "30m")
    if not isinstance(interval, str):
        raise ConfigError(
            "automation.health_audit.interval must be a positive integer duration "
            f"with an s, m, h, or d unit, got {interval!r}"
        )
    match = _HEALTH_AUDIT_INTERVAL_RE.fullmatch(interval)
    if match is None:
        raise ConfigError(
            "automation.health_audit.interval must be a positive integer duration "
            f"with an s, m, h, or d unit, got {interval!r}"
        )
    try:
        seconds = int(match.group(1)) * _DURATION_UNIT_SECONDS[match.group(2)]
    except ValueError as exc:
        raise ConfigError(
            f"automation.health_audit.interval is too large, got {interval!r}"
        ) from exc
    if not _MIN_HEALTH_AUDIT_INTERVAL_SECONDS <= seconds <= _MAX_HEALTH_AUDIT_INTERVAL_SECONDS:
        raise ConfigError(
            "automation.health_audit.interval must be between 1m and 24h inclusive, "
            f"got {interval!r}"
        )
    return HealthAuditConfig(enabled=enabled, interval_seconds=seconds)


def _require_non_blank_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{label} must be a non-blank string, got {value!r}")
    return value.strip()


def _optional_tier_string(value: object, label: str) -> str | None:
    if not isinstance(value, str):
        raise ConfigError(f"{label} must be a string, got {value!r}")
    stripped = value.strip()
    return stripped if stripped else None


def _empty_provider_tables() -> dict[ProviderId, ModelsTable]:
    return {provider_id: ModelsTable() for provider_id in ALL_PROVIDER_IDS}


def _models_table_from_mapping(
    models: object,
    label: str,
    *,
    allow_blank_tiers: bool = False,
) -> ModelsTable:
    if not isinstance(models, dict):
        raise ConfigError(f"[{label}] must be a table, got {models!r}")

    tiers: dict[str, str | None] = {key: None for key in _TIER_KEYS}
    for key in _TIER_KEYS:
        if key in models:
            raw = models[key]
            if allow_blank_tiers:
                tiers[key] = _optional_tier_string(raw, f"{label}.{key}")
            else:
                tiers[key] = _require_non_blank_string(raw, f"{label}.{key}")

    roles: dict[str, str] = {}
    if "roles" in models:
        roles_raw = models["roles"]
        if not isinstance(roles_raw, dict):
            raise ConfigError(f"{label}.roles must be a table, got {roles_raw!r}")
        for role_id, model_id in roles_raw.items():
            roles[str(role_id)] = _require_non_blank_string(
                model_id, f"{label}.roles.{role_id}"
            )

    size_roles: dict[str, dict[ModelSize, str]] = {}
    if "sizes" in models:
        sizes_raw = models["sizes"]
        if not isinstance(sizes_raw, dict):
            raise ConfigError(f"{label}.sizes must be a table, got {sizes_raw!r}")
        for role, mapping in sizes_raw.items():
            if role not in MODEL_PREFERENCE_ROLES:
                raise ConfigError(f"{label}.sizes has unsupported role {role!r}")
            if not isinstance(mapping, dict):
                raise ConfigError(f"{label}.sizes.{role} must be a table")
            unknown = set(mapping) - {"small", "medium", "large"}
            if unknown:
                raise ConfigError(
                    f"{label}.sizes.{role} has unsupported size(s): "
                    + ", ".join(sorted(str(item) for item in unknown))
                )
            size_roles[str(role)] = {
                size: _require_non_blank_string(
                    model_id, f"{label}.sizes.{role}.{size}"
                )
                for size, model_id in mapping.items()
            }  # type: ignore[misc]

    return ModelsTable(
        epic=tiers["epic"],
        feature=tiers["feature"],
        task=tiers["task"],
        boss=tiers["boss"],
        roles=roles,
        size_roles=size_roles,
    )


def _load_cascade_toml(root: Path) -> dict[str, object]:
    path = Path(root) / "cascade.toml"
    if not path.exists():
        return {}
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid cascade.toml: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("cascade.toml root must be a table")
    return data


def read_models_table(root: Path) -> ModelsTable:
    """Return [models] defaults. Missing file or missing table → empty ModelsTable."""

    data = _load_cascade_toml(root)
    if "models" not in data:
        return ModelsTable()
    return _models_table_from_mapping(data["models"], "models")


def read_providers_config(root: Path) -> ProvidersConfig:
    """Return per-provider tables and default provider."""

    data = _load_cascade_toml(root)
    has_providers = "providers" in data
    has_models = "models" in data
    if has_providers and has_models:
        raise ConfigError(
            "cascade.toml must not contain both [providers] and [models]"
        )

    if not has_providers:
        tables = _empty_provider_tables()
        tables["cursor"] = read_models_table(root)
        return ProvidersConfig(default="cursor", tables=tables)

    providers_raw = data["providers"]
    if not isinstance(providers_raw, dict):
        raise ConfigError(f"[providers] must be a table, got {providers_raw!r}")

    if "default" not in providers_raw:
        raise ConfigError("[providers].default is required")
    try:
        default = parse_provider_id(providers_raw["default"])
    except ProviderConfigError as exc:
        raise ConfigError(str(exc)) from exc

    tables = _empty_provider_tables()
    provider_ids: list[ProviderId] = list(ALL_PROVIDER_IDS)
    if fake_provider_enabled():
        tables["fake"] = ModelsTable()
        provider_ids.append("fake")
    for provider_id in provider_ids:
        if provider_id in providers_raw:
            tables[provider_id] = _models_table_from_mapping(
                providers_raw[provider_id],
                f"providers.{provider_id}",
                allow_blank_tiers=True,
            )

    return ProvidersConfig(default=default, tables=tables)
