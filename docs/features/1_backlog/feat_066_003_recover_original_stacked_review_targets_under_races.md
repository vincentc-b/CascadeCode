---
id: feat_066_003
title: Recover original stacked review targets under races
tier: feature
status: backlog
parent: epic_066
children: []
depends_on:
- feat_066_002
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
approved_at: '2026-12-25T23:36:24.286785+00:00'
---
# Recover original stacked review targets under races

## Parent Epic

epic_066

## Scope

Scope: settle retained or deleted predecessor refs while local closure lags, and target movement between selection and publication. Verify current forge acceptance, exact original source and merge, local/remote ancestry, native PR retargeting and canonical completion; release once to the intended Epic. Open, wrong-target, unmerged, unavailable or contradictory evidence blocks safely. Never recreate predecessor refs or fabricate closure. Architecture: reconcile cascade-teams-code, cascade-boss-code, cascade-watchdog-code and cascade-workspace-code, source contract and owning designs. Include restart and stale-green mock journey Tasks.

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
