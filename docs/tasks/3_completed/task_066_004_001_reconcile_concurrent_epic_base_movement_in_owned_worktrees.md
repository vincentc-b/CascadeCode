---
id: task_066_004_001
title: Reconcile concurrent Epic base movement in owned worktrees
tier: task
status: completed
parent: feat_066_004
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: a054e93399136d42d55bb379d76bb8507011e20f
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
# Reconcile concurrent Epic base movement in owned worktrees

## Parent Feature

[feat_066_004](../../features/2_active/feat_066_004.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the smallest Workspace and existing team-retry changes needed for the approved feature scope. Exercise real registered Git worktrees with two live Epics, one accepted on trunk while the other has active descendant work. Prove harmless lifecycle/pointer advance and later trunk movement; distinguish material product/interface change and genuine conflict. Fence active writers, missing authority, and staged, unstaged and untracked dirty bytes before mutation. Refusal must retain exact affected refs/heads, conflict paths where known, owner and next prerequisite. Owner repair retries the original action once; preserve accepted child history and review identity. Reconcile cascade/workspace/DESIGN.md, native cascade-workspace-code, model source contract and exact new source symbols. Trace normal and conflict/restart flows; validate source contract, local render and Code navigation. Use focused real-Git tests; do not alter the independent verification task's evidence.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
