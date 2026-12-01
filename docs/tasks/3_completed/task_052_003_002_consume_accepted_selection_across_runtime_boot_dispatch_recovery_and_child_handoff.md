---
id: task_052_003_002
title: Consume accepted selection across runtime boot, dispatch, recovery, and child handoff
tier: task
status: completed
parent: feat_052_003
children: []
depends_on:
- task_052_003_001
owners:
- swe
skills: []
parent_rev: dc0731a1ec448ecc8470ba90df77b3d4b840de66
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Consume accepted selection across runtime boot, dispatch, recovery, and child handoff

## Parent Feature

[feat_052_003](../../features/2_active/feat_052_003.md)

## Depends on

- task_052_003_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope

Migrate Epic, Feature, and Task runtime resolution to load the accepted activation selection from canonical documents/checkpoints and hand it through dispatch, recovery, fingerprints, restart, and descendant creation. Preserve role-specific model assignments, team-wide Flex semantics, provider readiness checks, and existing recovery authorization; no consumer may re-resolve from volatile defaults after acceptance.

## Acceptance criteria

- Epic, Feature, and Task boot paths resolve every role from the accepted selection and preserve the provider boundary.
- Dispatch, recovery, restart, and child handoff retain the accepted selection and its selection/inventory/config fingerprints.
- Missing, stale, or conflicting accepted selection fails closed with typed diagnostics and does not launch a provider.
- Descendant documents/checkpoints inherit the accepted selection without losing explicit role assignments or legacy compatibility.
- Focused tests cover normal boot, dispatch, recovery, restart, child handoff, fingerprint drift, and refusal/no-provider-launch behavior.
- Update owning current designs and source-linked implementation coverage for changed boot, graph, dispatch, recovery, model-resolution, and watchdog symbols; trace one normal and one failure/resume path.

## Likely ownership

cascade/epic/boot.py and graph/wiring, cascade/feature/boot.py and dispatch/recovery, cascade/task/boot.py and execution handoff, cascade/watchdog/model_resolve.py, cascade/watchdog/boot_model.py, and related tests. Keep activation persistence and War Room inventory/dialog work in predecessor or sibling scope.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
