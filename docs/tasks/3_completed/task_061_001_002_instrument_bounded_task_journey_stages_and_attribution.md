---
id: task_061_001_002
title: Instrument bounded Task journey stages and attribution
tier: task
status: cancelled
parent: feat_061_001
children: []
depends_on:
- task_061_001_006
owners:
- swe
skills: []
parent_rev: 3ca123e05cde039c2a841823d92bb0fa28ac9b24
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
cancellation_reason: 'Feature requested replacement by task_061_001_007. Focused tests pass (61), and the bounded stage anchors and C4 navigation evidence are present. Three acceptance gaps remain: (1) cascade/task/execution.py::_task_render_receipt labels updated_at-created_at as a measured render interval, but c4_scheduler.py creates the operation before queueing and updates it at finish; this includes scheduler wait. Record a true claim/start-to-finish render span and separate queue wait, or label the receipt as estimated scheduler turnaround with clear provenance. Test a queued render. (2) mark_awaiting_merge records unknown when a receipt is pending, then the existing-render guard prevents any later reconciliation. Update the attempt when that receipt completes (without duplicating observations), and test pending-to-ready plus restart. (3) short-clean-candidate.json measures only 12–17 ms ledger fixture calls, and its off path skips record_tool_observations, so it is not a matched short Task delivery overhead measurement required by the Task notes and prior review. Capture matched representative short-clean Task runs at pinned revisions/configuration with instrumentation enabled/disabled, raw wall times and invocation counts, or explicitly route a concrete measurement blocker through the Feature plan rather than presenting the fixture as satisfying short-Task evidence. Preserve the current fixture as a separately labeled microbenchmark if useful.'
cancelled_at: '2026-12-27T06:34:26.230540+00:00'
cancellation_request_id: task-review:task_061_001_007
cancellation_step: complete
---
# Instrument bounded Task journey stages and attribution

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

- task_061_001_006

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement attempt-fenced, bounded observations in the existing Task execution/recovery ledger and Agent/Watchdog paths. Correlate eligibility/refusal, queue/recovery, session and provider outside-tool time when supported, tool/command and validation setup, wrapper/persistence, Git, review, merge and render intervals without double counting. Preserve current timing and history batching, immutable attempt ownership, authorization gates and restart behavior. Use measured/estimated/unknown and overlap provenance; keep secrets and command output out of evidence. Add focused tests for normal, interrupted, retried, sessionless and late-completion paths and measure instrumentation overhead on short Tasks. Reconcile cascade/task/DESIGN.md, cascade/agent/DESIGN.md and affected Watchdog design, plus model.dsl, views.dsl, workspace.contract.json and native cascade-task-code, cascade-agent-code and cascade-watchdog-code with actual new symbols, declaration kinds and source links. Verify context→container→component→Code, Level up, deep-link restoration, pinned source opening, supported render and warm artifact reuse.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
