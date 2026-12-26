---
id: task_066_002_002
title: Preserve Task receipts and publish reconciled Feature history
tier: task
status: completed
parent: feat_066_002
children: []
depends_on:
- task_066_002_001
owners:
- swe
skills: []
parent_rev: 4338fa9f959a71a0e71c6a314a761fa9eceaac66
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
# Preserve Task receipts and publish reconciled Feature history

## Parent Feature

[feat_066_002](../../features/2_active/feat_066_002.md)

## Depends on

- task_066_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement Feature/Task publication and Watchdog resume across the guarded stack result. Keep every declared dependency, validated Task receipt, original review identity, exact source/target pair and remote lease; interruption and restart must reuse durable evidence and publish once. Preserve approval, active writer and dependency gates. Return typed owner/head/prerequisite refusal on stale authority or changed target. Reconcile cascade/task/DESIGN.md, cascade/feature/DESIGN.md, cascade/watchdog/DESIGN.md and affected cascade/DESIGN.md interfaces; update model, workspace.contract.json and native cascade-task-code/cascade-feature-code/cascade-watchdog-code for exact implemented symbols. Validate declaration kinds, source contract, local render, navigation and normal plus interrupted flows. Focused real-Git publication/retry tests required.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
