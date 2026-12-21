---
id: feat_067_001
title: Prove Impeccable visual context and architecture compatibility
tier: feature
status: completed
parent: epic_067
children:
- task_067_001_001
- task_067_001_002
- task_067_001_003
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 3aa688cb136a8cb9125f03fc5961884671b906cb
created: '2026-12-21'
updated: '2026-12-21'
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
approved_at: '2026-12-21T22:23:31.187900+00:00'
---
# Prove Impeccable visual context and architecture compatibility

## Parent Epic

epic_067, revision 3aa688cb136a8cb9125f03fc5961884671b906cb. Own success criterion 1, using the approved pins and preserving architecture ownership, existing review gates and provider neutrality.

## Scope

Pilot one real rendered War Room surface: the dependency review panel, including populated, incomplete/unavailable, and action/pending states, at desktop and narrow viewport. Include actual shared page styles and script, representative synthetic data and no operator secrets. Use Operate mode. Capture baseline critique, technical audit, detector findings, and limitations. Author root PRODUCT.md and cascade/war_room/UI-DESIGN.md as product-side visual guidance; link to the War Room architecture design and REQ-ROOT-VISUAL-CONTEXT-001. Establish the compatibility adapter boundary for downstream skill/verification Features. No broad UI redesign, provider hooks, automatic updates, additional installations or new paid services; no integration into role loading or mandatory delivery check in this Feature.

Approved local inputs: skill 4.13.16 at cd6468b3fa292d0c1625ebf275e0221d14858b77 and engine 0.1.51, epic-local archive/binary at .cascade/dependencies/epic_067 in registered Epic worktree (read-only verified inputs). pytest 9.0.3, Playwright 1.64.0, Chromium 156.0.8078.4 and Node 20.20.2 are verified existing dependencies. No additional setup authorization. Package-review acquisition remains incomplete informational evidence.

## Data structures

Proposed minimal adapter owned by Workspace, using existing cascade/workspace/types.py::ProjectContext to distinguish target and tracking roots. Visual context explicitly identifies product-root-relative PRODUCT.md, visual spec path and requested surface/source path; verify each is confined to target and resolves unambiguously. Missing input or unsupported layout is a typed refusal with reason, not implicit context fallback. Initial pilot compares explicit path support with a private temporary context directory containing copies under upstream conventional PRODUCT.md/DESIGN.md names, never symlinks to authoritative architecture. The staging candidate owns copies, engine cwd/target and bounded output only for the operation; no durable new runtime store. Keep source-relative facts/provenance when staging relevant source/token files. A generated visual document is an inspectable candidate, written to the explicit visual destination only through existing authorized repository edits. Record source revision, source paths/digests, approved upstream versions, command/verb, actual resolved paths, output, rendered evidence and disposition in work artifacts.

## API contracts

Intended implementation anchors, contingent on pilot: cascade/workspace/visual_context.py::resolve_visual_context(project, surface, visual_path) -> VisualContext; ::stage_visual_context(context) -> context manager yielding private conventional upstream context and target; ::validate_visual_destination(project, path) -> confined product-side path or typed refusal. Keep only entry points justified by evidence; no activation service or provider-specific runner. If upstream supports an equally safe simpler explicit path, use it and reconcile the proposal, recording evidence. Never feed an architecture DESIGN.md as visual input, even in split tracking mode. Reject path traversal, absolute/out-of-root or symlink aliases, missing/ambiguous declarations, any architecture destination/name (including mapped tracking design) and unsupported target/layout. Respect the existing configured target/tracking ownership; no architecture mapping mutations. Only allowed visual/product files and staged copies may receive generated text. Reopen current sources when a subsequent turn starts; prior run evidence remains historical. Actual byte-unchanged architecture readback is required; this boundary is not an OS sandbox for unrestricted shell access.

Upstream inspection: crates/context/src/context.rs uses PRODUCT_NAMES and DESIGN_NAMES (conventional case variants), resolves project/target context and reads actual bytes in load_context. context_cli.rs accepts --target and --command; engine help has no arbitrary design-path option. design_lookup.rs reads ctx.design_path and sidecar/token context. Upstream critique/audit/init/document/polish are skill playbooks; native context and detect are executable engine commands. Document guidance expressly targets DESIGN.md, so direct default document generation in the product checkout is unsafe. Pilot must verify actual behavior and include playbook destination handling, not claim an engine-native critique command or a prompt-only path alias.

## Logic flow

```mermaid
flowchart TD
  A[Scoped UI work and explicit project context] --> B[Resolve product and visual sources]
  B -->|missing ambiguous or outside target| X[Refuse with reason]
  B --> C[Prepare private context or proven explicit route]
  C --> D[Run pinned context and lookup]
  D -->|wrong source or unavailable| X
  D --> E[Apply upstream review or generation playbook with rendered evidence]
  E --> F[Validate candidate visual destination]
  F -->|architecture or unsupported path| X
  F --> G[Authorized visual edit and revision-bound evidence]
  G --> H[Independent proof and existing review]
  X --> I[Cleanup and retain failure evidence]
  H --> I
  I -->|new turn or retry| B
```

## Architecture and evidence

Feature Architect owns proposal and final reconciliation. Root DESIGN.md already owns REQ-ROOT-VISUAL-CONTEXT-001 and DEC-ROOT-VISUAL-CONTEXT-001; retain them. Workspace DESIGN.md owns explicit resolution, staging and failure cleanup, tied to ProjectContext and resolve_design_ownership. War Room DESIGN.md owns visual document linkage. Agent DESIGN.md describes consumer boundary only if needed, with existing role resolution/loading under Watchdog/Task and runtime integration delegated to criterion 2. No duplicate requirements. Model source under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 is authoritative.

| Level/view | Proposed impact and verification |
|---|---|
| cascade-landscape, cascade-context | Operators, forge, model providers and approval responsibilities remain same; inspect whether the pinned local engine merits an explicit external tooling relationship (no hosted service). |
| cascade-containers | No new deployable service or persistent store. Private staging is local filesystem scratch in the Workspace boundary; preserve target/tracking repository roles. |
| cascade-supervisor-components, cascade-team-components | Existing Workspace owns adapter; role assignment/boot remain existing interfaces. Change Workspace description/relationship only if selected adapter alters responsibility; verify actual source. |
| cascade-war-room-components | Existing Dashboard panel remains representative surface; no UI behavior changes. Add visual document cross-reference in owning design. |
| cascade-workspace-code | Add native Code nodes for selected visual_context entry points and context type, link to existing resolve_design_ownership where actually called; exact sourcePath/sourceSymbol, declaration kinds, component parent, contract entries and view includes. |
| cascade-agent-code, cascade-task-code, cascade-watchdog-code | Existing run_planning_role_turn, load_role_skills_context, apply_skill_playbooks remain downstream consumers; no role wiring changes in this Feature. |
| cascade-dashboard-code, cascade-war-room-http-code, cascade-architecture-browser-code, cascade-diagram-review-code | Existing source/render & browse behavior is proof input; no source behavior change planned there. |
| Supplementary behavior | Workspace design traces explicit resolution, scoped staging, write checks, cleanup, interrupted retry/reopen against current source. War Room design links visual context without rewriting architecture contract. |

Feature Architect must review and commit the proposed owning designs and C4/source-contract amendments (no invented present source symbols) before plan publication/sign-off. Visual-contract Task reconciles exact implemented symbols and source/contract/view; independent proof Task verifies real context -> container -> component -> Code, Level up, restored deep link, pinned source, stale renamed/deleted links, warm artifact reuse and existing batch render bounds. Use tests/workspace/test_c4_source.py, test_c4_render.py, tests/war_room/test_architecture_browsing_browser_journey.py as anchors. Planning inspection only, no render/navigation evidence yet. Current changes are planning scope; proposal and independent proof remain owed.

## Acceptance criteria

1. Run the pinned engine on a representative rendered dependency review panel and invoke/read actual upstream critique, audit, init/document and refinement playbooks; record real context inputs, detector output and rendered evidence with command/version/source provenance.
2. Demonstrate colocated and separately tracked architecture layouts using disposable fixtures with realistic root/child architecture sentinels, positive visual marker and before/after byte digests; include missing/ambiguous context, attempted architecture destination, symlink/traversal and unsupported target. Actual command-resolved context and lookup must use visual copies or proven explicit route. Document-generation/refinement exercises must preserve architecture in both layouts.
3. Publish PRODUCT.md and explicit UI-DESIGN.md and compact operating/maintenance guidance with confirmed facts from existing product/brief and source-derived tokens, label any inference. Record pilot findings and dispositions, including upstream limitations. Prefer smallest maintainable adapter; route any Epic contract change through amendment.
4. Independently verify source/contract/render/navigation, actual selected context and architecture preservation across both layouts, failure and restart, and bounded operation results. Review the final diff and record owning DESIGN/C4 changes or specific no-change reasons; preserve normal review gates.
5. No new dependency setup, global hooks, fork, external service, broader UI improvements or provider runtime wiring.

## Task breakdown

| Task | Purpose | Depends on |
|---|---|---|
| task_067_001_001 | Rendered dependency panel and pinned context-resolution pilot | None |
| task_067_001_002 | Product/visual documents, selected minimal adapter and implemented architecture reconciliation | task_067_001_001 |
| task_067_001_003 | Independent context preservation, rendered evidence and C4 navigation proof | task_067_001_002 |

## Risks & upward questions

Hardcoded upstream conventional names and sidecar writes require tested separation; staging may affect source-relative token or target discovery. Prefer local copy-based staging with explicit source evidence, refuse unsupported operations rather than patch upstream. If safe operation requires a fork, new installation or changed Epic contract, stop that path and seek amendment. Qualitative visual/product inferences derive from explicit brief and incumbent evidence; any materially new product direction requires operator input. Existing architecture ancestor records are pinned and may only change through authorized proposal path.

## Decision log

None yet.

- `dec_001` · 2026-12-21 · Feature Lead · **Scope**
  Chose Pilot the existing dependency review panel in Operate mode, then deliver explicit target-owned PRODUCT.md/UI-DESIGN.md and the smallest evidenced Workspace compatibility adapter, followed by independent proof..
  Rationale: The panel provides realistic data, error and action states without broad UI changes. Pinned upstream source resolves conventional filenames and document generation targets DESIGN.md. Private staging with copied visual inputs is a provisional compatibility approach until measured; exact context and destination proofs are mandatory in colocated and split layouts. The three sequential Tasks preserve independent verification and avoid putting adapter or UI implementation into the planning checkout.
  Honors: epic_067 criterion 1, pinned dependency and architecture ownership constraints; downstream criteria 2–4 retained for their owning Features..

- `dec_002` · 2026-12-21 · Feature Architect · **Architecture and evidence**
  Chose Publish the Workspace ownership and War Room visual-input contracts at 90ca53f8. Model resolve_design_ownership calling ProjectContext.design_path in cascade-workspace-code..
  Rationale: Source inspection confirms the target/tracking branch in design_path and the resolver call. Reviewed root, Workspace, War Room and Task designs against the feature inventory. The local authoring tool adds no deployed service, provider wiring or persistent store. Task 002 owns exact adapter declarations after the pilot and Task 003 owns independent preservation, retry and navigation evidence.
  Honors: REQ-ROOT-VISUAL-CONTEXT-001 and DEC-ROOT-VISUAL-CONTEXT-001..

## Closeout

Completed child work: `task_067_001_001` (Pilot pinned Impeccable context and rendered War Room dependency panel), `task_067_001_002` (Publish explicit product visual context and minimal compatibility adapter), `task_067_001_003` (Independently verify visual context safety and pinned architecture navigation).
