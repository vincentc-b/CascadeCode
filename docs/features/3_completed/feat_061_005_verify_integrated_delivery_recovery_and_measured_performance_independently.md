---
id: feat_061_005
title: Verify integrated delivery recovery and measured performance independently
tier: feature
status: completed
parent: epic_061
children:
- task_061_005_001
- task_061_005_002
- task_061_005_003
- task_061_005_004
- task_061_005_005
- task_061_005_006
depends_on:
- feat_061_002
- feat_061_003
- feat_061_004
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: d49a492b1a1d59274c02523046488466244de289
created: '2026-12-27'
updated: '2026-12-29'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 09f26c1fd096527894be05b88786750d27b1a6f3
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:e46ec081e39073befd2cd31c27ea2cba642731fdba2a62e40258252129543110
approved_at: '2026-12-28T19:50:38.069598+00:00'
---
# Verify integrated delivery recovery and measured performance independently

## Parent Epic

epic_061. Own success criterion 5 and the required mock end-to-end regression matrix without changing approved thresholds or the independent acceptance boundary.

## Scope

Extend [the scripted delivery journey](../../../tests/lifecycle/test_approval_to_rollup_scenario.py) and [Recovery contract CI](../../../.github/workflows/recovery-contract.yml) using disposable real Git repositories and production dispatch, validation, review, merge, rollup and War Room paths with deterministic agents and forge responses. Keep the clean control; exercise delivered Features 001–004 together. Replay the pinned pre-change baseline revision f3c6a1414ee9e85e0496914566f67f51ba10e255 from the [scenario manifest](../../task_artifacts/task_061_001_001/scenario-manifest.json). No product runtime or generic performance platform is planned.

## Acceptance

- Verify predecessor publication against actual delivered revisions and available CI, review and target-integration receipts. Feature completion and local PR history do not by themselves establish release evidence. Assess Feature 004's 12 passing acceptance scenarios and 100-pass/3-baseline-failure wider run. Route material defects to original owners.
- Cover stale approval and architecture refusal, blocked dispatch/merge, missing or stale validation, cross-Task regression on integration, rejected review authority, failed independent review, same-head conflict repair, changed target, queued-work restart and concurrent retries. On each failure assert stored reason, owner, next action and War Room state. Repeat unchanged sweeps, restart from persisted state and race retries; assert no redundant work or premature publication. Resolve only the authorized failed prerequisite and verify one continuation with exact review identity and receipts.
- Capture at least ten eligible matched **full-delivery** before/after pairs across declared cohorts, pinning scenario input, revisions, provider/model, host, dependencies, validation, renderer/cache and contention. Exclude fixture-only, shared, unmatched and incomplete runs from statistics while retaining them with reasons. Report sample size, missing data, median, nearest-rank p95, population variance, raw wall intervals, stage quality/overlap, cache state, retries, merge attempts, test/render calls and agent turns. Never sum overlapping stages as elapsed time.
- Compare avoidable waiting/repeated work to the >=25% improvement target. Separately run repeated matched short-clean full deliveries at one candidate revision with CASCADE_TASK_JOURNEY_OBSERVATIONS enabled and disabled, preserving delivery and authorization behavior, and compare median overhead to <=5%. One-pair samples and microbenchmarks cannot establish either threshold. Threshold changes require Epic amendment review.
- Include a supported real end-to-end provider/forge run and an independent acceptance report at the exact integrated revision, covering validation correctness, C4 navigation/pinned source/warm reuse and normal, failure, restart and isolation behavior. Provider/forge access and run authorization are separate release prerequisites; if unavailable, label affected acceptance unverified.

## Data structures

A bounded Feature evidence artifact holds raw records keyed by scenario and pair. Each side records source/target revisions, environment/provider/validation/renderer fingerprints, cache and contention state, wall endpoints, measured/estimated/unknown stage provenance and overlap, invocation counts, result and exclusion reason. Statistics derive only from eligible full-delivery records. Existing execution, recovery, review and C4 ledgers remain authoritative.

## API contracts

The harness calls existing production dispatch, validation, review and rollup entry points and reads canonical War Room projections. It adds no approval service, receipt schema or production API. Changes to significant test entry points require exact model source bindings and contract updates.

## Logic flow

~~~mermaid
sequenceDiagram
    participant H as Disposable harness
    participant P as Production delivery paths
    participant G as Git and durable ledgers
    participant W as War Room
    H->>G: Seed pinned input and record identity
    H->>P: Run clean or failed prerequisite
    P->>G: Persist attempt, refusal or validation
    H->>W: Assert reason, owner and next action
    H->>P: Repeat sweep, restart and race retry
    H->>P: Resolve only authorized prerequisite
    P->>G: Continue original review and rollup once
    H->>G: Compare eligible raw full deliveries
~~~

## Architecture and verification plan

### Diagram impact inventory

Source: [C4 model, views and contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/). [Root delivery design](../../../DESIGN.md#delivery-evidence-boundaries) owns cross-module evidence; [shared](../../../cascade/DESIGN.md#delivery-and-review-boundaries), [Task](../../../cascade/task/DESIGN.md), [Watchdog](../../../cascade/watchdog/DESIGN.md), [Feature](../../../cascade/feature/DESIGN.md), [Workspace](../../../cascade/workspace/DESIGN.md), [War Room](../../../cascade/war_room/DESIGN.md) and [Boss](../../../cascade/boss/DESIGN.md) own local behavior.

| Level/view | Owner, proposed impact and source anchors | Verification |
| --- | --- | --- |
| Landscape cascade-landscape; context cascade-context | Root design. No actor, external system or trust boundary changes for test-only work. | Trace scripted and real-provider authority; document unchanged boundary. |
| Containers cascade-containers | Root design. Supervisor, repository evidence, War Room and test-only Delivery verification container remain; no runtime, persistence or OS isolation boundary moves. | Trace disposable Git/ledger writes and restart reads. |
| Components cascade-supervisor-components, cascade-team-components, cascade-delivery-components, cascade-war-room-components | Root and local designs. Existing Scripted Feature delivery invokes Watchdog/Task/Feature/Review/Boss and reads War Room. Update test component relationships only if implementation warrants. | Trace clean and refused execution, exact validation, review rejection, recovery and rollup. |
| Code cascade-delivery-code | Task 1 owns any significant measurement entry point under tests/lifecycle; Task 2 owns new scenario functions in tests/lifecycle/test_approval_to_rollup_scenario.py. Existing lifecycle_scenario, _scripted_swe, _close_feature_review_and_rollup and test_lifecycle_approval_to_rollup_system_scenario are source anchors. Update model.dsl, views.dsl and workspace.contract.json for actual significant declarations, kind, parent and source link. | Validate contract and local render; navigate context → container → component → Code, Level up and deep-link restoration; open pinned source. |
| Code cascade-task-code, cascade-watchdog-code, cascade-feature-code, cascade-workspace-code, cascade-dashboard-code, cascade-approval-code | Original owners retain mark_queued, _dispatch_task, prepare_feature_publication, C4RenderScheduler, C4ArtifactRenderer and materialize_exact_merge_candidate. This verification scope does not change production owners. | Inspect delivered symbols, isolation and failure behavior; route stale binding or runtime defects to owner. |
| Supplementary behavior | Root sequence above and local design diagrams own persisted admission, refusal, restart/replay and exact review. Test assertions alone do not change production flow. | Trace one normal and one failure/restart path against source and receipts. |

### UI experience and independent evidence

The existing War Room Task evidence and architecture explorer serve an engineering operator in Operate mode. At 390/768/1440 px, independently review realistic ready, pending, stale, missing, corrupt and failed states; readable reason/owner/next action, keyboard focus and exact source navigation. Task 4 carries skills/ui-design/SKILL.md. PRODUCT.md and cascade/war_room/UI-DESIGN.md supply conventions. Feature 003 Chromium evidence is a prior sample, not final-revision proof. Record unavailable approved Impeccable inputs; source/browser fallback must not be reported as native checks.

### Planning review

Reviewed DESIGN.md, cascade/DESIGN.md and affected child designs against current source and the focused root design proposal. The existing model has the test-only container, delivery component and native cascade-delivery-code view with real source anchors. The proposal clarifies persistent evidence and restart behavior in root DESIGN.md. No C4 edit is justified before new significant declarations or relationships exist. Tasks own exact post-implementation bindings. Before closeout, validate source contract, supported local render, links and normal/failure traces; record actual checks and gaps.

## Task breakdown
- task_061_005_006
- task_061_005_005
- task_061_005_004
- task_061_005_003
- task_061_005_002
- task_061_005_001

1. Replay the pinned pre-change full-delivery baseline and establish raw matched-pair capture without promoting prior fixtures.
2. Extend the production-path mock end-to-end regression matrix and Recovery contract CI, preserving the clean control.
3. Run candidate/baseline comparison, short-clean on/off overhead and supported real run; publish raw results and threshold dispositions.
4. Independently assess the exact integrated revision, C4/UI evidence, predecessor publication, regression/measurement receipts and findings.

## Risks & upward questions

The baseline manifest has zero eligible full-delivery pairs; Feature 003 offers one-pair local samples. Old-revision replay may expose incompatibility, which remains visible. Feature 004's three broader-suite failures reproduce on its pre-change revision and remain an acceptance limitation. The mint/boot pinned-symbol gap belongs to its original architecture owner. Real provider/forge access and authorization can leave thresholds and supported real-run acceptance unverified. No installation or release acceptance follows from this plan; material parent-contract changes require an Epic amendment.

## Decision log

- `dec_001` · 2026-12-28 · Feature Lead · **Integrated acceptance**
  Chose Hold release acceptance for the integrated Feature 005 candidate at 221d3ed8240476383d9920af90f7b50c73515f4d.
  Rationale: Independent report docs/task_artifacts/task_061_005_004.md found 0/10 eligible matched full-delivery pairs, no qualifying short-clean on/off pair, and no sanctioned supported real provider/forge run. At the integrated HEAD, 198 delivery-capture/C4 source tests pass while tests/feature/test_review_generations.py::test_external_source_observation_is_append_only_and_generation_bound fails on identical repeated evidence. GitHub PR #390 is merged with successful Recovery contract; PRs #391–393 have successful checks but remain open, and #391 reports DIRTY merge status. Exact target-integration and publication receipts for the combined tree remain absent.
  Honors: Preserves the approved >=25% improvement, <=5% overhead, ten matched full-delivery pairs, supported real-run, independent assessment and publication boundaries. Routes product defects and predecessor PR status to their original owners; grants no release, merge or live-run authority.

- `dec_002` · 2026-12-28 · Feature Lead · **Delivery Code browser fixture**
  Chose Retain the targeted pinned-source browser proof for capture_delivery and document the stock lifecycle fixture input gap for delivery-verification follow-up.
  Rationale: The independent Chromium probe opened capture_delivery only after tests/lifecycle/test_delivery_capture.py was copied into its disposable fixture. The stock browser fixture copies the lifecycle scenario and conftest but omits the new helper, so its default selector does not regress that node. At the integrated revision, the C4 source contract and delivery-capture tests pass (198 tests), and the independent temporary fixture demonstrated context-to-Code, deep-link reload, pinned source and Level up. A persistent browser-fixture expansion is a future regression-coverage correction, not a claim of missing current source navigation.
  Honors: Keeps the approved Feature scope and test maintenance proportional; retains this limitation in the independent report and makes no claim that the stock browser selector covers capture_delivery.

## Closeout

Completed child work: `task_061_005_001` (Replay pinned full-delivery baseline and capture matched evidence), `task_061_005_002` (Prove integrated recovery and acceptance through production-path lifecycle regressions), `task_061_005_003` (Measure matched integrated deliveries and short-Task overhead), `task_061_005_004` (Independently verify integrated recovery, performance, C4 and UI acceptance).

<!-- cascade-feature-repair: action_id=feature_repair:feat_061_005:ac4f4936a7c357969d2db53c generation=1 -->
