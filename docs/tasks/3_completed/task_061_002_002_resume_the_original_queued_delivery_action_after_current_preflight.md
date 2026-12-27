---
id: task_061_002_002
title: Resume the original queued delivery action after current preflight
tier: task
status: cancelled
parent: feat_061_002
children: []
depends_on:
- task_061_002_001
owners:
- swe
skills: []
parent_rev: f38c901d5b7e0a9282fe5194a61dd82a97adb217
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
cancellation_reason: 'Feature requested replacement by task_061_002_004. The changed-head recovery has a crash/restart liveness gap in cascade/task_rollup.py::_request_delivery_revalidation. It appends TaskValidationRetryRequested, then calls mark_stall_recovery_queued. If the process stops between those durable writes, the next sweep finds the matching observed/replacement pair, returns True immediately, and retry_pending_task_merges removes the original queue entry. The execution row is still awaiting_merge (mark_awaiting_merge in cascade/task/graph.py), so no supervised revalidation turn is scheduled. Make replay of an existing exact-pair request restore/confirm the queued execution phase before removing the merge scheduling entry; preserve one event and the original action/attempt count. Add a real-Git restart regression that injects interruption after event append but before mark_stall_recovery_queued, then reruns the ordinary sweep and proves the original Task is queued for one validation turn and ultimately merges once after green replacement evidence. Focused suite: 48 passed, 2 failed; the two existing none/sibling completion failures also occurred on the Feature base. C4 source contract validates 27 views; git diff --check passes.'
cancelled_at: '2026-12-27T11:54:29.905196+00:00'
cancellation_request_id: task-review:task_061_002_004
cancellation_step: complete
---
# Resume the original queued delivery action after current preflight

## Parent Feature

[feat_061_002](../../features/2_active/feat_061_002.md)

## Depends on

- task_061_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the Feature plan's queued-delivery half. Own cascade/task_rollup.py and cascade/task/action_recovery.py with narrowly needed Feature/Workspace preflight interfaces, focused queued-delivery tests, cascade/task/DESIGN.md and affected Workspace/Feature design and native Code bindings. Preserve the existing task_id:queued_merge action ID, immutable validation receipt, attempts, finite budget, lease and review history. Before any new claim, compare material blocker generation and recheck the current owning parent status/turn, target cleanliness, source and target heads, exact validation identity, dependencies, approval and authority. Inactive, busy or dirty parent, stale delivery generation, changed target and unchanged unresolved blocker must leave the action waiting without merge attempt, test invocation, agent turn or checkout mutation; preserve unrelated holds. On the first eligible sweep after authorized resolution, claim the original action once. Race duplicate retries and restart from persisted state to prove a single continuation and changed-input revalidation. Assert stored reason, owner and next action for War Room consumption. Keep existing action/merge APIs and acceptance policy. Reconcile exact new source symbols, declaration kinds, model/contract, source-linked normal/failure/restart flow and context-to-Code navigation; validate source contract and supported local render.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
