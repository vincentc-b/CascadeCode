---
id: feat_067_002
title: Integrate scoped UI design skills into existing agent teams
tier: feature
status: completed
parent: epic_067
children:
- task_067_002_001
- task_067_002_002
- task_067_002_003
depends_on:
- feat_067_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 3aa688cb136a8cb9125f03fc5961884671b906cb
created: '2026-12-21'
updated: '2026-12-22'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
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
approved_at: '2026-12-21T22:23:33.009636+00:00'
---
# Integrate scoped UI design skills into existing agent teams

## Parent Epic

epic_067, pinned revision 3aa688cb136a8cb9125f03fc5961884671b906cb. Implement success criterion 2 and the reusable workflow portion of criterion 5. Dependency feat_067_001 is canonically complete.

## Scope

Make the proven Impeccable workflow available through existing Cascade skill assignment and supported provider paths. Deliver a versioned repository adapter at skills/ui-design/SKILL.md, role guidance and explicit UI Task assignment. Use the accepted Workspace visual-context contract and the existing approval, validation and delivery lifecycle. Operate is the default mode for operational tools. Broad UI improvements belong to the later UI Feature; reproducible detector automation belongs to the audit Feature.

Approved local inputs are Impeccable skill 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77 and engine 0.1.51 from the registered Epic-local verified archive and executable; exact digests and approvals are in canonical manifest revision 1. Existing pytest, Playwright, Chromium and Node are verified. No additional setup or upgrade authority. Package-review acquisition remains an informational limitation. Use README's explicit Workspace adapter instructions and the completed visual-context pilot evidence. No provider hook, global skill install, new role, service, paid subscription or automatic gate.

## Data structures

Reuse Task WorkMeta.skills and the mirrored Skills section, TaskDispatched effective path list, TaskGraphState.skill_playbooks entries {path, text}, existing checkpoint and lifecycle receipts. Resolve the target/skill repository from the admitted owning Feature/Task worktree (and existing project context for split tracking) as appropriate to each phase. Preserve existing role defaults, additive behavior, ordering, deduplication, containment and future-file-at-mint semantics. UI evidence records the effective assignment, loaded skill content identity, source revision, declared surface, product and visual paths/digests, upstream version and command/playbook, provider, rendered states and viewports, findings, disposition and limitations in existing artifacts. No new persistent store.

## API contracts

- cascade/feature/mint.py::mint_task/_validate_skills already accept and persist skills, including future paths expected from prerequisite delivery. cascade/agent/mcp_wrappers.py::_FEATURE_TOOL_SCHEMAS mint_task omits skills in both provider-facing schemas (mcp_tool_catalog, build_planning_custom_tools). Expose optional string-array skills through the shared schema and normal guarded call; do not bypass it via shell or body-only assignment. Existing missing/escaping path behavior and direct call API remain compatible.
- cascade/watchdog/dispatch.py::_dispatch_task currently validates against root before cutting from the Feature branch. cascade/task/wiring.py::boot_task_wired creates the Task run but loads role skills from root. A newly delivered skill on an integration ancestor can therefore fail or load different bytes. Validate against the admitted Feature/product checkout, then load from the Task's actual scoped checkout; maintain authoritative board/lease/checkpoint root separately. Check planning role guidance root in graph_turn.py::run_planning_role_turn and Boss model_turn.py::build_boss_prompt/produce_boss_reply against their owned context, particularly during staged delivery. Make only demonstrated runtime corrections; preserve target/tracking policy and defaults for existing projects. Invalid path, unreadable file, missing context or stale assignment must be visible before using guidance; no unscoped fallback.
- cascade/task/wiring.py::restore_active_task_runs rebuilds TaskRun and sets coding without refreshing skill_playbooks. Reuse validated load and checkpoint update on eligible restoration, preserving other checkpoint fields, current execution/merge fences, and existing failure path; prove restart with unchanged and changed/missing inputs. Review Task retries and normal SWE turn paths for stale playbooks. Refresh visual inputs for current source before rerun, as Workspace contract requires.
- Agent instructions use pinned upstream playbooks from approved archive and Workspace visual_context.py::resolve_visual_context/stage_visual_context/validate_visual_destination; critique/audit/refinement are agent guidance, native context/design-lookup are available executable verbs. Require actual context output and rendered evidence for claims. Unsupported native command may use the documented guidance plus context adapter; a missing browser/engine/input is an explicit evidence gap. No default upstream document/setup in the product checkout. Preserve architecture bytes except authorized architecture review edits. Playbooks confer no new authority.

## Logic flow

```mermaid
flowchart TD
 A[Plan scoped UI experience and choose mode] --> B[Mint Task with explicit repository skill path]
 B --> C[Validate assignment at admitted revision and dispatch]
 C --> D[Resolve defaults plus Task playbooks in scoped checkout]
 D -->|missing or escaping| X[Fail visibly through existing lifecycle]
 D --> E[Checkpoint paths and text]
 E --> F[Provider SWE turn uses pinned guidance and resolved visual context]
 F -->|optional capability absent| Y[Record exact evidence gap or supported fallback]
 F --> G[Self-review with actual rendered evidence]
 G --> H[Independent Task verifies findings and current revision]
 H --> I[Normal review and Boss closeout]
 E -->|restart or retry| D
 Y --> H
```

## Acceptance criteria

1. UI plans define user flows, experience acceptance, mode (Operate for operational tools), shared conventions and evidence. Relevant implementation and independent verification Tasks explicitly receive the skill in frontmatter. Non-UI Tasks retain normal behavior.
2. Exercise real planning -> Task minting -> SWE skill loading -> self-review -> independent verification -> Boss closeout using the delivered guidance; retain revision, pin, provider, skill identity and evidence. Use a bounded representative local fixture and the actual provider(s), with real tool dispatch and checkpoint evidence. Preserve ordinary lifecycle gates. The late UI Feature supplies additional full production consumption.
3. Test configured paths: Epic/Feature accepted selection is Codex; repository configuration defaults to Cursor and contains Codex and Claude launch settings. Determine actual availability through normal provider preflight and exercise configured available paths. Distinguish actual provider executions from catalog/transport compatibility checks, unavailable or unconfigured paths and evidence gaps. No provider activation, credential disclosure, install or configuration changes to manufacture proof.
4. Repository-relative path validation, deduplication, target/tracking and authority boundaries remain enforced. No skill can grant write, setup, publication or lifecycle authority. Include non-UI, duplicate, missing, escape/symlink and branch-local skill cases.
5. Assignment persists via existing frontmatter and checkpoint. Restart/resume proves proper scoped reload and visible failure for missing/stale paths without disturbing checkpoint state or execution fencing.
6. Independent proof owns final source/model/contract reconciliation and navigation evidence for changed native Code nodes, renamed/deleted symbols, Level up, deep-link restoration, pinned source, warm cache and bounds. Record actual executed and unexecuted checks.
7. Maintenance guidance covers incorporating repository adapter into newly initialized projects, existing repositories' explicitly authorized updates, reviewing new pins and recovering from unavailable tooling. Existing repository policy remains authoritative.

## Architecture and verification

Root DESIGN.md owns REQ-ROOT-VISUAL-CONTEXT-001 / DEC-ROOT-VISUAL-CONTEXT-001 and cross-cutting boundaries. Workspace DESIGN.md owns explicit visual context and staging; War Room DESIGN.md links product-side visual spec. Read those, cascade/DESIGN.md, and the Watchdog, Task, Agent, Feature, Boss and Epic owning designs. Planning proposal commit e7098d2831e9e3bbb1db00ba5d6a4ee856a97723 records real current skill delivery symbols and source-linked relationships rather than inventing future code. Reconcile against implemented behavior in the wiring Task. Feature Architect independently reviews the complete proposal before sign-off; the independent proof Task verifies the final exact commit. Model and source contract under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 retain revision-pinned publication.

| Level / view | Impact, owner, verification |
|---|---|
| cascade-landscape, cascade-context | Existing operator, model providers, forge, local pinned tooling; no new person/system/service or authority. Verify same external boundaries in source and proposal. |
| cascade-containers | Metadata in existing repository, playbooks in existing graph SQLite, private visual scratch; no new deployed service or persistent store. |
| cascade-team-components, cascade-supervisor-components | Feature owns mint, Watchdog admission and resolution, Task owns boot/reload and checkpoint, Agent owns provider catalog/prompt, Workspace owns visual staging; existing component relations express the same collaboration. No extra runtime boundary. Inspect labels and relationships after implementation. |
| cascade-feature-code | Feature DESIGN.md, code_feature_mint and code_feature_validate_skills; mint_task/_validate_skills, persist metadata and preserve future path validation and normal repair gates. |
| cascade-agent-code | Agent DESIGN.md, code_agent_planning, code_agent_review_catalog and code_agent_review_custom (mcp_tool_catalog/build_planning_custom_tools), dispatch_planning_tool, graph_turn.py::run_planning_role_turn. Verify provider schema and scoped prompt sources. Existing semantic IDs retained. |
| cascade-watchdog-code | Watchdog DESIGN.md, code_watchdog_dispatch, code_watchdog_effective_skills, code_watchdog_skill_paths; dispatch_task/_dispatch_task and resolve_effective_skills/effective_skill_paths. Reconcile actual chosen root, visible refusal, existing scope. |
| cascade-task-code | Task DESIGN.md, code_task_boot_skills, code_task_playbooks, code_task_load_playbooks, code_task_restore_runs, code_task_prompt_playbooks; boot_task_wired, restore_active_task_runs, load_skills_context, apply_skill_playbooks, augment_swe_prompt_with_skill_paths. Verify checkpoint/restart, read/write scope and executed source. |
| cascade-teams-code | Package DESIGN.md, code_teams_skills (load_role_skills_context), code_teams_runtime and code_teams_swe. Update descriptions/edges if shared wiring changes. |
| cascade-boss-code, cascade-epic-code | Existing role prompt and closeout/planning paths receive conditional guidance. No new lifecycle or role. If root resolution changes in these paths, reconcile source nodes and owning designs. |
| cascade-workspace-code, cascade-war-room-components, architecture browser views | Existing explicit visual context, source navigation and rendered pilot are reused. No planned Workspace adapter API or browser implementation edits. |
| Supplementary behavior | Task boot/restart Mermaid and Watchdog validation contract; update to actual admitted root, reload, failure and lease behavior. Feature and Agent describe assignment/catalog boundary; link Workspace visual context without duplicating its contract. |

Role guidance Task owns playbook content and README; wiring Task owns runtime changes and any affected DESIGN.md, native Code nodes, relationships, contract and exact source anchors. Independent proof Task checks full C4 traversal and source links against implemented source (including normal and failure/restart paths). Source contract: tests/workspace/test_c4_source.py; bounded pinned render: tests/workspace/test_c4_render.py; navigation: tests/war_room/test_architecture_browsing_browser_journey.py. Run focused skill/mint/dispatch/wiring/SWE/agent transport/Boss tests. Use targeted regressions for branch-local assignment, stale restart and provider schema. No claim of completed integration or proof at planning.

Planning verification at the proposal revision: source-contract and real pinned renderer integration tests passed (106 total in 107.41 s). Initial validation exposed duplicate provider catalog elements; reused existing semantic IDs and reran successfully. Reviewed DESIGN.md, cascade/DESIGN.md, cascade/{watchdog,task,agent,feature,boss,epic,workspace,war_room}/DESIGN.md and the model/contract/view fragments. The changed four owning designs explain existing symbols and persistent boundaries. Links and native view sources are checkout-relative. Root, Workspace and War Room already own the visual contract, and package/Boss/Epic owners retain existing responsibilities; no proposal edits there required. Component and higher-level views retain existing runtime boundaries and roles. The actual implementation/root selection, restart failure handling, rendered browser traversal and real provider workflow remain Task evidence and must be reviewed at closeout.

## Task breakdown

| Task | Purpose | Depends on |
|---|---|---|
| task_067_002_001 | Versioned adapter and conditional role/maintenance guidance | None |
| task_067_002_002 | Provider schema, scoped checkout skill loading, restart and design reconciliation | task_067_002_001 |
| task_067_002_003 | Independent real provider workflow, fallback/restart and pinned navigation proof | task_067_002_002 |

## Risks & upward questions

The live provider-facing mint tool currently exposes no skills argument. The first two Tasks implement the skill mechanism itself rather than change UI behavior. The proof Task must exercise actual corrected mint/dispatch on a candidate through a disposable or explicitly owned normal lifecycle, including explicit assignment of its representative independent UI verification child. Do not fabricate frontmatter or use a direct tool bypass in lieu of the provider path, or require the live supervisor to hot-load unmerged code. Record configured-provider blockers separately if a real invocation cannot proceed. Escalate an Epic contract change through amendment if needed. No other dependency or operator decision is pending.

## Decision log

- `dec_001` · 2026-12-21 · Feature Architect · **API contracts and task ownership**
  Chose Deliver guidance, then fix the existing mint/dispatch/reload path, then independently prove the actual provider lifecycle..
  Rationale: Inspection found missing skills in the shared provider mint schema, supervisor-root validation/load despite branch-local skills, and restart restoring the run without refreshing checkpoint playbooks. Reuse existing task metadata, effective skill loaders and checkpoint; scope changes to demonstrated gaps. Proposal e7098d2831e9e3bbb1db00ba5d6a4ee856a97723 links current source anchors. No new runtime service or dependency acquisition.
  Honors: epic_067 criteria 2 and 5, REQ-ROOT-VISUAL-CONTEXT-001, DEC-ROOT-VISUAL-CONTEXT-001, REQ-WATCHDOG-SKILLS-001, existing provider/ownership/lifecycle boundaries..

## Closeout

Completed child work: `task_067_002_001` (Author versioned scoped UI design adapter and conditional role guidance), `task_067_002_002` (Wire scoped skill assignment, admitted checkout loading and restart refresh), `task_067_002_003` (Independently prove configured provider UI workflow, restart and pinned Code navigation).
