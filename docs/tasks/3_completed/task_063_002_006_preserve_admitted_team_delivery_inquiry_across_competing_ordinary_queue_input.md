---
id: task_063_002_006
title: Preserve admitted team-delivery inquiry across competing ordinary queue input
tier: task
status: completed
parent: feat_063_002
children: []
depends_on:
- task_063_002_005
owners:
- swe
skills: []
parent_rev: 9ee94f03901efa685efde6b64b5b4d12165c6116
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
# Preserve admitted team-delivery inquiry across competing ordinary queue input

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

- task_063_002_005

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Fix the confirmed Task 003 integration issue at e8a8dc05: filter_team_delivery_events returns only ordinary events when both are in a batch; _run_queue_delivery_locked commits the full cursor, while the stable routing marker deduplicates an already-consumed inquiry forever. Both owner tiers reproduced same actionable generation after that batch, zero new queue bytes and zero budget operations. Temporary passive/in-flight/ordinary input must defer rather than lose an admitted unchanged obligation. Do not authorize another turn if ordinary reconciliation independently satisfies the original obligation.
- Preserve one original action/investigation identity and finite budget across competing ordinary input, checkpoint/cursor advancement, temporary passive wait, restart, and repeated polls. Use existing durable delivery/claim mechanisms, or a bounded explicit disposition and re-admission of the same claim when independently still owed. No duplicate paid turns, replay of ordinary input, unsafe cursor movement, new scheduler or new recovery ledger. Changed material/approval or unavailable evidence refuses dispatch; independent proof against the original owed receipt remains mandatory. Prove a still-owed inquiry after an ordinary non-restoring batch actually reaches its scoped owner under the original budget, then independently verifies or escalates.
- Add focused production queue delivery regression for both Epic and Feature, ordinary non-restoring batch and restoration-by-ordinary-input contrast, temporary wait, changed generation, restart and dedup; count physical provider operations, inspect exact cursor and original action/receipt. Run the Task 003 tests, queue cursor/classification regressions, and impacted Task 005 acceptance and architecture verification. Record actual test revision and results.
- Reconcile owning Watchdog and Workspace designs and existing native cascade-watchdog-code and cascade-workspace-code, relevant shared team and budget links, model/contract only if behavior or symbol relationships require edits. Verify actual source links, normal/failure/restart, and affected view navigation; explain concrete unchanged higher levels. No delivery history in DESIGN.md.
## Files likely touched
cascade/watchdog/team_delivery.py, cascade/workspace/kickoff.py, cascade/task/action_recovery.py (only if existing admission needs scoped correction), affected designs/model, focused tests.
## Out of scope
Unrelated repair policies, operator-trunk authority, review/CI gates, broad queue refactor, Task 005's independent user journeys other than rerunning affected proof. No dependency changes.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
