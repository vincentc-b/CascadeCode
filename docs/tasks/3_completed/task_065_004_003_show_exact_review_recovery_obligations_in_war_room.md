---
id: task_065_004_003
title: Show exact review recovery obligations in War Room
tier: task
status: completed
parent: feat_065_004
children: []
depends_on:
- task_065_004_002
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 846984d1da8f3d756786b1f17377e598c3e7feac
created: '2026-12-24'
updated: '2026-12-24'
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
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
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
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
---
# Show exact review recovery obligations in War Room

## Parent Feature

[feat_065_004](../../features/2_active/feat_065_004.md)

## Depends on

- task_065_004_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope
Operate surface for engineering operators coordinating original-review recovery. Reuse existing board, open-review list and Feature room detail, including cascade/war_room/static/open_reviews_pane.js::renderOpenReviewCard and static/war_room.js::appendAccountableReviewState, existing read-only HTTP/projection and operator-response routes, PRODUCT.md and cascade/war_room/UI-DESIGN.md. Use the upstream postcheck and closeout fields to show owner, original review URL, actual remaining operation and current stage, last evidence/freshness, waiting duration and concrete next prerequisite. Keep completed source status visible while publication or verification remains open. Preserve publication/restoration/lifecycle distinctions. Use User input needed only for a current concrete human decision/permission with supported response link. Exclude sensitive forge logs.
## Acceptance
Render publishing, verifying, completed, denied/unavailable, waiting and actionable user-input states in the existing Operate visuals. Exercise navigation from board/open review to original review and authorized decision links, keyboard focus and activation, semantic text without color alone, long identities, accessible wrapping and refresh at representative desktop (1280 px) and narrow (390 px) widths and supported themes. Use existing tokens/styles. Apply the assigned adapter, prove the actual skills metadata and staged context/inputs, attach rendered before/after evidence and report genuine unavailable browser or verified archive/engine prerequisites through the Feature. No downloads or new dependency installation.
## Architecture
Own cascade/war_room/DESIGN.md and cascade-dashboard-code for actual projection/HTTP/renderer changes. Show data flow from admitted durable evidence through read-only projection to UI, observable absence/stale/denied states and reload, with supported operator route as the only write boundary. Update shared overview only when its contract changes. Carry forward the Feature architecture verification contract.

## Skills

- skills/ui-design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
