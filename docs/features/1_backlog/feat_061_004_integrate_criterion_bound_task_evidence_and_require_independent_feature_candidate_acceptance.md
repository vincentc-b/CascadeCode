---
id: feat_061_004
title: Integrate criterion-bound Task evidence and require independent Feature candidate acceptance
tier: feature
status: backlog
parent: epic_061
children: []
depends_on:
- feat_061_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-27'
updated: '2026-12-27'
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
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
approved_at: '2026-12-27T03:48:22.602684+00:00'
---
# Integrate criterion-bound Task evidence and require independent Feature candidate acceptance

## Parent Epic

epic_061

## Scope

## Scope
Own epic_061 success criterion 4. Map every Task criterion to durable evidence for its committed revision. Automatically integrate eligible in-scope work only after ownership/dependency/cleanliness/policy checks; return missing evidence to original owner. Additional Task review requires a recorded risk or explicit requirement. Preserve explicitly required independent verification.

## Acceptance
Before first publication and every material update, independent Feature reviewer assesses exact integrated candidate, combined target diff, Task receipts, interactions, tests, architecture and applicable security requirements. Persist exact acceptance; material change invalidates it and findings block publication. Replay Epic 065 PR #366 repair against original review identity/generation; verify prospective merge without routine verifier Tasks. Retain required CI and human approval. Test missing/stale receipts, cross-Task regression, rejected review authority, failed independent review, risk-based Task review, changed target and same-head conflict repair with production paths and real Git.

## Architecture and verification plan
Own Feature acceptance/publication and shared review-validation contracts; coordinate receipt schema with Task and recovery owner. Update native Feature/Task/Review/Workspace Code views and normal/failure/restart sequences. Independent acceptance is a separate authority from implementation and receipt collection.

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
