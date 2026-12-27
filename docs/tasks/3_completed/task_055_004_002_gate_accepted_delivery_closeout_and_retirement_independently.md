---
id: task_055_004_002
title: Gate accepted delivery, closeout and retirement independently
tier: task
status: completed
parent: feat_055_004
children: []
depends_on:
- task_055_004_001
owners:
- swe
skills: []
parent_rev: 4ac3ecea6b79a19fd4f93a0a22fae89069ddde0c
created: '2026-11-29'
updated: '2026-11-30'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
---
# Gate accepted delivery, closeout and retirement independently

## Parent Feature

[feat_055_004](../../features/2_active/feat_055_004.md)

## Depends on

- task_055_004_001

## Acceptance criteria

- The original review, actual merged source/merge/first-parent/tree and target reachability are freshly proved; exact merge CI, authentic exact-revision approval and the accepted architecture tuple independently gate delivery.
- Missing or changed evidence yields a typed prerequisite without changing prior review, action or publication records. A superseded_unexecuted action clears only its active-repair obligation.
- Watchdog and Boss recheck the same gates on normal and terminal fast paths. Workspace proves safe descendant persistence, actual checkout/registration removal and surviving document/transcript ownership; interrupted replay is idempotent.
- The affected owning designs and native Code views agree with the final source, with verified source contract, local render where supported and documented normal, refusal and restart paths.

## Files likely touched

`cascade/watchdog/incident_postcheck.py`, `cascade/boss/rollup.py`, `cascade/workspace/integration_worktree.py`, their owning `DESIGN.md` files and affected C4 model/view/contract entries, according to the final diff.

## Implementation notes

# Scope
Connect the common external-source observation and optional unexecuted disposition to independent acceptance, Watchdog postcheck, Boss closeout, Feature delivery and Workspace retirement for original reviews #289-#291. Reuse exact-SHA CI, authentic approval and revision-pinned architecture publication/promotion. Do not infer acceptance from a terminal disposition or a merged PR alone.

# Acceptance
Acceptance requires fresh original review identity, actual merged source/merge SHA/first-parent/tree and target reachability, green exact merge CI under current policy, authentic exact-revision approval and accepted architecture tuple. Missing/red checks, unknown policy, stale approval, pending or changed architecture, mismatched owner/root or physical-history loss return typed prerequisites while retaining old evidence. A terminal superseded_unexecuted action is no longer an infinite active-repair blocker, but it never satisfies acceptance or product postcheck.

Watchdog and Boss terminal fast paths independently recheck these gates after restart and before closeout. Workspace retirement proves current canonical descendant closure, safe exact target, observed checkout and registration removal, retained branch and correct surviving document/transcript owner. Dirty/occupied/ambiguous owners or interrupted history proof refuse without destructive cleanup. Repeated calls coalesce; interrupted retirement resumes using existing stores and transcript move journal. No second scheduler, receipt ledger or CI workflow change.

# Design and checks
Update affected cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md, cascade/workspace/DESIGN.md and package/parent summaries against final code, including sequence/state diagrams for acceptance, replay and refusal. Reconcile cascade-watchdog-code, cascade-boss-code, cascade-workspace-code and cascade-diagram-review-code only where source symbols or relationships change; preserve integrated native Code navigation and declaration metadata. Focused tests cover green/refused CI, stale approval/architecture, postcheck failure, completed fast path, dirty/occupied retirement, interrupted retirement and preserved descendants/transcript ownership. Validate C4 source contract and local render where supported.

## Skills

_(none)_

## Test plan

Run focused existing review, Watchdog, Boss and Workspace tests for exact merge CI, stale approval/architecture, terminal fast path, postcheck refusal, interrupted retirement and descendant/transcript preservation. Validate the C4 source contract and a representative native Code navigation path if its relationships change.

## Out of scope

Future CI trigger work in PR #292, package-success demonstration #293, installation and a new scheduler or receipt ledger.
