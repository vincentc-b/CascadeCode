---
id: feat_055_003
title: Expose truthful upgrade state and prove end-to-end process convergence
tier: feature
status: backlog
parent: epic_055
children: []
depends_on:
- feat_055_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-29'
updated: '2026-11-29'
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
approved_at: '2026-11-29T07:14:44.425992+00:00'
---
# Expose truthful upgrade state and prove end-to-end process convergence

## Parent Epic

epic_055

## Scope

## Intent

Give operators an accurate bounded view of upgrades and prove the complete lifecycle through actual supported process interfaces.

## Scope and acceptance

- Extend existing health, degraded responder and War Room supervisor banner with current/candidate launcher and worker identities, compatibility, PID/start, capability generation, drain/activation stage, expected outage, remaining budget and next safe action. Distinguish readiness from independently verified completion and ordinary unverified local startup.
- All GET/projection/UI reads are bounded and nonmutating. No installation, Git/forge/provider mutation, repair, authority creation, secret/raw receipt output or unbounded stderr. Explicitly test stale and unknown stage/schema presentation.
- Document supported prepare/upgrade/recovery operator commands and exact authority prerequisites in README.md; deeper current architecture stays in owning DESIGN.md.
- Complete the Epic acceptance matrix using real launcher/worker processes, isolated Git repositories and actual public startup/upgrade interfaces. Reuse preceding feature integration tests and existing subprocess helpers rather than duplicate mock-heavy suites.
- Demonstrate old-launcher/new-worker mismatch reproduction, compatible worker-only reload, protocol-changing pair replacement, ordinary local startup, editable and externally prepared package candidates, graceful drain and independently verified exact runtime.
- Interrupt/replay every stage; submit same/conflicting concurrent requests; test dirty source, failed import/readiness, unknown/oversized protocol, stale/invalid/mixed-root/old-generation authority, missing rollback authority and same-port exclusion. Observe actual process termination and bounded unchanged-evidence retries.
- Seed Task delivery/checkpoint, review/action claim and incident state; compare durable ownership/cursors after success and failure. Verify split target/tracking roles, no lost/duplicated ownership, no unintended product changes and health/board convergence.

## Design and architecture Task criteria

Own cascade/war_room/DESIGN.md projection/UI behavior and README operation; reconcile workspace/Watchdog and root/package interfaces against the final integrated diff. Review cascade-context/cascade-containers/cascade-war-room-components; update integrated cascade-war-room-http-code/cascade-dashboard-code for actual HTTP/projection/banner symbols with correct declaration kind and cascade.parent/sourcePath/sourceSymbol. Confirm lifecycle code views delivered by predecessors remain connected. Synchronize native model and contract; do not substitute prose for integrated Code views or modify accepted snapshots.

Task acceptance requires source-contract validation, pinned local render, actual context → container → component → Code traversal, Level up, deep-link restoration and representative pinned-source opening. Test renamed/deleted symbols and component ownership for stale links. Trace normal/failure/isolation behavior against source. Verify warm navigation reuses artifacts and rendering stays batched/bounded; record measurements, not universal latency claims.

Closeout lists each affected view/design, exact implementation diff and verification, justified unchanged levels and any material gap. Designs state current behavior without delivery history. Missing implementation/architecture evidence blocks completion.

## Constraints

No live deployment, package installation, credential change, rollback of unreviewed code or new supervisor/ledger. Consume canonical lifecycle evidence from feat_055_002. New test software requires a revised dependency declaration and separate current human installation authority if absent.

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
