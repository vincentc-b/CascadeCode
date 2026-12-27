---
id: task_065_004_001
title: Reconcile accepted stacked child reviews and resume authorized Epic closeout
tier: task
status: completed
parent: feat_065_004
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 846984d1da8f3d756786b1f17377e598c3e7feac
created: '2026-12-24'
updated: '2026-12-24'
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
# Reconcile accepted stacked child reviews and resume authorized Epic closeout

## Parent Feature

[feat_065_004](../../features/2_active/feat_065_004.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope
Own accepted child reconciliation, completed-child inventory and Boss closeout. Diagnose the two exact failures in tests/test_stacked_review_recovery.py::test_reconciled_stacked_review_completes_and_releases_dependent_once and ::test_stacked_merge_carried_by_accepted_parent_squash_is_finalized on the reported bcfc7b451 baseline, 4722f9cd7 delivery and admitted candidate using equivalent bounded real-Git conditions. Record first divergence and final disposition, including preexisting failure. Preserve the immutable original review route, generation, accepted source and actual accepted merge with exact green accepted CI, proven intended Epic ancestry (including parent squash through exact accepted parent source and integration anchor), canonical delivery, and material independent acceptance. No lifecycle change or dependency release on wrong target, missing proof, red/unknown/stale CI or comparable conflicting evidence.
## Acceptance
Reproduce the four-Feature PR #352/#354/#357/#366 pattern, including stale open/registry-closed entries and delivered versus never-admitted repairs. On accepted observation, restart or an authorized closeout request, inspect the complete owned inventory in a bounded deterministic pass with bounded parallel read-only observations and serialized fenced writes. Retain earlier observations on legitimate retarget/advancement, resume delivered repairs and retire never-admitted intent only with the existing generation-bound proof of no authority, execution, children or writer. Preserve blockers per child and resume one durable authorized closeout intent at the first eligible sweep. Require idempotent transitions, one dependent release and at most one leased Epic review, with restart/interruption/concurrent sweep/replay controls, no routine model calls, ordinary Epic validation/human merge and guarded post-merge retirement.
## Architecture
Reconcile cascade/DESIGN.md, cascade/boss/DESIGN.md, cascade/watchdog/DESIGN.md and cascade/feature/DESIGN.md against final changes. Trace cascade/review.py::_reconcile_stacked_acceptance and reconcile_feature_review_completions → cascade/completion_reconcile.py::reconcile_completion / Boss completion and dependency gates, review_health.py::_reconcile_accepted_review_health, watchdog/incident_postcheck.py::reconcile_open_review_repair, feature/repair.py::supersede_unexecuted_feature_repair and boss/epic_complete.py::confirm_epic_complete_result, _incomplete_epic_review_children and _child_feature_satisfies_closeout. Own cascade-boss-code (including proposal b8dc99d43), reconcile cascade-watchdog-code, cascade-feature-code, cascade-teams-code and team/supervisor component edges where changed. Record final sources, durable evidence, normal/refusal and restart flow. Carry forward the shared architecture verification contract in the Feature.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
