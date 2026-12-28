---
id: task_061_004_001
title: Persist criterion-bound Task proof and gate canonical integration
tier: task
status: cancelled
parent: feat_061_004
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 61ed44f90af41c8fef30c0b7530159ddfbbcc17d
created: '2026-12-28'
updated: '2026-12-28'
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
cancellation_reason: 'Feature requested replacement by task_061_004_004. Revision 9e84fbc3 fixes the committed criterion inventory and missing-proof wait, but criterion evidence is still not criterion-specific. In cascade/task/criterion_proof.py, build_criterion_proof assigns the single pytest process returncode to every selected criterion. The durable receipt stores only selector strings and an output digest; criterion_proof_refusal confirms a selector was listed in argv, not that its test ran and passed. A green run with one passing test and one skipped (or a green unrelated executed selector) can therefore mark both criteria pass and enter queued merge. Persist a bounded inspectable per-selector execution/result artifact or equivalent verifiable reference, require each claimed selector to have actually run and passed, and add a real-Git supervised-validation-to-integration regression showing a selected skipped/unproved criterion blocks publication while the valid criterion remains inspectable. Also reconcile AC-PROOF-004/005: this diff contains no enforcement or focused test for conditional risk/explicit Task review or the explicit independent-verifier obligation; either demonstrate the existing production gate with test evidence or implement the scoped gate. Keep the original Task/action and existing architecture owner boundaries.'
cancelled_at: '2026-12-28T15:22:53.884248+00:00'
cancellation_request_id: task-review:task_061_004_004
cancellation_step: complete
---
# Persist criterion-bound Task proof and gate canonical integration

## Parent Feature

[feat_061_004](../../features/2_active/feat_061_004.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Deliver the Feature plan's criterion-proof and integration boundary.

### Acceptance
- Read the committed owning Task spec and enumerate stable acceptance criterion IDs. Persist one bounded result per criterion with pass/fail/unknown, an inspectable evidence reference, validated deliverable SHA, Feature base SHA, check identity, environment/policy fingerprint and accountable Task ID. Use the existing queued merge action ledger and lifecycle lock; malformed or legacy evidence is unknown. Keep secrets and full command output out of receipts.
- Extend supervised final validation so only complete passing evidence for the clean committed Task and exact current Feature base may enter queued merge. A result produced for another commit/base, interrupted or partial run, or changed policy cannot pass.
- Gate the production Task integration path (cascade/task/action_recovery.py, cascade/task_rollup.py, cascade/boss/merge.py and relevant Watchdog retry) on current receipt, direct Feature ownership, dependencies, scoped paths, clean checkouts and lifecycle/approval/architecture policy. On missing proof, persist reason, original Task owner and next action; repeat sweeps and restart must not duplicate work or reset the original attempt. Preserve local changes.
- Enforce extra Task review only when a durable risk decision or explicit Task/Feature requirement says so. Preserve mandatory independent verifier metadata and delivery, never synthesize a pass from a routine check.
- Use focused real-Git tests for passing, missing/stale/partial evidence, risk review, dirty owner, duplicate retry and restart. Trace one normal and one refusal/resume path.
- Update cascade/task/DESIGN.md and relevant Boss/shared design interfaces. Add exact real source symbols and relationships to native cascade-task-code and cascade-boss-code, matching workspace.contract.json semantic IDs, declaration kinds and source links. Validate source contract, local render, context-to-Code/Level up/deep link/pinned source for representative nodes; report measured warm navigation or a concrete limitation.

### Likely source
cascade/task/git_tools.py, cascade/task/action_recovery.py, cascade/task_rollup.py, cascade/boss/merge.py, focused tests/task and tests/boss. Coordinate exact proof schema with the subsequent Feature acceptance Task. Do not change Feature publication or the review registry.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
