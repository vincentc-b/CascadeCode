---
id: task_066_001_003
title: Independently prove lifecycle equivalence in a real Git journey
tier: task
status: completed
parent: feat_066_001
children: []
depends_on:
- task_066_001_002
owners:
- swe
skills: []
parent_rev: 4fadec92155dab83152bfc70bd7621fd59dd3090
created: '2026-12-25'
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
# Independently prove lifecycle equivalence in a real Git journey

## Parent Feature

[feat_066_001](../../features/2_active/feat_066_001.md)

## Depends on

- task_066_001_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Independently verify the delivered candidate revision after both implementation Tasks merge. In disposable real-Git repositories/worktrees, run the production dispatch, review and closeout path with deterministic mock agent and forge responses. Exercise equivalent pull, merge, rebase and cherry-pick histories, restart from a persisted action, and changed scope, acceptance, checks, source, architecture and ownership controls. Assert one continuation and zero duplicate provider calls, reservations, reviews or writes; assert original receipt/review provenance survives equivalent history and changed/unknown cases persist a typed owner, affected revision and prerequisite. Check terminal board and physical Git state. Inspect final Epic, Feature, Watchdog and Workspace DESIGN.md against the implementation and verify the full C4 stack, source contract, supported local render, context → container → component → Code navigation, Level up, deep-link restoration and pinned source opening for representative nodes. Record candidate revision, commands, evidence, actual checks, limitations and material findings; route fixes to the owning implementation Task and rerun against the delivered fix. This Task owns independent acceptance evidence and may add high-signal end-to-end test fixtures, but does not implement product gate logic.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
