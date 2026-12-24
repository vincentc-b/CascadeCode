---
id: feat_065_004
title: Independently verify repaired original reviews and publish the recovery audit
tier: feature
status: completed
parent: epic_065
children:
- task_065_004_001
- task_065_004_002
- task_065_004_003
- task_065_004_004
depends_on:
- feat_065_003
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 834c95b61d501080cc22a600bf4284ec968bf11b
created: '2026-12-22'
updated: '2026-12-24'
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
approved_at: '2026-12-23T15:29:04.750534+00:00'
---
# Independently verify repaired original reviews and publish the recovery audit

## Parent Epic

epic_065

## Scope

## Outcome
All required journeys finish at a newly observed exact original PR head with clean mergeability and green current required checks, then retain distinct accepted-merge CI, intended-target integration and lifecycle closeout evidence. War Room makes remaining obligations actionable.

## Scope and acceptance
- Integrate PR #342, stacked PR #352/#354 with real required-check regression, ordinary Feature CI failure and concurrent-Epic merge conflict end to end: deterministic observation → same owner/action → repair → original-source publication → independent exact-head verification. No operator shell intervention; assertions must inspect actual branch/history and final forge head.
- For each owner/route, finalize the audit matrix started by the admission feature: detection/routing/admission/provider visibility/workspace/validation/publication/postcheck, failure class, effective authority, evidence revision/test/live receipt and concrete operator prerequisite. Every supported repair gap is fixed or explicitly blocks acceptance; unknown evidence is never success.
- Verify stale green cannot validate a new head, current head checks include Recovery contract even without branch protection, missing/skipped/cancelled/pending checks remain unverified, and accepted merge SHA checks cannot be replaced with source checks. Human merge remains separate from autonomous publication; intended target and exact accepted CI independently gate closeout.
- Repeat supervision ticks, restart and concurrent ticks join the same durable action, preserve finite budgets/backoff and one writer, and produce zero model calls for passive/unchanged observations.
- War Room shows accountable team, last check/evidence freshness, current stage, original review URL and specific next prerequisite. Use User input needed only for a concrete human decision/permission with a response link. Do not expose sensitive forge logs.
- Denied/stale authority, dirty/unavailable worktrees and external waits preserve all work. Live disposable-review proof must use the publication feature's production policy/credential path; scripted integration is necessary but cannot replace it.
- Run the documented bounded Recovery contract selection against final committed revision and meaningful focused additions. Coordinate Epic 070 integrated multi-Epic evidence without claiming its orchestration delivered here. Deliver repeatable setup/commands and sanitized receipts; any missing external acceptance proof blocks Epic completion.

## Mandatory-restoration prerequisite boundary

Feature 003 owns the bounded shared check-conclusion correction and exact corrected-candidate independent acceptance before its completion, through its normal corrective-plan and architecture guards. Feature 004 must not duplicate that correction or dispatch before its existing Feature 003 dependency completes. Consume the delivered correction and independently verify actual passing original mandatory runs versus skipped/neutral, missing/pending/cancelled/stale/moved evidence and persisted Watchdog/War Room agreement in integrated convergence/audit coverage. Retain all existing closeout, accepted-merge, Feature 002 F1–F5, legacy-provenance and external-authorization acceptance holds.

The implementation routing in Epic dec_025/dec_026 is superseded only for this prerequisite. The snapshot/normalization/restoration shared and Watchdog DESIGN/native Code reconciliation travels with Feature 003's correction; this Feature reviews the delivered evidence against its own integrated candidate and reconciles any further changes it implements.

## Planned Task boundaries and architecture

The architecture proposal pins the [Boss design](../../../cascade/boss/DESIGN.md), [shared review evidence design](../../../cascade/DESIGN.md), [Watchdog design](../../../cascade/watchdog/DESIGN.md), [C4 workspace](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl), [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) and [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json) at `54332f7fc096af3ea1c9112a88933dbbc1d90719`. The corrected model declares the Watchdog restoration node before its snapshot relationship. The Boss and Watchdog Code nodes anchor existing source functions. Task delivery reconciles this proposal with implemented behavior and records the final disposition for each affected view.

| Level and view | Owner and effect |
|---|---|
| `cascade-landscape`, `cascade-context` | No planned change. Existing operators, teams, forge and approval boundaries remain the actors. |
| `cascade-containers` | No planned change. Existing supervisor, integration worktrees, review registry, action ledger and read-only War Room retain their roles. |
| `cascade-supervisor-components`, `cascade-team-components` | Task 001 checks Watchdog observation → Boss accepted-child lifecycle → Feature owner handoffs against current edges. Task 003 checks the existing dashboard reader. Update relationships only for a changed interface. |
| `cascade-boss-code`, `cascade-feature-code`, `cascade-teams-code` | Task 001 owns the accepted-child path in `review.py`, `completion_reconcile.py` and Boss Epic closeout. The proposal links `reconcile_completion`, `reconcile_feature_review_completions`, `_reconcile_stacked_acceptance` and the existing accepted-generation gate. Task 002 owns postcheck interfaces and changes Feature adapter Code if implicated. |
| `cascade-watchdog-code` | Tasks 001 and 002 reconcile their accepted-review health and audit/postcheck seams. Task 002 follows `dispatch_audit_recovery` through claim and execution to the original incident postcheck. Task 002 owns the bounded mandatory-result correction from `cascade/tracking.py::merge_request_snapshot`, `_github_check_results` and `_check_state` through persisted review evidence to `cascade/watchdog/incident_postcheck.py::record_mandatory_check_restoration` and the action ledger. Reconcile native normalization/snapshot/restoration nodes and relationships with the delivered source. Task 004 independently verifies exact-candidate restoration, refusals and restart/reload. |
| `cascade-dashboard-code` | Task 003 owns existing accountable review projection, HTTP and renderer links in War Room. The mandatory-result proposal uses the existing restoration receipt and read-only projection. Reconcile the War Room design and Code if the delivered receipt or projection changes and document the final-diff reason otherwise. |
| Supplementary behavior | Task 001 owns Boss/Watchdog/Feature closeout diagrams. Task 002 owns Watchdog postcheck and original incident/refusal/resume details. Task 003 owns War Room projection and reload. Shared `cascade/DESIGN.md` owns cross-directory review evidence; child designs own their local detail. |

The Lead reviewed the shared, Boss, Feature, Watchdog and War Room designs and the pinned parent design at `9253fe1db`. The existing actors, runtime boundaries and component owners accommodate the correction. Review traces the original review observation through normalization and the registry to the ledger restoration receipt, including insufficient evidence, interrupted writes and restart. The focused C4 source, reconstructed-design and documentation tests passed 208 checks with the revised proposal. Architect review must render and publish the exact current plan and model through the ordinary gate before execution, including navigation and source pins for the added Watchdog nodes. The earlier Boss-only request covers a superseded plan revision. Task 004 verifies final source contracts, context-to-Code, Level up, deep links, pinned source and warm reuse.

## Accepted-scope reconciliation and ownership

Planning baseline: main `0b7d43119`, integrated by `bd543c5f2`. Preserve this Feature identity and dependency order. Retain working accepted-review postchecks/disposition guards from main; implement the demonstrated reconciliation/closeout gaps, not replacement infrastructure.

- Add an accepted-child reconciliation and closeout Task. On authoritative accepted-review observation, activation/restart and an authorized human Epic closeout request, enumerate the complete owned child inventory, including registry-closed reviews. Reproduce the four-Feature PR #352/#354/#357/#366 incident with stale open/closed registry pins and never-admitted versus delivered repair generations.
- In one bounded deterministic pass use bounded parallel read-only forge observations; verify actual review identity/route/accepted heads, exact merge and required CI, intended-target ancestry, canonical delivery and material independent acceptance evidence. Reconcile legitimate retargets/advancements while retaining earlier observations. Resume delivered repairs' independent postchecks. Supersede obsolete never-admitted requests only through the existing generation-bound absence-of-authority/execution/children/writer guard; never retire a live action or infer delivery from document status.
- Persist review/lifecycle transitions and completion events through normal guards. Evaluate all children together; report each genuine blocker with Feature, evidence, owner and next permitted action. Resume the same durable authorized closeout intent at the first eligible sweep and publish at most one Epic-to-trunk review through ordinary preflight, validation and exact source lease. No new Tasks, repeat human clicks, routine parent turns or redundant verification turns for already-proven delivery. Preserve human Epic PR approval, required CI, accepted-merge verification and guarded worktree retirement.
- Exercise approved retargets, wrong target/unmerged closure, incomplete acceptance, red/unknown/stale CI, absent provenance, changed/conflicting heads, active versus unexecuted repairs, interrupted reconciliation, concurrent sweeps and repeated requests. Assert idempotent child transitions/publication, one closeout intent, zero model calls when sufficient evidence exists and no operator shell repair.
- Task 002 is the sole implementation owner for the mandatory-result correction under Epic `dec_029/030`. Require persisted evidence of a fresh actual success/passed outcome for the original mandatory name and producer, a distinct current run, unchanged policy and the exact published source/target pair. Known-empty forge policy retains project-mandatory obligations. Preserve optional/forge-only semantics, original authority and budget, source-only lease, registry/action-ledger fences and publication/validation receipts. A legacy row without explicit pass evidence requires fresh evidence. Task 004 independently verifies the delivered correction, including fresh success, skipped, neutral, missing, pending, cancelled, stale, moved and malformed results, repeat/interruption/restart and persisted Watchdog/War Room agreement after reload.
- Extend the independent postcheck Task to verify Feature 003's active-repair independent acceptance assignment on the delivered revision, successful and failed verifier/correction, unchanged-evidence reuse and relevant-input invalidation. Required pre-review acceptance and accepted-merge CI remain separate obligations. Retain completed child status while reporting the actual remaining publication or verification operation.
- Extend integrated audit acceptance with controlled clean/equivalent, bounded semantic PR #366-like and substantial-work journeys. Assert zero agent turns/Tasks for eligible mechanical reconciliation, one accountable bounded repair session plus scoped independent review when required, and ordinary Task execution for material work. Assert each original PR updates once per validated candidate. Measure version-pinned detection/admission, resolution, validation, review, orchestration, publication, CI and external/human waits; report median/tail, agent/Task counts and validator invocations. Target clean publication within two available sweeps plus measured necessary Git/validation time, each bounded-repair stage on its next eligible sweep, and close-request readiness at the first eligible sweep after evidence exists. Report actual limitations, not universal latency guarantees; coordinate Epic 061/066/070 interfaces through authorized channels.
- Closeout Task owns `cascade/review_health.py::_reconcile_accepted_review_health`, `cascade/watchdog/incident_postcheck.py::reconcile_open_review_repair`, `cascade/feature/repair.py::supersede_unexecuted_feature_repair`, `cascade/boss/epic_complete.py::confirm_epic_complete_result`, `_incomplete_epic_review_children` and `_child_feature_satisfies_closeout`, plus shared registry/normal lifecycle boundaries. Own `cascade-watchdog-code`, `cascade-boss-code`, `cascade-feature-code`, `cascade-teams-code` and supervisor/team component relationships; reconcile shared/Watchdog/Boss/Feature designs with real implemented symbols and normal/failure/restart flow.
- War Room remains the existing Operate surface for operators: show accountable owner, actual remaining operation, last evidence, elapsed waiting and concrete external prerequisite across completed, publishing, verifying, denied and User input needed states. Preserve confirmed tokens/components and responsive conventions. Require keyboard-accessible response links, readable status without color alone, representative desktop/narrow viewports and current rendered evidence. Assign separate UI implementation and independent verification Tasks with the scoped UI adapter in actual skills metadata; reuse existing PRODUCT.md/UI-DESIGN.md and token ownership. No visual redesign is requested. Missing verified UI inputs/skills or rendered proof is explicit, not a waiver.

## Shared delivery contract

Implement only the assigned slice of the owning Epic brief. Reuse the existing action ledger, registry, single-writer claims, finite incident/validator budgets, scoped provider/service operations and approved checks. A refreshed observation is evidence, never approval to push or reopen accepted work. Preserve original review URL, accepted history, completed Tasks, unrelated paths and operator checkout.

Before Task dispatch, the Feature Architect must publish revision-pinned DESIGN.md and C4 evidence. Feature planning must mint named Tasks for the implementation boundaries below and copy their architecture acceptance criteria. Those Tasks own new native Structurizr Code declarations with real sourcePath/sourceSymbol, declaration kind and component ownership; no speculative symbols or separately deployed module boxes. Reconcile model.dsl, views.dsl and workspace.contract.json together. Verify normal execution and failure/restart from source, context → container → component → Code, Level up, deep links and pinned source opening. Check renamed/deleted anchors, warm artifact reuse and unchanged render bounds. Record measured evidence and gaps in work records.

Run focused real-Git journeys and production-path integration checks. Script only forge/provider transport and deterministic evidence; do not replace admission, ownership, repair, candidate validation, rollup or publication with success stubs. Do not install dependencies or mutate live GitHub refs without current exact authority.

## Data structures

Reuse the existing registry review generation, exact accepted source and merge identity, intended-target integration anchor, publication and verification receipts, action/claim/budget and lifecycle receipt. Match immutable identities before a durable write. Derive the War Room projection from stored evidence, including stage, accountable owner, original review URL, freshness, waiting duration and next permitted operation. Unknown evidence remains visible.

## API contracts

Reconciliation consumes current read-only observations and applies lifecycle writes through the incumbent guarded operations. The existing War Room board/Feature room and open-review routes consume the same sanitized projection. An operator response uses the existing authenticated request and response route tied to a concrete decision. A read or a status page cannot confer write authority.

## Logic flow

```mermaid
flowchart TD
  A[Observe original review and durable generation] --> B[Read owned child inventory and current evidence]
  B --> C{Exact identity, CI, target ancestry and proof}
  C -->|Missing or stale| D[Retain evidence and report blocker]
  C -->|Current| E[Apply guarded child completion or resume postcheck]
  E --> F{All children eligible and authorized closeout intent}
  F -->|Eligible| G[Resume one leased Epic review publication]
  F -->|Waiting| D
  G --> H[Observe human merge, accepted CI and final closeout]
  D -->|Next eligible sweep or restart| A
```

## Task breakdown

| Task | Deliverable | Prerequisites |
|---|---|---|
| `task_065_004_001` | Accepted stacked child reconciliation and authorized Epic closeout | Feature 003 canonical dependency is satisfied |
| `task_065_004_002` | Mandatory-result correction, independent postchecks and Watchdog audit convergence diagnosis | 001 |
| `task_065_004_003` | War Room recovery obligation UI and projection | 002 |
| `task_065_004_004` | Independent exact-candidate mandatory restoration, integrated convergence, browser review and recovery audit | 001, 002 and 003 |

The two War Room Tasks carry `skills/ui-design/SKILL.md` in persisted metadata and the mirrored Skills section. The existing War Room is an Operate surface for engineering operators. Reuse `PRODUCT.md`, `cascade/war_room/UI-DESIGN.md` and the existing tokens and components. Verify keyboard focus and response links, text status and responsive evidence at 1280 px and 390 px. The verified Impeccable archive and engine are absent from the observed Epic manifest. Confirm an authorized verified input location or record the adapter evidence gap and continue permissible source and rendered review through the ordinary UI workflow.

## Risks & upward questions

- Feature 003 is canonically complete and its dependency remains satisfied. The starting checkout includes Feature 002 continuation delivery `6a3f9bada` and Feature 003's retained authority/publication deliveries. Preserve Feature 003's independent negative mandatory-result finding on `7ce3174e8a239f6c1cbcdba27cf7bf45d08d2c44`. Task 004 binds its acceptance to the actual integrated Task 002 correction and exact Feature 003 publication and authority inputs.
- Retain the two named stacked tests and separate split-root audit-dispatch finding under Tasks 001 and 002. Reuse original finite budgets and compare pinned baseline and candidate. The earlier dispatch finding and the Feature 002 receipt-continuation regressions have distinct reported failure boundaries.
- Task 004 is the one deduplicated Feature 004 fallback for Feature 002's F1–F5 under Epic `dec_017/018` if the guarded Feature 002 verifier lane remains unavailable. Verify actual integrated bytes and link evidence back to the history owner. F3 remains an external fail-closed prerequisite pending authenticated original publication provenance and separately current authority. Preserve F5 live/human proof requirements and obtain metadata-only disposable original-review authority through the existing Epic supervisor/operator relay. Carry any missing independent UI, production authority or other required evidence as a blocker.
- The four existing Tasks remain the complete backlog. The revised contracts are Task 002 `c8793b112fc568ae85c3a39e370babc1203aedbe` and Task 004 `15ed4447dd9a0c5e30b9137d6a8b8b95080f75fa`. Feature Architect revision-pinned review and publication of the corrected plan/design/model tuple are the next planning gate.

## Decision log

None yet.

- `dec_001` · 2026-12-24 · Feature Lead · **Task sequencing and integrated evidence**
  Chose Sequence accepted-child closeout, independent postchecks and audit diagnosis, then the War Room implementation. Admit one independent integrated verifier after those deliveries, with the UI adapter also assigned to both UI roles..
  Rationale: The Task dependencies keep the shared accepted-review code changes serial and let War Room consume real operation evidence. One independent verifier covers rendered UI and the final integrated journeys. The canonical Feature 003 dependency permits planning, while its mandatory restoration, Feature 002 exact-candidate and legacy findings, and live and human proof remain explicit acceptance prerequisites. The Boss proposal at b8dc99d432149ae58d7569d554ad4f55a5911975 adds existing source anchors; Feature Architect still owns review and revision-pinned publication before Task dispatch.
  Honors: Epic dec_017/018, dec_025–027 and the existing approved closeout, Watchdog, audit and War Room scope..

- `dec_026` · 2026-12-24 · Feature Lead · **Mandatory-check correction and independent acceptance**
  Chose Assign the single bounded mandatory-result correction to existing Task 002 and independent exact-candidate verification to existing Task 004..
  Rationale: Feature 003 is canonically complete. Its independent finding shows that skipped and neutral GitHub conclusions can be collapsed into success before Watchdog records restoration. The shared snapshot and registry must preserve actual-pass evidence, and Watchdog must join it to the exact original published review pair, policy, producer and distinct run under the existing authority and budget. Preserve Feature 003 findings and receipts, the four-Task sequence, Feature 002 F1–F5 including legacy provenance, and live and human acceptance holds. Publish the corrected Boss and Watchdog proposal against the exact plan through the Architect gate before execution.
  Honors: Epic dec_029 and dec_030, with dec_027/028 superseded only for mandatory-result routing.

- `dec_031` · 2026-12-24 · Feature Architect · **Planned Task boundaries and architecture**
  Chose Pin the Boss, shared and Watchdog designs and the complete C4 model closure at 54332f7fc096af3ea1c9112a88933dbbc1d90719. The Feature Architect publishes the exact current plan and architecture tuple before dispatch..
  Rationale: The earlier model places the snapshot-to-restoration relationship before its destination declaration. The reviewed correction changes declaration order and preserves the relationship and ownership. Task 002 retains the mandatory-result correction and Task 004 retains independent integrated verification. External and independent acceptance holds remain open.
  Honors: Epic dec_029–dec_032 and Feature dec_026..

## Closeout

Completed child work: `task_065_004_001` (Reconcile accepted stacked child reviews and resume authorized Epic closeout), `task_065_004_002` (Verify published repairs through exact independent postchecks and diagnose audit convergence), `task_065_004_003` (Show exact review recovery obligations in War Room), `task_065_004_004` (Independently verify integrated repair and closeout and publish the recovery audit).
