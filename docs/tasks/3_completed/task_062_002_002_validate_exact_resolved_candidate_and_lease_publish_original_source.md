---
id: task_062_002_002
title: Validate exact resolved candidate and lease-publish original source
tier: task
status: completed
parent: feat_062_002
children: []
depends_on:
- task_062_002_001
owners:
- swe
skills: []
parent_rev: 1756f196657efa3f7bae16f547babe0d58980803
created: '2026-12-09'
updated: '2026-12-09'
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
---
# Validate exact resolved candidate and lease-publish original source

## Parent Feature

[feat_062_002](../../features/2_active/feat_062_002.md)

## Depends on

- task_062_002_001

## Acceptance criteria

- Preserve one original review URL, source/target route and observed heads across validation and publication. Immediately before each write, recheck registered owner, active/noncancelled state, approval, clean authorized paths, single writer, remote source/target heads and exact source lease. Refuse changed material without a target or operator-trunk push.
- Use `validate_publication_board` and `prove_accepted_terminal_history` on the physical exact candidate before validator spawn. Bind result commit/tree, accepted revision, profile and effective runtime to one finite `REQ-RECOVERY-BUDGET-001` incident receipt; deterministic red, interrupted and replayed operations cannot reset allowance.
- Bind the exact candidate and physical history proof to the budgeted validator receipt. Recheck the original route, authority, heads and lease before push. Reconcile an interrupted push against remote ancestry before spending another attempt.
- Reconcile the owning designs, behavior diagram and affected native Code views named in the Feature inventory with the implemented diff. Record source-contract validation, render, Explore, Level up, deep-link restoration, pinned source and warm reuse evidence for changed views. Record a specific reason for each unaffected level.

## Files likely touched

- `cascade/team_review_recovery.py`
- `cascade/review_rebase.py`
- `cascade/review_validation.py`
- `tests/test_review_publication_safeguards.py`
- `tests/test_review_recovery_journey.py`
- `cascade/workspace/DESIGN.md`
- `cascade/task/DESIGN.md`
- `cascade/DESIGN.md`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json`

## Implementation notes

Stable contracts: `REQ-REVIEW-PUBLISH-001`, `REQ-REVIEW-PUBLISH-003` and `DEC-REVIEW-PUBLISH-001` in `cascade/DESIGN.md`, `REQ-RECOVERY-BUDGET-001` in `cascade/task/DESIGN.md`, and `REQ-WORKSPACE-OWNER-001` in `cascade/workspace/DESIGN.md`. Reconcile `cascade-teams-code`, `cascade-workspace-code`, and affected `cascade-board-code`/`cascade-task-code` source nodes for `publish_team_review_resolution`, `check_and_publish_review_rebase`, `inspect_exact_validation_material`, `validate_publication_board`, `prove_accepted_terminal_history`, `reserve_incident_operation` and `settle_incident_operation`. Trace normal publication and dirty/stale/restart failure through action ledger, budget receipts, review registry, queue and checkpoint; verify the view keys and pinned symbols against final code.

Connect the owned resolution to the existing exact-candidate publication pipeline. Before validator spawn, scan the physical board and preserve accepted terminal history; bind candidate source/target commit and tree, review generation, validation profile, runtime and dependency identity to a finite incident-budget receipt. Run repository checks with bounded process-group cleanup; recheck owner, route, heads, policy, credentials, cancellation, clean paths and source lease immediately before pushing only the original source ref. Fail closed on unavailable evidence, failed checks, target/source drift or stale lease; preserve checkout and durable action for bounded recovery, including interrupted push reconciliation. Add focused real-Git normal/failure/restart tests. Reconcile cascade/team_review_recovery.py, cascade/review_rebase.py and cascade/review_validation.py behavior into cascade/DESIGN.md and cascade/workspace/DESIGN.md where affected; update cascade-teams-code and cascade-workspace-code integrated source-linked views and source contract, and verify navigation/rendering.

## Skills

_(none)_

## Test plan

Run affected resolution tests and publication safeguards, including validator failure, drift, stale lease and restart after a remote effect.

## Out of scope

Changes to dependency installation, forge credentials or unrelated review routes.
