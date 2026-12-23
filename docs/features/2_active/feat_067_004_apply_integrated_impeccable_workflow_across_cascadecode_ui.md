---
id: feat_067_004
title: Apply integrated Impeccable workflow across CascadeCode UI
tier: feature
status: active
parent: epic_067
children:
- task_067_004_001
- task_067_004_002
- task_067_004_003
- task_067_004_004
- task_067_004_005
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

- task_067_004_001 — Work navigation; no predecessors.
- task_067_004_002 — Operator panels; no predecessors.
- task_067_004_003 — Architecture browser; no predecessors.
- task_067_004_004 — Sole shared visuals and design/model writer; depends on 001–003.
- task_067_004_005 — Independent proof; depends on 004.

All five persisted Tasks contain skills/ui-design/SKILL.md in metadata and mirrored Skills. 001–003 own disjoint product files. 004 consumes requests and updated source anchors. 005 verifies candidate independently and captures project usage guidance and limitations. Record the actual planning, assignment/loading, implementation, review, integration and closeout path.

## Risks & upward questions

F3 owner disposition (dec_005; Epic revision 1f79a11ca85629ed23b38bea96f9dfc4412eb63a, docs/epic_artifacts/epic_067_f3_disposition.md) is final on current evidence: 49 focused HTTP/UI/resume/approval/operation-authority/cross-process tests passed. Deferred UI transports reproduced newer approval revision 5 followed by older retry revision 4 being applied to the display. Task 002 owns presentation reconciliation; Task 004 reconciles the actual lifecycle, design and native Code/source anchors; Task 005 independently verifies the integrated candidate. Verify reversed success/refusal completion, same-revision changed evidence, rerender/detachment, canonical reconciliation after overlap, saved approval versus blocked verification feedback, exact payloads/eligibility, ambiguous retry retaining its ID, acknowledged retry taking a fresh ID and cleanup scoped to the submitted identity. Manifest revision alone cannot order all evidence. Preserve existing server authority and operation-lock behavior. Material stale-projection repair remains pending candidate evidence. F1/F2/F4–F7 are in-scope experience findings; D1/D2 are advisory scoped exceptions to revisit in rendered states, no suppression. Approved dependency pins current, no setup. Material gaps block normal closeout.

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
