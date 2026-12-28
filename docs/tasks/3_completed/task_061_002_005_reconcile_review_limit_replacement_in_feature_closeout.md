---
id: task_061_002_005
title: Reconcile review-limit replacement in Feature closeout
tier: task
status: cancelled
parent: feat_061_002
children: []
depends_on:
- task_061_002_003
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: e37564a2dabd3d23d9a715fdadc5e5789329045e
created: '2026-12-27'
updated: '2026-12-27'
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
cancellation_reason: 'Feature requested replacement by task_061_002_006. The eight new tests pass and git diff --check is clean, but the revised gate still blocks this exact Feature. In the Task commit checkout, the live read-only probe `refresh_merged_board(trunk); _review_limit_replacement_satisfies_closeout(task_061_002_002, feat_061_002, board, repo=trunk)` returns False. Task 4''s recorded merge b91105f9 has the expected parents, but `git merge-base --is-ancestor b91105f9 e9bd3870` returns 1: Cascade normalized the delivered Task into first-parent commit c7dec945 (`Cascade-Task: task_061_002_004`). The original merge''s first-parent patch and c7dec945''s patch have the same stable patch-id a570dbc4. Repair the proof to accept the exact retained merge OR the validated normalized publication delivery for that same replacement, tied to the review receipt and pinned Feature-owner history. Do not accept a trailer or completed card alone; reject absent, different, or reverted delivery and preserve the mixed operator-cancellation proof. Add a real-Git normalized-history regression that reflects the current Feature topology and a negative case with the normalized delivery removed while the replacement card remains completed. Rerun the live read-only proof and show it returns True for task_061_002_002 on feat_061_002 before Task 5 itself is merged; `_all_child_tasks_completed` will still be False until Task 5 completes. Update Boss/design and Code evidence to match the final proof.'
cancelled_at: '2026-12-27T14:44:22.898648+00:00'
cancellation_request_id: task-review:task_061_002_006
cancellation_step: complete
---
# Reconcile review-limit replacement in Feature closeout

## Parent Feature

[feat_061_002](../../features/2_active/feat_061_002.md)

## Depends on

- task_061_002_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Repair the Feature completion gate for an automatically cancelled Task replaced after its review limit. In the current Feature, task_061_002_002 is cancelled with cancellation_request_id task-review:task_061_002_004, and task_061_002_004 is completed, but cascade.boss.rollup._all_child_tasks_completed returns false because cascade.cancellation_feedback.cancellation_satisfies_closeout requires operator supersession feedback absent from this review-limit replacement. Implement a narrow, durable proof for this automated replacement route without weakening operator cancellation or accepting an arbitrary cancelled child. Use the canonical replacement identity and completed delivery evidence; preserve the cancelled card and review history. Add a real-Git regression that proves this exact Feature-shaped case reaches review eligibility and rejects a cancelled child with missing, mismatched, incomplete, or forged replacement evidence. Reconcile cascade/boss/DESIGN.md, affected parent design and native cascade-boss-code node/source contract only where the implemented behavior changes; verify normal completion and failure/restart. Run focused completion/review tests and git diff --check. Do not publish a review from this Task.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
