---
id: task_061_005_004
title: Independently verify integrated recovery, performance, C4 and UI acceptance
tier: task
status: completed
parent: feat_061_005
children: []
depends_on:
- task_061_005_001
- task_061_005_002
- task_061_005_003
owners:
- swe
skills:
- skills/design/SKILL.md
- skills/ui-design/SKILL.md
parent_rev: 34974a799bc369b512c73d0651286c28f1a82fc3
created: '2026-12-28'
updated: '2026-12-28'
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 09f26c1fd096527894be05b88786750d27b1a6f3
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:e46ec081e39073befd2cd31c27ea2cba642731fdba2a62e40258252129543110
---
# Independently verify integrated recovery, performance, C4 and UI acceptance

## Parent Feature

[feat_061_005](../../features/2_active/feat_061_005.md)

## Depends on

- task_061_005_001
- task_061_005_002
- task_061_005_003

## Objective

Independently assess the exact integrated Feature candidate after Tasks 001–003 deliver. Produce the final acceptance report for the Epic comparison and recovery matrix. This Task is distinct from implementation and measurement ownership. Do not claim release acceptance from task completion or fixture evidence.

## Observable outcomes

- Pin the actual integrated source revision, each predecessor's delivered revision, exact target/review identity, available CI and publication receipts. Verify Feature 004's 12 passing acceptance scenarios, its wider 100-pass/3-baseline-failure limitation and the reported mint/boot pinned-symbol architecture gap; route material defects to the original owner with exact evidence.
- Reproduce representative clean, refusal/restart, duplicate-race and authorized continuation scenarios from the production-path matrix. Check stored reason, owner, next action, War Room state, one continuation and no premature publication. Confirm Recovery contract selection and report any CI evidence gap.
- Independently inspect raw matched baseline/candidate records and recompute eligibility, sample counts, median, nearest-rank p95, variance, >=25% improvement and <=5% short-clean overhead. At least ten matched full-delivery pairs and a supported real end-to-end run are required for a pass; microbenchmarks, one-pair samples and fixtures are ineligible. Distinguish missing authorization/access from a measured failure.
- Review DESIGN.md, cascade/DESIGN.md and affected Task/Watchdog/Feature/Workspace/War Room/Boss designs against the final diff. Verify each requirement/decision owner, local links, source contract, declaration kinds and native Code bindings. Trace one normal and one failure/restart/isolation path. Verify context → container → component → Code, Level up, deep-link restoration and opening exact pinned source. Record a concrete reason for unchanged levels.
- Independently review the existing War Room Task evidence and architecture explorer in Operate mode at 390/768/1440 px. Exercise ready, pending, stale, missing, corrupt and failed states, keyboard focus, readable reason/owner/next action, exact source navigation and warm reuse. Apply skills/ui-design/SKILL.md with PRODUCT.md and cascade/war_room/UI-DESIGN.md; distinguish source-only, browser and native Impeccable evidence and record unavailable approved inputs.

## Focused verification

Run the focused Recovery contract and architecture source-contract checks on the delivered candidate, supported local render and actual Chromium navigation where available. Record exact commands, revisions, raw evidence, findings, dispositions and gaps in an independent report. Route implementation fixes to original owners through the Feature workflow; do not silently patch their source.

## Skills

- skills/design/SKILL.md
- skills/ui-design/SKILL.md
