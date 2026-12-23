---
id: task_067_003_004
title: Independently verify advisory audit evidence and pinned Code navigation
tier: task
status: completed
parent: feat_067_003
children: []
depends_on:
- task_067_003_001
- task_067_003_002
- task_067_003_003
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a360d2cec7cfa14711e9eb9b7ca0bf35712f7fe3
created: '2026-12-22'
updated: '2026-12-22'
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
---
# Independently verify advisory audit evidence and pinned Code navigation

## Parent Feature

feat_067_003.

## Depends on

- task_067_003_001
- task_067_003_002
- task_067_003_003

## Acceptance criteria

- Independently reproduce the actual runner/context and browser evidence, validating artifact/source references, source inventory and freshness, fixture states/viewports, baseline comparisons and advisory dispositions.
- Exercise missing tool/context/browser, unsupported input, failed scan, bounded timeout/output, interruption/cleanup and fresh rerun with earlier evidence preserved and changed source detected. Record actual checks and gaps. Verify focused existing Workspace/War Room functional checks and review-publication safeguards.
- Reconcile cascade/workspace/DESIGN.md requirement and decision with implemented entry points, and update model.dsl, views.dsl and workspace.contract.json for native cascade-workspace-code (element.component.workspace). Include the actual significant runner declarations (planned run_ui_audit, main, select_sources and run_bounded_command), exact declaration kinds, checkout-relative sourcePath/sourceSymbol, semantic IDs, component ownership and real relationships to the visual context adapter. Verify the contract against source and render supported local views.
- Verify actual browser navigation from context to container to component to Code, Level up, deep-link restoration and opening representative pinned source. Exercise stale renamed/deleted source and changed ownership cases using current validators/browser tests. Check warm artifact reuse and render bounds, recording measured timing and unavailable checks.
- Trace normal and failure/restart paths against code. Review root, Workspace, Task and War Room DESIGN.md files and full C4 levels against delivered changes. Record concrete updates or unchanged reasons, source links, verification evidence and gaps in the work record.

## Files likely touched

Independent verification artifacts, cascade/workspace/DESIGN.md and the owning architecture model, view and source-contract files; affected design interfaces if necessary.

## Implementation notes

Preserve advisory finding policy and existing delivery authority. Send needed implementation corrections through the owning Feature recovery path. Use approved assigned UI skill, native pinned artifacts and actual rendered browser.

## Skills

- skills/ui-design/SKILL.md

## Test plan

Reproduce runner and fixture reports, perform the negative and rerun checks, run focused functional/publication safeguards, validate the architecture source contract and supported rendering, and verify real browser navigation, pinned links, failure/isolation behavior and measured warm reuse. Record results in independent evidence.

## Out of scope

Product runner/UI implementation, new dependencies, changes to delivery gates and later UI remediation.
