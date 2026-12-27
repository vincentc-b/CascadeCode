---
id: task_055_004_003
title: Verify integrated replay, refusal and architecture depth
tier: task
status: completed
parent: feat_055_004
children: []
depends_on:
- task_055_004_002
owners:
- swe
skills: []
parent_rev: 81c72376d7fd6a9b1606a12137b197c4f7df98e8
created: '2026-11-29'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Verify integrated replay, refusal and architecture depth

## Parent Feature

[feat_055_004](../../features/2_active/feat_055_004.md)

## Depends on

- task_055_004_002

## Acceptance criteria

- Isolated real Git repositories in colocated and split-root layouts exercise all three historical review shapes, including no repair action for Features 1/2 and an unadmitted generation-1 intent for Feature 3.
- Restart at each durable boundary and duplicate/concurrent replay leave immutable evidence intact, add no execution authority and resume only missing steps.
- The refusal matrix covers newer generations, present or unknown authority/execution evidence, wrong owner/pins/tree, missing or red exact merge CI, stale approval/architecture, lost history and unsafe retirement.
- Feature Lead and Architect reconcile final source with owning designs and all affected C4 levels, validate native Code navigation, source links, normal and failure flows, and record exact checks and gaps in closeout. Correct the Workspace DESIGN verification prose: worker activation uses a copied source tree, placeholder wheel bytes and test authority, so it is synthetic-fixture process coverage rather than an externally prepared installed-package demonstration; remove the unrelated transition-journal paragraph beneath remote-trunk synchronization.

## Files likely touched

Focused integration tests and affected `DESIGN.md`, C4 model, views and source contract files identified by the final implementation diff.

## Implementation notes

# Scope
Run integrated acceptance of the corrective path from original review observation through optional disposition, independent acceptance, architecture promotion, postcheck and actual retirement. Use isolated real Git repositories with colocated and split product/tracking roots. Do not mutate the live historical reviews while validating code.

# Matrix
Cover all three original #289-#291 review shapes; Features 1/2 have no repair request, Feature 3 has generation-1 never-admitted intent and review generation 0. Interrupt/restart after each durable boundary: disposition, source observation, review acceptance, architecture publication/promotion, postcheck and retirement. Exercise identical/concurrent replay, newer repair generation, authority/child/claim/budget/lease or execution present/unknown, foreign review, moved owner/pins, wrong first parent/tree, absent/red exact-merge CI, stale approval/architecture tuple, lost terminal history and dirty/occupied checkout. Prove refusal preserves old records and no replay synthesizes execution authority or duplicates events.

# Architecture acceptance
Feature Lead and Architect review the final diff against root DESIGN.md and cascade/{feature,epic,watchdog,boss,workspace}/DESIGN.md, including parent/child interfaces. Inventory cascade-landscape, cascade-context, cascade-containers, cascade-supervisor-components, cascade-team-components and affected native Code views. For unchanged levels, record diff-grounded reason in the work closeout. Validate source contract, supported local render, source/design links, Context -> Container -> Component -> Code, Level up, deep-link restoration and representative pinned source symbols. Trace one normal and one refusal/restart scenario against code. Fix stale symbols/declaration kinds and historical narration before recommending completion. In cascade/workspace/DESIGN.md, describe tests/workspace/test_worker_activation.py as synthetic-fixture process coverage with its package-verification limit, and reconcile the misplaced transition-journal paragraph under remote-trunk synchronization. Preserve the separately deferred/unverified #293 package demonstration in the work record, not as delivery history in DESIGN.md. Record design paths, checks, exact commands/results and gaps in the work record.

# Delivery
Use focused existing review, repair, Watchdog, Boss and Workspace tests. Keep test additions proportional and meaningful. PR #292 owns future CI triggers; this task does not claim historical merged-SHA checks from that workflow or authorize package installation.

## Skills

_(none)_

## Test plan

Run focused real-repository review, repair, Watchdog, Boss and Workspace journeys. Validate the C4 contract and supported render; inspect Context → Container → Component → Code, Level up, deep-link restoration and pinned source for representative changed nodes.

## Out of scope

Operational mutation of #289–#291, PR #292 future triggers, package-success demonstration #293 and dependency installation.
