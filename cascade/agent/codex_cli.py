"""OpenAI Codex CLI one-shot adapter (task_074).

Non-interactive turns use ``codex exec`` (feat_015). Prompt is sent on stdin via the
documented ``-`` prompt sentinel. MCP servers are supplied as per-turn ``-c`` overrides
so the operator's ``CODEX_HOME`` remains available for CLI-session authentication.
When ``codex exec --help`` does not document configuration overrides or ``codex mcp
--help`` does not mention MCP, guarded turns fail closed with ``ProviderToolHostError``.
"""

from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime, timezone

from cascade.agent.cli_common import (
    assert_codex_non_interactive,
    codex_mcp_config_overrides,
    codex_help_supports_turn,
    mcp_servers_from_turn_tools,
    read_cli_help,
    require_planning_mcp_tools,
    run_subprocess_turn,
    turn_needs_mcp_tools,
)
from cascade.agent.errors import ProviderCliError, ProviderToolHostError
from cascade.agent.turn_registry import current_review
from cascade.agent.types import RoleResult, RoleTurn
from cascade.board_changes import board_changed

CODEX_BINARY = "codex"
CODEX_MAX_INPUT_CHARS = 1_048_576


async def _codex_exec_help() -> str:
    return await read_cli_help(CODEX_BINARY, "exec")


async def _codex_mcp_help() -> str:
    return await read_cli_help(CODEX_BINARY, "mcp")


def build_codex_argv(
    turn: RoleTurn,
    *,
    exec_help: str,
) -> list[str]:
    exec_ok, _mcp_ok = codex_help_supports_turn(exec_help=exec_help, mcp_help=exec_help)
    if not exec_ok:
        raise ProviderCliError(
            f"{CODEX_BINARY} exec --help does not document inline configuration overrides"
        )

    argv: list[str] = [
        CODEX_BINARY,
        "exec",
        "--color",
        "never",
        "--config",
        'approval_policy="never"',
    ]
    if (turn.role == "swe" or turn.review_id or turn.integration_feature_id) and "--json" in exec_help:
        argv.append("--json")
    if turn.permission_mode == "yolo":
        argv.append("--dangerously-bypass-approvals-and-sandbox")
    # A Lead resolving an admitted conflict needs the same checkout access
    # as an SWE. Ordinary planning turns retain the provider default.
    repairing = turn.role == "feature_lead" and turn.repair_action_id
    if (turn.role == "swe" or repairing) and turn.permission_mode != "yolo":
        argv.extend(["--config", 'sandbox_mode="workspace-write"'])
    if turn.model_id.strip():
        argv.extend(["--model", turn.model_id])
    if turn.flex_mode is True:
        argv.extend(["--config", 'service_tier="flex"'])
    if turn.reasoning_level:
        argv.extend(["--config", f'model_reasoning_effort="{turn.reasoning_level}"'])
    servers = mcp_servers_from_turn_tools(turn.tools)
    if servers:
        if "--ignore-user-config" in exec_help:
            argv.append("--ignore-user-config")
        if turn.role == "swe" and "cascade_task" in servers:
            # A supervised validation can outlive the default MCP call timeout.
            argv.extend(["--config", "mcp_servers.cascade_task.tool_timeout_sec=900"])
        for override in codex_mcp_config_overrides(servers):
            argv.extend(["--config", override])
    # Boss turns may still use a minimal scratch directory rather than a Git
    # checkout. Keep compatibility with Codex releases that require this flag.
    if "--skip-git-repo-check" in exec_help:
        argv.append("--skip-git-repo-check")
    argv.append("-")
    assert_codex_non_interactive(argv)
    return argv


# Match test invocations at a command boundary, including shell-wrapped CLI
# commands. A mention in a file name, search argument or tool output is not proof.
_TEST_COMMAND = re.compile(
    r"""(?:^|&&|[;\n]|\s-[lc]*c\s+['"])\s*(?:[\w]+=[^\s]+\s+)*(?:[\w./-]+/)?"""
    r"""(?:pytest|python[\d.]*\s+-m\s+(?:pytest|unittest)|(?:npm|pnpm|yarn|cargo|go)\s+test)(?=\s|['"]|$)"""
)


async def _read_events(reader: asyncio.StreamReader) -> bytes:
    """Keep the last reply and tool counts. Never copy command output into the ledger."""
    from cascade.workspace.in_flight_turn_watchdog import current_tool_activity

    review = current_review()
    tests: set[str] = set()
    activity = current_tool_activity()
    if activity is not None:
        activity.update(tool_reporting=True, completed_tool_calls=0)
    reply = error = ""
    pending = bytearray()
    # A single result can exceed asyncio's default line limit.
    while True:
        chunk = await reader.read(65536)
        lines = (chunk or b"\n").split(b"\n")
        pending.extend(lines[0])
        if len(lines) == 1:
            continue
        lines[0] = pending
        pending = bytearray(lines.pop())
        for line in lines:
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(event, dict):
                continue
            if event.get("type") == "turn.completed":
                error = ""
            if event.get("type") in {"error", "turn.failed"}:
                detail = event.get("error")
                error = str(event.get("message") or (detail.get("message") if isinstance(detail, dict) else detail) or "")
            item = event.get("item")
            if not isinstance(item, dict):
                continue
            kind = item.get("type")
            if review and review.review_activity and kind == "command_execution" and isinstance(item.get("id"), str):
                key = item["id"]
                if event.get("type") == "item.started" and _TEST_COMMAND.search(str(item.get("command"))):
                    tests.add(key)
                elif event.get("type") == "item.completed":
                    tests.discard(key)
                # Parallel suites share a clock until the last one finishes.
                if bool(tests) != bool(review.review_activity.get("tests_started_at")):
                    start = datetime.now(timezone.utc).isoformat() if tests else None
                    review.review_activity = {**review.review_activity, "tests_started_at": start}
                    board_changed()
            if event.get("type") != "item.completed":
                continue
            if kind == "agent_message":
                reply = str(item.get("text") or "")
            elif activity is not None and kind in {
                "command_execution", "mcp_tool_call", "file_change", "web_search", "custom_tool_call",
            }:
                activity["completed_tool_calls"] = activity.get("completed_tool_calls", 0) + 1
                activity["last_tool_at"] = datetime.now(timezone.utc).isoformat()
        if not chunk:
            return (error or reply).encode()


async def run_codex_role(turn: RoleTurn, *, token: str) -> RoleResult:
    if len(turn.prompt) > CODEX_MAX_INPUT_CHARS:
        return RoleResult(
            text=(
                f"input_too_large: Codex input is {len(turn.prompt)} characters; "
                f"the provider limit is {CODEX_MAX_INPUT_CHARS}. Reduce the inline "
                "context before retrying."
            ),
            status="error",
        )
    require_planning_mcp_tools(turn)
    exec_help = await _codex_exec_help()
    mcp_help = await _codex_mcp_help()
    exec_ok, mcp_ok = codex_help_supports_turn(exec_help=exec_help, mcp_help=mcp_help)

    servers = mcp_servers_from_turn_tools(turn.tools)
    if turn_needs_mcp_tools(turn):
        if not servers:
            raise ProviderToolHostError("planning or SWE turn requires MCP tools but none were supplied")
        if not (exec_ok and mcp_ok):
            raise ProviderToolHostError(
                f"{CODEX_BINARY} cannot load Cascade MCP in non-interactive exec mode "
                "(fail closed; confirm `codex exec --help` and `codex mcp --help` on your machine)"
            )

    argv = build_codex_argv(turn, exec_help=exec_help)
    env = {"OPENAI_API_KEY": token}
    return await run_subprocess_turn(
        argv=argv, cwd=turn.cwd, prompt=turn.prompt, env=env,
        stream=_read_events if "--json" in argv else None,
    )
