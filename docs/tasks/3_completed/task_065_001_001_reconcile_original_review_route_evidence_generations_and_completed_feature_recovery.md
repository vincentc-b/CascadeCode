---
id: task_065_001_001
title: Reconcile original-review route, evidence generations and completed Feature recovery
tier: task
status: completed
parent: feat_065_001
children: []
depends_on: []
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
# Reconcile original-review route, evidence generations and completed Feature recovery

## Parent Feature

[feat_065_001](../../features/2_active/feat_065_001.md)

## Depends on

None.

## Files likely touched

`cascade/feature/repair.py`, `cascade/review.py`, `cascade/review_health.py`, `cascade/epic/recovery.py`, `cascade/team_supervision.py`, affected designs/model and focused tests.

## Implementation notes

Baseline reconciled to `8e377b899daaf53b36caa76560d0f5f1da85654e` via Feature merge `5d1b67382`. Reuse `_accepted_epic_retarget`, `supersede_unexecuted_feature_repair` and policy-aware `_acceptance_policy_prerequisite`. The merged native retarget guard requires exact merge/source/target checks, intended-Epic ancestry and absence of authority/execution; retain the existing open-retarget refusal under that guard. Implement only the separate open-review observation and admission gap, preserving prior request pins and receipts.

## Objective
Implement only confirmed gaps in registered original-review admission, including the reported #352/#354/#357 open chain and #366 completed Feature recovery. Start with the audit skeleton and source baseline in docs/feature_artifacts/feat_065_001/architecture-planning.md. Preserve existing retarget, merge-evidence, approval and single-writer safeguards.

## Scope
Own cascade/feature/repair.py::_prepare_open_review_action, _admit_or_resume, _open_review_admission_gates, inspect/admit_open_review_repair; cascade/review_health.py::reconcile_open_review_health, _route_actionable_review_health; cascade/review.py::record_feature_review_evidence (expected_route), _observe_external_merge and registered review/ref resolution; cascade/epic/recovery.py::recover_feature and shared team_supervision request adapter as necessary. Resolve actual registered target (including predecessor Feature and authorized retarget) independently of direct Epic authority. Obtain canonical clean local and remote pins for all applicable admission reasons including mandatory Recovery; prove ancestry and content distinguishing coordination-only descendant changes from material change/divergence, including role skills committed before child checkout. Reconcile legitimate published open descendants equal to registered local refs, with fresh exact candidate check policy and results. Compare-and-set observations; keep original pins, action/request identities, approval/scope, accepted signatures/Task receipts, claim/budget and history. Refresh/reassess or safely supersede only never-admitted stale requests under existing generation mechanism. Admitted writer joins; healthy green passive refresh allocates no Task; ordinary parent recovery after completed Feature yields durable wakeup or exact actionable refusal. Protect dependency and intended-Epic integration gates.

## Acceptance criteria
Focused production-path checks show same original review, typed wait/refusal for dirty checkout (including untracked material), unrelated divergence, wrong/missing target or checkout, stale request, lost parent/approval, material change and concurrent observation/writer. Repeated sweep/restart does not reserve duplicates; stale source greens cannot verify another head or target pair. Use real Git/content evidence and isolated registered worktrees; script forge transport only. Record existing behavior vs actual fixes, proof and precise prerequisites. No live refs or Epic 067 worktrees, installation, new scheduler, second publisher or publication authority.

## Architecture acceptance
Own cascade/feature/DESIGN.md, cascade/watchdog/DESIGN.md and affected shared cascade/DESIGN.md/epic design interfaces; link REQ-REVIEW-OWNER-001 and REQ-REVIEW-DELIVERY-001. Reconcile cascade-feature-code, cascade-watchdog-code, cascade-teams-code (shared registry/request anchor), cascade-epic-code if direct-parent adapter changes, cascade-supervisor-components and cascade-team-components. Maintain model.dsl, views.dsl, workspace.contract.json in sync with actual implementation. Every new significant symbol has exact sourcePath/sourceSymbol, declaration kind Function/Class etc, stable semantic ID and correct component owner. Trace normal refresh, rejected evidence, restart, persistence and preserved action/approval. Verify C4 source contract and local rendering, link resolution and context → container → component → Code, Level up, deep-link and pinned source opening; check stale anchors/ownership, warm artifact reuse and render bounds, record actual measurements and gaps. No separate module containers. Independent delivered-candidate Task follows.

## Skills

_(none)_

## Test plan

Run the existing merged-retarget positive and open-retarget negative cases in `tests/feature/test_repair.py` and policy-aware postcheck cases in `tests/watchdog/test_parent_lifecycle_postcheck.py` as preservation controls. Add focused production-path observation/admission regressions for the remaining gaps. Run source-contract and relevant architecture checks.

## Out of scope

Later-stage continuation, owner execution and publication, postcheck changes already covered by PR #374, and material scope changes requiring a new decision.
