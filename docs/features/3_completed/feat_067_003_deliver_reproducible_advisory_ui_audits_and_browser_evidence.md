---
id: feat_067_003
title: Deliver reproducible advisory UI audits and browser evidence
tier: feature
status: completed
parent: epic_067
children:
- task_067_003_001
- task_067_003_002
- task_067_003_003
- task_067_003_004
depends_on:
- feat_067_001
- feat_067_002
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
approved_at: '2026-12-21T22:23:34.146862+00:00'
---
# Deliver reproducible advisory UI audits and browser evidence

## Parent Epic

epic_067

## Scope

## Intent
Provide an economical, reproducible verification path using the accepted context adapter and delivered skills. Own success criterion 3.

## Scope
Use the pinned engine and selected upstream skills to run detector, critique and audit against owned HTML/CSS/JavaScript/server-rendered templates and representative rendered states. Store bounded evidence in existing work artifacts. Findings begin advisory.

## Planned Task ownership

Four non-overlapping Tasks cover the reusable audit runner, source inventory and detector baseline, browser fixture and findings, and independent verification with native Code reconciliation. The runner owns Workspace tooling, source baseline owns read-only baseline evidence, the browser Task owns rendered evidence fixtures, and the proof Task owns final design/model reconciliation. UI refinement is reserved for the dependent UI improvement Feature.

## Acceptance criteria
1. Resolve approved dependency paths without downloading tools per Task. Record pin/version, source revision, resolved visual context, source scope, fixture/state/viewport, command and findings.
2. Scan actual owned sources and rendered templates; exclude generated/vendor assets explicitly. Report unsupported inputs and scan coverage so an empty report cannot imply full coverage.
3. Findings identify component/source, severity, baseline comparison, intentional conventions, material disposition and scoped exception rationale. Contrast detector limitations with critique, audit and real browser coverage.
4. Demonstrate missing tool/context/browser, failed scan, unsupported input, bounded timeout/output and interrupted run. Preserve prior evidence distinctly and rerun against current source; stale or partial evidence cannot become success.
5. No advisory result becomes a delivery gate implicitly. Any promotion uses existing validation configuration and a documented Epic decision; preserve existing functional tests, publication safeguards and authority.
6. Independent reproduction verifies useful artifact/source references. T-verification-proof updates native Code/source contract for significant new implementation, checks navigation/Level up/deep links/pinned source, and traces a normal and failure/restart case.
7. Document setup, execution cost, limitations, rerun and update procedure for managed projects; local Linux pilot is not a downstream platform claim.

## Architecture and validation

Use the existing Workspace component (element.component.workspace) to own an explicitly invoked advisory audit utility in cascade/workspace/ui_audit.py. The Task execution and existing provider guidance remain the caller. Use the current ProjectContext and visual_context.py APIs, approved archive and executable paths, and an isolated temporary staging directory. The helper is reusable from a managed project with explicit target/tracking roots and scoped paths; there is no install, background worker, hosted service, new database, provider hook or delivery-gate change.

Design proposal: cascade/workspace/DESIGN.md owns REQ-WORKSPACE-UI-AUDIT-001 and DEC-WORKSPACE-UI-AUDIT-001. The workspace C4 model boundary remains the same. The architect must review the proposal and exact plan revision before sign-off.

| View / level | Impact, owner and verification |
|---|---|
| cascade-landscape / cascade-context | Existing operator, Cascade, provider and repository remain the responsibility boundaries. Approved local tooling is an on-demand helper used by scoped teams; no new external service. Review against model.dsl. |
| cascade-containers | Existing Workspace execution in Service/CLI context and Git evidence artifacts suffice. A synchronous tool invocation does not create a deployed container. Review the existing container nodes and relationships. |
| cascade-supervisor-components / cascade-team-components | Workspace owns advisory tooling and the existing Task/Workspace relationship supplies the caller. Amend Workspace component description for advisory evidence; no new component or authority. |
| cascade-workspace-code | Runner plans run_ui_audit, select_sources, run_bounded_command and main in cascade/workspace/ui_audit.py; use real resolve_visual_context and stage_visual_context from visual_context.py. Proof Task adds native Code symbols and caller/adapter relationships, exact declaration kinds, source paths and matching semantic IDs in model.dsl, views.dsl and workspace.contract.json. |
| cascade-task-code / cascade-war-room-components / dashboard and architecture Code views | Existing skill-loading, Task delivery, and War Room UI source behavior stay as implemented. Browser evidence exercises real surfaces and pinned source navigation through existing entry points; fixture scripts do not add product components. |
| Behavioral flow | Workspace design describes explicit scoped inputs, bounded invocation, recorded coverage, failure, fresh rerun, and artifact provenance. Proof Task traces one normal and one interruption/refusal. |

Proof Task must validate source contract, render supported local views and verify actual browser context → container → Workspace component → Code → Level up → deep-link restore → pinned source for new representative nodes. Check stale renamed/deleted symbols and changed component ownership using current validator/browser tests as applicable; record warm navigation reuse and actual measured timing, and any unavailable checks. Review root DESIGN.md, cascade/workspace/DESIGN.md, cascade/task/DESIGN.md and cascade/war_room/DESIGN.md against final diff and record changes or concrete unchanged reasons. No publication/sign-off based on rendering alone.

## Data structures

One bounded JSON evidence artifact per invocation, containing source revision and input digests, canonical dependency identifiers and actual pins, explicit product/visual paths and context verification, selected/attempted/supported/excluded sources with reasons, per-command argv and relative cwd identity, exit/timeout/output-limit and diagnostic result, findings with severity and source location, and overall evidence completeness. Use a unique run output or explicit unused output destination under authorized existing work artifacts. Write final evidence atomically; retain prior run IDs separately. Refuse to treat missing/truncated/malformed results, changed source or interrupted runs as current complete evidence. No persistent runtime state.

The browser report adds reproducible fixture commands, source revision, representative synthetic data/state, viewports, actual asset loads, screenshots or bounded DOM/interaction observations, critique/audit reference identities, baseline findings and disposition. Evidence differentiates detector static observations, fixture-rendered behavior, qualitative critique and technical audit.

## API contracts

- Planned module entry: python -m cascade.workspace.ui_audit with explicit project target/tracking root, surface, visual document, token files, declared scan roots/files, approved absolute archive/engine paths and authorized output destination. run_ui_audit takes checked project context and explicit scope; main exposes a reproducible command. Use no implicit discovery beyond declared source roots. select_sources identifies regular owned HTML/CSS/JS/templates and explicit vendor/generated exclusions, reports unsupported types and unsafe aliases; never scan entire repository or follow symlinks. Preserve relevant relative file layout in private scratch for linked assets, not generated/vendor content.
- Verify actual pinned dependencies using adapter's archive/executable digest, archive metadata and engine version; use stage_visual_context with current sources, compare resolved markers/paths and lookup against explicit context. Use only verified engine native verbs: context, design-lookup, detect --json --no-config. Apply archived critique.md, critique-rubric.md and audit.md as agent guidance using native context, not simulated native commands.
- run_bounded_command invokes argv without shell with private environment, offline/no telemetry/no update flags, bounded elapsed time and bounded stdout/stderr capture, terminating child on limit and reporting exact failure. Per-file detector distinguishes valid findings (including observed exit 2 with JSON findings), empty output and failed scan using actual pinned semantics; unsupported sources and diagnostic coverage gaps remain explicit. Define measured operational bounds (initial 30 seconds per process, 180 seconds run and 32 KiB per stream) and record any exhausted limit.
- Scope for pilot: actual cascade/war_room/templates/*.html and cascade/war_room/static HTML/CSS/JS, excluding static/vendor and generated outputs. Browser Task reuses actual route/template/static fixture paths, including existing dependency panel proof plus representative board/plan/architecture/recovery states as practical. Report exact covered and unexercised states; no broad product remediation. Compare the known plan side-tab detector warnings with current source and intended conventions; do not silently waive new findings.
- Read-only source analysis and local synthetic fixtures. Advisory findings do not fail delivery implicitly; incomplete evidence must be visible. Preserve normal functional test and proof binding behavior. Any proposed gate promotion goes through the Epic decision and established validation configuration.

## Logic flow

```mermaid
flowchart TD
  A[Explicit admitted checkout, scope and approved pins] --> B[Verify dependency identity and resolve context]
  B -->|missing or mismatch| F[Record incomplete evidence]
  B --> C[Stage source and verify native context]
  C -->|refusal| F
  C --> D[Bounded per-file detector]
  D -->|unsupported, failed or limited| F
  D --> E[Scoped browser fixtures and agent critique/audit]
  E --> G[Review coverage, revisions, findings and disposition]
  F --> G
  G --> H[Persist bounded evidence with completion status]
  H --> I[Independent verification and normal review]
  F -->|fresh retry| A
```

## Task breakdown
- task_067_003_004
- task_067_003_003
- task_067_003_002
- task_067_003_001

1. T-audit-runner (task_067_003_001) — sole reusable Workspace invocation, source selection, context/dependency verification, bounded output and status owner. Focused tests, local usage and adapter guidance. Own cascade/workspace/ui_audit.py, nearby tests and README/skill usage only.
2. T-source-baseline (task_067_003_002) — independently deliver read-only tracked scope inventory, actual template/asset dependencies, representative pinned detector semantics, coverage limitations and provenance under docs/feature_artifacts/feat_067_003/source-baseline/. The Task body was revised to avoid overlapping runner ownership. No runner or product source edits.
3. T-browser-evidence (task_067_003_003, depends on 001) — reusable actual-source fixture and report with desktop/narrow, keyboard/focus, accessibility, loading/empty/error/recovery examples; current full source scan through runner and pilot baseline comparison, actual archived critique and audit, material dispositions and exclusions. Own fixture and evidence outside source-baseline/ and focused browser tests. No UI changes.
4. T-verification-proof (task_067_003_004, depends on 001, 002 and 003) — independently reproduce runner and real browser evidence, verify negative paths and fresh rerun, check artifact-to-source freshness and existing publication/functional tests, reconcile Workspace and native Code model/contract with real implementation and verify navigation and normal/failure flows. Own final verification artifacts and design/model reconciliation.

All four Task metadata explicitly assign skills/ui-design/SKILL.md. Architecture proposal commit 46949e989af2356f2f9b828a4e2a2268658434ee updates Workspace DESIGN.md and model.dsl. Lead reviewed the new requirement/decision, behavior flow, existing native Workspace Code ownership and higher-level model boundaries; planned new runner symbols are assigned to proof for source-linked reconciliation. Architect publication of the exact final plan/design/model references remains required before dispatch. Implementation and navigation verification are pending Task delivery.


## Risks & upward questions

Canonical prerequisites are satisfied with bootstrap revision 6 and the approved existing local artifacts. No new installation authorization is required for existing-tool verification. Package review remains acquisition_incomplete for unsupported native/source acquisition; record the limitation as informational. Engine findings are limited (e.g. no demonstrated JavaScript DOM rule coverage, template stylesheet resolution gaps). Browser scenarios use local Linux Chromium with synthetic data; no downstream-platform or comprehensive accessibility conformance claim. A later UI Feature owns substantive visual remediation. Plan approval and architecture review remain separate from delivery.

## Decision log

None yet.

- `dec_001` · 2026-12-22 · Feature Architect · **Architecture and validation**
  Chose Use on-demand Workspace advisory audit tooling with explicit scoped inputs and existing visual context; retain existing delivery gates..
  Rationale: The completed pilot shows actual native detect/context/lookup verbs and limited static coverage; the existing scoped skill and Workspace component already own context, while real browser evidence and independent review supply qualitative and technical assessment. Bounded evidence can be stored in existing Git work artifacts without a new state store or deployment.
  Honors: Epic success criterion 3; existing dependency/bootstrap authority, visual-context ownership, architecture depth and advisory finding policy..

- `dec_002` · 2026-12-22 · Feature Architect · **Task breakdown**
  Chose Retain one runner implementation owner and repurpose the concurrent duplicate runner Task as a bounded source inventory and native baseline evidence owner. Independent verification depends on all three evidence/implementation Tasks..
  Rationale: Task 001 and 002 were minted simultaneously by Feature roles. Revised unstarted Task 002 via revise_task at 8d1f089f to restrict it to source-baseline/ evidence; Task 001 alone owns runner source/tests/usage. Task 003 uses runner for current source and rendered evidence. Task 004 independently verifies all three and reconciles native source-linked Code. This preserves useful coverage without competing product writers.
  Honors: Epic criterion 3, delegated Task ownership, advisory findings, independent proof and the existing architecture proposal. No new gate, dependency or product redesign..

- `dec_003` · 2026-12-22 · Feature Architect · **Task breakdown**
  Chose Make the previously planned runner, browser evidence and independent proof requirements explicit in their Task acceptance criteria, file ownership, test plans and out-of-scope sections before architecture publication..
  Rationale: Task bodies for 001, 003 and 004 had TBD acceptance/test sections despite detailed implementation notes. Revised these unstarted Task contracts at 9cfe69f6d41ab5487d2e2d265bf3dd45d722b6f6, d24a66aec56184636e0c6194deb31892d47ede88 and 2ca68f2bdf910c1981093fef410193954ffea357. Task 002 retains its source-baseline-only contract. Reviewed root DESIGN.md and relevant Workspace, Task and War Room boundaries, the proposal diff (46949e989af2356f2f9b828a4e2a2268658434ee), landscape/context/container/component views, and native cascade-workspace-code ownership and source-linked visual-context nodes. The existing deployment, caller and UI boundaries cover this proposal; Workspace owns the new requirements and flow. Task 004 explicitly owns post-implementation source contract, exact declaration anchors, actual navigation, normal/failure traces and evidence reconciliation. No further design/model edits are necessary for the proposal. Actual runner/browser and native Code integration validation await Task delivery.
  Honors: Existing feature acceptance and architecture plan, explicit UI skill assignment, delegated ownership, advisory policy and revision-pinned publication..

## Closeout

Completed child work: `task_067_003_001` (Build bounded pinned advisory UI audit runner), `task_067_003_002` (Implement bounded reproducible advisory UI audit runner), `task_067_003_003` (Capture reproducible War Room browser and advisory findings), `task_067_003_004` (Independently verify advisory audit evidence and pinned Code navigation).
