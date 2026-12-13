---
id: task_064_001_003
title: War Room request presentation and submission
tier: task
status: completed
parent: feat_064_001
children: []
depends_on:
- task_064_001_001
- task_064_001_002
owners:
- swe
skills: []
parent_rev: e0ded9e51c9fc72a2a1149e0fb25308dd3585a97
created: '2026-12-12'
updated: '2026-12-12'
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
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
---
# War Room request presentation and submission

## Parent Feature

[feat_064_001](../../features/2_active/feat_064_001_resume_stalled_planning_and_collect_operator_decisions.md)

## Depends on

- task_064_001_001
- task_064_001_002

## Acceptance criteria

on the normal local HTTP and browser surfaces, show the same request on card and detail, navigate by keyboard, confirm reading/reloading and an observation recheck never save answers or launch the owner, and submit an answer as an authenticated operator. Cover inactive owner, stale and conflicting answers, restart, duplicate and lost acknowledgement, and show request/outcome continuity plus one owner admission. Exercise an integrated exact-revision Manager sign-off scenario with Approve plan enabled and no child dispatch before explicit approval. Reuse the upstream real-board fixture or existing journey where possible.

Own cascade/war_room/DESIGN.md and cascade-war-room-http-code / cascade-dashboard-code, plus the cascade-war-room-components handoff where applicable. Anchor existing observation and card flow at team_delivery_views, renderTeamCheckCard and handle_post_review_recheck. Link the actual request projection/route, protected answer handler and card/detail entry points to their real sources in the native views. Reconcile the assigned owning DESIGN.md, native C4 nodes, and source contract against real implemented declarations. Use exact source paths/symbols, declaration kinds and component ownership. Record a normal and a failure or restart trace. Validate source contract and supported local render. Exercise context → container → component → Code, Level up, deep-link restoration and pinned source; cover stale/renamed symbols and ownership, and record bounded warm-navigation measurements and cache reuse. Keep accepted snapshots untouched. Record exact revision, checks, and any unresolved gaps in Task closeout.

## Files likely touched

`cascade/war_room/`, its owning design, HTTP and Dashboard Code views, and focused route/browser tests. Update the editable architecture model, views and source contract for the assigned scope.

## Implementation notes

Complete Epic criteria 2–4 at the operator surface. Use the stored Watchdog observation and Workspace decision contract. Show the classification, last meaningful progress and age, owed role or blocker, last action/outcome and next check. Surface User input needed on affected Epic or Feature cards and details. Review and respond opens the exact durable request for an inactive or active owner, showing objective, accountable owner, affected work, safe evidence or diff reference, decision, choices, consequences and recommendation where justified. Permit a choice or free text. Route only explicit answer submission through request-scoped human authentication and generation-fenced Workspace validation. Display durable save and queue/wait state through refresh and recovery after a lost response. Retain independent approval and other existing lifecycle gates.

## Skills

_(none)_

## Test plan

Run the normal-route and browser journey against stored observations and decision receipts, including explicit approval and restart.

## Out of scope

The observation scheduler, ledger writer and owner replay implementation.
