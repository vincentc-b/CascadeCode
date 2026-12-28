---
id: task_061_003_003
title: Verify integrated validation and C4 reuse with cold warm evidence
tier: task
status: cancelled
parent: feat_061_003
children: []
depends_on:
- task_061_003_004
- task_061_003_005
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 83a7db2589bd4a5d6ae31ee5ef033134373d3ae4
created: '2026-12-27'
updated: '2026-12-28'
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
cancellation_reason: Feature requested replacement by task_061_003_007. Task attempt failed and has no new deliverable evidence to accept. The integrated C4 ready GET still performs full synchronous persisted-artifact verification and took 12.880 s, exceeding the War Room 10 s handler deadline; the real Chromium ready view and required context-to-Code navigation, Level up, deep-link, pinned source, keyboard/focus and 390/768/1440 state checks remain unverified. Feature Task 006 already owns the bounded serving repair; do not duplicate that implementation here. Resume independent browser verification against the exact integrated revision after Task 006 is accepted and merged, then report rendered evidence and dispositions. Preserve the focused measurement and test evidence from 799e1e0b.
cancelled_at: '2026-12-28T00:31:19.934174+00:00'
cancellation_request_id: task-review:task_061_003_007
cancellation_step: complete
---
# Verify integrated validation and C4 reuse with cold warm evidence

## Parent Feature

[feat_061_003](../../features/2_active/feat_061_003.md)

## Depends on

- task_061_003_004
- task_061_003_005

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal
Independently verify the integrated validation and C4 reuse candidate after both implementation Tasks land. This Task owns focused integration tests, measurement evidence and rendered C4 navigation review for the current delivered revision; it does not reimplement either cache.

## Dependencies
Wait for task_061_003_001 and task_061_003_002. Read their delivered revisions, receipts and final design/C4 changes before testing.

## Scope
Focused integration tests under `tests/task/`, `tests/workspace/` or a small cross-boundary test as warranted; bounded measurement artifact under an existing test/evidence location. Review `cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/DESIGN.md`, root `DESIGN.md`, the architecture model/views/contract and the integrated diff. UI verification is limited to the existing War Room C4 exploration and comparison surface; no visual redesign or UI implementation.

## Acceptance
- Exercise a valid warm Task check with zero validator invocations and changed-source/base/command/config/interpreter/dependency/environment/policy material with fresh execution or refusal. Exercise mandatory-fresh, failed/partial/interrupted, duplicate concurrent calls and restart. Confirm review validator, required CI and independent acceptance remain separate.
- Exercise C4 browsing, semantic comparison and publication for the same pinned closure, including concurrent join and restart; change closure/provenance/renderer/adapter/schema/settings. Corrupt a derived artifact and prove no ready hit. Check exact pinned source and view links.
- On the delivered candidate, verify the actual UI path from context → container → component → native Code, Level up, deep-link restoration and pinned source opening. Review ready, pending, empty, failed, corrupt and stale states in Operate mode with keyboard/focus at 390, 768 and 1440 px. Inspect existing `PRODUCT.md`, `cascade/war_room/UI-DESIGN.md` and relevant UI source; follow the scoped UI adapter and record loaded inputs, actual rendered evidence, severity/disposition and limitations. No source-only claim of rendered verification.
- Run source-contract validation and supported local C4 render; trace one normal and one failure/restart path through actual code and owning design. Flag stale source symbols, disconnected Code views or mismatched design facts. Record reviewed paths and concrete no-change reasons for unaffected levels.
- Report exact revision, command/environment/settings, cold/warm invocation counts, wall times, resource observations, sample sizes and any gaps. Keep measurements honest; do not claim the Epic-wide ten-pair or independent final acceptance from this Task alone.

## Skills

- skills/ui-design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
