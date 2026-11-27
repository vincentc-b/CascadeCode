---
id: feat_054_003
title: Verify merged revision CI and converge trunk through accountable recovery
tier: feature
status: backlog
parent: epic_054
children: []
depends_on:
- feat_054_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-27'
updated: '2026-11-27'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
approved_at: '2026-11-27T20:58:48.280361+00:00'
---
# Verify merged revision CI and converge trunk through accountable recovery

## Parent Epic

epic_054

## Scope

# Verify merged revision CI and converge trunk through accountable recovery

## Outcome
The operator can distinguish prospective validation, forge acceptance, exact merged-revision CI, local trunk synchronization, physical board availability and independent verified closure. A merge callback alone cannot close delivery or abandon a repair owner.

## Scope and owners
Consume feat_054_001 result receipts and feat_054_002 board/provenance gate in tracking.py, review.py, boss/epic_complete.py, workspace/branch_synchronization.py, integration_worktree.py and closeout.py. Reuse Watchdog review polling/postchecks, action/incident budgets, Feature repair admission and War Room persisted projections. No new scheduler, ledger, forge service or replacement owner lifecycle.

## Acceptance criteria
1. Fetch fresh remote target identity; observe exact accepted merge SHA and required CI/check-policy identity on that SHA through production GitHub/GitLab adapters (scripted transport in tests). A later green head or green source check is insufficient. Unknown policy, offline forge, incomplete check pagination or missing merge identity remains unavailable. For squash/rebase/stacked reviews prove supported current acceptance and content/lineage; never infer acceptance from ancestry alone.
2. Persist independent dimensions for prospective status, merged identity, post-merge CI pending/red/green/unknown, local/remote SHAs and sync result, board status, repair owner/prerequisite, verified closure. Reuse current review generations and action receipts. Interrupted observation/commit/notification resumes idempotently; late stale receipts cannot replace newer evidence.
3. Validate fresh remote candidate physical board before admitting trunk/new checkout. Automatically fast-forward only a clean eligible checked-out trunk through normal sync. Dirty/diverged/conflicting/wrong-branch checkout remains intact and gets bounded supported reconciliation/preview with current heads and exact owner prerequisite. Revalidate drift around mutation; never reset, overwrite, discard changes or force push. No trust in a stale remote-tracking ref.
4. Exact merge CI red/unavailable and synchronization/board failures prevent independently verified closure and unsafe retirement. Route fixable failures to an actionable current owner under existing budgets/authority. Completed/open-review work uses retained original review owner. A truly accepted/closed review uses supported corrective scope on current target with required approval, retaining original accepted history; never enqueue an unprocessable fix or reopen unchanged accepted work. Missing capability reports a concrete gate.
5. Poll only in the existing bounded producer lane; generation deduplication/backoff avoids repeated unchanged model turns and repeated validation. War Room GET/polling reads persisted bounded projections without Git/forge/lifecycle mutations. Normal and failure UI paths show exact revisions and actionable status.
6. End-to-end acceptance uses real temporary remotes/worktrees and production review/sync adapters. Reproduce all three incident cases: source green + changed-target boot failure, stale backlog/completed resurrection poisoning a new Epic, same-second equal-size source/cache false result. Prove intended red assertion, correct repair tree and fresh exact merged CI green; final local/remote trunk and board agree with no history loss or unintended checkout mutation.
7. Cover target movement during checks/sync, restart, offline forge, dirty/diverged main, split roots, duplicate delivery, stale review receipts, review-owner recovery and human-only approval gates. Keep focused checks bounded; integrate high-signal scenarios into the repository's existing Recovery contract selection rather than adding a parallel test framework.

## Design ownership
cascade/DESIGN.md owns shared review evidence; cascade/boss/DESIGN.md owns completion; cascade/workspace/DESIGN.md owns sync/provisioning; cascade/watchdog/DESIGN.md owns independent observation and generation/budget admission; cascade/feature/DESIGN.md owns repair admission; cascade/war_room/DESIGN.md owns read-only presentation. Root DESIGN.md summarizes links only. Update cascade-supervisor-components, cascade-team-components, cascade-war-room-components and cascade-boss-code, cascade-workspace-code, cascade-watchdog-code, cascade-feature-code, cascade-dashboard-code, cascade-war-room-http-code for actual collaborators. Add merged → checks/sync/board → verified or actionable-wait behavior diagrams, including interrupted persistence and owner recovery. No new external actor/container/data store; context/container labels need changes only if actual interfaces differ.

## Architecture and delivery acceptance
Feature planners must copy affected architecture updates into Task acceptance criteria, keep one owner per stable requirement/decision, and reconcile actual source and DESIGN.md at delivery. Update the authoritative architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json} through the existing revision-pinned workflow; do not rewrite accepted snapshots. Integrated native custom Code views must name cascade.codeComponent; nodes bind real sourcePath/sourceSymbol/parent and correct declaration kind. Validate source contract, local pinned render, context → containers → component → Code, Level up/deep link/source opening, stale renamed/deleted symbols, warm-cache reuse and render bounds. Record measured results and gaps. Diagrams describe implemented behavior, not delivery history. Tests use real temporary repositories/worktrees and production adapters with scripted forge transport; no live forge mutation is required. Preserve human approval, existing Task validation, incident-wide budgets and accepted review lineage. No installation authority is granted.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
