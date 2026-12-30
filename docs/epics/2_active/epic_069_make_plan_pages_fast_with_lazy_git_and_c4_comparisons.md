---
id: epic_069
title: Make plan pages fast with lazy Git and C4 comparisons
tier: epic
status: active
parent: null
children:
- feat_069_001
- feat_069_002
- feat_069_003
- feat_069_004
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2026-12-30'
provider: codex
flex_mode: false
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
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: true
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
---
# Make plan pages fast with lazy Git and C4 comparisons

## Intent

Make Epic, Feature and Task plan pages open quickly and remain usable while the owning teams work, including when accessed through SSH forwarding. Load the selected work item's Markdown immediately, with its usual navigation and review threads available independently of expensive design comparisons. When a reviewer opens the design tree, discover added, removed, modified and unchanged documents efficiently from Git metadata. Retrieve and calculate an individual file comparison only when the reviewer selects it. Apply the same principle to C4: present a compact, accurate overview of the affected views and obtain the detailed comparison for the selected view on demand.

The regression is `/plan/epic_067#plan-comments` on 2026-12-21. The page shell and health endpoint answered in less than one second, but `/api/doc/epic_067` intermittently exceeded its ten-second deadline and the browser displayed Timed out after 10s even when accessed directly on the server. One successful response took 6.56 seconds and returned about 347 KB, of which about 276 KB was the comparison payload. The current `plan_comparison` enumerates both trees, reads both versions of every DESIGN.md and computes changed documents eagerly. The plan page waits for that response before revealing the comments. Reproduce the failure and address the amount of work in the initial request rather than masking it with a longer timeout.

### Existing behavior and remaining scope

Use the War Room improvements in `79869f16b` and `5563e244b` as the starting point for measurement. The server already negotiates gzip for large JSON responses. Architecture documentation lookup checks membership in the selected pinned view without building the entire comparison. Board updates from local writes use an event stream. Reuse these paths and keep their regression coverage.

The document handler still calls `plan_comparison` while preparing the initial response. Measure time to readable Markdown separately from transfer size, time to the comment anchor, tree discovery, first selected diff and first selected C4 view. Include an assertion that delaying or failing comparison work cannot hold up the document. Confirm that a revision change during a delayed response cannot attach stale comparison data or comments to the new revision. Report cold and warm results for the same fixture with compression enabled on both sides.

### Success criteria

1. **Render the work item first.** Introduce a lightweight initial read for the selected Epic, Feature or Task Markdown and the essential page identity/navigation. Show the proposed document promptly; load review threads independently so `/plan/<id>#plan-comments` reaches the comments even when comparison or architecture work is slow or unavailable. Retrieve original-brief comparisons, readiness and other potentially expensive review projections independently as appropriate. Preserve the existing ability to compare the plan with the original brief or base plan, review comments, and act when live readiness permits. Pending or failed comparison reads display scoped status and retry; they do not hide the plan or comments. Approval stays unavailable whenever required readiness is unknown or stale. Demonstrate the actual browser journey on an Epic and a Feature, including an active team, page refresh and forwarded access.
2. **Discover the Markdown tree using Git tree/diff metadata.** Against the two authorized committed revisions, use a batched Git name/status diff (`git diff --name-status -z` or an equivalent blob/tree metadata computation) plus tree metadata where needed to show the hierarchy, including unchanged entries without reading their Markdown contents. Mark paths as added, modified, removed or unchanged, and handle rename/move and file-type transitions explicitly. Distinguish missing from present-but-empty files. Reuse the same comparison identities and tree status for the document navigation and selected file. Work with the existing mapped architecture documentation roots for both colocated and separate tracking repositories. Handle filenames containing spaces, Unicode and other legal Git path characters safely. Prove the inventory is accurate across multiple commits, renames, added/removed trees, empty documents and unrelated changes; the tree request performs zero full-document blob reads or line-diff calculations for the design inventory.
3. **Load and compare a single Markdown document on selection.** Fetch only the selected file's before/after content against the pinned comparison pair, and calculate a bounded, accurate line diff using Git's native diff or an equivalent scalable algorithm. Preserve the current side-by-side, proposed-only and change highlighting experience, including whole-file additions/removals and stable lines for revision-bound review comments. Bound work and response sizes per selected document; a large file or failed request must leave other tree entries usable. Cache/reuse immutable results keyed to authorized revision and document identity. A new proposal commit must not silently change another already-open comparison; show a newer revision and refresh explicitly. Rapid selections, refresh, retry and late responses preserve the current file and snapshot identity. Demonstrate that opening the plan or browsing the tree never computes line diffs for unselected documents, even when many large designs have changed.
4. **Apply on-demand comparison to C4.** Preserve the current semantics of current integrated project versus expected integrated proposal, native Code navigation, view keys, semantic change identity and the single-diagram overlay. Use Git model/contract/view input fingerprints to avoid unnecessary model work when the relevant architecture inputs are identical. When inputs differ, use the existing semantic model/diff/index contract to discover added, removed, changed and unchanged views accurately, including shared element or relationship changes that affect multiple views. Do not infer semantic view changes solely from changed DSL filenames. Produce a bounded, lightweight view inventory before retrieving detailed view comparison data. Load the selected view's target diff and SVG/layout payload on demand, reuse immutable cached artifacts and existing bounded/batched renderer where appropriate, and avoid new per-view process startup or eager SVG transfer/rendering in the browser. A cold model comparison or render can run through the existing asynchronous scheduler; the plan, comments and Markdown tree remain usable while it is pending. Preserve snapshot pinning, level-up, deep links, pinned source links, zoom/selection and comparison refresh. Exercise one unchanged model, a changed shared component, added/removed views, a native Code view, stale or interrupted snapshot, split documentation destination and integration conflict.
5. **Prove the performance improvement and review correctness.** Establish reproducible before/after measurements on the Epic 067 regression or equivalent isolated production-path fixture at comparable repository/worktree and model size, plus a large synthetic tree with many changed designs. Record cold/warm time to visible plan and comments, tree inventory latency, selected-file and selected-view latency, response bytes, blob reads, diff computations, Git process counts and renderer operations. Target visible plan and comments within two seconds on the representative local fixture under ordinary concurrent board/team activity; keep normal initial work safely inside the existing ten-second deadline and report actual timings under load. Require zero unselected design blob/diff/SVG work attributable to initial plan loading and no eager full-tree diff payload. Verify that repeated browser navigation reuses cached results, independent panels remain usable during a slow or failed comparison, and results are correct against real pinned Git revisions. Reuse existing War Room browser, plan-viewer, Git and C4 regression coverage with focused additions for previously untested failure cases. Reconcile owning DESIGN.md, affected integrated C4 views and source contracts through the normal planning, implementation and closeout process.

### Required mock end-to-end regressions

Use the [scripted delivery fixture](../../../tests/lifecycle/README.md) with a real War Room browser session in CI. While the mock team advances a plan revision, hold back a Markdown comparison and a C4 response, then deliver the older results last. Separately fail each comparison and retry it. Assert that the plan and comment anchor remain usable, only the affected comparison reports failure, stale results cannot overwrite the current revision and approval stays disabled until current readiness is proven. Verify a successful retry displays the selected revision without duplicating comments or review actions.

## Macro-architecture

The plan page remains one War Room surface with independently fetched, revision-bound resources. Its first read returns the selected work record, essential identity and navigation only. Review comments, readiness and approval evidence, original-brief comparison, design inventory and C4 inventory have separate loading, failure and retry states. The browser keys each response to the work ID and immutable proposal or snapshot identity; a late response for an older identity cannot replace the current record or enable an action. Approval uses live authoritative readiness and remains disabled when that projection is pending, failed or stale. The Work, Design and C4 tabs retain their existing navigation, content hierarchy and theme tokens in [War Room visual guidance](../../../cascade/war_room/UI-DESIGN.md); this is an Operate surface for engineering reviewers. The comment anchor is reachable from a cold direct link, refresh and forwarded browser session even while either comparison is delayed.

The Git comparison boundary resolves the registered owner and committed base/proposal pair once, then reads tree entries and a batched name/status delta. It maps the union of authorized DESIGN.md paths to added, modified, removed or unchanged without opening document blobs. A selected-file request validates the same pair and path, opens at most that file's two sides, and returns a bounded line comparison. Content and diff caches use immutable pair plus path identity; a newer commit is announced and requires an explicit refresh. Git output is parsed as bytes with NUL delimiters so legal path characters, empty files, file-type changes and rename/move cases remain distinct. No unselected file line diff is performed.

The C4 boundary keeps current integrated project versus projected proposal semantics and the existing snapshot scheduler. An input fingerprint of the pinned model, contract and view closure allows unchanged architecture inputs to reuse prior artifacts. Changed inputs use the semantic model and diff index to classify all affected views, including shared targets, before the browser asks for one selected view's target details and bound combined SVG. The selected view is rendered or retrieved through the existing bounded scheduler and artifact cache. Pending, interrupted, stale and conflicting projections have scoped status; the rest of the plan stays usable. Native Code drill-down, Level up, deep links and source pins stay within the same snapshot pair.

### Diagram impact inventory

| Level and view key | Owner and source anchors | Proposed impact and verification |
|---|---|---|
| Landscape `cascade-landscape` and context `cascade-context` | Root [DESIGN.md](../../../DESIGN.md), model [model.dsl](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl) | No new actor or external system; confirm the existing operator-to-War Room boundary still describes progressive reads. |
| Containers `cascade-containers` | Root design and model | No deployment or data-store boundary changes; confirm existing War Room, Git workspace and renderer communication remains accurate. |
| Components `cascade-war-room-components`, `cascade-supervisor-components` | [War Room design](../../../cascade/war_room/DESIGN.md), [Workspace design](../../../cascade/workspace/DESIGN.md), `server._handle_doc_with_snapshot`, `plan_comparison.plan_comparison`, `c4_comparison.attach_comparison` | Show separate document, tree, selected-file, view-inventory and selected-view responsibilities with bounded calls and cache ownership. Verify source contract and component navigation. |
| Native Code `cascade-war-room-http-code`, `cascade-diagram-review-code`, `cascade-architecture-browser-code`, `cascade-comparison-render-code` | War Room and Workspace designs, `plan_viewer.bootstrapPlanViewer`, `plan_viewer.initPairedC4Review`, `c4_scheduler.C4RenderScheduler` | Feature implementation Tasks own exact new route, Git inventory/diff, browser state and C4 projection symbols in these views. Each Task must reconcile source paths, declaration kinds, `cascade.parent`, `cascade.sourcePath` and `cascade.sourceSymbol`, then verify Explore → Code → Level up, deep-link restoration and pinned source opening. |
| Behavior | War Room and Workspace designs | Replace the eager read sequence with independent load and selected-resource sequences, including failure, retry, stale response and restart from durable render state. Trace one normal and one failure/resume path against code. |

The Epic Architect owns the reviewable DESIGN.md and C4 proposal before plan sign-off. Feature Architects refine this inventory in each Feature plan; implementation Tasks reconcile the exact model and design links with delivered symbols. Validate the source contract, supported local render, all touched links and both navigation directions on the proposal and final implementation. Keep the proposal and accepted architecture snapshots distinct.

## Cross-module constraints

Reuse current plan and architecture comparison, Git ownership, snapshot identity, C4 semantic diff and renderer/cache services. Keep the Markdown comparison against the registered planning base and committed proposed revision, and the C4 comparison against the actual current integrated architecture and projected integration result as defined by existing contracts. Preserve all review/approval evidence, revision-bound comments, authorized paths and accepted snapshots. Keep GET/read paths read-only with respect to canonical product/work records, preserve existing render and resource bounds, and do not bypass required architecture validation for publication or approval. Avoid per-document Git process fan-out during tree discovery, browser-wide eager rendering, speculative prefetch of full diffs, unbounded payloads or blanket timeout increases. Use the smallest maintainable API and UI changes that provide independent progressive loading. Keep the UI familiar and measure real behaviour. This brief authorizes planning review.

## Core dependencies

The local planning and verification prerequisites are declared in dependency manifest revision 1 for the identified host: Python 3.12, Git, Node, Docker, PyYAML, cursor-sdk, LangGraph, SQLite checkpoint package, pytest, Playwright, Chromium and the pinned Structurizr image. All existing installations passed verification; no installation or upgrade is requested. The manifest's package-closure acquisition report is informationally incomplete for its non-package local sources, while canonical dependency checks are ready. CI and any separate deployment target must establish its own tool availability; local evidence is not a claim about that target.

Sequence the work around two contract dependencies: the light document API and revision identity must land before the browser uses independent resources, and the C4 selected-view API must preserve the existing semantic projection and scheduler/cache contract. The integrated regression slice consumes the delivered revisions from the preceding features.

## Feature breakdown

1. **feat_069_001 — Independent plan and review loading.** Split the initial work read from comparison, comments and readiness projections. Mount Markdown and navigation immediately; fetch comments and readiness independently with identity guards, scoped retry and fail-closed approval. Preserve original-brief review and existing actions. Own the Work tab and cross-tab shell; establish shared async state conventions for later features.
2. **feat_069_002 — Metadata-only design inventory and selected Markdown diff.** Add the authorized pinned tree inventory and selected-file API with bounded Git work and immutable cache identity. Adapt the Design tab for changed and unchanged context, rapid selection, additions/removals/renames, stale revisions and scoped errors. Depend on the first feature's identity and loading contract.
3. **feat_069_003 — C4 view inventory and selected view comparison.** Separate semantic view classification from selected-view target/SVG retrieval; reuse the existing snapshot scheduler and renderer bounds. Preserve integration preview, native Code navigation and the single-diagram overlay. Depend on the first feature's identity contract; coordinate cache and resource identity with the second.
4. **feat_069_004 — Integrated browser and performance acceptance.** Measure the baseline and delivered behavior on comparable pinned fixtures, including many changed designs and the scripted lifecycle browser regression. Check cold/warm and concurrent activity, payload/work counts, delayed/failed/out-of-order responses, forwarded access, Epic and Feature flows, accessibility and responsive states. Run on the delivered candidate revision from the preceding features; material findings return to the owning Feature before Epic closeout.

For the UI implementation and separate independent UI verification Tasks, Feature teams must assign `skills/ui-design/SKILL.md` in Task metadata. They own rendered evidence for loading, ready, empty, failed, stale and retry states; keyboard focus and anchor behavior; light/dark themes and narrow/wide viewports. Reuse existing `plan_viewer.css` and `UI-DESIGN.md` tokens. No new shared visual system is in scope.

## Open questions

- None block feature planning. The current plan comparison and C4 render contracts provide the baseline; detailed API shapes and cache placement belong in the Feature architecture proposals. A material change to comparison identity, authority or UI scope returns to Epic review.

## Decision log

- 2026-12-21 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-30 · Epic Manager · **Macro-architecture**
  Chose Load the work document, review threads, readiness and comparison resources independently under revision-bound browser state..
  Rationale: The synchronous comparison work currently delays the plan and comments and can attach late results after a revision change.
  Honors: The existing ten-second document deadline, authoritative approval readiness and revision-bound comments..

- `dec_002` · 2026-12-30 · Epic Manager · **Macro-architecture**
  Chose Discover design paths and status from pinned Git metadata, then read and diff only the selected document..
  Rationale: Tree browsing needs path identity and status, while eager blob reads and line diffs create the measured initial response cost.
  Honors: Registered planning base, committed proposal, authorized paths and existing comparison modes..

- `dec_003` · 2026-12-30 · Epic Manager · **Macro-architecture**
  Chose Classify C4 views from pinned semantic inputs and fetch the selected view through the existing scheduler and artifact cache..
  Rationale: Shared semantic changes can affect multiple views, and full view SVG delivery is unnecessary before selection.
  Honors: Integrated project preview, native Code navigation, combined overlay, render bounds and immutable snapshot identity..
## Amendment log

- 2026-12-25 · Clarified existing transport and architecture lookup improvements, the synchronous read still on the critical path and the comparison measurements. All five acceptance criteria remain in scope.
- 2026-12-25 · Added browser regression requirements for delayed, failed and out-of-order comparisons during scripted team activity.
