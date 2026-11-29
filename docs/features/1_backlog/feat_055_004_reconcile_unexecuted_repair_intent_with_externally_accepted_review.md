---
id: feat_055_004
title: Reconcile unexecuted repair intent with externally accepted review
tier: feature
status: backlog
parent: epic_055
children: []
depends_on:
- feat_055_001
- feat_055_002
- feat_055_003
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-29'
updated: '2026-11-29'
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
---
# Reconcile externally merged reviews without fabricating repair execution

## Parent Epic

epic_055

## Scope

In reply to: feat_055_004/cmt_001 and epic_055/cmt_001, cmt_002 and cmt_003. Reconcile original historical reviews #289, #290 and #291 through one guarded external-merge path. Preserve immutable prior review observations, generations, action ownership, source/target pins and approval provenance. For Feature 3 only, distinguish its never-admitted repair intent from executed repair. Independently replay acceptance, architecture promotion, closeout and actual team retirement. This corrective implementation receives its own review; it must not replace any original review or reopen accepted implementation work.

Successful activation of an externally prepared installed-package candidate is deferred, with explicit operator approval, to [follow-up #293](https://github.com/vincentc-b/CascadeCode/issues/293). Epic Manager for epic_055 is the accountable acceptance owner. The demonstration remains unverified. Package interfaces, authority/refusal/recovery checks and all other Epic acceptance remain in scope. No installation, credential creation, CI waiver or fabricated receipt is authorized.

## Evidence and sequencing

Planning evidence to re-observe before mutation:

| Original work/review | Stored versus merged source | Required evidence |
|---|---|---|
| feat_055_001 / #289 | stored eaf082b8; merged source 827f4b32 | Fresh full source/merge/first-parent/tree identity, review acceptance, exact merge CI, architecture and approval provenance. Targeted reconciliation reports review_evidence_persistence_failed. |
| feat_055_002 / #290 | stored 7bde1872; merged source 5d2ae6b5 | The same common external-source advancement path, without requiring or synthesizing a repair action. Targeted reconciliation reports review_evidence_persistence_failed. |
| feat_055_003 / #291 | stored adb46c49; merged source 41c57759e295f9dbc18efe6d3c9df04caca3525f | Accepted merge ce11e7c514bce8de318dd1c44d3a8ee28e85d26e, actual first parent 8b452657e0a3ec9265401223424c00032a8fc753, tree 2bcdf271527f58f8f478afaff74d9b6c17d42f1b. Preserve old cf270e48 observation rather than mislabel it as actual first parent. |

Feature 3 action feature_repair:feat_055_003:c24a68e14c39f66ead250fe8 remains generation 1 waiting/stale_target_head with no admitted authority or execution; original review registry is generation 0. Source Recovery contract run 46311707690 passed on 41c57759. All three historical merge SHAs currently lack check runs. Source success, empty checks and local tests are not accepted-merge CI. PR #292 owns future epic-push CI triggers; do not duplicate its workflow change or infer that it validates historical merges. Obtain exact historical merge evidence under current policy through the existing CI reader, or retain a typed prerequisite. Do not rewrite old commits merely to add a workflow.

The intended sequencing treats the affected teams as evidence subjects, not executable prerequisites whose unresolved delivery gates block their own correction. **Canonical metadata still lists feat_055_001, feat_055_002 and feat_055_003 in depends_on.** The Epic MCP write_doc adapter reloads canonical metadata and ignores supplied metadata changes (cascade/board/serde.py:work_doc_from_dict); the attempted empty list did not persist. A supported lifecycle/plan-metadata owner must remove those executable dependencies and verify the resulting dependency projection before sign-off, approval or dispatch. Preserve the original disposition's accepted-work references as historical provenance; do not rewrite that ledger. Do not bypass this limitation by editing canonical files directly. Ordinary readiness and current corrective signatures/human approval remain required.

## Interfaces, persistence and refusal contract

1. **Common external-merge reconciliation.** Extend the existing review reconciliation owner and record_feature_review_evidence; reuse the review registry, exact-SHA CI reader, approval evidence and architecture promotion interfaces. Resolve canonical product/tracking roots and the original Feature owner. Capture forge evidence outside locks and recheck exact owner, original review URL/forge/route, stored generation and pins, actual merged source, merge commit, first parent/tree and intended target reachability under existing lifecycle/registry fences. Accept external source advancement only with inspectable lineage and a bounded append-only observation linking old and new evidence. Preserve prior records; do not overwrite old pins to make a failed generation look accepted. Features 1 and 2 use this path without repair requests.
2. **Unexecuted disposition.** When a never-admitted request exists, the supported parent/human-authorized adapter uses the existing Feature repair store and locks. Recheck action ID, owner, request/content digest, generation and original pins, and prove absence of authority event, introduction commit/blob, reserved repair child, claim, incident budget, lease, queued execution authority and execution result. Unknown absence, moved evidence, a newer generation or any admitted/authority-bearing/executed state refuses. Persist a distinct superseded/unexecuted terminal disposition with bounded evidence references. Retain the original generation and all audit evidence; never set admitted, executed or verified. Do not retag registry generation 0 as repair generation 1.
3. **Separate acceptance.** Disposition is not acceptance. Reuse current review/CI/history gates to establish accepted source, exact merge and actual first-parent/tree. Missing/red exact-merge CI, unknown policy, foreign review, moved roots/owner, invalid source lineage or physical-history loss prevents acceptance. Preserve source CI separately. Any required synchronization of a diverged owned Epic checkout uses the existing exact-candidate/history workflow and preserves both histories.
4. **Approval and architecture.** Restore approval provenance only from authentic historical events and the exact approved revision. New corrective code needs its own approval. Reuse revision-pinned architecture publication/acceptance/promotion; a staged tuple is not promoted merely because a PR merged. Validate pinned model/contract/design inputs and accepted lineage; missing or changed tuples remain pending. Do not rewrite accepted snapshots.
5. **Independent closeout and retirement.** Extend existing Watchdog postcheck, Boss closeout (including terminal fast paths), Feature delivery and Workspace retirement consumers. A terminal unexecuted request neither blocks forever nor certifies success. Independently verify the accepted original review, exact CI, approval and architecture evidence before closure. Prove actual removal of each eligible affected team's checkout/registration and correct surviving document/transcript owner; a terminal board status or requested cleanup is insufficient. Retain descendants, branches, queue cursors, claims and incident reservations. Occupied/dirty/ambiguous owners refuse safe retirement.
6. **Restart.** Use existing durable action/review/publication stores and idempotency keys, without another scheduler or receipt ledger. Crash between disposition, source-advancement observation, review acceptance, promotion, postcheck and retirement resumes only missing steps after fresh evidence checks. Identical calls coalesce; changed evidence requires new proof. External merge must never emit repair execution authority.

## Task breakdown

Feature Lead decomposes these slices into Tasks before dispatch; no Tasks are minted in this unstaffed backlog Feature.

| Slice / owner | Delivery and acceptance |
|---|---|
| 1. Feature/review owner and parent adapter | Implement common external-source reconciliation for all three original reviews and optional owner-fenced unexecuted disposition in existing stores. Prove a no-repair-request path for Features 1/2 and the immutable generation-1 request path for Feature 3. Update owning Feature/Epic designs and actual changed Code nodes. |
| 2. Watchdog/Boss/Workspace and architecture consumers | Reuse independent postcheck, exact-SHA CI, approval, architecture promotion and terminal-history gates; separate disposition from accepted delivery. Prove closeout replay and actual retirement with surviving descendants/transcript owner. Update only affected interfaces and designs. |
| 3. Integrated acceptance / Feature Lead and Architect | Exercise supported APIs against isolated real Git repositories in colocated and split roots. Cover restart at each durable boundary, duplicate/concurrent calls, source advancement without a repair, newer repair generations, present authority/child/claim/budget/lease, wrong owner/pins/tree, missing/red CI, stale approval or architecture tuple, failed promotion/postcheck, dirty or occupied checkout, lost terminal history and interrupted retirement. Refusal preserves input records; replay neither duplicates execution/events nor rewrites provenance. Reuse focused existing suites and navigation/render tests rather than parallel implementations or redundant mock-heavy coverage. |
| 4. Operational reconciliation / authorized lifecycle owner, independent verifier | After corrective code is reviewed and available through authorized runtime ownership, reconcile #289–#291, record per-review exact source/merge/first-parent/tree/CI and architecture evidence, verify Feature 3's unexecuted disposition, rerun closeout and observe actual retirement. Report remaining prerequisites explicitly; implementation tests alone do not prove operational completion. Epic Manager retains follow-up #293 and the deferred/unverified row. |

Extend tests/feature/test_repair.py, tests/watchdog/test_parent_lifecycle_postcheck.py and relevant review, Boss and Workspace suites economically. Record finite timeouts, exact revisions, commands and actual results. PR #292's trigger implementation is excluded; historical evidence acquisition and refusal remain required.

## Design and diagram-impact inventory

Feature Architect owns architecture review; Task SWE reconciles source and owning designs. Review root DESIGN.md, cascade/DESIGN.md and cascade/{feature,epic,watchdog,boss,workspace}/DESIGN.md. Link existing REQ-FEATURE-REPAIR-002, REQ-WATCHDOG-REPAIR-POSTCHECK-001, REQ-BOSS-CLOSEOUT-001 and Workspace owner/history/retirement requirements rather than duplicate ownership.

| Level / views | Source and owner | Required impact and verification |
|---|---|---|
| Context: cascade-landscape, cascade-context | Root/package designs; operator and forge | Existing actors and authority remain. Confirm against final diff; unchanged if no boundary changes. |
| Containers: cascade-containers | Package/Workspace; existing supervisor, action/review/publication stores | No new runtime or persistence service. Verify existing boundaries still describe actual wiring. |
| Components: cascade-supervisor-components, cascade-team-components | Feature/Epic/Watchdog/Boss/Workspace | Update only changed parent-adapter, review reconciliation, independent verification or retirement relationships. |
| Code: cascade-feature-code, cascade-epic-code | feature/repair.py; team_supervision.request_feature_review_repair; review.py record_feature_review_evidence | Add real disposition and source-advancement entry points/callers after implementation; source-linked declaration kinds and ownership must match code. |
| Code: cascade-watchdog-code, cascade-boss-code | watchdog/incident_postcheck.reconcile_open_review_repair; boss/rollup.current_feature_obligation and try_complete_feature | Show independent acceptance/closeout replay and distinct unexecuted state where wiring changes. |
| Code: cascade-workspace-code, cascade-diagram-review-code | integration_worktree owner/retirement functions; branch_synchronization.merge_exact_lifecycle_candidate; existing architecture promotion | Reuse existing functions; update only relationships/symbols actually changed. Preserve pinned source and accepted architecture provenance. |
| Behavior in owning designs | Feature disposition/review path; Watchdog/Boss/Workspace postcheck and retirement | Explain normal flow, persistent owner, each interruption boundary and typed refusal. |

Authoritative source is architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}. Synchronize changed model and contract declarations. Reuse existing source-contract, bounded render/cache and context → container → component → Code navigation tests, Level up, deep link and representative pinned-source checks. Limit new checks to changed relationships/symbols and refusal/restart behavior; record concrete no-change reasons for other views. Retain native cascade.codeComponent and cascade.parent/sourcePath/sourceSymbol metadata and correct declaration kinds. No blanket new browser suite or per-view rendering startup. Closeout records reviewed designs, exact diff, verification and gaps; current DESIGN prose contains no delivery history. This planning revision changes scope, not runtime or model behavior.

## Deferred package demonstration

[Follow-up #293](https://github.com/vincentc-b/CascadeCode/issues/293), accountable acceptance owner **Epic Manager for epic_055**, independently tracks the successful externally prepared installed-package activation demonstration under operator approval epic_055/cmt_001. It is outside this corrective Feature and is not an Epic 55 closure dependency. Epic closeout explicitly records **deferred/unverified**, never passed.

The follow-up requires the named pre-existing environment/root and interpreter/entry, artifact/digest, recomputed installed-files/import-closure and dependency inventory, accepted reviewed/integrated bindings, protected current external signed receipt/key references, exact activation and recovery permission, isolated workspace/listener and bounded cleanup. Public prepare/activate/resume uses real processes and fresh independent launcher/worker same-transition/exec-generation verification. Any preparation/installation needs separate current exact human authorization. No synthetic/copied fixture, version or RECORD metadata substitutes. Existing package-capable interfaces, fail-closed authority/refusal and bounded recovery coverage remain required here.

## Approval and closeout

The previous e4d2cd54 signatures do not approve this changed plan. Resolve the canonical dependency-metadata blocker above before fresh sign-off. Require fresh revision-bound Epic Manager and Epic Architect signatures and then supported human corrective approval before dispatch. Scope approval to defer the package demonstration is already granted; it is not corrective-code approval. Keep human threads open.

### Corrective-work authorization

- Existing impact decision: eid_1a2c6e4cc2c0d0fe7f79; original handoff crh_eaacf044f804209a1d41 from feat_055_003/cmt_001.
- Original accepted-work references: feat_055_001, feat_055_002, feat_055_003; retain historical disposition/approval evidence.
- Expanded reconciliation subjects: those same three Features and original PRs #289–#291.
- Required executable dependencies: none. Current canonical depends_on still lists the three affected Features; supported metadata revision and readback are a pre-sign-off blocker.
- Current scope authority: epic_055/cmt_001, cmt_002, cmt_003 and feat_055_004/cmt_001.
- No closure until remaining lifecycle, review/CI, approval, design/C4, postcheck and retirement gates pass; package success is explicitly deferred to #293.

## Data structures

Extend existing bounded repair disposition and review observation records only. Keep immutable request/generation/pins separate from external-merge evidence and independently verified acceptance. Feature planning must specify exact fields and bounds before implementation.

## API contracts

Reuse supported parent-authorized lifecycle ingress and record_feature_review_evidence. No-repair external merges and optional unexecuted dispositions share acceptance gates; neither synthesizes repair authority.

## Logic flow

```mermaid
flowchart TD
    Observe[Fresh original review and merge evidence] --> Fence[Recheck canonical owner and immutable pins]
    Fence --> Request{Unadmitted request exists?}
    Request -->|yes| Absent[Prove no authority or execution]
    Absent --> Disposition[Persist unexecuted disposition]
    Request -->|no| Review[Reconcile external source and original review]
    Disposition --> Review
    Review --> Gates[Exact merge CI, approval and architecture promotion]
    Gates --> Postcheck[Independent closeout replay]
    Postcheck --> Retire[Prove actual safe retirement]
    Fence -->|changed or unknown| Refuse[Typed prerequisite, preserve evidence]
    Absent -->|authority present or unknown| Refuse
    Gates -->|missing or failed| Refuse
```

## Risks & upward questions

The current write_doc adapter cannot persist dependency metadata changes; route that exact pre-sign-off prerequisite to the supported lifecycle/plan-metadata owner. Historical exact-merge CI, authentic approval and architecture evidence remain operational prerequisites. Unsupported runtime capability requires an authorized owner handoff, not a direct ledger edit. Package success remains unverified in #293.

## Decision log

Scope revision is recorded by the owning Epic through record_decision with the four human comment references above.
