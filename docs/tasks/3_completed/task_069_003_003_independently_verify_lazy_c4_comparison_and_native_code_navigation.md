---
id: task_069_003_003
title: Independently verify lazy C4 comparison and native Code navigation
tier: task
status: completed
parent: feat_069_003
children: []
depends_on:
- task_069_003_001
- task_069_003_002
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: 806316bceb6dbf68fff6b9a5a6c881ff0b311217
created: '2026-12-30'
updated: '2026-12-31'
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
# Independently verify lazy C4 comparison and native Code navigation

## Parent Feature

[feat_069_003](../../features/2_active/feat_069_003.md)

## Depends on

- task_069_003_001
- task_069_003_002

## Objective

Independently verify the delivered feat_069_003 candidate after backend and UI Tasks integrate. Check the Feature's observable contract with real pinned source and rendered browser evidence. Record findings and route material product fixes to their owning implementation Task; do not patch delegated implementation in this verification Task.

## Owned work

Own focused verification evidence under docs/task_artifacts and proportionate reusable verification fixtures/tests where needed. Read both implementation Tasks and their commits, the full Feature plan, current source and affected designs. Record the exact integrated candidate SHA and individual delivered SHAs before running. A changed candidate requires rechecking affected evidence.

Apply skills/ui-design/SKILL.md with PRODUCT.md, cascade/war_room/UI-DESIGN.md, plan_viewer.js and plan_viewer.css. Use the adapter's approved local tool identity checks and explicit context route when available. If native inputs remain unavailable, document attempted lookup/refusal, apply the permitted direct-source/rendered fallback and state the limitation. Do not acquire software or claim native context/shape/audit execution without it. Keep qualitative critique distinct from mechanical detector evidence.

## Required verification

1. Real pinned unchanged architecture across code revisions, changed shared element and relationship, added/removed views, native Code, integration conflict, missing/invalid/stale/interrupted snapshots and supported split published comparison. Check semantic classifications independently against source, not merely implementation outputs.
2. Initial plan: zero C4 inventory/target/SVG work and usable Work/comment anchor. Open C4: bounded metadata only, no target arrays or SVG. Select one view: only that view's target/detail and one combined overlay delivered, no unselected browser SVG work. Warm navigation reuses artifact/operation rather than per-view process startup.
3. Measure cold/warm plan/comment visibility, inventory and selected-view latency, response bytes, semantic work, render admission and process counts with fixture size and environment stated. Separate cold batch rendering from transport costs. Compare equivalent pinned fixtures where feasible; broader concurrent cross-feature benchmark belongs to feat_069_004.
4. Real browser: context → containers → components → Code; Level up; destination chooser; deep-link reload; pinned source opening for representative Code nodes; removed-side source, deleted/renamed symbol and changed component ownership stale-link checks. Exercise semantic inspection, overlay colors/rewired edges, zoom/pan preserved on same identity and Fit reset.
5. Hold selected C4 replies while the plan revision or view changes, release old replies last, fail inventory and selected resources separately and retry. Prove old responses do not replace current identity, Work/comments remain usable, approval remains disabled until current readiness, and retries duplicate neither comments nor review controls. Use production UI and scripted delivery fixture where applicable; do not substitute only source-level assertions.
6. Restart/retry the same authorized pair and operation, invalidate an artifact and verify explicit refusal/recovery without partial ready overlay. No snapshot/publication/approval mutation occurs from preview reads.

## UI coverage

Operate surface for engineering reviewers. Render loading inventory, selected pending, ready changed/unchanged, empty, failed/retry, stale, conflict and removed view at 1440×900 and 390×844 in light/dark. Check keyboard-only view selection, target inspection, retry and visible focus; long view names, readable text state independent of color and comment anchor reachability. Capture actual screenshots and interaction evidence with fixture and revision identity.

## Architecture acceptance and closeout

Inspect final diff against War Room/Workspace DESIGN.md and model.dsl, views.dsl, workspace.contract.json. Verify one owner per requirement/decision, real source anchors and declaration kinds, integrated Code view association, no stale symbols or delivery-history prose. Traverse actual context/container/component/Code navigation and source links; successful render alone is insufficient. Check fingerprint/index/selection/ledger ownership and both normal and failure/restart flows.

Run focused source-contract, semantic/comparison/scheduler and browser regression checks appropriate to final diff; avoid an unbounded full suite. Report commands, measured results, artifacts, limitations and material findings with severity, impact, location and disposition. Escalate unresolved product or architecture defects to the Feature owner for the implementing Task; do not declare completion from SWE self-review or stale screenshots. Explicitly report any native advisory context evidence gap separately from browser/source verification.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
