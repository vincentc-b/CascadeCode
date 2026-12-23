---
id: epic_067
title: Integrate Impeccable UI design skills into Cascade agent teams
tier: epic
status: completed
parent: null
children:
- feat_067_001
- feat_067_002
- feat_067_003
- feat_067_004
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2026-12-23'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.1-sol
  epic_architect: gpt-6.2-astra
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  epic_manager: high
  epic_architect: medium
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
flex_preference: true
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
plan_approved_at: '2026-12-21T22:23:36.834987+00:00'
---
# Integrate Impeccable UI design skills into Cascade agent teams

## Intent

Improve the quality and consistency of interfaces delivered by Cascade agent teams by integrating [Impeccable](https://github.com/pbakaus/impeccable) into the existing planning, implementation, review and closeout workflow. Use its Operate guidance for the War Room's operational tools, and choose the appropriate mode for other surfaces. Preserve Cascade's hierarchical architecture documentation, C4 requirements, ownership, revision-pinned review and delivery gates.

Establish a reusable, provider-neutral integration for UI work in projects managed by Cascade, and prove it on CascadeCode itself. After the core integration has been implemented and validated, deliver a dedicated Feature to apply Impeccable's skills systematically to the existing CascadeCode UI components, implement improvements, and verify the resulting experience.

### Success criteria

1. **Pilot and establish a compatible documentation contract.** Pin and evaluate an upstream Impeccable version against a representative rendered War Room component. Record an initial critique, technical audit, detector findings and the value and limitations of the approach. Preserve Cascade's root and hierarchical `DESIGN.md` format, ownership mappings, C4 model and revision-pinned review. Establish concise product context and an explicitly resolved visual-system document, provisionally `PRODUCT.md` and `cascade/war_room/UI-DESIGN.md`. Link durable visual constraints to the owning architecture design and avoid duplicating requirements. Prove with real repository context that Impeccable resolves the intended visual specification for relevant surfaces and that setup, documentation generation and refinement cannot overwrite or misinterpret architecture designs. Assess the upstream context resolver and prefer a small maintainable compatibility integration; evaluate an upstream context-path improvement if warranted. Cover repositories with colocated or separately tracked architecture documentation.
2. **Make Impeccable available to the existing teams.** Provide a versioned repository skill integration (provisionally `skills/ui-design/SKILL.md`) using Cascade's existing role playbooks and Task-specific skill assignment. Give Epic Managers and Architects clear guidance for UI scope, experience requirements and cross-feature conventions; Feature Leads and Architects use appropriate shape and review guidance to produce actionable workflows, component decisions and acceptance criteria; SWEs apply scoped refinement, hardening and technical audits; SWE self-review and Boss closeout assess the delivered interface and material findings. Persist decisions and evidence through normal work records and use the existing planning approval and amendment flows for choices needing confirmation. Enable applicable skills on UI work, including Task minting, independent verification Tasks and supported provider execution paths, with meaningful fallback when a provider lacks a native Impeccable command, browser capability or optional tooling. Demonstrate real planning-to-delivery skill use, including the project's configured providers, with the same path and authority boundaries as other Cascade skills.
3. **Integrate reproducible UI verification.** Make selected upstream commands and the deterministic detector available at a pinned version via the normal dependency/bootstrap contract. Test the actual HTML, CSS, JavaScript and server-rendered templates used by CascadeCode and rendered pages with representative data, states and viewports. Capture findings, affected components, severity, verification coverage and actual limitations in existing artifacts. Evaluate checks against the visual system, existing intentional conventions and baseline findings. Scope scans to owned UI sources, and exclude generated or third-party assets as appropriate. Start with advisory findings; require justified, scoped exceptions and use the established validation configuration for any checks promoted to delivery gates. Prove missing tools, unsupported inputs, failed scans and unavailable browser evidence are observable. Keep automated scanning economical and preserve existing tests and review gates.
4. **Dedicated late Feature — apply Impeccable across CascadeCode's existing UI components.** The Epic Team must mint a separate Feature with explicit dependencies on the core documentation, skill integration and usable verification Features. Schedule it once most implementation is complete, when the teams can use the delivered Impeccable integration rather than an ad hoc setup. Inventory the existing UI surfaces and shared components across the War Room, boards, agent chat, planning and comparison views, architecture/C4 navigation, review and recovery panels, dialogs, forms, notifications and relevant settings. Establish a coverage matrix and baseline rendered evidence. Distribute bounded component groups to Tasks with clear ownership and coordinate shared styles to avoid churn. Run `critique` and `audit` on the actual UI, use targeted skills such as `polish`, `layout`, `typeset`, `clarify`, `adapt`, `distill` and `harden` where justified by findings, and implement substantive improvements. Prioritize accessibility, hierarchy, readability, consistency, keyboard/focus behaviour, screen-size adaptation and loading, empty, error and recovery states. Preserve established product functionality, operator control and visual identity unless an approved design decision changes it. Resolve material findings within scope and record justified dispositions for remaining findings. Verify the integrated result in a real browser with before/after evidence, rerun relevant audits and existing functional tests, and reconcile the visual system documentation and affected owning architecture designs. A report alone is insufficient: this Feature must deliver verified UI improvements across the component inventory.
5. **Prove the end-to-end workflow and close out.** Exercise a representative UI Feature through planning, Task assignment, implementation, independent review, integration and closeout with the actual skill guidance and tools. Demonstrate that the late UI Feature consumes the integrated skill, leaves durable evidence, and produces an improved coherent interface. Confirm architecture documents, source contracts, C4 views, existing approval authority and non-UI workflows remain correct. Update affected owning designs, verify affected C4 views and record concrete no-change rationales where appropriate. Document supported setup, usage, maintenance and known limitations so future teams can repeat the process.

## Macro-architecture

Proposed scope: reuse existing repository skill loading and provider-neutral execution. A UI adapter selects explicit product and visual context while keeping architecture ownership and destinations separate. Impeccable supplies guidance and advisory analysis; existing validation, review, merge and approval mechanisms retain authority.

The normal flow is: plan UI experience and mode -> assign repository skill to owned Tasks -> resolve visual context -> execute pinned guidance/detector and rendered checks -> record findings and scoped changes -> independent verification -> normal review/integration -> Boss closeout. Skill paths persist in Task metadata and loaded playbooks in graph state. Findings and command/browser evidence belong in existing work artifacts tied to source revisions. No new state store or agent role is planned.

On restart, reload the effective scoped skill/context and rerun checks for the current source revision; retain earlier artifacts as earlier evidence. Missing paths, ambiguous context, unavailable tools/browser, unsupported inputs and interrupted scans must be visible limitations or failures, never success. The compatibility pilot must establish the actual resolver behavior before the adapter is accepted. Architecture preservation is a coordination and integration contract; prompts and MCP guards do not establish OS isolation against unrestricted provider shell access.

Architecture proposal publication is owned by the Epic Architect. The [planning impact inventory](../../epic_artifacts/epic_067_planning_inventory.md) names levels, views, source anchors, implementation owners and required checks. The Architect must commit and publish reviewable owning DESIGN.md/model/source-contract changes against this exact plan before either role recommends approval. This macro-architecture is a proposal, not a claim of implemented compatibility.

## Cross-module constraints

Reuse Cascade's role skill resolution, Task skill frontmatter, provider-neutral execution, dependency admission, review and reconciliation paths. Keep Impeccable's visual context and Cascade's architecture requirements complementary, with explicit ownership and context resolution. Keep core integration provider-neutral and applicable only to relevant UI tasks; avoid global installations, mandatory account subscriptions, unpinned downloads per Task, and unnecessary new agent roles or dispatch mechanisms. Use existing scoped approvals for durable design changes. Treat interactive discovery, browser previews and optional native hooks according to the actual supported execution environment; they must not bypass ownership or lifecycle gates. Use representative local browser/test fixtures for UI analysis. Favor the established Operate design mode, shared design patterns and a coherent operational experience; broad visual redesigns need an explicit plan decision. Preserve existing functional and accessibility requirements, API/action semantics, and review flows. Keep the late UI improvement Feature explicitly sequenced after the core integration and before Epic closeout. Use the smallest practical integration, with focused and reproducible evidence. This brief authorizes planning review.

## Core dependencies

Canonical dependency manifest revision **1** remains unchanged (`none_required=false`). Current authoritative dependency status is **satisfied**, fingerprint `sha256:2ccfe238faa1ec6011f8e79a51a2996736c557563efb9c377583cecc1db691a0`, refreshed during this planning turn. Bootstrap revision 6 is ready with no dependency blockers. The human supplied current revalidation and directed planning to resume.

| Prerequisite | Exact pin | Canonical result |
|---|---|---|
| Impeccable skill/source | 4.13.16, upstream commit `cd6468b3fa292d0c1625ebf275e0221d14858b77` | Approved exact epic-local binding; archive digest/metadata check succeeded |
| Impeccable native engine | 0.1.51, Linux x86_64 | Approved exact epic-local binding; digest/version check succeeded |
| pytest | 9.0.3 | Passed |
| Playwright Python | 1.64.0 | Passed |
| Chromium | 156.0.8078.4, revision 1248 | Binary digest and headless launch passed |
| Node | 20.20.2 | Executable digest and version passed |

The selected pilot target remains this Epic integration checkout on Linux x86_64 host `ip-172-31-37-14`, runtime `/opt/conda/bin/python3.12`. Exact source, integrity, destination, operation and cleanup authority remain in the canonical manifest and approvals. No additional installation or upgrade is authorized or performed by this planning turn. Support for other targets must be established separately.

The informational package-review projection still reports `acquisition_incomplete` / unsupported prerequisite source. Retain that limitation; do not claim complete package closure, legal/security clearance or repaired acquisition support. It is not a current dependency blocker: the authoritative lifecycle projection reports all declared dependencies complete, and every Feature mint rechecked admission successfully. The earlier [dependency assessment](../../epic_artifacts/epic_067_dependency_assessment.md) records the historical blocker; its current-state addendum records revalidation. Resolver compatibility, rendered pilot and release evidence remain Feature acceptance work.

## Feature breakdown

| Feature | Scope and success criteria | Depends on |
|---|---|---|
| `feat_067_001` — Prove Impeccable visual context and architecture compatibility | Rendered pilot, critique/audit/detector baseline; colocated and separate tracking proofs; product/visual documentation contract. Criterion 1. | None |
| `feat_067_002` — Integrate scoped UI design skills into existing agent teams | Role guidance, UI Task assignment, configured provider execution/fallback and restart proof. Criteria 2 and 5. | `feat_067_001` |
| `feat_067_003` — Deliver reproducible advisory UI audits and browser evidence | Pinned bounded checks, real source/rendered evidence, findings/dispositions and observable failures. Criterion 3. | `feat_067_001`, `feat_067_002` |
| `feat_067_004` — Apply integrated Impeccable workflow across CascadeCode UI | Dedicated late implementation Feature: complete component coverage matrix, substantive UI improvements, before/after browser and functional verification, end-to-end closeout. Criteria 4 and 5. | All three core Features |

These are backlog plans awaiting normal approval. Implementation is delegated to their Feature/Task teams. The integration checkout does not implement their scope. Each Feature includes named Task responsibilities for independent verification and architecture reconciliation; Feature planners must turn them into bounded Tasks with exact new source symbols/native Code acceptance before signing off.

The late Feature allocates shared styles to one Task owner and divides work navigation, operator panels and architecture UI into bounded groups with independent integrated verification. It must consume verified core delivery, preserve operational behavior/identity and dispose of material findings; a report alone is insufficient. New mandatory scan gates, global provider installations, new roles and broad redesign are outside this plan unless approved through existing decision/amendment flows.

Epic closeout requires all five success criteria, actual configured-provider evidence, both documentation layouts, observable unsupported capability paths, preserved architecture and non-UI behavior, repeatable setup/use/maintenance guidance, and completed design/model/source-contract reconciliation. Unexecuted checks and material gaps remain explicit and block claims of completion.

## Open questions

- **Compatibility selection:** `feat_067_001` must prove which explicit visual-context route the pinned resolver actually consumes and protect architecture documents in both layouts. Default preference is a small adapter; no fork or resolver behavior is presumed.
- **Architecture publication:** Epic Architect must reconcile and commit proposed owning designs and the full C4 stack, validate source contracts/rendering/navigation, then publish against the final plan revision. The inventory records current gaps; no architecture sign-off or publication is claimed.
- **Final plan review:** after architecture evidence and open questions are addressed, both roles must reread this exact current revision and sign off independently. Human plan approval remains separate.
- **Evidence limitation:** unsupported native/source package-review acquisition remains visible informational evidence; route acquisition repair to its owning subsystem if requested. It is not a dependency admission blocker in the current canonical projection.

## Decision log

- 2026-12-21 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-21 · Epic Manager · **Core dependencies**
  Chose Declare Impeccable skill 4.13.16 from upstream commit cd6468b3fa292d0c1625ebf275e0221d14858b77 and its matching Linux x86_64 engine 0.1.51 for the local CascadeCode pilot. Retain existing pytest 9.0.3, Playwright 1.64.0, Chromium 156.0.8078.4 (revision 1248), and Node 20.20.2 as verification prerequisites..
  Rationale: The pinned upstream ENGINE_VERSION and engine-checksums.txt agree on 0.1.51. The latest engine release is independently versioned and was not substituted. Manifest revision 1 specifies exact sources, digests, environment, setup/check operations and cleanup. Automatic existing-installation checks passed for all four local verification tools; the upstream source archive and engine are absent and their setup requires current human authority. Package-review acquisition reports acquisition_incomplete / unsupported prerequisite source because its acquisition implementation only accepts PyPI prerequisites. Preserve that gap and request supported native/source review rather than omit real prerequisites or assert none_required. No installation has been performed. The local host is selected for this repository pilot only, without claiming downstream platform support.
  Honors: Success criteria 1–3 and 5; provider-neutral scope, dependency/bootstrap authority and reproducible verification..

- `dec_002` · 2026-12-21 · Epic Manager · **Core dependencies**
  Chose Resume planning against current authoritative satisfied dependency status and retain the package-review acquisition limitation as informational evidence..
  Rationale: Human revalidation reports bootstrap revision 6 ready and all six prerequisites current. refresh_dependency_status returned satisfied with fingerprint sha256:2ccfe238faa1ec6011f8e79a51a2996736c557563efb9c377583cecc1db691a0; all four mint_feature calls passed canonical admission. Do not perpetuate the earlier awaiting_human_gate blocker or claim acquisition_incomplete was repaired. No dependency setup was performed in this turn.
  Honors: Human instruction to resume planning; canonical dependency lifecycle authority; exact installation approvals and truthful evidence limits..

- `dec_003` · 2026-12-21 · Epic Manager · **Feature breakdown**
  Chose Sequence four Features: compatibility pilot, existing-team skill integration, advisory verification, then a dedicated UI improvement Feature dependent on all three core Features..
  Rationale: feat_067_001 through feat_067_004 cover all five success criteria. Pilot evidence chooses the context adapter before integration; verification consumes the delivered skill; late UI work consumes verified core delivery. Named independent proof responsibilities and shared-style ownership constrain scope and avoid competing writers. Runtime changes are limited to demonstrated gaps in current paths. Full committed DESIGN/C4 proposal publication and final revision review remain necessary before sign-off.
  Honors: Success criteria 1–5; dedicated late Feature dependency; frugal scope, architecture depth and delegated implementation ownership..

- `dec_004` · 2026-12-21 · Epic Manager · **Macro-architecture**
  Chose Require the full committed DESIGN/C4 proposal from Epic Architect before final plan sign-off; use docs/epic_artifacts/epic_067_planning_inventory.md as the impact and implementation-ownership handoff..
  Rationale: Inventory commit efec387c identifies landscape/context, container, component, native Code and behavioral impacts, existing source anchors and named Feature proof Tasks. No blanket no-impact or DESIGN no-change conclusion is justified: adapter selection still needs pilot evidence, and affected owning designs/model must be reconciled and published by the Architect. Static higher-level boundaries may stay unchanged because no role, service, state store or approval authority is added, but actual model inspection is required. No source-contract/render/navigation evidence or architecture publication is claimed in this turn.
  Honors: Design skill implementation depth, one-owner documentation, revision-pinned publication and truthful completion evidence..

- `dec_005` · 2026-12-22 · Epic Architect · **Feature breakdown**
  Chose Take internal ownership of issues #360, #361 and #362 as bounded acceptance repairs under active feat_067_004, using new scoped implementation Tasks and separate independent verification after integration; no new Feature or dependency on Feature 004 completion..
  Rationale: The human operator explicitly authorizes Epic/Feature planning and implementation. These are existing Feature acceptance gaps under preserved functionality, non-UI behavior and accountable evidence; fixture/provenance repair adds no product/UI scope. Feature Lead must revise the canonical plan, mint complete bounded Tasks, obtain both role sign-offs and refreshed exact-plan architecture publication before ordinary Supervisor dispatch. Preserve Tasks 001–007, dec_009/dec_010 and PR359 evidence. Escalate any demonstrated production/admission or historical-evidence change beyond this boundary before implementation; do not install providers or weaken gates. Independent verifier reruns all 11 priority cases, four named lifecycle cases and seven reconstruction checks plus the owner assertion on exact integrated revision, retaining refusal/provenance and negative-check evidence.
  Honors: Explicit human operator ownership instruction; existing Feature acceptance criteria 4, 5, 8 and 9; delegated implementation ownership, independent verification and immutable historical evidence..

- `dec_011` · 2026-12-22 · Epic Manager · **Feature breakdown**
  Chose Extend the existing internal acceptance-repair workflow under active feat_067_004 to one bounded lifecycle/forge fixture repair for tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario, followed by separate independent verification. Let original Task 010 deliver and integrate its independent findings before the new repair; no new Feature or dependency on Feature completion..
  Rationale: Task 010 independently reproduced the shared-consumer failure at candidate 63e957e092938e0b4c390309324ab58de55bf78c (1 failed, 17.18s). Source review confirms _close_feature_review_and_rollup writes only closed=True before reconciliation. Recorded diagnostics are merge_verification_pending / accepted_current_generation_missing / legacy_unverified / restore_review_evidence_or_record_terminal_disposition. The human-authorized issue360/362 fixture repair requires shared-consumer validation; this test-only follow-up remains within dec_005 and preserved-behavior acceptance. Feature Lead must revise the canonical plan and mint a scoped repair Task dependent on completed 010, then a separate independent verifier dependent on its integration. Both planning roles must review full architecture impact and exact-plan publication before dispatch. Establish real current-generation acceptance and intended-target Git ancestry with deterministic isolated fixture evidence through supported test/observation boundaries; retain every original positive rollup, dependency release, completion-count and restart assertion plus meaningful missing/stale/mismatched acceptance rejection. Do not substitute terminal closure for verified merge integration, monkeypatch production gate outcomes, weaken checks, modify product/UI, install providers or rewrite historical evidence. Task010 keeps its existing 27-case matrix and independent assessment of the separate desktop-context finding. Any material production or UI repair requires separately scoped review before implementation. Issue closure and Feature acceptance remain pending verified delivery.
  Honors: Human operator's internal repair authorization; dec_005 and Feature dec_011; shared-consumer verification and preserved operational/non-UI behavior; independent ownership, immutable historical evidence, normal architecture publication and supervised delivery..

- `dec_012` · 2026-12-22 · Epic Manager · **Feature 4 final acceptance findings**
  Chose Retain accountable ownership in active feat_067_004: after normal Task010 delivery, repair the two evidenced legacy authority-fixture gaps and the independently demonstrated P2 Context readability defect through bounded new Tasks and separate focused independent verification; then complete final acceptance and publish the managed Feature review..
  Rationale: Human explicitly requests completion through the existing authorized workflow. Task010 reports all 27 original issue cases green on 63e957e09; preserve those results and prior 001–009/K1/responsive/native evidence. Exact source comparison of 99fb7d8c and af2450d7d shows the two failing test modules, approval and dispatch implementation unchanged. The full-rollup scenario is an affected direct caller of repaired lifecycle setup and cannot prove downstream release/restart with closed=true alone. Preserve actual current-generation acceptance and intended-target ancestry, plus closure-only refusal. The dispatch test edits Feature models after approval: approval_evidence becomes stale and readiness refuses not_approved before provider preflight. Independently exercise that correct fence and actual provider-preflight refusal with current approval and changed inventory/capability evidence, preserving Task refusal and no-effect assertions. Task010 follow-up a16baf8e6 upgrades desktop overflow to P2 with measured 35.22px collision into accountability text; screenshot reviewed. This violates UI-DESIGN wrapping/readability and existing Feature usability criteria despite baseline ancestry. Authorize only scoped Context evidence/path wrapping under original shared visual ownership, with full identifiers and actions preserved. No unrelated UI, provider install, gate change or immutable evidence rewrite; do not defer material red checks to outside owners.
  Honors: Human finish-existing-work instruction; Epic dec_005/dec_011; Feature acceptance and independent ownership; real approval/merge authority, architecture review/publication and normal supervised delivery..

- `dec_013` · 2026-12-23 · Epic Manager · **Feature breakdown**
  Chose Retain the newly exposed no-forge automated Epic promotion ordering defect as an accountable pre-existing alternate-path finding owned by the Epic Manager, separate from Feature 004's configured-forge fixture/UI repair acceptance. Continue original Task 013 independent verification after supervised integration of Tasks 011/012; no extra production writer or outside-owner wait is authorized by this disposition..
  Rationale: In reply to Feature request feat067004-task012-integrated-offline-promotion-disposition. Git at qualified baseline 99fb7d8c and integrated Feature 268c944df has identical blobs for boss/epic_complete.py, boss/merge.py and workspace/branch_synchronization.py; review.py, integration_worktree.py and Watchdog config also have no diff. Source trace shows ensure_epic_review returning no review, automated_product_checkout true, completed move at epic_complete.py:419-420 before promote_epic_to_trunk and preflight_epic_trunk_promotion's active-status requirement. Task011 reported real not_active after Epic source completion with main unpromoted; this is a production defect, not success or a harmless refusal. The authorized fixture repair requires configured-forge current-generation acceptance and intended-target ancestry; its integrated report now records both original nodes passing and actual local Git remote/merge, verified closure and restart evidence. Baseline ancestry alone cannot waive an affected red check: Task013 must independently confirm the alternate-path classification/preconditions against pinned baseline/current source, preserve the original offline failure evidence and assess any shared-path regression, while fully executing repaired original nodes and all27 originals. A contrary finding or failure in required checks blocks acceptance and returns with the exact cause. Epic Manager retains the offline defect in the owned repair artifact with impact/recovery warning and follow-up production-plan requirements before any no-forge closeout claim; no claim of offline correctness or unguarded operational workaround is allowed. This disposition does not close #360-362 or grant Feature acceptance/MR approval.
  Honors: Human instruction to finish the existing authorized acceptance repairs with accountable baseline dispositions; dec_012 scope, real approval/merge/admission authority, immutable historical evidence, independent verification, final architecture review and ordinary managed MR publication..

- `dec_014` · 2026-12-23 · Epic Manager · **Feature breakdown**
  Chose Correct the file-level review.py statement in dec_013 while retaining its bounded baseline disposition and independent verification condition..
  Rationale: The exact Git comparison does show a review.py diff: an Iterable import and new epic_review_snapshots batch-read helper. It does not change ensure_epic_review, epic_review_forge or refresh_epic_review_snapshot. The three defect files, automated_product_checkout implementation and Watchdog config are unchanged. The added batch helper does not execute on the traced offline promotion path. Therefore dec_013's statement that review.py has no diff is superseded by this precise source result; baseline classification remains source-supported, and Task013 must independently verify preconditions/shared-path effects before final acceptance.
  Honors: Accurate pinned evidence, accountable scope disposition, preserved independent verification and no waiver of required red checks..

- `dec_015` · 2026-12-23 · Epic Architect · **Runtime publication classification recovery**
  Chose Retain Epic Manager accountability for the concrete ordinary-completion publication exception; request a narrowly scoped Boss/runtime-owner reviewed repair for mixed ancestor checkpoint history, preserving all Feature 004 receipts and accepted evidence. Further stale-parent-only recovery is not a remedy for this exception..
  Rationale: Human 01:32 UTC monitor establishes ordinary completion GitError at 68d985e79aa7. Read-only source in incumbent trunk and owned checkout confirms prepare_feature_publication re-raises invalid remote history whenever _range_task_trailers is nonempty, before ancestor/recovery checks. Commit 68d985e79aa7 changes only the Epic runtime recovery artifact; remote checkpoint 14318458212eb265f3a2997b27320a142115a2cc is an ancestor of signed 89533962c, registered base 8eadbeef38b260022a563020de995a6a879fc718, and ordinary Task002 commits b83cda90b/b50f4b0c5 repeat their Task trailer. Ancestry or repeated trailers alone cannot authorize rewriting previously published normalized history. Require positive ordinary-checkpoint provenance versus partial/review-generation evidence, exact task receipt/tree conservation, leased push and retry/divergence fail-closed regressions, independent review, owning DESIGN/native C4 reconciliation and supported exact-candidate deployment before ordinary completion retry. Boss request epic067-publication-mixed-checkpoint-runtime-owner-20261223 returned not found: boss; this is an undelivered route, not owner acceptance. Operator/Supervisor must bind the authorized runtime implementation/review and installation owner; no new Feature scope, approval, bypass, history rewrite or runtime activation is asserted. Details in docs/epic_artifacts/epic_067_runtime_skill_recovery.md. Issues360–362 remain pending verified target delivery.
  Honors: Human runtime repair instruction; planning ownership boundaries; exact provenance, partial-publication fail-closed, lease and review/deployment authority; final Feature signoffs and immutable history..

- `dec_016` · 2026-12-23 · Epic Manager · **Feature breakdown**
  Chose For admitted PR366 repair generation 2 and reserved Task task_067_004_014, authorize exact full-retention conflict outcomes from pinned target afb244a19a4a019bcc6f3f353d58898571ba2a1c for docs/epic_artifacts/epic_067_planning_inventory.md (Git blob 417401c35c3a0e99849bb48928ceb20ef385d2ad) and docs/epic_artifacts/epic_067_runtime_skill_recovery.md (Git blob 0ca2d236b5e4607f97efbb7daa2035e003e277fc). Feature owners may pass these exact artifact bytes to Task014 through its existing guarded repair scope; Epic retains semantic ownership. Independent verification remains required after delivered-candidate integration; no second child reservation or self-review substitution is authorized..
  Rationale: In reply to feat067004-pr366-generation2-reserved-014 and feat067004-pr366-g2-pinned-epic-artifact-disposition. Independent Git byte/line comparison of source7131f611403f8ef3b1e139aa18f82932308102dc and pinned target shows source inventory918 lines retained exactly followed by484 additions, and source recovery317 lines retained exactly with555 lines inserted after line1. No unique source facts are removed, so the two target blobs are the complete pinned outcomes. Correct reported inventory typo 417401c35c3a0e99849bb28928ceb20ef385d2ad to actual Git identity 417401c35c3a0e99849bb48928ceb20ef385d2ad. cascade/task/guard.py permits ordinary docs/epic_artifacts paths while continuing to deny docs/epics, docs/features and docs/tasks writes; actual Task-local guards and scoped publication must still succeed. This is bounded owner permission for the two artifact outcomes, not a sandbox exception or authority for planning/lifecycle/ref edits. Newer Epic records remain owned and retained during ordinary integration; the pinned resolution must not replace current Epic checkout records. Source inspection confirms feature/mint.py requires repair_request_id while the marker exists and feature/repair.py::reserve_repair_child rejects a changed second reservation. Feature Lead must retain that exact blocker, seek a supported independent verifier Task/assignment via Supervisor, and report actual admission. Ordinary independent review can provide additional evidence but does not fulfill the required separate UI-verification Task. Preserve original PR366, both accepted source/target identities, all13 receipts/57 evidence hashes, existing signoffs and human review gate; no acceptance or publication waiver.
  Honors: Epic artifact ownership, generation2 immutable repair reservation, scoped UI implementation and independent verification, full historical retention, original managed PR and exact target, publication safeguards and human review authority..
## Amendment log

_(none)_
