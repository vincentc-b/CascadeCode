"""Versioned Structurizr source and semantic identity contract."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from cascade.workspace import C4SourceError, validate_c4_workspace

_REPOSITORY_ROOT = Path(__file__).parents[2]
_VERSIONED_WORKSPACE = (
    _REPOSITORY_ROOT
    / "architecture"
    / "target-9f61bc6d6f8ae8cb7d196c8b327650d5"
)


def test_versioned_workspace_uses_semantics_not_labels_order_or_parallel_edges(
    tmp_path: Path,
) -> None:
    workspace = _copy_workspace(tmp_path)
    manifest_path = workspace / "workspace.contract.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["elements"].reverse()
    manifest["relationships"].reverse()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    model_path = workspace / "model.dsl"
    model = model_path.read_text(encoding="utf-8")
    validates = model.index("validates =")
    exports = model.index("exports =")
    model_path.write_text(
        model[:validates] + model[exports:] + "\n" + model[validates:exports],
        encoding="utf-8",
    )

    contract = validate_c4_workspace(workspace)
    by_dsl_id = {
        item.dsl_identifier: item.semantic_id
        for item in (*contract.elements, *contract.relationships)
    }

    # The two containers intentionally have the same label, and the two edges
    # intentionally share endpoints. Neither label, order, nor endpoint pair is
    # used as identity.
    assert by_dsl_id["supervisor"] != by_dsl_id["structurizr_cli"]
    assert by_dsl_id["validates"] != by_dsl_id["exports"]
    parallel = [
        item
        for item in contract.relationships
        if (item.source, item.destination) == ("supervisor", "structurizr_cli")
    ]
    assert len(parallel) == 2
    assert len(contract.semantic_ids) == len(contract.elements) + len(
        contract.relationships
    )


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("blank_id", "nonempty"),
        ("invalid_id", "valid semantic ID"),
        ("duplicate_id", "duplicate workspace semantic ID"),
        ("missing_property", "exactly one cascade.semanticId"),
        ("duplicate_view", "duplicate view key"),
    ],
)
def test_invalid_semantic_ids_and_view_keys_fail_before_rendering(
    tmp_path: Path, mutation: str, message: str
) -> None:
    workspace = _copy_workspace(tmp_path)
    manifest_path = workspace / "workspace.contract.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if mutation == "blank_id":
        manifest["elements"][0]["semantic_id"] = ""
    elif mutation == "invalid_id":
        manifest["elements"][0]["semantic_id"] = "Element With Spaces"
    elif mutation == "duplicate_id":
        elements = {row["dsl_identifier"]: row for row in manifest["elements"]}
        duplicate = elements["operator"]["semantic_id"]
        elements["cascade"]["semantic_id"] = duplicate
        model = workspace.joinpath("model.dsl").read_text(encoding="utf-8")
        model = model.replace(
            '"cascade.semanticId" "element.system.cascade"',
            f'"cascade.semanticId" "{duplicate}"',
        )
        workspace.joinpath("model.dsl").write_text(model, encoding="utf-8")
    elif mutation == "missing_property":
        model = workspace.joinpath("model.dsl").read_text(encoding="utf-8")
        model = model.replace(
            '        "cascade.semanticId" "element.person.operator"\n', ""
        )
        workspace.joinpath("model.dsl").write_text(model, encoding="utf-8")
    elif mutation == "duplicate_view":
        views = workspace.joinpath("views.dsl").read_text(encoding="utf-8")
        views += '\nsystemLandscape "cascade-landscape" {\n    include *\n}\n'
        workspace.joinpath("views.dsl").write_text(views, encoding="utf-8")

    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(C4SourceError, match=message):
        validate_c4_workspace(workspace)


def test_source_closure_requires_owned_local_non_executable_fragments(
    tmp_path: Path,
) -> None:
    workspace = _copy_workspace(tmp_path)
    workspace.joinpath("workspace.dsl").write_text(
        '!include "https://example.test/model.dsl"\n', encoding="utf-8"
    )

    with pytest.raises(C4SourceError, match="remote C4 references are forbidden"):
        validate_c4_workspace(workspace)


def test_dynamic_occurrences_fail_with_visible_identity_guidance(
    tmp_path: Path,
) -> None:
    workspace = _copy_workspace(tmp_path)
    views = workspace.joinpath("views.dsl").read_text(encoding="utf-8")
    views += '\ndynamic cascade "request-flow" {\n    operator -> cascade "Uses"\n}\n'
    workspace.joinpath("views.dsl").write_text(views, encoding="utf-8")

    with pytest.raises(C4SourceError, match="dynamic views are unsupported"):
        validate_c4_workspace(workspace)


def test_implied_relationships_fail_with_visible_source_identity_guidance(
    tmp_path: Path,
) -> None:
    workspace = _copy_workspace(tmp_path)
    source = workspace.joinpath("workspace.dsl").read_text(encoding="utf-8")
    workspace.joinpath("workspace.dsl").write_text(
        source.replace("!impliedRelationships false", "!impliedRelationships true"),
        encoding="utf-8",
    )

    with pytest.raises(C4SourceError, match="derived relationships are unsupported"):
        validate_c4_workspace(workspace)


def test_rename_continuity_requires_an_explicit_reviewer(tmp_path: Path) -> None:
    workspace = _copy_workspace(tmp_path)
    manifest_path = workspace / "workspace.contract.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["renames"] = [
        {
            "old_semantic_id": "element.person.reviewer",
            "new_semantic_id": "element.person.operator",
            "reviewed_by": "",
        }
    ]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(C4SourceError, match="reviewed_by must be a nonempty string"):
        validate_c4_workspace(workspace)


def _copy_workspace(tmp_path: Path) -> Path:
    destination = tmp_path / "architecture"
    shutil.copytree(_VERSIONED_WORKSPACE, destination)
    return destination


@pytest.mark.parametrize("old,new", [
    ('"cascade.sourcePath" "cascade/epic/graph.py"', '"cascade.sourcePath" "../secret.py"'),
    ('"cascade.sourceSymbol" "ensure_epic_graph"', '"cascade.sourceSymbol" "not a symbol"'),
    ('"cascade.parent" "element.component.epic-team"', '"cascade.parent" "element.missing"'),
])
def test_code_source_metadata_is_confined_and_scoped(tmp_path: Path, old: str, new: str) -> None:
    workspace = _copy_workspace(tmp_path)
    model = workspace / "model.dsl"
    model.write_text(model.read_text().replace(old, new, 1))
    with pytest.raises(C4SourceError):
        validate_c4_workspace(workspace)


def test_code_views_are_native_custom_views_with_component_scope(tmp_path: Path) -> None:
    workspace = _copy_workspace(tmp_path)
    contract = validate_c4_workspace(workspace)
    assert {"cascade-epic-code", "cascade-feature-code", "cascade-task-code"} <= {
        row.key for row in contract.views
    }
    views = workspace / "views.dsl"
    views.write_text(views.read_text().replace(
        '"cascade.codeComponent" "element.component.epic-team"',
        '"cascade.codeComponent" "element.system.cascade"', 1,
    ))
    with pytest.raises(C4SourceError, match="existing component"):
        validate_c4_workspace(workspace)


def test_mandatory_code_view_refuses_changed_component_owner(tmp_path: Path) -> None:
    workspace = _copy_workspace(tmp_path)
    model = workspace / "model.dsl"
    original = model.read_text()
    marker = 'code_agent_mandatory_owner = element'
    before, after = original.split(marker, 1)
    model.write_text(before + marker + after.replace(
        '"cascade.parent" "element.component.agent"',
        '"cascade.parent" "element.component.task-team"', 1,
    ))
    with pytest.raises(C4SourceError, match="owning component"):
        validate_c4_workspace(workspace)


@pytest.mark.parametrize(("marker", "component"), [
    ("code_epic_setup_policy", "epic-team"),
    ("code_workspace_plan_tools", "workspace"),
    ("code_workspace_project_tools", "workspace"),
    ("code_workspace_ui_audit_run", "workspace"),
    ("code_workspace_visual_resolve", "workspace"),
    ("code_feature_validate_skills", "feature-team"),
    ("code_agent_review_catalog", "agent"),
    ("code_watchdog_dispatch_task", "watchdog"),
    ("code_task_restore_runs", "task-team"),
    ("code_teams_skills", "teams"),
    ("code_workspace_invoke", "workspace"),
    ("code_watchdog_team_admit", "watchdog"),
    ("code_workspace_receipt_store", "workspace"),
    ("code_workspace_operator_submit", "workspace"),
    ("code_workspace_checkout_capture", "workspace"),
    ("code_workspace_checkout_apply", "workspace"),
    ("code_workspace_checkout_answer_fence", "workspace"),
    ("code_dashboard_checkout_decision", "dashboard"),
    ("code_boss_merged_epic", "boss"),
    ("code_task_operator_answer", "task-team"),
    ("code_http_operator_answer", "war-room-http"),
    ("code_dashboard_operator_detail", "dashboard"),
    ("code_dashboard_operator_verification", "dashboard"),
    ("code_epic_role_receives_input", "epic-team"),
    ("code_epic_supersede_feature", "epic-team"),
    ("code_teams_review_checkouts", "teams"),
    ("code_teams_coordination_descendant", "teams"),
    ("code_teams_clean_review_pins", "teams"),
    ("code_watchdog_open_source_observation", "watchdog"),
    ("code_feature_repair_classification", "feature-team"),
    ("code_feature_open_scope", "feature-team"),
    ("code_feature_verifier_candidate", "feature-team"),
    ("code_agent_owner_directive", "agent"),
    ("code_teams_merge_material", "teams"),
    ("code_task_completed_repair_delivery", "task-team"),
    ("code_task_resume_queued_merge", "task-team"),
    ("code_feature_late_original_delivery", "feature-team"),
    ("code_feature_reconcile_delivery", "feature-team"),
    ("code_feature_delivered_history", "feature-team"),
    ("code_teams_required_source_paths", "teams"),
    ("code_boss_poll_feature_reviews", "boss"),
    ("code_feature_supersede_task", "feature-team"),
    ("code_task_execution_view", "task-team"),
    ("code_watchdog_supersession_refusal", "watchdog"),
    ("code_board_supersession", "board"),
    ("code_board_disposition", "board"),
    ("code_boss_epic_review_children", "boss"),
    ("code_boss_feature_child_gate", "boss"),
    ("code_watchdog_team_observe", "watchdog"),
    ("code_workspace_physical_closeout_board", "workspace"),
    ("code_cli_cancellation", "workspace-commands"),
    ("code_dashboard_cancellation_ui", "dashboard"),
])
def test_team_delivery_source_binding_rejects_changed_owner(tmp_path: Path, marker: str, component: str) -> None:
    workspace = _copy_workspace(tmp_path)
    model = workspace / "model.dsl"
    before, after = model.read_text().split(marker + " = element", 1)
    other = "agent" if component == "board" else "board"
    model.write_text(before + marker + " = element" + after.replace(
        f'"cascade.parent" "element.component.{component}"',
        f'"cascade.parent" "element.component.{other}"', 1,
    ))
    with pytest.raises(C4SourceError, match="owning component"):
        validate_c4_workspace(workspace)


@pytest.mark.parametrize("mutation", ["renamed", "deleted"])
@pytest.mark.parametrize(("path", "symbol"), [
    ("cascade/epic/dependency_evidence.py", "_require_policy_allows"),
    ("cascade/workspace/ui_audit.py", "planning_tool_paths"),
    ("cascade/workspace/ui_audit.py", "project_tool_paths"),
    ("cascade/workspace/ui_audit.py", "run_ui_audit"),
    ("cascade/workspace/ui_audit.py", "main"),
    ("cascade/workspace/ui_audit.py", "select_sources"),
    ("cascade/workspace/ui_audit.py", "run_bounded_command"),
    ("cascade/workspace/visual_context.py", "resolve_visual_context"),
    ("cascade/feature/mint.py", "_validate_skills"),
    ("cascade/agent/mcp_wrappers.py", "mcp_tool_catalog"),
    ("cascade/watchdog/dispatch.py", "_dispatch_task"),
    ("cascade/task/wiring.py", "restore_active_task_runs"),
    ("cascade/watchdog/role_skills.py", "load_role_skills_context"),
    ("cascade/workspace/kickoff.py", "_invoke_role_turn"),
    ("cascade/workspace/visual_context.py", "stage_visual_context"),
    ("cascade/workspace/visual_context.py", "validate_visual_destination"),
    ("cascade/watchdog/team_delivery.py", "reconcile_owner_delivery"),
    ("cascade/epic/registry.py", "supersede_feature"),
    ("cascade/review.py", "registered_review_checkouts"),
    ("cascade/review.py", "coordination_descendant"),
    ("cascade/review.py", "clean_review_pins"),
    ("cascade/review.py", "_open_source_observation"),
    ("cascade/feature/repair.py", "classify_open_review_repair"),
    ("cascade/feature/repair.py", "open_review_scope_authorized"),
    ("cascade/feature/repair.py", "bounded_owner_turn_material"),
    ("cascade/feature/repair.py", "repair_verifier_candidate"),
    ("cascade/feature/readiness_evidence.py", "repair_scope_approved"),
    ("cascade/feature/graph.py", "feature_turn_events"),
    ("cascade/feature/graph.py", "_first_feature_role"),
    ("cascade/feature/graph.py", "_after_feature_lead"),
    ("cascade/agent/graph_turn.py", "_append_planning_tool_directive"),
    ("cascade/task_rollup.py", "completed_repair_delivery"),
    ("cascade/task_rollup.py", "_resume_queued_merge"),
    ("cascade/feature/repair.py", "late_original_delivery_base"),
    ("cascade/task_rollup.py", "_feature_repair_delivery_link"),
    ("cascade/feature/repair.py", "reconcile_feature_repair_delivery"),
    ("cascade/watchdog/loop.py", "_try_revert"),
    ("cascade/watchdog/events.py", "prune_completed_work_queues"),
    ("cascade/workspace/integration_worktree.py", "_meta_preference"),
    ("cascade/feature/publication.py", "_exclude_predecessor_notes"),
    ("cascade/feature/publication.py", "adopt_feature_publication"),
    ("cascade/feature/publication.py", "_prepare_delivered_repair"),
    ("cascade/review_validation.py", "_retains_required_source_paths"),
    ("cascade/feature/repair.py", "_owner_reconciliation_delivery"),
    ("cascade/team_review_recovery.py", "reconcile_review_publication"),
    ("cascade/tracking.py", "publish_leased_review_source"),
    ("cascade/feature/repair.py", "mark_feature_repair_publication"),
    ("cascade/review.py", "poll_feature_reviews"),
    ("cascade/review_rebase.py", "inspect_owned_merge"),
    ("cascade/feature/registry.py", "supersede_task"),
    ("cascade/board/supersession.py", "admit_child_supersession"),
    ("tests/war_room/test_open_reviews_api.py", "test_feature_card_recovery"),
    ("cascade/cancellation_feedback.py", "record_parent_cancellation_feedback"),
    ("cascade/cancellation_feedback.py", "choose_cancellation_disposition"),
    ("cascade/cli.py", "_run_cancellation_command"),
    ("cascade/war_room/static/operator_decision_ui.js", "appendCancellationEvidence"),
    ("cascade/watchdog/dispatch.py", "dispatch_feature"),
    ("cascade/watchdog/dispatch.py", "dispatch_task"),
    ("cascade/watchdog/incident_postcheck.py", "record_team_delivery_restoration"),
    ("cascade/epic/graph.py", "_role_receives_input"),
    ("cascade/workspace/reconciliation.py", "record_reconciliation_receipt"),
    ("cascade/workspace/reconciliation.py", "ReconciliationReceiptStore"),
    ("cascade/workspace/operator_decisions.py", "submit_operator_answer"),
    ("cascade/workspace/operator_checkout_recovery.py", "capture_operator_checkout"),
    ("cascade/workspace/operator_checkout_application.py", "_apply_authorized"),
    ("cascade/workspace/operator_checkout_decision.py", "verify_checkout_decision"),
    ("cascade/war_room/static/operator_decision_ui.js", "renderCheckoutDecision"),
    ("cascade/boss/epic_complete.py", "_complete_registered_epic"),
    ("cascade/boss/epic_complete.py", "_incomplete_epic_review_children"),
    ("cascade/boss/rollup.py", "_all_child_tasks_completed"),
    ("cascade/watchdog/team_delivery.py", "_observe"),
    ("cascade/workspace/closeout.py", "read_closeout_board"),
    ("cascade/task/operator_decisions.py", "record_operator_answer"),
    ("cascade/war_room/operator_requests.py", "handle_get_operator_request"),
    ("cascade/war_room/team_checks.py", "operator_request_verification"),
    ("cascade/war_room/operator_requests.py", "handle_post_operator_answer"),
    ("cascade/war_room/static/operator_decision_ui.js", "mountOperatorDecision"),
])
def test_pinned_team_delivery_symbol_rejects_stale_source(mutation, path, symbol) -> None:
    import ast

    from cascade.war_room.architecture_routes import ArchitectureHTTPError, _require_pinned_source_symbol

    source = (_VERSIONED_WORKSPACE.parents[1] / path).read_bytes()
    _require_pinned_source_symbol(source, path, symbol)
    lines = source.splitlines(keepends=True)
    if path.endswith(".js"):
        line = next(i for i, value in enumerate(lines)
                    if value.lstrip().startswith(f"function {symbol}(".encode()))
        if mutation == "deleted":
            del lines[line]
        else:
            lines[line] = lines[line].replace(symbol.encode(), b"renamedOperatorForm")
        with pytest.raises(ArchitectureHTTPError, match="pinned source declaration is unavailable"):
            _require_pinned_source_symbol(b"".join(lines), path, symbol)
        return
    declaration = next(node for node in ast.parse(source).body
                       if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == symbol)
    if mutation == "deleted":
        del lines[declaration.lineno - 1:declaration.end_lineno]
    else:
        lines[declaration.lineno - 1] = lines[declaration.lineno - 1].replace(
            symbol.encode(), b"renamed_owner_delivery",
        )
    with pytest.raises(ArchitectureHTTPError, match="pinned source declaration is unavailable"):
        _require_pinned_source_symbol(b"".join(lines), path, symbol)
