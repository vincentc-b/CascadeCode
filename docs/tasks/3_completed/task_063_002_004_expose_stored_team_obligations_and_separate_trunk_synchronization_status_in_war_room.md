---
id: task_063_002_004
title: Expose stored team obligations and separate trunk synchronization status in War Room
tier: task
status: completed
parent: feat_063_002
children: []
depends_on:
- task_063_002_003
owners:
- swe
skills: []
parent_rev: 099e44bcc964f1b989d9e8b1eeef2727d8a5f2e3
created: '2026-12-11'
updated: '2026-12-11'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
---
# Expose stored team obligations and separate trunk synchronization status in War Room

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

- task_063_002_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Extend common stored periodic-check view to active and closing Epic/Feature owners even without open MR. Show check identity/scope, owner, observed/freshness/next check and cadence, outcome, bounded diagnostic/evidence reference, request/repair generation and independent verification result. Distinguish healthy, live/join, approval/dependency/provider/external waits, unavailable, actionable owner failure and operator-only prerequisite.
- Display independent remote review delivery/acceptance and local sync including current heads/branch, ancestry, owner classification, bounded paths/omitted count and precise safe reconciliation prerequisite. Mixed/unknown operator changes are never a team repair button; no authority from display.
- Existing authenticated deterministic recheck path supports this adapter using one current work/check generation token; stale or invalid inputs refuse, no browser-provided repair instructions or scope. Reuse bounded observation/admission and dedup; do not schedule a model from GET/refresh. Passive reads use existing durable projection, not Git/forge/checkpoint/provider probes or writes; malformed/stale/missing evidence remains explicit unavailable. Preserve existing open-review/health-audit views and authenticated gates.
- Test HTTP, JS/browser states and real persisted receipt projections, including mixed case and remote accepted/local blocked, before/after independent verification, stale/malformed/oversized evidence, concurrency and exact recheck authorization; assert no GET poll/write/provider/dispatch calls.
- Update War Room DESIGN.md and source-linked cascade-war-room-components, cascade-war-room-http-code, cascade-dashboard-code and corresponding DSL/contract, including actual routes, projection and rendering symbols; link root shared requirements, record a normal and refusal flow and concrete no-change reason for unaffected levels.

## Files likely touched
cascade/war_room/{review_routes.py,serialize.py,server.py,static/,DESIGN.md}, existing board/room projections and static stores, architecture/target-*/{model.dsl,views.dsl,workspace.contract.json}, tests/war_room.

## Test plan
Targeted HTTP and UI/Node/Playwright tests with existing installed browser; recheck authentication, bounded projections, passive refresh counts, regression existing open-review pane, source-contract validation.

## Out of scope
New scheduler, new operator write action, new repair authority, changing closure semantics, redesign of unrelated dashboard panels.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
