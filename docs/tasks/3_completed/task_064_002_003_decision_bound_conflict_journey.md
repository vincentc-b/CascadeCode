---
id: task_064_002_003
title: Decision-bound conflict journey
tier: task
status: completed
parent: feat_064_002
children: []
depends_on:
- task_064_002_002
owners:
- swe
skills: []
parent_rev: 9df00eee3fef23406d38df8ba88e0a8bdc5a81a1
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
# Decision-bound conflict journey

## Parent Feature

[feat_064_002](../../features/2_active/feat_064_002_preserve_and_reconcile_operator_checkout_work.md)

## Depends on

- task_064_002_002

## Acceptance criteria

- Show the owner and affected work, delivery objective, bounded safe diff, alternatives and effects, and recommendation when supported. Bind the displayed evidence and choices to the exact capture, rehearsal and checkout generation. Use the existing passive request read and authenticated answer flow. Verify stale or conflicting answers are refused and that target or working-byte drift before application requires fresh evidence and a fresh decision.
- Drive an intent conflict with real Git from normal pre-review or closeout detection through War Room read and submission, durable answer, original owner replay, fenced apply and independently verified gate. Exercise combined staged and unstaged bytes, stale and duplicate responses, restart after answer save or queue append, and upstream or local movement. Passive viewing never performs application, wakes the owner or publishes. An identical answer rejoins the original queue/event and final outcome. Show recovery locations and distinct local result, review prerequisite and Boss verification status without operator shell work.
- Own cascade/war_room/DESIGN.md and the checkout-generation handoff in Workspace's decision section. Cover cascade-war-room-http-code, cascade-dashboard-code and any new Workspace binding and verifier symbols in cascade-workspace-code. Include scoped API or browser coverage for the user journey. For delivery, update only scoped owning DESIGN.md sections and native Structurizr Code nodes for actual source declarations. Keep model, views and source contract synchronized, link pinned implementation, confirm context → container → component → Explore Code, Level up, deep-link restoration and representative pinned source. Verify stale symbol and changed owner handling, check warm navigation reuses the bounded artifact, and record timings, a normal and failure/restart trace, exact revision and limitations in the Task closeout. Keep delivery history in the work record.

- Reconcile the stale current-owner assertion in `tests/architecture/test_reconstructed_design.py` with the authorized C4 contract owner and run that inventory case with the focused source-contract checks. Preserve the fragment-owner consistency check and the pinned historical evidence.

## Files likely touched

Workspace synchronization, Boss preflight and closeout, their owning designs and native Code views, and focused real-Git tests.

## Implementation notes

Use task_064_002_002's guarded application and Boss postcheck with the accepted shared operator request and answer service. Integrate a real checkout-conflict objective into the existing User input needed and Review and respond journey. Anchor at Workspace publish_operator_request and submit_operator_answer, handle_get_operator_request and handle_post_operator_answer, and operator_request_verification in War Room.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
