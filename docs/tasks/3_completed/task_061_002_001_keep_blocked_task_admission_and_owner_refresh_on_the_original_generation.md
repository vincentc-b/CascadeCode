---
id: task_061_002_001
title: Keep blocked Task admission and owner refresh on the original generation
tier: task
status: completed
parent: feat_061_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: a2cdaaa44599b6ce4eb0eb86c391c3ca48b5143d
created: '2026-12-27'
updated: '2026-12-27'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
---
# Keep blocked Task admission and owner refresh on the original generation

## Parent Feature

[feat_061_002](../../features/2_active/feat_061_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the Feature plan's admission half. Own cascade/watchdog/dispatch.py, narrowly needed cascade/feature recovery/readiness interfaces, focused dispatch/recovery tests, cascade/watchdog/DESIGN.md and cascade/feature/DESIGN.md, and their native Code nodes in the architecture model/contract. Reproduce a ready third Task after a second Task changed approved architecture. Persist the current pre-execution refusal without starting an attempt; request one Feature Architect artifact refresh for each material architecture generation. Keep architecture refresh distinct from stale scope approval, delegated planning edits and authorized renewal. Repeated sweeps and restart with unchanged evidence must add no owner turn, provider call, test, action attempt or checkout mutation. After current owner artifacts and scope authority exist, the first canonical sweep dispatches the same Task once through all existing dependency, parent, capability, approval, checkout and lease gates. Exercise inactive/busy/dirty parent and concurrent retry attempt identity. Verify ledger reason/owner/next action and preserved HEAD/index/untracked bytes. Do not change acceptance policy or implement the queued merge half. Reconcile source-linked normal/refusal/restart flow and exact new Code symbols, declaration kinds, model, contract and view navigation; validate the source contract and supported local render.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
