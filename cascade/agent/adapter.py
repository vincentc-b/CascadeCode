"""Local async Cursor SDK adapter for one-shot role turns."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from cursor_sdk import (
    AgentOptions,
    AsyncAgent,
    AsyncClient,
    CloudAgentOptions,
    LocalAgentOptions,
    SandboxOptions,
)
from cursor_sdk import CursorAgentError as SdkCursorAgentError

from cascade.agent.credentials import resolve_credential
from cascade.agent.errors import (
    CursorAgentError,
    ProviderCliError,
    ProviderCliTimeoutError,
    ProviderNotAuthenticatedError,
    ProviderNotImplementedError,
    ProviderNotInstalledError,
    ProviderToolHostError,
    TurnCancelledForDrain,
)
from cascade.agent.provider_metering import (
    admit_provider_turn,
    begin_provider_stage,
    provider_invocation_id,
    settle_provider_turn,
    settle_provider_stage,
    with_invocation,
)
from cascade.agent.turn_registry import register_turn
from cascade.agent.providers import parse_provider_id, probe_provider
from cascade.agent.recovery_contract import report_provider_recovery
from cascade.agent.types import (
    ProviderInvocationReceipt,
    ProviderTokenUsage,
    ProviderUsageValue,
    RoleId,
    RoleResult,
    RoleResultStatus,
    RoleTurn,
)

_PLANNING_ROLES: frozenset[RoleId] = frozenset(
    {
        "epic_manager",
        "epic_architect",
        "feature_lead",
        "feature_architect",
        "boss",
    }
)


def validate_model_id(model_id: str) -> None:
    if not model_id or not model_id.strip():
        raise ValueError("model_id is required and must be non-blank")


def reject_cloud_runtime(*, cloud: CloudAgentOptions | Mapping[str, Any] | None) -> None:
    if cloud is not None:
        raise TypeError(
            "cloud agent runtime is not supported; Cascade uses local agents only"
        )


def _mcp_servers_from_turn_tools(tools: list[Any] | dict[str, Any]) -> Mapping[str, Any] | None:
    if isinstance(tools, Mapping):
        return tools or None
    if isinstance(tools, list):
        if tools:
            raise TypeError(
                "RoleTurn.tools must be an MCP server mapping or an empty list; "
                f"got a non-empty list of length {len(tools)}"
            )
        return None
    raise TypeError(f"RoleTurn.tools must be a mapping or list, got {type(tools).__name__}")


def build_agent_options(turn: RoleTurn, *, api_key: str) -> AgentOptions:
    reject_cloud_runtime(cloud=None)
    custom_tools = turn.custom_tools
    mcp_servers = None if custom_tools else _mcp_servers_from_turn_tools(turn.tools)

    local_kwargs: dict[str, Any] = {
        "cwd": os.fspath(turn.cwd),
        "setting_sources": [],
    }
    if custom_tools:
        local_kwargs["custom_tools"] = custom_tools
    if turn.permission_mode == "yolo":
        local_kwargs["sandbox_options"] = SandboxOptions(enabled=False)
    # Cursor's local filesystem sandbox blocks stdio MCP; planning turns need Cascade tools.
    elif not custom_tools and turn.role in _PLANNING_ROLES and not mcp_servers:
        local_kwargs["sandbox_options"] = SandboxOptions(enabled=True)

    # tools=[] disables built-in Cursor tools only; omit when unset so custom_tools
    # and default builtins stay available for planning turns that need both.
    builtin_tools: list[str] | None = [] if not custom_tools else None

    return AgentOptions(
        api_key=api_key,
        model=turn.model_id,
        local=LocalAgentOptions(**local_kwargs),
        cloud=None,
        mcp_servers=mcp_servers,
        tools=builtin_tools,
        idempotency_key=(
            provider_invocation_id(turn.incident_turn)
            if turn.incident_turn is not None
            else None
        ),
    )


def _role_status_from_sdk(status: str) -> RoleResultStatus:
    if status == "finished":
        return "finished"
    return "error"


def _cursor_bridge_command() -> list[str] | None:
    """Run the vendored Node bridge directly so the SDK owns the real process.

    The SDK's POSIX shell launcher does not ``exec`` Node.  Tracking that shell
    leaves its child bridge orphaned after otherwise normal cleanup.
    """

    try:
        from cursor_sdk._vendor import resolve_bridge_path

        launcher = Path(resolve_bridge_path())
        node = launcher.parent / "node"
        script = launcher.parent.parent / "dist" / "bin" / "cursor-sdk-bridge.js"
        if node.is_file() and script.is_file():
            return [os.fspath(node), os.fspath(script)]
    except (ImportError, OSError):
        pass
    return None


async def _run_cursor_role(turn: RoleTurn, *, api_key: str) -> RoleResult:
    options = build_agent_options(turn, api_key=api_key)
    reject_cloud_runtime(cloud=options.cloud)

    try:
        async with await AsyncClient.launch_bridge(
            command=_cursor_bridge_command(),
            workspace=os.fspath(turn.cwd),
            allow_api_key_env_fallback=False,
        ) as client:
            sdk_result = await AsyncAgent.prompt(
                turn.prompt,
                options,
                client=client,
            )
    except SdkCursorAgentError as err:
        raise CursorAgentError.from_sdk(err) from err

    usage = sdk_result.usage
    token_usage = (
        ProviderTokenUsage(
            input=ProviderUsageValue("known", usage.input_tokens),
            output=ProviderUsageValue("known", usage.output_tokens),
            cached_input=ProviderUsageValue("known", usage.cache_read_tokens),
        )
        if usage is not None
        else ProviderTokenUsage()
    )
    return RoleResult(
        text=sdk_result.result or "",
        status=_role_status_from_sdk(str(sdk_result.status)),
        tool_effects=[],
        invocation=ProviderInvocationReceipt(
            provider="cursor",
            model_id=turn.model_id,
            invocation_id=sdk_result.id,
            usage=token_usage,
            outcome=("success" if str(sdk_result.status) == "finished" else "error"),
            cancellation_bound=(
                turn.incident_turn.cancellation_bound
                if turn.incident_turn is not None
                else "local_transport"
            ),
            output_token_limit=(
                turn.incident_turn.output_token_limit
                if turn.incident_turn is not None
                else None
            ),
        ),
    )


def _raise_if_turn_cancelled(role: str, live) -> None:
    if live is not None and live.cancelled:
        raise TurnCancelledForDrain(role)


async def _dispatch_role(turn: RoleTurn, *, provider, credential) -> RoleResult:
    if provider == "cursor":
        return await _run_cursor_role(turn, api_key=credential.token)

    if provider == "claude":
        from cascade.agent.claude_cli import run_claude_role

        return await run_claude_role(turn, token=credential.token)

    if provider == "codex":
        from cascade.agent.codex_cli import run_codex_role

        return await run_codex_role(turn, token=credential.token)

    if provider == "fake":
        from cascade.agent.fake_provider import run_fake_role

        return await run_fake_role(turn)

    raise ProviderNotImplementedError(f"provider {provider!r} dispatch is not implemented yet")


async def run_role(turn: RoleTurn) -> RoleResult:
    provider = parse_provider_id(turn.provider)
    validate_model_id(turn.model_id)
    reject_cloud_runtime(cloud=None)

    # A reconciled terminal action is deliberately not handed to a provider:
    # replaying it could repeat MCP-visible workflow effects.  It also must not
    # depend on a currently installed/authenticated provider to report a
    # completion that durable evidence has already established.
    if turn.recovery is not None and turn.recovery.outcome in {"completed", "blocked"}:
        report = report_provider_recovery(
            turn.recovery, provider=provider, status="not_launched"
        )
        return RoleResult(
            text="",
            status="finished" if report.outcome == "completed" else "error",
            recovery=report,
        )

    status = probe_provider(provider)
    if not status.installed:
        raise ProviderNotInstalledError(
            f"provider {provider!r} is not installed on this machine"
        )

    credential = resolve_credential(provider)
    if credential is None:
        raise ProviderNotAuthenticatedError(
            f"no credential configured for provider {provider!r}"
        )

    with register_turn(
        turn.role, review_id=turn.review_id, integration_feature_id=turn.integration_feature_id,
    ) as live:
        admission = admit_provider_turn(turn, provider=provider)
        try:
            provider_stage = begin_provider_stage()
            try:
                result = await _dispatch_role(turn, provider=provider, credential=credential)
            finally:
                settle_provider_stage(provider_stage)
        except asyncio.CancelledError:
            if admission is not None:
                settle_provider_turn(admission, outcome="interrupted")
            _raise_if_turn_cancelled(turn.role, live)
            raise
        except Exception as exc:
            if admission is not None:
                interrupted = isinstance(exc, ProviderCliTimeoutError)
                not_started = isinstance(
                    exc, (CursorAgentError, ProviderToolHostError)
                ) or (isinstance(exc, ProviderCliError) and not interrupted)
                failure_class = (
                    "transient"
                    if getattr(exc, "retryable", False) is True
                    else None
                )
                settle_provider_turn(
                    admission,
                    outcome=(
                        "interrupted"
                        if interrupted
                        else "error"
                        if not_started
                        else "unknown"
                    ),
                    failure_class=failure_class,
                    provider_started=not not_started,
                )
            _raise_if_turn_cancelled(turn.role, live)
            raise
        if live is not None and live.cancelled:
            if admission is not None:
                settle_provider_turn(admission, outcome="interrupted")
            _raise_if_turn_cancelled(turn.role, live)
        if admission is not None:
            receipt = settle_provider_turn(
                admission,
                result=result,
                outcome="success" if result.status == "finished" else "error",
            )
            result = with_invocation(result, receipt)
        if turn.recovery is None:
            return result
        report = report_provider_recovery(
            turn.recovery, provider=provider, status=result.status
        )
        return RoleResult(
            text=result.text,
            status=result.status,
            tool_effects=result.tool_effects,
            recovery=report,
            invocation=result.invocation,
        )
