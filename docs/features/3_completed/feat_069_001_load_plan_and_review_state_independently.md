---
id: feat_069_001
title: Load plan and review state independently
tier: feature
status: completed
parent: epic_069
children:
- task_069_001_001
- task_069_001_002
- task_069_001_003
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 799bbbb42b05a3a61706fcf4434e73041721a428
created: '2026-12-30'
updated: '2026-12-30'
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
approved_at: '2026-12-30T16:02:18.391541+00:00'
---
# Load plan and review state independently

## Parent Epic

epic_069. Implements REQ-ROOT-011 and War Room REQ-WARROOM-PLAN-READ-001/002 and DEC-WARROOM-PLAN-READ-001/003.

## Scope

Return the selected Epic, Feature or Task Markdown and essential navigation independently of expensive review projections. Mount plan content and the existing comment anchor immediately after the content response. Load comments and current readiness independently; request original-brief comparison on reveal. Preserve original revision anchors, canonical approval rules, dependency evidence and existing Work/Design/C4 navigation.

The Work tab and cross-tab loading shell are owned here. Metadata-only design discovery, selected design diffs and semantic C4 inventory/selected rendering remain with sibling Features. During this transition, existing richer Design/C4 resources may be requested on explicit tab selection, never as a prerequisite or eager side effect of initial Work loading. No timeout increases, dependency acquisition, new persistence layer, comment semantics or approval authority changes.

## Acceptance requirements

1. Content-only reads contain work identity, SHA, Markdown and essential navigation with zero design blob reads, design line diffs, architecture rendering or readiness evaluation. Delaying or failing any comparison does not delay visible Markdown or comments.
2. Direct navigation and refresh at /plan/<id>#plan-comments work for Epic and Feature, including active work. Task pages render promptly and retain the existing absence of separate planning comments/approval.
3. Every asynchronous update is fenced by work ID, displayed document SHA and request generation; committed comparisons additionally retain their authorized base/proposal pair. Older comments, errors, readiness and comparison responses cannot replace current state or enable actions.
4. Pending, failed, mismatched or stale readiness disables approval. Live matching readiness and applicable exact approval context are necessary; server mutations continue to revalidate current evidence. Scope approval and architecture publication remain distinct.
5. Existing original-brief comparison, comment compose/reply/resolve behavior, dependency controls and Design/C4 navigation remain functional. Retries affect the failed resource; no duplicate handlers, pollers, threads or mutations after refresh/retry.
6. Independent verification tests the delivered implementation revision, records material findings and requires owner dispositions before completion. Target readable plan/comments within two seconds on a representative local fixture; report actual cold/warm timings and limitations rather than claiming a universal latency guarantee.

## Data structures

- Content response: compatible {meta, body, sha}, with an explicit allowlist for ID, title, tier, status, parent, children, dependencies and essential lifecycle/navigation fields. Do not call the full readiness-enriched serializer on this path.
- Resource identity: {work_id, document_sha}; browser-local generation increments on refresh/selection and per-resource retries invalidate older requests. Document SHA and committed proposal revision are distinct and must not be conflated.
- Review response: observed identity plus existing plan_readiness/feature_readiness, dependency and delivery/operator projections needed by current controls, and paired_review evidence. Reuse existing canonical evaluators, including backlog Feature behavior. Observe identity before and after projection; changed identity returns stale.
- Brief response: observed work identity, registered owner, committed current/proposed revisions and existing plan-only comparison shape. Exclude frontmatter; unavailable/uncommitted/missing sides preserve typed existing behavior. No design inventory or blobs.
- Browser resources: idle, loading, ready, error or stale, with local retry and identity. Current content may remain visible during secondary failures; it must never imply current approval authority.

## API contracts

The backend Task owns final route wiring and focused consumer compatibility tests. Planned additive contracts:

| Read | Contract |
|---|---|
| GET /api/doc/<id>?view=content | Lightweight response only. Existing unqualified GET remains compatible for consumers until migrated. Validate query/ID; preserve existing ownership and not-found behavior. |
| GET /api/plan/<id>/review-state?document_sha=<sha> | Independent current readiness and action evidence. Identity mismatch is typed stale (409); pending evidence remains pending. No original-brief/design comparison or C4 render. |
| GET /api/plan/<id>/brief-comparison?document_sha=<sha> | Work-document-only committed comparison. Validate displayed identity, registered owner and committed pair. Bound Git/text work with existing limits. |
| GET /api/comments/<id> and existing mutations | Retain existing route and historical anchor semantics. Client captures displayed SHA/generation and discards late responses; original thread anchors are not rewritten. |

Legacy full reads are compatibility only, not the browser's initial load or readiness-refresh path. Migrate plan approval and dependency-control refresh consumers that otherwise reintroduce full document comparison. Design/C4 activation can use existing services until the sibling APIs arrive. Immutable snapshot identity, authorized roots and server mutation checks remain unchanged.

### Sibling API and identity handoff

feat_069_002 and feat_069_003 consume the content response's {work_id, document_sha} through the shared browser resource lifetime owned by task_069_001_002. Each selected Design/C4 resource captures that identity and request generation; committed comparisons also retain their registered base/proposal pair. Document SHA never substitutes for comparison pins or approval evidence. The backend Task records final routes and response shapes in its delivery evidence before the browser Task binds them. Sibling resources must not become prerequisites for Markdown, comment-anchor mounting or current readiness.

This implements the Epic's existing Cross-module constraints, Core dependencies and Task ownership contract. Authority, comparison identity and UI scope remain unchanged; a proposed change to any of those contracts requires the Epic amendment workflow.

## Logic flow

```mermaid
sequenceDiagram
    participant UI as Work tab
    participant Doc as Content read
    participant Review as Current review state
    participant Threads as Comment threads
    participant Brief as Original brief
    UI->>Doc: Read selected work
    Doc-->>UI: Markdown, SHA, navigation
    UI->>UI: Reveal plan and comment anchor; approval pending
    par Comments
        UI->>Threads: Load threads with captured generation
        Threads-->>UI: Original revision anchors
    and Readiness
        UI->>Review: Read with displayed SHA
        Review-->>UI: Matching evidence or stale/pending/error
    end
    opt Operator reveals original brief
        UI->>Brief: Read only committed plan pair
        Brief-->>UI: Plan diff or scoped failure
    end
    opt Refresh while replies are delayed
        UI->>UI: Advance generation; clear approval; discard old replies
    end
```

No new durable state is added. Reload reconstructs content identity and all browser lifetimes. Missing pins require explicit refresh; comparison retry cannot silently advance an open pair. Disposing old resource instances prevents timer/listener duplication.

## UI experience

Audience: engineering reviewers inspecting work and deciding whether to approve. Mode: Operate. Surfaces: plan_viewer.js, plan template and plan_viewer.css; approval/dependency refresh helpers only as needed for the new resource boundary. Reuse PRODUCT.md, cascade/war_room/UI-DESIGN.md, host tokens and existing controls; no new shared visual system.

Content, comments, readiness and optional comparison each expose loading, ready/empty, failure/retry and stale states. Keep keyboard focus and direct comment anchors stable as secondary content arrives. Show text status alongside color, sensible aria-busy/live status, disabled approval explanations and accessible retry controls. Verify 1440x900 and 390x844, light/dark themes, long titles/revisions and keyboard navigation. UI implementation and independent verification Tasks both require skills/ui-design/SKILL.md in metadata.

## Architecture and verification plan

### Diagram impact inventory

| Level / view | Owner and source anchors | Required update and verification |
|---|---|---|
| Landscape cascade-landscape; context cascade-context | Root DESIGN.md / model.dsl | Unchanged actors and system boundaries: all reads remain within the operator's existing War Room. Inspect context-to-container navigation. |
| Containers cascade-containers | Root DESIGN.md; cascade/DESIGN.md | No new runtime/store: existing HTTP, canonical work/comment stores and Git retain ownership. Verify no new persisted browser/readiness authority. |
| Components cascade-war-room-components | cascade/war_room/DESIGN.md | Dashboard owns content/comments/readiness; Diagram comparison owns brief-only Git reads; HTTP owns bounded transport/compression. Existing component split remains accurate. |
| Code cascade-dashboard-code | WarRoomRequestHandler._handle_doc_with_snapshot; work_doc_to_dict; bootstrapPlanViewer; initPlanComments; initEpicPlanReadinessChrome; initFeaturePlanApprovalChrome | Backend Task adds real content/review serializer/route nodes; browser Task reconciles async lifetime nodes and ownership. Verify declaration kind, exact sourcePath/sourceSymbol and remove obsolete relationships. |
| Code cascade-war-room-http-code | WarRoomRequestHandler.do_GET and document dispatch | Backend Task models independent route dispatch, preserving deadlines/compression and ownership checks. Validate model/source contract and pinned source links. |
| Code cascade-diagram-review-code | comparison_context; plan_comparison; compare_document | Backend Task adds brief-only entry point with no design traversal; browser Task models explicit activation. Existing selected DESIGN/C4 internals unchanged here because siblings own them. |
| Code cascade-comparison-render-code / cascade-architecture-browser-code; cascade-supervisor-components | Workspace rendering and existing architecture route readers | No renderer/scheduler changes: browser only postpones resource activation. Verify zero renderer work on Work load and existing selected-tab behavior; preserve bounds and snapshot authority. |
| Behavior | War Room refresh/read projections section, existing committed comparison sequence; Workspace derived comparison rendering | Proposal details content/review/thread lifetimes, late response rejection and reload recovery. Trace normal content then readiness and failure across refresh; no new server checkpoint. |

### Proposal and ownership review

The Feature proposal updates cascade/war_room/DESIGN.md with the content/readiness/brief boundaries, state ownership, failures and recovery, and refines existing model descriptions/relationships. The existing native views already include document read, bootstrap, comments, readiness and comparison nodes; no speculative source symbols are added before implementation. Backend and browser Tasks must add precise nodes for actual new declarations to model.dsl, views.dsl and workspace.contract.json together.

Root DESIGN.md needs no change: REQ-ROOT-011 already owns progressive plan review. cascade/DESIGN.md and Workspace DESIGN.md need no change: there is no new runtime, persistence or rendering boundary. Existing parent links resolve to War Room ownership. Source inspection confirms the current handler eagerly calls plan_comparison and the current bootstrap mounts comments afterward; this proposal describes intended delivery, not completed implementation.

### Verification and evidence

Planning source-contract validation passed with 724 elements and 1,002 relationships; git diff --check passed. Reviewed the existing native view definitions, root requirement, War Room source and owning sequences, and Workspace rendering boundary. The inherited Epic evidence records rendering and navigation of the same view topology. This Feature has not yet rerun a renderer or browser navigation and does not claim delivered UI evidence.

Backend verification extends existing plan comparison, document/API and readiness fixtures, asserting the absence of expensive callees, rejection of changed identity during projection, preserved canonical evaluations and bounded brief-only work. Browser implementation uses existing plan viewer/inline threads/readiness tests plus a real browser fixture. Independent verification holds both Design comparison and C4 responses open on direct comment navigation and refresh, times visible Markdown and the anchored thread against the two-second local target, and counts Git and render work before tab selection. It switches document revisions, releases the earlier readiness response while current readiness remains pending, and verifies approval stays disabled until matching current readiness arrives. It also delivers old successes/errors last and separately fails/retries resources. Reuse the scripted lifecycle fixture where practical; broad forwarded-access/load and large-tree acceptance remain owned by feat_069_004.

At implementation closeout, run source-contract validation and supported local rendering, traverse context → container → component → Code, Level up, deep-link reload and pinned source inspection. Check renamed/deleted declarations and parent ownership. Record actual cold/warm navigation and artifact reuse; no per-view process startup or removed render bounds. Include current DESIGN/model reconciliation and unresolved gaps in Task evidence, not design history.

## Task breakdown

| Task | Assignment | Depends on |
|---|---|---|
| task_069_001_001 | Lightweight content, canonical review-state and brief-only APIs; backend Code views | None |
| task_069_001_002 | Progressive Work tab, identity guards, UI self-review and browser Code views | task_069_001_001 |
| task_069_001_003 | Independent delivered-candidate browser, performance and architecture verification | task_069_001_002 |

UI adapter assignment was verified in both metadata and mirrored Skills sections for task_069_001_002 and task_069_001_003. The architecture proposal is committed at b5e974c8d. The integration checkout is clean for child delivery. Backend work is active; dependent browser and verification Tasks are queued. This is a planning handoff, not implementation acceptance.

### Epic handoff reconciliation

Reviewed the full three Task records and the War Room design's refresh/read projections against the Epic handoff. Existing named Tasks own backend and browser Code-view reconciliation, exact source pins and independent navigation verification. No DESIGN/model change is needed for this clarification: the committed proposal already defines the same identity, resource boundaries, persistence ownership and refresh/failure flow. The architecture review reported source-contract validation, local rendering and 11 resolved design links for proposal b5e974c8d; its Cascade publication was reported pending under architecture-publication-da16585e1df05342da11e4f50968c5ab012a5d6ab1efcd46a9ed2124ff525ec5. This turn did not rerun those checks or establish publication completion. Delivered browser acceptance remains pending the dependent verification Task.

## Risks & upward questions

- Legacy full metadata serialization has hidden readiness/delivery costs. Use an allowlist and call-count assertions; splitting only plan_comparison is insufficient.
- Async dependency/approval refresh helpers must not continue calling the eager endpoint.
- UI adapter source archive/native engine are not declared in this Epic's dependency manifest and were not found in the inspected checkout. No acquisition is authorized. Use the adapter's documented fallback, explicit product/visual source and browser evidence; record native-context evidence as unavailable and route material limitations through Feature review.
- Independent verification must run after delivery; this planning turn cannot certify implemented behavior. The sibling integrated verification owns broad forwarded-access and concurrent-load acceptance.

## Decision log

- `dec_001` · 2026-12-30 · Feature Lead · **API contracts**
  Chose Use an additive content-only document read, independent canonical review-state read and work-document-only brief comparison; keep legacy full reads outside initial loading and readiness refresh..
  Rationale: The existing handler and enriched serializer put comparison and readiness work ahead of visible Markdown. Separate lifetimes preserve compatibility while allowing scoped retry and stale-response rejection.
  Honors: REQ-ROOT-011; canonical readiness, exact approval evidence, original comment anchors, bounded reads and sibling ownership of Design/C4 internals..

- `dec_002` · 2026-12-30 · Feature Lead · **Sibling API and identity handoff**
  Chose Use the shared content work ID/document SHA and browser generation as the handoff to feat_069_002/003, retaining separate registered comparison pins and canonical approval evidence..
  Rationale: Makes the approved Epic integration contract explicit without changing scope or authority. Existing backend, browser and independent verification Tasks already own implementation and evidence; delayed earlier readiness must be tested across revision switching.
  Honors: Epic Cross-module constraints, Core dependencies and Task ownership; DEC-WARROOM-PLAN-READ-001; no Epic amendment required for this clarification..

- `dec_003` · 2026-12-30 · Feature Lead · **API contracts**
  Chose Retain the approved routes and use the backend handoff shapes: content {meta,body,sha}, mapping meta.id and sha to browser {work_id,document_sha}; review {work_id,document_sha,meta,paired_review,...applicable legacy readiness fields}; draft brief fields at the top level {work_id,document_sha,state,owner_work_id,current_revision,proposed_revision,plan,message}. Both secondary routes require exactly one lowercase 40-hex document_sha and return HTTP 409 with state=stale when the document changes. Retain committed comparison revisions on retry..
  Rationale: The backend Task's contract clarification fits the approved resource boundaries and removes response-shape ambiguity for the queued browser consumer. Read all three Task records and the War Room refresh/read projections section. Existing browser and independent verification assignments already cover revision guards, context-to-Code navigation, Level up, deep-link restoration, pinned source and cold/warm reuse, so their scope and dependency order need no revision. No DESIGN/model edit is needed: the handoff does not alter entry-point ownership, persistent state, failure/reload flow or C4 boundaries. Current integration checkout is clean; no implementation acceptance or new rendered checks are claimed.
  Honors: REQ-WARROOM-PLAN-READ-002; DEC-WARROOM-PLAN-READ-003; approved sibling identity handoff, registered comparison pins and canonical fail-closed approval. Backend delivery and independent browser acceptance remain pending..

- `dec_004` · 2026-12-30 · Feature Lead · **Final integration review**
  Chose Accept the integrated Feature at 9fa1b3d26 (verification merge 8d6b388fd4edfbcf1ab38d2a9c11abd90a15cb77) for automatic closeout. All three Tasks are completed and their Architect acceptance decisions stand. No scope change or additional fix Task is required..
  Rationale: Read the complete Feature and three Task records and docs/task_artifacts/task_069_001_003_verification.md. Compared the integrated diff with the approved acceptance requirements, traced content identity into browser readiness/dependency reconciliation and deferred brief/Design/C4 activation, and checked the delivered War Room design against these interfaces. Product and architecture files are unchanged from independently verified candidate d37966ad6cc3c4603205c079070fcdbbbe4bee58; later changes are verification tests, evidence and Task metadata. Reuse accepted Chromium evidence: local Markdown/comments observations meet the two-second target, real initial content/comments/readiness make zero calls to six instrumented Design/render entry points, pending/stale readiness is fail-closed, and overlapping late comparison responses preserve current content, thread, tab and action state. Reuse source-contract validation and real pinned context/container/component/Code navigation, source opening, reload, Level up and warm artifact reuse for Dashboard, HTTP and Diagram comparison. Reviewed root REQ-ROOT-011 and affected parent/Workspace interface references; no further DESIGN/model edits are needed because runtime, persistence, renderer bounds and sibling ownership remain unchanged and delivered Code nodes describe the actual entry points. git diff --check passed; checkout was clean. No tests rerun: there is no product delta or concrete uncovered integration gap beyond the accepted evidence limits. The wider run is 103/105, not fully green: comment-post setup is blocked by provider_preflight_unavailable, and the unrelated operator-decision browser case has a variable/type error; no baseline rerun establishes broader claims. Native UI engine/context, full live approval/browser reply-resolve and forwarded/large-tree/concurrent-load behavior are not certified by this Feature. Existing focused comment/inline/API checks and exact intercepted approval checks are sufficient for this unchanged mutation scope; broad operational acceptance remains with feat_069_004. No material open finding remains in this Feature's delivered slice.
  Honors: Approved feat_069_001 acceptance and Epic independent-read/identity contract; REQ-ROOT-011; REQ-WARROOM-PLAN-READ-001/002; DEC-WARROOM-PLAN-READ-001/003; registered comparison pins, canonical mutation authority, original comment anchors, delegated ownership and bounded evidence reuse..

## Closeout

Completed child work: `task_069_001_001` (Separate lightweight plan content, canonical review state and brief comparison reads), `task_069_001_002` (Load the Work tab and review controls independently with revision guards), `task_069_001_003` (Independently verify progressive plan review and revision-safe browser behavior).
