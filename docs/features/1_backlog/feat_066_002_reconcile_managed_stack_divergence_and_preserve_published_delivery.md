---
id: feat_066_002
title: Reconcile managed stack divergence and preserve published delivery
tier: feature
status: backlog
parent: epic_066
children: []
depends_on:
- feat_066_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-25'
updated: '2026-12-25'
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
approved_at: '2026-12-25T23:36:22.815532+00:00'
---
# Reconcile managed stack divergence and preserve published delivery

## Parent Epic

epic_066

## Scope

Scope: reconcile lifecycle-only movement in managed Feature stacks, including a predecessor advancing after a dependent activates. Require one covering base with both histories, exact tree, canonical documents, Task receipts, review identity and every declared dependency. Complete a four-Feature mock journey through Task delivery, publication interruption and closeout; refuse product conflict, missing authority, active writer or dirty work with affected heads, owner and prerequisite. Architecture: reconcile cascade-teams-code, cascade-workspace-code, cascade-task-code, cascade-feature-code and cascade-watchdog-code; exact symbols, source contract and owning designs. Mint implementation and independent end-to-end verification Tasks before dispatch.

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
