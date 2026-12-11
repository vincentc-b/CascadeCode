---
id: task_063_001_003
title: Expose stored periodic review checks and authenticated deterministic recheck in War Room
tier: task
status: completed
parent: feat_063_001
children: []
depends_on:
- task_063_001_002
owners:
- swe
skills: []
parent_rev: 29b2101a2ce4d10ff91a78d728a9079caa11a55b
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
# Expose stored periodic review checks and authenticated deterministic recheck in War Room

## Parent Feature

[feat_063_001](../../features/2_active/feat_063_001.md)

## Depends on

- task_063_001_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Extend the existing open-review/board/room projection to display stored check identity and scope, accountable owner, observation time/freshness/next observation, effective policy/cadence and provenance, typed outcome and specific reason, evidence summary/link, dispatch/repair generation and independent restoration/verification status. Distinguish green, approval/pending/other passive waits, unavailable/stale and actionable failures; check restored is not accepted delivery. Missing/legacy/oversize evidence fails closed and does not hide required prerequisites.
- Reuse existing passive projection of bounded stored evidence: GET/refresh performs zero forge calls, Git probes, model calls or evidence mutation. Preserve existing detail caps/omitted counts, render text/diagnostics safely as untrusted and avoid secret disclosure; retain existing review health and health-audit controls/views.
- Add authenticated local-human POST explicit recheck via existing scoped deterministic supervisor entry (not direct provider dispatch, arbitrary query or a new audit lane); same policy, observation, claim, dedup and backoff gates as periodic check. Coalesce duplicate/concurrent requests, show truthful wait/refusal/acknowledgement and refresh stored evidence. Respect automation scheduling independently; recheck cannot bypass authorization or repair budgets.
- Tests prove passive GET/refresh counters for forge/Git/provider/write; explicit POST authentication, ownership/scope and duplicate recheck behavior, bounded rendering including malformed/legacy evidence, effective configured cadence and policy, green-but-awaiting-approval vs red/pending/unavailable, and preserved existing UI. Scripted transports only.
- Update cascade/war_room/DESIGN.md and affected package interface summary with local stable IDs and REQ-ROOT-CHECK-001/DEC-ROOT-CHECK-001 references, real HTTP/projection/UI symbol links, action/refresh and failure flow; no delivery history. Final Task updates C4 HTTP and dashboard Code views against implemented symbols.

## Files likely touched
cascade/review.py and existing stored projection readers, cascade/war_room/review_routes.py, serialization and static open_reviews_pane.js / existing related views and templates; targeted War Room Python and JS tests, owning designs.

## Test plan
Focused open-review, passive projection, authentication/recheck and existing health UI tests; exercise actual page behavior with existing browser tooling where relevant. Record call-count evidence, exact tests and remaining limits.

## Out of scope
New scheduler, duplicate registry, operator sync/self-health adapter, manual retry bypass, general UI redesign, installation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
