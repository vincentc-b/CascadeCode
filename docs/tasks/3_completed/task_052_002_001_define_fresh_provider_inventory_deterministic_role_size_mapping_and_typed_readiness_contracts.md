---
id: task_052_002_001
title: Define fresh provider inventory, deterministic role/size mapping, and typed readiness contracts
tier: task
status: completed
parent: feat_052_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 7f14f4aa7973f889bd58c9b753e09088b2c33e8d
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Define fresh provider inventory, deterministic role/size mapping, and typed readiness contracts

## Parent Feature

[feat_052_002](../../features/2_active/feat_052_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the activation-time inventory and mapping boundary for REQ-MODEL-003/007. Extend the existing provider discovery/capability types with explicit model size, reasoning, and Flex capability evidence; add deterministic configured provider/role/size mapping; validate complete one-provider role selections against fresh inventory, configuration/inventory identity, and selection-admission constraints. Fail closed with typed readiness errors for unavailable providers/models, missing mappings, malformed or incomplete selections, unsupported reasoning/Flex, and stale identities. Keep discovery bounded and read-only, with no credential diagnostics in UI/document payloads and no silent fallback. Add focused tests for normal mapping, missing mapping, capability mismatch, stale inventory, and legacy-provider replacement inputs. Reconcile the relevant agent/discovery and selection-admission design sections with source-linked symbols, normal/failure traces, and verification evidence.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
