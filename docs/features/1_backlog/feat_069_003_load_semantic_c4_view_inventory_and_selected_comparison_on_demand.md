---
id: feat_069_003
title: Load semantic C4 view inventory and selected comparison on demand
tier: feature
status: backlog
parent: epic_069
children: []
depends_on:
- feat_069_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-30'
updated: '2026-12-30'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-astra
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
approved_at: '2026-12-30T16:02:22.990263+00:00'
---
# Load semantic C4 view inventory and selected comparison on demand

## Parent Epic

epic_069

## Scope

Fingerprint pinned model, contract and view inputs; reuse unchanged projections and classify changed views through the existing semantic diff index, including shared target effects. Return bounded view inventory before selected target details and combined SVG; keep the existing scheduler, cache and resource limits. Preserve integrated project preview, native Code navigation, source links, overlay, deep links, zoom and failure/retry identity. Acceptance: no eager SVG transfer/rendering or per-view process startup, correct changed/unchanged/added/removed views, and usable plan/comments while cold rendering is pending. Assign skills/ui-design/SKILL.md to UI implementation and independent UI verification Tasks.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Architecture and verification plan

### Diagram impact inventory

_(Feature Architect records affected views, design owners and verification here.)_

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
