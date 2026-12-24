---
id: feat_065_001
title: Admit original-review repairs against the actual registered target
tier: feature
status: completed
parent: epic_065
children:
- task_065_001_001
- task_065_001_002
- task_065_001_003
- task_065_001_004
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 834c95b61d501080cc22a600bf4284ec968bf11b
created: '2026-12-22'
updated: '2026-12-23'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
  swe: medium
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
approved_at: '2026-12-23T21:08:37.057792+00:00'
---
# Admit original-review repairs against the actual registered target

## Parent Epic

epic_065

## Scope

Reconcile registered original-review evidence, classify repair material and admit the appropriate guarded lane through the existing owner and generation contracts.

## Outcome
An open Feature-to-Epic or stacked Feature-to-Feature review reaches its accountable Feature through the direct Epic parent's authority even when the registered target is a predecessor Feature. Repair evidence remains current across legitimate clean descendants and authorized retargets.

## Scope and acceptance
- First create the audit skeleton by owner, failure class, stage, effective tool/service authority, proof and operator prerequisite. Trace the currently supported Epic-to-trunk, Feature-to-Epic and stacked/retargeted routes; classify unknown, external wait and approval separately. Identify supported repair gaps before implementing.
- Reproduce PR #352/#354 using registered real worktrees, a moved predecessor, failed mandatory Recovery contract and clean local source/target descendants; cover the role-skill fixture committed before child checkout creation. Use actual Git/content evidence to distinguish lifecycle-only descendant changes from material changes and unrelated divergence.
- Resolve original review route and actual target checkout independently of direct-parent scope/approval ownership. Refresh/reassess or supersede only unadmitted stale actions through the existing generation-bound mechanism, preserving original observed heads, review identity, authority, request/repair IDs and accepted history.
- Reject dirty work, wrong review or target, missing checkout, unrelated divergence, lost approval/parent authority, competing writer and material changes requiring a new decision. Repeat sweep/restart creates no duplicate Task or writer. Refresh must never rewrite approval receipts or authorize publication.
- Preserve dependency gates and intended-target closeout semantics after an authorized stack retarget; do not equate predecessor target with Epic acceptance.
- Complete the regression through admission and reserve the same repair identity; full publication/postcheck is consumed by the final integrated acceptance.

## Additional reported production regression

At 19:02–19:03 UTC on December 22, the Epic 067 monitor reported three green, mergeable original reviews whose forge source heads matched registered local Feature refs: #352 `58954e0a` → `epic/epic_067` `33128b34`; #354 `53711385` → `feat/feat_067_001` `58954e0a`; #357 `e2c4dc09` → `feat/feat_067_002` `53711385`. Registry source pins remained `147144e1`, `3c22689a`, `4fb37727`. Guarded `POST /api/open-reviews/recheck` returned HTTP 200 with `waiting/review_evidence_persistence_failed/evidence_unavailable` for all three. Original Feature 1/2 repair actions remained generation 1, awaiting `refresh_review_observation/stale_target_head`, with no claim or repair Task. This is reported production evidence, not an independently repeated live check.

The existing route/generation Task and real-Git regression Task also own:

- Reproduce the three-review chain through production observation and evidence persistence, including green published source descendants equal to local Feature refs but different from registry pins. Inspect `cascade/review.py::record_feature_review_evidence` (`expected_route`) and `_observe_external_merge`; the merged-review path alone does not establish open-review reconciliation.
- Reconcile legitimate published descendants through the existing generation-bound mechanism using real ancestry/content proof and fresh source/actual-target evidence. Preserve original observations, repair/request identity, accepted history, budgets and approval receipts. Observation refresh grants no publication authority. Material changes, unrelated divergence, dirty work, identity changes and lost authority remain gated.
- Independently verify required checks on the exact reconciled candidate; stale green checks cannot verify old pins or another head. Healthy reconciliation stays passive and allocates no repair Task. Reassess original waiting actions without duplicate Tasks or writers; demonstrate repeat sweeps, restart and competing observation updates.
- Use isolated registered worktrees and scripted forge transport. Do not modify Epic 067 worktrees, live refs or active Feature 4 execution. Final integrated publication/postcheck remains assigned to the existing downstream Features.
- Reconcile the shared registry source anchors and `cascade/DESIGN.md` / `cascade-teams-code` coverage alongside the existing Feature/Watchdog views; validate normal refresh and rejected-evidence/restart paths, with exact source links and navigation acceptance from the shared delivery contract.

## Planned Task boundaries and architecture

- `task_065_001_001` owns route and generation reconciliation, including completed Feature recovery and open published descendants. Reconcile Feature, Watchdog, teams and Epic source anchors and their interfaces.
- `task_065_001_002` owns classification and guarded lane admission after Task 001, with native Code links to actual classifier and owner resolution declarations.
- `task_065_001_003` independently verifies the integrated real-Git candidate and architecture after both implementation Tasks.

Shared authority belongs to `cascade/DESIGN.md` (`REQ-REVIEW-OWNER-001`, `REQ-REVIEW-DELIVERY-001`).

## Accepted-scope reconciliation and ownership

Planning baseline: main `8e377b899daaf53b36caa76560d0f5f1da85654e` is an ancestor of Epic revision `dd086caffa3bc6a65ed6f5db9c63ec40e9d98e20` and Feature integration merge `5d1b67382f8192cce53fa0793af025bb596a33dd`. Preserve this Feature identity and Task dependency order. The merged PR #374 control in `cascade/feature/repair.py::_accepted_epic_retarget` and `supersede_unexecuted_feature_repair` permits a never-authorized obsolete request disposition only for a freshly proven merged native retarget with exact source and merge checks, intended-Epic ancestry, no authority/execution and preserved original pins. `cascade/watchdog/incident_postcheck.py::_acceptance_policy_prerequisite` applies current approval, lifecycle and bound architecture rollout policy. Existing tests refuse the same retarget while open. Reuse those guards and keep this Feature focused on the open-review advanced-source observation and actual registered target admission gap. The 183 focused Feature repair, Watchdog postcheck and C4 source-contract tests pass on the synchronized baseline.

- The existing route/generation reconciliation Task also owns direct-parent recovery after Feature completion (PR #366): ordinary `recover_feature` and deterministic review-health admission must obtain canonical local and remote source/actual-target pins through normal owner tools, preserve accepted signatures/Task receipts and yield durable owner wakeup or an exact actionable refusal. An owned coordination descendant may refresh or safely supersede an unexecuted request; it cannot fabricate approval or reopen unchanged accepted work.
- Add a repair-classification implementation Task. Classify actual source/target/base, conflict paths, scope and acceptance obligations into mechanical reconciliation, bounded semantic owner action, substantial Task work, or material approval change. Mechanical eligibility requires a clean merge or explicit content-equivalence proof preserving both sides under existing authority; ambiguous choices go to the owner. Eligible mechanical handling uses the existing guarded action with zero model turns, new Tasks or renewed planning approval. A bounded semantic conflict uses one durable owner session and exclusive checkout; a separate repair Task or verifier Task is not required solely for branch reconciliation. Preserve supported Task-shaped routes for material work and required independent acceptance.
- This Feature owns classification and admission, not a second publisher. Feature 002 owns durable stage continuation and Feature 003 owns owner execution, exact publication and verifier-tool admission. Pass original action/review/generation, authority, approved scope, pins and required acceptance obligations without another scheduler or ledger.
- Extend the real-Git contract Task with clean/equivalent, ambiguous, bounded-semantic and substantial-change cases, wrong target, dirty checkout, competing writer, stale parent request and restart. Assert the selected lane and precise reason, immutable observations/approval, one writer and no duplicate repair reservation. Integrate the three-review published-descendant regression with this classifier.
- Reconcile `cascade/feature/repair.py::inspect_open_review_repair`, `admit_open_review_repair`, `_open_review_admission_gates`, `cascade/review_health.py::_route_actionable_review_health` and `cascade/team_review_recovery.py::resolve_owned_review_conflict`. The classification Task owns affected `cascade-feature-code`, `cascade-watchdog-code`, `cascade-teams-code` and component edges, with shared/Feature/Watchdog designs; newly implemented symbols need exact anchors and declaration kinds. Trace normal classification and stale/ambiguous refusal with restart.

## Shared delivery contract

Implement only the assigned slice of the owning Epic brief. Reuse the existing action ledger, registry, single-writer claims, finite incident/validator budgets, scoped provider/service operations and approved checks. A refreshed observation is evidence, never approval to push or reopen accepted work. Preserve original review URL, accepted history, completed Tasks, unrelated paths and operator checkout.

Before Task dispatch, the Feature Architect must publish revision-pinned DESIGN.md and C4 evidence. Feature planning must mint named Tasks for the implementation boundaries below and copy their architecture acceptance criteria. Those Tasks own new native Structurizr Code declarations with real sourcePath/sourceSymbol, declaration kind and component ownership; no speculative symbols or separately deployed module boxes. Reconcile model.dsl, views.dsl and workspace.contract.json together. Verify normal execution and failure/restart from source, context → container → component → Code, Level up, deep links and pinned source opening. Check renamed/deleted anchors, warm artifact reuse and unchanged render bounds. Record measured evidence and gaps in work records.

Run focused real-Git journeys and production-path integration checks. Script only forge/provider transport and deterministic evidence; do not replace admission, ownership, repair, candidate validation, rollup or publication with success stubs. Do not install dependencies or mutate live GitHub refs without current exact authority.

## Data structures

Reuse the existing review registry and generation-bound action ledger. Preserve original request digest, review URL/forge/route/generation, observed heads, approval/scope references, claim/budget and accepted receipts. Reconciliation records fresh exact local/remote source and actual target pins, base, content/ancestry proof, observation revision and typed outcome. Classification passes the lane, proof/reason, conflict paths and acceptance obligations to the existing guarded action. No new ledger.

## API contracts

Keep the existing recover_feature, scoped request adapter, inspect/admit_open_review_repair and review-health entry points. Resolve direct-parent authority separately from registered actual target. Re-read the current evidence and authority under the lifecycle fence; changed identity, dirty work, divergence, missing evidence or competing authority returns an actionable refusal/wait. A healthy exact observation remains passive. Classification selects mechanical, bounded semantic owner action, substantial Task work or material approval change. Later execution and publication remain with the assigned dependent Features.

## Logic flow

```mermaid
flowchart TD
  A[Fresh original review observation] --> B{Route, owner, proof and exact checks current?}
  B -->|Unavailable or material drift| W[Typed wait or owner decision]
  B -->|Current| C[Persist observation using generation CAS]
  C -->|Healthy| H[Passive reconciliation]
  C -->|Actionable| D[Reassess unadmitted request under lifecycle fence]
  D --> E{Classify merge and scope proof}
  E -->|Mechanical| F[Existing guarded action]
  E -->|Bounded semantic| G[One owner session]
  E -->|Substantial| T[Existing Task-shaped admission]
  E -->|Material approval| W
  D -->|Writer exists or restart| J[Join existing generation]
```

## Task breakdown
- task_065_001_004
- task_065_001_003
- task_065_001_002
- task_065_001_001

1. `task_065_001_001` — route and generation reconciliation, including completed Feature direct-parent recovery and green published descendant evidence (revised at `50f468f84`).
2. `task_065_001_002` — repair classification and guarded lane admission after Task 001 (revised at `5473d32e5`).
3. `task_065_001_003` — independent real-Git admission, retarget, classification, restart and architecture contract verification after both implementation Tasks (revised at `282528ed0`). Include the merged-only native retarget and policy-aware closeout as preservation controls.

Planning evidence and audit skeleton: `docs/feature_artifacts/feat_065_001/architecture-planning.md`. Reviewed the synchronized `cascade/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/epic/DESIGN.md`, model.dsl, views.dsl and workspace.contract.json against the baseline and proposal. Existing Feature and Watchdog design additions preserve the accepted-retarget control; model bytes and ownership are unchanged from the earlier proposal, and the current source anchors pass validation. The original browser evidence pins proposal `d7665035514170306b292477f9b9179419fc25c7`; it remains historical evidence. The Architect must reconcile publication lineage and publish the synchronized design/model/plan tuple, with current navigation evidence, before dispatch.

## Risks & upward questions

Feature planning approval and revision-pinned architecture publication on the synchronized baseline remain required before implementation dispatch. External live-ref/credential authority and any unavailable rendered navigation evidence remain explicit acceptance prerequisites.

## Decision log

- `dec_001` · 2026-12-23 · Feature Architect · **Task breakdown**
  Chose Sequence route/generation reconciliation, repair classification, then independent real-Git contract verification. Retain the existing authority, action ledger and publisher boundaries..
  Rationale: Baseline source shows direct Epic target coupling and open advanced-source observation gaps; existing exact retarget, supersession, replay and acceptance safeguards remain applicable. Sequential integration avoids competing changes to admission and shared model fragments and gives independent verification the combined delivered candidate.
  Honors: Feature scope, accepted-scope reconciliation, shared delivery contract and REQ-REVIEW-OWNER-001.

- `dec_002` · 2026-12-23 · Feature Lead · **Accepted-scope reconciliation and ownership**
  Chose Retain the three Task identities and sequence on the synchronized 8e377b899 baseline, treating PR #374 as a merged-retarget preservation control. Require current architecture publication and planning approval before dispatch..
  Rationale: The guarded parent-derived update is present in both branches. Source inspection and 183 focused checks confirm the merged-only disposition and policy-aware postcheck baseline, while open advanced-source evidence and direct-parent/actual-target coupling remain in the admission paths. The classifier and independent integrated acceptance remain separate work boundaries.
  Honors: Epic 065 accepted scope, Epic architecture handoff, REQ-REVIEW-OWNER-001, REQ-REVIEW-DELIVERY-001 and REQ-FEATURE-REPAIR-002/003..

- `dec_003` · 2026-12-23 · Feature Lead · **Task breakdown**
  Chose Add task_065_001_004 after task_065_001_003 for the explicitly authorized one-link correction in cascade/DESIGN.md and independent delivery review before architecture republication..
  Rationale: Task 003 independently confirmed the broken fragment on the implemented candidate. Epic 065 granted scope for precisely this correction and assigned the downstream audit convergence and stacked-closeout findings to Feature 004. The separate fixer preserves Task 003's independent evidence and retains existing admission scope, dependencies and approvals.
  Honors: Epic 065 message epic065-task003-audit-disposition-link-scope, shared delivery contract, design source/link verification and Task ownership..

## Closeout

Completed child work: `task_065_001_001` (Reconcile original-review route, evidence generations and completed Feature recovery), `task_065_001_002` (Classify exact review repair material and admit the appropriate guarded lane), `task_065_001_003` (Independently verify registered real-Git admission, retarget, classification and restart), `task_065_001_004` (Correct the shared design link for repair admission).
