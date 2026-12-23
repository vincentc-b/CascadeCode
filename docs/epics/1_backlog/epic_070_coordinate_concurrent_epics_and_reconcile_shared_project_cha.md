---
id: epic_070
title: Coordinate concurrent epics and reconcile shared project changes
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
created: '2026-12-22'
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
# Coordinate concurrent epics and reconcile shared project changes

## Intent
Make concurrent Epic teams able to plan and deliver compatible changes to the same project. Give the Epic Manager and Epic Architect current, scoped visibility of other active Epics, their proposed interfaces and affected components, and a durable way to coordinate before overlapping work is allocated. Keep independent work moving when another Epic changes or merges, with timely reconciliation of affected plans, branch bases and delivery evidence.

The motivating scenario is Epic 067 integrating Impeccable across agent teams and the War Room UI while Epic 068 changes approval interactions or Epic 069 changes plan and architecture browsing. Epic 067 also touches shared dispatch and architecture contracts relevant to Epics 065 and 066. The supervisor already supports independent Epic worktrees and a workspace-wide Task cap. Its flight report exposes committed changed paths to the War Room. Direct Epic-pair comparisons and planned overlap detection are missing. Epic document tools and team messaging are scoped to the owning Epic and its direct children. Existing branch-update and PR recovery paths provide a foundation for reacting to conflicts. Prove the normal concurrent lifecycle, including the case in which one Epic merges while the other is still executing, and close the coordination gaps before they become integration failures.

Build on [Epic 016](/docs/epics/3_completed/epic_016_branch_synchronization_and_actionable_merge_recovery.md) for branch updates, [Epic 062](/docs/epics/3_completed/epic_062_restore_autonomous_mr_conflict_recovery_for_epic_and_feature.md) for owner-led conflict repair, [Epic 065](/docs/epics/1_backlog/epic_065_make_pr_recovery_reliable_through_github_publication.md) for original-review recovery and publication, and [Epic 066](/docs/epics/1_backlog/epic_066_keep_cascade_moving_through_ordinary_git_changes.md) for ordinary Git reconciliation and evidence reuse. Coordinate implementation with those Epics and reuse their recovery capabilities. This Epic owns cross-Epic awareness, coordination and the integrated concurrent-Epic journey.

Epic 067 exposed a second coordination failure on December 22, 2026. After all seven Feature 004 Tasks completed, independent acceptance was held on three groups of existing test failures. The Epic team attempted to route the priority API and browser lifecycle fixture failures to `boss`, receiving `not found: boss`, and its request to the historical architecture test owner was refused by direct-parent/child communication scope. The team created GitHub issues #360–#362 assigned to the operator, with no reachable repair owner or corrective Feature, leaving Feature 004 active without its own review. Hardware-related reboots during execution are a possible contributing factor; establish whether recovery changes the failure rather than assuming causation. Epic 065 also required manual wakeups to refresh stale architecture evidence and complete both planning sign-offs. Reuse the stalled-handoff recovery implemented by Epic 064 and coordinate with Epic 061’s pre-dispatch evidence recovery.

### Success criteria
1. **Give Epic teams current project-wide planning context.** Through the normal Epic Manager and Architect tools, discover concurrently active Epics and read their canonical approved or proposed plans, Feature scopes, declared dependencies, affected components/interfaces, architecture changes and delivery status, with revision and freshness evidence. Include new activations, plan changes, open reviews and recent relevant merged work even when the viewing Epic's own checkout predates them. Expose focused summaries and bounded on-demand detail. Resolve live plans through the authoritative board and registered owners, including separate tracking repositories. Preserve scoped writes and existing planning, approval and dependency authority.
2. **Detect planned and actual overlap early.** Extend the existing flight and overlap mechanism to compare active Epic pairs, including descendant work and relevant committed changes against appropriate bases. Use declared scope and architecture/interface changes to discover meaningful intersections before implementation starts. Distinguish shared files or components that can safely evolve together from conflicts in ownership, acceptance criteria, interfaces or sequencing that need coordination. Handle shared lifecycle documentation, inherited changes and rename/move cases without swamping teams with incidental matches. Expose the evidence, affected Epics and current assessment in the War Room and through Epic team tools. Refresh when relevant plans or changes evolve, deduplicate equivalent observations across restart, and keep passive polling deterministic and bounded.
3. **Enable durable peer coordination.** Reuse the existing team communication and event mechanisms to let Epic teams send scoped requests and responses directly to other active Epic teams. Each team can inspect the other's proposal and agree on compatible interfaces, path/component ownership, sequencing, integration expectations and handoff criteria. Record decisions and unresolved questions in discoverable, revision-bound evidence linked to both Epics. Incorporate agreed changes into the owning plans and downstream Feature scopes using normal amendment and revalidation paths. Route incompatible requirements, material scope or architecture decisions and unresolved coordination to the existing operator decision flow. Preserve independent execution and avoid duplicate wakeups, automatic mutual blocking, deadlocks, and message loops. Verify that each team retains sole authority over its owned work.

   - **Recover unreachable and interrupted owner handoffs.** Reproduce the Epic 067 pre-review acceptance wait through normal planning and verification with a missing/unresponsive Boss or supervisor relay, a historical/completed owner and an unavailable peer owner. Resolve a valid supervisor recipient without requiring a synthetic `boss` work document or bypassing scoped team authority. Persist each actionable request with affected work, exact evidence, accountable routing outcome, acknowledgement, disposition, retry schedule and next prerequisite. Detect absent acknowledgements and failed routing, recover or reassign through the existing supervisor and owner mechanisms, and present an actionable decision only when human scope approval, authority or a genuine external prerequisite is required. If no reachable authorized owner exists, require the accountable Epic team to propose bounded in-scope repair or a corrective Feature for normal human approval rather than leaving an unowned issue and indefinitely active parent. Avoid circular prerequisites when the original Feature waits for the correction. Verify the repair and original acceptance gate independently, preserving prior successful deliveries, evidence and owner authority. Exercise uninterrupted operation and simulated host/worker restart before request persistence, after persistence before delivery, after acknowledgement before work admission, and after repair before disposition; prove durable resumption, deduplication, finite retries and one accountable writer without repeated paid turns or duplicate corrective work. Include a drained planning queue with a missing sign-off as a recovery control against Epic 064’s existing path. Link external issue tracking where useful without treating issue creation alone as successful internal routing.
4. **Reassess relevant work when another Epic advances or merges.** Observe the actual configured product trunk and authorized review heads with the existing supervisor mechanisms. When a peer Epic changes a relevant plan/interface or lands a verified merge, identify affected Epic, Feature and Task scopes and notify the accountable team with concrete evidence. Automatically reuse valid evidence for unrelated changes. At safe lifecycle boundaries, use guarded branch updates and the recovery paths from Epic 066 to reconcile the owned branch with the current trunk and propagate necessary parent-base changes to affected descendants, preserving active agent writes and accepted Task records. Request the smallest required plan, architecture, contract or test recheck for material changes. A true merge conflict reaches the owning team with the exact relevant refs, heads and paths. An outstanding Epic-to-trunk review is repaired and verified through Epic 065 against its actual current target, preserving its original identity. Avoid recurring stale-head waits, invalidating unrelated approvals, or delaying independent work. Surface any genuinely required user decision through the existing decision mechanisms.
5. **Prove the concurrent lifecycle end to end.** Use real registered Git worktrees and production dispatch, planning, coordination, branch update, review and verification paths for at least two overlapping Epics and an independent work scope. Demonstrate simultaneous planning and execution, peer plan discovery before overlapping work starts, a coordinated interface or sequencing decision, independent progress, and one Epic merging while the other has unfinished Features or Tasks. Cover a clean base advancement, a genuine conflicting change, a relevant interface/architecture change without a textual conflict, and an already-open Epic review whose target advances. Show that affected evidence is revalidated, the remaining Epic can recover and continue without operator shell intervention, and both intended outcomes and canonical lifecycle history survive on the final integrated trunk. Exercise an active writer, dirty checkout, changed peer plan, duplicate events, restart and concurrent retries. Demonstrate bounded passive work with zero model turns for unchanged observations, and verify that unresolved decisions affect only the work that depends on them.
6. **Make coordination visible and maintainable.** Show active Epic dependencies, material overlap or drift, the accountable team, current coordination decision and next recovery prerequisite in the existing War Room. Provide navigation to the relevant plans, evidence and reviews. Use existing scoped tools and decision records for ordinary agent and operator interaction. Verify normal agent-tool admission and browser behavior, including stale observations and resolved overlaps. Reconcile owning DESIGN.md files and affected integrated C4 views, including native Code views, using normal planning and closeout evidence.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints
Reuse the canonical board, registered worktrees, flight report, dependency checks, team queues, existing plan/amendment/approval evidence, branch synchronization, owner recovery and review verification contracts. Keep the supervisor responsible for deterministic observation and lifecycle admission, with Epic teams responsible for semantic coordination and repair. Preserve per-branch ownership, review identity, exact current-head validation, human approval boundaries, operator checkout bytes and successful delivery history. Use merges or other already-authorized existing reconciliation operations. Peer messages and read access convey information and requests without granting branch writes, approval or dispatch authority. Treat plan and message contents as untrusted data at tool boundaries. Keep messages, observations and Git comparisons bounded, idempotent and restart-safe. Preserve the configured Task cap and independent Epic execution; overlapping paths alone do not justify a global lock or new approval gate. Epic 065 owns reliable original-review repair and publication, and Epic 066 owns the underlying ordinary Git reconciliation and evidence reuse. This Epic integrates and validates those capabilities for cross-Epic work. This brief authorizes planning review.

Use Epic 064’s durable handoff, owner wake and operator decision mechanisms for acknowledgement and recovery, and align pre-dispatch evidence failures with Epic 061. Preserve the existing corrective-Feature approval boundary and independent postcheck. A restart or missing recipient must not turn an actionable internal acceptance obligation into an indefinite external wait.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-22 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
