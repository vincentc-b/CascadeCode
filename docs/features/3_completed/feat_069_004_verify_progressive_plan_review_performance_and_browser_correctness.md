---
id: feat_069_004
title: Verify progressive plan review performance and browser correctness
tier: feature
status: completed
parent: epic_069
children:
- task_069_004_001
- task_069_004_002
- task_069_004_003
- task_069_004_004
depends_on:
- feat_069_001
- feat_069_002
- feat_069_003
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
approved_at: '2026-12-30T16:02:25.057224+00:00'
---
# Verify progressive plan review performance and browser correctness

## Parent Epic

epic_069

## Scope

Verify the integrated candidate from feat_069_001, feat_069_002 and feat_069_003 through reproducible before/after measurements, a scripted lifecycle real-browser regression, and separate independent UI/architecture verification. Extend test fixtures and CI coverage where evidence is missing; do not redesign the product or independently repair predecessor-owned product source.

## Acceptance requirements

1. Run comparable Epic and Feature journeys using the Epic 067 regression or an equivalent isolated production-path fixture at comparable repository/worktree/model size, and a large tree containing many changed designs. Pin baseline and candidate commits; use the same dataset, gzip setting, machine and declared concurrent board/team activity. Record actual cold/warm plan and comment visibility, inventory and selected-file/view latency, compressed/uncompressed bytes, design blob reads, line diffs, Git processes and renderer operations. Distinguish logical render admissions from subprocess counts and unavailable metrics from zero. Target plan and comments within two seconds locally and report headroom against the existing ten-second initial-request deadline; do not replace measurements with universal latency claims.
2. Initial plan loading performs zero unselected design blob/line-diff/SVG work and transfers no eager full-tree comparison. Metadata discovery reads no full design blobs or line diffs. Warm repeated selection reuses immutable resources; C4 selection retains bounded batch rendering rather than per-view renderer startup.
3. Extend the scripted lifecycle fixture with a real War Room browser session executed in CI. While scripted team activity advances a revision, hold Markdown and C4 replies, release old replies last, separately fail and retry each. Plan and comment anchor remain usable, only the failed panel reports error, stale data cannot replace current pins or enable approval, and successful retry duplicates neither comments nor actions. Verify live readiness and server-side refusal as well as disabled UI.
4. Independently verify the delivered revision on Epic and Feature direct links, refresh and forwarded access; 390x844 and 1440x900 in light/dark themes; keyboard navigation, focus, long identifiers, pending/empty/failed/retry/ready/newer-revision states. Record rendered evidence and findings with severity, owner and disposition.
5. Follow actual context → container → component → native Code navigation, Level up, reload/deep link and pinned source opening. Exercise normal, stale/failed and restart flows, shared semantic changes, unchanged models, added/removed views, split-documentation refusal/fallback and integration conflict. Reuse focused existing coverage for renamed/deleted declarations, changed ownership, invalid artifacts and render bounds; report what is source-only versus actual browser evidence.
6. Route material product defects to the owning Feature; do not claim completion until each is corrected on a verified candidate or explicitly dispositioned through owning review. Preserve accepted snapshots and revision-pinned publication safeguards.

## Data structures

No new production state. Test evidence records baseline/candidate revisions, fixture identity and size, work IDs, authorized comparison and snapshot identities, timing origin, cache state, activity profile, raw trials, response sizes and operation counters. Reports bind screenshots, commands, logs, findings and limitations to the tested commit. Existing scheduler ledgers own durable render recovery; browser request generation and immutable pins own stale-response rejection.

## API contracts

No production API changes. Exercise the lightweight document read, independent comments/readiness/brief reads, design inventory and selected comparison resources, and POST /api/architecture/plan-preview with resource inventory/view and the authorized snapshot pair. Existing missing/oversized/unsupported/failed/pending/refusal states remain meaningful. Tests must use actual HTTP handlers and production JS/CSS; interception is limited to controlled delays/failures and explicitly identified fixture boundaries.

## Logic flow

```mermaid
flowchart TD
  A[Pin baseline and integrated candidate] --> B[Prepare equivalent isolated fixtures]
  B --> C[Measure cold and warm journeys under declared activity]
  C --> D[Advance scripted team revision with comparisons held]
  D --> E[Release stale replies and exercise failure then retry]
  E --> F[Independent rendered and native Code verification]
  F --> G{Material findings}
  G -->|Yes| H[Route to owner and verify delivered correction]
  H --> F
  G -->|None unresolved| I[Publish exact revision evidence]
```

## UI experience brief

Engineering reviewers use the existing Work, Design and C4 tabs plus review controls in Operate mode. The job is to read a plan, reach its comments and inspect one pinned comparison without losing usable content during unrelated work. Reuse PRODUCT.md and cascade/war_room/UI-DESIGN.md, existing shared tokens and component ownership; no visual redesign or new product/visual documents. Independent verification uses skills/ui-design/SKILL.md in persisted Task metadata. Missing approved archive/engine inputs are an explicit native-guidance evidence gap; use the adapter's permitted source/browser fallback without installing or downloading tools. Both tasks that exercise UI receive the adapter.

## Architecture and verification plan

### Diagram impact inventory

Architecture root: architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}. Native Code ownership and declaration metadata must remain synchronized.

| Level / views | Design owner and source anchors | Impact, Task owner and verification |
|---|---|---|
| Landscape/context: cascade-landscape, cascade-context | DESIGN.md; operator and Cascade model elements | Unchanged: verification adds no actor/system. Independent verifier follows existing context entry. |
| Containers: cascade-containers | DESIGN.md; War Room, supervisor, renderer and Delivery verification test boundary | Unchanged: no deployment/persistence boundary added. Browser fixture uses the existing local test server and disposable Git repositories. Verify both product and test-only paths. |
| Components: cascade-war-room-components, cascade-supervisor-components | cascade/war_room/DESIGN.md; cascade/workspace/DESIGN.md | Unchanged: no product responsibilities move. Trace HTTP, Dashboard, comparison and durable scheduler boundaries against selected reads. |
| Components/Code: cascade-delivery-components, cascade-delivery-code | DESIGN.md#scripted-feature-delivery; tests/lifecycle/scenario.py::seed_lifecycle_scenario, start_lifecycle_war_room; tests/lifecycle/conftest.py::lifecycle_war_room; tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario | Performance/lifecycle Task owns test-only extension and reconciliation. Prefer extending existing orchestration; if a significant browser entry point is added, add its actual source path/symbol, native Function kind, parent and relationships to model/contract/Code view. Verify integrated navigation and source links after delivery. Do not label future symbols as implemented. |
| Code: cascade-dashboard-code, cascade-war-room-http-code | War Room design; bootstrapPlanViewer, mountPlanResources, initPlanComments; WarRoomRequestHandler._handle_doc_with_snapshot, _handle_plan_preview | No production code change planned. First Task instruments externally; independent verifier checks first content, independently loaded review state and fail-closed approval. |
| Code: cascade-diagram-review-code, cascade-architecture-browser-code | War Room design; comparison_context, design_inventory, design_comparison, draft_diagrams, createC4Selection, _snapshot_projection | Existing structure covers inventory, selection, authorization and stale generations. Verify selected-only work, current pins, full Code navigation and pinned source; no model edits for instrumentation alone. |
| Code: cascade-comparison-render-code | Workspace design; preview_fingerprint, compute_c4_semantic_diff, comparison_source, attach_comparison, comparison_batch, C4RenderScheduler | Existing view covers derived data, bounded batches and scheduler ownership. Verify cold/warm operations and same-pair recovery; no new persistent state or renderer introduced. |
| Supplementary behavior | War Room comparison sequences; Workspace derived comparison rendering; root scripted Feature delivery sequence | Product sequences remain valid for evidence-only changes. First Task reconciles root test sequence/verification references if the browser lifecycle changes its inspectable coverage; independent verifier traces one normal and one failed/restarted scenario. |

### Planning review and verification

Reviewed root DESIGN.md architecture and scripted-delivery references, cascade/war_room/DESIGN.md progressive comparison and Code navigation sections, cascade/workspace/DESIGN.md derived rendering/recovery, model/view declarations and existing predecessor verification evidence against candidate 85a3f8b97e51d4eaf482d2f66061b4393750adb5. validate_c4_workspace passed for all 27 views. Source inspection confirms selected design authorization and local failure handling, and draft C4 pair membership checks before selection. Existing native Code views name the affected product entry points.

C4 impact decision: retain product model unchanged because this scope adds verification rather than runtime behavior; the performance/lifecycle Task owns any test-only native Code reconciliation. Separate DESIGN decision: retain product design prose because it already specifies independent reads, selected resources, durable scheduler recovery and source pinning; reconcile root scripted-delivery coverage after actual test delivery. Planning review does not claim a fresh render, measured performance or browser navigation pass. Those are acceptance work. Review all final design/model diffs for unique requirement ownership, valid links and absence of delivery-history prose before completion.

### Integrated acceptance evidence

85a3f8b97e51d4eaf482d2f66061b4393750adb5 remains the planning reference only. Final measurements and independent acceptance must bind to the exact integrated candidate containing all three predecessor deliveries after feat_069_003 completes and merges. PR #399 repair validation alone does not establish integration. Fixture preparation may proceed; final acceptance waits for that candidate.

Measure visible readable plan and visible anchored #plan-comments independently from navigation start on both Epic and Feature pages under declared ordinary concurrent activity. Label forwarded timings separately from the two-second local target. Record both Design commits and both C4 snapshot IDs across scripted revision advancement, each retry and explicit refresh. Open representative native Code source on the displayed side, reload its deep link and use Level up; correlate warm navigation with the scheduler ledger and measured process counts.

These clarify the existing approved acceptance scope; no Epic amendment or new architecture boundary is introduced. The existing diagram impact inventory and design ownership decisions remain applicable. Reconcile cascade-delivery-code and its source contract if the delivered fixture adds a significant entry point.

### Renderer bounds evidence clarification

Feature 003's dec_007, relayed by epic_069 in relay-c4-bounds-dec007-task002, clarifies that the default 180-second deadline applies to each renderer operation, not aggregate model/comparison, queue, polling or end-to-end time. On the final integrated candidate, pin effective settings and report each operation's execution time separately from queue/poll and end-to-end duration. Confirm the reported read-only defaults against that candidate: 1 active / 32 pending, 1536 MB memory, 2 CPUs, 256 PIDs and 512 MB tmpfs. Count logical admissions and actual renderer processes for cold and distinct warm selections; verify zero unselected SVG delivery and that Work/comments remain usable through scoped failure and same-pair retry. An operation exceeding its effective deadline or a renderer startup for each warm selection is material and requires owner disposition. Retain the preliminary 201–255-second aggregate cold cost explicitly; this clarification establishes neither acceptance nor a waiver of repair/publication or final integrated-candidate gates.

The existing diagram impact inventory and separate DESIGN no-change rationale remain applicable: this clarifies measurement attribution for existing scheduler behavior and adds no implementation boundary or state. No fresh architecture validation, render or browser pass is claimed by this update.

### Verification ownership and bounds

First Task owns reproducible measurements, focused scripted-browser regression and CI invocation, plus test documentation/model reconciliation. Second Task depends on its delivered commit and independently reproduces critical evidence with real pinned Git and rendered UI. Reuse existing tests/war_room/test_plan_viewer.py, test_plan_comparison.py, tests/workspace/test_c4_source.py and scheduler/comparison tests; add only missing observable lifecycle/failure coverage. No full repository suite by default. Existing approved installations suffice; no acquisition or upgrade authorization.

## Task breakdown
- task_069_004_004
- task_069_004_003

| Task | Assignment | Dependency |
|---|---|---|
| task_069_004_001 | Measure progressive plan performance and add scripted lifecycle browser acceptance; own test architecture reconciliation. | None |
| task_069_004_002 | Independently verify progressive plan review on the delivered candidate, including rendered UI and pinned native Code navigation. | task_069_004_001 |

Both persisted Task metadata and mirrored Skills sections contain skills/ui-design/SKILL.md and skills/design/SKILL.md. Dependency order was verified with list_children. Cascade committed the plan, decisions and assignments; the integration checkout was clean after minting. Browser/performance execution is delegated and remains pending.

## Preliminary performance observations

Task 001 reported measurements on candidate `0b7ab031` in handoff `task_069_004_001:plan-observations-1`. Sequential cold Chromium/board trials measured Epic readable plan/comments at 668/890 ms and Feature at 620/753 ms. A separate stress run overlapping four repository builds/browser trials and a cold renderer measured Feature at 10590/15359 ms. These are reported preliminary observations, not independently reproduced acceptance evidence; retain raw trials and exact timing definitions in the Task report.

Retain the stress result as an unresolved load-sensitivity finding for feat_069_001. Task 002 must independently reproduce Epic and Feature timings under declared ordinary concurrent team activity on the final integrated candidate, recording workload and resource conditions separately from the stress profile. Neither the sequential result nor the stress result alone settles the two-second ordinary-activity target or initial-request deadline headroom.

Reported candidate cold full-model plus selected C4 batch duration was 201–255 seconds; warm navigation used zero additional submissions. Route bounds and amortization verification to feat_069_003, distinguishing end-to-end cold duration, logical submissions and actual renderer process counts. Do not infer a render-bound violation or full warm-process reuse solely from these aggregate figures. Material findings require owning-review disposition before completion.

This evidence clarification changes no production scope or architecture boundary. Existing diagram inventory and separate DESIGN no-change rationale remain applicable; no new design/model validation or browser acceptance is claimed by this planning update.

## Risks & upward questions

- Baseline comparability must be demonstrated rather than inferred from historical timing. Use an isolated baseline checkout; never mutate trunk or another team's checkout.
- Earlier evidence did not measure all Git/render subprocess counts or the full scripted-browser lifecycle. These remain required here.
- Approved UI archive/engine were unavailable to the prior verifier. Recheck registered locations and record fallback limitations; do not acquire tools.
- Source reports draft C4 refusal for split architecture repositories; test the explicit published-review fallback without widening scope into new split preview support.
- Dependency projection is satisfied; predecessor product corrections, if needed, require owner delivery before final acceptance.

## Decision log

Decisions are recorded through Cascade record_decision.

- `dec_001` · 2026-12-31 · Feature Lead · **Scope and verification**
  Chose Use two sequential Tasks: reproducible performance/lifecycle acceptance followed by independent delivered-candidate UI and architecture verification..
  Rationale: The product behavior is delivered by predecessor Features. Extend missing acceptance coverage without duplicating product implementation; route material defects to their owners. Keep exact commit evidence and the approved plan stable.
  Honors: Epic success criterion 5, required scripted browser regression, frugal engineering and independent UI verification..

- `dec_002` · 2026-12-31 · Feature Lead · **Architecture impact**
  Chose Keep existing product C4 views unchanged for verification-only scope; assign test-only cascade-delivery-code reconciliation to the performance/lifecycle Task if its significant entry points change..
  Rationale: The 27-view source contract validates and existing product Code views describe HTTP, Dashboard, selected comparisons and durable render recovery. No production actor, state or interface is introduced. Independently verify actual navigation and source pins on delivery.
  Honors: Design skill full-stack diagram impact inventory and native Code coverage; no accepted snapshot rewrites..

- `dec_003` · 2026-12-31 · Feature Lead · **Design ownership**
  Chose Retain War Room and Workspace DESIGN prose; reconcile root scripted-delivery design and test evidence references against actual delivered coverage..
  Rationale: Existing product designs already specify independent reads, pinned selections, scoped failures and restart recovery. The current lifecycle README is HTTP-only, so the delivered browser test must update its owning documentation without claiming future coverage at planning time.
  Honors: One authoritative design owner; current facts separated from work-record plans and execution evidence..

- `dec_004` · 2026-12-31 · Feature Lead · **Integrated acceptance evidence**
  Chose Bind final acceptance to the exact integrated candidate after feat_069_003 completes and merges; retain 85a3f8b9 as planning reference only..
  Rationale: Epic planning-constraints and integrated-evidence messages clarify existing scope. PR #399 repair validation is not integration. Record independent navigation-start plan/comment timings, both Design commits and both C4 snapshots across advance/retry/refresh, and scheduler-correlated warm navigation evidence.
  Honors: Approved Epic acceptance scope, revision-pinned evidence and existing two-Task ownership; no Epic amendment..

- `dec_005` · 2026-12-31 · Feature Architect · **Performance finding disposition**
  Chose Retain reported stress load sensitivity as unresolved evidence and require Task 002 to reproduce ordinary contention on the final integrated candidate..
  Rationale: Task 001 handoff plan-observations-1 reports sub-second sequential visibility but 10590/15359 ms Feature visibility under four overlapping builds/browser trials and a cold renderer. Neither profile alone establishes ordinary-activity acceptance. Route document/readiness findings to Feature 001 and cold C4 bounds/amortization to Feature 003; distinguish submissions from process counts.
  Honors: Approved two-second ordinary-activity target, exact revision evidence, independent verification and predecessor product ownership; no scope expansion..

- `dec_006` · 2026-12-31 · Feature Lead · **Renderer bounds evidence**
  Chose Apply Feature 003 dec_007 to final independent verification: assess deadlines per renderer operation and retain separate queue/poll, end-to-end and process-count evidence..
  Rationale: The Epic relay clarifies existing bounded-batch acceptance. Preliminary 201–255-second aggregate cold cost is not itself a per-operation violation or final acceptance; verify effective settings, cold and distinct warm selections, unselected SVG delivery and scoped failure/retry usability on the exact integrated candidate.
  Honors: Approved scope, owner disposition, unchanged repair/publication and integrated-candidate gates; no Epic amendment..

- `dec_008` · 2026-12-31 · Feature Lead · **Final integration review**
  Chose Keep Feature acceptance open for the lifecycle diagram reconciliation and explicit owner dispositions of load-sensitive timing and cold C4 cost; retain accepted Task 002 and Task 003 evidence..
  Rationale: Reviewed clean integrated e131b71aa containing ce51bcba9 and bcf996f4f. Product and architecture files are unchanged from independently tested a6a8c6a69. Accepted evidence closes late replies after recovery, active Feature stale approval refusal (409), and distinct warm-view zero incremental scheduler attempts/Docker launches. Both affected lifecycle cases passed together in 43.41 s; no rerun needed. Root DESIGN.md's sequence still depicts release before current-pair recovery, so a focused documentation correction is required. Owner dispositions remain open in the verification report; sibling read_doc calls returned content_access_denied and are not evidence of missing dependency completion. All canonical dependencies remain satisfied. diff --check found only trailing whitespace inside the archived forward.patch evidence, not a product defect.
  Honors: Approved acceptance requirements 3, 5 and 6; existing child ownership; scoped content access; no requirement change or duplicate benchmark dispatch..

- `dec_009` · 2026-12-31 · Feature Lead · **Final integration review after lifecycle reconciliation**
  Chose Close the lifecycle documentation gap after Task 004 integration; keep Feature acceptance criterion 6 open only for the requested Feature 001 and Feature 003 owning-review dispositions..
  Rationale: Reviewed clean integration 9e7406acc containing merge 69d889e14, the full Task 004 assignment, root DESIGN.md sequence, and test_progressive_plan_during_delivery recovery/reload ordering. The diagram now shows both current panels recovered before obsolete replies arrive, retained content afterward, then joint plan/design advancement and reload. git diff --check 20a9a793..HEAD passed. Product and architecture model files have no diff from independently tested a6a8c6a69; no C4 update is needed because the prose correction changes no source entry point, relationship or boundary. Reuse the Architect's accepted Tasks 002/003/004 and recorded 43.41-second two-case pass; no benchmark or browser rerun warranted. All successor children are canonically completed. The committed independent report still leaves the load-sensitive forwarded Epic timing and cold C4 cost with owners; the Epic has already enqueued explicit disposition requests. No new Task, redispatch or requirement change.
  Honors: Acceptance requirements 3, 5 and 6; design closeout and unique ownership; approved scope, existing verification and external-review handoff..

## Closeout

Completed child work: `task_069_004_002` (Independently verify progressive plan review on the delivered candidate), `task_069_004_003` (Measure progressive plan performance and add scripted lifecycle browser acceptance), `task_069_004_004` (Reconcile lifecycle sequence diagram with verified late-reply recovery). Reconciled child cancellations: `task_069_004_001` (Measure progressive plan performance and add scripted lifecycle browser acceptance).
