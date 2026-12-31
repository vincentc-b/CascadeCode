---
id: task_069_002_001
title: Discover pinned design metadata and compare one authorized Markdown entry
tier: task
status: cancelled
parent: feat_069_002
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 5cf9e059320051621ee882285a2799e92bd7999c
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
cancellation_reason: 'Feature requested replacement by task_069_002_004. Reviewed f9f7ec802 against 1dc2b21fd. The real split-repository regression passes, including oversized runtime/committed review evidence and invalid ownership rows. Two observable disagreements with Workspace remain in that same authorization path.


  1. In plan_comparison._authorized_inventory, json.loads(mapping) auto-detects byte encodings. With a valid ownership index saved and committed as UTF-8 with BOM, ensure_target_repository_key raised WorkspaceError(''invalid design ownership index''), but design_inventory and design_comparison both returned ready and the selected body. Use the same UTF-8 text decoding and JSON parsing as Workspace on the bounded bytes before applying validate_design_index. Verify both Design resources refuse this committed mapping and a normal UTF-8 index succeeds.

  2. In _evidence_bytes the mode check compares HEAD to the stage-zero entry only. On Git with core.filemode=true I committed architecture/review-units.json as 100644, changed only its working mode to 100755 and left the index untouched. ArchitectureReviewStore._read() rejected unproved legacy evidence, while the same store called with evidence_reader=_evidence_bytes accepted it. Preserve Workspace''s clean-worktree proof for legacy review and receipt files under the existing read and time limits. Verify the dirty mode prevents split-pair resolution before cached text is served, and restoring the original mode recovers the same pair.


  Keep the metadata inventory, selected-file and wire contracts, and existing bounds. Route this work through the existing backend Task.'
cancelled_at: '2026-12-30T19:40:37.435129+00:00'
cancellation_request_id: task-review:task_069_002_004
cancellation_step: complete
---
# Discover pinned design metadata and compare one authorized Markdown entry

## Parent Feature

[feat_069_002](../../features/2_active/feat_069_002.md)

## Depends on

None.

## Objective
Implement the backend scope in feat_069_002: metadata-only authorized DESIGN.md inventory and bounded selected-file comparison, preserving the full registered base-to-proposal interval and mapped documentation roots.

## Outcomes
Read the complete parent Feature plan and owning War Room comparison design. Add design-inventory and design-comparison plan resources; document final request/response/status fields for the dependent browser task. Work/document SHA and immutable pair identity are separate. Resolve registered ownership, repository and mappings server-side; arbitrary revisions/paths are not authority. Validate membership and authorization before cache reuse.

Inventory must read zero design blobs and compute zero line diffs, including rename classification. Use NUL-delimited tree/object/mode metadata and exact unambiguous move pairing; ambiguous/edited moves are explicit removal/addition. Include unchanged paths, mode transitions, empty versus missing sides and legal Git names. Support colocated and split roots. No eager legacy comparison from new resources.

Selected reads fetch only up to two present regular-file sides, preserve source line numbers, and return file-local unsupported/oversize/failure states. Enforce combined text budget <=2 MiB, output size, acquisition and diff runtime/work bounds; do not rely on post-hoc size checks or unbounded SequenceMatcher for adversarial selected text. Keep Git's ten-second bound. Bounded disposable immutable caching keys repository/mapping, work/owner, revisions and side identities. Same-pair retry/restart revalidates pins, never silently reads HEAD. New commits only advertise explicit refresh.

## Ownership and architecture
Own plan_comparison.py, necessary plan routes in server.py, focused backend tests, and associated architecture reconciliation. Do not implement browser changes or C4 semantic/render internals. Reconcile cascade/war_room/DESIGN.md REQ-WARROOM-COMPARE-006 and DEC-WARROOM-PLAN-READ-002. Add real native Code entries for inventory, selected read and cache/authorization boundaries in cascade-diagram-review-code and actual route methods in cascade-war-room-http-code; update model.dsl, views.dsl and workspace.contract.json together. Use actual source paths/symbols, native declaration kinds and component ownership. Remove stale coordinator edges if responsibilities move. Preserve system/container boundaries and existing rendering bounds.

## Focused verification
Extend real-Git comparison/API tests for multi-commit history; additions/removals/empty files; exact and edited moves; duplicate objects; mode changes; spaces, tabs, newlines and Unicode; split roots and refused selections. Instrument zero inventory blob/diff reads, selected-only blob calls, process counts, bounded repetitive/large input, warm hits, mapping/authorization changes and restart reconstruction. Verify unchanged initial content/review resources. Validate C4 source contract and supported local rendering; trace normal and failure/restart paths. Record source links and actual commands/results, architectural no-change reasons and any unverified gaps. Do not claim UI acceptance.

## Skills

- skills/design/SKILL.md
