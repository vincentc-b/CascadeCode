---
id: task_055_002_004
title: Activate compatible workers through the existing drain and admission gates
tier: task
status: completed
parent: feat_055_002
children: []
depends_on:
- task_055_002_002
- task_055_002_003
owners:
- swe
skills: []
parent_rev: 4ddc9c0c854e8a48825d0bf5f0c7b916eb9972b6
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Activate compatible workers through the existing drain and admission gates

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

- task_055_002_002
- task_055_002_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Implement the worker-only path when positive protocol compatibility and current runtime authority permit it.

## Acceptance
- Candidate preflight and activation recheck positively prove compatibility against a fresh host observation of the serving launcher; preparation alone never proves a completed reload. Refusal leaves the serving pair intact. The launcher persists drain intent, stops new work, invokes existing worker drain, HTTP joins and live-turn cancellation within the capped 300-second drain window plus five-second cancellation grace and 30-second process-group escalation, proves old group exit, then charges a persisted attempt and activates on the retained lock/listener.
- The new worker cannot admit work until its readiness identity, fresh independent observer verdict, durable verified receipt and generation-bound acknowledgement match the persisted attempt. A crash between verified persistence and acknowledgement must re-inspect before a new exact acknowledgement. Graceful termination is observed; failed import/readiness consumes the persisted budget and follows authorized recovery/refusal.
- Real-process tests prove worker-only reload, actual drain/termination, same-port single ownership, admission refusal, duplicate request idempotence and preserved queue/checkpoint/claim/incident ownership.
- Reconcile Workspace lifecycle design, source-linked flow, and changed component/Code views/model/contract. Validate source contract, pinned bounded render, context→Code/Level up/deep-link/pinned-source and source/design links; trace normal and failure/replay paths and record measured performance/gaps.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
