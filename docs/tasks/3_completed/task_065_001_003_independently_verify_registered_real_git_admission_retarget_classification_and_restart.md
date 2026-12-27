---
id: task_065_001_003
title: Independently verify registered real-Git admission, retarget, classification and restart
tier: task
status: completed
parent: feat_065_001
children: []
depends_on:
- task_065_001_001
- task_065_001_002
owners:
- swe
skills: []
parent_rev: a287c6c66e01d473c94fe7081fd0bf2812848f2a
created: '2026-12-23'
updated: '2026-12-23'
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
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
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
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
---
# Independently verify registered real-Git admission, retarget, classification and restart

## Parent Feature

[feat_065_001](../../features/2_active/feat_065_001.md)

## Depends on

- task_065_001_001
- task_065_001_002

## Files likely touched

`tests/test_late_repair_convergence.py`, `tests/test_review_health.py`, focused `tests/feature/` and `tests/watchdog/` suites and independent Feature work evidence.

## Implementation notes

Include `8e377b899` accepted-retarget behavior as a preservation control. Confirm old request pins and current approval/architecture rollout gates, including refusal of the open review by the merged-only guard. Distinguish the separate open-review refresh and admission path.

## Objective
Independently verify the combined exact delivered candidate from the route/generation and classification Tasks. Own high-signal production-path regressions and audit evidence through admission/reservation. Report material findings to Feature for owner correction.

## Scope and scenarios
Extend tests/test_late_repair_convergence.py, tests/test_review_health.py and focused existing suites where appropriate. Reproduce #352/#354 mandatory Recovery failure against real registered worktrees, moved predecessor, clean local source/actual-target descendants, role skill fixture committed before child checkout. Reproduce green #352/#354/#357 chained published descendants matching local Feature refs and differing from registry pins through normal observation/evidence persistence. Confirm fresh exact source/target checks independently; passive healthy reconciliation allocates no Task; previous stale green cannot verify changed heads. Reproduce #366 ordinary direct-parent recovery after completion preserving accepted signatures and Task receipts, durable wakeup or actionable refusal. Exercise native authorized stack retarget, dependency and intended Epic closeout. Check clean merge/equivalent preserving both sides, ambiguous, bounded semantic, substantial Task-shaped work and material approval. Assert exact lane and reason; no model turn or new Task for mechanical reconciliation, one bounded owner session for semantic reconciliation. Wrong target/review, missing checkout, dirty checkout, unrelated divergence, competing writer, stale parent request, material drift, approval loss, competing observation updates, repeated sweep and restart must preserve original evidence, approval and request/action/budget IDs/history, show single writer, reserve the same repair identity at most once. Existing guardrails and failed mandatory observation remain authoritative. Use isolated registered Git worktrees, actual ancestry/content and production admission, ownership, validation and repair paths; scripted forge/provider transport only. No success stubs replacing core behavior, dependency installation or live GitHub/Epic 067 changes. Publication and final postcheck consumed by downstream Features.

## Acceptance criteria
Review committed exact candidate against docs/feature_artifacts/feat_065_001/architecture-planning.md and owning DESIGN.md files, model.dsl, views.dsl, workspace.contract.json. Trace normal refresh/classification and failure/restart through source with actual persistent state and ownership. Independently validate source contract and real local render, context → container → component → Code for affected Feature/Watchdog/teams (Epic if changed), Level up, deep-link restoration and actual pinned-source opening. Prove renamed/deleted symbol and ownership mismatch refusal; verify warm artifact reuse and bounded rendering, record measured results. Verify source/design links and per-level impact inventory, no delivery history in durable designs. Record exact revisions, focused test commands/results, route/classification audit matrix including unknown, external wait and approval states, findings and dispositions. Material implementation gaps require owning-team correction before Feature completion.

## Skills

_(none)_

## Test plan

Run real-Git journeys against the integrated candidate plus existing PR #374 merged-retarget positive/open-retarget negative control and policy-aware postcheck tests. Execute model validation and actual rendered navigation in the architecture acceptance, recording candidate and test evidence.

## Out of scope

Delegated implementation changes, live reviews and downstream publication/postcheck execution.
