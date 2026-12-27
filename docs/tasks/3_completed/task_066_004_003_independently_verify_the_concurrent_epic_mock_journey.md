---
id: task_066_004_003
title: Independently verify the concurrent Epic mock journey
tier: task
status: completed
parent: feat_066_004
children: []
depends_on:
- task_066_004_001
- task_066_004_002
owners:
- swe
skills: []
parent_rev: a054e93399136d42d55bb379d76bb8507011e20f
created: '2026-12-26'
updated: '2026-12-26'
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
---
# Independently verify the concurrent Epic mock journey

## Parent Feature

[feat_066_004](../../features/2_active/feat_066_004.md)

## Depends on

- task_066_004_001
- task_066_004_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

After Tasks 001 and 002 deliver, independently test their candidate revision with disposable registered real-Git worktrees and production dispatch, managed review, branch update and closeout paths. Coordinate shared fixture/evidence with Epic 070 without changing its scope. Cover two active Epics plus independent work, accepted merge during active descendants, clean base movement, material interface/architecture change without textual conflict, genuine conflict and supported owner repair, later trunk advance, active writer, staged/unstaged/untracked bytes, restart, duplicate events and concurrent retries. Assert persisted and War Room blocker reason, owner and prerequisite, zero duplicate model calls/reviews/writes, one continuation, accepted history and canonical terminal board. Keep clean journey passing. Independently review Workspace, Watchdog and Boss designs and native Code views against delivered diff; validate source contracts, local render, context through Code Explore, Level up, deep link and pinned source. Report material findings to the implementation owner for correction before completion; do not patch their implementation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
