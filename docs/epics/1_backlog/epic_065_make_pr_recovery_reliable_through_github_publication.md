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
updated: '2026-12-23'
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

A second regression occurred on December 22, 2026, with the open stacked reviews [PR #352](https://github.com/vincentc-b/CascadeCode/pull/352) and [PR #354](https://github.com/vincentc-b/CascadeCode/pull/354) for Epic 067. Feature 2's original PR targeted Feature 1 and its required Recovery contract failed two tests. Feature 1's review registry pinned an earlier source head after a legitimate document relocation; its Epic target also had later local commits. The Epic Team requested generation-bound repair of both completed Features against their original open reviews. Both receipts remained waiting with `stale_target_head` and `refresh_review_observation`, without admitting a repair turn. The stacked review admission path compared the review target against the Epic checkout even though the actual target was a predecessor Feature. This left the red check and review head drift unrepairable through the requested owner path. The two failing cases in `tests/test_late_repair_convergence.py` were subsequently reproduced and fixed in an isolated checkout by committing the role skill fixtures before child worktrees were created. Both passed locally. Epic 066 owns the related downstream dispatch and harmless branch-divergence regression; this Epic owns original-review recovery and publication.

### Success criteria

1. **Reproduce and repair the PR #342 handoff.** Use isolated real Git and the production repair, rollup, review preparation and publication paths. Start with an open Feature PR, an advancing Epic target, a true semantic conflict and a completed, validated repair Task. Preserve the resolved result through any history shaping or lifecycle normalization. Preserve the original repair authority, the target ancestry or equivalent exact merge proof, accepted terminal history, all completed Task records, and unrelated paths. Independently prove the final candidate still merges into the intended target and publish the exact validated source to the same PR. Cover the failure where the Task is already delivered, the merge queue is empty, and the repair receipt still says delivery is pending. Resume the existing action without minting another Task or requiring operator Git work.
2. **Audit the production path from observation to verification.** Produce a coverage matrix by owner, failure class, stage, effective tool or service authority, proof, and remaining operator prerequisite. Trace Epic PRs into configured trunk, Feature PRs into their Epic, and supported stacked targets and retargets. Audit detection, routing, admission, provider/tool visibility, workspace ownership, validation, GitHub publication, and postcheck. Include real conflicts, target movement, red required checks including the project-mandated Recovery contract on an unprotected branch, test and workflow/configuration failures, runner or transport failures, missing/skipped/cancelled/pending checks, stale runs, GitHub permission or ruleset refusals, and already-merged reviews awaiting exact CI or lifecycle closeout. Verify which cases teams can repair and fix gaps in the supported paths. Classify unknown evidence, external waits and approval separately.
3. **Prove effective tools and permissions for both team types.** Exercise the ordinary Epic and Feature runtime with real role and tool admission, including retained owners with an open PR after their Task work completed. Show each accountable team can read scoped PR and check information, obtain bounded failure diagnostics, fetch the admitted refs, inspect and resolve conflicts, edit the owned paths, run project checks, commit the repair, and publish the original source branch. Audit provider sandbox behavior, tool registration and role gates, Git credential acquisition in the actual runtime, and GitHub repository, branch/ruleset and workflow-file permissions. Prefer existing scoped service operations where GitHub credentials are held by the supervisor. Prove an authorized push to a disposable GitHub review using the same credential and policy path as production. Use scripted forge integration tests for deterministic regressions. Distinguish missing tools, unavailable credentials and a denied push, and tell the owner or operator exactly what approval, permission or configuration is required.
4. **Keep routine checks deterministic and repair agency with the team.** Poll current heads and required-check evidence through the existing bounded supervision lane. Bind one durable actionable request to the owner, original PR, exact source/target and check-run evidence. Include the objective, reason, relevant paths or a sanitized diagnostic, and the allowed operation. Healthy, pending, approval-only, unknown and unchanged observations remain passive. Deduplicate across restart and concurrent ticks, rejoin a live action, and preserve finite budgets, backoff and single-writer authority. The owner can use its normal Git, validation and publication tools to address supported failures.
5. **Prove safe publication and close the verification loop.** Recheck scope, review generation, remote heads and acquired ownership immediately before publication. Use an exact lease on the authorized source branch and preserve the review URL, history, discussion and existing approvals. Exercise source or target movement, a competing writer, dirty or unavailable worktrees, failed final validation, denied writes, and restart after validation or after a successful push before the receipt is recorded. Recover the existing publication from independently observed GitHub evidence. Verify the PR has the exact new head, conflicts are clear and required checks on that head are green. After a human merge, preserve the separate accepted-merge, exact CI and intended-target checks. Show the accountable team, last check, current stage, and concrete next prerequisite in War Room. Use **User input needed** for a specific human decision or permission, with a link to review and respond.

   - **Recover an open stacked review against its actual target.** Reproduce the PR #352/#354 journey using real registered worktrees, the same direct Epic parent authority, an open Feature-to-Feature PR, a moved predecessor head, a local descendant of the observed remote source or target, and a material failed required check. Resolve and validate the original registered review route separately from the planning-parent ownership boundary, including intended-target changes after an authorized stack retarget. Reconcile the current forge observation, registry generation and clean local descendants using actual Git and content evidence. Preserve the original source/target observations, accepted history, scoped approval, repair identity and review authority. Permit a genuinely current, authorized repair to reach the owning Feature team even when legitimate local or published lifecycle commits advance the heads. Route material changes, unrelated divergence, dirty work, changed review identity and lost authorization to the appropriate recheck or decision. Do not treat refreshing an observation as permission to publish or rewrite approval receipts. When an unadmitted repair request becomes stale, refresh and reassess or supersede it through the existing generation-bound mechanism without competing writers or duplicate Tasks. Demonstrate that the owner can repair the failing checks, validate the exact source/target candidate, publish to the original PR and independently verify that exact head and its required checks. Verify repeat sweeps and restart, and that the review remains tied to the correct target throughout. Use the Feature 2 fixture failure or an equivalent real required-check regression in the isolated journey.

   - **Admit direct-parent conflict repair after Feature completion.** Reproduce [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366). All 13 Tasks were accepted and the Feature was canonically completed, but the managed Feature-to-Epic PR was conflicting and its required Recovery contract was absent. An ordinary team chat handoff returned an acceptance summary without a repair admission. The Epic parent then used `recover_feature`; repair generation 1 (`feature_repair:feat_067_004:ebed7d914a80e29b7d11cd77`) waited on `stale_target_head`, with no authority event or repair Task. Both clean owner checkouts were descendants of the remote review heads. The request used a descriptive reason and omitted the structured local-head observation required by the conflict admission path. Exercise this direct-parent request and the deterministic review-health route against the same original review. Ensure a generic recovery handoff reaches a concrete admission or a precise, actionable refusal, and that the parent can obtain the canonical conflict observation with both local and remote pins through its normal tools. Refresh or safely supersede an unexecuted request when an owned coordination commit advances a local pin, without duplicate Tasks, writers or reapproval of unchanged accepted work. Verify durable admission and owner wakeup, the actual scoped conflict repair, publication to the original PR and exact-head green required checks. Preserve accepted Task receipts, signatures, target-side documentation and the human merge gate. Epic 066 owns the underlying publication ancestry regression.

   - **Admit independent acceptance verification within an active repair.** Continue the PR #366 regression after generation 2 admits implementation Task `task_067_004_014`. The Feature's existing acceptance contract requires a separate independent UI verifier on the delivered candidate, with the UI skill available in both Task metadata and the worktree. The active repair marker requires `repair_request_id` in `_mint_repair_action`; `_mint_task` and `reserve_repair_child` bind that request to one immutable Task identity and specification. A subsequent verifier specification is refused by that reservation, and the Epic parent has no separate assignment tool. The Watchdog's accepted-merge postcheck cannot satisfy a pre-human-review product acceptance requirement. Reproduce those constraints through the actual owner tools and provide a supported, durable assignment for independent verification of the exact delivered candidate before publication or human review readiness as required by the Feature contract. Preserve the implementation reservation, role separation, skill admission, prior acceptance receipts and original review identity. Bind verifier evidence to the candidate, invalidate it when relevant bytes change, and resume after restart without duplicating implementation or verification work. Exercise both a successful verifier and an actionable failed acceptance check, routing any required correction to the accountable owner while keeping the human merge gate intact.

   - **Resume publication after early generation binding.** Continue PR #366 after the original review registry has bound generation 2 while Task 014 is still in flight. After the exact validated child merges, the poller must admit the guarded candidate publisher on that same generation; matching generation alone cannot establish publication. Exercise restart before publication, exact-source lease and validation, preservation of the prior generation link, and replay after candidate-proof persistence without another push. Preserve the separate verifier and human review requirements. The immediate runtime regression fix is tracked in [PR #370](https://github.com/vincentc-b/CascadeCode/pull/370).

   - **Recover an Epic review after a concurrent Epic merges.** Start two independently active Epics from a common trunk, with the second Epic's original Epic-to-trunk PR open when the first Epic merges a relevant conflicting change. Observe the advanced remote trunk through the production review path, refresh the generation-bound source/target evidence, and admit the remaining Epic owner to resolve the conflict in its owned branch. Preserve both Epics' intended outcomes, completed child deliveries, review URL and approval history. Publish the validated repaired head to its original PR, independently verify the exact target/head mergeability and required checks, then exercise verified merge and closeout. Include a clean trunk advancement as a control, target movement during validation, restart and competing writers. Require no operator shell intervention. Coordinate the integrated multi-Epic acceptance with [Epic 070](/docs/epics/1_backlog/epic_070_coordinate_concurrent_epics_and_reconcile_shared_project_cha.md).

6. **Make the audit reproducible.** Require the exact PR #342 regression, the stacked PR #352/#354 repair-admission regression, a Feature CI failure and an Epic merge conflict to pass from observation through a team-published original PR and independent verification, with no operator shell intervention. Prove zero model calls from passive polls, that stale green evidence fails to verify a new head, and that denied or stale authority preserves all work. Update the owning `DESIGN.md` files and assess affected C4 views across context, containers, components and native Code. Update the views that change, document the rationale for the others, and require both planning-role sign-offs against the current plan and architecture evidence.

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
