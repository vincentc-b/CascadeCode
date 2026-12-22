# Scope receipt comparison

Read-only comparison against approved Epic revision `3aa688cb136a8cb9125f03fc5961884671b906cb`. Original scope hashes verified exactly against saved receipts. No receipt written or acceptance inferred.

## feat_067_001

Original receipt scope: `22b40605fff17aaca186ad7c92b4a82b72c82e9ec7de60603c302e30abb0c3c9`; historical comparison matches: `True`.
Current state/revision: `('stale', 'a428666cdf49cb45758ead6098c0c733f0fe94be488bf995efcb175e95662c4a')`.

```diff
--- approved

+++ current

@@ -3,27 +3,38 @@

 ## Parent Epic
 
-epic_067
+epic_067, revision 3aa688cb136a8cb9125f03fc5961884671b906cb. Own success criterion 1, using the approved pins and preserving architecture ownership, existing review gates and provider neutrality.
 
 ## Scope
 
-## Intent
-Establish a proven documentation and visual-context contract for Impeccable before integrating it into agent execution. Own success criterion 1.
+Pilot one real rendered War Room surface: the dependency review panel, including populated, incomplete/unavailable, and action/pending states, at desktop and narrow viewport. Include actual shared page styles and script, representative synthetic data and no operator secrets. Use Operate mode. Capture baseline critique, technical audit, detector findings, and limitations. Author root PRODUCT.md and cascade/war_room/UI-DESIGN.md as product-side visual guidance; link to the War Room architecture design and REQ-ROOT-VISUAL-CONTEXT-001. Establish the compatibility adapter boundary for downstream skill/verification Features. No broad UI redesign, provider hooks, automatic updates, additional installations or new paid services; no integration into role loading or mandatory delivery check in this Feature.
 
-## Scope
-Use the approved pins (skill 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77; engine 0.1.51). Evaluate a rendered representative War Room component with realistic states, record critique, audit and deterministic detector baseline, then publish PRODUCT.md and an explicitly resolved visual specification (provisionally cascade/war_room/UI-DESIGN.md). Preserve hierarchical architecture DESIGN.md files and their single-owner requirements. Evaluate the smallest provider-neutral context adapter; do not choose an upstream fork or global provider installation without an Epic decision.
+Approved local inputs: skill 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77 and engine 0.1.51, epic-local archive/binary at .cascade/dependencies/epic_067 in registered Epic worktree (read-only verified inputs). pytest 9.0.3, Playwright 1.64.0, Chromium 156.0.8078.4 and Node 20.20.2 are verified existing dependencies. No additional setup authorization. Package-review acquisition remains incomplete informational evidence.
 
-## Planned Task ownership
-- T-context-pilot: rendered baseline and context-resolution experiments for colocated and separately tracked product/architecture repositories.
-- T-visual-contract: product context, visual vocabulary and selected compatibility contract, with explicit read/write destinations and architecture links.
-- T-context-proof: independent verification of selection and architecture preservation; separate from adapter authoring.
+## Architecture and evidence
+
+Feature Architect owns proposal and final reconciliation. Root DESIGN.md already owns REQ-ROOT-VISUAL-CONTEXT-001 and DEC-ROOT-VISUAL-CONTEXT-001; retain them. Workspace DESIGN.md owns explicit resolution, staging and failure cleanup, tied to ProjectContext and resolve_design_ownership. War Room DESIGN.md owns visual document linkage. Agent DESIGN.md describes consumer boundary only if needed, with existing role resolution/loading under Watchdog/Task and runtime integration delegated to criterion 2. No duplicate requirements. Model source under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 is authoritative.
+
+| Level/view | Proposed impact and verification |
+|---|---|
+| cascade-landscape, cascade-context | Operators, forge, model providers and approval responsibilities remain same; inspect whether the pinned local engine merits an explicit external tooling relationship (no hosted service). |
+| cascade-containers | No new deployable service or persistent store. Private staging is local filesystem scratch in the Workspace boundary; preserve target/tracking repository roles. |
+| cascade-supervisor-components, cascade-team-components | Existing Workspace owns adapter; role assignment/boot remain existing interfaces. Change Workspace description/relationship only if selected adapter alters responsibility; verify actual source. |
+| cascade-war-room-components | Existing Dashboard panel remains representative surface; no UI behavior changes. Add visual document cross-reference in owning design. |
+| cascade-workspace-code | Add native Code nodes for selected visual_context entry points and context type, link to existing resolve_design_ownership where actually called; exact sourcePath/sourceSymbol, declaration kinds, component parent, contract entries and view includes. |
+| cascade-agent-code, cascade-task-code, cascade-watchdog-code | Existing run_planning_role_turn, load_role_skills_context, apply_skill_playbooks remain downstream consumers; no role wiring changes in this Feature. |
+| cascade-dashboard-code, cascade-war-room-http-code, cascade-architecture-browser-code, cascade-diagram-review-code | Existing source/render & browse behavior is proof input; no source behavior change planned there. |
+| Supplementary behavior | Workspace design traces explicit resolution, scoped staging, write checks, cleanup, interrupted retry/reopen against current source. War Room design links visual context without rewriting architecture contract. |
+
+Feature Architect must review and commit the proposed owning designs and C4/source-contract amendments (no invented present source symbols) before plan publication/sign-off. Visual-contract Task reconciles exact implemented symbols and source/contract/view; independent proof Task verifies real context -> container -> component -> Code, Level up, restored deep link, pinned source, stale renamed/deleted links, warm artifact reuse and existing batch render bounds. Use tests/workspace/test_c4_source.py, test_c4_render.py, tests/war_room/test_architecture_browsing_browser_journey.py as anchors. Planning inspection only, no render/navigation evidence yet. Current changes are planning scope; proposal and independent proof remain owed.
 
 ## Acceptance criteria
-1. Demonstrate the actual upstream context input used by critique, audit, setup/document generation and refinement; a prompt claiming an alternate path is insufficient. Record resolved source paths, command versions, inputs, output and real rendered evidence.
-2. In both documentation layouts, prove architecture files are neither selected as visual input nor overwritten. Include ambiguous/missing context, attempted architecture destination and unsupported layout behavior. Use disposable fixtures; compare architecture contents before/after.
-3. Record all material pilot findings and dispositions. Define visual constraint ownership and references to owning designs without duplicating architecture requirements.
-4. Select a maintainable compatibility approach from evidence; if it changes the Epic contract, propose an amendment before integration. Optional upstream contribution must not block delivery.
-5. Feature Architect owns affected C4/design reconciliation. T-context-proof verifies context -> container -> component -> native Code, Level up, deep-link restoration and pinned source for changed symbols. New adapter entry points must appear in native Code and source contract under their actual owner.
-6. Publish supported setup/use/maintenance and limitations; no global hooks, auto-update, new paid services or unapproved dependency setup. This Feature does not authorize broad UI improvements.
 
-## Architecture and evidence
-Owning designs: cascade/agent/DESIGN.md, cascade/workspace/DESIGN.md, cascade/war_room/DESIGN.md and their ancestors as affected. Existing context anchors: cascade/watchdog/role_skills.py::resolve_effective_skills and cascade/task/skills_context.py::load_skills_context. Inspect upstream context_cli.rs/design_lookup.rs from the pinned archive. Plan exact adapter symbols and normal/failure/restart flows before Feature sign-off. Record evidence and limitations in Feature/Task artifacts, not DESIGN.md history.
+1. Run the pinned engine on a representative rendered dependency review panel and invoke/read actual upstream critique, audit, init/document and refinement playbooks; record real context inputs, detector output and rendered evidence with command/version/source provenance.
+2. Demonstrate colocated and separately tracked architecture layouts using disposable fixtures with realistic root/child architecture sentinels, positive visual marker and before/after byte digests; include missing/ambiguous context, attempted architecture destination, symlink/traversal and unsupported target. Actual command-resolved context and lookup must use visual copies or proven explicit route. Document-generation/refinement exercises must preserve architecture in both layouts.
+3. Publish PRODUCT.md and explicit UI-DESIGN.md and compact operating/maintenance guidance with confirmed facts from existing product/brief and source-derived tokens, label any inference. Record pilot findings and dispositions, including upstream limitations. Prefer smallest maintainable adapter; route any Epic contract change through amendment.
+4. Independently verify source/contract/render/navigation, actual selected context and architecture preservation across both layouts, failure and restart, and bounded operation results. Review the final diff and record owning DESIGN/C4 changes or specific no-change reasons; preserve normal review gates.
+5. No new dependency setup, global hooks, fork, external service, broader UI improvements or provider runtime wiring.
+
+## Closeout
+
+Completed child work: `task_067_001_001` (Pilot pinned Impeccable context and rendered War Room dependency panel), `task_067_001_002` (Publish explicit product visual context and minimal compatibility adapter), `task_067_001_003` (Independently verify visual context safety and pinned architecture navigation).
```

## feat_067_002

Original receipt scope: `65f9f634cec3521103c6626c699d0a3985739c288d5a1db5093cecdcd3e211b0`; historical comparison matches: `True`.
Current state/revision: `('stale', '08d824ade7db6c9aefdfbef7710268fdb28fd913abd044cf02e40c52f87de121')`.

```diff
--- approved

+++ current

@@ -3,28 +3,45 @@

 ## Parent Epic
 
-epic_067
+epic_067, pinned revision 3aa688cb136a8cb9125f03fc5961884671b906cb. Implement success criterion 2 and the reusable workflow portion of criterion 5. Dependency feat_067_001 is canonically complete.
 
 ## Scope
 
-## Intent
-Make the proven Impeccable workflow available through existing Cascade skill assignment and supported provider paths. Own success criterion 2 and the reusable workflow portion of criterion 5.
+Make the proven Impeccable workflow available through existing Cascade skill assignment and supported provider paths. Deliver a versioned repository adapter at skills/ui-design/SKILL.md, role guidance and explicit UI Task assignment. Use the accepted Workspace visual-context contract and the existing approval, validation and delivery lifecycle. Operate is the default mode for operational tools. Broad UI improvements belong to the later UI Feature; reproducible detector automation belongs to the audit Feature.
 
-## Scope
-Deliver a versioned repository adapter (provisionally skills/ui-design/SKILL.md), role guidance and UI Task skill assignment using the accepted context contract from feat_067_001. Scope runtime edits to gaps demonstrated by the existing skill path; prefer guidance and existing loaders over a new dispatch mechanism.
-
-## Planned Task ownership
-- T-role-guidance: Epic/Feature planning, SWE refinement/self-review and Boss closeout guidance; conditional UI applicability and independent verification requirements.
-- T-skill-wiring: explicit Task assignment and provider-neutral execution/context integration, including newly minted and independent verification Tasks.
-- T-provider-proof: independent real workflow verification on configured providers and observable fallback on unsupported capabilities.
+Approved local inputs are Impeccable skill 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77 and engine 0.1.51 from the registered Epic-local verified archive and executable; exact digests and approvals are in canonical manifest revision 1. Existing pytest, Playwright, Chromium and Node are verified. No additional setup or upgrade authority. Package-review acquisition remains an informational limitation. Use README's explicit Workspace adapter instructions and the completed visual-context pilot evidence. No provider hook, global skill install, new role, service, paid subscription or automatic gate.
 
 ## Acceptance criteria
-1. UI plans define user flows, experience acceptance, mode (Operate for operational tools), shared visual conventions and evidence; relevant Tasks explicitly receive the skill. Non-UI Tasks retain normal behavior.
-2. Exercise real planning -> Task minting -> SWE skill loading -> self-review -> independent verification -> Boss closeout. Retain exact revision, skill version, provider and evidence references.
-3. Cover the configured provider paths and distinguish actual executions from static checks. Missing native commands use the documented supported adapter; absent browser/optional tooling produces an explicit evidence gap, not a passed check.
-4. Skill loading retains repository-relative path validation, deduplication, authority and ownership boundaries. A playbook cannot grant new write, setup or publication authority.
-5. Persist assignment through existing frontmatter and checkpoint mechanisms. Demonstrate restart/resume retains correct scoped skills/context and fails visibly for missing/stale paths.
-6. T-provider-proof owns reconciliation and source/navigation evidence for changed native Code nodes, including renamed/deleted symbols. Feature Architect names exact source anchors, view keys and owning designs before Feature sign-off.
-7. Document supported maintenance, updating pins and failure recovery. No new role, subscription, global hook, provider-specific requirement or unpinned per-Task downloads.
+
+1. UI plans define user flows, experience acceptance, mode (Operate for operational tools), shared conventions and evidence. Relevant implementation and independent verification Tasks explicitly receive the skill in frontmatter. Non-UI Tasks retain normal behavior.
+2. Exercise real planning -> Task minting -> SWE skill loading -> self-review -> independent verification -> Boss closeout using the delivered guidance; retain revision, pin, provider, skill identity and evidence. Use a bounded representative local fixture and the actual provider(s), with real tool dispatch and checkpoint evidence. Preserve ordinary lifecycle gates. The late UI Feature supplies additional full production consumption.
+3. Test configured paths: Epic/Feature accepted selection is Codex; repository configuration defaults to Cursor and contains Codex and Claude launch settings. Determine actual availability through normal provider preflight and exercise configured available paths. Distinguish actual provider executions from catalog/transport compatibility checks, unavailable or unconfigured paths and evidence gaps. No provider activation, credential disclosure, install or configuration changes to manufacture proof.
+4. Repository-relative path validation, deduplication, target/tracking and authority boundaries remain enforced. No skill can grant write, setup, publication or lifecycle authority. Include non-UI, duplicate, missing, escape/symlink and branch-local skill cases.
+5. Assignment persists via existing frontmatter and checkpoint. Restart/resume proves proper scoped reload and visible failure for missing/stale paths without disturbing checkpoint state or execution fencing.
+6. Independent proof owns final source/model/contract reconciliation and navigation evidence for changed native Code nodes, renamed/deleted symbols, Level up, deep-link restoration, pinned source, warm cache and bounds. Record actual executed and unexecuted checks.
+7. Maintenance guidance covers incorporating repository adapter into newly initialized projects, existing repositories' explicitly authorized updates, reviewing new pins and recovering from unavailable tooling. Existing repository policy remains authoritative.
 
 ## Architecture and verification
-Inspect cascade/watchdog/role_skills.py::resolve_effective_skills/load_role_skills_context, cascade/watchdog/skills.py::effective_skill_paths, cascade/task/skills_context.py::load_skills_context/apply_skill_playbooks, cascade/feature/mint.py and cascade/agent/graph_turn.py. Owners: Watchdog, Task, Agent and Feature designs, with root/cascade summaries only for shared contracts. Expected affected views: cascade-watchdog-code, cascade-task-code, cascade-agent-code, cascade-feature-code and cascade-team-components. Verify meaningful integration behavior with focused existing skill/dispatch/provider tests and actual workflow evidence; avoid redundant mocked tests.
+
+Root DESIGN.md owns REQ-ROOT-VISUAL-CONTEXT-001 / DEC-ROOT-VISUAL-CONTEXT-001 and cross-cutting boundaries. Workspace DESIGN.md owns explicit visual context and staging; War Room DESIGN.md links product-side visual spec. Read those, cascade/DESIGN.md, and the Watchdog, Task, Agent, Feature, Boss and Epic owning designs. Planning proposal commit e7098d2831e9e3bbb1db00ba5d6a4ee856a97723 records real current skill delivery symbols and source-linked relationships rather than inventing future code. Reconcile against implemented behavior in the wiring Task. Feature Architect independently reviews the complete proposal before sign-off; the independent proof Task verifies the final exact commit. Model and source contract under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 retain revision-pinned publication.
+
+| Level / view | Impact, owner, verification |
+|---|---|
+| cascade-landscape, cascade-context | Existing operator, model providers, forge, local pinned tooling; no new person/system/service or authority. Verify same external boundaries in source and proposal. |
+| cascade-containers | Metadata in existing repository, playbooks in existing graph SQLite, private visual scratch; no new deployed service or persistent store. |
+| cascade-team-components, cascade-supervisor-components | Feature owns mint, Watchdog admission and resolution, Task owns boot/reload and checkpoint, Agent owns provider catalog/prompt, Workspace owns visual staging; existing component relations express the same collaboration. No extra runtime boundary. Inspect labels and relationships after implementation. |
+| cascade-feature-code | Feature DESIGN.md, code_feature_mint and code_feature_validate_skills; mint_task/_validate_skills, persist metadata and preserve future path validation and normal repair gates. |
+| cascade-agent-code | Agent DESIGN.md, code_agent_planning, code_agent_review_catalog and code_agent_review_custom (mcp_tool_catalog/build_planning_custom_tools), dispatch_planning_tool, graph_turn.py::run_planning_role_turn. Verify provider schema and scoped prompt sources. Existing semantic IDs retained. |
+| cascade-watchdog-code | Watchdog DESIGN.md, code_watchdog_dispatch, code_watchdog_effective_skills, code_watchdog_skill_paths; dispatch_task/_dispatch_task and resolve_effective_skills/effective_skill_paths. Reconcile actual chosen root, visible refusal, existing scope. |
+| cascade-task-code | Task DESIGN.md, code_task_boot_skills, code_task_playbooks, code_task_load_playbooks, code_task_restore_runs, code_task_prompt_playbooks; boot_task_wired, restore_active_task_runs, load_skills_context, apply_skill_playbooks, augment_swe_prompt_with_skill_paths. Verify checkpoint/restart, read/write scope and executed source. |
+| cascade-teams-code | Package DESIGN.md, code_teams_skills (load_role_skills_context), code_teams_runtime and code_teams_swe. Update descriptions/edges if shared wiring changes. |
+| cascade-boss-code, cascade-epic-code | Existing role prompt and closeout/planning paths receive conditional guidance. No new lifecycle or role. If root resolution changes in these paths, reconcile source nodes and owning designs. |
+| cascade-workspace-code, cascade-war-room-components, architecture browser views | Existing explicit visual context, source navigation and rendered pilot are reused. No planned Workspace adapter API or browser implementation edits. |
+| Supplementary behavior | Task boot/restart Mermaid and Watchdog validation contract; update to actual admitted root, reload, failure and lease behavior. Feature and Agent describe assignment/catalog boundary; link Workspace visual context without duplicating its contract. |
+
+Role guidance Task owns playbook content and README; wiring Task owns runtime changes and any affected DESIGN.md, native Code nodes, relationships, contract and exact source anchors. Independent proof Task checks full C4 traversal and source links against implemented source (including normal and failure/restart paths). Source contract: tests/workspace/test_c4_source.py; bounded pinned render: tests/workspace/test_c4_render.py; navigation: tests/war_room/test_architecture_browsing_browser_journey.py. Run focused skill/mint/dispatch/wiring/SWE/agent transport/Boss tests. Use targeted regressions for branch-local assignment, stale restart and provider schema. No claim of completed integration or proof at planning.
+
+Planning verification at the proposal revision: source-contract and real pinned renderer integration tests passed (106 total in 107.41 s). Initial validation exposed duplicate provider catalog elements; reused existing semantic IDs and reran successfully. Reviewed DESIGN.md, cascade/DESIGN.md, cascade/{watchdog,task,agent,feature,boss,epic,workspace,war_room}/DESIGN.md and the model/contract/view fragments. The changed four owning designs explain existing symbols and persistent boundaries. Links and native view sources are checkout-relative. Root, Workspace and War Room already own the visual contract, and package/Boss/Epic owners retain existing responsibilities; no proposal edits there required. Component and higher-level views retain existing runtime boundaries and roles. The actual implementation/root selection, restart failure handling, rendered browser traversal and real provider workflow remain Task evidence and must be reviewed at closeout.
+
+## Closeout
+
+Completed child work: `task_067_002_001` (Author versioned scoped UI design adapter and conditional role guidance), `task_067_002_002` (Wire scoped skill assignment, admitted checkout loading and restart refresh), `task_067_002_003` (Independently prove configured provider UI workflow, restart and pinned Code navigation).
```

## feat_067_003

Original receipt scope: `fd47119520620d157f9f8c5e1090f0e19e0efaf26ab96ce32660c2aa7244fc5a`; historical comparison matches: `True`.
Current state/revision: `('stale', '5f163007b56f4d98194316c01f4e58af998d44356805aa9b51bc768ad89ed288')`.

```diff
--- approved

+++ current

@@ -14,7 +14,6 @@

 
 ## Planned Task ownership
-- T-audit-runner: pinned invocation, source selection, exit/result interpretation, bounded output and observable failure. Exact location and entry points selected in Feature plan.
-- T-browser-evidence: representative local fixtures, desktop/narrow viewports, keyboard/focus, accessibility and loading/empty/error/recovery state evidence.
-- T-verification-proof: independent reproducibility, failure/resume and artifact-to-source checks; native Code reconciliation for new audit entry points.
+
+Four non-overlapping Tasks cover the reusable audit runner, source inventory and detector baseline, browser fixture and findings, and independent verification with native Code reconciliation. The runner owns Workspace tooling, source baseline owns read-only baseline evidence, the browser Task owns rendered evidence fixtures, and the proof Task owns final design/model reconciliation. UI refinement is reserved for the dependent UI improvement Feature.
 
 ## Acceptance criteria
@@ -28,3 +27,17 @@

 
 ## Architecture and validation
-Owning design follows actual runner placement; evaluate cascade/workspace/DESIGN.md for tooling/validation, cascade/task/DESIGN.md for execution and cascade/war_room/DESIGN.md for rendered surfaces. Existing validation interfaces and provider wiring remain authoritative. Feature Architect must name the owning component, exact planned runner entry points and native Code view before sign-off; do not create a C4 deployment container for a helper script. Use focused CLI/integration and browser scenarios, not exhaustive synthetic detector tests.
+
+Use the existing Workspace component (element.component.workspace) to own an explicitly invoked advisory audit utility in cascade/workspace/ui_audit.py. The Task execution and existing provider guidance remain the caller. Use the current ProjectContext and visual_context.py APIs, approved archive and executable paths, and an isolated temporary staging directory. The helper is reusable from a managed project with explicit target/tracking roots and scoped paths; there is no install, background worker, hosted service, new database, provider hook or delivery-gate change.
+
+Design proposal: cascade/workspace/DESIGN.md owns REQ-WORKSPACE-UI-AUDIT-001 and DEC-WORKSPACE-UI-AUDIT-001. The workspace C4 model boundary remains the same. The architect must review the proposal and exact plan revision before sign-off.
+
+| View / level | Impact, owner and verification |
+|---|---|
+| cascade-landscape / cascade-context | Existing operator, Cascade, provider and repository remain the responsibility boundaries. Approved local tooling is an on-demand helper used by scoped teams; no new external service. Review against model.dsl. |
+| cascade-containers | Existing Workspace execution in Service/CLI context and Git evidence artifacts suffice. A synchronous tool invocation does not create a deployed container. Review the existing container nodes and relationships. |
+| cascade-supervisor-components / cascade-team-components | Workspace owns advisory tooling and the existing Task/Workspace relationship supplies the caller. Amend Workspace component description for advisory evidence; no new component or authority. |
+| cascade-workspace-code | Runner plans run_ui_audit, select_sources, run_bounded_command and main in cascade/workspace/ui_audit.py; use real resolve_visual_context and stage_visual_context from visual_context.py. Proof Task adds native Code symbols and caller/adapter relationships, exact declaration kinds, source paths and matching semantic IDs in model.dsl, views.dsl and workspace.contract.json. |
+| cascade-task-code / cascade-war-room-components / dashboard and architecture Code views | Existing skill-loading, Task delivery, and War Room UI source behavior stay as implemented. Browser evidence exercises real surfaces and pinned source navigation through existing entry points; fixture scripts do not add product components. |
+| Behavioral flow | Workspace design describes explicit scoped inputs, bounded invocation, recorded coverage, failure, fresh rerun, and artifact provenance. Proof Task traces one normal and one interruption/refusal. |
+
+Proof Task must validate source contract, render supported local views and verify actual browser context → container → Workspace component → Code → Level up → deep-link restore → pinned source for new representative nodes. Check stale renamed/deleted symbols and changed component ownership using current validator/browser tests as applicable; record warm navigation reuse and actual measured timing, and any unavailable checks. Review root DESIGN.md, cascade/workspace/DESIGN.md, cascade/task/DESIGN.md and cascade/war_room/DESIGN.md against final diff and record changes or concrete unchanged reasons. No publication/sign-off based on rendering alone.
```

## feat_067_004

Original receipt scope: `862ae2b87f124b63bbc3749a51bd7a29f911393551ac0eb3f5f5121f7b83222f`; historical comparison matches: `True`.
Current state/revision: `('current', '862ae2b87f124b63bbc3749a51bd7a29f911393551ac0eb3f5f5121f7b83222f')`.

No scope difference.
