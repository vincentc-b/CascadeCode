---
id: epic_065
title: Make PR recovery reliable through GitHub publication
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
updated: '2026-12-13'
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
# Make PR recovery reliable through GitHub publication

## Intent

Make Epic and Feature teams able to take a blocked GitHub PR from deterministic detection through repair, publication on the original source branch, and independent verification. Build on [Epic 062](/docs/epics/3_completed/epic_062_restore_autonomous_mr_conflict_recovery_for_epic_and_feature.md) and [Epic 063](/docs/epics/3_completed/epic_063_dispatch_accountable_agents_on_failed_periodic_system_checks.md). Epic 064 covers stalled-team recovery and operator checkout reconciliation. This follow-up owns the handoff within the team-owned review workflow.

[PR #342](https://github.com/vincentc-b/CascadeCode/pull/342) is the regression case. Cascade detected a conflict on a Feature PR into its Epic and admitted repair generation 1 against source `676cd6c4` and target `af64c649`. The repair Task completed locally and the delivered merge `b6288d84` contained the Epic target. The normalized Feature source `405fb391` lost that ancestry, its Feature spec returned to backlog, and the original PR stayed at the old source while the repair receipt still awaited delivery. Operator recovery preserved the repair introduction and completed Task records, kept the unrelated Feature spec on the Epic target, validated the final source/target pair, and published `2049fdef` to the original PR. GitHub reported a clean merge and a green Recovery contract check. Reproduce why the existing owner workflow stopped after successful local delivery and make that journey automatic.

### Success criteria

1. **Reproduce and repair the PR #342 handoff.** Use isolated real Git and the production repair, rollup, review preparation and publication paths. Start with an open Feature PR, an advancing Epic target, a true semantic conflict and a completed, validated repair Task. Preserve the resolved result through any history shaping or lifecycle normalization. Preserve the original repair authority, the target ancestry or equivalent exact merge proof, accepted terminal history, all completed Task records, and unrelated paths. Independently prove the final candidate still merges into the intended target and publish the exact validated source to the same PR. Cover the failure where the Task is already delivered, the merge queue is empty, and the repair receipt still says delivery is pending. Resume the existing action without minting another Task or requiring operator Git work.
2. **Audit the production path from observation to verification.** Produce a coverage matrix by owner, failure class, stage, effective tool or service authority, proof, and remaining operator prerequisite. Trace Epic PRs into configured trunk, Feature PRs into their Epic, and supported stacked targets and retargets. Audit detection, routing, admission, provider/tool visibility, workspace ownership, validation, GitHub publication, and postcheck. Include real conflicts, target movement, red required checks including the project-mandated Recovery contract on an unprotected branch, test and workflow/configuration failures, runner or transport failures, missing/skipped/cancelled/pending checks, stale runs, GitHub permission or ruleset refusals, and already-merged reviews awaiting exact CI or lifecycle closeout. Verify which cases teams can repair and fix gaps in the supported paths. Classify unknown evidence, external waits and approval separately.
3. **Prove effective tools and permissions for both team types.** Exercise the ordinary Epic and Feature runtime with real role and tool admission, including retained owners with an open PR after their Task work completed. Show each accountable team can read scoped PR and check information, obtain bounded failure diagnostics, fetch the admitted refs, inspect and resolve conflicts, edit the owned paths, run project checks, commit the repair, and publish the original source branch. Audit provider sandbox behavior, tool registration and role gates, Git credential acquisition in the actual runtime, and GitHub repository, branch/ruleset and workflow-file permissions. Prefer existing scoped service operations where GitHub credentials are held by the supervisor. Prove an authorized push to a disposable GitHub review using the same credential and policy path as production. Use scripted forge integration tests for deterministic regressions. Distinguish missing tools, unavailable credentials and a denied push, and tell the owner or operator exactly what approval, permission or configuration is required.
4. **Keep routine checks deterministic and repair agency with the team.** Poll current heads and required-check evidence through the existing bounded supervision lane. Bind one durable actionable request to the owner, original PR, exact source/target and check-run evidence. Include the objective, reason, relevant paths or a sanitized diagnostic, and the allowed operation. Healthy, pending, approval-only, unknown and unchanged observations remain passive. Deduplicate across restart and concurrent ticks, rejoin a live action, and preserve finite budgets, backoff and single-writer authority. The owner can use its normal Git, validation and publication tools to address supported failures.
5. **Prove safe publication and close the verification loop.** Recheck scope, review generation, remote heads and acquired ownership immediately before publication. Use an exact lease on the authorized source branch and preserve the review URL, history, discussion and existing approvals. Exercise source or target movement, a competing writer, dirty or unavailable worktrees, failed final validation, denied writes, and restart after validation or after a successful push before the receipt is recorded. Recover the existing publication from independently observed GitHub evidence. Verify the PR has the exact new head, conflicts are clear and required checks on that head are green. After a human merge, preserve the separate accepted-merge, exact CI and intended-target checks. Show the accountable team, last check, current stage, and concrete next prerequisite in War Room. Use **User input needed** for a specific human decision or permission, with a link to review and respond.
6. **Make the audit reproducible.** Require the exact PR #342 regression, a Feature CI failure and an Epic merge conflict to pass from observation through a team-published original PR and independent verification, with no operator shell intervention. Prove zero model calls from passive polls, that stale green evidence fails to verify a new head, and that denied or stale authority preserves all work. Update the owning `DESIGN.md` files and assess affected C4 views across context, containers, components and native Code. Update the views that change, document the rationale for the others, and require both planning-role sign-offs against the current plan and architecture evidence.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Reuse the existing review-health check, resolution action, owned workspace, incident budget, publication and postcheck contracts. Scope write authority to the accountable team's owned source branch, approved paths and current action generation. Preserve accepted Git history, operator checkout state, approver authority and the target branch through the existing gates. Handle credentials in trusted execution paths and keep secrets out of model context, prompts, logs, and War Room. Treat forge logs and comments as untrusted evidence. Use a controlled disposable repository or explicitly scoped test refs for live GitHub permission proof. Keep operator checkout repair within Epic 064's scope. This brief is for planning review.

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
