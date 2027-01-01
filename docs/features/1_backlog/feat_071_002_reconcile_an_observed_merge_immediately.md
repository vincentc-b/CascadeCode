---
id: feat_071_002
title: Reconcile an observed merge immediately
tier: feature
status: backlog
parent: epic_071
children: []
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2027-01-01'
updated: '2027-01-01'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-astra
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: a6f9883f139d1c5906050710a08651d6da332d79
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7420458aecc01e5efa48f3eef71334e96db3e7ce5d80c3953fb68ef6459f3d3d
---
# Reconcile an observed merge immediately

## Parent Epic

epic_071

## Scope

## Outcome
A confirmed host merge wakes the existing controller for the selected Feature or Epic immediately, including when an operator uses Recheck now after merging externally. Board reads use stored evidence.

## Scope and acceptance
The Wake selected review and reconcile delivery Task owns the handoff from a generation-matched observation to completion reconciliation. Exercise the real controller with the periodic clock held back. Verify a stacked landing still requires upstream integration, affected stacks are rechecked, eligible dependents wake, the last Feature starts Epic review preparation and an Epic merge triggers normal Boss closeout. Preserve history, CI and acceptance gates. A closed unmerged review cannot trigger delivery. Replay after restart and repeated observations must leave one set of downstream effects. Verify unrelated owners incur no host queries or dispatch and sparse background checks stay within their existing request budget.

## Architecture and verification plan
### Diagram impact inventory
Trace the targeted entry shared with automation.poll_reviews through reconcile_completion_with_prompts, stack reconciliation and dispatch. Reconcile cascade-watchdog-code, cascade-boss-code and cascade-team-components against actual source and shared REQ-REVIEW-MERGE-001. Use scripted external merges to exercise this independently of direct submission. Expose host confirmation, closeout progress and blocker ownership to the card Feature.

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
