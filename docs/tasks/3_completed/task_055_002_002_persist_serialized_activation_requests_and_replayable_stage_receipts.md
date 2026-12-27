---
id: task_055_002_002
title: Persist serialized activation requests and replayable stage receipts
tier: task
status: completed
parent: feat_055_002
children: []
depends_on:
- task_055_002_001
owners:
- swe
skills: []
parent_rev: 26f8a6989916f3470e81ed210341570ac1b8c7ff
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Persist serialized activation requests and replayable stage receipts

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

- task_055_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Extend the existing supervisor-owned lifecycle evidence into a durable, versioned transition journal; use the accepted contract from the preceding design task.

## Acceptance
- One canonical launcher-owned writer persists a schema-1 record capped at 64 KiB: 1–128 ASCII-byte request ID, exact candidate/content digest, owner and fresh exec-generation fence, at most 32 ordered stage receipts, at most 16 retained terminal ID/digest pairs, last-working recipe reference/content digest and authority reference, re-read on resume, and a three-start budget. It fsyncs a temporary file, atomically replaces, fsyncs the directory and reads back before side effects. Same ID/content rejoins; reused ID/different content, full history, competing identity, corrupt/stale/mixed evidence refuse. Worker status writes preserve the versioned transition.
- Support request and explicitly invoked resume interfaces. Replay every persisted stage by inspecting live process, same flock/listener and source/authority facts before advancing, and invalidate saved live observations. Persist drain intent before drain and an activation charge before each spawn/exec; failed activation/readiness consumes the same three-start budget across restart. Unchanged evidence cannot reset it. Preflight refusal preserves the serving pair. Persist verified before admission acknowledgement and make the crash window require fresh inspection.
- Preserve queue cursors/checkpoints, Task/review/action claims, incidents, roots, host/port and approved config. Status remains a projection of the canonical state, with no second lifecycle owner or ledger.
- Focused real-process crash/restart and concurrency tests exercise same/conflicting IDs, stage interruption, corruption, stale generations, finite budget across restart and acknowledgement crash windows.
- Reconcile owning Workspace DESIGN.md lifecycle/state diagram and source-linked implementation, plus affected C4 views/model/contract. Run source-contract validation, pinned bounded render, actual context→Code/Level up/deep-link/pinned-source checks, source/design link checks and normal/failure replay traces. Record measured performance and any gap in the task closeout.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
