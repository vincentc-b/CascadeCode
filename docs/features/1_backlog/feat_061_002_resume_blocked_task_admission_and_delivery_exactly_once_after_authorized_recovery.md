---
id: feat_061_002
title: Resume blocked Task admission and delivery exactly once after authorized recovery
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
approved_at: '2026-12-27T03:48:19.476450+00:00'
---
# Resume blocked Task admission and delivery exactly once after authorized recovery

## Parent Epic

epic_061

## Scope

## Scope
Own epic_061 success criterion 2. Reproduce task_067_002_003's three-Task architecture-refresh stall. Extend existing dispatch refusal records, pending actions, leases and recovery budgets; retain original Task/action identity. Cover owner artifact refresh separately from stale scope approval, delegated edits and authorized renewal.

## Acceptance
Exercise inactive/busy/dirty parent, stale delivery generation, changed target and concurrent updates. Unchanged blockers add zero merge attempts, tests or agent turns and preserve HEAD/index/untracked changes. First eligible sweep after authorized resolution advances original action once, revalidates changed inputs and preserves unrelated holds/review history. Restart and race duplicate retries using real Git and production dispatch/rollup with deterministic providers; assert stored reason, owner, next action and War Room state. Unauthorized renewal remains blocked.

## Architecture and verification plan
Own Watchdog admission and Feature-owned recovery boundaries with Task action/Workspace interfaces. Update affected native Code views, state/persistence diagrams and source contracts; trace refusal, restart and one resumed action. Measure against the first feature's protocol; do not implement acceptance-policy changes here.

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
