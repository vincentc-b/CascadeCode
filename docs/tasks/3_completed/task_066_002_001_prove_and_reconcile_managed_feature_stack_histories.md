---
id: task_066_002_001
title: Prove and reconcile managed Feature stack histories
tier: task
status: completed
parent: feat_066_002
children: []
depends_on: []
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
# Prove and reconcile managed Feature stack histories

## Parent Feature

[feat_066_002](../../features/2_active/feat_066_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the Feature plan's guarded managed-stack classification and update in Workspace and Teams. Preserve both predecessor histories, one covering base, exact tree, canonical physical board, dependencies and original review identity. Refuse product conflict, ambiguous base, missing authority, active writer, dirty work or moving heads with affected heads, owner and prerequisite; prove no mutation. Reconcile cascade/DESIGN.md and cascade/workspace/DESIGN.md plus model, workspace.contract.json and native cascade-teams-code/cascade-workspace-code for actual source symbols and relationships. Validate source contract, local render, Explore/Level up/deep link/pinned source, and normal plus failure/restart flow. Focused real-Git tests required.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
