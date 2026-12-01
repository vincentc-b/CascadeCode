---
id: feat_055_004
title: Reconcile unexecuted repair intent with externally accepted review
tier: feature
status: completed
parent: epic_055
children:
- task_055_004_001
- task_055_004_002
- task_055_004_003
- task_055_004_004
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 1d2a51eb6107dc00315ae7c811efa2285bbb3d3c
created: '2026-11-29'
updated: '2026-11-30'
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
approved_at: '2026-11-29T23:00:23.806045+00:00'
---
# Reconcile externally merged reviews without fabricating repair execution

## Parent Epic

epic_055

## Scope

In reply to: feat_055_004/cmt_001, cmt_002 and epic_055/cmt_001, cmt_002 and cmt_003. Reconcile original historical reviews #289, #290 and #291 through one guarded external-merge path. Preserve immutable prior review observations, generations, action ownership, source/target pins and approval provenance. For Feature 3 only, distinguish its never-admitted repair intent from executed repair. Independently replay acceptance, architecture promotion, closeout and actual team retirement. This corrective implementation receives its own review; it must not replace any original review or reopen accepted implementation work.

Successful activation of an externally prepared installed-package candidate is deferred, with explicit operator approval, to [follow-up #293](https://github.com/vincentc-b/CascadeCode/issues/293). Epic Manager for epic_055 is the accountable acceptance owner. The demonstration remains unverified. Package interfaces, authority/refusal/recovery checks and all other Epic acceptance remain in scope. No installation, credential creation, CI waiver or fabricated receipt is authorized.

## Evidence and sequencing

Planning anchors from the owning Epic handoff; the execution owner must re-read normalized current evidence at each mutation gate:

| Original work/review | Stored versus merged source | Required evidence |
|---|---|---|
| feat_055_001 / #289 | stored eaf082b8; merged source 827f4b328dbb9368bd9557852d87a8874faa43a4; merge 513403b2571a3509f900aba5123e7ba42ef5ff09 | Recovery run 46319729031 reported successful with check head equal to the merge SHA. Approval anchor 371d174379e6da27ccd3e1dae3bf03818f730879 is reported; recompute its exact binding. The operator-approved architecture tuple c1d935eef97fbb81ca9dd88747b1b626f94c5d2d76e07fcb50c1a6ff205b35c1 pins plan/design to 827f4b32, but accepted/promotion are null and reconciliation_receipt_missing remains. Fresh first-parent/tree, review, CI policy and architecture evidence remain gates. Targeted reconciliation reports review_evidence_persistence_failed. |
| feat_055_002 / #290 | stored 7bde1872; merged source 5d2ae6b5b984caf8a8333d822a808ef6e6d06754; merge cf270e4804f20e14e0a9129971dc941cf3fd51bd | Recovery run 46319735282 reported successful with check head equal to the merge SHA. Approval anchor 6912cdca0c24a2b8558ccdad706d16a24a14f623 is reported; recompute its exact binding. Operator-approved architecture tuple 6ec965f4d826893f3ee43d06b02a8d38c15b80089568f5d070485631df6cfa4f pins plan/design to 5d2ae6b5; accepted/promotion are null and reconciliation_receipt_missing remains. Use the no-repair external-source path. Targeted reconciliation reports review_evidence_persistence_failed. |
| feat_055_003 / #291 | stored adb46c49; merged source 41c57759e295f9dbc18efe6d3c9df04caca3525f; merge ce11e7c514bce8de318dd1c44d3a8ee28e85d26e | Recovery run 46319740902 reported successful with check head equal to the merge SHA. Approval anchor 50aac1451316d075695037920d4af96f066f5906 is reported; recompute its exact binding. Operator-approved architecture tuple 74b3d749b5481c14861cfdc59915ea947f6ab383f3de35520a424ff7a476637a pins plan/design to 41c57759; accepted/promotion are null and reconciliation_receipt_missing remains. Actual first parent 8b452657e0a3ec9265401223424c00032a8fc753, tree 2bcdf271527f58f8f478afaff74d9b6c17d42f1b. Preserve the old cf270e48 observation. |

Epic read-only Git, filesystem and registry checks report that all three original paths, worktree registrations and `worktrees.json` entries are absent; their branches remain at 827f4b32, 5d2ae6b5 and 41c57759. `list_children` projects their completed documents in this Feature checkout. Treat those as prior retirement observations to verify through the normal owner, descendant and transcript-routing readbacks; do not recreate checkouts or repeat retirement to manufacture evidence. Absence alone does not establish accepted review, architecture promotion or postcheck. Absence alone does not establish accepted review, architecture promotion or postcheck.

Feature 3 action feature_repair:feat_055_003:c24a68e14c39f66ead250fe8 remains generation 1 waiting/stale_target_head with no admitted authority or execution; original review registry is generation 0. Source Recovery contract run 46311707690 passed on 41c57759. Epic evidence f2c20efa/dec_016 records successful Recovery runs 46319729031, 46319735282 and 46319740902 on the three original merge SHAs, with matching check heads. These are planning anchors, not persisted acceptance: re-read each normalized exact-SHA check and current policy through the existing CI reader. A source run or local test does not substitute. The approval-anchor documents were observed, but their exact revision bindings have not yet been proved here. PR #292 owns future epic-push CI triggers; it is not the source of these historical runs. Do not duplicate its workflow change or rewrite old commits merely to add a workflow.

The three original reviews supply historical evidence. The canonical dependency list is empty, confirmed at 6e8507f4. Preserve original accepted-work references in the disposition. Independent draft [PR #298](https://github.com/vincentc-b/CascadeCode/pull/298) owns the delivery-approval integration path; it is pending review and guarded integration. Keep each original human dispatch receipt intact. The authorized operator must explicitly confirm the exact delivered revision at its original merge. The original PRs reportedly have no forge review and no required review policy; fresh policy and feedback reads remain mandatory, and a required review or outstanding changes request blocks acceptance.

## Interfaces, persistence and refusal contract

1. **Common external-merge reconciliation.** Extend the existing review reconciliation owner and record_feature_review_evidence; reuse the review registry, exact-SHA CI reader, approval evidence and architecture promotion interfaces. Resolve canonical product/tracking roots and the original Feature owner. Capture forge evidence outside locks and recheck exact owner, original review URL/forge/route, stored generation and pins, actual merged source, merge commit, first parent/tree and intended target reachability under existing lifecycle/registry fences. Accept external source advancement only with inspectable lineage and a bounded append-only observation linking old and new evidence. Preserve prior records; do not overwrite old pins to make a failed generation look accepted. Features 1 and 2 use this path without repair requests.
2. **Unexecuted disposition.** When a never-admitted request exists, the supported parent/human-authorized adapter uses the existing Feature repair store and locks. Recheck action ID, owner, request/content digest, generation and original pins, and prove absence of authority event, introduction commit/blob, reserved repair child, claim, incident budget, lease, queued execution authority and execution result. Unknown absence, moved evidence, a newer generation or any admitted/authority-bearing/executed state refuses. Persist a distinct superseded/unexecuted terminal disposition with bounded evidence references. Retain the original generation and all audit evidence; never set admitted, executed or verified. Do not retag registry generation 0 as repair generation 1.
3. **Separate acceptance.** Disposition is not acceptance. Reuse current review/CI/history gates to establish accepted source, exact merge and actual first-parent/tree. Missing/red exact-merge CI, unknown policy, foreign review, moved roots/owner, invalid source lineage or physical-history loss prevents acceptance. Preserve source CI separately. Any required synchronization of a diverged owned Epic checkout uses the existing exact-candidate/history workflow and preserves both histories.
4. **Approval and architecture.** Preserve each original human dispatch receipt and bind a separate explicit operator decision to its exact delivered revision and original merge. Recheck current forge review policy and feedback; any required review or outstanding changes request must be satisfied. PR #298 owns this delivery-approval path, so Tasks consume its guarded result without duplicating the implementation. New corrective code needs its own approval. Reuse revision-pinned architecture publication/acceptance/promotion; a staged tuple is not promoted merely because a PR merged. Validate pinned model/contract/design inputs and accepted lineage; missing or changed tuples remain pending. Do not rewrite accepted snapshots.
5. **Independent closeout and retirement.** Extend existing Watchdog postcheck, Boss closeout (including terminal fast paths), Feature delivery and Workspace retirement consumers. A terminal unexecuted request neither blocks forever nor certifies success. Independently verify the accepted original review, exact CI, approval and architecture evidence before closure. Prove actual removal of each eligible affected team's checkout/registration and correct surviving document/transcript owner; a terminal board status or requested cleanup is insufficient. Retain descendants, branches, queue cursors, claims and incident reservations. Occupied/dirty/ambiguous owners refuse safe retirement.
6. **Restart.** Use existing durable action/review/publication stores and idempotency keys, without another scheduler or receipt ledger. Crash between disposition, source-advancement observation, review acceptance, promotion, postcheck and retirement resumes only missing steps after fresh evidence checks. Identical calls coalesce; changed evidence requires new proof. External merge must never emit repair execution authority.

## Task breakdown

1. task_055_004_001 — common external-merge reconciliation and optional unexecuted disposition; merged at 14726a37.
2. task_055_004_002 — independent acceptance, closeout and retirement gates; active after 001.
3. task_055_004_003 — integrated replay, refusal and architecture verification; depends on 002.
4. task_055_004_004 — operational reconciliation and readback of prior retirement for all three historical Features, with actual retirement only for any still-registered eligible checkout; depends on 003.

| Slice / owner | Delivery and acceptance |
|---|---|
| 1. Feature/review owner and parent adapter | Implement common external-source reconciliation for all three original reviews and optional owner-fenced unexecuted disposition in existing stores. Prove a no-repair-request path for Features 1/2 and the immutable generation-1 request path for Feature 3. Update owning Feature/Epic designs and actual changed Code nodes. |
| 2. Watchdog/Boss/Workspace and architecture consumers | Reuse independent postcheck, exact-SHA CI, approval, architecture promotion and terminal-history gates; separate disposition from accepted delivery. Consume the distinct dispatch and exact-delivery approval result from PR #298 after its own review and guarded integration; do not duplicate that path. Required forge review and outstanding changes requests still gate acceptance. Prove closeout replay and actual retirement with surviving descendants/transcript owner. Update only affected interfaces and designs. |
| 3. Integrated acceptance / Feature Lead and Architect | Exercise supported APIs against isolated real Git repositories in colocated and split roots. Cover restart at each durable boundary, duplicate/concurrent calls, source advancement without a repair, newer repair generations, present authority/child/claim/budget/lease, wrong owner/pins/tree, missing/red CI, stale approval or architecture tuple, failed promotion/postcheck, dirty or occupied checkout, lost terminal history and interrupted retirement. Refusal preserves input records; replay neither duplicates execution/events nor rewrites provenance. Reuse focused existing suites and navigation/render tests rather than parallel implementations or redundant mock-heavy coverage. |
| 4. Operational reconciliation / authorized lifecycle owner, independent verifier | After PR #298 and corrective code are reviewed, guardedly integrated and available through authorized runtime ownership, obtain the operator's separate explicit confirmation for each exact original delivered revision at its merge while retaining its dispatch receipt. Recheck forge review policy and outstanding changes requests, then reconcile #289–#291 with exact source/merge/first-parent/tree/CI and architecture evidence. Verify Feature 3's unexecuted disposition, rerun closeout, recheck the already absent checkouts and registrations for all three original Features plus surviving descendant/transcript ownership, and observe actual retirement only if any eligible checkout remains registered. Do not recreate or retire a historical checkout again merely for replay. Report remaining prerequisites explicitly; implementation tests alone do not prove operational completion. Epic Manager retains follow-up #293 and the deferred/unverified row. |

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

The Epic Manager and Epic Architect signed corrective contract 5ddce85b733256e0f141f684f6f05255af59d42e1794e92901f729ad18e70892, and supported human corrective approval is recorded at 2026-11-29T23:00:23.806045Z. The four Tasks are minted in dependency order. Task 001 merged at 14726a37, and Task 002 is active. Epic readback now reports all three historical checkouts and registrations absent and all three source-pinned architecture tuples operator-approved, while each tuple still lacks accepted/promotion and a reconciliation receipt. Task 004 must verify these observations through supported readbacks rather than repeat retirement. The approval receipt uses exact mode and currently reads stale against this Feature document (it was already stale at revision d221bef0); the supported approval owner must refresh authority for the current reviewed scope before any gate that requires a current receipt. The recorded approval timestamp alone cannot authorize admission. The separate operator-approved package deferral remains unverified under #293; retain both human threads and provenance.

### Corrective-work authorization

- Existing impact decision: eid_1a2c6e4cc2c0d0fe7f79; original handoff crh_eaacf044f804209a1d41 from feat_055_003/cmt_001.
- Original accepted-work references: feat_055_001, feat_055_002, feat_055_003; retain historical disposition/approval evidence.
- Expanded reconciliation subjects: those same three Features and original PRs #289–#291.
- Required executable dependencies: none.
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
    Review --> Gates[Exact merge CI, dispatch and delivery approval, architecture promotion]
    Gates --> Postcheck[Independent closeout replay]
    Postcheck --> Retire[Prove actual safe retirement]
    Fence -->|changed or unknown| Refuse[Typed prerequisite, preserve evidence]
    Absent -->|authority present or unknown| Refuse
    Gates -->|missing or failed| Refuse
```

## Risks & upward questions

Exact-merge Recovery runs and original dispatch-approval anchors are reported for all three original reviews. PR #298 is a pending draft for the distinct operator approval of each exact delivered revision. Fresh normalized CI and forge review/feedback policy checks, exact dispatch and delivery approval bindings, a current corrective Feature approval receipt and accepted architecture tuples remain operational gates; none has been persisted as accepted delivery by this planning edit. Task 001's merge adds internal observation and disposition functions, but the existing review-health producer does not yet pass external-source evidence and the disposition adapter is not registered as a planning/lifecycle tool. Task 002 must connect or explicitly fence these supported ingress paths before operational reconciliation. Feature 1's approved architecture tuple remains unaccepted and unpromoted with a missing reconciliation receipt; the absent Feature 1/2 checkouts and registrations require owner and transcript readback, not another retirement action. Unsupported runtime capability requires an authorized owner handoff, not a direct ledger edit. Package success remains unverified in #293.

## Decision log

Scope revision is recorded by the owning Epic through record_decision with the four human comment references above.

- `dec_001` · 2026-11-29 · Feature Architect · **Architecture review and Task acceptance**
  Chose Publish planning-only no_diagram_change for Feature plan revision 8b79c562b711f440c92f5243bc27d252f3c3d940; make backlog Task acceptance explicit in canonical revisions caa5c48c8ec30b1979d5521002d4d5490b6c3867, ac3476ea112154267983bdc171a5c22305d5df4e and 9481f37924ce51eaa1c7cabada2ab4266605d7b4. Task 001 remains active under its existing contract..
  Rationale: Reviewed the branch diff against root DESIGN.md, cascade/DESIGN.md and cascade/{feature,epic,watchdog,boss,workspace}/DESIGN.md and the model/views/source contract. Only Feature and Task planning Markdown changed; no implemented actor, runtime, persistent store, component relationship or source symbol changed. The Feature plan and Task criteria assign future native Code and behavioral updates to implementation owners. C4 source validation passed with validate_c4_workspace on the current target architecture directory. Published operation architecture-publication-417d27ec2f259f8638862e0198061cbac91f419d03e0acaf9409a8264092ba53 as no_diagram_change. Task 001's template acceptance field remains TBD, but its detailed Implementation notes contain executable acceptance and design checks; the active Task cannot be revised through revise_task. Its execution owner should use those notes and normalize the field before Task sign-off. No implementation render/navigation or operational #289-#291 acceptance is claimed.
  Honors: REQ-FEATURE-REPAIR-002; REQ-WORKSPACE-RETIRE-001; DEC-FEATURE-REPAIR-001; DEC-WORKSPACE-OWNER-001.

- `dec_002` · 2026-11-29 · Feature Architect · **Evidence and sequencing**
  Chose Use the Epic's exact-merge Recovery run and approval anchors for planning; require fresh normalized exact-SHA CI/policy, exact approval bindings and accepted architecture evidence before operational acceptance. Keep Task 001 active and the four-Task dependency order..
  Rationale: The prior plan said all three merge SHAs lacked runs and described corrective approval as pending. Epic evidence f2c20efa/dec_016 reports matching-head successful runs 46319729031, 46319735282 and 46319740902 for the original merge commits, while the human thread reports approval anchors whose documents were observed but not fully bound. The approved corrective contract 5ddce85b has both role signatures and human approval at 2026-11-29T23:00:23.806045Z. This planning correction does not persist accepted review evidence, promote architecture, close the incident or retire a team. Only the Feature plan body changed; current DESIGN/model views remain accurate as a proposal and Task acceptance assigns affected native Code and behavior updates to implementation.
  Honors: REQ-FEATURE-REPAIR-002; REQ-FEATURE-APPROVAL-001; REQ-WATCHDOG-REPAIR-POSTCHECK-001; REQ-WORKSPACE-RETIRE-001.

- `dec_017` · 2026-11-29 · Feature Lead · **Approval and closeout**
  Chose Retain the recorded human corrective approval as historical provenance, but require the supported approval owner to issue a current exact-mode receipt for the final reviewed Feature document before any receipt-gated admission. Do not infer authority from approved_at..
  Rationale: The canonical approval reader returned stale for the current Feature document against receipt revision d9a48e5e. The receipt was already stale at Feature document revision d221bef0, before this planning evidence correction; exact mode hashes the full body. This is a current admission prerequisite, not a claim that the original human comment was absent or that execution, review acceptance, architecture promotion or retirement occurred.
  Honors: REQ-FEATURE-APPROVAL-001; REQ-FEATURE-REPAIR-002.

- `dec_018` · 2026-11-29 · Feature Lead · **Task 001 integration review**
  Chose Accept the merged Task 001 storage/API slice as implemented, keep operational acceptance pending, and require Task 002 to wire the external-source producer and authorized disposition ingress before Task 004 reconciliation..
  Rationale: Reviewed merge 14726a37 against the Feature contract and root, package, Feature and Epic DESIGN changes plus C4 model/views/source contract. The source preserves original review pins, appends a distinct external-source observation and stores superseded_unexecuted without acceptance; however review_health.py never supplies external_source and the parent adapter has no registered lifecycle tool/caller. Focused repair/review suites passed (49 tests); validate_c4_workspace passed for 25 views. Task 002 owns the affected acceptance/ingress wiring and design impact; Task 003 still owes local render, Context to Code navigation, Level up, deep link, pinned-source, and integrated refusal/restart verification. No original review reconciliation, architecture promotion, postcheck or retirement was performed.
  Honors: REQ-FEATURE-REPAIR-003; REQ-REVIEW-EXTERNAL-SOURCE-001; REQ-FEATURE-APPROVAL-001; REQ-WORKSPACE-RETIRE-001.

- `dec_019` · 2026-11-29 · Feature Architect · **Task 001 architecture ownership**
  Chose Assign the changed C4 source closure to the current Feature owner in the source contract, validate it, and publish the exact committed diagram-change tuple before later implementation Tasks alter the model..
  Rationale: The merged Task 001 model and views add real Feature/Epic Code nodes and a changed review-writer description. The source contract still declares feat_055_002 as owner for workspace.dsl, model.dsl and views.dsl. That Feature has a separate registered checkout which does not contain these bytes, so revision-pinned publication would fail freshness checks. The owner correction preserves the model's semantic IDs and source links, and does not certify accepted delivery, runtime ingress, postcheck or retirement. Reviewed DESIGN.md, cascade/DESIGN.md, cascade/feature/DESIGN.md, cascade/epic/DESIGN.md, and affected Watchdog/Boss/Workspace interfaces; C4 source validation passed for 25 views and new source symbols resolve. Task 002 remains responsible for the live evidence producer and registered disposition ingress; Task 003 retains integrated navigation/render and refusal/restart verification.
  Honors: REQ-WORKSPACE-C4-001; REQ-FEATURE-REPAIR-003; REQ-REVIEW-EXTERNAL-SOURCE-001; DEC-WORKSPACE-C4-001.

- `dec_020` · 2026-11-29 · Feature Lead · **Operational reconciliation**
  Chose In reply to: cmt_002. Keep PR #298 as the independent owner of dispatch-receipt preservation and exact delivered-revision operator approval. Task 002 consumes that guarded result without duplicate implementation; Task 004 obtains the operator decision for each original merge and honors any required forge review or outstanding changes request before acceptance..
  Rationale: The human comment names a separate explicit delivery decision alongside each original dispatch receipt and says the original PRs have no forge review or required review policy. Public PR #298 is still draft, so its code and any operator decision remain pending evidence. Updated the Feature plan and backlog Task 004 through supported tools, and messaged active Task 002. Reviewed root and package design boundaries plus Feature, Watchdog, Boss and Workspace designs against the planning-only diff. Context (cascade-landscape/context), containers (cascade-containers), components (cascade-supervisor/team-components), and Code views (feature, epic, watchdog, boss, workspace) retain their current implementation relationships; no source symbol, runtime boundary, persistent store or model relationship changed in this turn. The existing Task criteria assign final implemented Code/behavior reconciliation. C4 source validation passed for 25 views. No architecture promotion, original-review acceptance, postcheck or retirement is claimed.
  Honors: REQ-FEATURE-APPROVAL-001; REQ-BOSS-CLOSEOUT-001; REQ-WORKSPACE-RETIRE-001; REQ-WORKSPACE-C4-001.

- `dec_021` · 2026-11-30 · Feature Lead · **Evidence and sequencing**
  Chose Treat absent Feature 1/2 checkouts and registrations as observed retirement evidence requiring readback, not a request to repeat retirement; keep Feature 1 architecture acceptance/promotion and reconciliation receipt as separate pending gates..
  Rationale: Epic handoff 89fbe447 reports read-only Git/filesystem/registry checks: Feature 1 and 2 branches are retained, worktrees and registrations are absent, and completed documents project from surviving Feature 3. Feature 1's operator-approved architecture tuple c1d935ee pins plan/design to 827f4b32 but has null acceptance/promotion and reconciliation_receipt_missing. Updated the Feature plan through write_doc at 41ccaf97. The existing Task 004 operation must recheck canonical owner, descendant and transcript routing before claiming prior retirement; no checkout recreation, retirement replay, review acceptance or architecture promotion occurred in this planning turn. Reviewed the planning-only diff against root, package, Feature, Epic, Watchdog, Boss and Workspace design boundaries; no actor, runtime, store, source symbol or C4 relationship changed.
  Honors: REQ-WORKSPACE-RETIRE-001; REQ-FEATURE-REPAIR-003; REQ-WORKSPACE-C4-001; REQ-FEATURE-APPROVAL-001..

- `dec_022` · 2026-11-30 · Feature Architect · **Architecture review**
  Chose Publish a no_diagram_change review for the current evidence-only Feature plan and Task 004 criteria; retain Task 002 ingress and acceptance wiring and Task 003 integrated architecture verification as explicit delivery obligations..
  Rationale: Reviewed committed diff from 7c27184b through 7c875fc8 and root DESIGN.md, cascade/DESIGN.md, cascade/feature/DESIGN.md, cascade/epic/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md and cascade/workspace/DESIGN.md against model.dsl, views.dsl and workspace.contract.json. The diff only adds Epic observations that Features 1/2 checkouts and registrations are already absent and Feature 1 architecture acceptance, promotion and reconciliation receipt remain pending; it changes no actor, runtime/data boundary, persistent store, component relationship, source symbol, design or C4 file. Landscape/context, containers, supervisor/team components and feature/epic/watchdog/boss/workspace Code views remain accurate for current implementation. Task 004 now requires owner, descendant and transcript readback rather than repeating retirement; Task 002 still must connect external-source evidence and authorized disposition ingress, and Task 003 must verify implemented Code links, normal/refusal/restart behavior, local render, navigation, Level up and pinned source. C4 source contract validation passed for 25 views. This is planning review only; original review acceptance, architecture promotion, postcheck and retirement are not claimed.
  Honors: REQ-FEATURE-REPAIR-003; REQ-WORKSPACE-RETIRE-001; REQ-WORKSPACE-C4-001; REQ-FEATURE-APPROVAL-001.

- `dec_023` · 2026-11-30 · Feature Lead · **Historical architecture tuples and retirement readback**
  Chose Treat all three original operator-approved source-pinned architecture tuples as observed planning evidence with acceptance, promotion and reconciliation receipts still missing. Verify prior retirement for all three original Feature worktrees; do not recreate or retire them again merely to replay. Assign the two Workspace DESIGN prose corrections to backlog Task 003 and update Task 004 operational readback criteria..
  Rationale: Epic evidence ed32e16a and Architect dec_020 identify tuples c1d935ee, 6ec965f4 and 74b3d749, each with null accepted/promotion and reconciliation_receipt_missing; all three paths, Git registrations and worktrees.json rows are absent while branches remain. The Feature plan and Tasks 003/004 were revised through supported tools at 0383165a, 97cc5632 and 54498c4b. Reviewed cascade/workspace/DESIGN.md remote-trunk flow and worker-activation verification against tests/workspace/test_worker_activation.py: its package candidate copies source, writes placeholder wheel bytes and signs test authority, so the current prose overstates package demonstration. The unrelated transition-journal paragraph under remote-trunk synchronization is misplaced. Context and container boundaries, component collaborators and Code symbols did not change in this planning-only diff; Task 003 owns final source-linked Code/behavior review and these focused prose fixes. C4 source contract validation passed for 25 views. No original acceptance, architecture promotion, postcheck, retirement replay or package success is claimed.
  Honors: REQ-FEATURE-REPAIR-003; REQ-WORKSPACE-RETIRE-001; REQ-WORKSPACE-C4-001; REQ-FEATURE-APPROVAL-001..

- `dec_024` · 2026-11-30 · Feature Architect · **Architecture review of historical evidence and retirement criteria**
  Chose Publish no_diagram_change for the current planning-only revision; retain Task 003 design and integrated Code-view verification and require independent readback of Task 004 operator evidence..
  Rationale: Reviewed committed diff 2582a662..9a6ac8e9: it changes only the Feature plan and Tasks 003/004. The plan adds source-pinned historical architecture tuples and all-three prior-retirement readback; Task 003 assigns two focused Workspace DESIGN prose corrections; Task 004 records operator execution but explicitly requires team verification of receipts and surviving transcripts. Root DESIGN.md, cascade/DESIGN.md, cascade/feature/DESIGN.md, cascade/epic/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md and cascade/workspace/DESIGN.md, plus model.dsl, views.dsl and workspace.contract.json, remain unchanged in this diff. Landscape/context actors, container runtime/persistence, supervisor/team component relationships and Feature/Epic/Watchdog/Boss/Workspace integrated Code nodes have no changed source symbols or boundaries. Existing behavior diagrams remain current for implemented code; Task 003 must reconcile later implementation and normal/refusal/restart behavior, verify local render, context-to-Code navigation, Level up, deep links and pinned source. validate_c4_workspace found 378 elements, 485 relationships and 25 views; git diff --check passed. This review does not independently accept the original reviews, promote their architecture or prove postcheck or retirement.
  Honors: REQ-FEATURE-REPAIR-002, REQ-FEATURE-APPROVAL-001, REQ-WORKSPACE-RETIRE-001; cascade-landscape, cascade-context, cascade-containers, cascade-supervisor-components, cascade-team-components, cascade-feature-code, cascade-epic-code, cascade-watchdog-code, cascade-boss-code, cascade-workspace-code.

## Closeout

All four tasks are complete. PR #298 delivered the shared repair logic. The corrective Feature verifies the three original merges, preserves their approvals and architecture evidence, and records separate retirement postchecks. The integration and historical retirement reports are in docs/task_artifacts.
