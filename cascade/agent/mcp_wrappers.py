"""MCP stdio server config and guarded Cascade tool dispatch for planning turns."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from cascade.agent.mcp_project_context import project_context_payload, stdio_server
from typing import Any, Literal

from cursor_sdk import CustomTool, CustomToolContext

from cascade.agent.planning_sandbox import PlanningSandbox
from cascade.agent.types import ToolEffect
from cascade.board.serde import work_doc_from_dict
from cascade.watchdog.dispatch import dispatch_feature, dispatch_task
from cascade.watchdog.types import DispatchResult

MCP_SERVER_NAME = "cascade"

PlanningToolTier = Literal["epic", "feature", "boss"]


@dataclass
class ToolEffectCollector:
    effects: list[ToolEffect] = field(default_factory=list)

    def record(self, tool: str, result: object) -> None:
        self.effects.append(ToolEffect(tool=tool, summary=_summarize_result(result)))


def _planning_tool_names(sandbox: PlanningSandbox) -> list[str]:
    if sandbox.tier == "epic":
        from cascade.epic.wiring import load_epic_tools

        load_epic_tools()
        names = _epic_tool_names()
        if sandbox.role in ("epic_manager", "epic_architect"):
            names.add("sign_off_plan")
        else:
            names -= {"read_dependency_manifest", "write_dependency_manifest", "run_dependency_check"}
        if sandbox.role != "epic_architect":
            names.discard("publish_architecture_review")
        return sorted(names | {"publish_operator_request"})
    if sandbox.tier == "feature":
        from cascade.feature.wiring import load_feature_tools

        load_feature_tools()
        names = _feature_tool_names()
        if sandbox.role == "feature_lead" and sandbox.repair_action_id:
            names.add("report_repair_progress")
        if sandbox.role != "feature_architect":
            names.discard("publish_architecture_review")
            names.discard("review_task")
        return sorted(names | {"publish_operator_request"})
    return sorted(_BOSS_TOOL_NAMES)


def build_planning_custom_tools(
    sandbox: PlanningSandbox,
    collector: ToolEffectCollector,
) -> dict[str, CustomTool]:
    """Return SDK ``local.custom_tools`` for Cursor planning turns."""

    tier = sandbox.tier
    tool_names = _planning_tool_names(sandbox)
    schemas = {**_EPIC_TOOL_SCHEMAS, **_FEATURE_TOOL_SCHEMAS, **_BOSS_TOOL_SCHEMAS}
    from cascade.epic.dependency_declaration import manifest_schema
    from cascade.epic.dependency_review_acquisition import review_request_schema

    schemas["write_dependency_manifest"] = {
        **schemas["write_dependency_manifest"],
        "properties": {
            "manifest": manifest_schema(),
            "review_request": review_request_schema(),
            "expected_revision": {"type": "integer", "minimum": 0},
        },
    }
    tools: dict[str, CustomTool] = {}

    for name in tool_names:
        schema = schemas.get(name, {"type": "object", "properties": {}})

        def _execute(
            args: Mapping[str, Any],
            _ctx: CustomToolContext,
            *,
            tool_name: str = name,
        ) -> object:
            return dispatch_planning_tool(
                tier,
                tool_name,
                dict(args),
                scope_id=sandbox.scope_id,
                repo_root=sandbox.repo_root,
                collector=collector,
                role=sandbox.role,
                repair_action_id=sandbox.repair_action_id,
            )

        tools[name] = CustomTool(
            description=_planning_tool_description(tier, name),
            input_schema=schema,
            execute=_execute,
        )
    return tools


def build_planning_mcp_servers(
    sandbox: PlanningSandbox,
    *,
    config_path: Path | None = None,
) -> dict[str, Mapping[str, Any]]:
    """Return SDK ``mcp_servers`` mapping for one planning turn (CLI providers)."""

    tool_names = _planning_tool_names(sandbox)

    cfg_path = config_path or (sandbox.scratch_dir / ".cascade_mcp.json")
    from cascade.board.context import get_project_context

    project = get_project_context()
    cfg_path.write_text(
        json.dumps(
            {
                "tier": sandbox.tier,
                "scope_id": sandbox.scope_id,
                "repo_root": str(sandbox.repo_root),
                "project_context": project_context_payload(),
                "architecture_destination": (
                    project.architecture_destination if project is not None else None
                ),
                "tool_names": tool_names,
                "role": sandbox.role,
                "repair_action_id": sandbox.repair_action_id,
            }
        ),
        encoding="utf-8",
    )

    return {
        MCP_SERVER_NAME: stdio_server(
            "cascade.agent.mcp_stdio", sandbox.repo_root,
            CASCADE_MCP_CONFIG=str(cfg_path),
            CASCADE_MCP_EFFECTS=str(sandbox.scratch_dir / ".cascade_effects.jsonl"),
        )
    }


def _normalize_planning_tool_args(
    tier: PlanningToolTier,
    name: str,
    args: dict[str, Any],
    *,
    scope_id: str | None,
    repo: Path,
) -> dict[str, Any]:
    """Coerce MCP/LLM JSON into types graph tools expect."""

    normalized = dict(args)
    if name == "write_doc":
        doc_payload = normalized.get("doc")
        if doc_payload is None and "body" in normalized and "meta" in normalized:
            doc_payload = {
                "meta": normalized.pop("meta"),
                "body": normalized.pop("body"),
                "sha": normalized.pop("sha", None),
            }
        if doc_payload is None:
            raise ValueError("write_doc requires a doc object")
        hint = scope_id if tier == "epic" else (scope_id if tier == "feature" else None)
        normalized["doc"] = work_doc_from_dict(
            doc_payload,
            root=repo,
            work_id_hint=hint if isinstance(hint, str) else None,
        )
    if name == "record_decision" and "text" in normalized and "choice" not in normalized:
        text = str(normalized.pop("text"))
        normalized.setdefault("choice", text)
        normalized.setdefault("rationale", text)
        normalized.setdefault("honors", "")
    return normalized


def dispatch_planning_tool(
    tier: PlanningToolTier,
    name: str,
    args: dict[str, Any],
    *,
    scope_id: str | None,
    repo_root: Path,
    collector: ToolEffectCollector,
    role: str | None = None,
    repair_action_id: str | None = None,
) -> object:
    """Invoke a guarded Cascade tool (same entrypoints graphs use)."""

    repo = Path(repo_root).resolve()
    if name in {"message_team", "supervise_child"}:
        allowed = {"recipient_id", "body", "request_id"} if name == "message_team" else {"child_id", "action"}
        if set(args) - allowed:
            raise PermissionError("team controls do not accept caller scope overrides")
    if name == "mint_task" and ("repair_request_id" in args or "repair_verifier" in args):
        if tier != "feature" or role not in {"feature_lead", "feature_architect"} or not scope_id:
            raise PermissionError("owning Feature planning role required for repair assignment")
        if set(args) - {"title", "depends_on", "skills", "body", "body_stub", "repair_request_id", "repair_verifier"}:
            raise PermissionError("repair assignment does not accept caller scope overrides")
    if name == "publish_review_resolution":
        roles = {"epic": {"epic_manager", "epic_architect"},
                 "feature": {"feature_lead", "feature_architect"}}
        if role not in roles.get(tier, set()) or not scope_id:
            raise PermissionError("owning planning role required for review resolution")
        if set(args) - {"action_id", "authorized_paths"}:
            raise PermissionError("review resolution does not accept caller scope overrides")
    if tier in ("epic", "feature") and name in ("dispatch_feature", "dispatch_task"):
        raise ValueError(f"{name} is not available during {tier} planning turns")
    tool_args = _normalize_planning_tool_args(
        tier, name, dict(args), scope_id=scope_id, repo=repo
    )
    if tier == "epic" and name in (
        "reply_comment",
        "record_impact_decision",
        "apply_impact_disposition",
        "sign_off_corrective_plan",
    ) and role in (
        "epic_manager", "epic_architect"
    ):
        tool_args["author"] = role
    if name == "publish_operator_request":
        roles = {"epic": {"epic_manager", "epic_architect"},
                 "feature": {"feature_lead", "feature_architect"}}
        if role not in roles.get(tier, set()) or not scope_id:
            raise PermissionError("owning planning role required for operator requests")
        fields = {"action_id", "generation", "presentation"}
        if set(tool_args) - fields:
            raise PermissionError("operator requests do not accept authority overrides")
        if set(tool_args) != fields:
            raise ValueError("operator requests require only action_id, generation and presentation")
        from cascade.workspace.operator_decisions import publish_operator_request

        result = publish_operator_request(**tool_args, owner_id=scope_id, role=role, root=repo)
    elif name == "report_audit_investigation":
        allowed_roles = {"epic": {"epic_manager", "epic_architect"},
                         "feature": {"feature_lead", "feature_architect"}}
        if role not in allowed_roles.get(tier, set()) or not scope_id:
            raise PermissionError("owning planning role required for audit reports")
        if set(tool_args) - {"case_id", "finding", "outcome", "evidence", "references"}:
            raise PermissionError("audit reports do not accept owner or root overrides")
        from cascade.watchdog.audit_investigation import report_audit_investigation
        result = report_audit_investigation(
            **tool_args, root=repo, **{f"{tier}_id": scope_id},
        )
    elif name == "report_repair_progress":
        if tier != "feature" or role != "feature_lead" or not scope_id or not repair_action_id:
            raise PermissionError("Requires the current Feature Lead conflict repair")
        if set(tool_args) - {"stage", "additional_paths", "reason"}:
            raise PermissionError("Repair identity is supplied by the controller")
        from cascade.feature.review_recovery import report_repair_progress

        result = report_repair_progress(scope_id, repair_action_id, root=repo, **tool_args)
    elif name == "publish_architecture_review":
        expected_role = {
            "epic": "epic_architect", "feature": "feature_architect"
        }.get(tier)
        if role != expected_role or not scope_id:
            raise PermissionError("owning architecture planning role required")
        allowed = {"proposal", "expected_plan_revision", "expected_generation"}
        if set(tool_args) != allowed:
            raise ValueError(
                "architecture publication requires exactly its declared arguments; "
                "actor, owner, scope, and repository overrides are denied"
            )
        from cascade.workspace.architecture_publication import publish_architecture_review
        result = publish_architecture_review(
            **tool_args, actor=role, work_id=scope_id, root=repo,
        )
    elif name == "run_dependency_check":
        if tier != "epic" or role not in ("epic_manager", "epic_architect") or not scope_id:
            raise PermissionError("owning Epic planning role required")
        if tool_args:
            raise ValueError("run_dependency_check accepts no arguments or scope overrides")
        from cascade.epic.dependency_checks import run_dependency_check
        result = run_dependency_check(epic_id=scope_id, root=repo)
    elif name in {"read_dependency_manifest", "write_dependency_manifest"}:
        if tier != "epic" or role not in ("epic_manager", "epic_architect") or not scope_id:
            raise PermissionError("owning Epic planning role required")
        allowed = set() if name == "read_dependency_manifest" else {"manifest", "expected_revision"}
        if not allowed <= set(tool_args) or set(tool_args) - allowed - ({"review_request"} if allowed else set()):
            raise ValueError("manifest tool requires exactly its declared arguments; scope overrides denied")
        from cascade.epic import dependency_manifest_authoring as authoring
        result = getattr(authoring, name)(**tool_args, epic_id=scope_id, root=repo)
    elif tier == "epic" and name == "sign_off_plan":
        from cascade.epic.planning_signoffs import sign_off_epic_plan

        if role not in ("epic_manager", "epic_architect") or not scope_id:
            raise PermissionError("epic planning role is required to sign off")
        revision = tool_args.get("plan_revision")
        if not isinstance(revision, str) or not revision:
            raise ValueError("sign_off_plan requires plan_revision")
        result = sign_off_epic_plan(
            scope_id, role, revision, root=repo, actor=role
        )
    elif tier == "epic":
        if not scope_id:
            raise ValueError("epic tier requires scope_id")
        from cascade.epic.guard import EpicToolDenied
        from cascade.epic.wiring import load_epic_tools
        from cascade.epic.graph import invoke_tool

        load_epic_tools()
        try:
            result = invoke_tool(scope_id, name, tool_args, root=repo)
        except EpicToolDenied:
            if name != "read_doc":
                raise
            raise PermissionError("content_access_denied") from None
    elif tier == "feature":
        if not scope_id:
            raise ValueError("feature tier requires scope_id")
        from cascade.feature.guard import FeatureToolDenied
        from cascade.feature.wiring import load_feature_tools
        from cascade.feature.graph import invoke_tool

        load_feature_tools()
        try:
            result = invoke_tool(scope_id, name, tool_args, root=repo)
        except FeatureToolDenied:
            if name != "read_doc":
                raise
            raise PermissionError("content_access_denied") from None
    else:
        result = _invoke_boss_tool(name, tool_args, root=repo)

    collector.record(name, result)
    _append_effect_file(repo, name, result)
    return result


def _invoke_boss_tool(name: str, args: dict[str, Any], *, root: Path) -> object:
    if name == "dispatch_feature":
        work_id = args.get("work_id") or args.get("id")
        if not isinstance(work_id, str) or not work_id:
            raise ValueError("dispatch_feature requires work_id")
        return dispatch_feature(work_id, "boss", root=root)
    if name == "dispatch_task":
        work_id = args.get("work_id") or args.get("id")
        if not isinstance(work_id, str) or not work_id:
            raise ValueError("dispatch_task requires work_id")
        return dispatch_task(work_id, "boss", root=root)
    if name == "get_boss_view":
        from cascade.boss.view import compute_boss_view

        return compute_boss_view(root=root)
    raise KeyError(name)


def merge_tool_effects_from_file(
    path: Path,
    *,
    base: list[ToolEffect] | None = None,
) -> list[ToolEffect]:
    """Read effects appended by the stdio MCP child process."""

    effects = list(base or [])
    if not path.is_file():
        return effects
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        effects.append(
            ToolEffect(tool=str(payload["tool"]), summary=str(payload.get("summary", "")))
        )
    return effects


def mcp_tool_catalog(
    tier: PlanningToolTier, tool_names: list[str]
) -> list[dict[str, Any]]:
    schemas = {**_EPIC_TOOL_SCHEMAS, **_FEATURE_TOOL_SCHEMAS, **_BOSS_TOOL_SCHEMAS}
    from cascade.epic.dependency_declaration import manifest_schema
    from cascade.epic.dependency_review_acquisition import review_request_schema

    schemas["write_dependency_manifest"] = {
        **schemas["write_dependency_manifest"],
        "properties": {
            "manifest": manifest_schema(),
            "review_request": review_request_schema(),
            "expected_revision": {"type": "integer", "minimum": 0},
        },
    }
    tools: list[dict[str, Any]] = []
    for name in tool_names:
        schema = schemas.get(name, {"type": "object", "properties": {}})
        tools.append(
            {
                "name": name,
                "description": _planning_tool_description(tier, name),
                "inputSchema": schema,
            }
        )
    return tools


def _planning_tool_description(tier: PlanningToolTier, name: str) -> str:
    if name == "report_repair_progress":
        return ("Record the current merge repair stage. Supply additional_paths and a reason "
                "to include related files immediately. For a blocker, explain the next step "
                "in reason without secrets or raw logs.")
    if name == "mint_task":
        return (
            "Create a child Task. Give the SWE a clear Markdown assignment in body. "
            "Include observable outcomes and proportionate verification guidance. "
            "Title, parent, dependencies and skills are supplied separately."
        )
    if name == "revise_task":
        return (
            "Replace a direct child's full Markdown body, including during active review "
            "between coding turns. Preserve useful context. Answer a pending failure "
            "with review_task after clarification."
        )
    if name == "review_task":
        return (
            "Answer a TaskReviewRequested event. Inspect the proposed change against the task. "
            "Accept a validated result or request changes with all material findings. "
            "For verification awaiting another Task, use wait_for_correction with its "
            "correction_task_id and feedback describing the recheck after integration. At the "
            "revision limit request_changes replaces the Task. If offered, focused_revision "
            "keeps a converging change with the same SWE for one final correction. "
            "For a replacement, accept or replan the same Task with a new approach."
        )
    if name in {"supersede_feature", "supersede_task"}:
        return "Retire an unstarted direct child using a current, authenticated supersession decision. Omit the decision identifiers to get the evidence reference for operator review."
    if name == "publish_operator_request":
        return (
            "Ask the operator for a decision on your original action and material generation. "
            "Supply presentation with objective, affected_ids, opaque evidence_ref, decision, "
            "choices (id, label, consequence), text_limit in UTF-8 bytes (0 disables text), "
            "and optional recommendation (choice_id, rationale)."
        )
    if name == "publish_architecture_review":
        return (
            "Publish the exact committed architecture proposal for this plan. "
            "Use the planning work ID in design.reference.owning_work for a local "
            "review. Preserve the pinned contract's C4 owners. An ancestor design "
            "requests an amendment requiring a single owner across all artifacts. "
            "Diagram changes return a durable pending operation "
            "while bounded rendering completes; repeat the identical call to discover "
            "the ready, routed, superseded, or failed result."
        )
    if name == "read_dependency_manifest":
        return "Read the owned dependency declaration, exact authoring schema, observed local executor identity and revision. Call this first when a declaration is missing."
    if name == "write_dependency_manifest":
        return "Persist the owning Epic dependency declaration using every field in the supplied schema and the revision from read_dependency_manifest. Declare real prerequisites or explicitly assess none_required=true. Verification is automatic; installation still requires separate human approval."
    if name == "report_audit_investigation":
        return (
            "Record findings and evidence for an audit case assigned to your team. "
            "Investigate logs and current state, use owned tools or mint repair work, "
            "then report investigating, waiting, repair_requested, or reported_fixed. "
            "A reported fix is not verified completion; cite concrete checks and repair references."
        )
    if name == "run_dependency_check":
        return (
            "Verify this Epic's declared dependencies using bounded recipes. Existing "
            "installations need no approval. Missing dependencies are installed only "
            "with current human installation approval, then verified automatically. "
            "Returns current failures and readiness; accepts no command or scope overrides."
        )
    if tier == "epic" and name == "mint_feature":
        return (
            "Create a backlog feature. Cascade rechecks the owning epic's current "
            "authoritative dependencies at this action boundary; dependency_unmet "
            "and dependency_status_unavailable are distinct refusals. A "
            "content_access_denied spec read does not establish either result."
        )
    if tier == "feature" and name == "escalate_comment_to_epic":
        return (
            "Escalate one originating feature-comment thread to the owning Epic "
            "Team for impact triage. Replays return the original accountable "
            "handoff instead of starting another Epic turn."
        )
    if tier == "epic" and name == "record_impact_decision":
        return (
            "Classify and record one delivered feature change-request handoff, "
            "capture accepted sibling and architecture-lineage evidence, then "
            "relay the Epic disposition in its original open comment thread."
        )
    if tier == "epic" and name == "apply_impact_disposition":
        return (
            "Apply a recorded corrective-feature or human-blocker disposition. "
            "Corrective work is minted in backlog with accepted-work dependencies; "
            "a blocker leaves work unchanged and requests a visible human decision."
        )
    if tier == "epic" and name == "sign_off_corrective_plan":
        return "Sign off the current revision of a separately approved corrective plan."
    return f"Cascade {tier} tool {name}"


def _epic_tool_names() -> set[str]:
    from cascade.epic.registry import epic_tools

    return set(epic_tools())


def _feature_tool_names() -> set[str]:
    from cascade.feature.registry import feature_tools

    return set(feature_tools())


_BOSS_TOOL_NAMES = frozenset({"dispatch_feature", "dispatch_task", "get_boss_view"})

_SUPERSESSION_SCHEMA = {
    "type": "object",
    "required": ["child_id", "parent_revision", "reason"],
    "additionalProperties": False,
    "properties": {
        key: {"type": "string"}
        for key in (
            "child_id", "parent_revision", "reason", "action_id", "decision_ref",
            "replacement_id", "replacement_revision", "accepted_delivery",
        )
    },
}

_EPIC_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "supersede_feature": _SUPERSESSION_SCHEMA,
    "publish_operator_request": {
        "type": "object",
        "properties": {
            "action_id": {"type": "string"}, "generation": {"type": "string"},
            "presentation": {"type": "object"},
        },
        "required": ["action_id", "generation", "presentation"],
        "additionalProperties": False,
    },
    "publish_architecture_review": {
        "type": "object",
        "properties": {
            "proposal": {"type": "object"},
            "expected_plan_revision": {
                "type": "string", "pattern": "^(?:[0-9a-f]{40}|[0-9a-f]{64})$"
            },
            "expected_generation": {
                "anyOf": [{"type": "integer", "minimum": 1}, {"type": "null"}]
            },
        },
        "required": ["proposal", "expected_plan_revision", "expected_generation"],
        "additionalProperties": False,
    },
    "read_architecture_amendments": {
        "type": "object", "properties": {}, "additionalProperties": False,
    },
    "read_historical_evidence": {
        "type": "object",
        "properties": {
            "work_id": {"type": "string"},
            "evidence_scope": {"type": "array", "items": {
                "type": "string", "enum": ["work_record", "git", "review"]},
                "minItems": 1, "uniqueItems": True},
        },
        "required": ["work_id", "evidence_scope"],
        "additionalProperties": False,
    },
    "report_audit_investigation": {"type": "object", "properties": {
        "case_id": {"type": "string"}, "finding": {"type": "string"},
        "outcome": {"type": "string", "enum": ["investigating", "waiting", "repair_requested", "reported_fixed"]},
        "evidence": {"type": "object"},
        "references": {"type": "array", "items": {"type": "string"}},
    }, "required": ["case_id", "finding", "outcome"], "additionalProperties": False},
    "message_team": {"type": "object", "properties": {
        "recipient_id": {"type": "string"}, "body": {"type": "string"},
        "request_id": {"type": "string"}}, "required": ["recipient_id", "body", "request_id"]},
    "supervise_child": {"type": "object", "properties": {
        "child_id": {"type": "string"}, "action": {"type": "string", "enum": ["inspect", "recover"]}},
        "required": ["child_id"]},
    "read_dependency_manifest": {"type": "object", "properties": {}, "additionalProperties": False},
    "run_dependency_check": {"type": "object", "properties": {}, "additionalProperties": False},
    "write_dependency_manifest": {
        "type": "object", "properties": {
            "manifest": {"type": "object"},
            "expected_revision": {"type": "integer", "minimum": 0},
        }, "required": ["manifest", "expected_revision"], "additionalProperties": False,
    },
    "refresh_dependency_status": {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    },
    "publish_review_resolution": {
        "type": "object",
        "properties": {"action_id": {"type": "string"}, "authorized_paths": {"type": "array", "items": {"type": "string"}}},
        "required": ["action_id"],
    },
    "retry_integration_branch_update": {
        "type": "object",
        "properties": {"action_id": {"type": "string"}},
        "required": ["action_id"],
    },
    "sign_off_plan": {
        "type": "object",
        "properties": {"plan_revision": {"type": "string"}},
        "required": ["plan_revision"],
    },
    "read_comment": {
        "type": "object",
        "properties": {"comment_id": {"type": "string"}},
        "required": ["comment_id"],
    },
    "mint_feature": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "depends_on": {"type": "array", "items": {"type": "string"}},
            "body_stub": {"type": "string"},
        },
        "required": ["title"],
    },
    "list_children": {"type": "object", "properties": {}},
    "record_decision": {
        "type": "object",
        "properties": {
            "section": {"type": "string"},
            "choice": {"type": "string"},
            "rationale": {"type": "string"},
            "honors": {"type": "string"},
            "author": {"type": "string"},
        },
        "required": ["section", "choice", "rationale", "honors"],
    },
    "record_impact_decision": {
        "type": "object",
        "properties": {
            "handoff_id": {"type": "string"},
            "materiality": {
                "type": "string",
                "enum": ["material", "non_material"],
            },
            "impact_reasons": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "feature_plan",
                        "epic_constraint",
                        "sibling_work",
                        "accepted_work",
                        "architecture",
                        "sequencing",
                    ],
                },
            },
            "disposition": {
                "type": "string",
                "enum": [
                    "open_work_amendment",
                    "contract_amendment",
                    "corrective_feature",
                    "human_blocker",
                ],
            },
            "outcome": {"type": "string"},
            "affected_work_ids": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": [
            "handoff_id",
            "materiality",
            "impact_reasons",
            "disposition",
            "outcome",
        ],
        "additionalProperties": False,
    },
    "apply_impact_disposition": {
        "type": "object",
        "properties": {
            "decision_id": {"type": "string"},
            "title": {"type": "string"},
            "plan": {"type": "string"},
            "requested_human_action": {"type": "string"},
        },
        "required": ["decision_id"],
        "additionalProperties": False,
    },
    "sign_off_corrective_plan": {
        "type": "object",
        "properties": {
            "decision_id": {"type": "string"},
            "plan_revision": {"type": "string"},
        },
        "required": ["decision_id", "plan_revision"],
        "additionalProperties": False,
    },
    "read_doc": {
        "type": "object",
        "properties": {"work_id": {"type": "string"}},
        "required": ["work_id"],
    },
    "write_doc": {
        "type": "object",
        "properties": {
            "doc": {
                "type": "object",
                "properties": {
                    "meta": {"type": "object"},
                    "body": {"type": "string"},
                    "sha": {"type": "string"},
                },
                "required": ["meta", "body"],
            }
        },
        "required": ["doc"],
    },
    "reply_comment": {
        "type": "object",
        "properties": {
            "comment_id": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["comment_id", "body"],
    },
    "resolve_amendment": {
        "type": "object",
        "properties": {
            "amd_id": {"type": "string"},
            "decision": {"type": "string", "enum": ["accept", "reject", "revise"]},
            "note": {"type": "string"},
            "revised_text": {"type": "string", "description": "Required for revise."},
        },
        "required": ["amd_id", "decision"],
        "additionalProperties": False,
    },
}

_FEATURE_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "report_repair_progress": {
        "type": "object",
        "properties": {
            "stage": {"type": "string", "enum": ["resolving", "validating", "blocked"]},
            "additional_paths": {"type": "array", "items": {"type": "string"}},
            "reason": {"type": "string"},
        },
        "required": ["stage"],
        "additionalProperties": False,
    },
    "revise_task": {
        "type": "object",
        "properties": {"task_id": {"type": "string"}, "body": {"type": "string"}},
        "required": ["task_id", "body"],
        "additionalProperties": False,
    },
    "review_task": {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "review_id": {"type": "string"},
            "decision": {"type": "string", "enum": [
                "accept", "request_changes", "focused_revision", "replan", "wait_for_correction",
            ]},
            "correction_task_id": {"type": "string", "description": "Unfinished sibling for wait_for_correction."},
            "feedback": {"type": "string"},
        },
        "required": ["task_id", "review_id", "decision"],
        "additionalProperties": False,
    },
    "supersede_task": _SUPERSESSION_SCHEMA,
    "publish_architecture_review": _EPIC_TOOL_SCHEMAS["publish_architecture_review"],
    "refresh_dependency_status": {
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    },
    "mint_task": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "depends_on": {"type": "array", "items": {"type": "string"}},
            "skills": {"type": "array", "items": {"type": "string"}},
            "body": {"type": "string", "description": "Task assignment in free-form Markdown."},
            "body_stub": {"type": "string", "description": "Legacy alias for body."},
            "repair_request_id": {"type": "string", "description": "Admitted repair request identity"},
            "repair_verifier": {"type": "boolean", "description": "Reserve the distinct independent verifier after implementation delivery"},
        },
        "required": ["title"],
    },
    "list_children": {"type": "object", "properties": {}},
    "record_decision": {
        "type": "object",
        "properties": {
            "section": {"type": "string"},
            "choice": {"type": "string"},
            "rationale": {"type": "string"},
            "honors": {"type": "string"},
            "author": {"type": "string"},
        },
        "required": ["section", "choice", "rationale", "honors"],
    },
    "read_doc": {
        "type": "object",
        "properties": {"work_id": {"type": "string"}},
        "required": ["work_id"],
    },
    "write_doc": {
        "type": "object",
        "properties": {
            "doc": {
                "type": "object",
                "properties": {
                    "meta": {"type": "object"},
                    "body": {"type": "string"},
                    "sha": {"type": "string"},
                },
                "required": ["meta", "body"],
            }
        },
        "required": ["doc"],
    },
    "reply_comment": {
        "type": "object",
        "properties": {
            "comment_id": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["comment_id", "body"],
    },
    "escalate_comment_to_epic": {
        "type": "object",
        "properties": {
            "comment_id": {"type": "string"},
            "reason": {"type": "string"},
            "affected_work_ids": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": ["comment_id", "reason"],
        "additionalProperties": False,
    },
    "propose_epic_amendment": {
        "type": "object",
        "properties": {name: {"type": "string"} for name in
                       ("target_file", "section", "proposed_text", "rationale")},
        "required": ["target_file", "section", "proposed_text", "rationale"],
        "additionalProperties": False,
    },
    "ack_amendment": {
        "type": "object", "properties": {"amd_id": {"type": "string"}},
        "required": ["amd_id"], "additionalProperties": False,
    },
}

_BOSS_TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "dispatch_feature": {
        "type": "object",
        "properties": {"work_id": {"type": "string"}},
        "required": ["work_id"],
    },
    "dispatch_task": {
        "type": "object",
        "properties": {"work_id": {"type": "string"}},
        "required": ["work_id"],
    },
    "get_boss_view": {"type": "object", "properties": {}},
}


def _summarize_result(result: object) -> str:
    if isinstance(result, DispatchResult):
        parts = [f"ok={result.ok}"]
        if result.reason:
            parts.append(f"reason={result.reason}")
        return " ".join(parts)
    text = repr(result)
    if len(text) > 240:
        return text[:237] + "..."
    return text


def _append_effect_file(_repo: Path, tool: str, result: object) -> None:
    import os

    effects_path = os.environ.get("CASCADE_MCP_EFFECTS")
    if not effects_path:
        return
    path = Path(effects_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"tool": tool, "summary": _summarize_result(result)}) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
