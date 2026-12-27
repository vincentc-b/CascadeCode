---
id: task_061_002_003
title: Prove the three-Task recovery journey and reconcile integrated architecture
tier: task
status: completed
parent: feat_061_002
children: []
depends_on:
- task_061_002_001
- task_061_002_004
owners:
- swe
skills: []
parent_rev: b843eee62574e87cd1c23797dae1ea5dd15fc893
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
---
# Prove the three-Task recovery journey and reconcile integrated architecture

## Parent Feature

[feat_061_002](../../features/2_active/feat_061_002.md)

## Depends on

- task_061_002_001
- task_061_002_004

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Add system-level regression evidence for this Feature after the admission and queued-delivery implementations land. Own the focused three-Task scenario in tests/lifecycle/test_approval_to_rollup_scenario.py or an adjacent lifecycle integration test, the relevant Recovery contract CI hook if needed, and final architecture/design reconciliation for the integrated diff. Use temporary real Git and production Watchdog dispatch, Feature recovery, Task action ledger and rollup with deterministic providers and forge responses. Sequence Task 1 delivery, Task 2 approved architecture change, and Task 3 ready but blocked. Assert separate owner artifact refresh, stale scope approval, delegated edits and authorized renewal; inactive/busy/dirty parent, stale generation, changed target, restart, duplicate retries and unchanged repeated sweeps. Verify identical original Task/action IDs, zero extra merge attempts/tests/agent turns on unchanged blockers, preserved HEAD/index/untracked bytes and unrelated holds/review history, then one authorized continuation on the first eligible sweep. Assert persisted reason, accountable owner, next action and War Room projection. Record avoided invocation/wall-time observations using feat_061_001's settings without changing its thresholds or Feature acceptance policy. Review final diff against cascade/watchdog/DESIGN.md, cascade/feature/DESIGN.md, cascade/task/DESIGN.md, cascade/workspace/DESIGN.md and root cross-boundary design. Check landscape/context, containers, components and native Code views; bind exact implemented symbols and declaration kinds in model/contract, verify source links, source-contract validation, supported local rendering, context-to-Code navigation, Level up, deep-link restoration and warm artifact reuse. Document any concrete gap in Task closeout.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
