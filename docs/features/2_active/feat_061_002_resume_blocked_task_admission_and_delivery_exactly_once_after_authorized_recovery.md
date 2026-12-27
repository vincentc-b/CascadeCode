---
id: feat_061_002
title: Resume blocked Task admission and delivery exactly once after authorized recovery
tier: feature
status: active
parent: epic_061
children:
- task_061_002_001
- task_061_002_002
- task_061_002_003
- task_061_002_004
depends_on:
- feat_061_001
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
approved_at: '2026-12-27T03:48:19.476450+00:00'
---
# Resume blocked Task admission and delivery exactly once after authorized recovery

## Parent Epic

epic_061

## Scope

## Scope
Own epic_061 success criterion 2. Reproduce task_067_002_003's three-Task architecture-refresh stall. Extend existing dispatch refusal records, pending actions, leases and recovery budgets; retain original Task/action identity. Cover owner artifact refresh separately from stale scope approval, delegated edits and authorized renewal.

## Acceptance
Exercise inactive/busy/dirty parent, stale delivery generation, changed target and concurrent updates. Unchanged blockers add zero merge attempts, tests or agent turns and preserve HEAD/index/untracked changes. First eligible sweep after authorized resolution advances original action once, revalidates changed inputs and preserves unrelated holds/review history. Restart and race duplicate retries using real Git and production dispatch/rollup with deterministic providers; assert stored reason, owner, next action and War Room state. Unauthorized renewal remains blocked.

## Architecture and verification plan

### Contract and sequencing

Keep the original Task and `task_id:queued_merge` action as the unit of recovery. Admission refresh and delivery retry are distinct gates. A missing or stale owner-published architecture artifact routes one Feature Architect refresh per material generation; stale scope approval remains an operator gate. Delegated planning edits alone must retain current scope authority. A refused or unchanged observation must preserve the Task checkout and finite action budget. Once an authorized prerequisite changes, the ordinary dispatcher or queued-delivery sweep rechecks current owner, dependency, approval, plan artifacts, source/target heads, clean target, exact validation and lease before claiming one attempt. The War Room reads canonical refusal and action projections; it does not trigger work.

### Diagram impact inventory

| Level / view key | Owner, source anchors and impact | Verification |
| --- | --- | --- |
| `cascade-landscape`, `cascade-context` | Root DESIGN.md; no new person, provider, forge or trust boundary. Recovery remains in the local supervisor. | Trace the existing operator approval and Feature Architect authority; record unchanged views against the diff. |
| `cascade-containers` | Root DESIGN.md; existing supervisor, repository ledger and War Room process boundaries remain. No new persistence service or OS isolation. | Trace ledger write, queue replay and read projection across restart. |
| `cascade-supervisor-components`, `cascade-team-components` | cascade/watchdog/DESIGN.md and cascade/feature/DESIGN.md; refine Watchdog admission, Feature owner refresh and Task action collaboration only if implementation changes their relationship. | Confirm authority and component links in native views. |
| `cascade-war-room-components`, `cascade-delivery-components` | cascade/war_room/DESIGN.md and root delivery design; no new UI surface or test container. Existing board state must expose reason, owner and next action. | Inspect read projection and scenario evidence; update view only if its collaboration changes. |
| `cascade-watchdog-code` | cascade/watchdog/DESIGN.md; `dispatch.py::_dispatch_task`, `_record_task_planning_wait`, `_refresh_task_parent_pin`; any new admission helper belongs here. | Bind exact new symbols and declaration kinds, source contract and normal/refusal/restart path. |
| `cascade-feature-code` | cascade/feature/DESIGN.md; `recovery.py::{recovery_status,retry_task,recover_task}`, `readiness_evidence.py::{_scope_body,approval_evidence}`; any new owner continuation helper belongs here. | Prove stale approval, delegated edits and authorized renewal remain distinct. |
| `cascade-task-code`, `cascade-workspace-code` | cascade/task/DESIGN.md and cascade/workspace/DESIGN.md; `action_recovery.py::{resume_action,rearm_clean_target_task_action}`, `task_rollup.py::{retry_pending_task_merges,_resume_queued_merge}`, Workspace target preflight. New eligibility/checkpoint symbols must be bound to their actual component. | Check stable action ID, attempt/budget fencing, exact validation, changed heads and clean checkout. |
| Supplementary behavior | Watchdog and Task owning designs; admission refusal and queued-merge state diagrams, normal continuation, failure and restart. | Trace persisted generations and first eligible sweep against source and tests. |

Planning proposal commit `9301dfb930ec03b29cbc64be4f7266b584ee8c27` clarifies the current admission-to-delivery seam in `cascade/watchdog/DESIGN.md` and the existing `_record_task_planning_wait` Code node. Current source-contract validation passes for 27 views. Existing Code nodes already link the current entry points; Tasks must reconcile new or changed symbols and descriptions with implementation, update `model.dsl`, `views.dsl` and `workspace.contract.json` as needed, then validate and locally render. Acceptance includes context → container → component → Code navigation, Level up, deep-link restoration, pinned source opening, and warm-render reuse within existing bounds. A successful render alone is insufficient.

### Verification protocol

Use a temporary real Git repository with production Watchdog dispatch, Feature recovery, Task action ledger and queued rollup; deterministic providers and forge responses may replace external effects. Reproduce a three-Task sequence in which the second delivery changes approved architecture while the third is ready. Record the first refusal, unchanged sweep, owner artifact refresh, stale approval, delegated edit and authorized renewal separately. Exercise inactive, busy and dirty parent, stale delivery generation, changed target, simultaneous retries and process restart. Assert Task/action IDs, attempt and budget counts, execution ledger, queue events, HEAD/index/untracked bytes, validation and merge invocations, and War Room reason/owner/next action. Use feat_061_001's pinned measurement settings to report saved repeated work; do not change its cohort protocol or Feature acceptance policy. Review owning designs and all C4 levels against the final integrated diff before publication.

## Data structures

Use the existing Task execution ledger `dispatch_blocker`, Feature queue event generation, queued action metadata/attempts, and incident budget/lease records. Any new fingerprint must be derived from material current evidence, bounded, and stable across restart; it must not contain mutable presentation timestamps. Persist no second Task or action identity.

## API contracts

`dispatch_task` and `retry_task` retain their current authorization and return shape. The Feature owner refresh route is a request, not approval. `retry_pending_task_merges` retains the queue and returns only completed Task IDs. Existing action resume and Workspace preflight remain the sole merge admission path. Failure responses must identify the current reason and accountable owner without clearing historical attempts.

## Logic flow

```mermaid
flowchart TD
  Sweep[Canonical Task sweep] --> Evidence{Current architecture?}
  Evidence -->|no| Refresh[Record blocker and one owner refresh request]
  Evidence -->|yes| Approval{Current scope authority?}
  Approval -->|no| Operator[Record operator renewal wait]
  Approval -->|yes| Dispatch[Dispatch original Task after all gates]
  Refresh --> Sweep
  Operator --> Sweep
  Dispatch --> Queue[Original queued merge action]
  Queue --> Eligible{Owner, lease, heads, validation and target current?}
  Eligible -->|no| Wait[Retain action, checkout and budget]
  Wait --> Queue
  Eligible -->|yes| Claim[Claim original action once]
  Claim --> Merge[Merge and preserve receipt/history]
```

## Task breakdown
- task_061_002_004
- task_061_002_003
- task_061_002_002
- task_061_002_001

1. Make Watchdog Task admission/refusal and Feature owner refresh generation aware; preserve separate architecture, approval and checkout blockers with unchanged-sweep idempotence. Own Watchdog/Feature design and native Code reconciliation.
2. Make queued Task delivery resume the original action only after current owner, head, validation, lease and target preflight; preserve history and holds on refusal. Own Task/Workspace design and native Code reconciliation.
3. Add the real-Git three-Task, restart and duplicate-retry regression matrix and War Room projection assertions across both boundaries. Reconcile final C4/design diff and record measured avoided invocations. Depends on the first two Tasks.

Each implementation Task owns focused tests for changed behavior. The third Task supplies system-level interaction evidence without duplicating unit coverage.

## Risks & upward questions

The existing architecture publication and scope approval are separate receipts. If the implemented design requires changing approval or review policy, stop at the current gate and propose an Epic amendment. An unavailable pinned local renderer limits interactive navigation evidence; report that exact gap without fabricating a pass.

## Decision log

None yet.

- `dec_001` · 2026-12-27 · Feature Architect · **Architecture and verification plan**
  Chose Keep the original Task and queued-merge action as the recovery identity; separate architecture refresh from approval renewal..
  Rationale: The existing dispatch, action ledger, and finite budget already supply durable identity. A second recovery path would permit duplicate attempts or bypass current approval and validation checks.
  Honors: epic_061 success criterion 2 and existing Task, Feature, and Watchdog authority gates.

## Closeout

Completed child work: `task_061_002_001` (blocked admission and owner refresh), `task_061_002_004` (queued delivery and restart replay), and `task_061_002_003` (integrated recovery regression). `task_061_002_002` was cancelled and replaced by Task 4 after its review found a replay gap.

The integrated review traced `cascade/watchdog/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/task/DESIGN.md`, `cascade/board/DESIGN.md`, and `cascade/boss/DESIGN.md` against the final source diff, and checked their interfaces with `DESIGN.md`, `cascade/DESIGN.md`, and `cascade/workspace/DESIGN.md`. Landscape, context, containers, Workspace, and War Room architecture remain accurate because the diff adds no actor, runtime, persistence service, isolation boundary, Workspace preflight change, or UI surface. The existing component and native Code views retain their semantic IDs and source bindings; `model.dsl` updates the affected Code descriptions. Task 3 verified the 27-view source contract, local render, context-to-Code navigation, Level up, deep-link restoration, pinned source opening, and warm artifact reuse. Its detailed checks and timings are in `docs/task_artifacts/task_061_002_003/closeout.md`.

The real-Git three-Task journey verifies one owner refresh, separate stale approval and authorized renewal, unchanged sweeps, changed-head revalidation across fresh processes, dirty-target preservation, and one merge of the original action and retained trunk copy. The integrated focused command `python3 -m pytest -q tests/lifecycle/test_recovery_admission_to_delivery.py tests/task/test_delivery_blocker_validation.py tests/watchdog/test_dispatch.py` passed 46 tests. `git diff --check 9301dfb93...HEAD` passed before this closeout. Task 3's fixture measured four avoided provider preflights, four avoided agent turns, four avoided merge attempts, and one avoided validation run; saved wall time is unknown without a matched counterfactual. No material design or verification gap remains.
