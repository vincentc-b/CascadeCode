---
id: feat_064_001
title: Resume stalled planning and collect operator decisions
tier: feature
status: completed
parent: epic_064
children:
- task_064_001_001
- task_064_001_002
- task_064_001_003
- task_064_001_004
- task_064_001_005
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 855e3afd57d4ce9d87764abc2aa5094caed34f1a
created: '2026-12-12'
updated: '2026-12-13'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-5.6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
approved_at: '2026-12-12T21:21:53.157737+00:00'
---
# Resume stalled planning and collect operator decisions

## Parent Epic

epic_064

## Scope

Deliver Epic success criteria 1–4. Observe overdue internal planning or delivery obligations, resume the exact accountable owner through the existing bounded recovery path, and independently verify progress. Add the shared durable **User input needed** and **Review and respond** journey for Epic and Feature owners. The real-board missing-Manager journey ends at a ready **Approve plan** action, with Feature dispatch still gated on explicit human approval. Checkout reconciliation and child supersession remain in their assigned Features.

## Data structures

- Extend the existing periodic observation and action evidence. Bind an internal obligation to the registered owner, tier, exact role when known, branch, canonical plan and architecture unit, original gate and material evidence. Retain the last meaningful durable progress and its source, observed age, next check, blocker, and action ID and result. Schedule timestamps and rolling ages are outside the material generation.
- Store one bounded operator request on the original action with owner, affected IDs, objective, exact evidence or safe diff reference, request/material generation, prompt, choices and consequences, and an optional evidence-backed recommendation. Preserve answers and delivery state across restart. Reuse the Task ledger and Workspace queue/checkpoint.

### Shared request contract for checkout reconciliation

The operator-checkout Feature uses the same request and answer contract with its pinned checkout evidence or safe diff. An immutable request binds a stable request ID, registered owner, original action ID, material generation, exact displayed evidence reference and allowed answer form. The form accepts one of the published choices, or bounded free text when enabled. The server records the authenticated principal, accepted answer and stable queue identity before delivery. On restart, an identical submission recovers the same saved answer and reconciles the same queue event for the original owner. Changed evidence or a conflicting answer returns a typed refusal and preserves the original allowance. The owner rechecks the material before acting. Saved, queued and independently verified remain separately inspectable. Passive reads and observation rechecks carry no answer or owner-resume authority.
- Default the independent handoff observation cadence to 15 minutes and inactivity threshold to 30 minutes. Clock rollback, uncertain process or checkpoint evidence, or unavailable material evidence defers admission. Restart preserves the last durable progress and retry allowance.

## API contracts

- Watchdog extends `reconcile_team_delivery` and `reconcile_owner_delivery`; reconcile `approval_pending` with Epic readiness and `current_valid_sign_offs` for the exact plan and published architecture unit before selecting a missing role. When both receipts are current, report the human approval wait. Use existing queue, graph and provider budget boundaries with an exact role fence. Independent postcheck rereads the original gate and revision-bound evidence.
- Workspace exposes a scoped request/publish, passive read, and fenced answer/resume contract over the existing ledger. Persist the valid answer before attempting queue delivery. Identical replay returns the saved outcome and can reconcile interrupted delivery. Stale material requires a fresh request and conflicting answers preserve the saved state and allowance. A saved answer, queue receipt and independently verified restoration are separate facts.
- War Room projects durable status on the affected card and detail, including inactive owners. Passive GETs read bounded projections. A protected POST submits a stable request identity, displayed generation and validated choice or free text; report saved, queued or waiting state and handle stale evidence through refresh. The observation recheck token supplies observation authority only.

## Logic flow

```mermaid
flowchart TD
  A[Read durable progress, owner and exact gate] --> B{Current internal obligation overdue?}
  B -->|Wait or unknown| C[Persist classification and next check]
  B -->|Current and overdue| D[Join one bounded owner action]
  D --> E[Stage exact role through existing queue and checkpoint]
  E -->|Requires operator authority| F[Persist decision request on original action]
  F --> G[Read request in War Room]
  G --> H[Authenticate and compare displayed evidence]
  H -->|Stale| F
  H -->|Current| I[Persist answer and queue identity]
  I -->|Delivery interrupted or pending| E
  E --> J[Independently recheck original gate]
  J -->|Restored| K[Record verification]
  J -->|Unknown, changed or allowance spent| C
```

## Task breakdown
- task_064_001_005
- task_064_001_004
- task_064_001_003
- task_064_001_002
- task_064_001_001

1. **`task_064_001_001` Lifecycle observation and postcheck.** Own Watchdog and Epic readiness/recovery, including the real-board Manager sign-off and explicit approval journey.
2. **`task_064_001_002` Durable operator request and owner replay.** Build on the observation Task. Own Workspace delivery and the Task-ledger decision and resolution contract.
3. **`task_064_001_003` War Room request presentation and submission.** Consume both upstream contracts and exercise the full operator journey across restart.
4. **`task_064_001_004` Verify recovered sign-off after human approval.** Correct the Task 1 postcheck when explicit approval arrives first. This Task follows Task 3 so each Task reconciles the shared architecture files against the preceding integrated result.

## Architecture impact and review

Epic owner revision `af64c6491a6da272d1bc22606fb50de7f29ad0a6` supplies the receipt-reader proposal through Epic review unit `architecture-review-99ec316a24466b3f73336c6e217b9333cd243d4734c6ed7c76ae1f3d90aee24d`. Feature review unit `architecture-review-59624eedc8bbf2f9169af3f5ed0f7c1efb7742251bbc633dbe9f2c998b9ca7f7` covered plan `05aae6dd` and cleared Task 1 dispatch. Publish evidence for the current plan before further Task dispatch.

| Level and view | Scope and verification |
|---|---|
| `cascade-landscape`, `cascade-context` | Same operator, forge, provider and renderer. Both journeys use the existing local operator and team boundaries. |
| `cascade-containers` | Same supervisor and War Room HTTP, repository evidence, queue and checkpoint. Submission and replay need no separate runtime or store. |
| `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | Existing Watchdog, Workspace, Epic, Task ledger, HTTP and Dashboard owners. Task 1 reconciles the proposed Watchdog-to-Workspace handoff with role admission. Task 2 traces Workspace/Task ledger authority. Task 3 reconciles the existing War Room-to-Service route and proposed answer handoff with the implemented interface. No CLI entry point is added. |
| `cascade-watchdog-code`, `cascade-epic-code` | Task 1. `reconcile_team_delivery`, `reconcile_owner_delivery`, `record_team_delivery_restoration`, `compute_epic_plan_readiness`, `current_valid_sign_offs`, `sign_off_epic_plan`. If the scoped graph/provider entry changes, reconcile `cascade-workspace-code` or `cascade-agent-code` at that boundary. Verify injected-time observation, exact-role admission and independent postcheck. |
| `cascade-workspace-code`, `cascade-task-code` | Task 2. `kickoff_graph_queue_event`, `resume_inflight_graphs`, `record_owner_decision`, `record_owner_resolution`. Verify accepted answer, lost acknowledgement, interrupted enqueue/replay, stale/conflicting submissions and preserved incident allowance. |
| `cascade-war-room-http-code`, `cascade-dashboard-code` | Task 3. `team_delivery_views`, `renderTeamCheckCard`, and new request read and authenticated submit entry points. Keep observation recheck distinct. Verify passive card/detail, keyboard-accessible review and response, and current versus stale submission. |
| `cascade-watchdog-code`, `cascade-epic-code` | Task 4. Reconcile `record_team_delivery_restoration` with the original revision and `current_valid_sign_offs` after an approval-only transition. The existing operator, containers and component routes cover both event orderings. Reconcile the owning designs and any changed native Code collaborators against the implementation. |

Task 1 merged at `701ef5fa`. Feature review compared the merged changes in `cascade/DESIGN.md`, `cascade/{watchdog,epic,workspace,war_room}/DESIGN.md` and the editable C4 model, views and contract. The Supervisor and Team component views show the Watchdog handoff and Epic readiness read. The Watchdog and Epic Code views expose observation, progress, role selection and postcheck. Workspace documents queue staging, and War Room documents the bounded observation and observation-only recheck. The landscape, context and container views cover the existing operator, supervisor, repository and external providers. Accepted snapshots were preserved.

Feature review ran 78 focused tests successfully, including injected-clock recovery and restart, configured-provider Epic readiness and sign-off regressions, team delivery receipt and War Room readback, and C4 source-contract and stale-binding checks. The Chromium and Structurizr journey passed Context, Containers, Components, Code, Level up, deep-link restoration and pinned source for four Watchdog and Epic nodes. Fixture revision `5e95401fd07c46d0f4465449ce05edef99cfc223` measured 93.37 seconds cold and 53.62 seconds warm, reusing one render operation. `git diff --check` passed.

## Risks & upward questions

The merged journey verifies the requested receipt before explicit human approval. A real-board variation that approved first left the original action unverified with `original_planning_evidence_changed`. Task 4 covers this ordering and must retain the original allowance, current receipt checks and separate human approval authority. This correction implements the existing Epic contract.

## Decision log

- `dec_001` · 2026-12-12 · Feature Lead · **Architecture impact and review**
  Chose Extend the existing periodic observation, original action ledger and owner queue. Route authenticated answers through the same owner admission boundary and verify the original obligation independently.
  Rationale: This keeps restart deduplication and finite provider allowance on the original action and lets War Room read durable evidence without starting work. The Epic Code proposal adds the existing current sign-off reader; the assigned Tasks reconcile new source nodes and behavior diagrams. The owning Epic DESIGN.md gains the current receipt-reader and approval trace. Other owning designs require implementation reconciliation when their interfaces change.
  Honors: Epic success criteria 1–4, REQ-ROOT-CHECK-001 and REQ-WATCHDOG-CHECK-003, and proposal bd29244445d8effdb4047b3fc914d660bbf4f0fb.

- `dec_002` · 2026-12-12 · Feature Lead · **Shared request contract for checkout reconciliation**
  Chose Reuse one request and answer contract for planning recovery and operator checkout decisions. Bind the stable request and queue identities to the original action, material generation, exact displayed evidence and authenticated answer..
  Rationale: An interrupted submission can rejoin the saved answer and deliver the same event. Changed evidence and conflicting answers can be refused while preserving history and the original allowance. A separate Watchdog postcheck establishes verification. Task 1 reconciles the approval wait with the current sign-off receipts before selecting a role. On the planning baseline the three Epic approval failures reproduced and all 13 readiness checks passed with deterministic provider evidence in a temporary fixture.
  Honors: Approved Epic 064 revision 855e3afd, success criteria 1–4, interface review and dec_002. Task 1 owns the lasting fixture and exact-role journey. Task 2 owns the shared ledger and replay. Task 3 owns passive display and authenticated submission..

- `dec_003` · 2026-12-12 · Feature Architect · **Architecture impact and review**
  Chose Assign the approval-before-postcheck correction to Task 4 after Task 3..
  Rationale: The merged real-board path passed when Watchdog verified the Manager receipt before human approval. Reversing those steps produced original_planning_evidence_changed on the original action. Preserve the exact receipt and dependency checks and original allowance through an independently proved approval-only transition. Serial delivery lets the Tasks reconcile their shared architecture files in order.
  Honors: Approved Epic revision 855e3afd, criteria 1–2 and 4, REQ-WATCHDOG-CHECK-003, and the existing human approval boundary..

## Closeout

Completed child work: `task_064_001_001` (Lifecycle observation and postcheck), `task_064_001_002` (Durable operator request and owner replay), `task_064_001_003` (War Room request presentation and submission), `task_064_001_004` (Verify recovered sign-off after human approval).

<!-- cascade-feature-repair: action_id=feature_repair:feat_064_001:0601217e46f4db6c7f602e6b generation=1 -->
