---
id: task_055_002_001
title: Define transition, handoff, authority and architecture contract
tier: task
status: completed
parent: feat_055_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 58705f6a23af156384df821e9c28a4687df5eabe
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Define transition, handoff, authority and architecture contract

## Parent Feature

[feat_055_002](../../features/2_active/feat_055_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Purpose
Make the activation contract reviewable before implementation sign-off. Use the protocol and candidate identity already present in launcher_protocol.py; resolve how the existing SupervisorLock, listener and launcher generation survive full-pair replacement.

## Acceptance
- Feature architect records a precise versioned transition record schema: request/candidate identity, prepare/drain/activate/ready/independently verified receipts, retained last-working recipe, owner/generation fencing, durable write/readback and fixed persisted attempt count. Specify exact limits and corruption/staleness refusals. No second supervisor, recovery ledger or installation authority.
- Specify the descriptor and lock/listener handoff or re-exec protocol, including PID-preserving exec, same-port exclusion, one active owner, restart at every persisted stage and graceful drain/cancellation bounds. Specify distinct ready, verified completion, postcheck and admission gates.
- Specify independent launcher and worker inspection, editable and externally prepared package provenance, explicit current rollback authority, and prerequisite responses. No installation or source reset.
- Update the feature work record with data structures, API contracts, normal/replay/refusal flow and a diagram-impact inventory. Review cascade/workspace/DESIGN.md and cascade/watchdog/DESIGN.md as proposals against current code; assign stable local requirement/decision IDs only in owning designs.
- Inventory cascade-context, cascade-containers, cascade-cli-components, cascade-supervisor-components, cascade-workspace-commands-code, cascade-watchdog-code and cascade-workspace-code with source symbols, owner, expected change or concrete unchanged reason. Keep model/contract metadata and C4 drilldown plan in sync. Validate source contract, pinned bounded render, context→Code/Level up/deep-link/pinned-source paths, source/design links and normal/failure tracing for changed proposal diagrams. Report actual performance and gaps in the work record.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
