---
id: task_069_003_001
title: Separate semantic C4 inventory from selected comparison resources
tier: task
status: completed
parent: feat_069_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: ec446b59d871a1fe57e32092d6cc49d51b27a23b
created: '2026-12-30'
updated: '2026-12-30'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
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
---
# Separate semantic C4 inventory from selected comparison resources

## Parent Feature

[feat_069_003](../../features/2_active/feat_069_003.md)

## Depends on

None.

## Objective

Implement the backend contract in feat_069_003 so C4 inventory becomes usable before selected target details and combined SVG. Read the full Feature plan and the architecture proposal at daf57ecc6. Preserve existing project integration versus projected proposal semantics and publication authority.

## Owned scope

Own cascade/war_room/plan_comparison.py, relevant preview/resource dispatch in server.py and architecture_routes.py, necessary Workspace semantic/snapshot/comparison/cache changes, focused backend tests, and corresponding War Room/Workspace DESIGN.md and architecture model/views/source-contract reconciliation. Do not implement the browser UI, Design-tree feature, or change shared approval authority. Coordinate any necessary transport change in the task closeout for the dependent UI Task.

## Observable outcomes

- Opening a plan triggers no C4 work. Inventory requests return bounded view key/level, side presence and semantic status, pair identity, newer-revision indication and minimal navigation metadata; no target arrays, combined targets or SVG bytes.
- Fingerprint committed model entry point, include/view closure and contract with repository/mapping and render/adapter settings. Equal architecture inputs reuse verified projections while side-specific source pins remain correct. Different inputs use complete compute_c4_semantic_diff indexes; shared element and relationship edits affect all relevant views, never merely the edited DSL file's views.
- Selected reads validate work, both opaque snapshots and key/level membership before caches. Return only selected target metadata and one verified combined overlay. Preserve removed/renamed targets and rewired relationships. Inventory can be ready while layout is pending or failed.
- Keep renderer admission and artifacts in C4RenderScheduler. Permit the existing bounded multi-view batch after first selection; reuse its operation across subsequent selections instead of starting a process per view. Do not assemble/read unselected SVGs for selected responses. Keep 100-view, 5,000-membership, source and SVG response limits and fail explicitly above bounds.
- Restart/retry keeps the authorized pair, shared projection evidence and operation identity, reattaches to pending work or revalidates durable output. Invalid/missing artifacts cannot produce ready partial graphs. Newer HEAD is announced; only explicit refresh moves pins. Conflicts remain local.
- Preserve supported split documentation/published review behavior and explicit unavailable draft preview when architecture is split. Avoid eager compatibility fallback in the new production path.

## API handoff

Prefer explicit inventory and view resources at POST /api/architecture/plan-preview. Inventory accepts work_id and optional snapshot_ids; view requires work_id, snapshot_ids, view_key and level. Equivalent adjacent routes are acceptable if documented in the Feature contract and all callers/tests are migrated. Preserve legacy callers until UI delivery, without forcing new reads through eager expansion. Document final JSON examples and failure statuses in this Task's closeout.

## Architecture acceptance

Reconcile cascade-diagram-review-code, cascade-war-room-http-code, cascade-comparison-render-code and affected cascade-architecture-browser-code nodes with actual symbols for fingerprint reuse, inventory, selected detail and durable artifact read. Add significant new native Code nodes with correct declaration kind, cascade.parent, sourcePath and sourceSymbol; synchronize workspace.contract.json and views. Preserve stable semantic IDs and resolve design/model/source links. Existing context/container/component boundaries remain unless implementation reveals a concrete change, which must be reported.

Trace one normal selection and one failed/interrupted same-pair restart from request through semantic index, scheduler ledger and verified artifact. Reconcile prose with actual code and keep delivery chronology in this work record. Run source-contract validation and supported local rendering for changed model; independent Task verifies actual UI navigation on delivered candidate.

## Focused verification

Extend existing plan comparison, c4_diff, c4_comparison and scheduler/snapshot scenarios as needed. Use real pinned Git revisions for unchanged architecture across code revisions, shared target/relationship edit, added/removed views, native Code, integration conflict and split mappings. Assert bounded inventory payload without target/SVG work; selected response contains exactly one view; malformed/foreign pair and unknown key refuse before cache use. Count semantic work, admissions and render processes for cold/warm and repeated navigation rather than adding timing sleeps. Verify restart and invalid artifact behavior with existing durable scheduler fixtures.

Record commands/results, measured request bytes/work counters, reviewed designs and any gaps. Do not install dependencies or update accepted snapshots. Prefer a few high-signal integration tests over redundant unit coverage.

## Skills

- skills/design/SKILL.md
