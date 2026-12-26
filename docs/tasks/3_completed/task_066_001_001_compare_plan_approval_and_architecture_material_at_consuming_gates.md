---
id: task_066_001_001
title: Compare plan, approval and architecture material at consuming gates
tier: task
status: completed
parent: feat_066_001
children: []
depends_on: []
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
# Compare plan, approval and architecture material at consuming gates

## Parent Feature

[feat_066_001](../../features/2_active/feat_066_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement gate-local cross-lineage equivalence for Epic plan sign-offs, Feature approval and architecture review. Compare canonical plan/scope/acceptance, role and owner, dependency snapshot, accepted selection, and reviewed design/model/source-contract material; preserve original receipt IDs and approval timestamps for provably equivalent pulls, merges, rebases and cherry-picks. Changed material renews only the affected sign-off, approval or architecture review; unavailable provenance returns a typed refusal with owner, affected revision and prerequisite. Reuse existing stores and lifecycle authority; no new persistence service. Entry points: cascade/epic/planning_signoffs.py canonical_plan_revision/current_valid_sign_offs, cascade/epic/plan_readiness.py compute_epic_plan_readiness, cascade/feature/readiness_evidence.py _revision/approval_evidence/write_approval_evidence, cascade/workspace/architecture_review.py require_planning_architecture, cascade/workspace/c4_source.py validate_c4_workspace. Reconcile cascade/epic/DESIGN.md, cascade/feature/DESIGN.md and cascade/workspace/DESIGN.md, native cascade-epic-code, cascade-feature-code and cascade-workspace-code, model.dsl and workspace.contract.json with exact implemented source symbols and declaration kinds. Trace normal, changed and unavailable evidence through restart; validate source contract, local render where supported, context → container → component → Code, Level up, deep link and pinned source. Use focused real-Git tests for equivalent and changed material. Planning proposal: docs/features/2_active/_planning/feat_066_001_architecture_proposal.md.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
