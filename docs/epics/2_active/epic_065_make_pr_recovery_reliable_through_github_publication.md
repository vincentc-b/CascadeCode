---
id: epic_065
title: Make PR recovery reliable through GitHub publication
tier: epic
status: active
parent: null
children:
- feat_065_001
- feat_065_002
- feat_065_003
- feat_065_004
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-13'
updated: '2026-12-24'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.1-sol
  epic_architect: gpt-5.6-sol
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  epic_manager: medium
  epic_architect: high
  feature_lead: medium
  feature_architect: medium
  swe: medium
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
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
plan_approved_at: '2026-12-23T15:29:06.625254+00:00'
---
# Make PR recovery reliable through GitHub publication

## Intent

Make Epic and Feature teams able to take a blocked GitHub PR from deterministic detection through repair, publication on the original source branch, and independent verification. Build on [Epic 062](/docs/epics/3_completed/epic_062_restore_autonomous_mr_conflict_recovery_for_epic_and_feature.md) and [Epic 063](/docs/epics/3_completed/epic_063_dispatch_accountable_agents_on_failed_periodic_system_checks.md). Epic 064 covers stalled-team recovery and operator checkout reconciliation. This follow-up owns the handoff within the team-owned review workflow.

[PR #342](https://github.com/vincentc-b/CascadeCode/pull/342) is the regression case. Cascade detected a conflict on a Feature PR into its Epic and admitted repair generation 1 against source `676cd6c4` and target `af64c649`. The repair Task completed locally and the delivered merge `b6288d84` contained the Epic target. The normalized Feature source `405fb391` lost that ancestry, its Feature spec returned to backlog, and the original PR stayed at the old source while the repair receipt still awaited delivery. Operator recovery preserved the repair introduction and completed Task records, kept the unrelated Feature spec on the Epic target, validated the final source/target pair, and published `2049fdef` to the original PR. GitHub reported a clean merge and a green Recovery contract check. Reproduce why the existing owner workflow stopped after successful local delivery and make that journey automatic.

A second regression occurred on December 22, 2026, with the open stacked reviews [PR #352](https://github.com/vincentc-b/CascadeCode/pull/352) and [PR #354](https://github.com/vincentc-b/CascadeCode/pull/354) for Epic 067. Feature 2's original PR targeted Feature 1 and its required Recovery contract failed two tests. Feature 1's review registry pinned an earlier source head after a legitimate document relocation; its Epic target also had later local commits. The Epic Team requested generation-bound repair of both completed Features against their original open reviews. Both receipts remained waiting with `stale_target_head` and `refresh_review_observation`, without admitting a repair turn. The stacked review admission path compared the review target against the Epic checkout even though the actual target was a predecessor Feature. This left the red check and review head drift unrepairable through the requested owner path. The two failing cases in `tests/test_late_repair_convergence.py` were subsequently reproduced and fixed in an isolated checkout by committing the role skill fixtures before child worktrees were created. Both passed locally. Epic 066 owns the related downstream dispatch and harmless branch-divergence regression; this Epic owns original-review recovery and publication.

The completed [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366) incident on December 23, 2026 illustrates the elapsed cost of ordinary conflict recovery. The conflict was recorded at 03:33 UTC, the authorized repair Task 014 started at 03:56, its initial supervised validation passed at 04:11, and integration completed at 04:23. The repaired PR head was published at 04:48, approximately 75 minutes after detection, then merged at 04:49. Both source and accepted-merge Recovery contract checks passed. Recovery required a separate Task lifecycle, repeated same-head validation, team handoffs and corrections to the publication and verifier-admission mechanisms. Independent UI verification was still outstanding at merge time. The desired process admits the smallest sufficient repair action while preserving the independent acceptance obligations for material product changes. Coordinate the streamlined acceptance model with [Epic 061](/docs/epics/1_backlog/epic_061_task_execution_and_delivery_performance_improvements.md) as amended by [PR #369](https://github.com/vincentc-b/CascadeCode/pull/369).

At 19:02–19:03 UTC on December 22, the Epic 067 monitor reported three green, mergeable original reviews whose forge source heads matched registered local Feature refs: #352 `58954e0a` → `epic/epic_067` `33128b34`; #354 `53711385` → `feat/feat_067_001` `58954e0a`; #357 `e2c4dc09` → `feat/feat_067_002` `53711385`. Registry source pins remained `147144e1`, `3c22689a`, `4fb37727`. Guarded `POST /api/open-reviews/recheck` returned HTTP 200 with `waiting/review_evidence_persistence_failed/evidence_unavailable` for all three. Original Feature 1/2 repair actions remained generation 1, awaiting `refresh_review_observation/stale_target_head`, with no claim or repair Task. This is reported production evidence, not an independently repeated live check.

Feature 1 owns this additional original-review evidence-reconciliation regression within its existing scope. Reproduce it in isolation; do not change Epic 067 worktrees or interrupt its active Feature 4. Preserve original repair identity and observations, prove legitimate published descendants with Git/content evidence, retain approval boundaries, and independently verify checks on the reconciled candidate. Green current checks must never certify old registry identities.

### Success criteria

1. **Reproduce and repair the PR #342 handoff.** Use isolated real Git and the production repair, rollup, review preparation and publication paths. Start with an open Feature PR, an advancing Epic target, a true semantic conflict and a completed, validated repair Task. Preserve the resolved result through any history shaping or lifecycle normalization. Preserve the original repair authority, the target ancestry or equivalent exact merge proof, accepted terminal history, all completed Task records, and unrelated paths. Independently prove the final candidate still merges into the intended target and publish the exact validated source to the same PR. Cover the failure where the Task is already delivered, the merge queue is empty, and the repair receipt still says delivery is pending. Resume the existing action without minting another Task or requiring operator Git work.
2. **Audit the production path from observation to verification.** Produce a coverage matrix by owner, failure class, stage, effective tool or service authority, proof, and remaining operator prerequisite. Trace Epic PRs into configured trunk, Feature PRs into their Epic, and supported stacked targets and retargets. Audit detection, routing, admission, provider/tool visibility, workspace ownership, validation, GitHub publication, and postcheck. Include real conflicts, target movement, red required checks including the project-mandated Recovery contract on an unprotected branch, test and workflow/configuration failures, runner or transport failures, missing/skipped/cancelled/pending checks, stale runs, GitHub permission or ruleset refusals, and already-merged reviews awaiting exact CI or lifecycle closeout. Verify which cases teams can repair and fix gaps in the supported paths. Classify unknown evidence, external waits and approval separately.
3. **Prove effective tools and permissions for both team types.** Exercise the ordinary Epic and Feature runtime with real role and tool admission, including retained owners with an open PR after their Task work completed. Show each accountable team can read scoped PR and check information, obtain bounded failure diagnostics, fetch the admitted refs, inspect and resolve conflicts, edit the owned paths, run project checks, commit the repair, and publish the original source branch. Audit provider sandbox behavior, tool registration and role gates, Git credential acquisition in the actual runtime, and GitHub repository, branch/ruleset and workflow-file permissions. Prefer existing scoped service operations where GitHub credentials are held by the supervisor. Prove an authorized push to a disposable GitHub review using the same credential and policy path as production. Use scripted forge integration tests for deterministic regressions. Distinguish missing tools, unavailable credentials and a denied push, and tell the owner or operator exactly what approval, permission or configuration is required.
4. **Keep routine checks deterministic and repair agency with the team.** Poll current heads and required-check evidence through the existing bounded supervision lane. Bind one durable actionable request to the owner, original PR, exact source/target and check-run evidence. Include the objective, reason, relevant paths or a sanitized diagnostic, and the allowed operation. Healthy, pending, approval-only, unknown and unchanged observations remain passive. Deduplicate across restart and concurrent ticks, rejoin a live action, and preserve finite budgets, backoff and single-writer authority. The owner can use its normal Git, validation and publication tools to address supported failures.
   - **Classify review reconciliation by the required change.** Use the actual Git source/target/base, conflict paths, owned scope and acceptance obligations to select the smallest authorized path. For compatible branch advancement and mechanically provable reconciliation, use the existing guarded branch action with deterministic merge and exact evidence, requiring zero model turns, Task creation or renewed planning approval. Mechanical handling must establish the intended content and preserve both sides' legitimate changes through an ordinary clean merge or explicit, proven equivalence under existing ownership rules. Ambiguous conflict choices require an accountable owner. For a bounded semantic conflict within approved scope, let the existing Epic or Feature owner resolve the conflict through one durable review repair action in an isolated or otherwise exclusively owned checkout. Capture the resolved diff, relevant acceptance evidence and exact prospective merge result within that action, and publish through the existing scoped publisher. The standard path should not require reopening the completed Feature plan, minting a repair Task, running an additional Task merge lifecycle or allocating a separate verifier Task solely to reconcile branches. Use an ordinary implementation Task and appropriate independent review where the change requires substantial new work or approved risk-based policy requires separate execution. Material scope or authority changes use the normal approval mechanism. Retain the existing supported Task-shaped repair and verifier routes for those cases.
   - **Advance repair directly from verified evidence.** Keep the same review identity and repair generation from the actionable observation through the exact candidate, scoped independent Feature/Epic review when material acceptance evidence changes, leased publication and postcheck. Reuse prior accepted scope and evidence with unchanged relevant inputs. Bind meaningful changes to the candidate and apply the Feature-level review model in Epic 061. Previously accepted verification may be reused when the material inputs it covers are proven equivalent; explicitly required independent acceptance must be demonstrated before human review readiness. Keep required forge CI and human approval/merge gates. After a successful stage, use its durable receipt to admit the next eligible stage at the next safe supervisor sweep. Avoid repeated planning, status-only team turns, unnecessary full validation reruns and waits for unrelated backlog work. A completed child or repair candidate must be projected as completed at its own boundary even when publication or independent verification is still pending. Show the actual remaining operation, accountable owner, elapsed waiting time and any external prerequisite. Rejoin existing claims after restart or competing observations; a genuine refusal must produce actionable evidence without resetting the original recovery or retry budget.

5. **Prove safe publication and close the verification loop.** Recheck scope, review generation, remote heads and acquired ownership immediately before publication. Use an exact lease on the authorized source branch and preserve the review URL, history, discussion and existing approvals. Exercise source or target movement, a competing writer, dirty or unavailable worktrees, failed final validation, denied writes, and restart after validation or after a successful push before the receipt is recorded. Recover the existing publication from independently observed GitHub evidence. Verify the PR has the exact new head, conflicts are clear and required checks on that head are green. After a human merge, preserve the separate accepted-merge, exact CI and intended-target checks. Show the accountable team, last check, current stage, and concrete next prerequisite in War Room. Use **User input needed** for a specific human decision or permission, with a link to review and respond.

   - **Recover an open stacked review against its actual target.** Reproduce the PR #352/#354 journey using real registered worktrees, the same direct Epic parent authority, an open Feature-to-Feature PR, a moved predecessor head, a local descendant of the observed remote source or target, and a material failed required check. Resolve and validate the original registered review route separately from the planning-parent ownership boundary, including intended-target changes after an authorized stack retarget. Reconcile the current forge observation, registry generation and clean local descendants using actual Git and content evidence. Preserve the original source/target observations, accepted history, scoped approval, repair identity and review authority. Permit a genuinely current, authorized repair to reach the owning Feature team even when legitimate local or published lifecycle commits advance the heads. Route material changes, unrelated divergence, dirty work, changed review identity and lost authorization to the appropriate recheck or decision. Do not treat refreshing an observation as permission to publish or rewrite approval receipts. When an unadmitted repair request becomes stale, refresh and reassess or supersede it through the existing generation-bound mechanism without competing writers or duplicate Tasks. Demonstrate that the owner can repair the failing checks, validate the exact source/target candidate, publish to the original PR and independently verify that exact head and its required checks. Verify repeat sweeps and restart, and that the review remains tied to the correct target throughout. Use the Feature 2 fixture failure or an equivalent real required-check regression in the isolated journey.

   - **Admit direct-parent conflict repair after Feature completion.** Reproduce [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366). All 13 Tasks were accepted and the Feature was canonically completed, but the managed Feature-to-Epic PR was conflicting and its required Recovery contract was absent. An ordinary team chat handoff returned an acceptance summary without a repair admission. The Epic parent then used `recover_feature`; repair generation 1 (`feature_repair:feat_067_004:ebed7d914a80e29b7d11cd77`) waited on `stale_target_head`, with no authority event or repair Task. Both clean owner checkouts were descendants of the remote review heads. The request used a descriptive reason and omitted the structured local-head observation required by the conflict admission path. Exercise this direct-parent request and the deterministic review-health route against the same original review. Ensure a generic recovery handoff reaches a concrete admission or a precise, actionable refusal, and that the parent can obtain the canonical conflict observation with both local and remote pins through its normal tools. Refresh or safely supersede an unexecuted request when an owned coordination commit advances a local pin, without duplicate Tasks, writers or reapproval of unchanged accepted work. Verify durable admission and owner wakeup, the actual scoped conflict repair, publication to the original PR and exact-head green required checks. Preserve accepted Task receipts, signatures, target-side documentation and the human merge gate. Epic 066 owns the underlying publication ancestry regression.

   - **Admit independent acceptance verification within an active repair.** Continue the PR #366 regression after generation 2 admits implementation Task `task_067_004_014`. The Feature's existing acceptance contract requires a separate independent UI verifier on the delivered candidate, with the UI skill available in both Task metadata and the worktree. The active repair marker requires `repair_request_id` in `_mint_repair_action`; `_mint_task` and `reserve_repair_child` bind that request to one immutable Task identity and specification. A subsequent verifier specification is refused by that reservation, and the Epic parent has no separate assignment tool. The Watchdog's accepted-merge postcheck cannot satisfy a pre-human-review product acceptance requirement. Reproduce those constraints through the actual owner tools and provide a supported, durable assignment for independent verification of the exact delivered candidate before publication or human review readiness as required by the Feature contract. Preserve the implementation reservation, role separation, skill admission, prior acceptance receipts and original review identity. Bind verifier evidence to the candidate, invalidate it when relevant bytes change, and resume after restart without duplicating implementation or verification work. Exercise both a successful verifier and an actionable failed acceptance check, routing any required correction to the accountable owner while keeping the human merge gate intact.

   - **Resume publication after early generation binding.** Continue PR #366 after the original review registry has bound generation 2 while Task 014 is still in flight. After the exact validated child merges, the poller must admit the guarded candidate publisher on that same generation; matching generation alone cannot establish publication. Exercise restart before publication, exact-source lease and validation, preservation of the prior generation link, and replay after candidate-proof persistence without another push. Preserve the separate verifier and human review requirements. The immediate runtime regression fix is tracked in [PR #370](https://github.com/vincentc-b/CascadeCode/pull/370).

   - **Recover an Epic review after a concurrent Epic merges.** Start two independently active Epics from a common trunk, with the second Epic's original Epic-to-trunk PR open when the first Epic merges a relevant conflicting change. Observe the advanced remote trunk through the production review path, refresh the generation-bound source/target evidence, and admit the remaining Epic owner to resolve the conflict in its owned branch. Preserve both Epics' intended outcomes, completed child deliveries, review URL and approval history. Publish the validated repaired head to its original PR, independently verify the exact target/head mergeability and required checks, then exercise verified merge and closeout. Include a clean trunk advancement as a control, target movement during validation, restart and competing writers. Require no operator shell intervention. Coordinate the integrated multi-Epic acceptance with [Epic 070](/docs/epics/1_backlog/epic_070_coordinate_concurrent_epics_and_reconcile_shared_project_cha.md).

   - **Reconcile accepted child reviews automatically at Epic closeout.** Continue the Epic 067 regression after all four Features' managed reviews have merged into `epic/epic_067`. PRs [#352](https://github.com/vincentc-b/CascadeCode/pull/352), [#354](https://github.com/vincentc-b/CascadeCode/pull/354), [#357](https://github.com/vincentc-b/CascadeCode/pull/357) and [#366](https://github.com/vincentc-b/CascadeCode/pull/366) have green source and accepted-merge CI; the accepted merges `8c943ef54`, `9d486e66b`, `85dbb1ace` and `adbf14b33` are reachable from the local and remote intended Epic branch. Feature 004's review was recorded as closed and accepted while its repair generation still projected `delivery_pending`; the supported independent postcheck subsequently verified the accepted merge. The first three review records remained open with stale published-head observations, and two never-admitted repair requests for Features 001 and 002 remained waiting on `stale_target_head`. The Epic close gate reported `child_repair_verification_pending` despite verified child implementation and all four accepted GitHub merges.

     On accepted-review observation, activation/restart, and a human Epic closeout request, enumerate the complete owned child inventory and use a single bounded deterministic reconciliation pass for all affected children, including reviews whose registry currently says closed. Query authoritative forge review identity, actual accepted source and target, exact merge and required check identities, intended-target ancestry and the canonical Task/Feature delivery and independent acceptance evidence. Reconcile legitimately retargeted or advanced reviews using the verified actual accepted heads and preserve previous observations. Resume and record the existing repair postcheck for admitted and delivered repairs. For obsolete never-admitted repair requests, prove absence of execution, authority, reserved children and active writers under the existing generation-bound disposition guard before superseding the original request. Retain original repair and acceptance history. Persist and reconcile the verified child review/lifecycle records and completion events through their normal guarded boundaries. Distinguish already accepted implementation, review verification, child lifecycle completion and actual outstanding obligations. Do not infer accepted delivery from a completed document, retire a live repair, fabricate CI or approval, weaken a material independent acceptance obligation, or treat unmerged or wrong-target review closure as a successful merge.

     Evaluate all child prerequisites together and surface any genuine blocker with its exact affected Feature, evidence, responsible owner and next permitted action. When every prerequisite is satisfied, automatically resume the same authorized Epic closeout request at the next safe sweep and publish at most one Epic-to-trunk review through the normal preflight, validation and source-lease path. No additional implementation Tasks, redundant verification turns, routine parent-team handoffs or repeat human clicks may be required for already-proven delivery. Preserve human approval of the Epic PR, required checks, accepted-merge verification and guarded worktree retirement. Use real Git and production review/closeout paths to exercise the four-Feature incident, stale open and closed registry states, approved retargets, unexecuted versus active repairs, incomplete acceptance, red or unknown CI, wrong target, conflicting or changed heads, missing provenance, interrupted reconciliation, repeated close requests and concurrent sweeps. Assert one durable closeout intent, bounded parallel read-only observations, idempotent child transitions and Epic publication, zero model calls when evidence is already sufficient, no operator shell intervention, and correct refusal when genuine authorization or material evidence is missing. Measure close-request-to-Epic-PR readiness, child reconciliation operations and agent turns before and after the change; target the first eligible sweep after all deterministic evidence is available. Coordinate shared ancestry and external-Git reconciliation with [Epic 066](/docs/epics/1_backlog/epic_066_keep_cascade_moving_through_ordinary_git_changes.md) and delivery/review simplification with Epic 061.

   - **Demonstrate a shorter complete conflict-recovery journey.** Include comparable real-Git/forge scenarios for clean or equivalent reconciliation, a bounded semantic conflict like PR #366, and a genuinely material change requiring normal Task execution. For each, assert the original PR is updated exactly once per validated candidate, with no duplicate review or loss of accepted Task receipts, scope, approvals, target-side content or user work. Exercise moved refs, dirty or competing writers, ambiguous conflicts, red local or forge checks, a missing independent acceptance receipt, denied write authority and restart between each durable stage. Prove zero agent turns and zero new Tasks for eligible mechanical reconciliation, one accountable repair session with scoped independent review where required for the bounded semantic case, and no redundant Task or repeated expensive validation for unchanged evidence. For a controlled eligible clean reconciliation, target publication within two available supervisor sweeps plus the measured necessary deterministic Git and validation time. For a bounded repair, require the next eligible sweep to advance each completed stage with no additional planning/dispatch wait. Establish a version-pinned before/after breakdown of detection-to-admission, active resolution, validation, review, orchestration wait, publication, required CI and human/external waits. Measure median and tail latency, agent/Task counts, validation invocations and the avoidable orchestration component against the PR #366 journey or a comparable controlled reproduction. Align the material-reduction target and evidence reuse with Epic 061; preserve mandatory quality checks and report actual measured results and justified external delays rather than an unconditional wall-clock promise.

6. **Make the audit reproducible.** Require the exact PR #342 regression, the stacked PR #352/#354 repair-admission regression, a Feature CI failure and an Epic merge conflict to pass from observation through a team-published original PR and independent verification, with no operator shell intervention. Prove zero model calls from passive polls, that stale green evidence fails to verify a new head, and that denied or stale authority preserves all work. Update the owning `DESIGN.md` files and assess affected C4 views across context, containers, components and native Code. Update the views that change, document the rationale for the others, and require both planning-role sign-offs against the current plan and architecture evidence.

## Macro-architecture

### Delivery approach

Keep the existing bounded observer, generation-bound action/repair writer, owned
worktree, exact candidate validator, scoped publisher and independent postcheck.
The accountable team owns semantic repair; the supervisor retains trusted forge
credentials and deterministic observation. No additional scheduler, ledger,
provider or service is proposed.

Resolve two separate identities at admission: the direct parent Epic authorizes
Feature scope, while the original registered review determines the actual merge
target. Stacked review refresh/retarget must preserve authority and immutable
observations while recording fresh evidence; clean descendants require real Git
and content proof. Material change, dirty work, unrelated divergence or stale
scope returns to reassessment or an explicit decision, never implicit approval.

After Task delivery, resume the same repair action from durable delivery evidence
even when its scheduling queue is empty. History preparation must retain resolved
content, repair authority, completed Task records, accepted history and exact target
merge proof. Validate the final candidate, recheck ownership/generation/remote
pair, and push only the exact authorized original source with an exact lease.
A crash after push is recovered by observing the remote effect before retry.

Fresh forge evidence independently proves exact new PR head, clean mergeability
and current mandatory checks. Publication, source-check restoration, human merge,
accepted-merge CI, intended-target integration and lifecycle retirement remain
separate facts. Healthy, pending, approval-only, unknown and unchanged polls stay
passive; actionable evidence joins one durable owner request with finite budgets,
backoff and a single writer. War Room reads that state and identifies the next
concrete actor/prerequisite.

### Mandatory-restoration prerequisite sequencing

Feature 003 is canonically completed and Feature 004 is active. Under decision dec_029, Feature 004 Task 002 owns the single bounded shared mandatory-result correction, and Task 004 independently verifies the exact corrected integrated candidate. This supersedes only correction routing in dec_027/dec_028. Keep the existing dependency order and completed children; completion does not establish successful mandatory restoration. Feature 004 must deduplicate work and reconcile its active plan and Task contracts through normal Lead/Architect approval and revision-pinned architecture publication before execution.

The correction spans `cascade/tracking.py::_check_state`/`_github_check_results` and `cascade/watchdog/incident_postcheck.py::record_mandatory_check_restoration`: preserve fresh raw conclusion/provenance or an explicit actual-pass predicate so only a fresh passing original mandatory run restores checks, including with known-empty forge-required policy. Keep optional/forge-only semantics, original review/pair, policy, producer, distinct run generation, authority and finite budgets. Require true-success and skipped/neutral, missing/pending/cancelled/stale/moved refusals, repeated observation, interruption/restart and persisted Watchdog/War Room agreement after reload.

Feature 004 Task 002 owns shared/Watchdog DESIGN reconciliation, snapshot/normalization/restoration native `cascade-watchdog-code` declarations and source contract, and source-linked normal/refusal/restart flows. Task 004 verifies final source contracts and context-to-Code navigation, Level up, deep links, pinned source and warm reuse. Landscape/context and containers retain existing actors, runtime and stores; components retain snapshot/restoration and read-only projection responsibilities. Code and behavioral views track the correction. War Room design and Code views require changes for actual consumer/schema changes or a concrete source-grounded no-change disposition.

Feature 003 supplies its original publication contract and immutable independent findings without reopening completed Tasks. Feature 004 retains accepted-child closeout, integrated convergence, the single Feature 002 F1–F5 independent fallback, recovery audit and UI acceptance. Legacy provenance, live GitHub authorization, human merge, accepted-merge CI and intended-target integration remain separate blockers. The planning handoff records exact sequencing, architecture ownership and evidence requirements.

### Architecture proposal and implementation ownership

The committed [architecture proposal and diagram-impact inventory](_planning/epic_065_architecture_proposal.md)
is the planning handoff, with real source entry points, persistence, normal and
failure/restart flows, exact affected view keys, owning designs, named Task
boundaries and verification requirements. It is not accepted architecture or a
claim that the proposed behavior is implemented.

The proposed context/landscape and container levels retain existing systems,
runtime and state stores because this scope changes in-process routing,
continuation and publication checks. Component relationships and native Code
must be reconciled for Feature/Watchdog admission, Task/Feature/Boss delivery,
Agent/tier tools, shared validation/publication and independent postchecks.
Each Feature must mint the named implementation Tasks from its contract and copy
the Code-view/source-link/navigation acceptance criteria before dispatch.

The synchronized main baseline changes current design/model artifacts and the
accepted brief expands the in-process recovery/closeout contract. Prior
architecture reviews and browser measurements remain historical evidence; they
do not certify this plan revision or current artifact identities. The Epic
Architect must assess the current owned source/design/model tuple, reconcile
the proposal's complete impact inventory and publish fresh revision-pinned
evidence before either current-role sign-off is treated as ready.

Root REQ-ROOT-009 and shared REQ-REVIEW-OWNER-001 remain the ownership entry
points. The current source contract, rather than a historical owner name,
governs C4 ownership. Preserve accepted snapshots and prior review units; use
the guarded owner/publication workflow for any required change. No speculative
implementation is represented as current design.

### Accepted scope mapped to the existing four Features

| Existing Feature | Added accepted responsibility | Implementation and verification owner |
|---|---|---|
| feat_065_001 | Direct-parent completed-Feature admission; classify clean/equivalent mechanical reconciliation, bounded semantic action, substantial Task work and material approval changes | Route/generation and repair-classification Tasks; real-Git admission/retarget/restart contract Task |
| feat_065_002 | Receipt-driven next-stage advancement for action- and Task-shaped repairs; same-generation publication after early binding; mixed-checkpoint/history proof and exact-input evidence reuse | Delivered-action continuation and repair-preserving publication Tasks |
| feat_065_003 | One bounded owner repair session, exact publication and supported independent acceptance assignment without replacing the implementation reservation | Effective runtime/tool/assignment Task; exact leased publisher/crash recovery Task |
| feat_065_004 | Complete accepted-child inventory reconciliation, deterministic authorized closeout continuation, independent acceptance and latency/audit/War Room proof | Accepted-child reconciliation/closeout Task; independent postcheck/operator evidence and integrated acceptance/audit Tasks |

The detailed current briefs preserve all four identities and sequential
dependencies. They assess already-merged production fixes first and implement
demonstrated gaps. Mechanical reconciliation uses the existing guarded action
with zero model turns or new Tasks when clean merge/equivalence and existing
authority are proven. Bounded semantic repair uses one durable accountable owner
session and an exclusive checkout; substantial work and required independent
acceptance retain their supported Task routes. Exact leases, candidate checks,
finite budgets, material acceptance obligations and human approval/merge remain.

Feature 004 reconciles all children, including registry-closed reviews, in a
bounded deterministic pass and resumes the same authorized closeout intent at
the next eligible sweep. Unexecuted repairs use the existing guarded absence
proof for disposition; active repair and missing acceptance remain blockers.
Measure end-to-end stages, turns, Tasks, validator reuse and closeout readiness
with version-pinned before/after evidence. First eligible sweeps and the clean
two-sweep target exclude measured necessary validation and external/human waits;
they are acceptance targets, not unconditional latency promises.

The existing War Room remains an Operate surface with established product,
visual and token ownership. Feature 004 must show actual remaining operation,
owner, freshness, elapsed wait and actionable human prerequisites in realistic
states and representative viewports. Skin-in-scope implementation and separate
independent verification Tasks require the scoped UI adapter in persisted
skills metadata and current rendered evidence. No new visual system is proposed.

### Verification and evidence gates

1. Use production-path real Git journeys for PR #342, stacked PR #352/#354,
   ordinary Feature CI repair and concurrent-Epic conflict. Script forge/provider
   transport only. Every journey must reach the same original review and exact
   newly published head, then independent current-check verification, without
   operator shell repair.
2. Exercise role/tool admission and provider sandbox for ordinary retained Epic
   and Feature owners. A callable Python helper does not prove runtime tool
   visibility or credential/ruleset/workflow permission. Capture an authorized
   disposable GitHub review push through each distinct production credential and
   policy path; classify absent tool, missing credential and denied write apart.
3. Test exact leases, movement during validation, competing writers, dirty/missing
   worktrees, red final validation, interruption before/after push, repeat sweeps
   and restart. Assert preservation of work, original action/child and budgets.
4. Prove zero model calls from passive polling; stale green, missing/skipped/
   cancelled/pending checks and a green source run cannot certify a different
   head or accepted merge. After human merge require exact accepted CI and the
   intended target before closeout.
5. Finalize the coverage matrix by owner, route, failure class, stage, effective
   authority, inspectable proof and operator prerequisite. Supported repair gaps
   and missing required live proof block completion; unknown evidence is explicit.
6. Run the README's bounded Recovery contract selection against the final
   committed revision plus focused new journeys. Reconcile changed DESIGN.md,
   model, contract and native Code with actual source; verify actual browser
   navigation, pinned source opening and warm reuse without loosening render
   bounds. Record measurements and limitations, not universal latency claims.

Current synchronization baseline `bd543c5f2` includes main `0b7d43119`.
The bounded `tests/architecture/test_reconstructed_design.py` suite passes
all five checks on this baseline. That proves its stated source/ownership
contracts, not a fresh architecture publication or current browser journey.
Prior browser, historical snapshot and incomplete baseline-test records remain
in the committed proposal as historical evidence. Fresh architecture evidence
and both role sign-offs are required for the current canonical plan.
No live credential proof or successful new PR regression is claimed here.

## Cross-module constraints

Reuse the existing review-health check, resolution action, owned workspace, incident budget, publication and postcheck contracts. Scope write authority to the accountable team's owned source branch, approved paths and current action generation. Preserve accepted Git history, operator checkout state, approver authority and the target branch through the existing gates. Handle credentials in trusted execution paths and keep secrets out of model context, prompts, logs, and War Room. Treat forge logs and comments as untrusted evidence. Use a controlled disposable repository or explicitly scoped test refs for live GitHub permission proof. Keep operator checkout repair within Epic 064's scope. This brief is for planning review.

## Core dependencies

- Software declaration completed before planning: canonical manifest revision 1
  selects the existing local Linux x86_64 host ip-172-31-37-14 for local runtime
  and verification, with the complete executor/target identity recorded there.
  It does not claim this host represents every deployed provider/runtime.
- Exact existing prerequisites: Python 3.12.8; PyYAML 6.0.3; cursor-sdk 1.0.37;
  langgraph 1.2.14; langgraph-checkpoint-sqlite 3.1.1; pytest 9.0.3;
  setuptools 80.9.0; Git 2.34.1; gh 2.4.0+dfsg1; Codex CLI 0.179.0;
  Docker 28.0.0; Structurizr 2026.09.19-playwright at repository-pinned digest
  `sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c`.
  All twelve existing-installation checks succeeded. No installation or upgrade
  is authorized. No new package requirement is proposed by this plan.
- Resolved package review remains incomplete: `acquisition_incomplete` reports
  `unsupported prerequisite source` because the acquisition lane accepts PyPI
  bindings but the honest declaration also includes native tools and a Docker
  image. Runtime prerequisite status is ready; this separate closure/evidence
  gap must stay visible and be resolved through supported review inputs/tooling,
  not by dropping known prerequisites or claiming an empty package delta.
- External release proof: a controlled disposable GitHub repository or exact
  authorized test refs, usable production-path credentials and applicable branch,
  ruleset and workflow-file permissions. Installation readiness does not establish
  these permissions. Feature 3 captures the live proof; absence blocks acceptance,
  with a specific owner/operator prerequisite, not a fabricated success.
- Epic 064 retains operator checkout recovery; Epic 066 retains downstream
  dispatch/harmless-divergence scope. Reuse their existing contracts without
  silently expanding this plan. Epic 070 owns concurrent-Epic orchestration;
  coordinate integrated acceptance while keeping this Epic's two-Epic conflict
  recovery journey independently reproducible. No unreviewed cross-Epic execution
  dependency or out-of-scope spec access is inferred from these references.
- Approval requires both current planning-role sign-offs and revision-pinned
  architecture evidence. Architecture publication is role-restricted to the Epic
  Architect; the Manager must review its final tuple and sign the same revision.
  Feature creation here queues planning scope and does not approve execution.

## Feature breakdown

Execute the four Features in order to avoid concurrent writers in shared repair,
review and publication modules. Each Feature has scoped acceptance and named
implementation/architecture Task boundaries in its own board record.

| Feature | Smallest shippable outcome | Depends on | Brief coverage |
|---|---|---|---|
| feat_065_001 — Admit original-review repairs against the actual registered target | Start the audit; separate direct Epic authority from actual review target, reconcile fresh evidence and clean descendants, and admit stacked/retargeted repairs without duplicate writers | none | 2, 4, 5 stacked |
| feat_065_002 — Preserve delivered repairs through Feature review history and resume | PR #342 repair content, ancestry/proof and terminal records survive shaping; already-delivered/empty-queue state resumes the same action | feat_065_001 | 1, 5, 6 |
| feat_065_003 — Publish exact owner repairs with proven runtime and branch authority | Ordinary retained Epic/Feature tools, scoped diagnostics and exact leased original-review publication work through production credentials, with push/crash recovery and concurrent-Epic conflict | feat_065_002 | 2, 3, 4, 5 concurrent Epic |
| feat_065_004 — Independently verify repaired original reviews and publish the recovery audit | Complete all four end-to-end regressions, exact-head/accepted-merge postchecks, actionable War Room evidence and reproducible audit | feat_065_003 | 2, 4, 5, 6 and integrated 1/3 |

Do not add general provider abstractions, a new scheduler, a parallel recovery
ledger, operator checkout repair, autonomous review merge or unrelated dispatch
changes. Feature discoveries that need parent contract/ownership changes require
an explicit amendment; supported required-path failures cannot be silently
reclassified as optional backlog. Live permission and architecture evidence remain
acceptance gates even when deterministic tests pass.

## Open questions

- Implementation-risk decision: first reproduce actual-target admission and
  clean-descendant evidence under real registered worktrees, then delivered repair
  history/empty-queue continuation. These are the first two Feature boundaries;
  production authority and full original-review postcheck follow sequentially.
- Pending architecture publication: the updated main and expanded accepted
  recovery/closeout scope invalidate reuse of prior planning sign-offs. Architect
  must reconcile the current proposal, owned designs, component/native Code
  inventory and exact artifact identities and publish through its admitted
  workflow. Manager then reviews that publication and signs the same canonical
  revision. Preserve prior evidence and the human Epic approval gate.
- Required external acceptance evidence is explicitly assigned to Feature 3/4:
  identify the controlled GitHub test route and exact live authority before the
  disposable push. No unspecified repository or credential is authorized here.

## Decision log

- 2026-12-13 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-22 · Epic Manager · **Macro-architecture**
  Chose Separate direct-parent scope authority from the original registered review target; retain current action, claim, approval and accepted-history boundaries across refresh, repair delivery and publication..
  Rationale: Source review confirms Feature repair admission hard-codes the parent Epic ref/checkout as target. Actual review target and scope parent serve different purposes. A refreshed observation must not grant publication authority, reset budgets or allocate a duplicate child.
  Honors: Success criteria 1, 4 and 5, including stacked and concurrent-Epic reviews; shared REQ-REVIEW-OWNER-001..

- `dec_002` · 2026-12-22 · Epic Manager · **Feature breakdown**
  Chose Queue four ordered Features: actual-target admission, delivered-repair/history continuation, exact publication/effective runtime authority, and independent verification/audit..
  Rationale: The work shares review/repair/publication writers. Sequential dependencies isolate the two known handoff risks before proving live authority and end-to-end acceptance. Each Feature assigns named implementation Tasks and native Code/design acceptance; only the human approval path authorizes execution.
  Honors: All six brief success criteria; no operator-shell recovery or unrelated dispatch/checkout scope..

- `dec_003` · 2026-12-22 · Epic Manager · **Core dependencies**
  Chose Keep all twelve verified prerequisites declared and the unsupported-source package-review gap explicit; withhold Manager sign-off pending the Architect's committed, guarded architecture publication and final review..
  Rationale: All existing-installation checks succeeded without installation. The PyPI-only acquisition path cannot establish native-tool/Docker closure. Removing known prerequisites would misstate evidence. Architecture publication is intentionally absent from the Manager's admitted tools and current C4 source owner lineage must be reconciled by the Architect; callable internals are not permission to bypass the role gate.
  Honors: Dependency declaration phase, exact software/install authority, both-role sign-off and design implementation-depth contract..

- `dec_004` · 2026-12-22 · Epic Manager · **Core dependencies**
  Chose Retain the independently reproducible concurrent-Epic recovery acceptance and route Epic 070 coordination through the owning supervisor/authorized shared planning channel..
  Rationale: A concrete integration-seam message to epic_070 was refused by message_team: communication is scoped to direct parent or child. No cross-Epic message was delivered and no dependency or live-ref authority was created. The supervisor handoff must relay the coordination request; feat_065_003/004 retain the shared scenario and evidence interface requirements.
  Honors: Success criteria 5 concurrent-Epic acceptance, scope isolation and no invented cross-Epic execution dependency..

- `dec_005` · 2026-12-22 · Epic Architect · **Macro-architecture**
  Chose Keep the current DESIGN.md files and accepted C4 closure unchanged for planning, assign symbol-level reconciliation to the implementing Features, and withhold architecture publication and Architect sign-off until the actual browser navigation path completes within its bound..
  Rationale: Current-source design ownership, required views and mandatory-review Code-node ownership all validate, and the plan changes in-process behavior that is not implemented yet. Editing current design or native Code nodes now would be speculative. The isolated Chromium journey never reached a ready snapshot within 240 seconds, so the required context-to-Code, Level up, deep-link and pinned-source evidence cannot honestly be claimed.
  Honors: Success criterion 6; full-stack C4 impact review; one-owner DESIGN.md contract; exact-lineage publication and navigable native Code requirements..

- `dec_006` · 2026-12-22 · Epic Manager · **Feature breakdown**
  Chose Include the reported three-review published-descendant evidence-persistence failure in existing feat_065_001 route/generation and real-Git regression Tasks, without new Features or duplicate repair Tasks..
  Rationale: The 19:02–19:03 Epic 067 report shows current green original reviews blocked by older registry source identities. Source inspection confirms expected_route rejects a differing open source revision while external merge observation addresses merged reviews. Reconciliation must establish ancestry/content and exact candidate check evidence while preserving original repair identity and approval boundaries. Use isolated fixtures; leave Epic 067 worktrees and active Feature 4 untouched. Architecture publication remains a separate gate.
  Honors: Existing success criteria 2, 4, 5 stacked and 6; owner-scoped evidence recovery, passive healthy polls, no fabricated approvals, duplicate writers or live-ref authority..

- `dec_007` · 2026-12-22 · Epic Architect · **Macro-architecture**
  Chose Publish the planning architecture as no diagram change, keep current DESIGN.md and accepted C4 artifacts unchanged, and require each implementing Feature to reconcile its changed symbols, owning designs, source contract and native Code views before delivery..
  Rationale: The current root and child designs and the landscape, context, container, supervisor/team component and 13 affected native Code views already describe the existing observer, shared registry, owner admission, durable continuation, exact publication and independent postcheck boundaries. The reported open-review published-descendant behavior is not implemented, so changing current design now would be speculative. Current-source architecture validation passes; all 32 proposal links, 13 view keys and 28 source declarations resolve; and the bounded Chromium journey proves context-to-Code navigation, Level up, deep-link restoration, pinned source opening and warm reuse. Historical reconstruction snapshots and live GitHub permission/end-to-end proof remain explicitly outside this planning publication.
  Honors: Success criteria 2, 4, 5 and 6; REQ-ROOT-009, REQ-REVIEW-OWNER-001, the design one-owner/current-behavior contract, full-stack C4 impact review, and the Epic 067 no-live-worktree constraint..

- `dec_008` · 2026-12-23 · Epic Manager · **Feature breakdown**
  Chose Reconcile the accepted PR #367/#368/#372/#373 scope within the same four ordered backlog Features: admission/classification; receipt-driven continuation/history; owner execution/publication and verifier admission; accepted-child closeout/independent acceptance/audit..
  Rationale: Synchronized main 0b7d43119 is already included by bd543c5f2. Existing briefs retained the earlier Task-shaped path and omitted the accepted streamlined owner action and deterministic all-child closeout contracts. Updated each through read_doc/write_doc, assigning named implementation and verification boundaries while preserving prior incidents, decisions, Feature identities and dependencies. Assess merged fixes before implementing gaps; do not duplicate branch updates, rewrite accepted evidence or dispatch before genuine approvals. Prior architecture evidence remains historical and needs current Architect reconciliation/publication before Manager sign-off.
  Honors: Accepted expanded success criteria 4, 5 and 6; mechanical zero-turn/zero-Task eligibility, one bounded owner session, required independent acceptance, exact candidate/history/lease safety, one durable authorized closeout intent and human Epic approval authority..

- `dec_009` · 2026-12-23 · Epic Architect · **Macro-architecture**
  Chose Publish the expanded synchronized recovery and accepted-review closeout plan as no diagram change, preserving the current DESIGN.md and C4 artifacts until implementation changes real symbols and relationships..
  Rationale: Current source and designs already own the observer, owner repair, exact candidate/lease publication, independent acceptance, accepted-review evidence and guarded closeout boundaries. The expanded plan changes in-process lane selection, receipt-driven progression, verifier assignment and complete-child reconciliation without adding an actor, system, container, store, credential path or component owner. Planning-time design/model edits would claim unimplemented behavior. Each named Feature Task must reconcile its actual changed component edges, owning DESIGN.md, source contract and native Code views, including normal and failure/restart flows. Five architecture contract tests pass, all 33 proposal links and 14 cited views resolve, all named source anchors exist, and the exact current-model mandatory-review Chromium case passes in 216.02 seconds with context-to-Code, Level up, deep-link, pinned-source and warm-reuse coverage; a non-fatal teardown 503/BrokenPipe trace remains recorded.
  Honors: Expanded success criteria 4, 5 and 6; REQ-ROOT-009, REQ-ROOT-010, REQ-REVIEW-OWNER-001, REQ-REVIEW-PUBLISH-002/003, the current-behavior/one-owner design contract, full-stack C4 impact review, exact publication lineage and preserved human approval authority..

- `dec_010` · 2026-12-23 · Epic Architect · **Macro-architecture**
  Chose Correct the expanded architecture impact inventory to include the existing cascade-war-room-components view, for 15 cited views total, without changing the no-diagram-change disposition..
  Rationale: Feature 004 changes the evidence operators see during accepted-child reconciliation and closeout. The existing War Room component boundary therefore belongs in the affected-view inventory alongside Dashboard and HTTP Code views, even though the proposal adds no new component and current diagrams remain accurate. This correction aligns the plan record with the committed proposal and publication citations; it does not alter Feature scope, sequencing, ownership or human approval.
  Honors: Expanded success criteria 5 and 6; full-stack component and UI presentation review; one-owner design contract; exact revision-pinned architecture publication..

- `dec_011` · 2026-12-24 · Epic Manager · **Decision log**
  Chose Retain the exact legacy publication-provenance acceptance hold; request an evidence-backed guarded recovery proposal if no authenticated checkpoint can restore the original boundary..
  Rationale: Feature 002 reports its exact legacy fixture has a completed queued merge, tested pair, TaskMerged and scope approval but lacks a durable binding of the pre-normalization source and normalized tip to the publication lease. A lone pin, reflog and equal trees do not establish that binding. No supported authenticated checkpoint or backup has been established in the evidence available to this Epic turn; this is not proof none exists. Feature 002 history owner must identify and independently validate an authenticated original-boundary record and the existing safeguarded operation that can consume it under current operator/review authority. Otherwise submit a bounded recovery proposal through the owning Feature/Epic amendment workflow before implementing a new mechanism; specify provenance source, authority, immutable bindings, refusal/restart controls, independent review and affected designs/Code views. Until resolved, the required legacy journey remains blocked. Task 004 and the existing Task 003 verification lifecycle continue normally; exact post-integration evidence, retained-history repeat repair and Feature 003 authority disposition remain required. This disposition changes no product scope or approval.
  Honors: Preserves the approved Feature 002 publication-history scope, original repair/review identity, immutable receipts, current approvals, independent acceptance and Feature 003/004 ownership. No migration, fabricated authority, ref rewrite, duplicate Task or acceptance waiver is authorized..

- `dec_012` · 2026-12-24 · Epic Manager · **Feature 002 independent acceptance after correction**
  Chose Preserve completed Task 003 and its failed-acceptance evidence. Authorize Feature 002 to plan exactly one successor independent verification Task dependent on completed Task 003 and corrective Task 004, through ordinary guarded Feature planning/amendment, architecture review and dispatch gates after correction integration. Do not retry or reopen the completed verifier or mint another implementation correction..
  Rationale: Feature dec_006 reports merge 0f97f2ae4 delivered evidence before correction f7f686852 and explicitly retains F1–F5. Local source review confirms cascade/feature/recovery.py returns task_completed for completed children and retry_task requires retry eligibility; cascade/task/supervisor_recovery.py preserves already-delivered completion. A successor verifies changed post-correction bytes and is distinct outstanding acceptance work, not a duplicate of the historical evidence delivery. Feature Lead must deduplicate against existing pending verification, pin the actual integrated candidate and relevant inputs, retain independent reviewer separation, verify corrected continuation and repeated retained-history repair, disposition dispatch authority and legacy provenance, and preserve explicit external prerequisites. No authenticated legacy binding or backup is established: dec_011 continues to require authenticated provenance plus current authority through existing safeguarded prepare, or the bounded approved recovery proposal; broader migration requires Epic amendment. This decision changes sequencing only within accepted independent acceptance scope, with no approval renewal or guard bypass.
  Honors: Existing Epic human approval and scope; completed Task 003 receipt/evidence; Task 004 sole continuation correction; Feature 003 authority disposition; Feature 004 integrated convergence/closeout acceptance; dec_011 provenance hold; separate exact-candidate verification and human review gates..

- `dec_013` · 2026-12-24 · Epic Manager · **Feature 002 bounded legacy recovery proposal**
  Chose Accept Feature 002 dec_012 at 7b9333d72 as a conditional corrective-planning direction within existing publication-history scope, not implementation, recovery-operation or Feature acceptance approval. Preserve Epic dec_011 provenance hold and Epic dec_012 single successor independent-verifier lane..
  Rationale: Reviewed the full Feature proposal through scoped read_doc. It requires contemporaneous independently authenticated binding of repository/Feature/base, remote lease, original source, normalized result and complete delivery/history evidence, separately current scoped authority, existing single-writer/CAS and unchanged publication guards. This is consistent with the accepted Feature boundary and does not require an Epic scope amendment as written. No authenticated record or backup is established; the proposal's illustrative evidence sources and positive fixture cannot cure that missing actual prerequisite. Feature 002 history owner must first name the actual evidence source, custodian/authenticating actor, immutable record identity and supported consuming operation. Prefer existing safeguarded prepare. If that cannot consume verified evidence, submit the concrete case-bound mechanism, trust/authority checks, durable refusal/restart contract, owning DESIGN/native Code proposal and independent controls through normal Feature corrective-plan/architecture approval before implementation; this decision is not that approval. Automatic inference, newly manufactured historic bindings, generalized migration or authority expansion require explicit Epic amendment. Absent evidence, hold the required journey and report the responsible repository/review operator and missing input; safe refusal is not recovery acceptance. The already-authorized successor verifier must deduplicate the canonical inventory, depend on completed Task 003 and integrated Task 004, pin actual corrected bytes, preserve F1–F5 and independent review, and use normal guarded planning/dispatch. Completed Task 003 is neither reopened nor retried. No additional verifier authorization is needed from this Epic turn; dispatch remains ineligible until its existing prerequisites are satisfied.
  Honors: Existing Epic human approval and Feature scope; dec_011/dec_012; Task 004 sole continuation correction; original receipts/action/claim/budget; Feature 003 dispatch-authority and Feature 004 independent convergence/closeout ownership; final exact-candidate acceptance and external review remain separate..

- `dec_014` · 2026-12-24 · Epic Architect · **Macro-architecture**
  Chose Accept Feature 002 dec_012 at 7b9333d72 as a bounded conditional corrective-planning direction within the existing publication-history architecture, without approving implementation, provenance restoration, authority expansion, or Feature acceptance..
  Rationale: The proposal correctly keeps the reported legacy checkpoint fail-closed and requires a contemporaneous independently authenticated binding of repository/Feature/base, remote lease, original source, normalized result, completed delivery/history evidence and applicable original identity, plus separately current scoped authority. It prefers existing safeguarded prepare and preserves the current single-writer, compare-and-set, validation, publication and restart boundaries. No authenticated record, custodian, immutable evidence identity or supported consuming operation is established for the actual case, so hypothetical backups, reflogs, equal trees, ancestry, green CI or newly signed assertions cannot satisfy the prerequisite. If existing prepare cannot consume proven evidence, Feature 002 must submit a concrete case-bound corrective plan with trust checks, durable receipt/ref ordering, refusal/restart behavior, exact positive and negative controls, and owning DESIGN/native Code reconciliation before Task assignment. Automatic one-pin inference, generalized migration, fabricated historic binding or expanded authority requires an Epic amendment. The conditional planning decision itself adds no actor, system, container, store, component edge or implementation symbol; current landscape/context, container, component and Code views remain applicable. Any implementation must reconcile cascade/feature/DESIGN.md and cascade-feature-code for prepare_feature_publication, _build_publication_tail, validate_feature_publication and any new symbols; shared cascade/DESIGN.md/cascade-teams-code change only if the shared contract changes. Epic dec_012 already authorizes one deduplicated successor verifier after Task 004 integrates through normal guards; completed Task 003 is preserved.
  Honors: Epic dec_011, dec_012 and Manager dec_013; existing human approval and Feature 002 scope; original action/claim/budget and publication safeguards; Task 004 as sole continuation correction; Feature 003 dispatch-authority and Feature 004 convergence/closeout ownership; exact-candidate independent acceptance and external review remain separate..

- `dec_015` · 2026-12-24 · Epic Manager · **Feature 002 provenance acquisition and successor verification**
  Chose Route the missing legacy checkpoint record to the authorized repository/review operator or actual checkpoint custodian through supervisor/operator handoff; retain Feature 002 Lead as accountable history owner. Preserve dec_011–dec_014 and the existing post-Task-004 successor-verifier gate..
  Rationale: Reviewed Feature 002 dec_013 at b7e6bd951bc994f2d3a93825e917f12c803de74f. No authenticated contemporaneous original-source/normalized-tip/remote-lease binding, immutable record identity, custodian or authenticating actor is established. Operator/custodian must identify an existing record binding repository, registered Feature branch/base, exact original source, normalized successor, lease, completed-child tested pairs/merge/terminal history and applicable original scope/action/review identity, or explicitly report that none can be located. Current exact operation authority is separate. Feature Lead independently validates any supplied record and prefers supported safeguarded prepare; if it cannot consume real evidence, submit the concrete case-bound corrective plan and architecture proposal before assignment. No invented action/generation/evidence reference may be used to publish an operator decision request; no provenance action tuple is supplied here, so this turn's durable handoff must be relayed by supervisor/operator. No waiver, backup assertion or migration is approved. Task 004 integration remains prerequisite to minting one deduplicated successor independent verifier dependent on completed Task 003 and Task 004. fe822f7da is Feature-reported integrated source evidence only: Feature 003 must disposition the authority interaction and independent exact-candidate production journeys must pass without fixture renewal; do not close F2 from ancestry alone. F1–F5 and external acceptance remain explicit.
  Honors: Approved Epic scope and human approval; dec_011–dec_014; completed Task 003 evidence, sole Task 004 correction and one successor lane; fail-closed provenance/current authority, original action/claim/budget and Feature 003/004 boundaries. No implementation, ref, dependency, approval or lifecycle change authorized..

- `dec_016` · 2026-12-24 · Epic Architect · **Feature 002 legacy checkpoint provenance acquisition**
  Chose Concur with Manager dec_015: keep the legacy journey fail-closed and route acquisition to an authorized repository/review operator or the actual checkpoint custodian through supervisor/operator relay. No architecture amendment or publication is warranted until authenticated provenance and separate current operation authority exist..
  Rationale: The reviewed publication contract already requires an authenticated original publication boundary and exact source/normalized pins. No immutable record identity, custodian, authenticating actor, or valid action/generation/evidence tuple is present, so the guarded operator-request publisher cannot be invoked honestly and the unrelated integration action must not be reused. This acquisition handoff changes no actor, runtime, store, interface, source symbol, design requirement, or C4 relationship. If real evidence becomes available, Feature 002 must validate it and prefer prepare_feature_publication; a new consuming mechanism requires a concrete Feature corrective plan and reconciliation of cascade/feature/DESIGN.md, cascade-feature-components, cascade-feature-code, and any affected shared contract.
  Honors: Epic dec_011–dec_015; approved Epic scope and human approval; completed Task 003 evidence; Task 004 as the sole continuation correction; one deduplicated successor verifier only after Task 004 integration; Feature 003 authority ownership; Feature 004 convergence/closeout ownership; original action, claim, budget, exact-candidate, CAS, independent review, and human merge gates..

- `dec_017` · 2026-12-24 · Epic Manager · **Feature 002 completion and Feature 003 planning**
  Chose Preserve Feature 002's canonical completed children and acceptance hold; request supervisor-owned supported lifecycle reconciliation rather than direct reopening. Maintain exactly one deduplicated post-correction independent verification obligation. Feature 003 planning may proceed within existing runtime/publication scope without certifying predecessor acceptance..
  Rationale: Scoped read_doc and supervise_child inspect confirm Feature 002 completed with four children. Feature reports correction merged at 17abf1e79 and normalized 9a0fd3488 with matching product/design/model bytes; these are not independent runtime/browser acceptance. One recover_feature call returned completed, no incidents, pending_feature_result and durable_result=false: coordination only, no active transition or verifier admission. Source _mint_repair_action requires active Feature; completed children do not constitute a new lifecycle-mismatch incident. Supervisor must identify the supported lifecycle operation or route exact corrected-candidate verification through Feature 004's already-owned independent integrated acceptance under normal planning/architecture/dispatch guards, deduplicating the existing obligation and preserving Feature 002 hold until explicit disposition. Do not fabricate a review repair tuple, reopen Tasks 003/004, mutate refs or infer approval. F1-F5 persist; F3 still lacks authenticated provenance/current authority. Feature 003 must disposition repair_task_authorized/_dispatch_task and real owner MCP verifier admission, assess fe822f7da before changes, and independently run original-approval journeys without fixture renewal. Planning activation/dependency satisfaction does not establish acceptance.
  Honors: Epic dec_011–dec_016; original human approval, completed delivery history, single successor obligation, Task 004 sole correction, Feature 003 authority/publication and Feature 004 integrated verification/closeout boundaries. No scope expansion, lifecycle bypass or acceptance waiver..

- `dec_018` · 2026-12-24 · Epic Architect · **Feature 002 completed-lifecycle acceptance and Feature 003 architecture boundary**
  Chose Preserve Feature 002 as canonically completed; do not synthesize a lifecycle mismatch, reopen its completed children, or reuse an unrelated recovery action. Require the supervisor to return a supported guarded reconciliation receipt or the precise missing operation. In parallel, allow Feature 003 planning and implementation only within its approved runtime/repair-authority and exact-publisher slices. Its independent Task may disposition the original-approval dispatch interaction on the exact integrated candidate, but it does not waive Feature 002 F1–F5 or the missing authenticated legacy provenance. If no supported Feature 002 verifier transition exists, Feature 004 may plan the already-authorized deduplicated integrated verification alternative through its ordinary active lifecycle..
  Rationale: Canonical inspection reports Feature 002 completed with no incidents and Feature 003 active. The no-incident supervision path exposes no active transition, recover_feature returns a non-durable coordination result, and _mint_repair_action refuses non-active Features. Feature 003's current product, design, model and test bytes match Feature 002's normalized corrected revision, and its three Task specifications retain distinct runtime-authority, leased-publisher and independent-verifier ownership with source-linked C4 acceptance. Inventing a mismatch or reactivation would bypass guarded lifecycle and approval boundaries; letting Feature 003 independently prove its owned F2 interaction preserves delivery speed without treating downstream evidence as predecessor acceptance.
  Honors: Epic decisions dec_012 through dec_017; completed Tasks 001–004 and Task 003 F1–F5 evidence; Task 004 as the sole continuation correction; Feature 002 legacy-provenance fail-closed boundary and operator/custodian prerequisite; Feature 003 approval/repair-authority and publisher ownership; Feature 004 independent convergence/closeout ownership; original approvals, action/generation, single-writer, exact-candidate, human review and external CI gates..

- `dec_019` · 2026-12-24 · Epic Manager · **Feature 003 runtime-authority prerequisite and predecessor relay**
  Chose Retain Feature 003's three existing Tasks and require unchanged accepted material scope plus current authenticated repair action, generation, approval timestamp, introduction/event and named or durably reserved child before dispatch. Relay this prerequisite to Feature 002; source inclusion alone does not disposition F2 or waive predecessor acceptance..
  Rationale: Feature 003 reports plan 7472db587 and baseline 92f9d78fe with the fe822f7da-equivalent repair_task_authorized/_dispatch_task fallback, but no direct proof that subsequent material scope still matches the accepted receipt. Task 001 owns causal proof and scoped correction, including advertised MCP verifier arguments; Task 003 independently verifies all three production repair journeys without fabricated renewal. Missing scope or authority evidence and material edits retain refusal or ordinary approval. Feature Architect's exact proposal publication remains required before dispatch. Completed Feature 002 lifecycle and unauthenticated legacy provenance remain separate blockers; no duplicate verifier, implementation or scope expansion is authorized.
  Honors: Epic dec_012 through dec_018; approved Feature 003 runtime/publisher/independent-verification boundary; Feature 002 F1–F5 holds and Feature 004 independent convergence ownership..

- `dec_020` · 2026-12-24 · Epic Architect · **Feature 003 architecture publication gate**
  Chose Accept Feature 003 plan 7472db587 as the bounded architecture-planning basis for its three existing Tasks, subject to exact Feature Architect publication before dispatch. Task 001 must keep accepted material-scope proof separate from live repair-child authority; Task 003 must independently verify the exact delivered candidate without fixture approval renewal..
  Rationale: The existing repair_task_authorized and Watchdog dispatch path binds a live generation, original approval timestamp, authority event/introduction and exact named or persisted child, but does not itself prove that the current material scope equals the accepted receipt. The Feature proposal preserves that distinction, assigns runtime, publisher and independent verification to the existing component and native Code-view owners, and does not change landscape/context or container boundaries. Missing receipt/provenance, changed material scope, lost authority or unrelated child must fail closed. Feature 002 retains F1-F5 and legacy provenance; Feature 004 retains integrated convergence and closeout.
  Honors: Epic decisions dec_018 and dec_019; Feature 002 F1-F5 and fail-closed legacy provenance; Feature 004 convergence/closeout ownership; existing Feature approval, repair-generation and exact-publication contracts..

- `dec_021` · 2026-12-24 · Epic Manager · **Feature 003 delivered authority prerequisite and F2 relay**
  Chose Record Task 001 merge a8b58d714f17a9b221e8ee739db6fff9061c9162 as the delivered F2 authority correction, subject to independent Task 003 verification on the actual integrated 001+002 candidate. Relay its supported original-scope and live-child prerequisites to Features 002 and 004. Preserve all predecessor and live acceptance holds..
  Rationale: Read-only review of merged repair_task_authorized, open_review_scope_authorized and Task closeout confirms separate original accepted-scope comparison and current action/child/event/review/target/budget joins. The reported baseline missing-receipt negative dispatched; the correction requires saved timestamp/mode/digest and authenticated committed predecessor/current material, accounting only for the exact repair marker and, in scope mode for completed predecessors, retained terminal Closeout. Exact mode retains full-body semantics. Missing proof or changed material retains refusal or ordinary approval. Independent no-renewal production journeys and negatives remain required. No live disposable GitHub source push or production credential/sandbox proof is established; Feature 003 must identify the exact authorized review/pins and supervisor operation or report the external prerequisite without claiming acceptance.
  Honors: Epic dec_018–dec_020; Feature 002 F1–F5, completed child history and unauthenticated legacy provenance; Feature 003 runtime/publisher/independent-verification ownership; Feature 004 convergence/closeout acceptance; original approval and human merge gates. No duplicate Task, authority renewal, recovery action or scope expansion..

- `dec_022` · 2026-12-24 · Epic Architect · **Feature 003 delivered authority prerequisite and F2 architecture disposition**
  Chose Accept Feature 003 Task 001 merge a8b58d714f17a9b221e8ee739db6fff9061c9162 as the supported original-scope and live-child dispatch-authority prerequisite within the existing Feature 003 boundary. Retain independent Task 003 verification on the exact Task 001 plus Task 002 candidate and all Feature 002 and Feature 004 acceptance holds..
  Rationale: First-parent review confirms that repair_scope_approved authenticates the saved approval timestamp, mode and digest against committed pre-introduction material and current retained scope; open_review_scope_authorized additionally binds the introduction blobs, original review identity and heads, current target and incident budget; repair_task_authorized binds the exact named or persisted child and authorization event, and Watchdog requires this proof even when ordinary approval appears current. Missing provenance, changed material, stale generation, lost action/event, unrelated child or invalid verifier candidate remains fail-closed. The delivered designs and model keep landscape/context and container boundaries unchanged, retain the existing Agent, Epic, Feature, Task and Watchdog component owners, and add source-linked native Code nodes and relationships for the receipt, scope, verifier and bounded-owner checks. Exact-commit source-contract validation passed 192 tests and git diff --check passed. This is architecture reconciliation of a delivered prerequisite, not independent runtime, browser, live-forge or publication acceptance. Final integrated architecture publication remains Feature-owned after Task 002 and before Task 003 acceptance.
  Honors: Epic decisions dec_018 through dec_021; Feature 002 F1-F5, completed lifecycle and unauthenticated legacy provenance blocker; Feature 003 exact publisher and independent verifier ownership; Feature 004 integrated convergence and closeout ownership; original approval, action/generation, exact-candidate, credential/policy, human review and merge gates. No duplicate Task, approval renewal, recovery action, source push, scope expansion or acceptance waiver..

- `dec_023` · 2026-12-24 · Epic Manager · **Feature 003 live-publication operator prerequisite**
  Chose Retain live publication proof in existing Feature 003 Task 003 after Task 002 integrates. Relay the metadata-only authorization request to the supervisor/operator and repository/credential custodian; live acceptance remains blocked until an authentic disposable original-review/action/generation tuple and production actor/policy binding are supplied..
  Rationale: Feature 003 plan 1bc2b220c reports no supplied authorized review or production credential evidence. Task shell credential absence does not establish supervisor credential absence or forge denial. For each distinct Epic/Feature production credential and policy path, require a current authorization reference naming repository, original PR URL/number, exact source/target refs and observed SHAs, permitted source-only update, cleanup owner and supervisor actor/credential binding for scoped PR/check reads and source push under applicable branch and workflow policy. Credentials must be injected only through the production supervisor path. Once Task 002 lands, Task 003 pins actual integration revision, admitted owning-team action/generation and exact validated material/check policy. No valid action/generation/evidence tuple was provided for an operator-request tool call, so supervisor relay remains outstanding; do not fabricate one or reuse unrelated recovery authority.
  Honors: Epic dec_021 and dec_022; existing Feature 003 runtime/publisher/independent-verification scope; separate no-renewal F2 journeys, Feature 002 F1–F5 and authenticated legacy provenance blocker, Feature 004 convergence/closeout acceptance. No new Task, approval renewal, source push, credential acquisition, scope change or acceptance waiver..

- `dec_024` · 2026-12-24 · Epic Architect · **Feature 003 live-publication operator prerequisite**
  Chose Concur with Manager dec_023: keep Feature 003 live publication externally gated until the repository and credential custodian supplies a metadata-only disposable original-review tuple and production supervisor actor/policy binding. Do not publish an operator request without the original owning action, material generation and evidence reference; do not reuse unrelated recovery authority..
  Rationale: Task-local credential absence proves neither supervisor credential absence nor forge denial. The supported path already binds Epic or Feature ownership and action identity through publish_review_resolution and routes review-health work through publish_team_review_resolution to retry_review_health. Task 003 must exercise that path only after Task 002 integrates, against the exact Task 001 plus Task 002 candidate, exact refs and observed heads, current source-only permission, cleanup ownership and applicable branch/workflow policy. This authorization prerequisite adds no actor, external system, runtime or store boundary, component owner, source symbol, Code relationship, or normal/refusal/interrupted/restart behavior, so existing landscape/context, container, component, Code and behavioral views remain applicable and no DESIGN.md/model edit or architecture republication is warranted.
  Honors: Epic dec_021 through dec_023; existing Feature 003 runtime, publisher and independent-verifier scope; credentials only through the production supervisor path; Feature 002 F1-F5 and authenticated legacy provenance; Feature 004 convergence and accepted-review closeout; original action/generation, exact-candidate, human review and merge gates. No credential acquisition, source push, approval renewal, new Task, scope expansion or acceptance waiver..

- `dec_025` · 2026-12-24 · Epic Manager · **Shared mandatory-check conclusion correction and acceptance hold**
  Chose Assign the demonstrated skipped/neutral mandatory-check normalization defect to Feature 004's existing independent-postcheck/check-policy implementation boundary, including the shared cascade/tracking.py producer and Watchdog restoration consumer. Feature 003 supplies Task 002 publication-contract input and preserves Task 003's independent finding. Route through normal Feature planning, dependency, architecture and dispatch guards; do not create a duplicate correction or verifier in this Epic turn..
  Rationale: Feature 003 dec_018 at 97b3a9260 reports exact Task 003 pin 7ce3174e8a239f6c1cbcdba27cf7bf45d08d2c44: changing only post-publication conclusion success to skipped in test_normalized_epic_conflict_routes_once[True-False] still yielded restored=True in Watchdog and War Room. Read-only Epic source review confirms cascade/tracking.py::_check_state maps skipped and neutral to success, upstream of _github_check_results and cascade/watchdog/incident_postcheck.py::record_mandatory_check_restoration. Predating Task 002 does not waive this supported-path defect. A fresh actual passing original project-mandatory result is required for the exact published pair even with known-empty forge policy. Preserve optional/forge-only semantics, original producer/run/policy, source/target pins, finite budget and authority; independently verify corrected candidate with skipped/neutral, missing/pending/cancelled/stale and true-success controls, repeated observation and restart. Feature 004 must reconcile shared cascade/DESIGN.md and cascade/watchdog/DESIGN.md, snapshot/restoration native cascade-watchdog-code nodes, affected source contract and War Room projection. Feature 004 is canonically backlog with Feature 003 dependency: this assignment does not authorize early dispatch or treat Feature 003 completion as successful mandatory restoration. Any dependency-cycle blocker must return through owning guarded planning workflow.
  Honors: Existing four-Feature scope and dependency order; Feature 003 exact publisher and independent Task 003 ownership; Feature 004 postcheck, convergence and closeout ownership; Feature 002 F1-F5 and unauthenticated legacy provenance; current live GitHub authorization prerequisite; unchanged human approvals, exact-candidate, architecture and independent acceptance gates. No product edit, ref mutation, approval renewal, duplicate Task or acceptance waiver..

- `dec_026` · 2026-12-24 · Epic Architect · **Shared mandatory-check conclusion architecture disposition**
  Chose Concur with Manager dec_025: keep the skipped/neutral mandatory-check defect within Feature 004's existing check-policy and independent-postcheck boundary. Require Feature 004 to preserve the original forge conclusion or an equivalently explicit mandatory-pass predicate through normalization so only a fresh actual success/passed result for the original required producer and distinct run on the exact published pair can restore the obligation. Feature 003 retains publication-contract input and its independent finding; Feature 004 independently verifies the corrected integrated candidate..
  Rationale: Current source maps neutral and skipped to success in cascade/tracking.py::_check_state before _github_check_results persists the row, so cascade/watchdog/incident_postcheck.py::record_mandatory_check_restoration cannot distinguish a true pass. The correction changes an existing Watchdog observation/restoration interface but adds no actor, external system, runtime, durable store, or component boundary. Feature 004 must reconcile cascade/DESIGN.md and cascade/watchdog/DESIGN.md, and the cascade-watchdog-code path from merge_request_snapshot through _github_check_results (and any retained helper) to record_mandatory_check_restoration. Landscape/context, containers, and component topology remain unchanged. War Room stays a read-only consumer unless the persisted receipt/projection schema changes; its design and Code view need an explicit final-diff no-change reason or corresponding update. Verification must cover true success, skipped, neutral, missing, pending, cancelled, stale/moved evidence, repeated observation, interruption/restart, optional/forge-only behavior, exact producer/run/policy/pair binding, source-contract validation, and full context-to-Code navigation on the exact candidate.
  Honors: Epic dec_025; existing Feature 003 then Feature 004 dependency order; Feature 003 exact publisher and independent evidence ownership; Feature 004 postcheck, convergence, War Room and accepted-review closeout ownership; Feature 002 F1-F5 and unauthenticated legacy provenance; live-forge authorization prerequisite; original action, incident budget, exact-candidate, human review, architecture publication and independent acceptance gates. No early dispatch, duplicate correction/verifier, approval renewal, ref mutation, implementation, scope expansion, or acceptance waiver..

- `dec_027` · 2026-12-24 · Epic Manager · **Mandatory-restoration prerequisite sequencing**
  Chose Assign the bounded shared mandatory-check correction to active Feature 003 through normal corrective-plan/Architect guards; Feature 004 retains independent integrated acceptance after its unchanged dependency completes..
  Rationale: Canonical inventory confirms Feature 004 is backlog and depends on active Feature 003. Requiring its correction before Feature 003 acceptance creates a cycle. Supersede only dec_025/dec_026 implementation routing; preserve Task 003 immutable evidence, deduplicate corrective work and bind independent acceptance to the actual corrected candidate. Only fresh actual passing original mandatory runs may restore checks; retain optional/forge-only semantics and all exact-pair, producer, policy, run-generation, authority, budget and restart controls. Epic and backlog Feature 004 specs updated through write_doc. Feature 003 must reconcile its owning plan and source-linked shared/Watchdog DESIGN, native Code and behavior proposal before dispatch; no execution authorized by this disposition alone.
  Honors: Accepted Epic success criteria 2–5, dependency guards, original approval and review identity, separate publication/restoration/closeout facts, independent acceptance, live-forge and legacy-provenance holds; no dependency bypass, premature completion, duplicate verifier, or human approval renewal..

- `dec_028` · 2026-12-24 · Epic Architect · **Mandatory-check restoration sequencing**
  Chose Keep Feature 004 dependency ordering unchanged and move the single bounded mandatory-conclusion correction into active Feature 003, with corrected-candidate independent verification through a supported guarded lane before Feature 003 acceptance..
  Rationale: Feature 004 depends on Feature 003 and cannot implement a prerequisite to Feature 003 completion without a cycle. The correction changes only shared check-result semantics and the Watchdog restoration path: it must preserve an actual fresh passing conclusion rather than the current normalization that treats skipped or neutral as success. Feature 004 remains the downstream independent convergence and closeout owner.
  Honors: The exact-publication and mandatory-restoration separation, immutable Task 003 evidence, existing dependency guards, fail-closed check policy, role separation, final-diff DESIGN/C4 reconciliation, and independent exact-candidate acceptance..

- `dec_029` · 2026-12-24 · Epic Manager · **Feature 004 planning and mandatory-result ownership after completed predecessor**
  Chose With Feature 003 canonically completed and Feature 004 active, assign the single bounded shared mandatory-result correction to Feature 004 Task 002's existing Watchdog/postcheck boundary, with independent corrected-candidate acceptance in Task 004. Supersede only the implementation/verification routing in dec_027/dec_028; preserve Feature dependencies, all completed Tasks and immutable Feature 003 evidence. Feature 004 must deduplicate and amend its owned active plan and Task contracts through normal Lead/Architect approval, revision-pinned architecture publication and dispatch guards before execution..
  Rationale: Canonical read_doc/list_children and supervise_child(inspect) show Feature 003 completed with no active incident and Feature 004 active with four existing Tasks. The original sequencing cycle no longer exists. Current tracking.py::_check_state still maps skipped/neutral to success; no delivered correction or corrected-candidate acceptance is established. Routing the correction to active Feature 004 avoids reopening completed work or creating a fifth Feature, duplicate corrective Task or verifier. Task 002 already owns the shared check-policy/restoration seam, and Task 004 is the existing independent integrated fallback for Feature 002 F1-F5. Retain actual fresh passing original mandatory evidence, known-empty forge-policy controls, exact pair/producer/policy/distinct run, authority, budgets, refusal/restart and persisted Watchdog/War Room agreement. Legacy provenance, production credential/policy authority, live publication and human accepted-merge evidence remain separate blockers.
  Honors: Existing approved four-Feature scope; dec_017/018 and dec_025-028 technical contracts; immutable completed Feature 002/003 evidence; unchanged human approvals and dependency ordering; ordinary guarded planning and architecture publication; independent UI verification with persisted ui-design skill assignment; no direct lifecycle edit, fabricated authority, implementation dispatch or acceptance waiver..

- `dec_030` · 2026-12-24 · Epic Architect · **Feature 004 exact mandatory-result correction architecture gate**
  Chose Accept Feature 004 Task 002 as the sole bounded implementation owner for the mandatory-result correction now that Feature 003 is canonically complete, and Task 004 as the independent exact-candidate verifier. Require the active Feature plan, existing Task contracts, owning designs, source contract and native cascade-watchdog-code proposal to be reconciled and revision-pinned before dispatch..
  Rationale: Current source still collapses skipped and neutral into success in cascade.tracking._check_state before _github_check_results persists the row, while record_mandatory_check_restoration accepts status=success after exact pair, policy, producer and distinct-run checks. Therefore the correction must retain an explicit actual-pass outcome or predicate without weakening optional/forge-only behavior. It changes an existing normalization/restoration interface, not actors, external systems, runtime/data containers or component ownership. The Feature proposal must add or update real Code anchors for the changed normalization path and trace persisted Watchdog and War Room behavior through refusal, interruption and restart. The current Feature plan still assigns this correction to completed Feature 003 and is not dispatch-ready.
  Honors: Epic dec_017/018, dec_025-029 technical and sequencing contracts; immutable completed Feature 002/003 evidence; Feature 002 F1-F5 and fail-closed legacy provenance; live disposable-review authority; exact publication, human merge and accepted-merge CI separation; existing four-Feature dependency order and ordinary architecture/approval guards. No implementation, lifecycle edit, approval renewal, duplicate Task/verifier or acceptance waiver..

- `dec_031` · 2026-12-24 · Epic Manager · **Feature 004 reconciled planning tuple**
  Chose Accept Feature 004 plan 78e05a5e70dca7d95601bb3f8f3542956edc2650 as reconciliation of dec_029/030; retain Task 002 as the sole mandatory-result correction owner and Task 004 as the independent integrated verifier. Require Feature Architect review, rendering and exact current-tuple guarded publication before execution..
  Rationale: Canonical read_doc confirms the corrected four-Task sequence and both pinned proposals: Boss b8dc99d432149ae58d7569d554ad4f55a5911975 and shared/Watchdog/native Code 0d2c934840fc48016b93ca7c4ec1d943c662812e. Proposal inspection shows real normalization functions, snapshot/restoration relationships, persisted outcome/restart flow and bounded upper-level topology. This resolves stale planning ownership, not runtime acceptance. The Lead reports 208 focused passes and persisted UI skills; Epic has not independently rerun those checks or accessed Task metadata. Feature Architect must reconcile proposal facts to current source, verify full-stack navigation/source pins and publish the exact current plan rather than reuse the superseded Boss-only request. Feature 002 F1–F5, authenticated legacy provenance and current authority, production disposable-review actor/policy binding, UI inputs/rendered evidence and human gates remain. No install, duplicate Task, approval change or acceptance waiver follows.
  Honors: Epic dec_029/030; Feature 004 dec_026; existing four-Task dependencies, Feature ownership and normal architecture/dispatch guards..

- `dec_032` · 2026-12-24 · Epic Architect · **Feature 004 architecture publication**
  Chose Accept the shared and Watchdog architecture direction only at corrected revision 54332f7fc096af3ea1c9112a88933dbbc1d90719, and require Feature 004 to update its committed plan/reference and publish one exact plan/design/model tuple through the normal Feature Architect gate before dispatch..
  Rationale: Revision 0d2c934840fc48016b93ca7c4ec1d943c662812e declared the new snapshot-to-restoration relationship before the restoration element. Revision 54332f7fc096af3ea1c9112a88933dbbc1d90719 preserves the reviewed semantics while ordering declarations for the Structurizr model. On the corrected revision the C4 contract reports 634 elements, 888 relationships and 25 views; 196 source-contract tests, 7 documentation tests, and an isolated cold render passed. The Feature plan at 78e05a5e70dca7d95601bb3f8f3542956edc2650 still names 0d2c934840fc48016b93ca7c4ec1d943c662812e, so publishing either the stale plan pin or an unreferenced newer model would violate exact-tuple review.
  Honors: Epic decisions dec_029-dec_031; Feature 004 plan 78e05a5e70dca7d95601bb3f8f3542956edc2650; Task 002 correction and Task 004 independent-verification ownership; Feature 002 F1-F5, legacy-provenance, live GitHub authority, and human acceptance holds..

- `dec_033` · 2026-12-24 · Epic Architect · **Feature 004 architecture publication recovery**
  Chose Treat architecture publication architecture-publication-1134405c10a1b6bf1c7412566a5b2472013f05c40f63202e6b7a9e721ef2b589 as immutable terminal evidence for superseded plan 78e05a5e70dca7d95601bb3f8f3542956edc2650. Do not retry, reset, or edit its publication/render ledgers. Accept Feature 004's committed refreshed request at e6658195acfa5d7f158bb30822ffc66ee74e3549 for canonical plan 846984d1da8f3d756786b1f17377e598c3e7feac and unchanged reviewed architecture 54332f7fc096af3ea1c9112a88933dbbc1d90719 as the next eligible publication tuple. Require the authenticated Feature Architect to submit that exact request through the ordinary publication gate before Task dispatch..
  Rationale: The failed operation is terminal invalid_artifact and its render exhausted the one automatic recovery attempt. More importantly, the canonical Feature plan has advanced from 78e05a5e7 to 846984d1d to satisfy dec_032 by pinning the corrected model/design revision 54332f7fc. The old operation can no longer pass the current-plan compare-and-swap and must not be resurrected. The refreshed request changes only the plan pin/content digest and stale impact-reason revision; every referenced committed blob digest independently matches, the architecture bytes are unchanged from the reviewed candidate, seven C4 documentation tests pass, git diff --check passes, and the Feature worktree is clean. A new authenticated publication is normal exact-tuple progression, not evasion of the terminal operation or a substitute architecture proposal.
  Honors: Epic dec_029-dec_032; immutable publication/render ledgers; exact-plan compare-and-swap; one-owner Feature Architect publication; unchanged Task 002 correction and Task 004 independent verification boundaries; Feature 002 F1-F5 and legacy provenance, live GitHub authority, UI evidence, human review/merge, accepted-CI, and downstream Feature 004 acceptance holds. No implementation dispatch, ledger mutation, approval change, duplicate Task, acceptance waiver, or architecture byte change is authorized..
## Amendment log

- 2026-12-23 · Operator · Incorporated accepted Epic 065 brief amendments from PRs #367, #368, #372 and #373 into the active Epic scope during main integration. Existing plan and Feature identities are retained for owner reconciliation with the updated scope before plan approval.
