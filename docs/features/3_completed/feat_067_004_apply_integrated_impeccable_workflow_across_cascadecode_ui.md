---
id: feat_067_004
title: Apply integrated Impeccable workflow across CascadeCode UI
tier: feature
status: completed
parent: epic_067
children:
- task_067_004_001
- task_067_004_002
- task_067_004_003
- task_067_004_004
- task_067_004_005
- task_067_004_006
- task_067_004_007
- task_067_004_008
- task_067_004_009
- task_067_004_010
- task_067_004_011
- task_067_004_012
- task_067_004_013
- task_067_004_014
depends_on:
- feat_067_001
- feat_067_002
- feat_067_003
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 3aa688cb136a8cb9125f03fc5961884671b906cb
created: '2026-12-21'
updated: '2026-12-23'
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
approved_at: '2026-12-21T22:23:35.262207+00:00'
---
# Apply integrated Impeccable workflow across CascadeCode UI

## Parent Epic

epic_067

## Scope

## Intent
Use the delivered integration to improve CascadeCode's existing UI systematically. Own success criterion 4 and the integrated delivery proof in criterion 5. This is the dedicated late Feature; start only after all three core Features have verified delivery.

## Scope and Task allocation
Inventory all existing surfaces and shared components, then group bounded work:
- T-shared-visuals: shared styles, typography, controls and responsive foundations; sole writer for shared style rules while other groups coordinate requests.
- T-work-navigation: boards, War Room shell, agent chat, planning and comparison views.
- T-operator-panels: review/recovery panels, dialogs, forms, notifications and relevant settings.
- T-architecture-ui: architecture/C4 navigation and source inspection.
- T-independent-ui-proof: integrated browser/audit/functional verification, documentation and C4 reconciliation.
These are named planning responsibilities; Feature planners may split groups for safe ownership but must retain full inventory coverage and a separate independent proof Task.

### Experience and surface coverage

Confirmed product brief from PRODUCT.md and explicit cascade/war_room/UI-DESIGN.md: engineering operators and maintainers in Operate mode monitoring work, examining precise evidence and choosing explicit authorized actions. Inherit current visual identity, controls, dark board and light/dark plan. Reviewed assigned UI adapter and pinned archived shape guidance; existing parent decisions settle the brief. Use production assets, realistic synthetic data, 1440×900 and 390×900, both plan themes, exact revision/path/role evidence, representative loading, empty, pending, refusal/recovery, permission-disabled and successful states. Measure readable hierarchy, keyboard/focus continuity, overflow, status, target size/spacing, contrast, zoom and reduced motion as applicable. Document scope and limitations.

Qualified baseline 99fb7d8c contains independent proof 4fb37727. Consume docs/feature_artifacts/feat_067_003/{source-baseline,browser,independent}/REPORT.md and README Advisory static UI audit. Baseline 25/25 owned scans, 14 case keys, 58 fresh screenshot hashes with six retained, 56 locator observations; two warning-level side accents. Native coverage limited for JS DOM/raw templates. Synthetic browser coverage and degraded single-context critique do not establish live mutation, full accessibility or physical touch/screen reader coverage. Capture additional actual rendered before states for uncovered surfaces and after states on delivered bytes.

| File(s) under cascade/war_room | Owner | Initial finding or baseline and states |
|---|---|---|
| static/war_room.js, static/index.html, templates/war_room.html | 001 | F5 recovery host focus, F7 board load/error; board backlog/active/merged, attention, shell, chat live/historical, settings/dialog and notifications |
| static/plan_viewer.js, templates/plan_viewer.html | 001 | F6 missing plan, D1/D2 compose/thread, plan approval, draft/accepted comparison, paired C4, error and restored viewport |
| static/board_focus.js, panel_resizing.js, backlog_priority_ui.js | 001 | Extended baseline for collapse/focus/reordering/resize/narrow overflow |
| static/dependency_review_ui.js, dependency_status_ui.js | 002 | F1–F5 size, proximity, concurrent intent, first action, focus; populated/empty, approval/retry exact evidence |
| static/provider_recovery_dialog_ui.js, activation_dialog_ui.js, brief_defaults_ui.js | 002 | Loading/offline/current inventory, refusal, exact selection, activation/brief settings; F5 with 001 |
| static/operator_decision_ui.js, open_reviews_pane.js, epic_close_review_ui.js | 002 | Review/cancellation/request, pending/blocked/refused/success, exact authority |
| static/epic_plan_readiness_ui.js, feature_readiness_ui.js, audit_status_ui.js, branch_sync_ui.js | 002 | Readiness, audit, sync, blocked action and refresh errors; extended baseline |
| static/architecture_tab.js | 003 | Catalog/branch, loading/stale/refused snapshot, Explore/Level up, deep link, source/design preview and cache |
| static/{war_room,plan_viewer,dependency_review,architecture_tab}.css | 004 | Common typography/spacing/controls/focus/responsive/contrast; F1 and D1/D2 scoped review |
| static/vendor/{marked.min.js,mermaid.min.js} | 005 inventory | Vendored exclusion; verify rendered consumers and unchanged vendor bytes |
| All owned static/template inputs and relevant API response contracts | 005 | Independent integrated proof across matrix on exact candidate, with initial finding, disposition, evidence, owner and no-change rationale for each row |

001 owns host JS/markup including provider glue and comparison. 002 owns modular operator widgets. 003 owns architecture_tab.js. 004 alone writes all CSS, explicit visual specification and final model/design, incorporating requests and actual symbol changes from 001–003. 005 owns independent verification and guidance. Preserve existing API, authority, operator control and dependency scope.

## Acceptance criteria
1. Establish a surface/component coverage matrix mapped to real files, fixture/data/state, owner, initial finding and disposition. Include every surface above; justify intentional no-change components. Capture real rendered before evidence.
2. Use delivered skills and verification tooling at their pinned versions, including critique and audit. Select polish/layout/typeset/clarify/adapt/distill/harden only where findings justify them.
3. Deliver substantive verified improvements across the inventory, prioritizing accessibility, hierarchy/readability, consistency, focus/keyboard, screen-size adaptation and loading/empty/error/recovery. A report-only delivery fails.
4. Preserve operational functionality, action/API semantics, human control and visual identity. Broad redesign or changed durable choices requires normal approval/amendment.
5. Resolve material in-scope findings. Record remaining severity, rationale, owner and impact; material unresolved acceptance gaps block completion.
6. Coordinate shared style ownership and test integrated behavior at representative desktop and narrow sizes with real data/states. Retain before/after browser evidence and rerun audits plus focused existing functional tests.
7. T-independent-ui-proof proves actual planning -> assigned skills -> implementation -> independent review -> integration -> closeout; evidence from the configured provider paths must distinguish executed from untested paths.
8. Reconcile visual specification, affected owning designs, native Code views/source contracts and links against final symbols. Exercise architecture context -> container -> component -> Code, Level up, deep-link restoration and pinned source opening; verify stale links after renames/removals, normal and failure/isolation behavior, warm artifact reuse and render bounds. Measure observed performance without a universal latency claim.
9. Finish repeatable user setup/use/maintenance guidance and known limitations; prove architecture docs and non-UI workflows remain intact.

## Architecture

Committed proposal 203a0387adc97d25c2ac61434808f21e0295f665: cascade/war_room/DESIGN.md (REQ-WARROOM-PRESENTATION-001, DEC-WARROOM-PRESENTATION-001) and architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}; eight actual Function anchors and nine relationships. The Dashboard Code view connects bootstrapPlanViewer to initEpicPlanReadinessChrome and initFeaturePlanApprovalChrome. Each branch requires the corresponding tier and readiness payload.

| Level/view | Proposed change, source owner and verification |
|---|---|
| cascade-landscape / cascade-context | Root DESIGN/model reviewed at pinned ancestor 0e0435fa1; same operator, Cascade, repo and provider boundaries, so no model change. |
| cascade-containers | Existing War Room UI/API container, canonical service and Git/render storage boundaries unchanged; no deployment or persistence change. |
| cascade-war-room-components | Existing Dashboard, architecture browser, diagram review and HTTP components own presentation; no component moves. Verify drill-down. |
| cascade-dashboard-code | 001 owns war_room.js loadBoardView, reportBoardLoadFailure, changeProviderRecovery, updateProviderRecoveryDialogState and plan_viewer.js bootstrapPlanViewer. 002 owns dependency_review_ui.js renderInto/runAction/appendDependency and operator widget anchors. Proposal adds failure/bootstrap/provider/feedback nodes. 004 reconciles actual declaration/caller/path metadata. |
| cascade-architecture-browser-code | 003 owns architecture_tab.js createController, loadSnapshot, renderTargetDetail, openDocumentResource, linked to server create_snapshot/snapshot_projection/resource_bytes. Proposal adds snapshot/detail/document nodes; 004 reconciles exact metadata. |
| cascade-diagram-review-code | 001 owns plan_viewer.js initPairedC4Review, createPairedNavigation and existing SVG viewer; retain existing native view; 004 reconciles relevant changed symbols. |
| cascade-war-room-http-code | 002 checks retained handle_ping_team, handle_installation_approval, review/operator route anchors; server action semantics remain canonical. 004 reconciles source links. |
| Supplementary behavior | War Room design adds canonical read→presentation→explicit action→pending→result or refusal→reconcile/re-read flow, local focus/view state, retained dependency identity and obsolete generation refusal. Verify normal and failure/reload against actual source and existing tests. |

Reviewed root DESIGN, War Room visual/dependency/review/C4 sections, current symbols, model/view inventory and source contract; source contract validation of the initial proposal succeeded (572 elements, 779 relationships), git diff --check passed. Pinned local Structurizr validator (structurizr/structurizr@sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c, offline network, CPU 2, memory 1536m, PID 256, read-only model mount) exited 0 for the proposal. Full supported local rendering and actual navigation remain explicit Task 004/005 acceptance. Verify actual native declaration kind, parent/source/symbol, connected views, context→container→component→Code, Level up, deep-link and pinned source, renamed/deleted symbol and changed component ownership refusal, failure/isolation, warm reuse and unchanged render bounds. No accepted snapshot rewritten. 004 reconciles final source and owning design; 005 independently records exact revision, measurement and dispositions.

## Data structures

Existing canonical projections, receipts, identities, opaque snapshot/source references and display-local focus/view state; no schema changes proposed.

## API contracts

Preserve exact action payloads, human authority, independent approval/retry eligibility and existing routes. Retry has durable Epic/request identity: ambiguous transport retains the submitted ID, acknowledged completion retires that identity. Approval POST has independent receipts and no retry-ID deduplication guarantee. The Epic owner disposition confirms the existing exact binding/revision validation and serialized continuation. Presentation reconciliation under F3 must preserve saved-approval versus blocked-verification feedback. Synthetic replay verifies exercised payloads and states.

Active Epic Plan dependency review consumes the same canonical software projection as Board: `/api/doc/{epicId}` exposes `meta.software_dependency_status` through `work_meta_to_dict` in `cascade/war_room/serialize.py`. The baseline Plan bootstrap reads `meta.dependency_status`, which is a distinct work-item dependency contract. Task 001 owns the Plan host correction and preserves the readiness mount callback, Task 002 uses the canonical software projection for post-overlap reconciliation, Task 004 reconciles delivered source/design relationships, and Task 005 independently verifies ordinary Plan bootstrap and Board projection parity, absence handling, and readiness reconciliation. This uses the existing read route and preserves action authority and payloads.

## Logic flow

```mermaid
flowchart TD
  A[Qualified baseline] --> B[001 Work navigation]
  A --> C[002 Operator panels]
  A --> D[003 Architecture browser]
  B --> E[004 Shared visual and model writer]
  C --> E
  D --> E
  E --> F[005 Independent candidate verification]
  F --> G{Material gaps resolved?}
  G -->|Yes| H[Normal integration and closeout]
  G -->|No| I[Owner repair]
  I --> F
```

## Task breakdown
- task_067_004_014
- task_067_004_013
- task_067_004_012
- task_067_004_011
- task_067_004_010
- task_067_004_009
- task_067_004_008

- task_067_004_001 — Work navigation; no predecessors.
- task_067_004_002 — Operator panels; no predecessors.
- task_067_004_003 — Architecture browser; no predecessors.
- task_067_004_004 — Sole shared visuals and design/model writer; depends on 001–003.
- task_067_004_005 — Independent proof; depends on 004.
- task_067_004_006 — Scoped Board lens keyboard repair; depends on 005.
- task_067_004_007 — Independent targeted verification on the repaired candidate; depends on 006.
- task_067_004_008 — Isolated provider fixtures for priority API and browser lifecycle; depends on 007.
- task_067_004_009 — Historical reconstruction provenance and current owner checks; depends on 007.
- task_067_004_010 — Independent integrated repair verification; depends on 008 and 009.
- task_067_004_011 — Lifecycle and Watchdog fixture contract repair; depends on 010.
- task_067_004_012 — Local War Room Context evidence wrapping; depends on 010.
- task_067_004_013 — Independent final integrated verification; depends on 011 and 012.

All seven persisted Tasks contain skills/ui-design/SKILL.md in metadata and mirrored Skills. 001–003 own disjoint product files. 004 consumes requests and updated source anchors. 005 verifies the initial integrated candidate independently and captures project usage guidance and limitations. 006 owns the sequential narrow repair and any directly affected local CSS/design/model changes after 005; 007 independently verifies the repaired candidate and dispositions. The Feature Architect refreshes revision-pinned planning architecture publication against the current canonical plan and integrated artifacts before dispatch of each newly eligible Task; preserve prior publications and execution receipts. Record the actual planning, assignment/loading, implementation, review, integration and closeout path.

## Risks & upward questions

F3 owner disposition (dec_005; Epic revision 1f79a11ca85629ed23b38bea96f9dfc4412eb63a, docs/epic_artifacts/epic_067_f3_disposition.md) is final on current evidence: 49 focused HTTP/UI/resume/approval/operation-authority/cross-process tests passed. Deferred UI transports reproduced newer approval revision 5 followed by older retry revision 4 being applied to the display. Task 002 owns presentation reconciliation; Task 004 reconciles the actual lifecycle, design and native Code/source anchors; Task 005 independently verifies the integrated candidate. Verify reversed success/refusal completion, same-revision changed evidence, rerender/detachment, canonical reconciliation after overlap, saved approval versus blocked verification feedback, exact payloads/eligibility, ambiguous retry retaining its ID, acknowledged retry taking a fresh ID and cleanup scoped to the submitted identity. Manifest revision alone cannot order all evidence. Preserve existing server authority and operation-lock behavior. Material stale-projection repair remains pending candidate evidence. F1/F2/F4–F7 are in-scope experience findings; D1/D2 are advisory scoped exceptions to revisit in rendered states, no suppression. Approved dependency pins current, no setup. Material gaps block normal closeout.

### Independent keyboard lens finding and scoped repair

Task 005 reproduced a material P2 gap at candidate e8bcdfaf (product and model bytes matching 8e9a962f): a backlog Feature row is a non-focusable DIV, with only View plan exposed to the keyboard; clicking its title selects the Feature lens and reveals Tasks. Integration source confirms the click-only path in `war_room.js::buildRow`, with analogous Epic lens behavior, also present at baseline 99fb7d8c. Lens selection is presentation-only and separate from team attachment and lifecycle actions. This falls under acceptance 3, 5 and 6 and REQ-WARROOM-PRESENTATION-001. Task 001 is completed, so a bounded work-navigation fixer follows Task 005's original independent delivery, then a separate independent targeted verification follows the fixer. Keep existing delivery receipts, full Task 005 evidence and explicit UI skill assignments. The fixer owns only the lens interaction and necessary local shared CSS, focused tests and any directly affected architecture/source links; verify keyboard access, selected state, toggling and focus continuity after rerender at 1440×900 and 390×900, pointer parity, nested action isolation, and focused board read scope without mutation or team attachment. Preserve existing drag/reordering, lazy disclosure and authority semantics.

Architecture impact: reviewed root and War Room DESIGN, dashboard code view and actual `buildRow`, `BoardFocusApi.toggleFeatureSelection`, `toggleEpicSelection`, `refreshBoard` and `loadBoardView`. Landscape/context, container and component views retain existing actors, runtime boundaries, data and ownership. Existing Dashboard Code anchors describe focus-scoped reads and obsolete response refusal; REQ-WARROOM-REFRESH-002 and REQ-WARROOM-PRESENTATION-001 already require presentation-only scope and visible focus/refresh continuity. The planning repair requires no new boundary, durable state or API. The fixer reconciles the owning design and Dashboard Code/source contract if actual new significant symbols or relationships require it, and records a concrete no-change reason for any unchanged level. Independent verification checks exact source links and navigation with normal selection, deselection and failed/obsolete refresh behavior. No snapshot is rewritten.

Open Reviews responsive acceptance is resolved on integrated candidate `4b68511d00542ef5fa0bc75cb0772d89d6a21ae0`. PR #359 merged to main at `de7da6d13eaf8626f064c46c4b0dd915876e3c36`, which is an ancestor of the candidate. The accepted test blob matches main and the integration diff from `eb20f9973` contains only the responsive test. All six responsive tests passed in 6.11s; six production Board disclosure cases passed with pointer and keyboard at 1440×900, 720×900 and 390×900, zero initial review GETs, one GET on opening, enabled and keyboard-reachable Refresh, a second GET on explicit refresh and stable expanded geometry without overflow. Evidence is committed at `e967ccbc1` in `docs/feature_artifacts/feat_067_004/responsive-acceptance/REPORT.md`. Preserve the original Task 005 and Task 007 independent evidence and architecture receipts. Existing owner handoffs remain open for issue #360 (eleven priority API cases), issue #362 (four lifecycle cases) and issue #361 (three historical comparisons plus base-view owner assertion), under their existing reviewed correction/integration/rerun or accountable disposition requirements. Feature-wide acceptance remains open.

### Internal acceptance repairs for remaining verification gaps

Epic decision dec_005 and operator authorization move issues [#360](https://github.com/vincentc-b/CascadeCode/issues/360), [#362](https://github.com/vincentc-b/CascadeCode/issues/362) and [#361](https://github.com/vincentc-b/CascadeCode/issues/361) into this active Feature under acceptance 4, 5, 7, 8 and 9. Preserve completed Tasks 001–007, dec_009, dec_010, accepted PR #359 ancestry and the original reports. These repair Tasks address test setup and historical evidence validation; if investigation reveals a material production defect, report actual evidence to the Feature Lead for scope disposition before modifying production. Issues remain evidence references pending verified delivery.

- 008 owns isolated provider fixture setup for all eleven priority API cases and four browser lifecycle cases. Capture actual typed refusal details in the exact four nodes before changing setup. Reuse tests/support.py's deterministic configure_dispatch_provider/accepted_activation_selection as applicable before real approve_feature and activate_epic, preserving real preflight/receipts, lifecycle transitions and browser checks. Keep fixture-local monkeypatches and temporary config; no real provider install/configuration, fake admission or assertion removal. Include direct callers of shared helpers where necessary; verify focused setup/approval/activation negatives and scenario restart.
- 009 owns historical reconstruction test provenance and current model owner assertion. Establish exact source/revision provenance of manifest inputs, exported stable IDs and view keys, each report artifact and review-unit registry from Git blobs; verify hashes and commit/path existence against declared revisions. Distinguish pinned historical epic_064 owner from legitimate current contract ownership and validate current owner/fragment/view/integrity linkage. Preserve immutable historical exports, reports, manifest and review-units; no regeneration, hash rebaseline, blanket skip or hardcoded new delivery owner. Unexplained provenance fails with precise diagnostics and accountable evidence. Include missing-revision, corruption and incorrect-owner negative checks. Execute all seven final reconstruction and all five reconstructed design cases.
- 010 independently verifies both merged repair candidates. Execute all eleven priority API cases, exact four lifecycle browser nodes, all seven final reconstruction and five reconstructed design cases, shared-helper/regression negatives and preserved responsive/K1 evidence on exact integrated revision. Independently trace actual normal/refusal/restart behavior and current/pinned C4 identity; no implementation edits. Retain explicit UI adapter metadata and mirror for independent browser verification, actual rendered/interaction evidence and limitations. Require actual executions without skips, xfails or weakened gates; route findings for supervised repair. Close only with exact candidate evidence and accountable dispositions.

Architecture impact inventory for this proposal (test-only ownership and acceptance verification):

| Level/view | Reviewed boundary, affected source and verification |
|---|---|
| cascade-landscape / cascade-context | Root DESIGN.md and current C4 model: actors, external provider/forge/repository responsibility unchanged because fixtures simulate isolated inventory evidence and provenance checks read Git. 008/009 verify no product/model diff; 010 independently confirms. |
| cascade-containers | Existing supervisor, HTTP/UI, CLI, repository/checkpoint boundaries and persistence unchanged; temp fixture configuration and read-only historical blobs add no runtime container/state. Trace real admission and approval receipt/persistence/restart. |
| cascade-supervisor-components / cascade-team-components | cascade/DESIGN.md approval authority, cascade/feature/DESIGN.md approval evidence, cascade/watchdog/DESIGN.md accepted-selection fence and dispatch ownership, cascade/workspace/DESIGN.md provenance remain authoritative. No new production collaborators; 008 exercises real approval/dispatch, 009 validates provenance and owner, 010 checks normal/refusal/restart. |
| cascade-war-room-components | cascade/war_room/DESIGN.md open reviews, readiness, refresh and integrated C4 navigation; same UI/HTTP owners. 008 preserves branch-sync and review browser interactions and HTTP assertions, 010 verifies on delivered candidate. |
| cascade-approval-code / cascade-watchdog-code / cascade-feature-code / cascade-teams-code | Existing anchors approvals.py::approve_feature, _require_approval_selections, watchdog/dispatch.py::activate_epic/_activate_epic, feature approval_evidence and team review evidence remain applicable. Fixture setup is not a production component; no new Code nodes needed. 008 exercises real gate/error evidence and 010 independently checks source anchors and persisted selection/receipt lifecycle. |
| cascade-workspace-code / cascade-war-room-http-code / cascade-dashboard-code / cascade-architecture-browser-code | Existing Workspace validate_c4_workspace and historical reconciliation build_acceptance_summary contracts, Git pinned artifact reads, War Room open-review GET, branch-sync/review UI and architecture pinned source paths. 009 validates correct historical/current identities and negative cases without mutating accepted bytes; 010 checks current source contract, pinned Git blobs, retained navigation evidence and changed source links if any. No view changes proposed because test assertions exercise the existing runtime boundaries. |
| Supplementary behavior | Existing approval sequence in cascade/DESIGN.md, watchdog activation/restart, War Room review/refresh and Workspace C4 contract describe the traversed normal/refusal/restart path. No change to production flow or owning DESIGN proposed; 010 traces real approval/activation, receipt and browser refresh/restart, and historical digest/refusal separately against source. |

Feature Lead review of the current root, Cascade, Feature, Watchdog, War Room and Workspace designs and view/source inventory confirms test-only scope. No owning DESIGN or C4 model edits proposed because no current runtime behavior, durable choice, public interface, source declaration or owner is being altered. Feature Architect reviews the full inventory and exact proposal, validates source closure and publishes the exact canonical plan/current artifacts before dispatch; if actual scope exceeds test-only changes, revise plan and publication through owning workflow. Existing design requirements, native Code links, source validation/navigation evidence and prior accepted publication receipts remain inspectable. Final independent report reconciles proposal against actual diff and records all checks and gaps. Retain true configured-provider limitations of prior independent UI evidence; deterministic test fixtures establish test admission coverage.

### Final acceptance follow-ups (Epic dec_012)

Task 010 merged at c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28. Its independent evidence at a16baf8e6 and docs/feature_artifacts/feat_067_004/acceptance-repair-verification/REPORT.md establishes 27/27 original cases passing on 63e957e092938e0b4c390309324ab58de55bf78c, responsive and focused K1 proof, native C4 navigation after a bounded retry, and 83 historical provenance rows. Preserve all ten completed Tasks, dec_009/010, immutable historical artifacts and the recorded historical source-label deficiency and 2,021 unresolved entries. The additional rollup and dispatch checks failed under legacy fixture contracts; the production gate evidence is correct. The independent blocked-close follow-up reproduced a material P2 desktop text collision (35.22px into Board/accountability text) and P3 narrow gutter spill (5.22px). Epic dec_012 and its owned contract at 9ba8e2d4b authorize all three repairs under the current Feature criteria 3–9.

- 011 — bounded fixture writer, depends on completed 010. Repair the direct approval-to-rollup scenario to use current-generation accepted review evidence and real intended Epic target Git ancestry at a deterministic isolated forge observation boundary. Retain closed-only refusal and all original assertions (both Feature rollups, dependency release, exactly-once events, Epic rollup, restart); exercise missing/stale/mismatched acceptance and absent-target refusal. Separate stale approval after model mutation (not_approved, no side effects) from actual unavailable selected model under a current approval (provider_preflight_blocked), retain manual/automatic Feature and Task checks, exact preflight identity and no events/transition. Restore current approval/available inventory for positive paths. No simulated gate outcome, closure disposition substitute, provider install or production authority changes.
- 012 — sole scoped shared Context CSS writer, depends on 010, explicit UI adapter. Existing Operate surface for engineering operators monitoring blocked Epic close, accountabilities and flight evidence. Current UI-DESIGN requires long evidence wrapping and exact copied identifiers. Repair #epic-room-review-state, #flight-report-body and .flight-path-list and their local Context layout as needed, using existing styles/tokens; preserve exact text/copy, links, visible hierarchy, Finish close and focus, refresh and action payloads. Reproduce original collision and verify actual production rendered pending/blocked/empty/overlap paths and long identifiers at 1440×900, 720×900 and 390×900, including local element and adjacent column geometry, page width, keyboard access and responsive resize. No truncation/hiding evidence, new interaction or broad restyle. Follow pinned adapter context, critique/audit/appropriate refinement and before/after evidence.
- 013 — separate independent verifier, depends on integrated 011 and 012, explicit UI adapter. Rerun exact rollup and dispatch nodes, both old and repaired denial/positive branches, shared fixture/authority negatives, all 27 original cases (11 priority, four exact browser lifecycle, seven final reconstruction and five reconstructed design), affected shared War Room browser/HTTP/responsive and K1 checks. Reproduce/verify both measured wrapping findings with actual Chromium, exact text, no cross-column overlap, no local/page overflow, action/focus continuity, real fixture endpoint/Node assertions and source hashes. Retain prior broad matrix/limitations, actual Code navigation and pinned source, warm reuse and render bounds evidence; validate final source contract, design and UI-DESIGN and source anchors with fresh relevant navigation after CSS change. No implementation edits. Record exact integrated revision and source digests, actual command outcomes including failures and skips, independent dispositions. Material gaps require owning disposition before final Feature acceptance. Close original issues only after verified delivery or authoritative disposition; then managed Feature integration review via normal publication/rollup.

Architecture impact and planned verification, reviewed on completed 010 candidate 3b1cd5990:

| Level/view | Current ownership, source anchor and change reasoning |
|---|---|
| cascade-landscape / cascade-context | Root DESIGN and existing external forge/provider/operator/repository actors; isolated fixture observation and local visual wrapping introduce no actors or external interaction. No change. |
| cascade-containers | Same supervisor, War Room browser/HTTP, canonical Git/checkpoint storage and renderer boundaries. Test evidence resides in temporary repositories; CSS changes only layout. No change. |
| cascade-supervisor-components / cascade-team-components | Cascade and Feature DESIGN REQ-REVIEW-DELIVERY-001, REQ-FEATURE-APPROVAL-001; Watchdog DESIGN REQ-WATCHDOG-MODEL-001. Existing approval, review, completion and dispatch responsibilities retained. 011 exercises existing persisted generation/receipt, ancestry and restart/idempotence. No change. |
| cascade-war-room-components | War Room DESIGN REQ-WARROOM-PRESENTATION-001 and explicit UI-DESIGN evidence wrap rule; current Dashboard owns Context rendering. 012 local CSS changes only text line breaking, no new collaborators or state. 013 independently verifies actual rendered states. No change. |
| cascade-approval-code / cascade-watchdog-code / cascade-feature-code / cascade-teams-code / cascade-boss-code | approvals.py approve_feature/_require_approval_selections, watchdog/dispatch.py dispatch_feature/dispatch_task, review.py feature_delivery_view/_accept_current_review_generation, completion_reconcile.py reconcile_completion_with_prompts, task_rollup.py record_upstream_review_observation and existing review/dispatch Code anchors remain authoritative. 011/013 trace actual refusal before effects, accepted-current-generation with target ancestry, event persistence, restart. No source declaration or interface changes. |
| cascade-dashboard-code / cascade-war-room-http-code / cascade-architecture-browser-code / cascade-workspace-code | war_room.js appendAccountableReviewState/renderFlightReport/refreshFlightReport and refreshBoard/loadBoardView/reportBoardLoadFailure, existing HTTP GET and explicit close control, architecture snapshot/pinned-source and validate_c4_workspace anchors. CSS-only repair keeps these functions and data unchanged; existing Dashboard Code models read/presentation/recovery, no extra CSS Code node. 013 checks geometry, exact text, keyboard, source closure and native journey. |
| Supplementary behavior | Existing Cascade DESIGN approval and current-generation/target/completion projection diagrams, Watchdog dispatch/restart, War Room presentation/read/explicit-action/reconcile and Workspace C4 source contract describe normal/refusal/restart. 011/013 preserve cold and resumed refusal/acceptance sequencing; 012 demonstrates responsive layout only. No new flow or persistence. |

No proposed owning DESIGN, UI-DESIGN or model changes: current requirements describe real authority and exact evidence wrapping, and each proposed edit enforces those requirements within existing boundaries. Review exact test/CSS scope and actual diff before closeout; revise model/design and source navigation only if implementation meaningfully changes runtime contracts. Feature Architect independently reviews plan, actual source links, all C4 levels and current publication digests. Both role approvals and revision-pinned READY gate required before normal supervised dispatch. No acceptance claim from Task 010 alone.

## Decision log

- `dec_001` · 2026-12-22 · Feature Architect · **Scope and Task allocation**
  Chose Disjoint component files in Tasks 001–003; Task 004 sole stylesheet, visual-document and final architecture model writer after all three; Task 005 independently verifies exact integrated candidate..
  Rationale: Avoid concurrent edits to shared host files and CSS; include all 25 owned inputs and affected server contracts, with actual before/after and explicit no-change evidence. Preserve the incumbent Operate experience and parent scope.
  Honors: Feature acceptance 1–9 and parent late-feature contract; skills/UI adapter metadata on every Task..

- `dec_002` · 2026-12-22 · Feature Architect · **Architecture**
  Chose Approve proposal for planning at f66de61947fe2076fd31767f4e8bf5bbffd3a21b with existing container/component boundaries and expanded native Dashboard/Architecture browser Code anchors; 004 reconciles exact candidate and 005 independently verifies navigation, source contract and recovery..
  Rationale: Existing operational routes and persistent authority cover the scoped change. Existing real symbols document feedback and pinned source collaboration; actual render and interaction remain delivery verification.
  Honors: Feature acceptance 8, design implementation-depth contract, revision-pinned publication workflow..

- `dec_003` · 2026-12-22 · Feature Architect · **Risks & upward questions**
  Chose Treat F1–F7/D1–D2 as advisory observations. F3 concurrent approval/retry semantics is routed to Epic runtime owner; UI tasks preserve exact bindings, IDs, eligibility and authority. F1/F2/F4–F7 are targeted experience work, D1/D2 receive scoped rendered disposition..
  Rationale: Synthetic UI reproduction establishes current presentation behavior; actual concurrency safety and authorization are owned by the runtime service. Do not infer authority or suppress warnings from detector results.
  Honors: Feature acceptance 3–6, approved human control and core delivery boundaries..

- `dec_004` · 2026-12-22 · Feature Architect · **Architecture**
  Chose Pin the corrected Dashboard Code proposal at 203a0387adc97d25c2ac61434808f21e0295f665..
  Rationale: The plan viewer mounts separate Epic and Feature approval controls after checking the tier and readiness payload. The two source-backed relationships complete the existing Dashboard view within its current component boundary.
  Honors: Feature acceptance 8 and the revision-pinned architecture review..

- `dec_005` · 2026-12-22 · Feature Lead · **Risks & upward questions / F3 disposition**
  Chose Accept the Epic source-backed disposition at 38660d4b. Task 002 owns stale client projection reconciliation, and Task 005 independently verifies the final candidate. Preserve independent approval/retry eligibility, exact manifest/binding and action payloads, human authority, ambiguous retry identity, and saved-approval continuation failure feedback..
  Rationale: Deployed main 09d9ee00 validates exact manifest and binding under dependency_state_lock, appends the approval receipt before continuation, and serializes continuation through the per-Epic operation lock with bounded refusal and current authority recheck. The existing DOM fixture reproduced onProjection applying [2,1] when newer approval projection settles before older retry projection. This is a material display/readiness regression within the existing presentation scope. Verify reverse completion, external rerender/detached host, stale refusals, and stale retry acknowledgement fencing. No server repair or change in authority is warranted by the evidence. Both Task handoffs were enqueued successfully.
  Honors: Feature acceptance 3–8 and dec_003; existing Task ownership, UI skills metadata, approved parent contract, separate independent verification and canonical human authority..

- `dec_006` · 2026-12-22 · Feature Lead · **Risks & upward questions / final F3 evidence**
  Chose Accept the completed Epic F3 source/test disposition at 1f79a11ca85629ed23b38bea96f9dfc4412eb63a, docs/epic_artifacts/epic_067_f3_disposition.md. Existing Task 002 implements client reconciliation, 004 reconciles its actual design and native Code lifecycle, and 005 independently verifies the integrated behavior..
  Rationale: 49 focused existing tests passed (28.89s). Deferred transports reproduce approval rev5 then retry rev4 being applied. Manifest revision alone cannot order same-revision evidence. Check reversed success/refusal ordering, same-revision change, detached/rerendered host, authoritative reconciliation, saved approval and blocked verification feedback, independent eligibility and exact payloads, ambiguous retry ID reuse and retirement scoped to submitted identity. Approval receipts are independent and server operation lock protects execution. Preserve canonical authority and existing Task boundaries.
  Honors: dec_003, dec_005, Feature acceptance 3–8, approved scope and existing UI skills, sole model/style writer and independent verification..

- `dec_007` · 2026-12-22 · Feature Lead · **API contracts / F3 canonical projection**
  Chose Correct the ordinary active Epic Plan mount in existing Task 001 to consume meta.software_dependency_status. Task 002 uses the same canonical GET field for overlap reconciliation; Tasks 004 and 005 reconcile architecture and independently prove the actual Plan and Board entry points..
  Rationale: Task 002 reported the mismatch. Integration dd70b6ef confirms work_meta_to_dict emits software_dependency_status for active Epics, Board consumes it, and bootstrapPlanViewer incorrectly reads meta.dependency_status. This blocks ordinary Plan dependency review and readiness updates even if the modular renderer is correct. Four owned handoffs were successfully enqueued. Preserve readinessMount, exact action semantics, independent eligibility, retry identity and existing API contracts.
  Honors: dec_005, dec_006, Feature acceptance 3–8, existing host/renderer ownership and sole shared design/model writer, independent proof..

- `dec_008` · 2026-12-22 · Feature Lead · **Independent keyboard lens finding and scoped repair**
  Chose Accept P2 keyboard lens access as a material in-scope acceptance gap. Preserve original completed and independent deliveries; a bounded post-005 work-navigation fixer and subsequent independent targeted verification will close it..
  Rationale: Task 005 reproduced the backlog Feature lens keyboard gap at 1440×900 and 390×900 on candidate e8bcdfaf. Integrated buildRow only wires click on a non-focusable DIV for Epic/Feature lenses. The same source behavior at baseline 99fb7d8c confirms an existing accessibility gap. Task 001 is terminal completed, so repair is delegated through a new scoped fixer with explicit UI skill and proof, preserving the read-only lens and team/authority semantics.
  Honors: Feature acceptance 3, 5, 6, 8; REQ-WARROOM-REFRESH-002 and REQ-WARROOM-PRESENTATION-001; existing Task independence, original merge receipts and unresolved Open Reviews handoff..

- `dec_009` · 2026-12-22 · Feature Lead · **Closeout / independently verified keyboard repair**
  Chose Accept the K1 material P2 Board lens keyboard finding as resolved on the integrated Task 006 and 007 candidate. All seven Tasks are completed; Feature-wide acceptance remains open for the existing external verification gaps..
  Rationale: Task 006 merged f7cef9cba2c94bcdebf4d3b561479ff4e6fa86d4; Task 007 merged 4fe639238d0febc299e5d7d0a57e1ee875b5fc88. At 7909a38b0, the product, test, design, model and skills bytes match 15268d159. The independent report docs/feature_artifacts/feat_067_004/keyboard-lens-verification/REPORT.md records 177 focused passes, native Tab/Enter/Space and pointer parity across six lane/state controls at 1440×900 and 390×900, focus restoration after read and removal, obsolete/failed/read retry, nested action isolation, exact reorder tokens and unchanged attached room with no lens mutation. Reviewed the integrated War Room DESIGN change against buildRow/renderBoard, existing read/recovery anchors and the retained UI-DESIGN token contract. Root design, C4 actors/containers/components and native model bytes are unchanged from the broad Task 005 candidate; existing Dashboard Code represents the focused read and failure/recovery collaboration. Independent evidence validates 591 elements, 810 relationships, 25 views, six source anchors, nine negative checks, actual context→Code/Level up/deep link/pinned source and bounded warm reuse. Preserve Task 005 broad production lazy-fetch, Plan/Board and F3 evidence and prior publication receipts. Synthetic Chromium and single-context review do not establish configured-provider, screen-reader, physical-touch or cross-browser coverage. Fresh forge inspection confirms PR359 OPEN/CLEAN with successful Recovery contract and no merge; issues360–362 remain open. Retain owner-controlled acceptance/guarded sync and affected exact-candidate reruns for six responsive tests and production disclosure, eleven priority API fixture cases, four lifecycle setup cases, and the three historical final-reconstruction comparisons plus base-view owner assertion (or accountable per-check dispositions for historical gaps). Preserve historical snapshots and existing ownership. No competing edits, duplicate tasks or provider setup.
  Honors: dec_008, Feature acceptance 3, 5–9; REQ-WARROOM-REFRESH-002 and REQ-WARROOM-PRESENTATION-001; independent verification, current architecture publication contract and Epic owner handoffs..

- `dec_010` · 2026-12-22 · Feature Lead · **Closeout / integrated Open Reviews responsive acceptance**
  Chose Accept the PR #359 responsive test handoff as resolved on integrated candidate 4b68511d00542ef5fa0bc75cb0772d89d6a21ae0. Keep Feature-wide acceptance open for the three remaining owner handoffs..
  Rationale: Accepted trunk merge de7da6d13eaf8626f064c46c4b0dd915876e3c36 is reachable; first-parent diff is only tests/war_room/test_responsive_layout.py, with the exact accepted blob 416df1a7779cfb46294ef2ba1212c6218b308859. Six responsive tests passed in 6.11s with zero skips. Six production-host disclosure cases passed in Chromium 156.0.8078.4 using the prior independent synthetic HTTP fixture at 1440×900, 720×900 and 390×900 with pointer and keyboard opening. Initially closed, visible summary, hidden Refresh and zero review GETs; opening issues one successful GET and exposes enabled Refresh; native Tab reaches Refresh after Enter opens; explicit Refresh issues a second successful GET. Region widths/order and document overflow bounds preserved. Evidence e967ccbc11696c8e1fdca79f493df2c5c24081ea, docs/feature_artifacts/feat_067_004/responsive-acceptance/REPORT.md, 33 matched tracked source hashes and screenshots. Reviewed root and War Room DESIGN, native details/summary, toggle and GET/status implementation; test-only diff leaves production, visual and C4 source/contract bytes identical so the published landscape/context, containers, components, Dashboard Code and refresh/recovery flow remain applicable. Retain the original independent evidence and its limitations. Issue #360 eleven priority API setup cases, #362 four lifecycle setup cases, and #361 three historical comparisons plus base-view owner assertion still require their existing owner correction/rerun or accountable disposition. No new provider or live lifecycle evidence.
  Honors: dec_008, dec_009, Feature acceptance 3, 5–9, REQ-WARROOM-REFRESH-002, REQ-WARROOM-PRESENTATION-001, original independent verification and existing Epic owner handoffs..

- `dec_011` · 2026-12-22 · Feature Lead · **Internal acceptance repairs for remaining verification gaps**
  Chose Assume ownership of issues #360, #362 and #361 through three bounded Tasks: isolated provider-fixture repair, historical provenance/current owner validation repair, and independent integrated verification following both. Preserve completed Tasks 001–007 and accepted keyboard/responsive evidence..
  Rationale: Human authorization and Epic dec_005 permit the smallest repair workflow within the current Feature. The remaining checks are test setup and revision provenance gaps; use real approval/activation and exact historical Git evidence, retain negative checks and current contract validation. All eleven priority, four lifecycle, seven final reconstruction and five reconstructed design cases must execute; evidence must be independently verified against the integrated revision. No provider installation, product authority changes or snapshot rewrite is needed within current scope. Escalate evidenced production defects before expanding scope.
  Honors: Feature acceptance 4, 5, 7, 8, 9; Epic dec_005; Feature dec_009/010; independent UI adapter assignment, current architecture proposal and publication workflow..

- `dec_012` · 2026-12-22 · Feature Lead · **Final acceptance follow-ups**
  Chose Own all three findings through one bounded lifecycle/Watchdog fixture writer, one local shared Context CSS writer, and a separate independent integrated verifier after both; retain all ten completed deliveries and previous accepted proofs..
  Rationale: Epic dec_012 and Task 010 independent evidence establish two legacy fixture contract failures and material P2 desktop evidence overlap plus P3 gutter spill. Current production review/approval gates are correct, and the existing UI-DESIGN requires wrapping exact identifiers. Enforce these contracts with isolated current-generation forge/Git proof, distinct stale-approval and actual preflight refusals, and narrow shared CSS. Verify all 27 original checks, additional nodes and affected UI/Code behavior on the integrated candidate.
  Honors: Feature acceptance 3–9, Epic dec_012, Feature dec_009/010/011, current human authority and existing immutable evidence, UI adapter metadata, independent verification and exact-plan architecture gate..

- `dec_013` · 2026-12-23 · Feature Lead · **Closeout / final integrated Feature acceptance**
  Chose Accept the scoped implementation and independent verification against Feature criteria 1–9 on merged Task 013 candidate 3f934c10, subject to final independent Feature Architect reconciliation and ordinary managed integration review. All 13 Tasks are completed. Disposition #360, #361 and #362 as verified repairs eligible for authoritative closure with delivered integration; retain K1 and responsive decisions and historical limitations. Retain the separately owned pre-existing automated no-forge Epic promotion defect under Epic dec_013/014..
  Rationale: Task 013 reports 293 scoped supervised passes including all 27 original cases; exact lifecycle and Watchdog nodes pass with current-generation acceptance/target ancestry, restart and distinct real refusals. Actual Chromium independently reproduces old P2 desktop and P3 narrow overflow and verifies resolved containment at 1440/720/390 with exact evidence and keyboard action access. K1, six responsive and six disclosure cases pass. Native context-to-Code/Level up/deep link/pinned source navigation and source closure pass (591 elements, 810 relationships, 25 views). I verified the final candidate source/test/design/model/skill bytes against 95236e124, 57 evidence hashes, substantive diff check and fresh local C4 validation. Acceptance matrix and limitations recorded at cdcdb0554 in docs/feature_artifacts/feat_067_004/final-acceptance-plan-review.md. Offline failure remains real and unchanged from baseline; Epic Manager owns the separate production ordering/recovery scope. The configured-forge proof uses real local Git with synthetic forge/CI. Historical source-label discrepancy, 2,021 unresolved entries, staged evidence, single-context review and browser/provider/accessibility coverage limitations remain explicit.
  Honors: Feature criteria 1–9, Feature dec_009–012, Epic dec_012–014, exact-plan architecture publication and independent verifier contract, ordinary managed Feature integration review and authoritative issue disposition..
## Closeout

Completed child work: `task_067_004_001` (Refine work navigation, board, chat and plan experience), `task_067_004_002` (Refine operator review, dependency, recovery and settings panels), `task_067_004_003` (Refine architecture browsing and pinned source inspection), `task_067_004_004` (Unify shared War Room visual system and reconcile source-linked architecture), `task_067_004_005` (Independently verify integrated UI and architecture delivery), `task_067_004_006` (Repair keyboard access to Board lens selection), `task_067_004_007` (Independently verify repaired Board lens keyboard interaction).

<!-- cascade-feature-repair: action_id=feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521 generation=2 -->
