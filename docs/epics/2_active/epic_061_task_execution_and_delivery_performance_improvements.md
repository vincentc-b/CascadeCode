---
id: epic_061
title: Task execution and delivery performance improvements
tier: epic
status: active
parent: null
children:
- feat_061_001
- feat_061_002
- feat_061_003
- feat_061_004
- feat_061_005
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-01'
updated: '2026-12-28'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-astra
  epic_architect: gpt-6-sol
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  epic_manager: medium
  epic_architect: high
  feature_lead: high
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
plan_approved_at: '2026-12-27T03:48:26.144586+00:00'
---
# Task execution and delivery performance improvements

## Intent

Reduce avoidable waiting between Task eligibility, integration and Feature review. Prove that repeated recovery does no extra work and that faster delivery retains independent acceptance.

Start from the [verified baseline](../../epic_artifacts/epic_061_066_delivery_verification.md). Keep the existing Git batching, completed-review filtering, dispatch refusal records, approval renewal, attempt timings and War Room summary. The open work is to measure the whole journey, close the remaining recovery gaps and verify the integrated candidate.

### Success criteria

1. **Measure the remaining delays.** Pin environment, provider, validation settings and revisions. Compare at least ten matched deliveries or controlled scenarios before and after, covering short and large suites, C4, refused dispatch, blocked merge, repair, restart and contention. Correlate attempts with queue and recovery waits, provider time outside tools, tool and command runtime, wrapper and persistence overhead, Git, board scans, review, merge and render stages. Label estimates, missing data and overlapping intervals. Extend the existing bounded War Room view with pre-dispatch waits, bottlenecks and evidence drill-down across comparable cohorts. Check in-flight, retried, historical and sessionless Tasks on a large board.
2. **Resume the original work once.** Reproduce the three-Task stall from `task_067_002_003`. Task 2 changes approved architecture, leaving Task 3 ready but unable to start. Verify owner refresh against the current artifacts and separately exercise stale scope approval, delegated edits and authorized renewal. Repeat with an inactive, busy or dirty parent, a stale delivery generation and concurrent updates. An unchanged blocker must consume no additional merge attempt, test run or agent turn and leave the checkout intact. On the first eligible sweep after resolution, advance the original action once. Revalidate changed inputs and preserve unrelated holds and review history.
3. **Prove safe reuse.** Bind deterministic passing checks to source tree, required base, command, scope, configuration, interpreter, dependencies, environment and policy. Exercise each invalidation, mandatory fresh checks and failed, partial or interrupted runs. Join concurrent eligible requests and verify restart behavior. Measure saved invocations and wall time. Extend existing C4 cache verification across simultaneous browsing, semantic comparison and publication. Check source closure, provenance, renderer, schema and settings, preserve pinned links and reject corrupt artifacts. Record cold and warm costs and resource use.
4. **Verify acceptance at the right boundary.** Map each Task criterion to durable results for its committed revision. Automatically integrate eligible in-scope work after ownership, dependency, cleanliness and policy checks. Return missing evidence to the original owner. Require additional Task review only for a recorded risk or explicit requirement. Before initial publication and each material update, require an independent Feature reviewer to assess the actual integrated candidate, combined diff against its target, Task receipts, interactions, tests, architecture and applicable security requirements. Persist exact acceptance, invalidate material changes and block unresolved findings. Replay [Epic 065](../3_completed/epic_065_make_pr_recovery_reliable_through_github_publication.md) repair on PR #366 against the original review and generation. Verify the prospective merge without creating routine verifier Tasks. Retain explicit independent verification requirements, required CI and human approval.
5. **Demonstrate improvement.** Report median and tail times, variance, sample sizes, cache state, retries, merge attempts, test and renderer calls and agent turns. Target at least 25% less avoidable waiting or repeated work and at most 5% median instrumentation overhead on short Tasks. Require review for changed thresholds. Show clean delivery and validation correctness remain intact, with a supported real end-to-end run and independent acceptance report.

### Required mock end-to-end regressions

Extend the [scripted delivery journey](../../../tests/lifecycle/test_approval_to_rollup_scenario.py) in the [Recovery contract](../../../.github/workflows/recovery-contract.yml). Exercise the dispatch and merge stalls above, missing or stale validation, a cross-Task regression detected only on integration, rejected review authority, failed independent review and same-head conflict repair replay. Include a risk-based review and a changed target. Keep the clean journey as a control.

Use real Git and production dispatch, validation, review and rollup with deterministic agents and forge responses. For each failure assert the stored reason, owner, next action and War Room state. Repeat the sweep, restart from persisted state and race duplicate retries. Assert no premature publication or redundant work. Resolve only the failed prerequisite through its authorized path, then verify one continuation and the expected review identity and receipts. Missing authorization must stay blocked. Run these regressions in CI and update the delivery design, timing diagrams and affected C4 source links with the implementation.

## Macro-architecture

The proposed change stays inside the local supervisor, Task/Feature graphs, repository evidence stores and War Room. Existing Git and forge boundaries remain. The following are proposed contracts; they are not implementation claims.

- Measurement owns a correlation identity from eligibility through candidate acceptance. Task attempt records retain raw bounded intervals; derived cohorts label missing history and overlapping spans instead of summing them as elapsed time. Provider time outside tools is measured only where provider/session evidence supports it.
- Recovery owns the pending original action and generation. A refusal fingerprint suppresses repeated work until its relevant evidence changes. Current ownership, scope, architecture, cleanliness and policy are rechecked before the original action can advance under its existing lease/budget.
- Validation owns deterministic check identity and durable completion evidence. Concurrent requests join one eligible operation; only complete passing checks may be reused. Acceptance authority, mandatory fresh checks and required CI are never inferred from a cache hit.
- Feature acceptance owns the exact integrated candidate and target diff, criterion receipts, reviewer authority and unresolved findings. Task integration does not itself authorize publication. Material candidate/target/policy changes invalidate acceptance; repair retains original review and generation identity.
- The War Room remains a read projection of canonical execution/recovery/evidence state. It must explain reason, owner and next action without triggering validation or rendering per displayed row.

The Epic Architect owns the committed architecture proposal and publication receipt. Feature teams own implementation and detailed native Code bindings. The manager will review the final proposal and plan revision before signing off.

## Architecture and verification plan

### Diagram impact inventory

Model owner: `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl}` and its semantic source contract. The architect must confirm and publish exact committed paths/revisions, not treat this inventory as a publication receipt.

| Level / views | Owner and intended impact | Verification |
|---|---|---|
| `cascade-landscape`, `cascade-context` | Epic Architect; no new actor, external service or trust boundary is proposed. Review existing provider/forge/human relationships for retained authority. | Trace real-provider and deterministic-fixture boundaries; record concrete unchanged result. |
| `cascade-containers` | Epic Architect; existing local supervisor, repository persistence and War Room containers remain. No OS isolation is implied by a component or C4 container. | Trace evidence writes and restart reads; update relationships if implementation changes persistence boundaries. |
| `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components`, `cascade-delivery-components` | Architect with feature owners; refine timing, recovery, validation and independent acceptance collaboration within existing components. | Review entry points, authority and failure gates across all interfaces. |
| `cascade-task-code`, `cascade-agent-code`, `cascade-dashboard-code` | feat_061_001; `cascade/task/execution.py::{mark_queued,validation_activity,execution_view}`, Agent session/tool instrumentation and existing dashboard summary. | Source-contract validation, interval/accounting tests, large-board browser evidence and overhead comparison. |
| `cascade-watchdog-code`, `cascade-feature-code`, `cascade-task-code`, `cascade-workspace-code` | feat_061_002; `cascade/watchdog/dispatch.py::{_dispatch_task,_record_task_planning_wait,_refresh_task_parent_pin}`, Feature recovery, Task actions and architecture evidence refresh. | Three-Task stall, unchanged refusal, dirty/inactive parent, generation races, restart and exactly one authorized continuation. |
| `cascade-task-code`, `cascade-workspace-code`, `cascade-comparison-render-code` | feat_061_003; Task validation entry points, `cascade/review_validation.py::{exact_review_identity,match_review_validation_receipt}`, `cascade/workspace/c4_scheduler.py::C4RenderScheduler`, `cascade/workspace/c4_render.py::C4ArtifactRenderer`. | Each invalidation, concurrent join, interrupted state, corruption, bounded resources and cold/warm measurements. |
| `cascade-feature-code`, `cascade-task-code`, `cascade-workspace-code`, `cascade-approval-code` | feat_061_004; `cascade/feature/publication.py::{prepare_feature_publication,validate_feature_publication}`, `cascade/review_validation.py::{materialize_exact_merge_candidate,validate_exact_merge_candidate}`, criterion receipt and independent reviewer entry points to be named by its Tasks. | Actual merged candidate, changed target, authority rejection, failed acceptance and original-generation repair replay. |
| `cascade-delivery-code` and supplementary sequences | feat_061_005 with each implementation owner; lifecycle fixture and production dispatch/rollup boundaries. | Clean/failing/restarted/racing journeys and final independent evidence against delivered revisions. |

### Planning C4 disposition

The committed root [delivery evidence design](../../../DESIGN.md#delivery-evidence-boundaries) records the current cross-module contract, source entry points, normal handoff and refusal/restart path. The existing `cascade-landscape` and `cascade-context` views already identify the operator, provider, forge and local renderer; no actor or trust boundary changes in this plan. `cascade-containers` already separates the War Room, supervisor and repository persistence; no runtime or data boundary moves. The supervisor, team, War Room and delivery component views already name the affected owners and collaborations. Their native Code views bind current symbols. No new implementation symbol exists yet to add honestly to the source contract, so this planning proposal makes no C4 diagram change. Each Feature must reconcile all four levels against its implemented diff, update the model and source contract when relationships or entry points change, and verify context-to-Code navigation, Level up, deep-link restoration and pinned source opening.

### Design ownership and proposal gate

`DESIGN.md` owns cross-system constraints; `cascade/DESIGN.md` owns shared review contracts. `cascade/task/DESIGN.md`, `cascade/agent/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/workspace/DESIGN.md` and `cascade/war_room/DESIGN.md` own their local behavior. The architect must reconcile these against the proposal, explain any unchanged owner separately from C4 impact, and retain one requirement/decision owner. Proposed behavior remains identified as a proposal until implementation is reconciled.

Each affected significant component needs source-linked structure plus normal, refusal/interruption and restart/resume flow. Feature plans must assign new native Code bindings to named Tasks, with exact source symbols, correct declaration kind, parent ownership, source contract and navigable context → container → component → Code, Level up, deep-link restoration and pinned source acceptance. New symbols must not masquerade as existing source. Measure warm artifact reuse and keep renderer bounds. Source-contract validation and supported local rendering are necessary but do not establish navigation or authority correctness alone.

### Experience acceptance

Apply `skills/ui-design/SKILL.md` to the bounded War Room extension in Operate mode. Audience: an operator deciding where delivery waits and which owner can resolve it. Flow: select comparable cohort → identify bottleneck → open attempt/evidence → inspect reason/owner/next action. Preserve `PRODUCT.md`, `cascade/war_room/UI-DESIGN.md` and existing shared styles/tokens. Support loading, empty, partial/historical, in-flight, retried, error and stale states; keyboard/focus, readable labels and 390/768/1440px layouts. UI implementation and separate independent UI verification Tasks must carry the adapter in persisted skills metadata. The pinned Impeccable artifacts have not been verified in this worktree; do not claim their guidance or detector was executed. Feature planning must resolve approved inputs or explicitly record degraded review and its limitations without unauthorized acquisition.

### Evidence and performance protocol

Feature 001 establishes a reproducible baseline and matched scenario definitions before behavior changes. Feature 005 compares the integrated candidate under the same provider, environment, validation configuration and scenario inputs. Preserve raw evidence and report sample sizes, median/tail/variance, overlaps, missing data, cache state and invocation counts. At least ten matched pairs must cover all declared scenarios; a microbenchmark cannot satisfy the end-to-end claim. The thresholds remain >=25% reduction in avoidable waits/repeated work and <=5% median overhead for short Tasks. Threshold changes require review; failures remain visible. The supported real run and independent report are release prerequisites separate from installed-software readiness.

### Planning review status

Architect review covered `DESIGN.md`, `cascade/DESIGN.md`, the Task, Agent, Watchdog, Feature, Workspace and War Room child designs, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}`, and the admission, execution, publication, validation, render and board entry points named above. The root design now links the current normal, refusal and restart flow to those owners. Source-contract validation passed for all 27 current views; the focused design links and source symbols were checked locally. No implementation, performance result, new Code node or interactive browser navigation is claimed by this planning review. Feature and Task acceptance retains exact native Code, browser-navigation, failure/restart and measured render evidence for implemented changes.

## Cross-module constraints

Reuse existing Cascade execution records, queued delivery actions, recovery budgets/leases, validator and C4 cache/render contracts, board evidence and War Room read surfaces. Prefer focused changes based on measured hot spots, not a rewrite of the scheduler or a new general-purpose tracing/caching platform. Distinguish Task-owned implementation from Feature/Epic planning; do not perform competing work in parent checkouts. Preserve exact source/target and environment evidence, existing policy and authorization gates, durable deduplication, retry bounds, restart safety, local changes, and independent review. Do not bypass required tests, substitute synthetic results for real acceptance, silence failures, weaken security/isolation, or make arbitrary model/provider changes to claim a faster result. Instrumentation must be bounded, privacy-preserving and backward compatible; missing historical timings are explicitly unknown. No new dependencies without the existing per-dependency authorization. Scope the work to performance, observability and convergence of Task admission, execution and delivery, including Feature-owned evidence recovery and the transition to independent Feature acceptance and review publication. The approved risk-based Task review and consolidated Feature review model is the intended adjustment to review timing and ownership. Retain required validation, independent acceptance and human approval. Broader UI redesign, provider selection policy and unrelated architecture refactors are non-goals.

## Core dependencies

Canonical dependency manifest revision 1 declares the existing local Linux x86_64 planning/check target in this Epic worktree: Python 3.12.8, PyYAML 6.0.3, cursor-sdk 1.0.37, langgraph 1.2.14, langgraph-checkpoint-sqlite 3.1.1, pytest 9.0.3, setuptools 80.9.0, Playwright 1.64.0, Git 2.34.1, Docker 28.0.0, Chromium 156.0.8078.4 and the repository-pinned Structurizr image digest. All twelve existing-installation checks passed; no installation was authorized or performed. Package integrity currently binds installed RECORD files, not independently acquired wheel contents. Package closure review remains explicitly incomplete (`acquisition_incomplete`: unsupported prerequisite source for non-Python tools). This is an informational evidence limitation, not a claim of no software requirements.

This target is the local benchmark/check executor, not an assertion about hosted CI. The Recovery contract uses Python 3.12 on ubuntu-latest; final evidence must identify its actual runner and resolved dependencies separately. Real provider/forge access, independent reviewer availability and authorization for any live publication remain separate prerequisites. The baseline report is engineering evidence, not independent final acceptance.

## Feature breakdown

| Feature | Ownership | Depends on |
|---|---|---|
| feat_061_001 | Full delivery measurements, bounded instrumentation and War Room evidence | None |
| feat_061_002 | Original-action admission/delivery recovery and convergence | feat_061_001 |
| feat_061_003 | Exact deterministic validation and C4 reuse | feat_061_001 |
| feat_061_004 | Criterion receipts, eligible integration and independent Feature acceptance | feat_061_001 |
| feat_061_005 | Integrated mock/real journeys, performance comparison and independent final evidence | feat_061_002, feat_061_003, feat_061_004 |

The middle three features have distinct ownership but share receipt/generation contracts. Their plans must agree those interfaces before dispatch; conflicting writes must be sequenced by the owning teams. Measurement comes first to avoid choosing improvements from incomparable timings. Final verification returns defects to their original owners and creates no routine verifier Task per delivery; explicit independent UI or risk-required verification remains mandatory.

## Open questions

- Before final plan approval: manager reviews the architect's exact committed design and C4 no-change disposition and the architecture publication receipt.
- Before behavior implementation: settle atomic ownership of receipt/generation identity, independent reviewer authority and the mandatory-fresh validation classification in Feature plans. Unknown or changed identity fails closed.
- Before real acceptance: identify the supported provider/forge run and its authorized publication scope. Do not fabricate a real run from scripted fixtures.
- Before UI implementation: verify approved pinned visual inputs or record the permitted degraded path and independent review limitations. No new installation authority is implied.

## Decision log

- 2026-12-01 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-27 · Epic Architect · **Decision log**
  Chose Measure first, then separate recovery, reuse and acceptance ownership, followed by independent integrated verification..
  Rationale: The baseline proves narrow improvements but not whole-journey gains. Five scoped Features preserve attribution, avoid competing parent implementation and retain the brief's independent acceptance boundary.
  Honors: Success criteria 1–5; required mock end-to-end regressions; cross-module constraints..

- `dec_002` · 2026-12-27 · Epic Architect · **Decision log**
  Chose Use manifest revision 1's existing local installations for planning/checks; retain incomplete package closure evidence explicitly..
  Rationale: All twelve checks passed without installation. Non-Python prerequisites are necessary, but current closure acquisition rejects their source types. Do not delete them to manufacture complete evidence; hosted CI and real-run identities require separate evidence.
  Honors: Dependency declaration before planning; exact target identity; no installation authority; baseline comparability..

- `dec_003` · 2026-12-27 · Epic Architect · **Decision log**
  Chose Defer plan sign-off until the Epic Architect commits and publishes the full C4/DESIGN proposal and the manager reviews its final revision..
  Rationale: The Epic inventory assigns views, source entry points, owning designs and verification, but is not a committed architecture proposal or navigation proof. New Task bindings and independent UI verification remain Feature planning requirements.
  Honors: Design skill implementation-depth and publication contract; scoped UI adapter; independent role sign-offs..

- `dec_004` · 2026-12-27 · Epic Architect · **Architecture and verification plan**
  Chose Keep the planning C4 model unchanged and commit the root delivery evidence boundary design.
  Rationale: The existing landscape, context, container, component and native Code views already locate every current owner and source symbol. New reuse and acceptance entry points are unimplemented, so adding Code nodes now would create false source bindings. Feature and Task plans own model and source-contract reconciliation against implemented changes.
  Honors: Design skill full-stack impact review, one design owner per durable contract, exact committed architecture publication and source-linked Task acceptance..

- `dec_005` · 2026-12-27 · Epic Manager · **Feature planning handoff**
  Chose For feat_061_001 planning, retain the approved measurement-first sequence and existing acceptance thresholds. Publish the baseline scenario definitions and evidence contract before downstream behavior changes; Features 002, 003 and 004 consume that contract, and Feature 005 owns the integrated improvement claim..
  Rationale: Reviewed active epic plan 6b8a05e348f5d35a44c3d9cb3be9a76ac22fb650, Feature 001 seed 1dd614980b64ea64cd03200cb7d60631948db4d9 and docs/epic_artifacts/epic_061_architecture_planning_review.md after human approval. Feature planning must define at least ten matched pairs across all approved scenarios, preserve raw bounded intervals and immutable attempt correlation, label unknown/estimated/overlapping time, and pin revisions, provider, environment and validation settings. Keep War Room projections read-only and bounded on large boards. Before dispatch, name Tasks for cascade-task-code, cascade-agent-code and cascade-dashboard-code reconciliation, normal/interrupted/retried behavior and exact source/navigation evidence. Assign skills/ui-design/SKILL.md in persisted metadata to UI implementation and separate independent verification against the delivered revision; resolve approved visual inputs or record permitted degraded evidence and limitations. Planning browser evidence remains one recorded Chromium case, not the full suite. Existing-installation readiness does not complete package closure or authorize installations. No new architecture or scope change is proposed by this handoff; the committed root design and existing full-stack C4 disposition remain applicable. Resolve cross-Feature receipt/generation ownership, reviewer authority and mandatory-fresh classification in owning Feature plans before their behavior dispatch; route changes to the approved epic contract through amendment review.
  Honors: Approved EpicPlanApproved sequencing; success criteria 1–5; architecture and verification plan; experience acceptance; cross-module constraints; no competing parent implementation..

- `dec_006` · 2026-12-27 · Epic Manager · **Feature planning handoff**
  Chose For feat_061_002, retain the approved recovery-only scope and dependency on feat_061_001. Consume its delivered baseline and scenario/evidence contract before behavior changes; preserve original Task/action and delivery-generation identity. Feature 003 owns validation reuse and Feature 004 owns acceptance-policy changes..
  Rationale: Reviewed epic revision 691e6a6d400ae07dac90c1c9c68038df934a082e, Feature 002 seed f3c0e43b5c7eafbd1133663606f5f0ad70d37d5d, root DESIGN.md delivery evidence boundaries and docs/epic_artifacts/epic_061_architecture_planning_review.md. The Feature team must replace seed placeholders and duplicate headings with its concrete plan. Separate current-owner architecture refresh from scope approval, delegated changes and authorized renewal; never treat refreshed evidence as renewed authority. Define the persisted blocker fingerprint, relevant-change invalidation, action/generation ownership, lease/budget claim and restart behavior using existing stores. Reproduce the three-Task stall with real Git and production dispatch/rollup, deterministic providers, inactive/busy/dirty parents, changed targets, stale generations and concurrent updates. Assert unchanged blockers add zero merge attempts, test runs or agent turns and preserve HEAD/index/untracked state; after authorized resolution the first eligible sweep resumes the original action once, revalidates changed inputs and preserves unrelated holds and review history. Persist reason/owner/next action and verify War Room projection without triggering retries from reads. Before dispatch, name Tasks for cascade-watchdog-code, cascade-feature-code, cascade-task-code and cascade-workspace-code, exact source bindings and declaration kinds, owning Watchdog/Feature/Task/Workspace designs, normal/refusal/restart flow and context-to-Code, Level up, deep-link and pinned-source checks. Reconcile all C4 levels against actual changes. This handoff changes no actor, runtime/persistence boundary or implemented symbol, so the approved C4 disposition remains applicable; root DESIGN.md already owns the unchanged cross-boundary authority contract and needs no edit. No new tests, rendering or browser coverage are claimed in this handoff. If UI implementation is needed, retain the approved Operate conventions and persisted ui-design skill assignments for implementation and independent delivered-revision verification; projection-only backend work does not require invented visual scope. Existing dependency readiness grants no installation authority and does not settle package closure or real-run acceptance. Route any scope, sequencing, threshold or authority-contract change through the epic amendment protocol.
  Honors: Approved epic success criterion 2, required mock end-to-end regressions, dec_005 measurement-first handoff, architecture and verification plan, cross-module constraints, Feature ownership and amendment protocol..

- `dec_007` · 2026-12-27 · Epic Manager · **Acceptance evidence hold**
  Chose Hold performance acceptance and any manager merge recommendation for Feature 001 / PR #390 until the missing full-delivery evidence and durable-design ownership correction receive independent review. Canonical completed lifecycle state is not evidence that the performance criteria passed. Retain the approved thresholds and Feature 005 ownership of the final integrated improvement comparison..
  Rationale: In reply to TeamMessage feat_061_001:feat_061_001:integration-evidence-gap-97aad8e. Reviewed epic revision 35a93a86ede74137ff4a9af120537a96d4e0c29c, Feature 001 closeout 97aad8ee056244827a378249a23fe11eb7ce62e5 and its docs/task_artifacts/task_061_001_005/verification.md at that revision. The ten-scenario protocol has zero matched baseline/candidate full-delivery pairs; Task 008 has zero enabled/disabled runs and null median overhead. The <=5% threshold is unverified; fixture timings cannot close it. Feature 001 owns obtaining sanctioned isolated repeated short-clean on/off deliveries at one candidate revision, raw wall times and invocation counts, matching input/environment/provider/validation fingerprints, and independent re-review, or reporting the exact missing authorization/access prerequisite through its owning workflow. Preserve the pinned pre-change baseline and collect missing baseline observations from that revision; do not relabel post-change data as baseline. Feature 005 must retain at least ten matched full-delivery scenario pairs, the >=25% improvement target and the supported real-run independent acceptance requirement. Route the Task DESIGN measurement-rule ownership correction to Feature 001's implementation owner: durable rules belong in the owning design under stable IDs, and scenario receipts remain work-record evidence. This decision changes no runtime, persistence, actor, interface or source symbol; C4 levels need no new model change. The owning Task design correction remains a material open gap, not a claimed completed review. No benchmark, browser run, dependency installation or automated merge block is claimed by this decision. Existing scope, sequencing and thresholds remain unchanged; any proposed waiver or change requires amendment review.
  Honors: Epic success criteria 1 and 5; measurement-first handoff dec_005; independent acceptance; design skill one-owner document contract; delegated implementation ownership..

- `dec_008` · 2026-12-27 · Epic Manager · **Acceptance evidence hold**
  Chose Close only the durable measurement-rule documentation finding in dec_007 following correction 5cc5e6357 and the Epic Architect's review. Keep performance acceptance and the manager's merge recommendation withheld until the outstanding full-delivery evidence receives independent review..
  Rationale: In reply to TeamMessage feat_061_001:feat_061_001:architecture-closeout-correction-5cc5e6357. Reviewed epic revision 5b514dc4b277baf0d2714b7a2d99595ae6a6faa6 and the exact cascade/task/DESIGN.md diff at 5cc5e6357ab42e7264bf358c4c881946917943ea. The design now owns the durable matched short-clean full-delivery enabled/disabled rule at one pinned revision instead of assigning ownership to a delivery artifact. This prose correction changes no actor, container, component, source binding or execution flow; no C4 update or root DESIGN.md change is required. Feature 001 reports its closeout updated at e787bc189 and four local documentation commits awaiting Cascade publication; previously passing remote CI must not be represented as covering those commits. Publication and verification of the delivered revision remain with the Feature workflow. Matched full-delivery pairs and <=5% median short-Task overhead remain unverified; Feature 001 retains evidence collection and independent re-review, and Feature 005 retains the final integrated comparison. No benchmark, new browser check, remote CI check, publication or automated merge block was performed in this review. No scope, sequencing or threshold amendment is made.
  Honors: dec_007 acceptance hold; approved success criteria 1 and 5; design document ownership and closeout contract; Feature-owned implementation and revision-pinned publication..

- `dec_009` · 2026-12-27 · Epic Manager · **Feature planning handoff**
  Chose For feat_061_003, retain exact deterministic validation and C4 reuse scope, measurement-first sequencing and the dependency on feat_061_001. Feature 002 owns original-action recovery; Feature 004 owns independent acceptance policy; Feature 005 owns the integrated performance comparison. Existing performance acceptance holds in dec_007 and dec_008 remain in force..
  Rationale: Reviewed epic revision f58e5a11ba2685ee749a680ccbb5721b99109e29, Feature 003 seed b82ea03a6884126af7a9ce9f7f0fcb60b40dd944, the committed architecture planning review and shared validation design interfaces. Replace seed placeholders and duplicate headings with concrete contracts before dispatch. Consume Feature 001's pinned baseline/scenario/evidence contract; do not substitute completed lifecycle state or fixture timings for the missing matched full-delivery pairs and <=5% overhead result. Settle receipt/generation ownership and mandatory-fresh classification with Features 002 and 004 before overlapping implementation, and sequence conflicting writes. Bind reuse to source tree, required base, command, scope, configuration, interpreter, dependencies, environment and policy; unknown or changed identity fails closed. Only complete passing deterministic evidence permits reuse: failed, partial, interrupted or corrupt results do not. Cache hits never grant review authority, independent acceptance, required CI waivers or human approval. Specify atomic claim/completion ownership, concurrent joining, crash/restart reconciliation and bounded cleanup using existing stores and budgets. Verify each identity invalidation, mandatory-fresh checks, concurrent requests and owner interruption/restart with invocation counts and durable receipts. Exercise C4 reuse across simultaneous browsing, semantic comparison and publication, including source closure, provenance, renderer/schema/settings, corruption, pinned links and cold/warm resource measurements; preserve render bounds and avoid per-view process startup. Before dispatch, name implementation Tasks for cascade-task-code, cascade-workspace-code and cascade-comparison-render-code, including Task validation entry points, review_validation exact identity/receipt matching and C4RenderScheduler/C4ArtifactRenderer. Assign owning shared, Task and Workspace DESIGN updates, model/source-contract reconciliation, exact source symbols/declaration kinds, hit/miss/failure/restart flow, and context-to-Code, Level up, deep-link restoration and pinned-source evidence. This handoff changes no actor/trust boundary, runtime/persistence boundary, component collaboration or implemented symbol, so existing landscape/context, container, component and Code dispositions remain applicable; the root design's cross-boundary evidence contract requires no edit. Implementation must reconcile each level against its actual diff. No new tests, render or browser coverage are claimed. Do not expand into a general caching platform or UI redesign; route scope, sequencing, threshold or authority changes through epic amendment review. Existing-installation readiness grants no installation authority; package closure and supported real-run acceptance remain separate evidence obligations.
  Honors: Approved success criterion 3; evidence and performance protocol; dec_005, dec_007 and dec_008; architecture and verification plan; scoped Feature ownership and amendment protocol..

- `dec_010` · 2026-12-28 · Epic Manager · **Feature integration handoff**
  Chose Receive Feature 003 closeout 4977ffb8c for the normal guarded integration/PR review workflow. Route the stale architecture schema sentence and trailing blank line to Feature 003 for owned correction and revision-pinned publication. Retain all Epic performance and independent release acceptance obligations; this handoff is not a merge recommendation or final acceptance..
  Rationale: In reply to TeamMessage feat_061_003:feat-061-003-integrated-review-4977ffb8c. Reviewed epic revision 1d04fa8bf5f06353dc82bcbfa7cdb8b8483aa748, Feature spec 4977ffb8c61b14a3fb026d87fdf45f9602daf0cd, tests/task/task_061_003_007_verification.md and relevant Task/Workspace design sections at that revision. The Feature reports 16 validation and 211 C4 tests passing; the verifier records actual Chromium Code navigation, Level up, deep-link/pinned source and failure-state checks on the Task 006 repair lineage. These are cited results, not manager reruns. One-pair validator/fake-renderer samples and bounded real ready-read measurements do not establish ten matched full-delivery pairs, >=25% improvement or <=5% short-Task instrumentation overhead; CPU/RSS were not collected. Native Impeccable context/lookup remains unavailable and the direct-source/browser fallback is explicitly limited. Feature 003 owns the schema-4/schema-5 README inconsistency and validation_runtime.py whitespace cleanup, exact final candidate evidence and ordinary publication safeguards. Feature 005 retains integrated comparison, supported real run and independent release acceptance; dec_007 and dec_008 remain in force. No scope or threshold amendment, implementation edit, test rerun, installation, merge or automated block is performed here. This work-record disposition adds no actor, runtime/persistence boundary, component relationship or source symbol, so no new C4 edit is needed; root DESIGN.md cross-boundary authority remains unchanged. Final candidate architecture review remains with the owning review workflow.
  Honors: Approved success criteria 3 and 5; dec_007–009; revision-pinned independent acceptance; design closeout contract; delegated implementation ownership..

- `dec_011` · 2026-12-28 · Epic Manager · **Feature publication dependency**
  Chose Route predecessor PR #390 publication and exact accepted-source verification to Feature 001 before Feature 003 retries dependent publication. Preserve the guarded publication workflow and existing performance acceptance holds; do not merge the predecessor merely to unblock publication..
  Rationale: In reply to TeamMessage feat_061_003:feat_061_003:publication-predecessor-pr-390-5650e6d73. Reviewed epic revision 81d21dc6416ef017d9ccfa649f6460cc6c5b70a0. Feature 003 reports publication failure at 5650e6d73 because the predecessor PR could not be verified: PR #390 is reported OPEN at c34ffd4efebed43589ed4fadf2203aa7fea30158 while the clean local Feature 001 source is e787bc189c8805a6abb3c8a5c7099eb4f73f1264, four commits ahead; Feature 003 descends from that local source. These are child-reported remote observations, not an Epic remote recheck. supervise_child confirms Feature 001 is completed and Feature 003 active, with no reported incidents; completed lifecycle status does not establish publication or acceptance. Feature 001 must reconcile the canonical accepted source, publish through its owning guarded workflow, and return exact remote head, target/base, current checks and merge status, or the concrete recovery blocker. Feature 003 must then verify predecessor lineage and retry through Cascade against its exact candidate, preserving accepted Tasks and closeout. No force-push, manual branch edit, bypass, merge authorization or acceptance waiver is granted. dec_007 and dec_008 remain in force; missing full-delivery pairs, <=5% overhead and independent review remain open. This coordination decision changes no runtime, persistence, interface, source symbol or C4 level; root DESIGN.md needs no edit because the authority/evidence contract is unchanged.
  Honors: Approved sequencing; dec_007, dec_008 and dec_010; exact-revision publication and independent acceptance; delegated Feature ownership..
## Amendment log

- 2026-12-25 · Task history discovery now uses one Git walk. Background sweeps skip verified completed direct deliveries even when checkouts remain registered. Execution records distinguish check setup, command time, SWE sessions and the latest merge wait. The War Room exposes attempt history and a per-Feature summary. Full workflow measurements, policy-safe reuse and independent acceptance remain open. See [delivery verification](../../epic_artifacts/epic_061_066_delivery_verification.md) for tested scope, limits and remaining acceptance work.
- 2026-12-25 · Narrowed delivery work to remaining measurements, convergence, reuse and acceptance. Required mock failure and recovery journeys in CI.
