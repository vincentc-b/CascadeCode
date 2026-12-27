---
id: task_061_001_001
title: Pin matched delivery scenarios and capture baseline evidence
tier: task
status: cancelled
parent: feat_061_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: f3c6a1414ee9e85e0496914566f67f51ba10e255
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
cancellation_reason: 'Feature requested replacement by task_061_001_006. The revised evidence now separates fixture and delivery scopes, and the focused manifest test passes (4/4), but the refusal fixture''s recorded invocation count and reason are contradicted by the pinned baseline test. At f3c6a141:tests/watchdog/test_dispatch.py::test_ready_task_recovers_stale_architecture_and_scope_approval, there are six dispatch_task calls: two architecture_proposal_stale refusals, one feature_approval_stale refusal, one task_checkout_history_refused refusal, one successful dispatch, and one subsequent rejected dispatch. The shared evidence file and both scenario manifest entries claim fixture_operations.dispatch=4, and evidence/refusal-recovery-fixture.txt calls the checkout refusal ''checkout_failed''. Correct the raw evidence and manifest to represent the six calls and the exact asserted reason, distinguish the final rejected dispatch from the earlier refusal causes if listing outcomes, and update the focused assertions accordingly. Preserve the separate fixture/full-delivery eligibility and exact-command corrections already made. Verify against the pinned test source and rerun tests/task/test_delivery_scenario_manifest.py.'
cancelled_at: '2026-12-27T04:38:33.402609+00:00'
cancellation_request_id: task-review:task_061_001_006
cancellation_step: complete
---
# Pin matched delivery scenarios and capture baseline evidence

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Own the measurement protocol before implementation changes. Define ten matched scenario pairs: short clean, large suite, cold C4, warm C4, stale approval refusal, architecture refusal, blocked merge, review repair, queued-work restart, and concurrent contention. Pin baseline revision, provider/model, runner/environment/dependency identity, validation command/configuration, input, cache state and raw evidence references. Capture representative baseline observations and invocation counts where available; mark unknown, estimated, overlapping and absent data. Do not infer a 25% end-to-end gain or real-provider latency from the prior Git microbenchmark. Produce a reproducible scenario manifest and focused verification. Keep outputs in Task-owned work artifacts and hand off the schema to later Tasks.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
