---
id: feat_061_001
title: Measure complete Task delivery journeys and expose bounded bottleneck evidence
tier: feature
status: completed
parent: epic_061
children:
- task_061_001_001
- task_061_001_002
- task_061_001_003
- task_061_001_004
- task_061_001_005
- task_061_001_006
- task_061_001_007
- task_061_001_008
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 6b8a05e348f5d35a44c3d9cb3be9a76ac22fb650
created: '2026-12-27'
updated: '2026-12-27'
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
approved_at: '2026-12-27T03:48:17.800897+00:00'
---
# Measure complete Task delivery journeys and expose bounded bottleneck evidence

## Parent Epic

epic_061. Own success criterion 1 and the baseline and instrumentation overhead portions of criterion 5. The existing timing and history batching in [Task design](../../../cascade/task/DESIGN.md#task-validation-timing) and [War Room design](../../../cascade/war_room/DESIGN.md#attempt-timing-on-the-task-board) are the starting contract.

## Scope

Correlate eligibility and pre-dispatch refusal, queue and recovery waits, provider time outside tools when observable, tool and command runtime, wrapper and persistence overhead, Git and board scans, review, merge and render stages for an immutable Task attempt. Reuse existing execution and recovery records and existing board batching. Bound new writes, histories and payloads; redact command output, provider prompts and secrets. A missing source is unknown, not zero. Mark estimated intervals and overlap; never sum overlapping spans into elapsed time.

Define a reproducible baseline and ten matched scenario pairs before performance changes. This Feature establishes the protocol and captures baseline evidence. The integrated comparison and final improvement claim belong to feat_061_005.

## Acceptance

- Pin baseline revision and later candidate revision, provider/model, host or runner, Python and dependency identity, validation command and configuration, C4 renderer/cache state and scenario inputs. Retain raw observations, invocation counts and refusal reasons. Ten pairs cover: short clean delivery, large suite, cold C4, warm C4, stale approval refusal, architecture refusal, blocked merge, review repair, restart after queued work, and concurrent contention. Match each pair on input and environment; identify unmatched runs.
- For each cohort show eligible sample size, missing-data count, median, nearest-rank p95 and variance of observed wall time, plus measured stage spans and overlap/estimate labels. Exclude incomplete or incomparable runs from comparative statistics without hiding them from evidence. Report short-Task instrumentation overhead separately; the Epic threshold is at most 5% median, without claiming it from a microbenchmark.
- Measure short-clean overhead with repeated, matched full Task deliveries in an isolated test workspace at one pinned candidate revision. Use a narrow enabled/disabled setting that leaves the delivery path and inputs identical, retain raw wall times, invocation counts, configuration and environment fingerprints, and report median overhead against the 5% threshold. If authorized provider or forge delivery cannot run, label the threshold unverified and keep fixture timings separate.
- Large-board checks cover in-flight, historical, retried and sessionless Tasks, bounded reads and payload size. Evidence drill-down gives reason, owner and next action without per-row network calls or validation/render side effects.
- War Room Operate mode uses existing product/visual tokens and keyboard behavior. At 390, 768 and 1440px, verify loading, empty, partial, error, stale, in-flight, retried and historical states; focus order, labels and disclosure. UI implementation and separate independent UI verification Tasks carry skills/ui-design/SKILL.md in persisted metadata. The pinned upstream Impeccable archive/engine are unavailable in this checkout; use the adapter's degraded path and record the actual guidance and evidence limits. No installation is authorized.
- Independent review checks the integrated candidate and its actual revision, including source contracts, timing semantics, rendering, browser behavior and overhead evidence. This Feature does not assert the Epic's 25% improvement target or a supported real end-to-end acceptance run.

## Data structures

Keep the lifecycle-root execution ledger as the attempt authority. Correlation key: Task ID plus immutable attempt number and a durable attempt/generation identifier where the existing owner supplies one. A bounded stage observation carries stage name, observed UTC endpoints or monotonic elapsed duration, source, quality (measured/estimated/unknown), overlap group, optional reason/owner/next-action reference, and revision/configuration fingerprint. Never reconstruct a monotonic start across processes. Historical rows lacking an identity or endpoint remain explicitly partial. Persist only the small observations needed for restart and drill-down; derive cohort statistics from bounded current projections.

The scenario manifest records scenario ID, baseline/candidate revision, input and environment fingerprint, provider and validation settings, cold/warm state and raw result references. It does not authorize a check, merge or review.

## API contracts

Use the current batched board projection as the operator read boundary. Extend its allowlisted execution/evidence fields and bounded cohort summary; retain the focused-board filter and one-ledger-read behavior. An optional selected-attempt detail request may read bounded evidence by Task and attempt identity, with explicit missing/stale/error responses; it must not trigger work. The browser presents labels for measured, estimated, unknown and overlapping values and never computes authority from timing. Existing Task write interfaces preserve attempt fencing and lifecycle authorization.

## Logic flow

~~~mermaid
sequenceDiagram
    participant W as Watchdog
    participant E as Task execution ledger
    participant A as Agent and tools
    participant R as Review and merge
    participant U as War Room
    W->>E: Record eligibility or refusal with attempt identity
    W->>E: Queue authorized attempt
    A->>E: Record bounded session, tool and command observations
    A->>R: Hand off validated commit
    R->>E: Record review and merge outcome or blocked wait
    U->>E: Read bounded projection and matched cohort
    alt Interrupted or retried
        W->>E: Recheck persisted owner and generation
        E-->>U: Preserve partial/unknown spans and distinct attempts
    end
~~~

## Architecture and verification plan

### Diagram impact inventory

| Level / view key | Owner, source anchors and change | Verification |
|---|---|---|
| Landscape `cascade-landscape`; context `cascade-context` | Feature Architect reviews; unchanged because no new actor, provider, forge or trust boundary is proposed. | Trace operator/provider/forge flow and refusal; record no-change result. |
| Containers `cascade-containers` | Feature Architect reviews; existing local supervisor, War Room and repository ledger stay in place. | Trace write, restart read and board projection; do not imply OS isolation. |
| Components `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components`, `cascade-delivery-components` | Feature Architect reviews Task/Agent/Watchdog/War Room ownership and evidence handoff; update only changed collaboration. | Trace normal, refusal, interrupted and retry paths against source. |
| Code `cascade-task-code` | Instrumentation Task: `cascade/task/execution.py::{mark_queued,mark_running,execution_views}`, `cascade/task/git_tools.py::swe_run_tests`; add actual new stage writer/read symbols and source contract. Measurement Task owns any narrow instrumentation enable/disable entry point. | Validate declaration kinds, source links, attempt fencing, restart and matched on/off delivery behavior. |
| Code `cascade-agent-code`, `cascade-watchdog-code` | Instrumentation Task: `cascade/agent/{graph_turn.py,provider_metering.py}` and `cascade/watchdog/dispatch.py::_dispatch_task`; add actual provider/tool and eligibility symbols. | Compare stage evidence to command/session receipts and refusal paths. |
| Code `cascade-dashboard-code` | Projection and UI Tasks: `cascade/war_room/serialize.py`, `cascade/war_room/static/war_room.js::{renderTaskCohort,appendTaskTiming}`; add actual projection and drill-down symbols. | Validate bounded board reads, navigation to Code, Level up, deep-link restoration and pinned source opening. |
| Supplementary behavior | Task, Agent and War Room designs own normal/interrupted/retried timing and cohort flows. | Follow persistence and failure gates; validate model/source contract and supported local render. |

Current C4 components and Code views already identify the runtime boundaries and source anchors. New symbols are assigned to the named implementation Tasks; those Tasks reconcile model.dsl, views.dsl and workspace.contract.json with real declarations and verify a context → container → component → Code path. Warm navigation must reuse artifacts and keep render bounds. The planning design proposal in this checkout documents current Task and War Room boundaries; no new code symbol exists to bind yet. The model remains unchanged at planning because the affected components and relationships already exist.

### UI experience and evidence

Audience: operator locating a delivery bottleneck and its accountable owner. Operate flow: select a comparable cohort, identify a slow stage, open an attempt, inspect reason/owner/next action. Affected surface is the existing Task board timing disclosure and cohort summary; reuse PRODUCT.md, cascade/war_room/UI-DESIGN.md and shared styles. UI Task owns the presentation; the final independent Task verifies the delivered revision with rendered states and responsive/keyboard evidence. Record the unavailable upstream pin and degraded guidance honestly.

### Planning review

Reviewed DESIGN.md and cascade/{task,agent,watchdog,war_room}/DESIGN.md against existing execution, provider, dispatch, serialization and browser sources; reviewed the pinned model, views and semantic contract at the current revision. The Task and War Room designs receive source-linked current-boundary clarification in this checkout. The other designs and all C4 levels have no planning change because the proposal keeps current runtime/data/component boundaries and no new source declaration exists. Before Feature completion, reconcile every level and the changed designs against the integrated diff, validate links and source contract, render supported views, and trace normal and failure/restart behavior. Interactive navigation and performance are implementation acceptance evidence, not planning claims.

## Task breakdown
- task_061_001_008
- task_061_001_007
- task_061_001_006
- task_061_001_005
- task_061_001_004
- task_061_001_003
- task_061_001_002
- task_061_001_001

1. Pin ten matched scenario definitions and baseline evidence before code changes; record input/environment/validation and raw observations.
2. Add bounded, attempt-fenced execution, provider/tool, command, Git, review/merge and recovery stage observations with focused tests and native Code/source-contract updates.
3. Add bounded board and cohort projections, missing/overlap semantics, detail read contract and large-board tests; update native Dashboard Code view.
4. Extend the existing War Room timing surface in Operate mode and verify required states, responsive layouts and keyboard behavior; carry the UI adapter skill.
5. Run the controlled short-clean delivery comparison after instrumentation is delivered and before accepting Feature-level overhead evidence. Task 008 owns any measurement setting and raw receipts.
6. Independently verify the delivered integrated UI and Task 008 measurement at the exact candidate revision, including architecture navigation and short-Task overhead; carry the UI adapter skill.

Tasks follow this order so the protocol precedes implementation and the independent check observes the delivered UI revision.

## Risks & upward questions

Provider outside-tool time may be unobservable with a given adapter; report it unknown or estimated with provenance. Existing historical attempts and sessionless work may lack endpoints; retain them as partial evidence. The upstream UI archive/engine are absent from this checkout, so native guidance execution is unavailable unless an already approved local input becomes accessible; no acquisition is implied. Real provider/forge latency and the final Epic improvement comparison remain with feat_061_005. The short-Task instrumentation threshold remains a Feature acceptance check; absent authorized matched full-delivery runs, report it as unverified rather than passing from fixture timings.

## Decision log

- `dec_001` · 2026-12-27 · Feature Architect · **Scope**
  Chose Use the existing attempt ledger and batched board projection for bounded stage observations and drill-down..
  Rationale: This preserves immutable attempt ownership, restart behavior and board read costs while exposing the missing intervals.
  Honors: Epic success criterion 1 and existing Task/War Room timing contracts..

- `dec_002` · 2026-12-27 · Feature Architect · **Architecture and verification plan**
  Chose Pin ten matched scenario definitions and baseline evidence before instrumentation or performance changes..
  Rationale: A fixed protocol makes later integrated comparisons attributable and identifies absent or incomparable data.
  Honors: Epic success criteria 1 and 5; feat_061_005 owns the final improvement comparison..

- `dec_003` · 2026-12-27 · Feature Lead · **Architecture and verification plan**
  Chose Assign the matched short-clean full-delivery overhead comparison to a separate measurement Task with a narrow on/off setting at one candidate revision..
  Rationale: Task 007's local execution-ledger fixture omits provider and forge delivery, and the current candidate has no supported on/off configuration. The fixture cannot establish the Feature's median overhead threshold.
  Honors: Epic success criterion 5 and the Feature acceptance requirement for short-Task instrumentation overhead; retain fixture evidence as microbenchmark only..

## Closeout

Completed child work: `task_061_001_003` (Project bounded bottleneck cohorts and attempt evidence), `task_061_001_004` (Extend War Room Task timing and evidence drill-down), `task_061_001_005` (Independently verify integrated timing and War Room evidence), `task_061_001_006` (Pin matched delivery scenarios and capture baseline evidence), `task_061_001_007` (Instrument bounded Task journey stages and attribution), `task_061_001_008` (Measure matched short-clean Task instrumentation overhead). Reconciled child cancellations: `task_061_001_001` (Pin matched delivery scenarios and capture baseline evidence), `task_061_001_002` (Instrument bounded Task journey stages and attribution).
