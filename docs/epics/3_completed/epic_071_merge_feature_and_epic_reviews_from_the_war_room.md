---
id: epic_071
title: Merge Feature and Epic reviews from the War Room
tier: epic
status: completed
parent: null
children:
- feat_071_001
- feat_071_002
- feat_071_003
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-31'
updated: '2027-01-01'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-astra
  epic_architect: gpt-6.2-astra
  feature_lead: gpt-6-astra
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  epic_manager: medium
  epic_architect: high
  feature_lead: medium
  feature_architect: high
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: a6f9883f139d1c5906050710a08651d6da332d79
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7420458aecc01e5efa48f3eef71334e96db3e7ce5d80c3953fb68ef6459f3d3d
plan_approved_at: '2027-01-01T02:42:23.718875+00:00'
---
# Merge Feature and Epic reviews from the War Room

## Intent

Let an operator merge a reviewed pull request or merge request from its Feature or Epic card and see what happens next without waiting for a scheduled poll. Keep merging on the Git host equally viable.

When [Feature 69.4](https://github.com/vincentc-b/CascadeCode/pull/401) merged at 17:04:28 UTC on December 31, Cascade recorded completion 63 seconds later. The next successful board refresh came another 52 seconds later. The operator needed to know whether the merge succeeded and whether Cascade had started preparing the [Epic review](https://github.com/vincentc-b/CascadeCode/pull/402). Show these two outcomes independently, even while the board is busy.

### Success criteria

1. **Merge the review the operator inspected.** On Feature and Epic cards, show the linked review, its actual target branch and the actions **Merge** and **Recheck now**. Make the destination clear before the operator commits, especially for a stacked Feature targeting another Feature. If the review, head or target changed, refresh the card and let the operator inspect the change before proceeding.
2. **Respect the Git host’s decision.** Use the operator’s existing access and the repository’s merge policy. Preserve required checks, approvals, branch protections and Cascade’s existing delivery requirements. Explain a blocked merge and link to the review. Distinguish a queued merge from a confirmed one. A closed, unmerged review never counts as delivery.
3. **Act on confirmation immediately.** A successful merge wakes the existing controller for that review without waiting for its polling interval. Show confirmation and closeout progress even if a board refresh is delayed. Feature completion wakes eligible dependents, rechecks affected stacked reviews and starts Epic PR preparation when the last Feature lands. An Epic merge triggers normal automatic closeout. Show any remaining blocker and its owner.
4. **Recover through the same path.** Recheck now reads the selected review from the host and triggers the same follow-up for an external merge. Keep sparse background checks for external changes, queued merges, missed responses and restarts. A timeout after submission calls for checking the outcome before offering another merge. Repeated clicks, notifications and recovery must leave one merge and one set of follow-up actions.
5. **Prove the operator journey.** Exercise the real War Room and controller with scripted Git host responses. Demonstrate a stacked Feature, the last Feature, and an Epic progressing with scheduled polling held back. Cover a changed head or target, blocked and queued outcomes, an external merge, and recovery after a lost response. Verify visible progress and downstream effects using events and state, without fixed sleeps or live merges.

## Macro-architecture

The card identifies one registered review by owner and displayed revision. The authenticated HTTP action resolves the repository, review number, head, target ref and target head from server-owned state, compares a fresh host observation, and checks current Cascade delivery prerequisites. The adapter uses the configured operator credential, repository merge method and native host checks. A changed route or revision returns the new facts for inspection. Recheck remains an observation-only request. Only an explicit Merge can submit to the host.

Persist a submission identity and unresolved outcome against the registered generation before host I/O. Concurrent requests join that attempt. Do not hold a lifecycle lock while waiting on the host. A timeout, queue admission or interrupted write is recovered by observing the same review. Require authoritative resolution of an outstanding request before re-enabling submission. Keep a confirmed host outcome visible while closeout is pending, including across reloads or late board responses.

A confirmed observation from either operator action wakes the existing review controller for the selected owner. Reuse its accepted observation subject to the current generation. Scope stack rechecks to affected routes, dispatch to eligible dependents and Epic preparation to the owning parent. A merge into a predecessor still requires upstream integration. Boss applies existing acceptance, history and CI gates and emits the normal lifecycle events. Sparse scheduled observation and restart drain outstanding work with the same idempotent reconciliation. Board reads consume stored evidence without contacting the host.

### Diagram impact inventory

Shared design revision `67347344a7e62eb497a8e47786e55014d52b1e4c`. Card design and C4 proposal commit `21d6211440e758173863b17696edb9e2cae5f321`. The source is `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}`. The shared contract is [REQ-REVIEW-MERGE-001 and DEC-REVIEW-MERGE-001](../../../cascade/DESIGN.md#operator-merge-and-delivery-confirmation). The card contract is [REQ-WARROOM-MERGE-001](../../../cascade/war_room/DESIGN.md#review-actions-and-closeout-feedback).

| Level and views | Owner, proposed change and delivery evidence |
|---|---|
| `cascade-landscape`, `cascade-context` | Epic Architecture shows the operator’s existing host-side merge path and the Git forge’s decision authority. The same operator, repository and host serve both entry points. Verify both journeys against a scripted host. |
| `cascade-containers`, `cascade-war-room-components`, `cascade-supervisor-components` | Epic Architecture updates the Service-to-forge and HTTP-to-Watchdog responsibilities. War Room calls the service in process. The review registry and event stream retain their roles. No webhook or separately deployed worker. Verify the HTTP origin, host-submission owner and selected controller wake. |
| `cascade-war-room-http-code`, `cascade-watchdog-code` | **Guard host submission** Task owns the authenticated merge handler beside `handle_post_review_recheck`, the submission entry alongside `tracking.merge_request_snapshot`, and an exact-generation attempt in the review registry. Add the implemented Function/Method nodes and edges to the contract and owning views. The proposal anchors the existing `review_recheck_token` comparison. Verify real pinned source links and stale/duplicate/unauthorized requests against both adapter fixtures. |
| `cascade-watchdog-code`, `cascade-boss-code`, `cascade-team-components` | **Wake selected review and reconcile delivery** Task owns the targeted entry shared with `automation.poll_reviews`, `reconcile_completion_with_prompts`, affected stack reconciliation and canonical dispatch. Reconcile code nodes and edges to actual symbols. Keep existing Boss, team and approval owners. Trace one direct merge, a stacked landing and a replay from durable evidence. |
| `cascade-dashboard-code`, `cascade-war-room-http-code` | **Show merge and closeout on cards** Task owns `buildRow`, `feature_review_views`, the Epic projection and the shared action result. Extend native nodes/links as the projection and action change. Delay the full board response during the browser journey, navigate away and return, and verify the displayed generation, focus and outcomes. |
| `cascade-delivery-components`, `cascade-delivery-code` and behavior | **Independently verify the operator journey** Task extends the existing scripted delivery boundary with the real browser, routes, controller and local repository. Link the resulting scenario entry point and update the two owning designs and diagrams against the final implementation. Check context → container → component → Code, Level up, deep-link restore and pinned source. Measure warm navigation and confirm bounded artifact reuse. |

**Planning evidence.** Reviewed the shared review contract, the War Room recheck and card interfaces, Watchdog review observation, Boss completion, the C4 model and its contract. Traced current authenticated recheck to health observation and periodic selection to completion reconciliation. The completion sweep can consider unregistered owners even with a review ID filter. The controller Task must demonstrate a targeted wake without unrelated submissions, host queries or dispatch. Validated 27 C4 views, the new function anchor and all links in the two design additions. Three focused baseline tests passed for authenticated recheck coalescing, periodic completion wiring and bounded Epic target recheck. The pinned renderer completed all 27 views and verified warm cache reuse (90.51 s for the renderer test). The stack-recovery Chromium architecture journey passed in 165.07 s including fixture setup. It traversed context, containers, components and Code, opened pinned source, restored a deep link and returned to the component view with one render operation. This exercised representative existing nodes. The new review-token node passed the source/link and render checks. The independent UI verification Task will exercise product merge journeys on the delivered candidate. On final review, the card evidence agrees with both owning designs on target inspection, stale responses and independent closeout feedback. The shared design flow now places the durable attempt before host I/O so a restart during submission leads to observation. This clarification preserves the published actors, containers, component responsibilities and Code anchors. Revalidated the 27-view source contract and reran the three controller checks above. Include interruption immediately after the durable write and loss of a successful host response in the Guard host submission Task’s restart coverage.

## Cross-module constraints

Keep local installation unchanged. Reuse the existing Git host adapters, operator permissions, review recheck, controller reconciliation and board event stream. Keep host-specific behavior in the adapters. Support GitHub and GitLab where the configured adapter can safely submit a merge. When direct merging is unavailable, explain why and retain the host link and recheck wherever supported.

Treat the Git host as the authority for merge status. Keep a single closeout path and the current background request budget. Avoid new approval rounds, broad rescans, or a second merge workflow. Preserve the normal browser-to-host review path.

Webhook delivery can later wake the same controller for long-running installations. Webhook setup, inbound networking, new Git host integrations such as Bitbucket, and general board performance work are outside this Epic. Update operator guidance, affected DESIGN.md files and C4 views as the behavior ships.

## Core dependencies

All 14 prerequisites in manifest revision 2 have current verification evidence. Both epic-local Impeccable artifacts have current installation approvals. Bootstrap revision 9 is ready. Package review reports incomplete acquisition. Its prerequisite reader accepts public Python index bindings, while this manifest also describes host files, a container image and pinned downloads. Keep that limitation visible independently of installation evidence.

### Card interaction and planning evidence

An engineering operator opens a Feature or Epic card, inspects the linked review and its exact destination, then chooses Merge or Recheck now. Keep long stacked branch names readable next to the action. On a changed target, show the new destination for inspection. On a lost response, keep recheck reachable and withhold repeat submission until the host outcome is known. When the host confirms, show its result alongside the current Cascade step and any blocker owner, including while a board refresh is pending.

The Epic Manager applied the archived Impeccable shape and Operate references to the existing card. The archive and engine matched the adapter's pinned digests and metadata (4.13.16 and 0.1.51+engine). Offline native context for shape resolved `cascade/war_room/static/war_room.js` in Workspace scratch with targetExists=true. Staged PRODUCT.md and visual DESIGN.md matched the explicit originals byte for byte. Both engine calls exited successfully. The overview and --panel lookup matched the board CSS (#1a1d24). The visual document's architecture link was unresolved in scratch and remains available in the checkout.

Use existing row controls, focus styling and text announcements. Independent verification covers desktop and narrow layouts, long targets, both system color preferences on the shipped board, keyboard activation, focus through refresh, and navigation away and back. The verifier tests the delivered revision and records dispositions for material findings.

## Feature breakdown
- feat_071_003
- feat_071_002
- feat_071_001

The first two Features can proceed independently. The card Feature consumes both contracts.

1. **Submit the inspected review.** The Guard host submission Task owns adapter capability, authenticated admission, durable pending state and bounded results. Exercise both adapters including head movement, a concurrent retarget, host policy refusal, queued/unknown, unsupported configuration, duplicate POST and restart. A fresh preflight alone cannot prevent a retarget between read and submission. Require a safe host/configuration contract for the destination or retain the host action.
2. **Reconcile an observed merge immediately.** The Wake selected review and reconcile delivery Task owns the controller handoff, replay and downstream effects. It can start from an external merge with Recheck now independently of submission. Hold the periodic clock back and prove the parent, dependent and stacked follow-ups by events and registry state. Preserve the existing background host request budget.
3. **Operate and verify the review from the cards.** Depends on both backend contracts. Assign the Show merge and closeout on cards Task and a separate Independently verify the operator journey Task with `skills/ui-design/SKILL.md`. Use `PRODUCT.md`, `cascade/war_room/UI-DESIGN.md` and the existing board styles. In Operate mode the review link and actual target are readable before submission. Keep a keyboard-operable recheck and announce queued, changed, unknown, blocked, merged and closeout states in text in both themes and at narrow width. Update operator guidance. Run the three journeys in the success criteria with scripted host responses, including loss of a successful response and a delayed full-board refresh. Replayed events must leave one submission and one set of effects.

## Open questions

- Host capability requires evidence from the selected repository and adapter. Both hosts document a source-head precondition. The Guard host submission Task must identify how target identity, permitted method, queue admission and the existing delivery proof are preserved, including during a concurrent retarget. Return the specific limitation and host link for unsupported combinations. Acknowledged queue or auto-merge requests remain pending until a subsequent observation confirms the merge. [GitHub merge API](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request), [GitHub CLI queue behavior](https://cli.github.com/manual/gh_pr_merge), [GitLab merge API](https://docs.gitlab.com/api/merge_requests/#merge-a-merge-request).

## Decision log

- 2026-12-31 · Brief proposed for review. Webhooks remain optional future work to keep local setup simple.

- `dec_001` · 2027-01-01 · Epic Architect · **Macro-architecture**
  Chose Bind Merge to the inspected host review and wake the existing controller on confirmed host evidence. Persist an unresolved submission on its review generation and recover it by observation.
  Rationale: A lost response can hide a successful merge. A separate durable closeout flow would race Boss and could deliver a stacked Feature early. Host disposition can reach the card before local verification finishes.
  Honors: Keep external merges, operator credentials, host policy, Cascade delivery gates and the sparse background request budget.

- `dec_002` · 2027-01-01 · Epic Manager · **Epic acceptance**
  Chose Apply the approved host fallback to both stock GitHub and GitLab adapters per feat_071_001 decision dec_003. For either adapter, the Feature and Epic cards must show the actual target, explain why Cascade cannot guarantee the inspected destination branch and commit, and link to the registered review. The operator can merge there and use Recheck now to see host confirmation while Cascade closeout is pending..
  Rationale: The submission team found no stock merge operation that binds both the destination ref and tip at submission. Simulator success demonstrates orchestration only. Epic closeout must identify production availability explicitly and cite delivered-revision evidence of refusal before mutation for both adapters and independent browser evidence for the operator fallback. Implementation and verification remain pending.
  Honors: Existing approved cross-module constraints and Feature breakdown. Preserve target protection, host policy and independent reconciliation..

- `dec_004` · 2027-01-01 · Epic Architect · **Epic closeout**
  Chose Accept temporary ambiguity after Feature Recheck only if independent browser verification shows the reconciled card identifies the review as closed without merge, retains the registered host review link, and Cascade records zero completions. Persistent misleading feedback blocks acceptance..
  Rationale: On candidate 6ba10d96f the Feature team reports that Recheck returned HTTP 200 with waiting/review_observation_unavailable for a scripted closed review. Reconciliation then persisted observed_review_state=closed with zero completions. The persisted state alone does not establish what the operator sees.
  Honors: Track the immediate response limitation for backend owner triage at Epic closeout. Existing task_071_003_002 owns the rendered check, restart recovery, isolation across cards and architecture evidence on the candidate revision..

- `dec_005` · 2027-01-01 · Epic Architect · **Epic closeout**
  Chose Carry the existing child-authored cancellation harness repair 123335359c9663c25adfa4548a469a3a3b585a00 and its Task closeout evidence from 4414312e7 into the Epic review via integration ownership. Keep Epic acceptance pending until the integrated revision passes the required check..
  Rationale: PR #414 merged at 5ba15f2f5 with Feature head 43a0a9454. On Epic b6722e51e the focused cancellation-row pytest fails with ReferenceError for appendReviewActions. Running the unchanged child harness from 123335359 against the Epic JavaScript in an isolated directory passed. The only executable delta is a one-line VM stub. The child closeout reviewed cascade/war_room/DESIGN.md and cascade-dashboard-code; runtime flow, source anchors and architecture are unaffected. The earlier local verification does not establish remote Recovery contract success on the Epic revision.
  Honors: Delegated implementation, mandatory Recovery contract, original cancellation assertions and the completed Feature review..
## Amendment log

_(none)_
