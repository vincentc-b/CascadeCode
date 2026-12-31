---
id: feat_069_003
title: Load semantic C4 view inventory and selected comparison on demand
tier: feature
status: completed
parent: epic_069
children:
- task_069_003_001
- task_069_003_002
- task_069_003_003
depends_on:
- feat_069_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 799bbbb42b05a3a61706fcf4434e73041721a428
created: '2026-12-30'
updated: '2026-12-31'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-astra
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
approved_at: '2026-12-30T16:02:22.990263+00:00'
---
# Load semantic C4 view inventory and selected comparison on demand

## Parent Epic

epic_069. Prerequisite feat_069_001 is canonically completed.

## Scope

Deliver a bounded semantic view inventory independently of selected-view target details and combined SVG. Preserve current integrated project versus projected integration semantics, authorized snapshot pairs, semantic change identity, native Code navigation, single-diagram overlay, pinned source links and existing renderer bounds. Use the completed independent Work/comments/readiness lifetime.

No changes to approval authority, accepted snapshots, renderer process isolation, deployment boundaries or the visual system. Design-tree and Markdown comparison implementation belongs to feat_069_002; integrated cross-feature performance acceptance belongs to feat_069_004.

## Acceptance requirements

1. Opening a plan performs no C4 inventory, target-detail or SVG work. Opening C4 returns compact view keys, levels, side presence and added/removed/changed/unchanged states without target arrays or SVG bytes. Inventory is bounded by the existing complete comparison limits (100 views and 5,000 memberships per side); exceeding bounds is explicit, never silently truncated.
2. Fingerprint the pinned model entry point, full local include/view closure and contract under the repository/mapping identity and renderer settings. Equal inputs reuse verified projections without reclassifying unchanged architecture unnecessarily; source links retain the authorized side revision. Different inputs use complete semantic indexes, including shared element/relationship effects on every containing view. Filenames alone cannot classify view changes.
3. Selection validates work, both snapshots, view key and level before cache reuse. Return only that view's target details and one verified combined SVG, retaining removals, renames and rewired edges. Existing bounded multi-view rendering is allowed after selection; navigation must not launch a renderer per view. Repeated selection reuses durable artifacts.
4. Pending, failed, missing, stale, interrupted and conflicting comparisons remain scoped to C4. Work and comments stay usable; review readiness stays fail-closed independently. Retry keeps the original pair and selection. A newer project/proposal is announced and requires explicit refresh; old replies cannot replace refreshed inventory, selection or canvas.
5. Preserve context → container → component → native Code, Level up, ambiguous destination selection, deep-link restoration, pinned source inspection, semantic colors, zoom/pan/Fit and semantic target inspection. Preserve split-destination supported published comparisons and explicit unsupported draft states; do not pretend split draft projection is supported.
6. Record focused cold/warm inventory and selected-view timings, response bytes, semantic/model work, renderer admissions/process counts and warm reuse. Demonstrate zero unselected SVG delivery/browser rendering. Report actual measurements, without making a universal latency promise.

## Data structures

A comparison identity comprises work ID, current/proposed opaque snapshot IDs and server-resolved project revisions. An immutable input fingerprint includes repository and mapping identity, full architecture source/contract closure plus renderer and adapter settings. A fingerprint is a reuse hint, never authority.

Inventory contains state/message, identity, project revisions, newer-revision availability, bounded entries {key, level, state, current_state, proposed_state}, changed-view navigation and minimal verified hierarchy metadata needed for navigation. It contains no detailed target arrays, combined targets or SVG. Empty model and absent side remain distinct.

Selected detail contains the same identity, key and level, side-specific target metadata and revision pins, render status/operation identity and at most one combined overlay. Cache identity includes both snapshots and selected key/level; semantic input reuse must not share stale source pins. Existing scheduler ledger is the durable owner of render attempts, leases and verified output. Inventory/detail caches are reconstructible derived state.

## API contracts

Extend the existing POST /api/architecture/plan-preview boundary with explicit inventory and view resources, keeping omitted resource compatible for existing callers until migrated. Inventory creation accepts work_id and optional snapshot_ids; repeated calls with the pair poll the same projection. View reads require work_id, snapshot_ids, view_key and level. Reject malformed identity, unknown selection or unauthorized pair before serving cached details.

The implementing backend Task may use an equivalent adjacent route if it documents the final transport and updates all production callers/tests; the observable resource separation and identities above are fixed. Preserve published review paths and their authority independently of draft/project previews. Do not leave the browser using the eager compatibility payload as an inventory fallback.

Ready inventory is independent of combined layout readiness. A selected layout can be pending or failed without discarding inventory. Preserve existing conflict/error semantics and bounded scheduler admission. Never serve a partial graph as ready.

## Logic flow

```mermaid
sequenceDiagram
    participant UI as C4 tab
    participant API as Preview resource boundary
    participant Index as Semantic index
    participant Render as Durable scheduler
    UI->>API: Open inventory or resume pair
    API->>Index: Fingerprint inputs; reuse or classify complete indexes
    API-->>UI: Compact bounded inventory and snapshot pair
    UI->>API: Select key/level at pair
    API->>Render: Reuse/admit bounded layout batch
    alt pending, interrupted or failed
        API-->>UI: Selected-resource status and same-pair retry
    else verified
        API-->>UI: Selected targets and one bound overlay
    end
    UI->>UI: Apply only matching work/pair/selection generation
```

## UI experience

Engineering reviewers use the existing Operate C4 tab to discover changed views and inspect one change without blocking the work record or comments. The surface is cascade/war_room/static/plan_viewer.js, with existing plan_viewer.css tokens and PRODUCT.md / cascade/war_room/UI-DESIGN.md as explicit visual context. No new shared component/token owner is introduced. Backend owns semantic truth; UI owns selection/resource lifetime and feedback.

Cover loading inventory, ready changed/unchanged inventory, missing/empty model, selected layout pending, failed/retry, stale pair/newer revision, conflict, removed view, unavailable source and rapid selection. Retry must name the affected resource. Keep selectors and keyboard focus usable while the layout loads. Validate 1440×900 and 390×844, light/dark themes, long view names, keyboard-only navigation and visible focus. Text labels convey state independently of color.

The UI adapter was read. Approved native Impeccable inputs were not located in the available workspace during planning and are not declared in this Epic manifest. Direct product/visual source review is the planning fallback; no native context or upstream shape execution is claimed. UI Tasks must record actual availability and use the adapter's refusal/fallback path without acquiring software. Rendered review remains required on the delivered candidate.

## Architecture and verification plan

### Diagram impact inventory

Architecture root: architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/. The authoritative model, views and workspace.contract.json remain linked from the owning designs. Proposal commit: daf57ecc6. Review [War Room DESIGN.md](../../../cascade/war_room/DESIGN.md#single-diagram-architecture-differences), [Workspace DESIGN.md](../../../cascade/workspace/DESIGN.md#derived-comparison-rendering), [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [native views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) and [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json) at that revision.

| Level / view key | Owner and source anchors | Impact / verification owner |
|---|---|---|
| Landscape cascade-landscape; context cascade-context | DESIGN.md, REQ-ROOT-011 | Unchanged: same operator, War Room and external renderer. Verify existing navigation still reaches changed components. |
| Containers cascade-containers | DESIGN.md; cascade/DESIGN.md | Unchanged: no new runtime, store or communication boundary; derived caches remain under Workspace. |
| Components cascade-war-room-components; cascade-supervisor-components | War Room and Workspace DESIGN.md | Unchanged structure: Diagram review owns resource selection, HTTP dispatches it, Workspace owns semantic index and bounded rendering. Backend/UI Tasks reconcile labels if ownership changes. |
| Code cascade-diagram-review-code | War Room DESIGN.md; draft_diagrams, initPairedC4Review, createPairedNavigation | Proposal clarifies compact inventory and selected membership. Backend owns actual inventory/detail entry points; UI owns selection generation and navigation source anchors. Add native nodes for significant new symbols and remove stale anchors. |
| Code cascade-war-room-http-code | War Room DESIGN.md; WarRoomRequestHandler._handle_plan_preview | Backend Task documents validated resource dispatch and pins; existing HTTP boundary remains. Add/reconcile native method node if transport implementation adds or renames it. |
| Code cascade-comparison-render-code | Workspace DESIGN.md REQ-WORKSPACE-C4-008; compute_c4_semantic_diff, attach_comparison, comparison_source, C4RenderScheduler | Proposal clarifies complete shared-target classification and batch layout reuse with selected delivery. Backend adds native fingerprint/index/artifact-read nodes for actual significant symbols, synchronizes contract, kind and parent. |
| Code cascade-architecture-browser-code | architecture_routes._snapshot_projection, ArchitectureSnapshotStore | Existing snapshot/source routing remains; reconcile affected detail readers. Verify both side pins and split published comparisons. |
| Code cascade-dashboard-code | mountPlanResources, mountReviewTabs, bootstrapPlanViewer | UI Task preserves independent Work/comments/readiness lifetimes; update only affected selection dispatch. |
| Behavior | War Room single-diagram sequence; Workspace derived rendering | Existing sequence already expresses inventory then selection. Added transport/cache rules describe retry, restart, failed membership and disposable versus durable state. Backend traces same-pair restart; independent verifier reproduces stale-response and navigation flows. |

### Design ownership and implementation coverage

Reviewed DESIGN.md, cascade/DESIGN.md and relevant War Room/Workspace sections against source. Root and package parent designs need no edits: their requirement/boundary summaries already delegate comparison details to the owning children. Updated War Room transport/lifetime contract and Workspace fingerprint/cache/batch rules. Model descriptions change at existing real Function anchors; no new speculative symbol is represented as implemented. Views and source contract retain their IDs because no element, relationship, view or owner was added in this proposal.

Backend and UI Tasks must reconcile proposal prose with delivered code. Requirements retain one owner: root REQ-ROOT-011, War Room REQ-WARROOM-C4-001 through 004 and DEC-WARROOM-COMPARE-002/003, Workspace REQ-WORKSPACE-C4-006 through 008. Do not duplicate those requirements or record delivery history inside designs.

### Verification and evidence

Source tracing confirms draft_diagrams currently expands every view's targets and calls attach_comparison on the whole list; attach_comparison constructs/reuses a bounded batch but serializes all verified SVGs. Snapshot authorization verifies common project-preview evidence and ancestry. Projection conflicts refuse before creating a comparison. Durable scheduler state supports same-operation recovery; maintain that path.

Planning validation: source-contract validation passed (733 elements, 1,017 relationships, 27 views); five affected source anchors resolved. Focused checks passed: `python -m pytest -q tests/workspace/test_c4_source.py tests/war_room/test_plan_comparison.py` — 206 passed in 62.31 seconds; `python -m pytest -q tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache` — 1 passed in 92.05 seconds, including the full model render and cache handoff. `git diff --check` passed. These measured checks validate the planning baseline, not the unimplemented lazy behavior. Full rendered navigation of delivered lazy behavior is assigned to independent verification, not claimed from static source review. No accepted snapshot or publication evidence was rewritten.

Implementation verification should extend existing tests/workspace/test_c4_diff.py, test_c4_comparison.py, scheduler/snapshot tests and tests/war_room/test_plan_comparison.py plus focused browser scenarios. Use real pinned Git pairs for unchanged model, shared target edit, added/removed/native Code views, conflict, split destination, stale/interrupted pair and restart. Instrument request and work counts, not arbitrary sleeps. Independent verification follows context through Code, opens pinned source, Level up and reloads a deep link; checks renamed/deleted symbols and ownership for stale links.

## Task breakdown

1. **task_069_003_001** — Semantic inventory and selected C4 resource backend: source fingerprints, semantic classification, bounded transport/cache, durable renderer reuse and backend architecture reconciliation.
2. **task_069_003_002** — On-demand C4 browser selection: depends on task_069_003_001; preserve navigation, local feedback, generation guards and shared async shell; owns UI architecture reconciliation.
3. **task_069_003_003** — Independent C4 resource and rendered navigation verification: depends on task_069_003_001 and task_069_003_002; records candidate revision, performance/work evidence and material finding dispositions. No delegated product fixes.

Persisted Task metadata and mirrored Skills sections were checked: task_069_003_002 and task_069_003_003 both include skills/ui-design/SKILL.md and skills/design/SKILL.md; the backend includes skills/design/SKILL.md. Backend is active; dependent UI and verification Tasks are queued. No child implementation was edited in this planning checkout.

## Risks & upward questions

No scope decision blocks task creation. Cold model export may remain expensive; preserve asynchronous scheduling and measure it separately from inventory transport and plan visibility. Batch rendering is retained to avoid per-selection process startup. A missing native UI advisory tool is an explicit evidence limitation, not permission to install. Cross-feature integration/performance acceptance remains with feat_069_004.

## Decision log

Decisions are recorded through record_decision.

- `dec_001` · 2026-12-30 · Feature Lead · **Architecture and verification plan**
  Chose Separate compact semantic C4 inventory from selected target/SVG delivery, retaining the existing bounded multi-view renderer and durable scheduler..
  Rationale: The current preview eagerly assembles every view; resource separation removes unnecessary response work while batch reuse avoids per-view process startup. Shared target changes still require complete semantic classification.
  Honors: REQ-WORKSPACE-C4-008, integrated project projection, authorized snapshot identity, native Code navigation and existing render/resource limits..

- `dec_002` · 2026-12-30 · Feature Lead · **Task ownership clarification**
  Chose Assign the minimal verified inventory parent-reference correction to task_069_003_002 together with its UI navigation fix, subject to persisting the Task revision between coding turns..
  Rationale: The accepted backend omits hierarchy metadata required by the approved Feature plan. Keeping the small producer/consumer correction in one active Task avoids reopening completed delivery or introducing a parallel implementation handoff. revise_task was attempted but refused because live execution owns the Task; the existing Task prohibition remains until the revision can be persisted.
  Honors: Existing Feature scope and acceptance 1/5; compact verified hierarchy across both authorized sides including removed views, no target/SVG inventory payload, bounded resources, and independent verification after delivery..

- `dec_003` · 2026-12-31 · Feature Lead · **Independent verification disposition**
  Chose Retain the verification report at 6e28b22ee against candidate 4ff563dbcc2707d982ad0aa8f64e6d6135b5430e as partial evidence; do not recommend Feature completion until the material existing acceptance gaps receive evidence or a concrete blocker disposition..
  Rationale: Real Git queue/retry, scheduler restart and selected SVG checks passed, and routed browser fixtures exercised UI lifetime and direct Code behavior. Those separate boundaries do not establish the required live context-to-Code/source path, shared relationship classification through HTTP, or same-pair recovery after actual overlay damage. Ask task_069_003_003 to close these bounded gaps and map representative removed/changed and stale source cases to inspectable evidence. Exhaustive symbol enumeration is not required; representative renamed/deleted and ownership cases are. Native advisory inputs remain unavailable and separately disclosed; this does not prevent the permitted real browser/source fallback.
  Honors: Approved Feature acceptance 2–6, existing independent verification Task scope, design implementation-depth and source-navigation requirements, no new product scope or delegated implementation edits; integrated cross-feature benchmarking remains outside this Feature..

- `dec_004` · 2026-12-31 · Feature Lead · **Final integration review**
  Chose Recommend completion of feat_069_003 at integrated revision ebd6eb380 (verification merged at ad743d349). All three child Tasks are completed and architect-accepted. The approved scope and acceptance requirements remain unchanged; dec_003's three material evidence gaps are closed..
  Rationale: Read the full Feature and all three Task plans, final verification report, integrated change inventory, War Room/Workspace design diffs and inventory producer/browser consumers. git diff 4ff563dbc HEAD contains only Feature/Task records and verification evidence, so the independently verified product candidate remains exact; no additional product checks were needed. git diff --check ec2de307e HEAD passed and the integration checkout was clean. Existing evidence establishes lazy inventory/selected SVG separation, bounded semantic hierarchy and shared-relationship classification, original-pair queue/restart/damaged-overlay recovery, stale-response isolation, live context-to-Code navigation, both pinned source opens, reload and Level up. Retain documented limits: removed-side popup uses scripted browser evidence supplemented by real Git removal coverage; native UI advisory inputs remain unavailable; no exhaustive theme/data matrix or publication-write instrumentation is claimed. Cold full-model work remains costly (reported roughly 226–370 seconds under contention); measured warm delivery and process counts are evidence, not a latency guarantee. Long selector tails are a minor accepted usability limitation. Broader cross-feature performance remains feat_069_004 scope. Reviewed owning War Room and Workspace designs and root/package delegation against final diff and verifier's 27-view validation/source-kind review. Updated native Code nodes and behavior documentation cover the delivered entry points and ledger/retry flow; no further design/model change is required because this final merge changes evidence only. No material integration defect or unresolved architecture gap was identified.
  Honors: Feature acceptance 1–6; REQ-WORKSPACE-C4-008; distinct integrated/projected C4 identity; authorized side pins and split published-review gate; independent UI verification; stable approved scope and delegated implementation ownership..

- `dec_005` · 2026-12-31 · Feature Lead · **Original review repair blocker**
  Chose Keep approved scope stable and route the merge-conflict repair ownership blocker to epic_069. Do not modify delegated implementation or claim the repair is complete..
  Rationale: FeatureRepairAuthorized generation 1 for action feature_repair:feat_069_003:1c5eebe1857ad001d5fa58e1 concerns PR #399 against target 3e3ffa0e35dd8c7fab3c5bdea8c2993bde993281. Canonical classification is bounded_semantic/conflict_scope_or_proof_requires_owner with authorized_paths=[]; conflicts include model.dsl, views.dsl, plan_viewer.js and two War Room test files. Attempted guarded mint_task with repair_request_id review-health:01bc7908fd49ae5034bc51eb, UI/design skills and bounded reconciliation acceptance; tool refused: reconciliation lane cannot reserve a repair Task. Current Feature role expressly prohibits implementing child scope even during merge recovery. No child was minted and no implementation was edited. Need an owning workflow that authorizes a repair implementer; after candidate delivery require focused affected checks, review-publication safeguards and independent UI verification. Integration checkout was clean before this decision.
  Honors: Existing Feature acceptance, original PR identity and generation, delegated product ownership, guarded repair authority, no dependency installation and no new scope..

- `dec_006` · 2026-12-31 · Feature Lead · **Repair execution-route disposition**
  Chose Preserve PR #399 and the admitted generation 1 repair action. Carry dec_005 forward as an execution-route blocker requiring workflow-owner reconciliation and an authorized implementation Task with independent acceptance; no Feature or Epic scope amendment is needed..
  Rationale: Epic handoff confirms the bounded owner route requires recorded authorized_conflict_paths, the child reservation route rejects bounded_semantic, and disposal is unavailable for an already-authorized request. Canonical feature_repair replay still reports parent_enabled, bounded_semantic/conflict_scope_or_proof_requires_owner, authorized_paths=[], executing=false and verified=false. Supplying paths at execution cannot grant authority. Do not retry the refused reservation, create a competing request, or edit delegated product files. The workflow owner must provide supported re-scoping/reclassification or an authorized implementation route for the five recorded conflicts. Checkout was clean at c1bf472d063a70b0ed5e02ef436bd6906bd6f1ab.
  Honors: Approved C4 integrated/projected identity distinct from Design's Git pair, shared-shell generation guards, original repair and PR identity, delegated implementation ownership, independent candidate acceptance, focused conflict checks and required Recovery contract publication check..
## Closeout

Completed child work: `task_069_003_001` (Separate semantic C4 inventory from selected comparison resources), `task_069_003_002` (Load selected C4 views on demand with revision-safe navigation), `task_069_003_003` (Independently verify lazy C4 comparison and native Code navigation).

<!-- cascade-feature-repair: action_id=feature_repair:feat_069_003:1c5eebe1857ad001d5fa58e1 generation=1 -->
