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
approved_at: '2027-01-01T02:42:17.662655+00:00'
---
# Reconcile an observed merge immediately

## Parent Epic

epic_071

## Scope

A confirmed host merge wakes the existing controller for the selected Feature or Epic immediately, including when an operator uses Recheck now after merging externally. Board reads use stored evidence.

## Acceptance criteria

The Wake selected review and reconcile delivery Task owns the handoff from a generation-matched observation to completion reconciliation. Exercise the real controller with the periodic clock held back. Verify a stacked landing still requires upstream integration, affected stacks are rechecked, eligible dependents wake, the last Feature starts Epic review preparation and an Epic merge triggers normal Boss closeout. Preserve history, CI and acceptance gates. A closed unmerged review cannot trigger delivery. Replay after restart and repeated observations must leave one set of downstream effects. Verify unrelated owners incur no host queries or dispatch and sparse background checks stay within their existing request budget.

## Data structures

Carry the registered owner, route, generation and normalized host observation into reconciliation. Persist host disposition independently of the delivery receipt, current closeout step and blocker owner. Existing receipts and dispatch state identify which downstream actions have already completed.

## API contracts

A confirmed observation from Merge or Recheck wakes the existing controller for that owner and generation. Scheduled recovery enters the same reconciliation path. Reject superseded evidence. Return stored progress to the card projection while follow-up runs. Board reads must incur zero host requests.

## Logic flow

```mermaid
flowchart TD
  A[Merge, recheck or scheduled observation] --> B{Current generation and confirmed?}
  B -->|No| C[Retain observation for scoped recovery]
  B -->|Yes| D[Wake selected review controller]
  D --> E{Delivery gates satisfied?}
  E -->|No| F[Expose pending step and responsible owner]
  E -->|Yes| G[Boss records delivery receipt]
  G --> H[Run eligible Feature or Epic follow-up]
  I[Restart or repeated observation] --> D
```

## Architecture and verification plan

### Diagram impact inventory
Trace the targeted entry shared with automation.poll_reviews through reconcile_completion_with_prompts, stack reconciliation and dispatch. Reconcile cascade-watchdog-code, cascade-boss-code and cascade-team-components against actual source and shared REQ-REVIEW-MERGE-001. Use scripted external merges to exercise this independently of direct submission. Expose host confirmation, closeout progress and blocker ownership to the card Feature.

The Epic proposal covers the landscape, context and container boundaries. This Feature uses the existing operator, Git host, service and review registry. Verify component responsibilities and source links against the delivered revision and reconcile the shared [review design](../../../cascade/DESIGN.md#operator-merge-and-delivery-confirmation) and [card design](../../../cascade/war_room/DESIGN.md#review-actions-and-closeout-feedback) with the implementation.

## Task breakdown

**Wake selected review and reconcile delivery** owns the targeted controller entry, Boss handoff, stack repair and eligible dispatch. Start before the observation with periodic polling held back. Assert selected-owner effects from emitted events and receipts, then replay after restart and count host calls and downstream effects. Provide the progress and blocker contract to the card team.

## Risks & upward questions

A completion sweep can touch unrelated reviews. Include an unrelated registered owner and an unregistered candidate when checking the targeted wake.

## Decision log

None yet.
