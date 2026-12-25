---
id: task_064_003_001
title: Direct-child admission and dispatch fence
tier: task
status: completed
parent: feat_064_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: f5342e6a983cdd5eb4bd5c3ff02850fb2363ef1f
created: '2026-12-13'
updated: '2026-12-13'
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
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
---
# Direct-child admission and dispatch fence

## Parent Feature

[feat_064_003](../../features/2_active/feat_064_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope

Implement Epic-to-Feature and Feature-to-Task supersession admission for Epic criterion 7. Provide scoped team tool adapters and shared Board-owned durable admission. Accept only directly owned backlog or provably unstarted children whose scope is superseded by a validated accepted decision or explicit operator instruction. Bind exact canonical parent plan revision, parent/child IDs and tiers, authority, reason and accepted delivery or replacement references. Refuse sibling, foreign, completed, stale, ambiguous or unproved owners. Active, live, or dirty work remains preserved and reports the prerequisite. Preserve existing approvals, dependency declarations, plans and lineage.

## Acceptance criteria

- Under the existing lifecycle lock, resolve exact live owners and serialize generation admission against both Watchdog Feature and Task dispatch, including entry paths that bypass candidate listing. Persist one replay-safe admission before calling the existing cancellation service. Reject conflicting replays and let a matching retry resume. Prove interruption after admission, concurrent dispatch, approved backlog Feature and unstarted Task parity using real board and Git fixtures.
- Expose typed outcome with owner, request identity, fence status and cleanup status. Delegate canonical teardown/feedback internals and operator disposition to the next Task. Expose admitted generation to its consumers. Distinguish existing approvals from admission authority.
- Own Epic, Feature and Task designs and native cascade-epic-code, cascade-feature-code and cascade-task-code. Own admission and dispatch-fence Code wiring in cascade-board-code and cascade-watchdog-code. Anchor scoped tool entries at the existing Epic and Feature registries, board admission at the cancellation boundary, and fencing at dispatch_feature/dispatch_task. Reconcile the Epic/Feature-to-Board component relations and add the dispatch relationship if needed. Deliver exact checkout-relative source symbols and native Code metadata with the implemented declaration kinds. Validate the source contract and local render. In War Room verify Context → Container → Component → Explore/Code, Level up, deep-link restoration and representative pinned source. Check renamed/deleted symbols and incorrect component ownership, and report measured warm-cache navigation and render bounds. Update owning DESIGN.md and test references for normal and failure/restart behavior and record the exact revision, checks and any gap on the Task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
