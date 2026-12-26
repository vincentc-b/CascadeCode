---
id: task_066_003_004
title: Repair closed review reconciliation with duplicate lifecycle documents
tier: task
status: backlog
parent: feat_066_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 28ff94a7a2fe31c0411f3f17292c402612d986e8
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
# Repair closed review reconciliation with duplicate lifecycle documents

## Parent Feature

[feat_066_003](../../features/2_active/feat_066_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Restore the original PR #387 Recovery contract without weakening its required check. At source e9fb5012b, the colocated journey tests/test_late_repair_convergence.py::test_watchdog_owner_repair_delivers_and_independently_verifies_once[colocated] fails at cascade/review.py::_closed_review_has_incomplete_target: read_doc_in_worktree raises duplicate id feat_001 because the Epic worktree contains active and completed Feature paths after a prior finalization. Diagnose the prior finalization and make the smallest production correction that preserves canonical completion, exact original review identity, and idempotent replay. Do not conceal contradictory lifecycle state or relax review policy. Add focused regression evidence for the duplicate-path/restart case and rerun the failing journey and relevant review tests. Reconcile affected owning DESIGN.md, native C4 Code view and source contract if implementation entry points change; report concrete unchanged-level reasons otherwise. Preserve the original PR URL/source/target and operator edits.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
