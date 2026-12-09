---
id: epic_062
title: Restore autonomous MR conflict recovery for Epic and Feature Teams
tier: epic
status: completed
parent: null
children:
- feat_062_001
- feat_062_002
- feat_062_003
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-07'
updated: '2026-12-09'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-sol
  epic_architect: gpt-6.1-sol
  feature_lead: gpt-6-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  epic_manager: high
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
flex_preference: false
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
plan_approved_at: '2026-12-08T23:44:01.030521+00:00'
---
# Restore autonomous MR conflict recovery for Epic and Feature Teams

## Intent

Restore the existing Epic 035 mandate and protect it against regression during the Epic 051 review-repair evolution. Epic and Feature Teams own their open integration merge requests (MRs) until independently verified delivery. They must have agency to fetch current target/source refs, integrate target changes, resolve semantic conflicts, run relevant validation and publish the same owned source branch without operator shell intervention. Review polling and merge-conflict detection must be deterministic, not agentic, to conserve tokens. Investigation of commit 08fd7ad4 (task_051_003_002, 2026-11-27) found that production-normalized confirmed conflict observations enter cascade/review_health.py::_route_actionable_review_health, which rejects Epic owners with feature_repair_owner_missing; the existing two-tier conflict path is reached only for older unnormalized observations. This is a regression of an approved requirement, not a request for a new review architecture. Epic 059's separate post-merge operator checkout synchronization refusal is not evidence of an MR conflict and is not authority for teams to modify operator main.

### Success criteria

1. Reproduce the confirmed normalized-review routing regression before fixing it: an open Epic-owned MR targeting configured product trunk, with fresh exact source/target heads and confirmed merge conflict, must route once to its accountable Epic Team rather than feature_repair_owner_missing. Preserve the existing generation-bound Feature conflict/repair path for MRs targeting their owning Epic (including supported stacked-review routing). Use the existing action, owner and lifecycle contracts, not a parallel repair mechanism.
2. Use the existing deterministic supervisor review poll, lifecycle/target-movement checks and manual health nudge to observe both tiers without model calls. Detect actual conflicts and stale/changed head pairs, distinguish mergeable drift, pending checks, human review/approval, transient forge or unknown evidence, and persist a typed current outcome. Healthy, unchanged passive, pending and unavailable observations must incur no paid turns; unchanged actionable observations must rejoin the same bounded durable generation rather than wake another owner. Prove this independently of optional health-audit scheduling and without mutation or model calls on War Room GET/refresh.
3. Demonstrate each accountable team can operate its actual registered owned checkout: fetch exact source/target refs, rebase or otherwise safely integrate the target under existing policy, inspect and resolve relevant conflicts, run repository-required validation and update the original MR source with exact remote-head fencing. Recheck ownership, current review identity, source/target, cancellation, approval, clean/unrelated paths and single-writer authority at each mutation boundary; preserve accepted history and physical board validity. Never push or rewrite the target or operator trunk. No replacement PR or forced merge.
4. Preserve review identity, source/target pinning, approval, checks, durable action/repair generation and finite incident budgets across repeated observations, process restart, remote-head movement and concurrent requests. Verify the published result independently against the new exact source/target and required checks, then use existing verified integration/retirement gates; do not treat a queued turn, clean mergeability or accepted forge merge alone as successful resolution. Surface owning team, current MR, observed heads, conflict/repair status, and actionable next prerequisite in War Room, distinguishing passive waits and operator-only local-trunk sync failures.
5. Prove production-normalized forge paths for an Epic MR into configured trunk and Feature MR into owning Epic using isolated real Git repositories, scripted GitHub/GitLab transport where required, real ownership/admission and queue delivery, semantic conflict, validation, same-branch publication, fresh postcheck, and restart/deduplication. Include clean and unchanged polls with zero provider calls, pending/unknown checks, stale heads/lease refusal, failed validation, unavailable/dirty checkout, and concurrent owner admission. Confirm existing Feature CI/feedback repair behavior and normal Epic/Feature review gates remain intact. Update owning DESIGN.md and affected C4 model/views and validate the contracts against the implementation.

## Macro-architecture

The deterministic supervisor poll observes original Epic and Feature reviews through `tracking.merge_request_snapshot`. It validates current review identity, route, exact heads, target policy, check generations and feedback, then persists a bounded typed observation before admission. `review_health.reconcile_open_review_health` routes a confirmed Epic-to-configured-trunk conflict to the accountable Epic Team's existing resolution action. A Feature-to-owning-Epic or supported stacked-review conflict joins its generation-bound Feature repair action. Unchanged actionable evidence reuses one durable generation and incident budget; healthy, passive, pending and unavailable evidence remains a no-provider wait.

The registered owned team checkout is the only mutation surface. Existing resolution admission, `team_review_recovery`, `review_rebase` and `review_validation` enforce review/route, current heads, cancellation, ownership, clean paths, single writer, exact source lease, approval and physical-board gates at each mutation boundary. The team resolves and validates the source, then publishes the original source branch. A fresh forge observation and independent exact-head required-check postcheck control release to existing verified integration and retirement gates. Polling cannot merge a review or write product trunk.

War Room reads persisted review and action receipts to show accountable owner, original MR, observed heads, conflict/repair state, generation and next prerequisite. Operator-local post-merge trunk synchronization remains a distinct closeout state.

### Proposed execution and ownership

This flow is the implementation contract for the child Features; the current normalized router still rejects Epic owners.

```mermaid
flowchart TD
    Poll[Deterministic supervisor poll or explicit nudge] --> Observe[Normalize original review and exact remote heads]
    Observe --> Store[Bound and persist current review observation]
    Store --> Classify{Current actionable evidence?}
    Classify -->|pending, stale, unavailable or passive| Wait[Typed wait; no provider turn]
    Classify -->|confirmed conflict| Route{Registered owner and permitted target?}
    Route -->|Epic to configured trunk| Epic[Existing resolution admission and Epic owner queue]
    Route -->|Feature to permitted Epic or stack target| Feature[Existing generation-bound Feature repair]
    Route -->|unproven route| Wait
    Epic --> Fence[Recheck owner, review, heads, approval, cancellation and writer]
    Feature --> Fence
    Fence --> Resolve[Resolve in registered owned checkout]
    Resolve --> Validate[Physical board, accepted history and bounded validation]
    Validate --> Publish[Exact lease; publish original source only]
    Publish --> Fresh[Fresh exact-head checks and independent postcheck]
    Fresh -->|pending or failed| Wait
    Fresh -->|verified integration| Close[Existing acceptance and retirement gates]
    Fence -->|stale or dirty| Wait
    Validate -->|failed| Wait
    Publish -->|remote head moved| Wait
    Replay[Restart or duplicate request] --> Rejoin[Rejoin durable action, generation, claim and incident budget]
    Rejoin --> Fence
```

The review registry owns the original MR, immutable review generations and bounded observations. Existing resolution/repair ledgers own admission and publication checkpoints; Task incident-budget storage owns consumed attempts and runtime. The durable owner queue and team SQLite checkpoint own event delivery and turn resume. None of these receipts substitutes for the fresh independent postcheck. Restart rejoins the stored identities before further mutation; changed material must pass admission again without resetting the incident budget.

| Contract | Existing owning design IDs | Implementation assignment |
| --- | --- | --- |
| Current normalized evidence and deterministic admission | `REQ-REVIEW-EVIDENCE-001`, `REQ-REVIEW-EVIDENCE-002`, `DEC-REVIEW-EVIDENCE-001` in [shared design](../../../cascade/DESIGN.md#delivery-and-review-boundaries); `REQ-WATCHDOG-REVIEW-001`, `DEC-WATCHDOG-REVIEW-001` in [Watchdog](../../../cascade/watchdog/DESIGN.md#open-review-observation) | feat_062_001 reconciles the owner-aware conflict rule and its code relationships; Feature CI/feedback repair retains its current authority. |
| Guarded publication and original review identity | `REQ-REVIEW-PUBLISH-001`, `REQ-REVIEW-PUBLISH-003`, `DEC-REVIEW-PUBLISH-001`, `REQ-REVIEW-REPAIR-002` in [shared design](../../../cascade/DESIGN.md#review-publication-safeguards) | feat_062_002 verifies both tiers against the same source-only publication and physical-board contract. |
| Mutation ownership, finite budget and retirement | `REQ-WORKSPACE-OWNER-001`, `DEC-WORKSPACE-OWNER-001`, `REQ-WORKSPACE-RETIRE-001` in [Workspace](../../../cascade/workspace/DESIGN.md#work-ownership-and-retirement); `REQ-RECOVERY-BUDGET-001` in [Task](../../../cascade/task/DESIGN.md#durable-incident-lineage-and-policy) | feat_062_002 verifies these authorities without creating another owner, budget store or postcheck. |
| Persisted read-only explanation | `REQ-WARROOM-REVIEW-001`, `REQ-WARROOM-REVIEW-002`, `DEC-WARROOM-REVIEW-001` in [War Room](../../../cascade/war_room/DESIGN.md#accountable-open-review-projection) | feat_062_003 reconciles Epic and Feature projections and final cross-level evidence. |

### Diagram impact inventory

| Level and view keys | Owning design and source boundary | Required update and verification |
| --- | --- | --- |
| Landscape `cascade-landscape`; context `cascade-context` | [Root design](../../../DESIGN.md); forge, operator and local service | Verify responsibility boundaries for both review journeys. Update only if an external interaction changes. Trace context navigation. |
| Containers `cascade-containers` | [Root design](../../../DESIGN.md), [shared design](../../../cascade/DESIGN.md) | Reconcile supervisor, War Room, repository, forge communication and persistent registry/action state; no invented deployment boundary. Validate render and navigation. |
| Components `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | [Watchdog](../../../cascade/watchdog/DESIGN.md), [Epic](../../../cascade/epic/DESIGN.md), [Feature](../../../cascade/feature/DESIGN.md), [War Room](../../../cascade/war_room/DESIGN.md) | Show observation, owner admission, source publication, postcheck and read-only projection on their real owners. Verify one original review/action identity across interfaces. |
| Integrated Code `cascade-watchdog-code`, `cascade-epic-code`, `cascade-feature-code`, `cascade-teams-code`, `cascade-war-room-http-code`, `cascade-dashboard-code`, `cascade-workspace-code` | `reconcile_open_review_health`, `_route_actionable_review_health`, `merge_request_snapshot`, `record_feature_review_evidence`, `request_feature_review_repair`, `admit_resolution_action`, `capture_and_route_action_failure`, `publish_team_review_resolution`, `check_and_publish_review_rebase`, `reconcile_open_review_repair`, `handle_get_open_reviews` and changed collaborators | Update native nodes/relationships, semantic IDs, source paths, declaration kinds and component ownership against the final diff. Verify Context → Container → Component → Code, Level up, deep links and pinned source; remove stale symbols. |
| Supplementary normal and failure/resume flow | [Shared](../../../cascade/DESIGN.md), [Watchdog](../../../cascade/watchdog/DESIGN.md), [Epic](../../../cascade/epic/DESIGN.md), [Feature](../../../cascade/feature/DESIGN.md) | Diagram observation → owned resolution → fresh postcheck, with stale heads, dirty checkout, restart and passive waits. Name registry, ledger, checkpoint and budget persistence. Trace flows against source/tests. |

Feature Tasks own design/model reconciliation with implemented code. Epic Manager and Architect review the final diff, links, validator and rendered navigation before closeout.

Planning design review: inspected `DESIGN.md`, `cascade/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/epic/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/war_room/DESIGN.md`, `cascade/workspace/DESIGN.md` and the current `model.dsl`/`views.dsl`. No DESIGN.md or model source was changed by this planning revision; their current Feature-only normalized routing statement is the implementation gap assigned above. All eleven plan links resolve and all listed view keys exist. `validate_c4_workspace` passed on the current architecture source (418 elements, 529 relationships). Rendered Code navigation, pinned source opening and normal/failure execution traces remain required Feature delivery evidence; this planning check does not claim those future behaviors verified.

## Cross-module constraints

Extend Epic 035 and Epic 051 implementations; reuse cascade/automation.py, review_health.py, tracking.py, resolution_actions.py, team_review_recovery.py, review_rebase.py, review_validation.py, the Feature repair contract, and existing lifecycle ownership, queue, metering and postcheck authorities. Preserve least privilege: owned source refs only, exact source lease for any history rewrite already permitted by policy, bounded validation and operator-local work preservation. Do not broaden ordinary planning scratch access, authorize unattended target writes, auto-approve or bypass CI, or retry ambiguous/outage evidence with paid turns. Keep optional health audit separate from deterministic open-review polling. Scope this brief to restoration and end-to-end regression proof of the existing mandate, not a redesign of the closeout or merge policy. Filing authorizes planning review only.

## Core dependencies

- Dependency manifest revision 2 declares existing Python 3.12, Git, project Python packages, pytest, Docker, pinned Structurizr and browser tooling on the observed Linux x86_64 host. Read-only checks passed; no installation is authorized. Package-closure review is incomplete for existing-installation source descriptions and remains a separate evidence gap.
- Registered Epic and Feature checkouts, their original open forge reviews, and exact remote refs are runtime inputs. Isolated Git repositories and scripted GitHub/GitLab transport provide the proof without live forge writes.
- Existing review registry, resolution and Feature repair actions, incident budgets, queue/checkpoints, target policy/check evidence and independent postcheck gates remain authoritative.
- Architecture publication uses the revision-pinned model/source contract. An unavailable renderer is reported as a verification gap, never repaired by rewriting an accepted snapshot.

## Feature breakdown

- feat_062_001 — deterministic admission
- feat_062_002 — owned resolution; depends on feat_062_001
- feat_062_003 — projection and end-to-end proof; depends on feat_062_001 and feat_062_002

1. **Restore deterministic two-tier conflict admission.** Reproduce the normalized Epic-to-trunk refusal before correction. Route confirmed Epic conflicts to the existing Epic action and retain Feature-to-Epic/stacked generation-bound repair. Persist typed outcomes; identical actionable polls rejoin one generation and passive polls cause zero provider calls. Test policy/check/feedback distinctions, head/route fences, restart, concurrent admission and manual nudge. Own Watchdog/shared review design and Code view updates.
2. **Complete owned checkout resolution and independent release.** Prove both teams fetch, resolve, validate and lease-publish their original source branches under existing admission/rebase/validation contracts. Recheck identity, heads, ownership, cancellation, approval, clean paths, single writer and board validity at mutation boundaries. Stale lease, failed validation and dirty/unavailable checkout fail closed; finite budgets persist. Fresh exact-head checks and independent postcheck precede verified integration/retirement. Own team/workspace/publication design and Code view updates.
3. **Expose recovery state and lock the two-tier end-to-end proof.** Show owner, MR, exact heads, current conflict or passive wait, action generation, verification and next prerequisite through persisted read-only War Room board/room/open-review projections. Exercise Epic and Feature routes in isolated real Git repositories with scripted GitHub/GitLab transport, real admission/queue delivery, semantic conflict, same-branch publication, restart/deduplication and fresh postcheck. Cover zero-provider clean/unchanged polls, pending/unknown checks, stale heads, validation refusal, checkout refusal and concurrent owner admission. Confirm existing CI/feedback repair and ordinary review gates. Own War Room design and Code view updates plus cross-level validation.

Each Feature plan assigns architecture/model edits and source-linked Code view verification to Tasks as acceptance criteria. Final integrated proof depends on the first two delivered behaviors.

Task acceptance must name the owning design, stable requirement/decision IDs, exact affected view keys and source symbols from the inventory. feat_062_001 owns Watchdog/shared observation and owner-admission relationships; feat_062_002 owns shared publication, Epic/Feature receiving interfaces, Workspace ownership/queue/retirement and Watchdog independent-postcheck relationships; feat_062_003 owns War Room reads and the final integrated traversal. Existing views that remain unchanged require a reason grounded in the delivered diff at each level. Update native Code nodes and relationships for changed responsibility or collaborators, even when no symbol is added. Every model edit includes its synchronized source contract and pinned publication through the owning architecture workflow.

For each affected Code boundary, delivery evidence must include Context → Container → Component → Code traversal, Level up, deep-link restoration and a representative pinned source opening; declaration kind and component ownership must match source. Check renamed/deleted symbols and ownership moves for stale links. Measure warm navigation reuse and render operation counts without per-view process startup or relaxed render bounds. Trace one normal and one failure/restart scenario against actual source and focused tests, including durable state and incident budget reuse. Each Task closeout lists reviewed designs, current-behavior corrections, checks actually run and remaining gaps; the final Feature reconciles the inventory against the integrated diff. No unrun future check is completion evidence.

Planning architecture publication records `no_diagram_change` only for this plan-only revision: the existing people, runtime/data boundaries, components and native implementation views remain the current source model, and the proposal changes no implementation. This does not waive implementation diagram changes: the Feature-only normalized-routing description and receiving publication/postcheck interfaces must be reconciled by their assigned Tasks before delivery. The architecture review and exact current design/model digests are recorded in `docs/epic_artifacts/epic_062_architect_planning_review.json`.


## Open questions

- None blocks the first Feature. Its first Task confirms configured trunk and supported stack target predicates from registration data before editing routing; any unexpected route requires a scoped amendment.

## Decision log

- 2026-12-07 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-08 · Epic Manager · **Macro-architecture**
  Chose Route normalized confirmed conflicts by the registered review owner and target through existing Epic resolution and Feature generation-bound repair authorities..
  Rationale: The regression is an Epic owner rejection in normalized routing; a new repair scheduler or action type would duplicate authority and widen the recovery surface.
  Honors: Original MR identity, deterministic polling, least-privilege source publication and existing lifecycle gates..

- `dec_002` · 2026-12-08 · Epic Manager · **Feature breakdown**
  Chose Deliver owner-aware admission, guarded owned-checkout resolution, and integrated projection/regression proof as three sequenced Features..
  Rationale: This separates the known routing regression from mutation authority while keeping a final two-tier end-to-end proof and design reconciliation as explicit acceptance work.
  Honors: Smallest complete recovery path and independent exact-head verification for both tiers..

- `dec_003` · 2026-12-08 · Epic Architect · **Macro-architecture**
  Chose Retain the current model for the plan-only review and assign mandatory owner-aware routing, publication/postcheck and projection diagram reconciliation to the implementing Feature Tasks..
  Rationale: No implementation or design/model source changed during planning. The existing normalized routing limitation is explicit; adding a speculative current-design claim would hide the regression. The plan now binds stable contract owners, normal/failure/restart flow, all affected Code views, pinned source navigation and measured warm reuse to Task acceptance and final integrated review.
  Honors: One owner per contract; original review identity; existing ledgers, incident budgets and independent postchecks; revision-pinned architecture publication..
## Amendment log

_(none)_
