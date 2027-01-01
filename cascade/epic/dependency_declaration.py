"""Shared public authoring contract for the first dependency declaration."""

from __future__ import annotations

from pathlib import Path

ENVIRONMENT_FIELDS = (
    "environment_id",
    "kind",
    "platform",
    "architecture",
    "runner",
    "repository",
    "worktree",
    "sandbox",
    "runtime",
    "container_digest",
)
DEPENDENCY_TEXT_FIELDS = (
    "dependency_id",
    "version",
    "source",
    "digest",
    "install_scope",
    "operation",
    "cleanup_plan",
    "verification_recipe",
    "requested_range",
    "resolved_version",
    "expected_verification_result",
    "install_destination",
    "integrity_reference",
)
DEPENDENCY_LIST_FIELDS = (
    "feasibility_proof_requirements",
    "feasibility_proof_references",
    "lock_references",
)


def manifest_schema() -> dict:
    text = {"type": "string", "minLength": 1}
    environment = {
        "type": "object",
        "properties": {k: dict(text) for k in ENVIRONMENT_FIELDS},
        "required": list(ENVIRONMENT_FIELDS),
        "additionalProperties": False,
    }
    properties = {k: dict(text) for k in DEPENDENCY_TEXT_FIELDS}
    properties.update(
        {k: {"type": "array", "items": dict(text)} for k in DEPENDENCY_LIST_FIELDS}
    )
    properties["target_environment"] = environment
    properties["dependency_id"]["pattern"] = "^dep_[a-z0-9][a-z0-9_-]*$"
    return {
        "type": "object",
        "description": "Declare exact prerequisites; an empty list requires an explicit none_required=true decision. This grants no installation authority.",
        "properties": {
            "target_environment": environment,
            "actual_environment": {"anyOf": [environment, {"type": "null"}]},
            "none_required": {"type": "boolean"},
            "dependencies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": properties,
                    "required": list(properties),
                    "additionalProperties": False,
                },
            },
        },
        "required": [
            "target_environment",
            "actual_environment",
            "none_required",
            "dependencies",
        ],
        "additionalProperties": False,
    }


def authoring_context(epic_id: str, *, root: Path) -> dict:
    from cascade.board.context import get_project_context
    from cascade.epic.local_dependency_executor import local_environment_identity
    from cascade.epic.dependency_manifests import read_dependency_manifest
    from cascade.workspace.integration_worktree import locate_trunk

    from cascade.epic.dependency_review_acquisition import review_request_schema

    manifest = read_dependency_manifest(epic_id, root=root)
    project = get_project_context()
    execution_root = project.target.root if project is not None else locate_trunk(root)
    observed = local_environment_identity(execution_root).to_dict()
    context = {
        "state": "declared" if manifest else "declaration_required",
        "expected_revision": manifest.revision if manifest else 0,
        "observed_local_environment": observed,
        "manifest_schema": manifest_schema(),
        "review_request_schema": review_request_schema(),
        "next_action": "review_current_manifest"
        if manifest
        else "write_dependency_manifest",
        "instructions": (
            "Declare software prerequisites before writing the plan, minting children or signing off. "
            "Assess the brief and repository; do not interpret a missing declaration as no dependencies. "
            "The observed environment is the local check executor identity, not proof of the intended target. "
            "Use it for local checks; specify a different fully identified target when appropriate. "
            "Write every field in manifest_schema with expected_revision; actual_environment may be null. "
            "Set none_required=true and dependencies=[] only after explicitly assessing that no software is needed. "
            "For expected_verification_result use a literal substring emitted by the check, or success if the command itself asserts the expected result. "
            "Only declare feasibility_proof_references for separate required proofs, not ordinary package metadata checks; leave both feasibility lists empty when none are required. "
            "Pinned package closure acquisition runs before verification. Unsupported targets, dynamic metadata or unavailable wheels leave incomplete evidence. Re-author with the current revision to retry; explicit review_request selects pinned inputs and context. "
            "Reading repository skill instructions needs no software installation. "
            "Declare external tools only when the work actually requires them. "
            "Existing-installation verification requires no approval. Installation still requires separate current human authority."
        ),
    }
    if manifest is None and (observed["platform"], observed["architecture"]) == ("linux", "x86_64"):
        from cascade.workspace.ui_audit import ADAPTER_VERSION, planning_tool_paths

        paths = planning_tool_paths(execution_root)
        if paths:
            archive, engine = paths
            context["ui_toolchain"] = {
                "adapter_version": ADAPTER_VERSION,
                "archive": str(archive),
                "engine": str(engine),
                "instructions": (
                    "Use the repository UI guide for planning. These are optional destinations "
                    "for matching Impeccable pins when the work requires upstream guidance or "
                    "native checks. Use project-local scope and these paths across Epics. "
                    "Verify each required file against its pin before use. Refuse symlinks and "
                    "mismatches. Only approved setup may create missing files, without overwriting "
                    "existing ones. Retain shared files at Epic cleanup."
                ),
            }
    return context
