---
id: feat_054_001
title: Validate exact merge results with isolated fresh checks
tier: feature
status: backlog
parent: epic_054
children: []
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-27'
updated: '2026-11-27'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
approved_at: '2026-11-27T20:58:47.001398+00:00'
---
# Validate exact merge results with isolated fresh checks

## Parent Epic

epic_054

## Scope

# Validate exact integration results with fresh bounded checks

## Outcome
A green source branch cannot establish a healthy Feature-to-Epic or Epic-to-trunk integration. Bind admitted checks to source SHA, freshly observed target SHA, prospective result commit/tree, review identity/generation, approved validation profile and runtime/dependency identity. The same contract is consumed by pre-publication/acceptance and later actual-merge verification.

## Scope and owners
Own cascade/review_validation.py, review_rebase.py and their team_review_recovery.py admission interface; coordinate additive receipt fields with review.py/tracking.py. Reuse existing action/review evidence and incident budget, not a second ledger. Build isolated disposable exact-tree validation using production Git paths; retain real operator and team worktrees unchanged. Include existing physical board scan before validators; the next feature strengthens semantic/history checks.

## Acceptance criteria
1. Real Git fixture: source checks green, target gains incompatible Task boot contract, prospective integrated check fails at the intended assertion. Evidence identifies exact pair/result/profile and refuses publication or acceptance; no weaker profile fallback.
2. Target/source/profile/environment drift during or after checks invalidates evidence. Reuse only an exact matching successful receipt; material changes get bounded admission under the same incident allowance. Restart, duplicate callbacks and A–B–A failures do not repeat unchanged deterministic validation or duplicate reviews. Missing/unknown/conflicted merge result fails closed.
3. Preserve original argv/coverage, timeout, process-group cancellation and sanitized bounded diagnostics. Run from an isolated exact materialized tree; pin effective source/import paths and dependencies. Eliminate cross-run stale generated/bytecode input without deleting shared/operator caches. Equal-size same-second Python edits must demonstrate expected red assertion and then corrected exact bytes green; PYTHONDONTWRITEBYTECODE alone is insufficient because existing bytecode can still be read.
4. Distinguish product assertion failure, fixture/environment failure, timeout and unavailable evidence; report finite owner action. A fixture correction cannot weaken product assertions or hide the failed assertion.
5. Squash/rebase/stacked delivery cannot equate ancestry or source-only CI with accepted result proof. Observe actual accepted merge identity separately; exact merged-revision CI remains a later consumer's obligation. Do not change human forge protection/merge authority.
6. Keep Task delivery behavior intact; add focused production-adapter regressions around tests/test_review_publication_safeguards.py, test_review_rebase.py, test_late_repair_convergence.py and incident-budget tests. No full-suite mandate.

## Design ownership
cascade/DESIGN.md owns review receipt/profile/isolation contract, extending REQ-REVIEW-PUBLISH-001 and DEC-REVIEW-PUBLISH-001; cascade/task/DESIGN.md retains incident/attempt authority. cascade/workspace/DESIGN.md owns disposable checkout lifecycle if its public interface changes. Integrated views: cascade-supervisor-components and cascade-team-components; cascade-teams-code owns validator profiles, operation reservation, physical source-board scan and publication under element.component.teams. Extend that existing owner rather than creating a Boss-owned validator or another review component. cascade-boss-code owns review orchestration only; cascade-task-code owns budget/admission and cascade-workspace-code owns materialization. Tasks must include these view/source-contract updates and normal, drift, timeout and restart verification in their acceptance criteria. The existing validate_publication_board node calls the Board-owned parse_doc schema boundary; preserve that ownership while extending candidate validation. Do not invent deployed containers. Add normal and drift/timeout/restart sequence in owning design. Root context/container have no new actor/runtime/persistence boundary.

## Architecture and delivery acceptance
Feature planners must copy affected architecture updates into Task acceptance criteria, keep one owner per stable requirement/decision, and reconcile actual source and DESIGN.md at delivery. Update the authoritative architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json} through the existing revision-pinned workflow; do not rewrite accepted snapshots. Integrated native custom Code views must name cascade.codeComponent; nodes bind real sourcePath/sourceSymbol/parent and correct declaration kind. Validate source contract, local pinned render, context → containers → component → Code, Level up/deep link/source opening, stale renamed/deleted symbols, warm-cache reuse and render bounds. Record measured results and gaps. Diagrams describe implemented behavior, not delivery history. Tests use real temporary repositories/worktrees and production adapters with scripted forge transport; no live forge mutation is required. Preserve human approval, existing Task validation, incident-wide budgets and accepted review lineage. No installation authority is granted.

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
