---
id: feat_055_002
title: Coordinate launcher-worker activation with durable replay and authorized recovery
tier: feature
status: backlog
parent: epic_055
children: []
depends_on:
- feat_055_001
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
approved_at: '2026-11-29T07:14:44.042996+00:00'
---
# Coordinate launcher-worker activation with durable replay and authorized recovery

## Parent Epic

epic_055

## Scope

## Intent

Activate one compatible launcher/worker generation through a serialized, durable transition, preserving work ownership and independently verifying the actual runtime.

## Scope and acceptance

- Consume the exact candidate/protocol contract from feat_055_001. The existing launcher and SupervisorLock remain the only lifecycle owner. No second supervisor, recovery ledger, credential issuer or installer.
- Extend existing supervisor-owned lifecycle evidence with versioned request/candidate identity, stage receipts (prepare, drain, activate, ready, independently verified completion), retained last-working recipe and fixed persisted attempt budget. Atomic publication and replay must inspect live process facts; unknown/corrupt/stale receipts refuse.
- Stop admission and reuse configured worker drain, HTTP joins, live-turn cancellation and existing incident bounds. Preserve queue cursors/checkpoints, Task/review/action claims, incidents, roots, host/port and approved configuration.
- Implement worker-only reload only after positive compatibility. Otherwise replace launcher and worker through a validated handoff/re-exec retaining or safely transferring the existing lock/listener. Prove same-port exclusion and one active owner. PID alone cannot establish a new generation, including PID-preserving exec.
- Independently inspect launcher and worker boot/start identity, executable, loaded source/import bytes, roots, authority and capability generation. Keep readiness distinct from verified completion and incident/product postchecks. Reopen admission only after the transition gate.
- Support editable candidates and externally prepared installed-package environments under the existing external installation-authority boundary. Bind package artifact/provenance to signed evidence; Git checkout identity alone is insufficient package evidence. No package installation or source reset is authorized.
- Preflight failure preserves the serving pair. Failed activation/readiness consumes a finite budget for unchanged evidence across restarts. Resume a retained working recipe only with unchanged bytes and current explicit authority permitting that recovery; otherwise expose exact authority/rollback prerequisite.
- Duplicate request IDs return the same transition; competing candidates are serialized/refused by owner/generation. Interrupt and resume every persisted stage without lost/duplicated Task/review/incident ownership.
- Real-process tests cover full-pair protocol upgrade, worker-only reload, actual graceful termination, same-port ownership, restart interruption, concurrent requests, failed import/readiness, dirty/mixed roots, stale authority, absent rollback authority and split target/tracking roots. Fake transport is permitted, mocked successful lifecycle operations are not.

## Design and Task criteria

Own cascade/workspace/DESIGN.md lifecycle, persistence, restart and authority boundaries; reconcile cascade/watchdog/DESIGN.md postcheck and parent interfaces. Preserve REQ-WORKSPACE-RUNTIME-001 and DEC-WORKSPACE-RUNTIME-001; assign new durable local IDs only once. Extend current behavior diagrams for normal activation, replay and authority refusal after implementation.

Review cascade-context/cascade-containers/cascade-cli-components/cascade-supervisor-components and reconcile actual boundary changes. Update integrated cascade-workspace-commands-code and cascade-watchdog-code for real transition/replay/independent-inspection symbols; inspect cascade-workspace-code queue/checkpoint consumers and justify unchanged mappings when applicable. Synchronize model/contract, accurate declaration kinds and source/parent metadata. No fictional code nodes or OS isolation claims.

Every affected Task must carry source-contract validation, pinned bounded render, actual context-to-Code/Level up/deep-link/pinned-source checks, source/design-link validation and normal/failure tracing. Preserve render caching/bounds and revision-pinned publication; report measured performance and gaps. Work records own implementation evidence/history.

## Planning gate

Feature architects must make the descriptor/lock handoff, persisted schema, exact finite limits and independent launcher verifier reviewable before Task sign-off. Any need to change Epic authority/scope requires an amendment. No live deployment is authorized.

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
