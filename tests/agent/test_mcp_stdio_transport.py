from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("module", "env_key", "config"),
    [
        (
            "cascade.agent.mcp_stdio",
            "CASCADE_MCP_CONFIG",
            {"tier": "epic", "scope_id": "epic_001", "tool_names": ["read_doc"]},
        ),
        (
            "cascade.task.swe_mcp_stdio",
            "CASCADE_TASK_MCP_CONFIG",
            {"task_id": "task_001", "tool_names": ["report_completion"]},
        ),
    ],
)
def test_stdio_servers_speak_jsonl(
    tmp_path: Path,
    module: str,
    env_key: str,
    config: dict[str, object],
) -> None:
    config_path = tmp_path / "mcp.json"
    config_path.write_text(
        json.dumps({**config, "repo_root": str(tmp_path)}),
        encoding="utf-8",
    )
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    payload = "".join(json.dumps(message) + "\n" for message in messages)
    # Launch from outside the source checkout, as a planning sandbox does, but
    # test this checkout rather than an unrelated editable installation.
    source_root = str(Path(__file__).resolve().parents[2])
    completed = subprocess.run(
        [sys.executable, "-m", module],
        input=payload,
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={**os.environ, env_key: str(config_path), "PYTHONPATH": source_root},
        check=True,
        timeout=10,
    )
    responses = [json.loads(line) for line in completed.stdout.splitlines()]
    assert [response["id"] for response in responses] == [1, 2]
    assert responses[1]["result"]["tools"][0]["name"] == config["tool_names"][0]


def test_mint_skill_assignment_over_stdio(tmp_path: Path) -> None:
    from cascade.agent.mcp_wrappers import ToolEffectCollector, build_planning_custom_tools
    from cascade.agent.planning_sandbox import PlanningSandbox
    from cascade.board.store import read_doc
    from tests.support import add_doc, make_repo

    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", status="active", parent="epic_001")
    config_path = tmp_path / "mint.json"
    config_path.write_text(json.dumps({
        "tier": "feature", "scope_id": "feat_001", "repo_root": str(root),
        "role": "feature_lead", "tool_names": ["mint_task"],
    }))
    skill = "skills/ui-design/SKILL.md"

    def call(method, params, request_id):
        return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}

    def invoke(messages):
        result = subprocess.run(
            [sys.executable, "-m", "cascade.agent.mcp_stdio"],
            input="".join(json.dumps(message) + "\n" for message in messages),
            cwd=tmp_path, text=True, capture_output=True, check=True, timeout=30,
            env={**os.environ, "CASCADE_MCP_CONFIG": str(config_path),
                 "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
        )
        return [json.loads(line)["result"] for line in result.stdout.splitlines()]

    catalog, first = invoke([
        call("tools/list", {}, 1),
        call("tools/call", {"name": "mint_task", "arguments": {
            "title": "Implement UI", "skills": [skill, skill], "body": "Show a refresh action.",
        }}, 2),
    ])
    schema = catalog["tools"][0]["inputSchema"]
    assert schema["properties"]["skills"] == {"type": "array", "items": {"type": "string"}}
    assert "skills" not in schema["required"]
    assert not first.get("isError"), first
    task_id = json.loads(first["content"][0]["text"])
    custom = build_planning_custom_tools(PlanningSandbox(
        scratch_dir=tmp_path, repo_root=root, tier="feature", scope_id="feat_001",
        role="feature_lead", workspace_dir=root,
    ), ToolEffectCollector())["mint_task"]
    assert custom.input_schema == schema
    assert "Show a refresh action." in read_doc(task_id, root=root).body
    assert "TBD" not in read_doc(task_id, root=root).body
    verifier = custom.execute({"title": "Verify UI independently", "depends_on": [task_id],
                               "skills": [skill]}, None)
    for work_id in (task_id, verifier):
        doc = read_doc(work_id, root=root)
        assert doc.meta.skills == [Path(skill)]
        assert doc.body.split("## Skills\n")[1].split("##")[0].strip() == f"- {skill}"
    assert read_doc(verifier, root=root).meta.depends_on == [task_id]
