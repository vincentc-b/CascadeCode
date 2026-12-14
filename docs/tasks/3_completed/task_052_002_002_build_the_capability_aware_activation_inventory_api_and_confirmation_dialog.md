---
id: task_052_002_002
title: Build the capability-aware activation inventory API and confirmation dialog
tier: task
status: completed
parent: feat_052_002
children: []
depends_on:
- task_052_002_001
owners:
- swe
skills: []
parent_rev: f537578749f6839e0883a226a883fbf893660880
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Build the capability-aware activation inventory API and confirmation dialog

## Parent Feature

[feat_052_002](../../features/2_active/feat_052_002.md)

## Depends on

- task_052_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the War Room activation-time read-only inventory/defaults endpoint and operator selection dialog for REQ-MODEL-003. Obtain a bounded fresh inventory, derive defaults from provider-neutral role preferences plus configured mapping, expose one provider with per-role concrete model choices and supported reasoning/Flex controls, and require explicit confirmation before activation. Submit document revision, inventory identity, provider/model selection, reasoning, and team-wide Flex choice to the server; handle typed readiness failures as actionable refusal/reopen states without creating activation events, worktrees, or provider turns. Preserve legacy concrete selections as saved defaults while requiring explicit replacement when unavailable. Add focused API/browser tests for rendering/defaults, confirmation, stale document or inventory identity, capability mismatch, and no-side-effect refusal. Update War Room design/flow documentation with source-linked routes, state transitions, and verification evidence.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
