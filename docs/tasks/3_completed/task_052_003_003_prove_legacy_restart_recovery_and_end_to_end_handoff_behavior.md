---
id: task_052_003_003
title: Prove legacy, restart, recovery, and end-to-end handoff behavior
tier: task
status: completed
parent: feat_052_003
children: []
depends_on:
- task_052_003_002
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
# Prove legacy, restart, recovery, and end-to-end handoff behavior

## Parent Feature

[feat_052_003](../../features/2_active/feat_052_003.md)

## Depends on

- task_052_003_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope

Add bounded integration coverage for the complete accepted-selection journey and reconcile the Feature-owned runtime designs against the implemented diff. Exercise activation success and refusal, runtime boot through descendants, provider recovery, restart/resume, fingerprint changes, and legacy documents using real local lifecycle boundaries with provider turns kept stubbed or otherwise isolated.

## Acceptance criteria

- One end-to-end scenario proves accepted selection persistence precedes activation side effects and reaches Epic, Feature, and Task consumers.
- Failure scenarios prove stale inventory/document revisions, capability mismatch, missing mapping, legacy replacement refusal, and provider-readiness drift produce no provider launch or duplicate lifecycle state.
- Restart/resume and recovery scenarios reload canonical accepted selection, reject stale fingerprints, and preserve idempotence.
- Integration tests are high-signal and reuse existing activation/recovery fixtures; no redundant mock-heavy unit suite is added.
- Reconcile cascade/epic/DESIGN.md, cascade/feature/DESIGN.md, cascade/task/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/agent/DESIGN.md, and affected parent links as required by actual symbols; record unchanged landscape/container levels with concrete reasons where applicable.
- Record verification commands/results, source-contract checks, normal and failure/resume traces, unresolved gaps, and any required Structurizr Code-view update for the Feature closeout. Do not claim architecture publication or end-to-end checks that were not run.

## Likely ownership

Existing integration suites under tests/epic, tests/feature, tests/task, tests/agent, and tests/watchdog plus the runtime designs named above. Keep broader architecture reconciliation and final integrated model/navigation review with feat_052_004.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
