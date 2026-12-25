---
id: task_062_001_001
title: Reproduce and restore normalized Epic conflict admission
tier: task
status: completed
parent: feat_062_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 2022e068e9f5a7e31dab1709ac3d4bc44a8a877d
created: '2026-12-08'
updated: '2026-12-08'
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
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
---
# Reproduce and restore normalized Epic conflict admission

## Parent Feature

[feat_062_001](../../features/2_active/feat_062_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Own the Epic-to-configured-trunk conflict path. First add a real-repository regression that feeds a normalized open Epic review with exact source/target heads and merge_conflict evidence, proving the current owner_unavailable refusal. Then make the smallest source change so a confirmed, persisted Epic conflict enters the existing resolution-action admission and routes one durable review_rebase recovery to the registered Epic team. Validate source/target route against the configured trunk, exact forge and registry heads, owner/worktree identity, clean local drift, and typed refusal on stale or unavailable evidence. Keep pending/unknown checks and passive reads free of provider work. Focused tests cover repeated polls, restart and concurrent admission, and ensure one action/generation and no duplicate provider launch. Do not alter Feature repair ownership. Report source symbols, focused test command/results, and design impact for the dependent task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
