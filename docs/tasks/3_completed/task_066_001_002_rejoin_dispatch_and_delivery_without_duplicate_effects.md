---
id: task_066_001_002
title: Rejoin dispatch and delivery without duplicate effects
tier: task
status: completed
parent: feat_066_001
children: []
depends_on:
- task_066_001_001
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
# Rejoin dispatch and delivery without duplicate effects

## Parent Feature

[feat_066_001](../../features/2_active/feat_066_001.md)

## Depends on

- task_066_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement equivalent-lineage reuse at dispatch, Task delivery, review publication and Feature closeout. Under existing lifecycle locks compare current owner, approved scope, architecture, provider evidence, predecessor, exact Task source/tree proof, accepted merge and current check generation. Rejoin the original reservation/action, Task receipt and review identity when equivalent; changed source, checks, target or ownership renew only the affected gate, and ambiguous or dirty physical Git state refuses with owner and next prerequisite. Restart must reread canonical and physical evidence and continue once with zero duplicate model calls, reviews or writes. Entry points: cascade/watchdog/dispatch.py dispatch_feature/dispatch_task; cascade/feature/readiness_evidence.py record_dispatch_attempt; cascade/feature/publication.py prepare_feature_publication/validate_feature_publication; cascade/review.py record_exact_candidate_proof; relevant cascade/workspace Git proof readers. Reconcile cascade/watchdog/DESIGN.md, cascade/feature/DESIGN.md and cascade/workspace/DESIGN.md, native cascade-watchdog-code, cascade-feature-code and cascade-workspace-code, model.dsl and workspace.contract.json with exact implemented symbols/declaration kinds. Validate source contract and local render where supported; verify context → container → component → Code, Level up, deep link and pinned source. Trace normal, refusal and restart paths with focused real-Git tests. Base work on task_066_001_001 and the planning proposal in docs/features/2_active/_planning/feat_066_001_architecture_proposal.md.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
