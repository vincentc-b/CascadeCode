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
updated: '2026-12-22'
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

## Planned Task boundaries and architecture
1. Route and generation reconciliation Task: cascade/feature/repair.py::_open_review_admission_gates, _prepare_open_review_action and _admit_or_resume; cascade/review_health.py::reconcile_open_review_health and _route_actionable_review_health; registered review/ref resolution in cascade/review.py. Own cascade-feature-code, affected cascade-watchdog-code anchors and component relationships, cascade/feature/DESIGN.md and cascade/watchdog/DESIGN.md.
2. Real-Git admission/retarget/restart contract Task: tests/test_late_repair_convergence.py and tests/test_review_health.py, linked to those designs. Explicit assertions on original pins and new observations, unchanged approval and one repair reservation.
Parent shared authority belongs to cascade/DESIGN.md; link its REQ-REVIEW-OWNER-001 rather than duplicating it.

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

None.

## Decision log

None yet.
