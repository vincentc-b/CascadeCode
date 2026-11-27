---
id: feat_054_002
title: Preserve canonical board history across merge and checkout boundaries
tier: feature
status: backlog
parent: epic_054
children: []
depends_on:
- feat_054_001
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
approved_at: '2026-11-27T20:58:47.932167+00:00'
---
# Preserve canonical board history across merge and checkout boundaries

## Parent Epic

epic_054

## Scope

# Preserve canonical board history across merge and checkout boundaries

## Outcome
Every publishable prospective result, accepted target and newly admitted integration checkout has one authoritative physical record per work ID, with valid hierarchy and exact accepted terminal/cancellation history.

## Scope and owners
Extend review_validation.validate_publication_board, board parse/store interfaces, workspace.branch_synchronization guarded merge and integration_worktree/closeout provisioning. Consume the exact result identity from feat_054_001. Reuse resolve_mutation_owner and existing terminal provenance; merged projection rank never authorizes selection or deletion. Canonical tracking/product roots remain distinct.

## Acceptance criteria
1. Scan all lifecycle columns in the actual candidate tree, including malformed documents/symlinks/duplicates and identity/status/column inconsistencies. Validate parent/child identity against the applicable pinned physical or split-root ownership contract; absent cross-root evidence is unavailable, not silently omitted or treated as permission to rewrite.
2. Reproduce divergent merge reintroducing stale backlog Feature copies alongside completed copies; refuse before publication/merge acceptance or new Epic checkout registration. Normal read projection tolerance cannot substitute for physical validation.
3. Compare accepted terminal provenance to the candidate: retained specifications and terminal descendant records cannot disappear, revert to an open copy, or lose cancellation reason/timestamp/cleanup outcome and exact accepted parent feedback/disposition. Preserve unrelated specs. Legitimate managed activation pointers use existing lifecycle rules; do not require arbitrary source/target byte equality across allowed transitions.
4. For duplicate/conflicting history return exact IDs/paths, relevant revisions, canonical owner and supported repair prerequisite. Any proposed cleanup is previewed and authorized through existing owner path; never silently delete by column preference. Validate repaired candidate independently before it can become publishable.
5. Real temporary Git tests cover clean/invalid merge results, split roots, squash/rebase and stacked histories, cancellation and moved records, repeated delivery, and target movement. Refused checkout creation leaves registry/branches/checkouts unpoisoned; final accepted physical boards have no duplicate IDs or history loss. Missing/stale proof cannot be reused for a new target.
6. Preserve existing guarded Task/Feature/Epic merge and retirement authority. Bounded failure preserves operator and team work; no reset, force push or speculative repair of another owner's checkout.

## Design ownership
cascade/board/DESIGN.md owns physical schema/identity invariants (REQ-BOARD-001); cascade/workspace/DESIGN.md owns mutation/provisioning and terminal history (REQ-WORKSPACE-OWNER-001, REQ-WORKSPACE-RETIRE-001); cascade/DESIGN.md links the publication contract; cascade/boss/DESIGN.md links closeout consumer implications. Update cascade-board-code, cascade-workspace-code and cascade-boss-code with real validator, owner resolver, provisioning and guarded merge symbols; update parent component relationships if needed. Add candidate → scan → history proof → admit/refuse and restart sequence in the owning design. Higher-level actors and runtime containers remain unchanged.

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
