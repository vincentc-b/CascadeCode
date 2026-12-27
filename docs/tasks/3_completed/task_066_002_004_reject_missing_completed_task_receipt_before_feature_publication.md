---
id: task_066_002_004
title: Reject missing completed Task receipt before Feature publication
tier: task
status: completed
parent: feat_066_002
children: []
depends_on:
- task_066_002_002
owners:
- swe
skills: []
parent_rev: 1d58eb5b9d543642c197bb9e991fa85be2439ef4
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
# Reject missing completed Task receipt before Feature publication

## Parent Feature

[feat_066_002](../../features/2_active/feat_066_002.md)

## Depends on

- task_066_002_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Repair the material Task 3 finding. In a real Git worktree, removal or corruption of a completed Task queued_merge metadata.final_validation currently yields a null publication_task_receipts entry while prepare_feature_publication succeeds. Require exact validated receipt authority for every completed Task before first publication and on every post-review preparation, validation, checkpoint and normalization recovery path. The verifier also removed final_validation after ensure_feature_review registered the original review: prepare_feature_publication then succeeded. Refuse missing or changed receipts with typed owner/head/prerequisite evidence before any further ref/review write; preserve the original review identity, target, canonical Task documents and retry semantics. Restoring the authoritative receipt must allow one continuation on that original target. Add a focused real-Git regression for missing/invalid receipt and authorized restart; reconcile cascade/task/DESIGN.md, cascade/feature/DESIGN.md, C4 source contract and native Code views for changed symbols. Coordinate with the Task 3 finding report; do not rearm delivered Tasks.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
