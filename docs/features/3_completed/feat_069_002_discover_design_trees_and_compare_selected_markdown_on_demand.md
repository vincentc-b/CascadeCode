---
id: feat_069_002
title: Discover design trees and compare selected Markdown on demand
tier: feature
status: completed
parent: epic_069
children:
- task_069_002_001
- task_069_002_002
- task_069_002_003
- task_069_002_004
- task_069_002_005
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
approved_at: '2026-12-30T16:02:20.718179+00:00'
---
# Discover design trees and compare selected Markdown on demand

## Parent Epic

epic_069. Prerequisite feat_069_001 is canonically complete.

## Scope

Replace eager Design-tab comparison with metadata-only discovery and bounded selected-document reads. Preserve registered committed branch-base comparison, mapped documentation destinations, Work/comments/readiness independence, rendered highlighting and explicit revision refresh. C4 semantic inventory and selected overlay remain sibling scope. No dependency installation, provider changes, review authority changes or shared visual redesign.

## Acceptance requirements

1. Initial plan and Design inventory perform zero design document blob reads and zero line diffs. Inventory includes unchanged authorized paths across the full base-to-proposal interval.
2. Correctly distinguish additions, modifications, removals, exact moves, ambiguous/edited moves as explicit removal/addition, mode/type changes, missing sides and empty documents. Parse NUL-delimited metadata without splitting legal Git names on whitespace. Support colocated and configured split documentation roots without traversing unauthorized roots.
3. Selecting one entry reads at most its two present regular-file sides; bounded time, bytes, line work and serialized response protect against large/adversarial documents. File refusal leaves the inventory and other entries usable.
4. Cache identity includes authorized repository/mapping, owner/work, immutable revision pair and both side paths/object identities. Revalidate authority and membership before every cache lookup. Retry/restart reconstructs the same pins or returns scoped unavailable; never substitutes current HEAD.
5. Browser results match work ID, document SHA, comparison identity and selection generation. Rapid selection, refresh and late success/failure cannot replace a newer selection. New commits announce refresh without silently repinning. Work/comments stay usable; comparison responses never grant approval.
6. Independent verification uses the delivered revision, real browser and real Git fixtures. Record actual work counters, cold/warm timings, response sizes, rendered states and material finding dispositions.

## Data structures

Inventory envelope: work_id, document_sha, owner_work_id, comparison_id, immutable repository/mapping and current/proposed revisions, state/message, entries and newer_revision_available. Repository paths remain server-resolved; opaque identity does not confer authority.

Entry: stable entry_id, display path, status, current/proposed side descriptors (presence, path, mode, object ID), selectable and local unsupported reason. Presence is separate from content length. Use exact object/mode matching to pair unambiguous moves without similarity blob reads; otherwise show removal and addition. Metadata limits return explicit scoped failure rather than silently truncated inventory.

Selected response: same envelope identity plus entry_id, side paths/presence/modes, current/proposed text, added_lines and removed_lines (one-based original-source lines), status and local failure. Preserve the existing renderer shape where possible. Cache bounded immutable successes; failures remain retryable. No persistent approval or review state is stored in this cache.

## API contracts

Proposed additive GET /api/plan/<work_id>/design-inventory and GET /api/plan/<work_id>/design-comparison resources. Inventory accepts a previously issued comparison identity for same-pair retry; selected read requires that identity and entry_id. Server resolves mapping and pins, validates membership and refuses arbitrary paths/revisions. Backend task records concrete wire fields/status codes and hands them to the browser task before integration.

Bind the response to the content-only endpoint's meta.id and sha, mapped to work_id/document_sha. Keep document SHA distinct from Git proposal revision. A stale document or unauthorized pair receives a typed scoped refusal. A valid retained old pair remains readable when HEAD advances. A missing retained pair is unavailable, with explicit refresh.

Use a batched tree/object metadata computation (equivalent to name/status diff) with modes and IDs; no content-based rename similarity pass. Selected text budget is at most 2 MiB combined, with explicit output and diff execution bounds. Git reads retain the ten-second bound; implementation must enforce limits during acquisition/computation, not only after unbounded capture. Use native bounded Git line diff or another demonstrably bounded algorithm. Retain legacy full-read compatibility only outside progressive loading; browser Design reads must no longer invoke the eager legacy resource.

## Logic flow

```mermaid
sequenceDiagram
  participant UI as Design tab
  participant API as Plan resources
  participant Git as Authorized pinned repository
  UI->>API: Inventory for displayed work and document identity
  API->>Git: Resolve registered owner, mappings, pair, tree metadata
  API-->>UI: Identity and path/status entries only
  UI->>API: Select comparison identity and entry
  API->>API: Revalidate authority and membership
  API->>Git: Cache miss: read only selected sides within bounds
  API-->>UI: Bounded lines/text or file-local failure
  UI->>UI: Apply only if work, pair and selection still match
```

Restart loses disposable cache only. Reconstruct metadata from retained pins after authorization; unavailable revisions require refresh. Retrying an oversized/unsupported file cannot invalidate its siblings. New HEAD leaves the open pair stable. Design loading must not depend on C4 scheduler readiness.

## UI experience

Surface: existing /plan/<id> Design tab in static/plan_viewer.js and plan_viewer.css. Audience: engineering reviewers inspecting proposed architecture documents. Mode: Operate. Reuse PRODUCT.md and cascade/war_room/UI-DESIGN.md, tab controls, theme tokens, status labels, changed-block navigation and narrow stacking. Preserve Work, C4 and approval behavior.

States: inventory loading/empty/ready/failure with retry; unselected prompt; selected loading/ready/oversized/unsupported/missing-pin failure; newer revision notice and explicit refresh. Selecting a file is the only trigger for its content request. Preserve selection and keyboard focus across retry; label statuses in text, announce local loading/failure, and do not use color alone. Test 1440x900 and 390x844 in light/dark modes, long Unicode paths, keyboard tab/activation, focus visibility and independently scrollable/wrapping content. Both sides, proposed-only display and previous/next highlights retain correct source lines.

Apply skills/ui-design/SKILL.md to implementation and independent UI verification metadata and mirrored Skills sections. Pinned upstream archive/native engine are absent from this Epic's declared inputs and inspected checkout; use the documented fallback with explicit product/visual files and real rendered evidence. Native context/shape-reference evidence remains unavailable; no download/install is authorized.

## Architecture and verification plan

### Diagram impact inventory

| Level/views | Owner and anchors | Impact, task owner and verification |
|---|---|---|
| cascade-landscape, cascade-context | Root DESIGN.md, REQ-ROOT-011 | Unchanged actors/external systems: only resource scheduling inside War Room changes. Review model boundaries. |
| cascade-containers | Root DESIGN.md | Unchanged runtime/data boundaries; disposable in-process cache introduces no store or service. |
| cascade-war-room-components | cascade/war_room/DESIGN.md | Existing HTTP, Dashboard and Diagram comparison responsibilities remain; backend/browser tasks preserve routing and ownership. |
| cascade-supervisor-components, cascade-workspace-code | cascade/workspace/DESIGN.md; architecture mappings | Reuse mapped-root authorization; no workspace persistence or scheduler change. Backend traces split destinations and fails closed. |
| cascade-diagram-review-code | War Room design; comparison_context, plan_comparison, compare_document, initPairedC4Review, renderDocumentComparison | Planning proposal retains the source-backed coordinator-to-pair edge and adds the line-comparison edge. Backend task adds native inventory, selected-read and cache/authorization entry points; browser task adds actual selection loader entry points and relationships, synchronizing contract metadata. |
| cascade-war-room-http-code, cascade-dashboard-code | War Room design; WarRoomRequestHandler._handle_plan_resource, bootstrapPlanViewer | Backend adds actual resource handler anchors; browser reconciles lazy loading and generation ownership. Check source kinds and component parents; remove stale anchors. |
| cascade-comparison-render-code, cascade-architecture-browser-code | Workspace derived rendering and War Room architecture browsing | Unchanged: no model semantic diff, SVG, scheduler or architecture-browser implementation in this feature. Regression checks ensure Design does not invoke renderer. |
| Supplementary behavior | War Room committed-planning sequence, REQ-WARROOM-COMPARE-006, DEC-WARROOM-PLAN-READ-002 | Selected success, file-local failure, unavailable pins, cache restart, newer HEAD and stale browser response traced by all tasks. |

### Architecture proposal and ownership

Authoritative model remains architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}; no separate model. Root and Workspace requirements remain single-owned. War Room proposal adds REQ-WARROOM-COMPARE-006 for metadata identity and restart/cache authorization. Current plan_comparison is still eager; this is a proposal, not implemented-behavior evidence. New symbols must be real source-linked native Code nodes at delivery, not fictional source declarations in the planning model.

### Verification and evidence

Backend: real temporary Git histories with multiple commits, unrelated edits, rename/move, duplicate blobs, mode transitions, empty/add/remove files, spaces/tabs/newlines/Unicode, split roots and unauthorized selection. Instrument blob/diff/process counts; test selected oversized/repetitive input, cache bounds/hit behavior, mapping identity and restart. Reuse tests/war_room/test_plan_comparison.py and applicable HTTP suites.

Browser: focused existing Node/Chromium plan-viewer fixtures and held-response races; a delayed C4 response cannot block the Design inventory. Independent verifier runs delivered candidate with production-path API fixtures, checks comment anchor and canonical approval guard while file read fails/retries, and reports timing/bytes/work counts without a universal latency promise. Broader forwarded/concurrent lifecycle acceptance remains feat_069_004.

Architecture: validate source contract and local rendering using existing pinned software; inspect source declarations and links. Independent delivered-revision browser verification follows context → container → component → Code, Level up, deep-link reload and representative pinned source links. Check stale renamed/deleted symbols and component ownership. Warm navigation must reuse artifacts; no per-view renderer process or loosened render bounds.

### Planning review

Reviewed root goal, War Room comparison/read sections, Workspace derived comparison/mapping boundary, native Diagram review/HTTP/Dashboard views and their current source anchors. Normal current path resolves registered pair then eagerly reads changed blobs; failure path refuses missing owner/branch/revisions. The proposal replaces only Design acquisition and adds same-pin cache recovery. Implementation and independent navigation verification remain assigned delivery work; no claim of completed runtime acceptance.

## Task breakdown
- task_069_002_005
- task_069_002_004

| Task | Scope | Dependencies |
|---|---|---|
| task_069_002_001 | Git metadata and selected Markdown API | None |
| task_069_002_002 | Lazy Design UI | task_069_002_001 |
| task_069_002_003 | Independent delivered-candidate verification | Both implementation tasks |

1. Git metadata inventory and bounded selected Markdown API, including backend architecture reconciliation.
2. Design tab on-demand selection, retry and revision guards, dependent on the API; includes browser architecture reconciliation and UI self-review.
3. Independent delivered-candidate API/browser/performance and architecture verification, dependent on both implementation tasks. Report material findings for owner disposition; do not independently patch implementation.

### Planning handoff evidence

Architecture proposal committed at 07e0b5533 (War Room DESIGN.md, model.dsl and source contract). Source-contract validation passes with 733 elements, 1,018 relationships and 27 views. git diff --check passes; existing tests/war_room/test_plan_comparison.py reports 10 passed in 5.31 seconds. A duplicate relationship found by the first validation was removed before commit; the existing pair relationship was preserved. No product implementation was changed.

Task metadata and mirrored Skills sections confirm the UI adapter on task_069_002_002 and task_069_002_003. Backend task is active; browser and independent verification are dependency-queued. Owning checkout is clean. Supported local rendering, actual Code navigation and delivered runtime acceptance have not been run in this planning turn and remain explicit verification work; this handoff is not plan sign-off or a completion recommendation. The architecture proposal and inherited full-stack views remain subject to exact-revision architecture review/publication.

## Risks & upward questions

Content-based rename detection would violate zero-blob discovery: use exact metadata pairing or explicit delete/add. Split documentation authorization must be resolved from configured mappings, not inferred from the tracking checkout. Bounds must protect subprocess capture and line algorithm work. UI native context evidence is unavailable as recorded above. No Epic contract amendment is required.

## Decision log

Decisions are recorded through record_decision.

- `dec_001` · 2026-12-30 · Feature Lead · **API contracts**
  Chose Use metadata-only pinned design inventory and an authorized per-entry comparison resource with bounded disposable caching. Pair exact moves from metadata; expose ambiguous or edited moves as removal/addition..
  Rationale: The current eager loop opens and compares all changed designs. Splitting discovery from selected text eliminates unselected work while preserving multi-commit and mapped-root correctness without content-based rename reads.
  Honors: REQ-ROOT-011; DEC-WARROOM-PLAN-READ-002; REQ-WARROOM-COMPARE-006; canonical approval and C4 sibling ownership..

- `dec_002` · 2026-12-30 · Feature Lead · **Architecture and verification plan**
  Chose Retain system/container/component boundaries and reconcile the Diagram comparison, HTTP and Dashboard native Code views in named backend/browser tasks; use independent delivered-revision verification..
  Rationale: Metadata discovery and selected Markdown change acquisition inside existing War Room boundaries. The proposal adds a source-backed line-comparison edge and an owning identity/recovery requirement. C4 rendering internals remain sibling-owned. UI source archive/native-engine evidence is unavailable; use the adapter's explicit fallback and record the limitation.
  Honors: Design implementation-depth contract; REQ-WARROOM-COMPARE-006; existing source contracts and revision-pinned publication workflow; UI adapter metadata and independent verification requirements..

- `dec_003` · 2026-12-30 · Feature Lead · **Final integration review**
  Chose Accept the integrated feature at a4befd31e (verification merge e589fe362). Backend replacement task_069_002_004, UI replacement task_069_002_005 and independent verification task_069_002_003 satisfy the approved scope. No further implementation task or requirement change is needed..
  Rationale: Reviewed the feature's six acceptance requirements, complete successor/verification task records, accepted Architect decisions, final HTTP/browser interfaces, integrated verification diff and docs/task_artifacts/task_069_002_003_verification.md. Only the completed verification task record differs from accepted d3b795c7; runtime and tests are unchanged. Evidence establishes zero design blob reads/diffs for inventory, selected-only cold reads, authorization before warm reuse, real multi-commit metadata cases, configured split HTTP confinement, explicit refresh and late-response isolation with Work/comments remaining usable. The real race fixture checks general-comment document identity; inline source anchors are separately covered by test_active_plan_anchor_across_commit and the Architect's accepted review. Reviewed root DESIGN.md, War Room comparison requirement/decision and sequence, Workspace ownership/evidence interfaces, and the Diagram review/HTTP/Dashboard model-source boundaries. War Room design describes the delivered entry points, limits and recovery. Existing parent ownership remains correct; no further design edit is needed. Accepted independent evidence validates 27 views and actual context-to-Code, pinned source, Level up and reload with warm artifact reuse; no system/container or rendering-boundary change requires another diagram. git diff --check 07e0b5533 HEAD passed and the checkout was clean. No new cross-task gap justified repeating accepted browser/render suites. Limits retained: native UI archive/engine guidance unavailable under the approved fallback; timing is a single local sample, restart uses cache clearing, and broad forwarded/concurrent acceptance remains feat_069_004.
  Honors: Approved feature acceptance requirements 1–6; REQ-ROOT-011; REQ-WARROOM-COMPARE-006; DEC-WARROOM-PLAN-READ-002; stable Epic scope and sibling C4/performance ownership. Cascade owns automatic closeout and PR publication..

## Closeout

Completed child work: `task_069_002_003` (Independently verify lazy Design review and pinned architecture navigation), `task_069_002_004` (Discover pinned design metadata and compare one authorized Markdown entry), `task_069_002_005` (Load Design comparisons on selection with pinned retry and refresh). Reconciled child cancellations: `task_069_002_001` (Discover pinned design metadata and compare one authorized Markdown entry), `task_069_002_002` (Load Design comparisons on selection with pinned retry and refresh).
