---
id: feat_066_001
title: Prove cross-lineage equivalence at lifecycle gates
tier: feature
status: completed
parent: epic_066
children:
- task_066_001_001
- task_066_001_002
- task_066_001_003
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: b5cb6fbc6de91e3d48b6f05dc6a823354833bb0a
created: '2026-12-25'
updated: '2026-12-26'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
approved_at: '2026-12-25T23:36:21.137499+00:00'
---
# Prove cross-lineage equivalence at lifecycle gates

## Parent Epic

epic_066

## Scope

Compare decision-dependent plan, approval, dispatch, architecture and delivery inputs across equivalent pulls, merges, rebases and cherry-picks. Preserve original approval/review provenance through restart; invalidate only changed scope, acceptance, checks, source, architecture or ownership. Acceptance: disposable real-Git mock delivery journey through production dispatch and closeout; one continuation after restart and zero duplicate calls, reviews or writes. Architecture: reconcile cascade-epic-code, cascade-feature-code, cascade-watchdog-code and cascade-workspace-code with exact source anchors; update owning DESIGN.md and source contract, then verify navigation and normal/failure flows.

The [architecture proposal](_planning/feat_066_001_architecture_proposal.md) names each consuming gate, source anchor, diagram level, owner and verification. Reuse existing receipt, action, review and Git proof stores. No new persistence service or UI surface is in scope.

## Data structures

- Epic sign-off: original role receipt, canonical approved plan material, dependency snapshot and architecture review unit.
- Feature approval: original approval timestamp and receipt, retained scope digest, dependency declaration, ownership and accepted selection.
- Dispatch/delivery: original reservation/action and Task receipts, source/tree proof, original review identity, exact accepted merge and current check generation.
- Physical proof: current refs, branch, tree, checkout cleanliness and writer state, read by Workspace at the consuming action. An unavailable comparison remains unknown and cannot authorize mutation.

## API contracts

Each gate compares its own persisted decision inputs with current canonical and physical evidence. Equivalent material rejoins the original receipt/action without rewriting its identity. Changed material returns a typed affected-gate refusal with owner, affected heads or revisions and next prerequisite; only the affected approval, review or check is renewed. A new SHA alone neither invalidates an otherwise equivalent decision nor proves an accepted delivery. The existing lifecycle lock and exact-head publication gates remain authoritative.

Implementation may add a focused comparison helper where reused by more than one call site, but must not add a parallel approval store, scheduler or Git authority. Preserve compatibility with active receipts and restart from the saved action.

## Logic flow

```mermaid
flowchart TD
    A[Lifecycle gate reads original decision and current owner] --> B[Workspace resolves refs, tree and checkout state]
    B --> C{Decision inputs equivalent and authority current?}
    C -->|Yes| D[Rejoin original receipt or action once]
    C -->|Changed material| E[Revalidate affected scope, review or check]
    C -->|Unknown or dirty| F[Persist owner, heads and prerequisite]
    E --> G[Retry same gate after renewed evidence]
    F --> G
    G --> A
```

Restart re-reads both the persisted decision and physical Git evidence before continuation. The independent mock journey proves a normal equivalent rewrite and changed/ambiguous refusal through production dispatch, review and closeout.

## Task breakdown
- task_066_001_003
- task_066_001_002
- task_066_001_001

1. Implement plan, Feature approval and architecture-equivalence comparisons at their consuming gates. Reconcile Epic, Feature and Workspace designs and native Code views with exact source symbols.
2. Implement dispatch, delivery and closeout reuse/refusal across lineages using the existing action, Task receipt and original review identity. Reconcile Watchdog, Feature and Workspace designs and native Code views.
3. Independently verify the delivered candidate in a disposable real-Git mock journey through production dispatch, review and closeout, including restart, changed-input controls, no duplicate side effects and architecture navigation. Start after both implementation deliveries.

## Risks & upward questions

Equivalent trees can hide changed approval, ownership or checks. Compare those inputs independently at the gate that consumes them. Missing provenance must stay blocked with a concrete owner and prerequisite. No upward contract change is needed.

## Decision log

None yet.

- `dec_001` · 2026-12-25 · Feature Architect · **API contracts**
  Chose Compare decision-dependent material at each consuming gate and reuse the original receipt/action only when its owner and inputs remain equivalent..
  Rationale: A rewritten commit can preserve a decision's material while a matching tree can still hide changed scope, ownership, architecture or checks. Gate-local comparison retains provenance and limits revalidation.
  Honors: Epic success criteria for equivalent Git changes, original approval/review identity, restart-safe continuation and smallest necessary revalidation..

## Closeout

Completed child work: `task_066_001_001` (Compare plan, approval and architecture material at consuming gates), `task_066_001_002` (Rejoin dispatch and delivery without duplicate effects), `task_066_001_003` (Independently prove lifecycle equivalence in a real Git journey).
