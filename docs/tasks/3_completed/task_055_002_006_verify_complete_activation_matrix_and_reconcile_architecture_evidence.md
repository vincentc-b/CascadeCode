---
id: task_055_002_006
title: Verify complete activation matrix and reconcile architecture evidence
tier: task
status: completed
parent: feat_055_002
children: []
depends_on:
- task_055_002_004
- task_055_002_005
owners:
- swe
skills: []
parent_rev: 48c647acdb384aec7802e065a0ecde175e6092e1
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Verify complete activation matrix and reconcile architecture evidence

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

- task_055_002_004
- task_055_002_005

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Exercise the integrated lifecycle through real processes and finish design and publication evidence against the final diff.

## Acceptance
- Real-process integration matrix covers full-pair protocol upgrade, worker-only reload, graceful termination/escalation, same-port/flock exclusion, closed admission, exec syscall failure, successor death and explicit resume, interruption at every persisted stage, duplicate/conflicting requests, unavailable observer, failed import/readiness, dirty/mixed roots, stale/absent recovery authority, finite attempts across launcher restart, package evidence and split target/tracking roots. Fake transport is allowed; mocked successful lifecycle operations are not.
- Seed and compare Task/review/action claims, durable queues/checkpoints, incidents, roots, host/port and approved configuration across transition and replay. Expose a bounded read-only lifecycle projection and fixtures for the next Feature: current/candidate identity, stage, compatibility, remaining budget, outage and safe next step without secrets or raw receipts. Check bounded retry and typed refusal without an unauthorized install/reset.
- Reconcile cascade/workspace/DESIGN.md, cascade/watchdog/DESIGN.md and affected parent interfaces against implemented symbols. Inventory context, containers, CLI/supervisor components and integrated Workspace commands/Watchdog Code; inspect Workspace Code queue consumer mapping and justify unchanged levels. Synchronize model/contract kinds, sourcePath/sourceSymbol/parent, normal/failure/restart diagrams and inspectable verification links.
- Run source-contract validation, pinned bounded render, actual context→Code/Level up/deep-link/pinned-source navigation, stale-symbol/ownership and source/design link checks, plus normal/failure/resume traces; verify warm cache reuse/render bounds and report measured performance and gaps. Complete revision-pinned architecture publication safeguards and record a concrete design review/closeout in the work record.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
