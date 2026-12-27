---
id: task_055_002_005
title: Activate incompatible candidates with a fenced full-pair handoff
tier: task
status: completed
parent: feat_055_002
children: []
depends_on:
- task_055_002_002
- task_055_002_003
- task_055_002_004
owners:
- swe
skills: []
parent_rev: d2684c901c4183d33c1e06558478c9de31ed6feb
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Activate incompatible candidates with a fenced full-pair handoff

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

- task_055_002_002
- task_055_002_003
- task_055_002_004

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Replace launcher and worker together when compatibility requires it, while retaining one supervisor owner and the same configured listener.

## Acceptance
- Validate candidate, current signed authority and transition generation before draining. After old worker-group exit, exec the launcher in place, adopting the SAME open flock description and listen socket without unlock/relock or rebind. Validate type, file/socket identity, local address, canonical roots/configuration and explicit inherited-FD allowlist, then clear inheritance. Prove fresh exec generation with a challenge and independently inspected loaded bytes; PID/boot/start alone cannot prove it. Separate exec syscall failure from successor death and require explicit bounded resume.
- New launcher and worker complete descriptor/protocol exchange, readiness, independent verification and generation-bound admission in that order. Failed exec/readiness spends the persisted three-start budget; replay inspects live owners, invalidates saved live observations and either resumes an explicitly authorized last-working recipe or exposes the exact prerequisite. The retained pinned observer must verify both live processes before a persisted verified receipt and one-use admission acknowledgement.
- Real-process tests cover full protocol upgrade, graceful worker-group termination, same listener/flock exclusion, exec syscall failure, successor death and explicit resume, process interruption at each stage, failed imports, unavailable observer, stale authority and absent recovery authority. No live deployment.
- Reconcile Workspace and Watchdog owning designs, implementation sequence/recovery diagram, and context/container/component/integrated Code model and contract. Validate source contract, pinned bounded render, context→Code/Level up/deep-link/pinned-source and source/design links; trace normal and authority-failure replay and report measured performance/gaps.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
