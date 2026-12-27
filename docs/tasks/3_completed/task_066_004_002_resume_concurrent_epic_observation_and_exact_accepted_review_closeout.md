---
id: task_066_004_002
title: Resume concurrent Epic observation and exact accepted review closeout
tier: task
status: completed
parent: feat_066_004
children: []
depends_on:
- task_066_004_001
owners:
- swe
skills: []
parent_rev: a054e93399136d42d55bb379d76bb8507011e20f
created: '2026-12-26'
updated: '2026-12-26'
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
---
# Resume concurrent Epic observation and exact accepted review closeout

## Parent Feature

[feat_066_004](../../features/2_active/feat_066_004.md)

## Depends on

- task_066_004_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Build on Task 001's guarded Workspace result. In Watchdog observation and Boss closeout, reobserve changed base, original review, exact accepted source/merge, fetched target, required merge-SHA CI, physical board and clean operator-trunk synchronization after a peer Epic lands and a later trunk advance occurs. Preserve accepted remote delivery while local checkout is blocked; route material conflict to the owning team and resume eligible clean or owner-repaired work once. Repeated unchanged sweeps and restart must not duplicate model turns, reviews, branch writes or completion. Preserve active writer and operator bytes. Reconcile cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md, cascade-watchdog-code, cascade-boss-code and source contracts with exact existing and new symbols; validate normal and failure/restart paths, source contract, local render and Code navigation. Keep War Room presentation unchanged unless needed; if changed, obtain scoped UI adapter assignment for implementation and separate rendered verification before UI work.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
