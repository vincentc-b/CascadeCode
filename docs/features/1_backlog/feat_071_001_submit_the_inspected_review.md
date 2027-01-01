---
id: feat_071_001
title: Submit the inspected review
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
approved_at: '2027-01-01T02:42:14.645094+00:00'
---
# Submit the inspected review

## Parent Epic

epic_071

## Scope

An authenticated operator can submit the exact registered Feature or Epic review they inspected when the host and repository configuration can enforce the inspected destination and head. Return the actual target, host disposition, review link and any actionable limitation to the caller.

## Acceptance criteria

The Guard host submission Task owns the authenticated handler beside handle_post_review_recheck, GitHub and GitLab adapter capabilities beside tracking.merge_request_snapshot, and durable pending state per review generation. Preserve operator credentials, permitted merge method, checks, approvals and Cascade delivery prerequisites. Exercise head movement and a retarget during submission. Where destination safety cannot be guaranteed, return the reason and host link. Record an unresolved attempt before host I/O and coalesce concurrent submissions. Exercise policy refusal, queue admission, duplicate POST, interruption immediately after the durable write and a lost successful response. Observe before allowing another submission. Queue admission alone cannot confirm delivery.

## Data structures

Store the registered owner, repository, review number, source head, target ref and target head with the generation the operator inspected. Before calling the host, persist the attempt against that generation. Keep the latest authoritative disposition and review link available across requests and restart.

## API contracts

An authenticated Merge POST takes the owner and inspected review token. The service resolves credentials and route server-side, compares a fresh snapshot, and checks current delivery eligibility. A mismatch returns refreshed review facts for inspection. A supported adapter submits with enforceable head and destination protection. Return a bounded disposition, reason and host link for changed, unsupported, refused, queued, uncertain or confirmed outcomes. Recheck only observes. Pass confirmed observations to the controller contract.

## Logic flow

```mermaid
flowchart TD
  A[Inspect and submit] --> B{Current and enforceable?}
  B -->|No| C[Return reason and current review]
  B -->|Yes| D[Claim durable attempt]
  D -->|New claim| E[Submit once outside lifecycle lock]
  D -->|Existing claim or restart| F[Observe registered review]
  E -->|Queued or response lost| F
  E -->|Confirmed| G[Publish confirmed observation]
  F -->|Confirmed| G
  F -->|Still unresolved| H[Keep recheck available]
```

## Architecture and verification plan

### Diagram impact inventory
Reconcile cascade-war-room-http-code and cascade-watchdog-code with real handler, adapter and registry symbols. Verify source links and trace normal submission and restart against scripted adapters. Use the shared REQ-REVIEW-MERGE-001 contract and the Epic diagram inventory. The card Feature consumes these results.

The Epic proposal covers the landscape, context and container boundaries. This Feature uses the existing operator, Git host, service and review registry. Verify component responsibilities and source links against the delivered revision and reconcile the shared [review design](../../../cascade/DESIGN.md#operator-merge-and-delivery-confirmation) and [card design](../../../cascade/war_room/DESIGN.md#review-actions-and-closeout-feedback) with the implementation.

## Task breakdown

**Guard host submission** owns the handler, both adapter contracts, registry persistence and their native Code links. Drive authenticated requests against scripted GitHub and GitLab responses. Check host submission counts, persisted identity and returned facts across concurrent requests and restart. Deliver the result contract to the card team.

## Risks & upward questions

Some host configurations may lack a safe conditional merge. Expose that limitation and retain the host review link.

## Decision log

None yet.
