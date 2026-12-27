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
updated: '2026-12-27'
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

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Reuse existing Cascade execution records, queued delivery actions, recovery budgets/leases, validator and C4 cache/render contracts, board evidence and War Room read surfaces. Prefer focused changes based on measured hot spots, not a rewrite of the scheduler or a new general-purpose tracing/caching platform. Distinguish Task-owned implementation from Feature/Epic planning; do not perform competing work in parent checkouts. Preserve exact source/target and environment evidence, existing policy and authorization gates, durable deduplication, retry bounds, restart safety, local changes, and independent review. Do not bypass required tests, substitute synthetic results for real acceptance, silence failures, weaken security/isolation, or make arbitrary model/provider changes to claim a faster result. Instrumentation must be bounded, privacy-preserving and backward compatible; missing historical timings are explicitly unknown. No new dependencies without the existing per-dependency authorization. Scope the work to performance, observability and convergence of Task admission, execution and delivery, including Feature-owned evidence recovery and the transition to independent Feature acceptance and review publication. The approved risk-based Task review and consolidated Feature review model is the intended adjustment to review timing and ownership. Retain required validation, independent acceptance and human approval. Broader UI redesign, provider selection policy and unrelated architecture refactors are non-goals.

## Core dependencies

To be identified during epic planning.

## Feature breakdown
- feat_061_005
- feat_061_004
- feat_061_003
- feat_061_002
- feat_061_001

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-01 · Human · Brief approved through merge request review.

## Amendment log

- 2026-12-25 · Task history discovery now uses one Git walk. Background sweeps skip verified completed direct deliveries even when checkouts remain registered. Execution records distinguish check setup, command time, SWE sessions and the latest merge wait. The War Room exposes attempt history and a per-Feature summary. Full workflow measurements, policy-safe reuse and independent acceptance remain open. See [delivery verification](../../epic_artifacts/epic_061_066_delivery_verification.md) for tested scope, limits and remaining acceptance work.
- 2026-12-25 · Narrowed delivery work to remaining measurements, convergence, reuse and acceptance. Required mock failure and recovery journeys in CI.
