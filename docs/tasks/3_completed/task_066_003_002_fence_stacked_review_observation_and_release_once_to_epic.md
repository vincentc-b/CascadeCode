---
id: task_066_003_002
title: Fence stacked review observation and release once to Epic
tier: task
status: completed
parent: feat_066_003
children: []
depends_on:
- task_066_003_001
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: bf47c266a8a3429823090ebff8a5f03f705d5cce
created: '2026-12-26'
updated: '2026-12-26'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
---
# Fence stacked review observation and release once to Epic

## Parent Feature

[feat_066_003](../../features/2_active/feat_066_003.md)

## Depends on

- task_066_003_001

## Acceptance criteria

- Boss and Watchdog consume the same proven original review generation, source/merge pins and intended Epic route; current forge target, pair and exact post-merge CI, local/remote ancestry, and canonical completion are rechecked under lifecycle/registry fences before release.
- Changed heads, target, generation, incomplete canonical closure, stale-green or unavailable evidence persist an inspectable prerequisite. Concurrent sweeps and restart produce at most one completion event for the intended Epic.
- Boss and Watchdog DESIGN.md, native Code views and source contract describe the delivered symbols, their declaration kinds, source links and normal/failure/resume flow.

## Files likely touched

- cascade/boss/rollup.py; cascade/boss/epic_complete.py; cascade/review_health.py; cascade/review.py; cascade/boss/DESIGN.md; cascade/watchdog/DESIGN.md; architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl and workspace.contract.json; focused tests.

## Implementation notes

Consume Task 001's proven original review receipt in Boss and Watchdog. Refresh forge target and exact source/merge identity, require current pair and post-merge CI, local/remote ancestry and canonical completion under existing lifecycle fences before a single intended-Epic release. Concurrent sweeps, restart and changed target remain safe and idempotent; no predecessor ref recreation or fabricated closure. Reconcile cascade-boss-code and cascade-watchdog-code, workspace.contract.json, cascade/boss/DESIGN.md and cascade/watchdog/DESIGN.md with real source symbols and source-linked normal/failure/resume flows; focused Boss and Watchdog tests.

## Skills

- skills/design/SKILL.md

## Test plan

- Run focused Boss/Watchdog tests for fresh observation, changed generation/head, incomplete closure, concurrent sweep and restart.
- Validate source contract and supported local render; inspect source links and context-to-Code navigation for changed Boss/Watchdog nodes.

## Out of scope

- Recreating predecessor refs, fabricating canonical closure or replacing the original PR.
