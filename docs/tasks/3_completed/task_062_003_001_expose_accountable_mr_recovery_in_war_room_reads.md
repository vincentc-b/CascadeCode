---
id: task_062_003_001
title: Expose accountable MR recovery in War Room reads
tier: task
status: completed
parent: feat_062_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 435c92689603b0919cde197c72975adf0bd3cf1b
created: '2026-12-09'
updated: '2026-12-09'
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
---
# Expose accountable MR recovery in War Room reads

## Parent Feature

[feat_062_003](../../features/2_active/feat_062_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Implement the Feature scope's shared persisted review/repair projection and board, room, and GET /api/open-reviews presentation. Show original MR URL and route, accountable Feature/Epic, source and target heads, typed conflict/passive wait, action ID and generation, admission/execution/verification, next prerequisite, and operator-local post-merge trunk-sync failure as a separate Epic dimension. Preserve CI/feedback and normal gates. GET and refresh must remain read-only and bounded; missing/stale evidence must fail closed. Add focused API/UI tests. Reconcile cascade/war_room/DESIGN.md and affected cascade/DESIGN.md or leaf designs, and source-linked Structurizr component/Code nodes, contracts and navigation. Record no-change reasons for context/containers if applicable.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
