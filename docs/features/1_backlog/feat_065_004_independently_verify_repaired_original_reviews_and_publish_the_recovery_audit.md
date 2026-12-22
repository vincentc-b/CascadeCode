---
id: feat_065_004
title: Independently verify repaired original reviews and publish the recovery audit
tier: feature
status: backlog
parent: epic_065
children: []
depends_on:
- feat_065_003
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
# Independently verify repaired original reviews and publish the recovery audit

## Parent Epic

epic_065

## Scope

## Outcome
All required journeys finish at a newly observed exact original PR head with clean mergeability and green current required checks, then retain distinct accepted-merge CI, intended-target integration and lifecycle closeout evidence. War Room makes remaining obligations actionable.

## Scope and acceptance
- Integrate PR #342, stacked PR #352/#354 with real required-check regression, ordinary Feature CI failure and concurrent-Epic merge conflict end to end: deterministic observation → same owner/action → repair → original-source publication → independent exact-head verification. No operator shell intervention; assertions must inspect actual branch/history and final forge head.
- For each owner/route, finalize the audit matrix started by the admission feature: detection/routing/admission/provider visibility/workspace/validation/publication/postcheck, failure class, effective authority, evidence revision/test/live receipt and concrete operator prerequisite. Every supported repair gap is fixed or explicitly blocks acceptance; unknown evidence is never success.
- Verify stale green cannot validate a new head, current head checks include Recovery contract even without branch protection, missing/skipped/cancelled/pending checks remain unverified, and accepted merge SHA checks cannot be replaced with source checks. Human merge remains separate from autonomous publication; intended target and exact accepted CI independently gate closeout.
- Repeat supervision ticks, restart and concurrent ticks join the same durable action, preserve finite budgets/backoff and one writer, and produce zero model calls for passive/unchanged observations.
- War Room shows accountable team, last check/evidence freshness, current stage, original review URL and specific next prerequisite. Use User input needed only for a concrete human decision/permission with a response link. Do not expose sensitive forge logs.
- Denied/stale authority, dirty/unavailable worktrees and external waits preserve all work. Live disposable-review proof must use the publication feature's production policy/credential path; scripted integration is necessary but cannot replace it.
- Run the documented bounded Recovery contract selection against final committed revision and meaningful focused additions. Coordinate Epic 070 integrated multi-Epic evidence without claiming its orchestration delivered here. Deliver repeatable setup/commands and sanitized receipts; any missing external acceptance proof blocks Epic completion.

## Planned Task boundaries and architecture
1. Independent postcheck and operator evidence Task: cascade/watchdog/incident_postcheck.py::reconcile_epic_check_publication and record_mandatory_check_restoration; cascade/feature/repair.py::mark_feature_repair_verified; cascade/boss/epic_complete.py and cascade/review.py::feature_delivery_view. Extend existing War Room projection/HTTP/UI at its current owner. Own cascade-watchdog-code, cascade-boss-code and cascade-dashboard-code with cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md and cascade/war_room/DESIGN.md.
2. Integrated acceptance/audit Task: reuse tests/test_late_repair_convergence.py, tests/test_review_recovery_journey.py, tests/watchdog/test_parent_lifecycle_postcheck.py, tests/agent/test_provider_recovery_contract.py and tests/test_review_health.py; add only missing high-signal journey coverage. Reconcile all changed designs and native Code with source and the diagram-impact inventory. Verify actual UI navigation, source-opening and warm reuse, report measurements/bounds, and leave accepted architecture snapshots untouched.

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
