---
id: task_062_002_003
title: Verify accepted conflict repair before integration and retirement
tier: task
status: completed
parent: feat_062_002
children: []
depends_on:
- task_062_002_002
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
# Verify accepted conflict repair before integration and retirement

## Parent Feature

[feat_062_002](../../features/2_active/feat_062_002.md)

## Depends on

- task_062_002_002

## Acceptance criteria

- Prove the two release paths independently. For Feature repair, `reconcile_open_review_repair` must fence the current repair action and original review, then verify exact corrected source, current required-check generations and intended Epic target before `mark_feature_repair_verified`. For Epic resolution, `refresh_epic_review_snapshot`, `epic_verified_closure_evidence_complete` and `confirm_epic_complete_result` must prove the actual accepted merge, exact merge-SHA CI, fresh target inclusion, both physical-board checks and local/remote trunk convergence. A Feature postcheck cannot stand in for Epic verification.
- Recheck current route, source/target heads, owner, approval, cancellation and accepted history at each closeout and retirement boundary; preserve the checkout and action on missing, dirty, stale or changed evidence. Keep operator-trunk sync as a separate gate.
- Require green required checks for the actual accepted merge, target inclusion, physical board evidence and fresh independent verification before integration and retirement. Preserve pending work on stale, red, missing or superseded evidence across restart.
- Reconcile the owning designs, behavior diagram and affected native Code views named in the Feature inventory with the implemented diff. Record source-contract validation, render, Explore, Level up, deep-link restoration, pinned source and warm reuse evidence for changed views. Record a specific reason for each unaffected level.

## Files likely touched

- `cascade/review.py`
- `cascade/tracking.py`
- `cascade/watchdog/incident_postcheck.py`
- `cascade/boss/rollup.py`
- `cascade/boss/epic_complete.py`
- `cascade/workspace/integration_worktree.py`
- `cascade/feature/DESIGN.md`
- `cascade/epic/DESIGN.md`
- `cascade/watchdog/DESIGN.md`
- `cascade/boss/DESIGN.md`
- `cascade/workspace/DESIGN.md`
- `tests/watchdog/test_parent_lifecycle_postcheck.py`
- `tests/feature/test_review_generations.py`
- `cascade/DESIGN.md`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json`

## Implementation notes

Stable contracts: `REQ-REVIEW-EVIDENCE-003` and `REQ-REVIEW-EVIDENCE-005` in `cascade/DESIGN.md`, `REQ-WATCHDOG-REVIEW-001` in `cascade/watchdog/DESIGN.md`, `REQ-WORKSPACE-RETIRE-001` in `cascade/workspace/DESIGN.md`, and `REQ-REVIEW-PUBLISH-003` in `cascade/DESIGN.md`. Reconcile `cascade-feature-code`, `cascade-epic-code`, `cascade-watchdog-code`, `cascade-boss-code` and `cascade-workspace-code` against changed source symbols and the source contract. Trace a successful Feature repair and Epic acceptance plus stale-check/restart refusal through registry, ledger, queue, checkpoint and budget evidence.

Consume the original review's fresh route, exact source/target heads, required-check policy and newest generation-bearing check results after publication. Require exact accepted merge identity, green checks on that merge SHA, observed target inclusion, physical-board proof and independent Watchdog postcheck before existing Feature/Epic integration or checkout retirement gates advance. Keep unknown, pending, red and changed generations actionable without claiming success or spending unbounded retries. Cover normal accepted flow, stale check, changed route/head, restart and failed independent postcheck with focused integration tests. Reconcile cascade/feature/DESIGN.md, cascade/epic/DESIGN.md, cascade/watchdog/DESIGN.md and cascade/DESIGN.md as affected; update cascade-feature-code, cascade-epic-code and cascade-watchdog-code source-linked views and source contract. Verify source-contract validation, local render, context-to-Code navigation, Level up, source links and normal/failure traces; record concrete no-change rationale for any unaffected level.

## Skills

_(none)_

## Test plan

Trace the original review through acceptance and retirement and repeat with missing merge-SHA evidence and a stale generation. Verify both local and remote facts survive replay.

## Out of scope

Changes to dependency installation, forge credentials or unrelated review routes.
