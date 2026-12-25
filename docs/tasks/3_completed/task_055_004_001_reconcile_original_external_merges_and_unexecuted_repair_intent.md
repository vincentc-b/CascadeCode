---
id: task_055_004_001
title: Reconcile original external merges and unexecuted repair intent
tier: task
status: completed
parent: feat_055_004
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 8b79c562b711f440c92f5243bc27d252f3c3d940
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Reconcile original external merges and unexecuted repair intent

## Parent Feature

[feat_055_004](../../features/2_active/feat_055_004.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

# Scope
Implement the common external-merge reconciliation for the original Feature reviews #289, #290 and #291. Reuse cascade/review.py record_feature_review_evidence, the review registry, exact-SHA CI reader and existing lifecycle locks. Features 1 and 2 must reconcile without a repair action. For Feature 3, add the optional parent/human-authorized unexecuted disposition in cascade/feature/repair.py and its cascade/team_supervision.py adapter; do not emit repair execution authority.

# Data and interface contract
Keep the original review generation, source/target pins, approval and observation immutable. Add an append-only, generation-bound external-source observation with review URL/forge/route, original and observed source SHAs, actual merge SHA, actual first-parent SHA, tree SHA, target reachability, evidence digest and observed time. Use full 40-hex Git identities; validate all fields and a normalized <=32 KiB observation with <=20 check rows as in the existing review reader. Disposition belongs to the original action ID and generation, records terminal superseded_unexecuted plus bounded evidence references/digest, and leaves admitted/executed/verified false. Specify exact schema and bounds in the owning design before implementation if the existing storage contract requires a different shape.

# Acceptance
Capture forge evidence outside locks, then recheck canonical product/tracking owner, original review identity, action/request digest, generation, immutable pins, actual source lineage, merge/first-parent/tree and target reachability under the lifecycle fence. For disposition, prove absent authority event, introduction commit/blob, reserved repair child, claim, budget, lease, queued authority and execution result; unknown or present evidence refuses without mutation. Idempotent duplicate calls preserve prior records; newer generation, foreign review, moved owner/pins or changed content refuse. Reuse existing approval and architecture provenance; this task does not mark accepted delivery from disposition.

# Design and checks
Update cascade/feature/DESIGN.md and affected cascade/epic/DESIGN.md, cascade/DESIGN.md and root DESIGN.md only as required by the final diff. Reconcile cascade-feature-code and cascade-epic-code native C4 nodes, source contract and component relationships for changed entry points, with correct sourcePath/sourceSymbol/declaration kinds. Document normal flow, persisted state, replay and refusals. Focused tests in tests/feature/test_repair.py and tests/feature/test_review_generations.py must cover no-action external merges, immutable historical evidence, optional disposition, duplicate/concurrent replay and refusal preservation. Validate model/contract and representative Context -> Container -> Component -> Code navigation, Level up, deep link and pinned source.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
