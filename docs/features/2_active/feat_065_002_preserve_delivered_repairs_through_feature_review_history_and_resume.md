---
id: feat_065_002
title: Preserve delivered repairs through Feature review history and resume
tier: feature
status: active
parent: epic_065
children:
- task_065_002_001
- task_065_002_002
- task_065_002_003
depends_on:
- feat_065_001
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
approved_at: '2026-12-23T15:29:00.603279+00:00'
---
# Preserve delivered repairs through Feature review history and resume

## Parent Epic

epic_065

## Scope

Feature repair continuation, review history preparation and independent candidate verification.

## Outcome
A completed validated repair survives Feature history preparation and lifecycle normalization and advances the existing original-review action even when the Task is already delivered and the merge queue is empty.

## Scope and acceptance
- Reproduce PR #342 with real Git and production repair, Task rollup, Feature publication preparation and validation. An advancing Epic target causes a true semantic conflict; deliver the resolved Task before triggering recovery.
- Pin and preserve resolved content, the repair-introduction authority, current approved Feature scope, target ancestry or an equivalent exact pair merge proof, accepted terminal history, all completed Task records and unrelated Epic-target files.
- Prove that normalization cannot restore the Feature spec to backlog, discard the target merge proof, silently omit a completed Task, or substitute an unvalidated tree.
- Reconcile the existing action/receipt from durable Task delivery when the queue entry is gone. Retain generation, claim, validator budget and child identity; no extra repair Task or operator Git work. Replay after interruption at delivery, normalization and receipt persistence must converge.
- Revalidate the resulting source/target candidate through existing board/history and project checks before exposing readiness to the publisher. Red validation, dirty work, movement or stale authority preserves work and yields a typed prerequisite.
- Produce the exact candidate and durable continuation consumed by the guarded publication feature; local delivery alone is not verification.

## Planned Task boundaries and architecture
1. Delivered-action continuation Task: cascade/task_rollup.py::_feature_repair_delivery_link, queued_delivery_evidence and delivery_evidence_is_current; cascade/feature/repair.py::mark_feature_repair_delivery_pending; cascade/boss/rollup.py::current_feature_obligation. Own cascade-task-code, cascade-feature-code and cascade-boss-code lifecycle links plus cascade/task/DESIGN.md, cascade/feature/DESIGN.md and cascade/boss/DESIGN.md.
2. Repair-preserving publication Task: cascade/feature/publication.py::prepare_feature_publication, _build_publication_tail and validate_feature_publication; cascade/review_validation.py::materialize_exact_merge_candidate and prove_accepted_terminal_history. Own cascade-feature-code and cascade-teams-code relationships; exact snapshot/tree/history tests in tests/feature/test_publication.py, tests/test_review_publication_safeguards.py and tests/test_late_repair_convergence.py.
The Feature design owns shaping, the shared cascade/DESIGN.md owns publication safety; keep requirements single-owned.

## Accepted-scope reconciliation and ownership

Planning baseline: main `0b7d43119`, integrated by `bd543c5f2`. Preserve this Feature identity and dependency order. Assess merged fixes first; PR #370's same-generation continuation behavior is a regression to retain, not an assumption of missing implementation.

- The delivered-action continuation Task also owns advancement directly from durable stage receipts. Support both Task-shaped delivery and Feature 001's bounded owner action. After each completed stage, admit the next eligible stage on the next safe supervisor sweep without status-only model turns, renewed planning, unrelated backlog waits or a redundant Task merge lifecycle. Completion at a child's own boundary remains completed while publication/independent acceptance is pending.
- Reproduce early generation binding during PR #366 repair: generation 2 may already match while the child is still running. After exact child delivery, resume the existing publisher on that generation until exact candidate proof exists; generation equality alone is not publication. Cover restart before push and replay after candidate-proof persistence without another push. Preserve generation linkage and independent acceptance/human review requirements.
- Reuse validation and accepted evidence only when every relevant pinned input and material fingerprint is proven unchanged or equivalent under the existing matcher. Changed source/target, material acceptance bytes, policy, scope or runtime invalidates affected evidence. Red results, finite budget, backoff and refusal remain durable across restart. Keep a single claim and original recovery budget; do not reset them to reduce elapsed time.
- The history-preparation Task retains accountable ownership of the mixed ordinary remote checkpoint incident in the committed mixed-checkpoint handoff: remote `14318458212eb265f3a2997b27320a142115a2cc`, registered base `8eadbeef38b260022a563020de995a6a879fc718`, signed descendant `89533962c`, historical Epic-only commit `68d985e79aa7` and repeated ordinary Task trailers. Reproduce via `prepare_feature_publication`, `_build_publication_tail`, `validate_feature_publication` with positive and negative real-Git controls. Accepted-history/partial-publication guards must retain unrelated content and refuse unproved provenance; no rewriting accepted Feature evidence or bypassing guards. The merged-main assessment determines any remaining code change.
- Extend continuation/history Task acceptance with same-generation publication, action-shaped repair, evidence reuse/invalidation and one durable next-stage transition under concurrent sweeps. Own `cascade-feature-code`, `cascade-task-code`, `cascade-boss-code`, `cascade-teams-code`; inspect the actual Feature review poller before naming new anchors. Reconcile Feature/Task/Boss/shared designs and exact native Code links against delivered code.

## Shared delivery contract

Implement only the assigned slice of the owning Epic brief. Reuse the existing action ledger, registry, single-writer claims, finite incident/validator budgets, scoped provider/service operations and approved checks. A refreshed observation is evidence, never approval to push or reopen accepted work. Preserve original review URL, accepted history, completed Tasks, unrelated paths and operator checkout.

Before Task dispatch, the Feature Architect must publish revision-pinned DESIGN.md and C4 evidence. Feature planning must mint named Tasks for the implementation boundaries below and copy their architecture acceptance criteria. Those Tasks own new native Structurizr Code declarations with real sourcePath/sourceSymbol, declaration kind and component ownership; no speculative symbols or separately deployed module boxes. Reconcile model.dsl, views.dsl and workspace.contract.json together. Verify normal execution and failure/restart from source, context → container → component → Code, Level up, deep links and pinned source opening. Check renamed/deleted anchors, warm artifact reuse and unchanged render bounds. Record measured evidence and gaps in work records.

Run focused real-Git journeys and production-path integration checks. Script only forge/provider transport and deterministic evidence; do not replace admission, ownership, repair, candidate validation, rollup or publication with success stubs. Do not install dependencies or mutate live GitHub refs without current exact authority.

## Data structures

Join the original action ID and generation to the approved introduction, review route, claim, budget and validated pair. Task delivery also binds the reserved child and completed merge receipt. Bounded owner actions supply a completed stage receipt. Keep scheduling state independent from delivery proof.

## API contracts

Each sweep consumes the durable receipt and returns one next stage or a typed prerequisite. Re-read exact material inputs under the existing claim before writing the transition. Candidate readiness carries the normalized source, current target, resolved tree, accepted terminal history and matching validation result.

## Logic flow

```mermaid
flowchart TD
  Receipt[Delivered Task or completed owner stage] --> Join[Join current repair action and generation]
  Join --> Tail[Shape history from validated deliveries]
  Tail --> Proof{Exact candidate and terminal history valid?}
  Proof -->|yes| Publisher[Resume original review]
  Proof -->|no| Hold[Retain work and typed prerequisite]
```

## Task breakdown
- task_065_002_003
- task_065_002_002
- task_065_002_001

## Diagram impact and planning verification

Proposal commit `8ae2057355eb2b2c6cb85357eb55ffb6dd2f86ef` pins `cascade/feature/DESIGN.md` and `model.dsl`, `views.dsl`, and `workspace.contract.json` under `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`.

| Views and owning design | Planning decision and implementation verification |
|---|---|
| cascade-landscape, cascade-context, cascade-containers (shared design) | Original operator, forge, supervisor, Git repositories and ledger retain their interfaces. Recovery consumes existing evidence without adding a runtime or store. Inspect context-to-container navigation. |
| cascade-supervisor-components, cascade-team-components (shared and team designs) | Task delivers, Feature shapes the candidate, Boss coordinates review and Watchdog independently verifies. Trace the same component boundaries to source. |
| cascade-task-code, cascade-feature-code, cascade-boss-code (Task 001) | The proposal links queue_task_merge to mark_feature_repair_delivery_pending and ensure_feature_review to _scoped_repair_publication_pending. Trace poll_feature_reviews, empty-queue delivery and same-generation restart. Reconcile actual bounded owner-action symbols and cascade-watchdog-code if its receipt consumer changes. |
| cascade-feature-code, cascade-teams-code (Task 002) | The proposal links prepare_feature_publication to _build_publication_tail. Trace normalized-tree validation to materialize_exact_merge_candidate and prove_accepted_terminal_history. Verify preserved bytes, active scope, all completed Tasks and exact ancestry or equivalent pair proof. |
| Feature behavior and cross-team evidence (Task 003) | Independently verify the integrated production path for both delivery shapes. Check source links and declaration kinds including renamed symbols, Level up, deep links, pinned source, warm artifact reuse and render limits. Interrupt after delivery, normalization and candidate-proof persistence. |

Reviewed `cascade/DESIGN.md` and the Feature, Task, Boss and Watchdog child designs. The Feature design owns REQ-FEATURE-REPAIR-HISTORY-001 and traces the delivery-to-publication sequence. Shared exact-history proof, Task delivery, Boss closeout and Watchdog acceptance retain their owners. Source-contract validation passed for 604 elements, 827 relationships and 25 views. Three focused real-Git mixed-checkpoint tests passed for receipted history, unreceipted trailers and an existing review. Implementation and integrated candidate acceptance remain with the three named Tasks.

## Risks & upward questions

Implementation remains unapproved. Feature planning must assess current-main fixes, name exact implementation/independent verification Tasks and reconcile architecture before dispatch. External live-ref/credential authority and any unavailable UI evidence remain explicit acceptance prerequisites.

## Decision log

- `dec_001` · 2026-12-23 · Feature Lead · **Task breakdown**
  Chose Sequence durable continuation (task_065_002_001), repair-preserving history and exact candidate preparation (task_065_002_002), then independent integrated-candidate verification (task_065_002_003)..
  Rationale: Inspected current checkout fc3a8bdb29243467e7a643cc29d57ad0c374bb3a: cascade/review.py already provides poll_feature_reviews, _scoped_repair_publication_pending and ensure_feature_review for same-generation continuation; cascade/feature/publication.py already has _is_ordinary_checkpoint and completed queue-merge provenance checks. Existing tests/feature/test_publication.py includes receipted mixed-checkpoint, unreceipted and existing-review refusals. Treat merged behavior as required regression evidence, extend only demonstrated gaps. Reviewed cascade/feature/DESIGN.md, cascade/task/DESIGN.md, cascade/boss/DESIGN.md and the existing architecture view/model/contract entries. Landscape/context and container boundaries remain the same actors, forge, supervisor/team runtime, repositories and ledger; cascade-team-components retains existing component ownership; implementation updates native cascade-task-code, cascade-feature-code, cascade-boss-code, cascade-teams-code and affected Watchdog Code/receipt interfaces as assigned, then verifies full-stack navigation, source anchors and normal/refusal/restart. Feature Architect owns revision-pinned proposal and evidence prior to dispatch; current backlog minting is planning only. No product implementation or design/model edits made, no test execution or rendering claimed. Independent Task requires exact candidate, production-path real-Git and architecture verification before integration acceptance.
  Honors: Existing Feature scope, accepted same-generation continuation and mixed checkpoint handoff; Feature 001 dependency satisfied; original action, approved scope, finite budgets, and existing publication safeguards retained..

- `dec_002` · 2026-12-23 · Feature Architect · **Diagram impact and planning verification**
  Chose Publish the Feature history and restart proposal at 8ae2057355eb2b2c6cb85357eb55ffb6dd2f86ef with native Feature and Boss Code views. The three existing Task records own implementation and independent verification..
  Rationale: Traced queue_task_merge through durable validation, publication tail construction and same-generation review resumption. Checked the three new Function anchors against Python declarations and resolved the design links. Source contract validated 604 elements, 827 relationships and 25 views. Three real-Git mixed-checkpoint controls passed. The first concurrent cold renders timed out at bindings. A bounded retry rendered the exact closure. Browser traversal on the proposal commit verified context, container, component, Code, Level up, restored deep links and pinned source for all three nodes, with one render operation and standard limits. Measured 95.35 seconds to load and 64.25 seconds for the warm three-node traversal. Final integrated delivery, refusal and restart remain Task acceptance.
  Honors: REQ-FEATURE-REPAIR-HISTORY-001, REQ-FEATURE-REPAIR-002 and DEC-FEATURE-REPAIR-001; existing Task, Boss, Watchdog and shared history-proof ownership, original review authority and recovery budget..
