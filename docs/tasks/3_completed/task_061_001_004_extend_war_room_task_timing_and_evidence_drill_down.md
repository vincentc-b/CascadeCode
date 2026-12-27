---
id: task_061_001_004
title: Extend War Room Task timing and evidence drill-down
tier: task
status: completed
parent: feat_061_001
children: []
depends_on:
- task_061_001_003
owners:
- swe
skills:
- skills/ui-design/SKILL.md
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
# Extend War Room Task timing and evidence drill-down

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

- task_061_001_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the existing Task board/cohort surface in Operate mode for an operator selecting a comparable cohort, finding a bottleneck and inspecting an attempt's reason, owner and next action. Preserve PRODUCT.md, cascade/war_room/UI-DESIGN.md, existing shared tokens, keyboard disclosure and live refresh behavior. Render measured, estimated, unknown and overlapping spans without adding them into elapsed time. Verify real UI at 390, 768 and 1440px with loading, empty, partial/historical, in-flight, retried, error and stale states, keyboard/focus order, readable labels and functional evidence drill-down. Apply skills/ui-design/SKILL.md and record actual adapter/upstream guidance, pinned-input availability, resolved visual context, rendered evidence and limitations; no new installation. Reconcile war_room design and actual new cascade-dashboard-code symbols, source contract, navigation, pinned source and warm artifacts.

## Skills

- skills/ui-design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
