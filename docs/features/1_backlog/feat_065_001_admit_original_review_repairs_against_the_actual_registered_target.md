---
id: feat_065_001
title: Admit original-review repairs against the actual registered target
tier: feature
status: backlog
parent: epic_065
children: []
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-22'
updated: '2026-12-23'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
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
approved_at: '2026-12-23T15:28:56.504103+00:00'
---
# Admit original-review repairs against the actual registered target

## Parent Epic

epic_065

## Scope

## Outcome
An open Feature-to-Epic or stacked Feature-to-Feature review reaches its accountable Feature through the direct Epic parent's authority even when the registered target is a predecessor Feature. Repair evidence remains current across legitimate clean descendants and authorized retargets.

## Scope and acceptance
- First create the audit skeleton by owner, failure class, stage, effective tool/service authority, proof and operator prerequisite. Trace the currently supported Epic-to-trunk, Feature-to-Epic and stacked/retargeted routes; classify unknown, external wait and approval separately. Identify supported repair gaps before implementing.
- Reproduce PR #352/#354 using registered real worktrees, a moved predecessor, failed mandatory Recovery contract and clean local source/target descendants; cover the role-skill fixture committed before child checkout creation. Use actual Git/content evidence to distinguish lifecycle-only descendant changes from material changes and unrelated divergence.
- Resolve original review route and actual target checkout independently of direct-parent scope/approval ownership. Refresh/reassess or supersede only unadmitted stale actions through the existing generation-bound mechanism, preserving original observed heads, review identity, authority, request/repair IDs and accepted history.
- Reject dirty work, wrong review or target, missing checkout, unrelated divergence, lost approval/parent authority, competing writer and material changes requiring a new decision. Repeat sweep/restart creates no duplicate Task or writer. Refresh must never rewrite approval receipts or authorize publication.
- Preserve dependency gates and intended-target closeout semantics after an authorized stack retarget; do not equate predecessor target with Epic acceptance.
- Complete the regression through admission and reserve the same repair identity; full publication/postcheck is consumed by the final integrated acceptance.

## Additional reported production regression

At 19:02–19:03 UTC on December 22, the Epic 067 monitor reported three green, mergeable original reviews whose forge source heads matched registered local Feature refs: #352 `58954e0a` → `epic/epic_067` `33128b34`; #354 `53711385` → `feat/feat_067_001` `58954e0a`; #357 `e2c4dc09` → `feat/feat_067_002` `53711385`. Registry source pins remained `147144e1`, `3c22689a`, `4fb37727`. Guarded `POST /api/open-reviews/recheck` returned HTTP 200 with `waiting/review_evidence_persistence_failed/evidence_unavailable` for all three. Original Feature 1/2 repair actions remained generation 1, awaiting `refresh_review_observation/stale_target_head`, with no claim or repair Task. This is reported production evidence, not an independently repeated live check.

The existing route/generation Task and real-Git regression Task also own:

- Reproduce the three-review chain through production observation and evidence persistence, including green published source descendants equal to local Feature refs but different from registry pins. Inspect `cascade/review.py::record_feature_review_evidence` (`expected_route`) and `_observe_external_merge`; the merged-review path alone does not establish open-review reconciliation.
- Reconcile legitimate published descendants through the existing generation-bound mechanism using real ancestry/content proof and fresh source/actual-target evidence. Preserve original observations, repair/request identity, accepted history, budgets and approval receipts. Observation refresh grants no publication authority. Material changes, unrelated divergence, dirty work, identity changes and lost authority remain gated.
- Independently verify required checks on the exact reconciled candidate; stale green checks cannot verify old pins or another head. Healthy reconciliation stays passive and allocates no repair Task. Reassess original waiting actions without duplicate Tasks or writers; demonstrate repeat sweeps, restart and competing observation updates.
- Use isolated registered worktrees and scripted forge transport. Do not modify Epic 067 worktrees, live refs or active Feature 4 execution. Final integrated publication/postcheck remains assigned to the existing downstream Features.
- Reconcile the shared registry source anchors and `cascade/DESIGN.md` / `cascade-teams-code` coverage alongside the existing Feature/Watchdog views; validate normal refresh and rejected-evidence/restart paths, with exact source links and navigation acceptance from the shared delivery contract.

## Planned Task boundaries and architecture
1. Route and generation reconciliation Task: cascade/feature/repair.py::_open_review_admission_gates, _prepare_open_review_action and _admit_or_resume; cascade/review_health.py::reconcile_open_review_health and _route_actionable_review_health; registered review/ref resolution in cascade/review.py. Own cascade-feature-code, affected cascade-watchdog-code anchors and component relationships, cascade/feature/DESIGN.md and cascade/watchdog/DESIGN.md.
2. Real-Git admission/retarget/restart contract Task: tests/test_late_repair_convergence.py and tests/test_review_health.py, linked to those designs. Explicit assertions on original pins and new observations, unchanged approval and one repair reservation.
Parent shared authority belongs to cascade/DESIGN.md; link its REQ-REVIEW-OWNER-001 rather than duplicating it.

## Accepted-scope reconciliation and ownership

Planning baseline: main `0b7d43119`, integrated by `bd543c5f2`. Preserve this Feature identity and dependency order. First assess the merged production paths and existing regressions; retain working fixes and implement only demonstrated gaps.

- The existing route/generation reconciliation Task also owns direct-parent recovery after Feature completion (PR #366): ordinary `recover_feature` and deterministic review-health admission must obtain canonical local and remote source/actual-target pins through normal owner tools, preserve accepted signatures/Task receipts and yield durable owner wakeup or an exact actionable refusal. An owned coordination descendant may refresh or safely supersede an unexecuted request; it cannot fabricate approval or reopen unchanged accepted work.
- Add a repair-classification implementation Task. Classify actual source/target/base, conflict paths, scope and acceptance obligations into mechanical reconciliation, bounded semantic owner action, substantial Task work, or material approval change. Mechanical eligibility requires a clean merge or explicit content-equivalence proof preserving both sides under existing authority; ambiguous choices go to the owner. Eligible mechanical handling uses the existing guarded action with zero model turns, new Tasks or renewed planning approval. A bounded semantic conflict uses one durable owner session and exclusive checkout; a separate repair Task or verifier Task is not required solely for branch reconciliation. Preserve supported Task-shaped routes for material work and required independent acceptance.
- This Feature owns classification and admission, not a second publisher. Feature 002 owns durable stage continuation and Feature 003 owns owner execution, exact publication and verifier-tool admission. Pass original action/review/generation, authority, approved scope, pins and required acceptance obligations without another scheduler or ledger.
- Extend the real-Git contract Task with clean/equivalent, ambiguous, bounded-semantic and substantial-change cases, wrong target, dirty checkout, competing writer, stale parent request and restart. Assert the selected lane and precise reason, immutable observations/approval, one writer and no duplicate repair reservation. Integrate the three-review published-descendant regression with this classifier.
- Reconcile `cascade/feature/repair.py::inspect_open_review_repair`, `admit_open_review_repair`, `_open_review_admission_gates`, `cascade/review_health.py::_route_actionable_review_health` and `cascade/team_review_recovery.py::resolve_owned_review_conflict`. The classification Task owns affected `cascade-feature-code`, `cascade-watchdog-code`, `cascade-teams-code` and component edges, with shared/Feature/Watchdog designs; newly implemented symbols need exact anchors and declaration kinds. Trace normal classification and stale/ambiguous refusal with restart.

## Shared delivery contract

Implement only the assigned slice of the owning Epic brief. Reuse the existing action ledger, registry, single-writer claims, finite incident/validator budgets, scoped provider/service operations and approved checks. A refreshed observation is evidence, never approval to push or reopen accepted work. Preserve original review URL, accepted history, completed Tasks, unrelated paths and operator checkout.

Before Task dispatch, the Feature Architect must publish revision-pinned DESIGN.md and C4 evidence. Feature planning must mint named Tasks for the implementation boundaries below and copy their architecture acceptance criteria. Those Tasks own new native Structurizr Code declarations with real sourcePath/sourceSymbol, declaration kind and component ownership; no speculative symbols or separately deployed module boxes. Reconcile model.dsl, views.dsl and workspace.contract.json together. Verify normal execution and failure/restart from source, context → container → component → Code, Level up, deep links and pinned source opening. Check renamed/deleted anchors, warm artifact reuse and unchanged render bounds. Record measured evidence and gaps in work records.

Run focused real-Git journeys and production-path integration checks. Script only forge/provider transport and deterministic evidence; do not replace admission, ownership, repair, candidate validation, rollup or publication with success stubs. Do not install dependencies or mutate live GitHub refs without current exact authority.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

Implementation remains unapproved. Feature planning must assess current-main fixes, name exact implementation/independent verification Tasks and reconcile architecture before dispatch. External live-ref/credential authority and any unavailable UI evidence remain explicit acceptance prerequisites.

## Decision log

None yet.
