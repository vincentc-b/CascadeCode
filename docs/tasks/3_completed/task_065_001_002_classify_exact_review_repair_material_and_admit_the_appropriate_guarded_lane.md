---
id: task_065_001_002
title: Classify exact review repair material and admit the appropriate guarded lane
tier: task
status: completed
parent: feat_065_001
children: []
depends_on:
- task_065_001_001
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
# Classify exact review repair material and admit the appropriate guarded lane

## Parent Feature

[feat_065_001](../../features/2_active/feat_065_001.md)

## Depends on

- task_065_001_001

## Files likely touched

`cascade/feature/repair.py`, `cascade/review_health.py`, `cascade/team_review_recovery.py`, `cascade/review.py` (registered checkout evidence refusal only), affected designs/model and focused tests.

## Implementation notes

Start from Task 001's delivered candidate and preserve PR #374 (`8e377b899`) merged-retarget disposition and policy-aware closeout. Treat open-review reconciliation evidence as input to the classifier under the existing lifecycle fence.

## Objective
Classify review repair scope against actual registered route and candidate after route/generation reconciliation. Reuse the existing guarded action and single-writer mechanisms.

## Scope
Own classifier and admission integrations in cascade/feature/repair.py::inspect_open_review_repair, admit_open_review_repair, _open_review_admission_gates; cascade/review_health.py::_route_actionable_review_health; cascade/team_review_recovery.py::resolve_owned_review_conflict and current merge preview/authority helpers. Classify exact source/actual-target/base, conflict paths, approved scope and acceptance obligations into mechanical reconciliation, bounded semantic owner action, substantial Task work or material approval change. Mechanical eligibility requires a clean merge or explicit content-equivalence proof preserving both sides under existing authority; unknown/ambiguous decisions go to accountable owner. Eligible mechanical lane uses existing guarded action and no model turn, new Task or renewed planning approval solely for reconciliation. Bounded semantic conflict admits one durable owner session and exclusive checkout, with no separate repair/verifier Task solely for branch reconciliation. Preserve existing Task-shaped routes for significant work and required independent acceptance. Reject stale pins, dirty work, unauthorized scope, competing writer and lost authority with precise reason. Healthy refresh is passive. Pass original action/review/generation, authority, approval/scope, actual pins, proof and required acceptance obligations to later continuation and execution. No new publisher, scheduler, ledger or live ref mutation.

Task 001 merged at `7a51093cc6d55d84ad8af767675dc069514ede08`. Feature Lead replayed the focused suite (218 tests passed). One confirmed unavailable-evidence gap belongs to the guarded admission integration: in an isolated real Git repo with a completed approved Feature, open original review, exact failed mandatory check and malformed `.cascade/worktrees.json`, `reconcile_open_review_health` raised `SchemaError: canonical worktree registry is unreadable`. The strict registry loader in `registered_review_checkouts` can raise `BoardError` outside the current `GitError` handlers. Normalize expected canonical checkout/registry evidence failures into a typed actionable wait/refusal across observation and classification/admission. Preserve the failing registry bytes, immutable request and approval evidence, and allocate no new repair Task/authority. Reuse the shared resolver and existing refusal contract. Cover this production-path regression with real isolated Git and scripted forge transport. This correction is within the existing unavailable-evidence acceptance; no new recovery or publication authority.

## Acceptance criteria
Focused production-path tests distinguish clean merge and true equivalence, ambiguous proof, bounded semantic, substantial Task work, material approval, unrelated divergence, dirty work and stale parent request. Assert exact selected lane/reason, immutable observed evidence and receipts, one writer and idempotent repeat/restart, zero model/Task for mechanical lane. Preserve route/generation Task behavior, dependency/intended-target closeout and ordinary independent acceptance requirements. Feature 002 owns durable continuation, Feature 003 owns execution/exact publication/verifier-tool admission; final integrated acceptance elsewhere.

## Architecture acceptance
Own shared cascade/DESIGN.md, cascade/feature/DESIGN.md and cascade/watchdog/DESIGN.md changes; keep REQ-REVIEW-OWNER-001 owned once. Reconcile cascade-feature-code, cascade-watchdog-code, cascade-teams-code, supervisor/team component edges, shared registry anchors and actual classifier/admission helper declarations with precise sourcePath/sourceSymbol, native declaration kind, component owner and semantic IDs. Synchronize model.dsl, views.dsl, workspace.contract.json; no speculative source symbols or separate module containers. Trace normal lane selection, stale/ambiguous refusal, persistence, exclusive writer, restart and handoff. Validate source contract, local rendering, actual context → container → component → Code navigation, Level up, deep-link/pinned source, stale symbol and ownership refusal, warm artifact reuse/render bounds; record measured evidence and gaps. Reconcile diagram impact inventory from planning artifact and route task. Independent verification follows.

## Skills

_(none)_

## Test plan

Run focused production-path classifier and guarded admission tests covering the acceptance cases, existing repair safeguards and C4 source contract.

## Out of scope

Durable stage continuation, owner execution, exact publication and verifier admission assigned to downstream Features.
