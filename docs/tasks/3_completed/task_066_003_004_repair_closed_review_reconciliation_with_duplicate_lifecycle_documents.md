---
id: task_066_003_004
title: Repair closed review reconciliation with duplicate lifecycle documents
tier: task
status: completed
parent: feat_066_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 0887bccabb7aa291cbd4c4d9942547243e6889f1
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

None. This repair addresses the failed mandatory check on the delivered Feature candidate.

## Acceptance criteria

- Diagnose why the Epic checkout contains both active and completed documents for the same Feature after finalization. Distinguish a legitimate stale path from contradictory lifecycle state using the canonical document and lifecycle evidence.
- The production closed-review reconciliation handles the legitimate duplicate-path/restart state without raising `duplicate id`, losing original PR #387 identity, or treating a contradictory pair as complete. A genuinely ambiguous pair remains blocked with an inspectable reason and next prerequisite.
- Preserve the original review URL, exact source and merge evidence, target, required Recovery contract policy, and idempotent replay. No replacement PR, branch recreation, or duplicate publication.
- Add focused regression evidence for the duplicate-path case and restart/replay, including the contradictory case. Re-run the colocated failing journey and relevant review tests at the resulting revision.
- Reconcile changed implementation entry points with the owning DESIGN.md, native Code view, and source contract; record concrete unchanged-level reasons if no architecture node changes. Verify source links and normal/failure navigation.

## Files likely touched

`cascade/review.py`; `tests/test_late_repair_convergence.py`; focused review tests as needed. If ownership or entry points change: `cascade/DESIGN.md`, `cascade/boss/DESIGN.md`, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`, and `workspace.contract.json` in that architecture directory.

## Implementation notes

Restore the original PR #387 Recovery contract without weakening its required check. At source e9fb5012b, the colocated journey tests/test_late_repair_convergence.py::test_watchdog_owner_repair_delivers_and_independently_verifies_once[colocated] fails at cascade/review.py::_closed_review_has_incomplete_target: read_doc_in_worktree raises duplicate id feat_001 because the Epic worktree contains active and completed Feature paths after a prior finalization. Diagnose the prior finalization and make the smallest production correction that preserves canonical completion, exact original review identity, and idempotent replay. Do not conceal contradictory lifecycle state or relax review policy. Add focused regression evidence for the duplicate-path/restart case and rerun the failing journey and relevant review tests. Reconcile affected owning DESIGN.md, native C4 Code view and source contract if implementation entry points change; report concrete unchanged-level reasons otherwise. Preserve the original PR URL/source/target and operator edits.

## Skills

- skills/design/SKILL.md

## Test plan

- Reproduce `test_watchdog_owner_repair_delivers_and_independently_verifies_once[colocated]` before the change and run both parametrized modes after it.
- Run focused review completion and lifecycle tests covering canonical completion, duplicate paths, contradictory metadata, and restart replay.
- Validate the source contract and bounded C4 render if architecture files change; inspect native Code navigation and source opening for changed nodes.

## Out of scope

Changing required check policy, replacing PR #387, recreating deleted refs, mutating operator edits, or expanding the Feature scope beyond this review reconciliation repair.
