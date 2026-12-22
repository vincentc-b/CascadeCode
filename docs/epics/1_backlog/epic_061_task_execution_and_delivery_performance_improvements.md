---
id: epic_061
title: Task execution and delivery performance improvements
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
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-astra
  epic_architect: gpt-6-astra
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  epic_manager: high
  epic_architect: high
  feature_lead: high
  feature_architect: high
  swe: medium
---
# Task execution and delivery performance improvements

## Intent

Reduce the elapsed time and resource cost of successful Cascade Task delivery, without reducing correctness, review quality, security, or recovery guarantees. Focus on the path from eligibility for dispatch to verified Task-to-Feature integration, including resolution of pre-dispatch blockers, system/tool overhead, agent work, validation, queue waiting, retries and architecture rendering.

A review of the ten most recent successful Tasks on December 1, 2026 reconstructed approximately 284 Task-minutes (including recoverable earlier execution attempts): 140 minutes outside agent sessions, 76 minutes of in-session time between tool calls, 62 minutes of validation-related tool time, and 7 minutes of other tool calls. The preceding ten Tasks were more architecture-heavy and spent roughly 55% of their elapsed time in validation, compared with 22% in the latest sample. These are wall-clock estimates, not exact CPU or model inference timings. The two cohorts are not like-for-like; two short Tasks lacked matching Codex transcripts.

Concrete observations motivate the scope: task_052_001_001 waited roughly 85 minutes outside its agent sessions after competing Feature edits blocked merging; task_060_001_001 had 11 merge refusals classified not_active before succeeding; task_055_004_002 spent roughly 41 minutes in repeated validation across five sessions; some 14-test pytest runs for task_060_001_001 took 1–4 seconds while the surrounding Cascade test calls took around 20 seconds. These are examples to investigate, not assumed universal root causes. Build on the current dirty-checkout and delegated-ownership recovery fixes rather than reimplementing them.

On December 22, 2026, Task `task_067_002_003` remained in backlog for over two hours after its prerequisite Task 002 merged successfully. Its dependencies were satisfied, all four execution slots were free, and no SWE execution had started. A read-only check of the dispatch validation returned `artifact_changed` because Task 002 had legitimately reconciled C4 and DESIGN.md evidence beyond the original Feature architecture proposal. The automation path did not publish that refusal or initiate owner recovery. The Feature’s scope approval was also stale after planning revised approved content, and ordinary active Features could not renew it through the existing approval path. These are distinct architecture and approval lifecycle failures that can leave otherwise eligible work indefinitely waiting.

The desired outcome is a faster, measurable delivery pipeline with fewer unnecessary repeated operations and clear operator-facing timing evidence.

### Success criteria

1. **Measure first and establish a comparable baseline.** Produce a reproducible, version-pinned benchmark covering at least ten representative successful deliveries or controlled Task scenarios, including a short unit-test Task, a larger test suite, a C4-intensive Task, a blocked/recovered merge, a dependency-ready Task refused before dispatch by stale architecture or approval evidence, and a Task resumed after a worker restart. Record environment, workload, model/provider and validation settings, sample coverage, end-to-end wall time, active agent time, validation/renderer time, orchestration/waiting time, operation counts, and retry counts. Compare the same workload before and after changes with median and tail latency, not just totals from unrelated historical Tasks.

2. **Eliminate avoidable waiting and repeated recovery (highest priority).** Trace and correct the causes of long gaps before dispatch and between delivery readiness and successful merge, including unchanged not_active/dirty-checkout blockers, parent-turn contention, stale delivery-generation handling and duplicate wakeups. A validated Task waiting on an unchanged prerequisite consumes no additional merge attempt and does not relaunch an agent, rerun its tests or move its checkout. Once the prerequisite is authoritatively resolved and the owner is idle, the next available supervisor sweep advances the original action exactly once. Changed heads or authority must use the existing guarded revalidation path. Cover clean delivery, dirty parent, stale generation, blocked parent, restart, concurrent/duplicate recovery requests and failure/refusal with regression tests. Preserve pending work, exact validation evidence, incident lineage, user changes and independent blockers.

   - **Reconcile architecture after legitimate Task delivery.** When an accepted child delivery changes Feature-owned C4 model, source contract or DESIGN.md artifacts pinned by the planning proposal, observe the resulting invalidation, retain the original reviewed evidence and route the exact current revision to the responsible Feature Architect for reconciliation and publication through the existing guarded workflow. Where the change requires additional review or human acceptance, surface that requirement and await its authoritative resolution. Once the necessary evidence is current, automatically dispatch the original eligible dependent Task exactly once. Preserve immutable historical review tuples, source/destination ownership, independent verification, and plan/architecture acceptance gates. Do not restore freshness by rewriting old digests or ignoring real artifact changes.
   - **Recover stale Feature approval during active work.** Distinguish delegated planning changes within approved scope from changes to scope, acceptance criteria or other approved material. Keep valid scope approvals usable across legitimate planning and child delivery. When an ordinary active Feature genuinely requires renewed approval, route the current scope and revision to the appropriate owner and provide the normal authorized renewal path, preserving the earlier approval and its history. Resume eligible work after the required approval is recorded and the architecture evidence is current. Preserve human authorization, exact corrective-Feature approvals, scoped holds and existing work rather than approving changes autonomously or forcing a return to backlog.
   - **Make dispatch refusals observable and recoverable.** Persist the actual refusal code, affected Task and Feature, authoritative revision/generation, accountable owner, required prerequisite, elapsed wait and progress through the existing recovery and War Room surfaces, including refusals that occur before an execution record exists. Route actionable architecture and approval failures through existing owner recovery, deduplicate unchanged refusals, avoid repeated paid turns or unproductive dispatch attempts, and re-evaluate when the relevant evidence changes. Distinguish an actual human decision wait from a recoverable system failure. Add a regression reproducing a three-Task Feature where the second Task merges changed architecture and the third is dependency-ready with a free slot but cannot dispatch, and independently exercise stale scope approval on an ordinary active Feature. Prove convergence through refreshed evidence and authorized approval where required, including restart, duplicate sweeps, unchanged blockers, concurrently changed artifacts, and continued refusal when genuine authorization or independent evidence is missing. Verify that an eligible Task starts once and preserves existing accepted deliveries and review history.

3. **Instrument platform overhead and remove verified hot spots.** Add bounded, durable, correlated timing records at the existing execution, provider, tool, test, validation and merge boundaries. Separate elapsed time into dispatch/queue wait, agent/provider non-tool time, tool/task subprocess wall time, pytest or other actual command runtime, test-wrapper/preflight and result-persistence overhead, Git operations, board/document scans, lifecycle/review gates, C4 render/cache stages, merge attempts and recovery waits. Distinguish wall-clock time from CPU time and overlapping work; model processing is an estimate unless reported directly. Include attempt identity, revision, operation outcome, coverage and unknown durations. Measure instrumentation overhead and address the highest-cost observed local operations (for example duplicate scans or avoidable waiting); do not assume pytest is responsible for wrapper latency.

4. **Avoid redundant expensive validation without weakening evidence.** Map repeated tests to their triggering validation/merge/recovery paths. Reuse a successful result only where the same deterministic validation contract and all relevant immutable input identities still match: deliverable/source tree, required target/base revision, exact command, selected test scope/configuration, effective interpreter/runtime, dependencies, execution environment and applicable policy. Keep the final merge/review authority and fresh-validation requirement where evidence changes or a command is not safely reusable. No failed, interrupted, incomplete, stale or unproven result may authorize delivery. Demonstrate that an unchanged eligible replay does not rerun the same expensive suite, while each relevant input change invalidates reuse and triggers a fresh scoped run. Report saved invocations and measured wall time; retain coverage, preserve or improve failure diagnostics, and test restart/replay and concurrent consumers.

5. **Reuse existing C4 render artifacts and reduce unnecessary rendering.** Trace cold and warm rendering, semantic diffs, architecture review publication and repeated browsing/validation calls. Reuse verified artifacts or join in-flight operations for the same immutable source closure, revision/provenance requirements, pinned renderer/image, schema and render settings. Prove that repeated equivalent requests do not launch duplicate validate/export/render operations; changed model/source inputs, renderer or settings produce fresh validated artifacts, and missing/corrupt/unverified artifacts never become cache hits. Retain source links, semantic identity, pinned-revision inspection and review/acceptance gates. Measure cold/warm latency, cache hits, renderer invocation count and resource consumption using actual supported rendering paths.

6. **Expose performance breakdown in War Room.** Add a compact per-Task view showing eligibility-to-dispatch waiting and refusal/recovery progress even before execution exists, dispatch-to-close duration, agent sessions/processing, validation and other tool time, orchestration/merge/recovery waits, and where available command runtime versus Cascade wrapper overhead. Include attempt history, outcome, timing coverage/unknown values, and overlapping intervals without double-counted totals. For recent successful Tasks, provide a comparable summary with median/tail timing, phase breakdown and leading bottlenecks, filters or cohort selection, and drill-down to existing evidence/attempt records. Keep reads bounded and usable on large boards; test normal completion, multi-attempt recovery, missing telemetry, no-session completion, in-flight Tasks, restart and pagination/scale. No secrets, raw prompts, credentials or unrestricted transcript payloads are exposed.

7. **Prove measurable performance improvements at unchanged quality.** Re-run the pinned benchmark after delivery. Demonstrate reduced redundant merge attempts, agent invocations, test invocations and renderer operations in their qualifying scenarios, and a material measured reduction in bottleneck wall time (planning target: at least 25% reduction in the targeted avoidable waiting/repeated-operation phases). Show no material regression in ordinary clean delivery or validation correctness, with a planning target of no more than 5% median instrumentation overhead on representative short Tasks. Record actual measured results, sample sizes, variance, caches and limitations; justify and obtain review for any revised thresholds rather than claiming unmeasured gains. Preserve all existing red-test, stale-evidence, approval, permission, human decision and architecture review gates. Supply focused automated regressions, a supported real end-to-end verification run, and an independent acceptance report.

8. **Reconcile design and architecture.** Assign ownership and sequence changes in the Epic plan, update the affected DESIGN.md requirements/decisions, timing and recovery flow diagrams, C4 source/semantic contract and source-linked Code views wherever the implementation changes their contracts. Validate/render the affected architecture, verify representative drill-down/source links and explicitly record justified no-change decisions for unaffected views. Do not rewrite historical evidence or treat successful rendering alone as acceptance.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Reuse existing Cascade execution records, queued delivery actions, recovery budgets/leases, validator and C4 cache/render contracts, board evidence and War Room read surfaces. Prefer focused changes based on measured hot spots, not a rewrite of the scheduler or a new general-purpose tracing/caching platform. Distinguish Task-owned implementation from Feature/Epic planning; do not perform competing work in parent checkouts. Preserve exact source/target and environment evidence, existing policy and authorization gates, durable deduplication, retry bounds, restart safety, local changes, and independent review. Do not bypass required tests, substitute synthetic results for real acceptance, silence failures, weaken security/isolation, or make arbitrary model/provider changes to claim a faster result. Instrumentation must be bounded, privacy-preserving and backward compatible; missing historical timings are explicitly unknown. No new dependencies without the existing per-dependency authorization. Scope the work to performance, observability and convergence of Task admission, execution and delivery, including Feature-owned evidence recovery that blocks dependent Tasks; broader UI redesign, provider selection policy and unrelated architecture refactors are non-goals.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-01 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
