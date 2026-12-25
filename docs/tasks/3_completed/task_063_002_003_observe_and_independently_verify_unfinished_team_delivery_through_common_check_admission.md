---
id: task_063_002_003
title: Observe and independently verify unfinished team delivery through common check admission
tier: task
status: completed
parent: feat_063_002
children: []
depends_on:
- task_063_002_002
owners:
- swe
skills: []
parent_rev: 4ecbf8a066e59cd08aaea99183af3e076fdfd893
created: '2026-12-11'
updated: '2026-12-11'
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
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
---
# Observe and independently verify unfinished team delivery through common check admission

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

- task_063_002_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Add second deterministic check adapter for active/closing Epic and Feature owners under existing automation supervisor cadence and observation bounds. Reuse CheckObservation/CheckRequest, material_generation, existing incident/action ledger, finite budgets and admission. Consult landed lifecycle-liveness authority if available, else existing queue cursor/checkpoint, live writer, board/review/architecture/acceptance receipts and branch inspection; no parallel scheduler, recovery ledger, or free-form periodic model call.
- Detect concrete unfinished delivery: dirty owned checkout vs operator work, branch/source-target drift where required, durable unconsumed completion event or incomplete handoff, unverified merged review, missing final acceptance/architecture evidence when actually due. Exact obligation, owner, head/generation, cursor/event range, bounded sanitized diagnostic/evidence ref, allowed owned repair scope and independent predicate. Distinguish legitimate live owner, approval, dependency, credential/provider, pending external checks, incomplete prerequisite and stale/unknown evidence; no provider on those or unchanged healthy/wait/active observations. Ordinary queue resume or deterministic reconciliation first if adequate; no redundant paid turn.
- Persist and dedup material failure before existing authority admits a scoped owner request, for both Epic and Feature. Revalidate freshness/generation and permissions under existing lock, preserve original ID across interrupted enqueue or restart, join live writer, bound retry/turn/operation cost and escalation. Do not route operator-only/mixed drift as team mutation; expose the Task B prerequisite. The agent cannot mark evidence verified merely by finishing. Independently re-read exact original owed obligation including consumption AND actual acceptance/handoff proof where applicable; persist verified or still pending, never grant review/merge/terminal closure.
- Test normal action and interrupted/restart/admission-race path, unchanged failure across polls, pending/live/passive waits, owner generation changes, failed repair and exhaustion, both owner types; count actual calls at provider boundary. Verify reuse of existing check/dispatch machinery and early sync receipt.
- Design: Watchdog, Epic, Feature, Workspace, Package and Task owning designs for handoff/cursor/restart and budget as changed. Update actual source-linked cascade-watchdog-code, cascade-epic-code, cascade-feature-code, cascade-teams-code, cascade-task-code, cascade-workspace-code and component relationships if required; matching DSL/contract. Link REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001, one owner per new requirement. Trace normal/failure and restart, record justified unchanged views.

## Files likely touched
cascade/automation.py, periodic_checks.py, watchdog/{queue_cursor.py,incident_postcheck.py,incidents.py,health.py}, workspace/{kickoff.py,queue_observability.py}, team_supervision.py, task/{action_recovery.py,incident_budget.py}, existing owner action and checkpoint adapters; owning DESIGN.md, architecture/target-*/{model.dsl,views.dsl,workspace.contract.json}; tests/watchdog, tests/workspace, tests/epic, tests/feature, tests/test_review_health.py.

## Test plan
Script deterministic observation, provider and evidence generations, real queue/checkpoint/ledger persistence; canonical postcheck and both owners; restart and race/dedup counts; preceding review-check regressions and source-contract validation.

## Out of scope
New background lane, new repair authority, arbitrary scope expansion, terminal closeout bypass, UI and final integration journey.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
