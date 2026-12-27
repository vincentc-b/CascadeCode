---
id: task_061_001_005
title: Independently verify integrated timing and War Room evidence
tier: task
status: completed
parent: feat_061_001
children: []
depends_on:
- task_061_001_004
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 61d89448ae1743085e500d9c9a015a96c92f2b59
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
# Independently verify integrated timing and War Room evidence

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

- task_061_001_004

## Acceptance criteria

- Review the exact integrated revision after the War Room UI and Task 008 measurement are delivered. Reproduce the ten-scenario protocol, inspect raw matched-cohort evidence, bounded board reads and payloads, and independently check the short-clean full-delivery overhead calculation against <=5%. A fixture_only result or missing Task 008 delivery leaves the threshold unverified.
- Verify Task, Agent, Watchdog and War Room design/source contract consistency, native Code navigation, pinned source links, normal and failure/restart behavior, and warm render reuse.
- Exercise rendered War Room at 390, 768 and 1440px across required states, keyboard order and labels. Record actual revision, commands, screenshots or equivalent evidence, guidance limits and dispositions for material findings.

## Files likely touched

TBD.

## Implementation notes

After the UI implementation is delivered, independently review the exact integrated candidate revision. Reproduce the ten-scenario measurement protocol and inspect raw evidence and matched-cohort semantics, large-board read/payload cost and Task 008's matched short-clean full-delivery overhead receipts against the <=5% target. If Task 008 is not integrated at the candidate revision or its full-delivery runs are blocked, report the threshold unverified and do not use fixture_only timings as a substitute. Review Task/Agent/Watchdog/War Room designs and changed C4/source-contract bindings, normal and interrupted/retried persistence, context→container→component→Code navigation, Level up, deep-link restoration, pinned source opening and warm render reuse. Exercise actual rendered War Room at 390, 768 and 1440px with loading, empty, partial, error, stale, in-flight, retried and historical states plus keyboard/focus behavior. Apply skills/ui-design/SKILL.md independently; record guidance/input limits, material findings with dispositions, revision, commands and evidence. Do not claim final Epic improvement or real-provider acceptance. Request changes through Task review for material gaps.

## Skills

- skills/ui-design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
