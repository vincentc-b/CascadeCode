---
id: task_069_002_003
title: Independently verify lazy Design review and pinned architecture navigation
tier: task
status: completed
parent: feat_069_002
children: []
depends_on:
- task_069_002_004
- task_069_002_005
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: e73cc9a2579bda7aa85dbb6375384566b72b7979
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
# Independently verify lazy Design review and pinned architecture navigation

## Parent Feature

[feat_069_002](../../features/2_active/feat_069_002.md)

## Depends on

- task_069_002_004
- task_069_002_005

## Objective
Independently verify the integrated backend and browser candidate for feat_069_002 after both implementation tasks deliver. Read their complete records and the Feature acceptance/diagram inventory. Record exact candidate revision. This task owns verification and evidence, not implementation repairs; route material findings to their owning tasks through Feature review.

## Evidence required
Use real Git histories and production-path API/browser fixtures to verify zero design blob reads and line diffs in initial content and inventory, selected-only reads, cache identity/bounds and authorization-before-hit. Cover multi-commit base comparison, unchanged paths, adds/removes, empty files, exact/edited/ambiguous moves, type/mode transitions, safe legal Git paths, split mappings and unauthorized selections. Exercise oversized/repetitive selected input and cache reconstruction after restart; unavailable pins must request explicit refresh rather than use HEAD.

In real Chromium, verify Design selection and highlighting/source lines, both sides and proposed-only mode, retry, preserved focus, rapid selection, newer-revision notice and refresh. Hold old responses through selection/revision changes and release them last; stale successes and failures cannot replace current state. Delay/fail C4 independently, verify plan/comment anchor and Design remain usable, and verify comparison data cannot enable approval while readiness is unknown/stale. Record cold/warm inventory/selected latency, response bytes, blob/diff/Git counts and renderer calls, with fixture/load and measurement limitations. Do not duplicate the sibling's broad forwarded-access benchmark.

## Concrete regression scenarios

Use a real multi-commit registered pair containing an empty DESIGN.md addition, an exact move and a regular DESIGN.md replaced by a symlink. Assert side-specific presence, paths and modes even where text or object IDs match. Prove inventory rename classification opens no blobs, including Git subprocess work; inexact moves remain explicit old/new entries. Run the ordinary colocated route and a configured split documentation destination. Retain reusable fixture and counter references for feat_069_004.

Hold selected-file request A, select B, advance the proposal, and release A last. B’s displayed lines and comment anchors must remain bound to the displayed comparison pair until explicit refresh. Repeat with A failure and retry; B, the tree, Work and comments remain usable. Verify actual Diagram comparison Code source anchors for comparison_context, plan_comparison and compare_document and their delivered successors, including pinned source, Level up and deep-link reload.

## UI review
Apply assigned skills/ui-design/SKILL.md to the actual delivered surface, explicit PRODUCT.md and cascade/war_room/UI-DESIGN.md. Inspect representative loading, empty, ready, local-error/retry, unsupported/oversized and newer-revision states at 1440x900 and 390x844 in light/dark themes. Verify keyboard navigation, focus, accessible status, readable long paths and responsive stacking. Retain rendered evidence and findings with severity, impact, location and owner disposition. The pinned archive/native engine are not available in this Epic's declared inputs: use documented fallback; record native context/upstream-reference limitations and do not acquire dependencies.

## Architecture verification
Review final scoped diff against War Room/root/Workspace designs and the Feature diagram inventory. Validate source contract and supported pinned local render. Follow actual UI context → container → War Room component → native Diagram comparison/HTTP/Dashboard Code, Level up, deep-link restoration and representative pinned implementation source links. Verify newly introduced/renamed/deleted symbols and component parents; confirm model/source contract agreement and real native declaration kinds. Trace normal selected read plus failure/restart against source. Warm navigation must reuse artifacts with no new per-view renderer startup or changed bounds. A render alone is insufficient.

## Closeout
Publish an inspectable evidence artifact and task record with revision, commands/results, measured values, reviewed designs/views, UI guidance identities, evidence limitations and material finding dispositions. Distinguish completed checks from gaps. Do not declare Feature complete with unresolved material findings; hand them to the Feature Lead for owner repair/reverification.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
