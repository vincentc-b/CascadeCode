---
id: epic_066
title: Keep Cascade moving through ordinary Git changes
tier: epic
status: backlog
parent: null
children: []
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-13'
updated: '2026-12-22'
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: true
---
# Keep Cascade moving through ordinary Git changes

## Intent

Operators and teammates routinely commit, pull, merge, rebase, and edit files with their own Git tools. Cascade should reconcile that activity, preserve work, and keep eligible Tasks moving. Simplify the evidence checks that turn harmless repository changes into work stoppages. Keep exact commits available for audit and use the relevant content, scope, and authority to decide whether prior evidence still applies.

The regression is `task_064_002_002`. Its prerequisite Task merged, but the parent Feature's temporary blocked status and recovery produced a new commit for a byte-identical plan. Task dispatch returned `architecture_proposal_stale`. Refreshing the planning evidence also required the Architect to reconcile a source inventory digest. Reproduce and eliminate that unnecessary path before broadening the changes.

On December 22, 2026, Feature 3 of Epic 067 could not dispatch despite both declared predecessor Features being completed and its approval and dependency evidence being current. Feature 2 had been created from Feature 1 at `406f9e32`. Cascade then relocated Feature 2's document on Feature 1 in `2a3ad775`; Feature 2 carried the relocated document in its own checkout but lacked that later ancestor. The stacked dispatcher returned `unsupported_topology` because neither current predecessor head contained the other. An operator proved that merging `2a3ad775` into the completed Feature 2 changed no file contents, invoked the standard branch-update action, and directed the Epic Team to retry the guarded recovery. The resulting merge `07a27470` restored ancestry and Feature 3 dispatched on the next sweep. Cascade then made another document-relocation commit `685a3b27` on Feature 1 while activating Feature 3, so the same condition can recur for later Features. Epic 065 covers the separate open-review repair and publication failure observed on PRs #352 and #354.

### Success criteria

1. **Keep valid evidence through ordinary Git activity.** Reproduce the Task 002 incident using real Git and the production dispatch path. The next Task starts after its prerequisite merges and the Feature returns to active, using the existing reviewed evidence. Cover a status-only update, an unrelated commit, pull or merge, and an equivalent rebase or cherry-pick. Exercise operator and teammate changes made outside Cascade, including changes on the configured trunk and a team branch. Existing evidence remains usable across restart.
2. **Check the inputs that matter.** Inventory the evidence checks that can stop planning, dispatch, integration, and closeout. Reuse one comparison wherever those paths verify the same inputs. Track plan substance and the affected architecture, source, tests, and scope as appropriate to each decision. Preserve the original commit and review provenance. Changes to acceptance criteria, required checks, relevant source or architecture, ownership, or approval scope trigger the corresponding revalidation. Prove both harmless and material cases with real Git and existing evidence records.
3. **Reconcile legitimate work done outside Cascade.** Refresh against the configured trunk and owned branches, recognize already-landed work through existing verification, and automatically resume when a deterministic comparison shows the work still qualifies. Preserve unrelated commits and staged, unstaged, and untracked work. Keep concurrent writes safe and recognition idempotent across retries and restart. When relevant inputs change, automatically request the smallest necessary recheck from the owning team. Continue independent work while a conflict or operator decision is pending.

   - **Reconcile Cascade-managed stacked branch divergence before dependent dispatch.** Reproduce the Epic 067 three-Feature sequence using normal stacked activation, Feature document relocation, completed predecessor delivery with open reviews, and multiple direct dependencies within the same stack. Include a later Feature activation that advances an earlier predecessor with another managed lifecycle commit. Prove that dispatch obtains a current covering base containing all required predecessor work, through the existing guarded branch-update and recovery paths when the branches diverge. Where the difference is only a legitimate lifecycle document relocation, reuse equivalent evidence or automatically reconcile the safe ancestry change with the accountable owner; validate the resulting tree, exact scope, canonical board state, branch identity and review constraints before admitting the original waiting Feature. Preserve both predecessor histories and the canonical relocated document, successful Task records, unrelated user changes and the published PR identities. Preserve target evidence through history shaping and any subsequent branch creation. Do not drop dependency declarations or select an unproved base. Genuinely divergent product changes, conflicts, an active writer, dirty work, or unavailable authority require the corresponding scoped reconciliation and revalidation. Persist and route `unsupported_topology` with affected predecessor heads and the next recovery prerequisite; avoid unchanged refused dispatch retries and duplicate provider turns. Once the covering base is proven, the next eligible sweep starts the waiting Feature exactly once, including after restart and concurrent retry. Require the operator-intervention-free end-to-end regression alongside the ordinary external Git-change scenarios.

   - **Reconcile a running Epic after another Epic merges.** With two registered active Epic worktrees and unfinished Feature/Task work in the remaining Epic, land the first Epic through the normal verified review path. Observe the actual configured product trunk and determine which owned scopes and evidence are affected. Prove that harmless trunk movement preserves approvals and permits eligible dispatch, while materially changed source, interfaces or architecture trigger only the relevant revalidation. Use existing guarded branch updates to reconcile the remaining Epic and affected descendant bases at safe boundaries; preserve active writers, staged/unstaged/untracked work, accepted deliveries and canonical board state. Route genuine conflicts to the accountable team with actionable evidence and resume the original waiting work after verification, leaving independent work eligible. Exercise restart, repeat sweeps, concurrent writes and a later target advancement. Require operator-intervention-free convergence for supported clean and conflict-repair scenarios. Epic 065 owns publication of an affected open review. Coordinate the integrated multi-Epic acceptance with [Epic 070](/docs/epics/1_backlog/epic_070_coordinate_concurrent_epics_and_reconcile_shared_project_cha.md).

4. **Make real blockers actionable.** War Room and team tools show what changed, the affected Task or delivery action, whose action is needed, and the next step. An unchanged poll or routine Git update triggers zero model calls. The end-to-end tests cover harmless external work, a material scope change, a genuine merge conflict, an outside merge already satisfying delivery, an interrupted reconciliation, and concurrent operator edits. Use both the live Task and Feature dispatch paths and the review or closeout path, with assertions on stored evidence and War Room state.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Build on Epic 064's operator checkout preservation and recovery and Epic 065's original PR publication and verification. Reuse existing Git inspection, ownership, reconciliation, review, and recovery paths. Keep human approvals, branch authority, required checks, and exact-head validation at actions that publish, merge, or mutate an operator checkout. Preserve operator bytes and use the existing decision flow when intent or write authority is ambiguous. Provide compatibility for active work and stored evidence. Update the owning design records and affected C4 views. This brief authorizes planning review.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-13 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
