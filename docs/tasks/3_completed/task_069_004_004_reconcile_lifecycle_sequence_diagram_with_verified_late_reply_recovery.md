---
id: task_069_004_004
title: Reconcile lifecycle sequence diagram with verified late-reply recovery
tier: task
status: completed
parent: feat_069_004
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: bc9fa54250bac88927218196772b4f51fb80fa71
created: '2026-12-31'
updated: '2026-12-31'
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
---
# Reconcile lifecycle sequence diagram with verified late-reply recovery

## Parent Feature

[feat_069_004](../../features/2_active/feat_069_004.md)

## Depends on

None.

# Reconcile lifecycle sequence diagram

## Objective

Correct the existing scripted Feature delivery sequence in root DESIGN.md to match the accepted and integrated test `tests/lifecycle/test_approval_to_rollup_scenario.py::test_progressive_plan_during_delivery` at bcf996f4f, merged through ce51bcba9. Final integration review at e131b71aa found the diagram still releases first replies immediately after committing revised scope/design and checks second selections. The test now commits the design, refreshes both Design and C4 to the new pair, verifies recovery, releases obsolete replies last into the same mounted panels, verifies current content survives, then advances the document and reloads/retries.

## Scope

Documentation-only correction to that sequence in root DESIGN.md. Read the owning Feature and design skill. Keep durable prose current and omit delivery history. Do not change product code, tests, benchmark evidence, accepted snapshots or other teams' work. Preserve REQ-LIFECYCLE-009 and existing C4 source ownership. Review the affected delivery model/contract references; no new entry point or boundary is added, so record a concrete no-model-change reason in the work report.

## Acceptance and verification

Trace the normal and late-reply/reload flow against the final test, make the diagram agree with the actual order and Git changes, and verify referenced paths/symbols resolve. Retain existing successful browser and rollup evidence (both cases passed together in 43.41 s); no expensive benchmark/browser rerun is needed for this prose-only correction. Record files reviewed and limitations in the Task closeout, not DESIGN.md. Commit the focused documentation change for review.

## Skills

- skills/design/SKILL.md
