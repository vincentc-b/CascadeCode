---
id: task_066_004_006
title: Independently verify peer War Room recovery projection
tier: task
status: completed
parent: feat_066_004
children: []
depends_on:
- task_066_004_005
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: b0529648ed8d4a1e1f3b93a74aff754c48003abb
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
# Independently verify peer War Room recovery projection

## Parent Feature

[feat_066_004](../../features/2_active/feat_066_004.md)

## Depends on

- task_066_004_005

## Acceptance criteria

- Pin Task 005's reviewed delivered SHA and independently reproduce the managed cleanly mergeable material-change case. Compare `epic_002:integration_branch_update` persisted `product_divergence`, owner action, source/target heads and next prerequisite with `GET /api/board` and the rendered epic_002 War Room row.
- Observe the peer-specific safe reason, owning Epic team and next integration prerequisite in API and rendered UI before and after refresh/restart. Verify explicit pending/unavailable evidence when publication is missing or stale, then confirm owner repair resumes once and repeated or overlapping retries do not duplicate continuation, model calls, reviews or monitored Git writes.
- Independently confirm peer and active-child heads, child draft and operator staged, unstaged and untracked bytes are preserved across the blocked and repaired path. Record measured simultaneous-retry and independent call/review/write counts on the corrected candidate.
- Apply the assigned UI adapter and record visual context, rendered active/blocked/repaired desktop and narrow viewport observations, keyboard/focus, hierarchy and readable status. Give each material finding a severity, location, impact and disposition; do not treat Task 005 self-review as independent acceptance.
- Complete interactive C4 context → container → component → Code, Explore, Level up, deep-link restoration and pinned-source opening against the corrected revision. Reconcile Workspace, Watchdog, Boss, recovery-progress, War Room and package designs/native Code links with the final diff; validate source contract and local render. For any uncompleted action, identify the exact blocker and owner and keep Feature sign-off held.

## Files likely touched

TBD.

## Implementation notes

Independently verify Task 005's reviewed corrected SHA using the managed concurrent-Epic mock fixture. Record exact candidate, commands and results. Reproduce a cleanly mergeable material product-base change with epic_002:integration_branch_update awaiting_owner_decision; compare its persisted product_divergence, owner_action, source/target heads and prerequisite with GET /api/board epic_002 and the rendered peer War Room row. Confirm the peer's specific reason, owner and next integration prerequisite survive refresh/restart, then show supported owner repair resumes once, repeat retry is a no-op, and peer/active-child heads plus operator bytes remain preserved. Check desktop and narrow viewport blocked, active and repaired states, keyboard/focus, hierarchy and readable status under skills/ui-design/SKILL.md; record visual context and actual browser evidence. Recheck any Task 004 outstanding simultaneous retry counts, independent model-call/review/write counts and interactive C4 context-to-Code, Level up, deep-link and pinned-source navigation against the corrected SHA, or state the exact blocker and owner for each uncompleted check. Compare final Workspace, Watchdog, Boss and War Room designs and native Code source links with the delivered diff; validate the C4 source contract and local render. Report material findings to the owning Feature workflow rather than editing implementation. Feature sign-off remains held until evidence is complete or explicitly dispositioned.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Record exact corrected candidate, fixture, commands and results. Run the managed concurrent-Epic material-change and simultaneous-retry cases in `tests/lifecycle/test_operator_trunk_closure_journey.py`; inspect durable receipts, counts, reflogs and preserved bytes before/after owner repair and repeat retry.
- Fetch `GET /api/board` and inspect the rendered epic_002 peer row in the scoped browser fixture before repair, after refresh/restart, and after repair. Compare reason, owner and prerequisite to persisted evidence; check desktop and narrow viewports, keyboard/focus and readable state hierarchy.
- Run the pinned C4 source-contract and local render checks, then exercise context-to-Code Explore, Level up, deep-link restoration and pinned-source opening in the browser. Inspect exact source symbols and owning designs against the delivered diff; record results and limitations.
- Report material failures to the Feature workflow for owned correction and independent recheck; record explicit blocker/owner for any check that cannot complete.

## Out of scope

TBD.
