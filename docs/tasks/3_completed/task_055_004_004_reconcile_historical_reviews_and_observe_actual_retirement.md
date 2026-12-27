---
id: task_055_004_004
title: Reconcile historical reviews and observe actual retirement
tier: task
status: completed
parent: feat_055_004
children: []
depends_on:
- task_055_004_003
owners:
- swe
skills: []
parent_rev: 81c72376d7fd6a9b1606a12137b197c4f7df98e8
created: '2026-11-29'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Reconcile historical reviews and observe actual retirement

## Parent Feature

[feat_055_004](../../features/2_active/feat_055_004.md)

## Depends on

- task_055_004_003

## Acceptance criteria

- After independent review and guarded integration of corrective code and PR #298, and authorized runtime ownership, supported APIs reconcile each original review with fresh full source/merge/first-parent/tree, reachability, exact merge CI, preserved original dispatch receipt, separate explicit operator approval of the exact delivered revision at that merge, and accepted architecture evidence. Required forge review and outstanding changes requests still gate acceptance.
- Features 1/2 require no repair action. Feature 3 retains its original review generation and proves its generation-1 repair request unexecuted before optional superseded_unexecuted disposition.
- Independent closeout/postcheck replay proves accepted delivery. For all three historical Features, verify the already absent checkouts, Git worktree registrations and `worktrees.json` entries, retained branches and surviving descendant/document/transcript routing without recreating a checkout or repeating retirement. Observe actual safe retirement only if a registered eligible checkout remains, with correct surviving owner and retained descendants.
- Every missing or failed gate remains a typed prerequisite with original evidence preserved and an accountable owner handoff; canonical closeout records per-review results and remaining gaps.

## Files likely touched

Canonical lifecycle, review and closeout records through supported APIs only; any design/C4 change must follow the observed source impact.

## Implementation notes

# Scope
After corrective code and independent PR #298 have accepted reviews, guarded integration and authorized runtime ownership, use supported lifecycle/repair/review APIs to reconcile the three original external merges #289, #290 and #291. Preserve original generations, pins, historical observations, accepted-work attribution and approval provenance. Do not edit board markdown, registry JSON or action ledgers directly.

# Acceptance per original review
Record fresh forge URL/route, actual merged source SHA, merge SHA, first-parent SHA, tree SHA, target reachability, current policy and exact merge-SHA CI, the original human dispatch receipt, separate explicit operator confirmation bound to that exact delivered revision and merge, and the accepted architecture tuple. Read current forge review policy and feedback; a required review or outstanding changes request remains a refusal. Features 1/2 reconcile without a repair action. For Feature 3, independently verify generation-1 request had no admitted authority or execution, persist only the optional superseded_unexecuted disposition, and keep review generation 0 as original provenance. Then independently replay accepted delivery, architecture promotion, postcheck and Boss closeout. Read back the prior absence of all three original checkouts and registrations against canonical ownership and surviving descendant/transcript routing; retain their branches. Observe actual safe removal only for any still-registered eligible checkout, and retain descendants.

# Refusal and handoff
Missing/red exact historical CI, unknown or unmet forge review policy, outstanding changes request, missing or stale dispatch or exact-delivery approval, unpromoted architecture, unavailable runtime capability or unsafe checkout returns a typed prerequisite and leaves original records intact. Consume PR #298's guarded approval result without duplicating its implementation. Do not treat PR #292 future triggers as historical CI or package demonstration #293 as verified. If supported authority is unavailable, hand off exact blocker and required operator evidence to the owning Epic Manager/authorized lifecycle owner. No installation or credential creation is authorized by this task.

# Evidence
Record exact revisions, commands/API calls, readbacks, per-review gate results, prior retirement readback for all three historical Features, any new retirement observation and remaining prerequisites in the canonical work record. The operator-approved source-pinned tuples c1d935eef97fbb81ca9dd88747b1b626f94c5d2d76e07fcb50c1, 6ec965f4d826893f3ee43d06b02a8d38c15b80089568f5d070485631df6cfa4f and 74b3d749b5481c14861cfdc59915ea947f6ab383f3de35520a424ff7a476637a currently have null accepted/promotion and reconciliation_receipt_missing; treat each as a separate gate. The independent verifier rechecks each closeout and retirement result; implementation tests alone do not close this task. Apply the design closeout review to any operationally affected DESIGN/C4 statements and record concrete no-change reasons.

## Skills

_(none)_

## Test plan

Read back each supported API result and exact revision, inspect independent CI/approval/architecture/postcheck gates, and verify actual checkout/registration removal plus surviving ownership. Record commands, results and refusals in the canonical work record.

## Out of scope

Direct edits to board markdown, registry JSON or action ledgers; future CI triggers in PR #292; package-success demonstration #293; installation or credential creation.


## Operator execution evidence

- feat_055_001: https://github.com/vincentc-b/CascadeCode/pull/289, accepted merge `513403b2571a3509f900aba5123e7ba42ef5ff09`, closed on original generation 0, checkout and registration absent. Exact-merge CI run 46319729031.
- feat_055_002: https://github.com/vincentc-b/CascadeCode/pull/290, accepted merge `cf270e4804f20e14e0a9129971dc941cf3fd51bd`, closed on original generation 0, checkout and registration absent. Exact-merge CI run 46319735282.
- feat_055_003: https://github.com/vincentc-b/CascadeCode/pull/291, accepted merge `ce11e7c514bce8de318dd1c44d3a8ee28e85d26e`, closed on original generation 0, checkout and registration absent. Exact-merge CI run 46319740902.

Independent integration PR #298 landed on main. The operator used approve_delivered_feature_revision, approved and accepted each rendered model, and ran record_feature_review_evidence, the merged-review finalizer and reconcile_open_review_repair. A second post-retirement read returned verified=true and accepted_original_review_proven for all three. Feature 3 generation 1 is superseded_unexecuted. Retained branches preserve source and history. Team verification should read the existing receipts and surviving transcripts. No new retirement, CI backfill or implementation of those operations is needed. The installed-distribution demonstration remains assigned to #293.
