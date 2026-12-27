---
id: feat_061_001
title: Measure complete Task delivery journeys and expose bounded bottleneck evidence
tier: feature
status: backlog
parent: epic_061
children: []
depends_on: []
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
approved_at: '2026-12-27T03:48:17.800897+00:00'
---
# Measure complete Task delivery journeys and expose bounded bottleneck evidence

## Parent Epic

epic_061

## Scope

## Scope
Own success criterion 1 and the baseline/overhead portions of criterion 5 in epic_061. Extend existing execution and War Room records; preserve existing attempt timing and history batching. Pin revisions, provider, environment and validation settings. Correlate eligibility, queue/recovery waits, provider outside-tool time, tool/command runtime, wrapper/persistence, Git, board scans, review, merge and render intervals. Explicitly mark unknown, estimated and overlapping durations. Define ten matched scenario pairs covering short/large suites, C4, refusal, blocked merge, repair, restart and contention before performance changes.

## Acceptance
Bound instrumentation and board payload cost; show comparable cohort median/tail/variance, sample size and missing-data counts. Check large-board in-flight, historical, retried and sessionless Tasks. War Room Operate mode retains existing tokens and keyboard behavior; evidence drill-down works at 390, 768 and 1440px with loading, empty, partial, error and stale states. Assign skills/ui-design/SKILL.md in metadata to UI implementation and separate independent UI verification Tasks. Record unavailable upstream guidance explicitly; no new tool installation implied.

## Architecture and verification plan
Own Task execution timing, Agent/tool attribution and War Room projection changes, with source-linked native Code views and normal/interrupted/retried sequence diagrams. Preserve immutable attempt identity and bounded persistence. Independent reviewer checks the integrated candidate; this feature establishes measurement protocol, not the final improvement claim.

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
