---
id: task_067_002_002
title: Wire scoped skill assignment, admitted checkout loading and restart refresh
tier: task
status: completed
parent: feat_067_002
children: []
depends_on:
- task_067_002_001
owners:
- swe
skills: []
parent_rev: acf01bc38420a02b04ce6831a80694808ff16e79
created: '2026-12-21'
updated: '2026-12-22'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
---
# Wire scoped skill assignment, admitted checkout loading and restart refresh

## Parent Feature

[feat_067_002](../../features/2_active/feat_067_002.md)

## Depends on

- task_067_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria

- Expose optional skills array in shared cascade/agent/mcp_wrappers.py mint_task schema so both mcp_tool_catalog and build_planning_custom_tools send assignment to guarded cascade/feature/mint.py::mint_task. Verify actual normal transport invocation stores canonical Task frontmatter and Skills section, including dependent UI verification assignment. Maintain existing direct API, legal future-at-mint path support, repair generations and non-UI defaults.
- Fix demonstrated scope gaps: cascade/watchdog/dispatch.py::_dispatch_task validates against supervisor root though Task cuts from owning Feature branch; cascade/task/wiring.py::boot_task_wired loads from root rather than run.worktree. Resolve against correct admitted owning checkout, preserve target/tracking boundaries, path confinement and deduplication, preserve authoritative board/checkpoint/lease root. Branch-local skill delivered by prerequisite, including dependent Feature/Task before trunk merge, must load correct bytes. Verify role guidance source in cascade/agent/graph_turn.py::run_planning_role_turn and cascade/boss/model_turn.py::build_boss_prompt/produce_boss_reply; scope runtime edits to demonstrated gaps. No new dispatch mechanism, blanket defaults or synthetic UI classification.
- Reuse actual load_role_skills_context / apply_skill_playbooks on eligible restore_active_task_runs and relevant retry/boot, retaining queue cursor and other checkpoint fields; stale/missing/escaping/unreadable paths fail visibly before SWE continuation. Preserve live lease and pending merge fences, ordinary non-UI behavior and scope denial. Evidence includes same path with changed content, missing assigned file, restart and assignment provenance.
- Reuse completed Workspace explicit visual context adapter and guidance; no new engine service or provider-specific hook. Make failure/fallback observable using normal work records.
- Reconcile source-linked designs and model at implementation: reviewed plan proposal e7098d2831e9e3bbb1db00ba5d6a4ee856a97723 includes cascade-feature-code (mint_task/_validate_skills), cascade-agent-code (mcp_tool_catalog/build_planning_custom_tools, dispatch_planning_tool, run_planning_role_turn), cascade-watchdog-code (dispatch_task, effective_skill_paths/resolve_effective_skills), cascade-task-code (boot_task_wired, restore_active_task_runs, load_skills_context, apply_skill_playbooks, augment_swe_prompt_with_skill_paths), cascade-teams-code (load_role_skills_context). Keep model/contract synchronized and add native Code nodes for meaningful new symbols, owner, real path/symbol/kind, edges and view includes. Review team-components and boss/epic code if changed. Update owning Task/Watchdog/Agent/Feature designs with current-scope diagrams, state, failure/resume and links. Trace normal and failure/restart against final source. Run source-contract validation and bounded real render; independent successor owns actual browser navigation and stale-link proof. No new design IDs in multiple documents.

## Files likely touched

cascade/agent/mcp_wrappers.py, cascade/watchdog/dispatch.py, cascade/task/wiring.py, cascade/watchdog/role_skills.py, cascade/watchdog/skills.py, cascade/task/skills_context.py; graph_turn.py/Boss source only where evidence requires. Focused tests/feature/test_mint.py, tests/watchdog/test_dispatch.py, tests/watchdog/test_role_skills.py, tests/task/test_wiring.py, tests/task/test_skills_context.py, tests/task/test_swe_turn.py, tests/agent/test_mcp_stdio_transport.py as applicable. Relevant DESIGN.md and model/contract/views fragments. This infrastructure Task uses general role playbooks.

## Test plan

Exercise actual normal mint schema/transport, dispatch and Task boot on real candidate Git worktrees, legacy/non-UI paths, branch-local skill, duplicate, escaping/symlink, missing and stale paths, restart refresh, preserved checkpoint and lease/merge fences. Use focused regressions for demonstrated gaps and existing tests; no redundant mocked suite. Validate C4 source, declaration kinds, actual source anchors and local pinned render, record actual results. Production provider proof remains the independent successor's task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
