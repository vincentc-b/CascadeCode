---
id: feat_071_003
title: Operate and verify the review from the cards
tier: feature
status: backlog
parent: epic_071
children: []
depends_on:
- feat_071_001
- feat_071_002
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
# Operate and verify the review from the cards

## Parent Epic

epic_071

## Scope

## Outcome
On a Feature or Epic card an operator can inspect the review and actual target, choose Merge or Recheck now, and see host confirmation while Cascade closeout is still pending. Show the current step and blocker owner even if the full board refresh is delayed.

## Scope and acceptance
Assign Show merge and closeout on cards and a separate Independently verify the operator journey Task. Mint both with skills: ["skills/ui-design/SKILL.md"], verify persisted metadata and mirrored Skills sections, and sequence verification against the delivered implementation revision. Use Operate guidance, PRODUCT.md, cascade/war_room/UI-DESIGN.md and existing row controls and tokens. Keep long stacked targets readable and changed destinations available for inspection. Announce queued, unknown, blocked, changed, merged and closeout states in text. Preserve keyboard focus and recheck access during updates and prevent stale responses from regressing confirmed outcomes. Update operator guidance.

## Architecture and verification plan
### Diagram impact inventory
Trace buildRow, feature_review_views, the Epic projection and shared HTTP result through cascade-dashboard-code and cascade-war-room-http-code. Reconcile cascade-delivery-components and cascade-delivery-code with the independent scripted scenario. Update the owning cascade/DESIGN.md and cascade/war_room/DESIGN.md against actual behavior. Verify pinned sources, Code navigation, Level up, deep-link restoration and warm artifact reuse per the Epic inventory.

### Independent evidence
Drive the real browser, routes and controller with a scripted host and local repository, keeping scheduled polling held back. Cover a stacked Feature, last Feature and Epic, external merge, changed revision/target, policy refusal, queue admission, lost successful response and delayed board refresh. Check events and persisted effects without fixed sleeps or live merges. Verify desktop and narrow layouts, both system color preferences, keyboard activation, navigation away and back, reload and recovery. Record the tested revision, rendered evidence and dispositions for material findings.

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
