---
id: task_064_001_002
title: Durable operator request and owner replay
tier: task
status: completed
parent: feat_064_001
children: []
depends_on:
- task_064_001_001
owners:
- swe
skills: []
parent_rev: 05aae6dd2b3caa904a3823c5d8f33af28d5ef4f3
created: '2026-12-12'
updated: '2026-12-12'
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
# Durable operator request and owner replay

## Parent Feature

[feat_064_001](../../features/2_active/feat_064_001_resume_stalled_planning_and_collect_operator_decisions.md)

## Depends on

- task_064_001_001

## Acceptance criteria

a request survives an inactive owner, refresh and restart. A duplicate matching request or answer rejoins its original row, and an answer repeated after lost acknowledgement returns the saved result. Concurrent/conflicting answers cannot replace it. A changed generation preserves history and requires a fresh request. A stop between answer persistence and queue append and a stop after append reconcile the same queue identity, without duplicate provider launch or a fresh budget. Wrong owners, stale generations and unauthorized writes cannot resume a team; a durable answer and queue receipt cannot establish restoration. Demonstrate these with the existing durable queue and action store, using deterministic faults.

Own cascade/workspace/DESIGN.md and cascade/task/DESIGN.md and cascade-workspace-code / cascade-task-code. Anchor at kickoff_graph_queue_event, resume_inflight_graphs, record_owner_decision and record_owner_resolution. Document actual request, submission and queue replay entry points and reconcile Workspace/Task component links where needed. Land the bounded interface consumed by War Room. Reconcile the assigned owning DESIGN.md, native C4 nodes, and source contract against real implemented declarations. Use exact source paths/symbols, declaration kinds and component ownership. Record a normal and a failure or restart trace. Validate source contract and supported local render. Exercise context → container → component → Code, Level up, deep-link restoration and pinned source; cover stale/renamed symbols and ownership, and record bounded warm-navigation measurements and cache reuse. Keep accepted snapshots untouched. Record exact revision, checks, and any unresolved gaps in Task closeout.

## Files likely touched

`cascade/workspace/` and `cascade/task/`, including their owning designs and native views. Update the editable architecture model, views and source contract for the assigned scope.

## Implementation notes

Deliver the shared durable portion of Epic criterion 3. Own the Workspace-to-Task-ledger contract. Provide a scoped owner entry point for an Epic or Feature to request a human decision on its original action. Persist a bounded immutable presentation with objective, owner, affected IDs, safe evidence/diff reference, decision, choices and consequences, and optional justified recommendation. Bind the request and submission to the exact evidence reference displayed and to the original action and material generation. Keep the allowed answer shape with the immutable request. Accept only a listed choice, or bounded text when the request permits it. Expose this same contract for the dependent operator-checkout Feature. Save one authenticated choice or bounded free-text answer and a stable dispatch identity through the existing ledger. Rejoin the registered owner through normal queue/checkpoint admission. Preserve independent work eligibility while the decision waits. Provide a bounded passive reader for War Room with saved, queued, waiting and outcome evidence. Expose typed outcomes, including stale evidence, conflicting answer and unavailable owner. Reuse existing ownership, authentication handoff, lifecycle, budget and replay boundaries.

## Skills

_(none)_

## Test plan

Exercise decision persistence, authenticated answer idempotency, conflicting/stale answers and the two queue interruption points.

## Out of scope

War Room routes and UI, checkout reconciliation and child supersession.
