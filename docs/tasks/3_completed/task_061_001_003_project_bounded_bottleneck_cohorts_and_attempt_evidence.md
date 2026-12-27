---
id: task_061_001_003
title: Project bounded bottleneck cohorts and attempt evidence
tier: task
status: completed
parent: feat_061_001
children: []
depends_on:
- task_061_001_007
owners:
- swe
skills: []
parent_rev: 61d89448ae1743085e500d9c9a015a96c92f2b59
created: '2026-12-27'
updated: '2026-12-27'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
---
# Project bounded bottleneck cohorts and attempt evidence

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

- task_061_001_007

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Extend the existing batched War Room board projection for the new attempt observations. Keep one execution ledger read for visible rows and bounded histories/payloads; no per-row work, validation or C4 render. Provide comparable cohort sample size, missing-data count, median, nearest-rank p95, variance and stage quality/overlap labels. Exclude incomplete or incomparable runs from comparative statistics but keep partial evidence inspectable. Include reason, owner and next action for selected attempts, with explicit missing, stale and error responses. Test large-board in-flight, retried, historical and sessionless Tasks, focused/full board behavior, read count, payload bound and refusal/restart projection. Reconcile cascade/war_room/DESIGN.md, cascade-dashboard-code and any changed model/source contract symbols; validate source links and context→Code navigation, Level up, deep links, pinned source and warm render reuse.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
