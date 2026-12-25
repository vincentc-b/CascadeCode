---
id: task_052_001_003
title: Prove legacy compatibility and reconcile brief authoring design coverage
tier: task
status: completed
parent: feat_052_001
children: []
depends_on:
- task_052_001_002
owners:
- swe
skills: []
parent_rev: f4fabd8d9632b2d145b0ae0a67e8483ea28ad47b
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Prove legacy compatibility and reconcile brief authoring design coverage

## Parent Feature

[feat_052_001](../../features/2_active/feat_052_001.md)

## Depends on

- task_052_001_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Complete the feature-level compatibility and verification slice after the schema and authoring paths are implemented.

Scope:
- Exercise legacy documents containing concrete provider/model/reasoning selections through read, edit, and save paths without accidental migration or data loss.
- Verify new preference documents remain compatible with existing brief-stack consumers and do not leak concrete selection requirements into backlog authoring.
- Add only the focused integration/regression cases needed to cover normal authoring, malformed input refusal, legacy read/edit preservation, and restart/read-back behavior.
- Reconcile DESIGN.md ownership and source-linked coverage for the affected brief, board, and agent boundaries. Review root DESIGN.md statements that describe brief creation and remove stale claims; link real modules/symbols and record normal plus failure/read-back traces.
- Record the diagram-impact inventory for landscape, containers, components, integrated Code views, and supplementary behavior. The landscape remains unchanged only with a concrete rationale; assign unresolved architecture gaps rather than inventing model changes.

Acceptance criteria:
- Legacy and new documents are both demonstrably readable through their intended paths.
- Focused integration tests pass and cover the required compatibility/failure cases without live provider calls.
- Affected DESIGN.md files describe current behavior, have unique requirement/decision ownership, and contain resolving source links; no delivery-history attribution is added.
- Verification records the actual commands/results and any bounded unresolved gap, including whether Structurizr source-contract/navigation checks are applicable to this diff.
- No unrelated runtime activation or provider-selection work is included.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
