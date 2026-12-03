---
id: epic_059
title: Simplify epic dependencies view
tier: epic
status: completed
parent: null
children:
- feat_059_001
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-11-27'
updated: '2026-12-03'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-sol
  epic_architect: gpt-6.2-sol
  feature_lead: gpt-6.1-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  epic_manager: high
  epic_architect: high
  feature_lead: medium
  feature_architect: medium
  swe: low
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-sol
    epic_architect: gpt-6.2-sol
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: low
  flex_mode: false
  document_revision: e73bc04e38860a5ec888795e2f0e70b8f2906e55
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:910fecfb255a4719a9918f56d4d7e8ebfbc9edeff0b6a5afa70dd99c309cdd4d
  selection_fingerprint: sha256:a1220c23ad7cdb21572c0c6b3b4fde2249a5f55539d25c12629556caa81f5ac2
plan_approved_at: '2026-12-03T04:25:51.830931+00:00'
---
# Simplify epic dependencies view

## Intent

Currently, when an epic is planned it seems to show all dependencies and lots of details for each. I would like to re-work this and simplify such that only newly-required dependencies are displayed, the package licence(s), any associated datasets - basically a legal and security overview of that dependency.

### Success criteria

The proposed root [software dependency review and approval requirement](../../../DESIGN.md#software-dependency-review-and-approval) (`REQ-ROOT-DEPENDENCY-001`) owns the product-level contract for what the operator sees and what requires separate authorization. The existing Epic verification and War Room retry requirements retain their local authority and delivery contracts.

- An epic that needs no new dependencies doesn't display any dependency package list. An explicitly no-dependency epic or a verified empty delta with no outstanding action has no dependency panel on the epic card/overview.
- Only newly required packages and their newly required transitive dependencies are shown (the delta of fully resolved requirements for Python). A changed selected version or distribution is a new review item; unchanged versions/artifacts of baseline packages are omitted. Deduplicate shared transitive packages per target.
- Each package shows its exact version and licence(s), plus associated datasets and their licences/provenance when known. Provide a compact source/integrity/security-provenance overview. Unknown or unassessed metadata is expressly labelled; absence of evidence is not evidence of absence or assurance of safety.
- Humans can still identify and resolve missing declarations, failed checks, stale approvals and installation approvals using concise, actionable status and on-demand exact binding details. Do not weaken the existing authority or readiness gates.

## Macro-architecture

Keep the existing Epic dependency manifest, bootstrap, installation approval and check evidence as the canonical lifecycle authority ([software verification contract](../../../cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap), REQ-EPIC-SOFTWARE-001). Add a read-only review model to the existing projection, not a replacement for canonical readiness.

1. **Acquire and persist evidence during planning, not during a dashboard read.** Compare the target product's resolved baseline at the epic's base revision against the proposed complete target-specific resolved requirement set, including separately declared prerequisites. Pin baseline and proposed artifacts/reports with target identity, input revision, content digest, and provenance, and associate the evidence with the epic's current manifest revision/entry bindings. Record the baseline before approved setup; a successful install, retry, reload, or changes to the War Room host must not move that baseline. On deliberate base or requirement changes, revalidate/recompute the corresponding evidence rather than silently using stale data. Reuse actual resolved locks/reports where available; where only direct ranges exist obtain resolved reports using the target's existing resolver/lock machinery (Python first). Resolution may use wheel metadata or an already produced report; do not install or execute reviewed packages to discover metadata. Make the acquisition/authoring path a normal part of Epic planning, not a fixture-only or operator-manual report requirement. A target for which report acquisition is unavailable remains visibly unassessed.
2. **Compute a deterministic review delta server-side.** Identity is normalized ecosystem/package name plus resolved version/artifact and target; compare like-for-like target and selected requirement context. Proposed minus baseline includes added direct and transitive packages and replacements (old version indicated when known), not removed or unchanged packages. Honour the resolver's markers, selected extras and constraints, show which declared requirement introduced a package, and deduplicate shared transitives. Existing packages selected by verification may still be new to the project, and an existing project requirement may still require a setup action; readiness is not the delta. Do not use the whole local server's installed environment as the target's resolved project requirements. Distinguish a complete empty delta from unresolved, stale, unsupported or malformed evidence; never silently treat missing metadata or missing manifest as an empty set.
3. **Enrich exact package releases.** Use attributable distribution metadata (e.g. licence expression(s), declared licence/classifiers or licence files) and sourced package-associated dataset declarations; include dataset name/reference and available licensing/source information. Record evidence provenance and explicit unknown/not assessed vs evidenced none. Expose source and available digest/integrity verification facts and supported security notes; no legal verdict, security guarantee or inferred vulnerability-free claim. If scope is unknown show a useful incomplete-review status. Do not download datasets or import/execute packages to inspect them.
4. **Render a compact legal/security overview** in the War Room dependency panel ([existing War Room retry contract, REQ-WARROOM-DEPENDENCY-001](../../../cascade/war_room/DESIGN.md#software-dependency-retry)). Extend `project_dependency_status` in `cascade/epic/dependency_status.py` with an additive package-review projection (review state, revision/target/evidence identity, deterministic package rows, attribution, metadata and completeness). Keep the existing canonical rows and planning readiness available to existing consumers and action responses. `cascade/war_room/serialize.py` and `cascade/war_room/dependency_routes.py` continue to project the same current state. `renderInto` / `appendPanel` in `cascade/war_room/static/dependency_review_ui.js` render the new package-only default view and collapse existing technical evidence behind contextual controls. The UI must remove/suppress an empty completed panel even after action-response rerender, while preserving a small diagnostic/action surface if canonical readiness is not satisfied. Non-Python support uses explicit evidence for the declared software and dependencies when available; mark unsupported resolution honestly.
5. **Retain action boundaries.** Informational transitive rows are not installation-approval bindings. Approval exposes the exact canonical binding (operation, destination, target, version, digest, cleanup) before human action and uses existing manifest-revision/binding validation. No approval derived from a review row, no implicit consent, no widening of already approved operation. Where a proposed closure cannot be established or proven against its source/lock, mark that review incomplete; preserve canonical action diagnostics rather than claiming a complete legal review. Existing retry identity, authorization, readiness checks and automatic recheck/continuation remain unchanged.

## Cross-module constraints

- Target and tracking repositories may be split. Use trusted registered target identity, pinned repository revisions, confined artifact paths, bounded parsing/input sizes and existing ownership/locking semantics. Treat package metadata as untrusted text, not markup, executable commands or arbitrary file paths. Do not call network or spawn resolvers from board GET or browser rendering; no unapproved mutation in evidence acquisition. Preserve read-only check/verification and separately authorized exact installation; no dependency installed by this plan.
- Use a backwards-compatible, revision-bound review evidence extension/companion to the manifest. The feature architect chooses the narrow representation and tooling, ensures both agent declaration and persistence/reload paths support it, and preserves legacy manifest parsing and action contract compatibility. Missing legacy review evidence has a clear incomplete state, never hides a pending action or invents a delta.
- Show only new package summary rows by default, even when a baseline prerequisite is blocked; show actionable verification/approval details separately when required. Preserve retry transport identity, raw canonical diagnostics behind disclosure, and all independent plan-readiness enforcement.
- Prefer a single thin end-to-end feature with focused regression tests over a generalized SBOM or resolver service. No new external package, new vulnerability-feed service, policy engine, dataset crawler/downloader, automated licence adjudication or broad dependency UI redesign. Existing approval semantics and package/lock tooling remain authoritative; report limitations explicitly.

### Diagram-impact inventory and design acceptance

The Epic Team owns the proposed root `DESIGN.md` requirement `REQ-ROOT-DEPENDENCY-001`; the Feature Team owns the following implementation design and architecture reconciliation. Planning review examined `DESIGN.md` §§2.1, 4.5, 5.1, 12.1–12.2; `cascade/epic/DESIGN.md` (software verification/bootstrap); `cascade/war_room/DESIGN.md` (software dependency retry); existing model, views and contract at `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`. The root design diff is a reviewable architecture proposal, not evidence of implementation or acceptance. The existing child designs describe current behavior; the Feature Team must reconcile them, link to the root requirement without duplicating ownership, and verify the root proposal against the delivered code. The current C4 structure does not change at the Epic planning level; affected implementation views remain assigned below.

| Level / view keys | Owning design and source seams | Expected update / concrete no-change reason |
|---|---|---|
| Landscape/context: `cascade-landscape`, `cascade-context` | Root DESIGN, existing human, Cascade, repository and provider | Root DESIGN now proposes REQ-ROOT-DEPENDENCY-001. No planned new system, actor or external service; package evidence acquired within the existing planning boundary. Confirm context/view consistency against actual diff. |
| Containers: `cascade-containers` | `cascade/DESIGN.md`, Epic repo-backed evidence + War Room service | No new independently deployed process or store; use existing Git-backed artifacts and service boundaries. Review parent descriptions/links for accuracy; update if persistence/interface boundary changes. |
| Components: `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | Epic team, agent tooling if authoring affected, dashboard and HTTP components | Review descriptions and relationships for acquisition → evidence → projection → display, retaining existing components; update any semantic relationships needed to explain review flow. No separate resolver container. |
| Code: `cascade-epic-code` | `cascade/epic/DESIGN.md`; `dependency_manifest_authoring.write_dependency_manifest`, `dependency_status.project_dependency_status`, actual new evidence/delta/acquisition entry points | Add/update focused real source-linked native code elements and relationships documenting artifact persistence, revision/target validation, delta and incomplete state; keep resume/runner/executor authority nodes intact. |
| Code: `cascade-dashboard-code` | `cascade/war_room/DESIGN.md`; `serialize.py`, `dependency_review_ui.js:renderInto/appendPanel` | Update actual symbols/descriptions/relationships for additive review projection, concise display, no-panel handling, on-demand details and action refresh. Retain retry identity. |
| Code: `cascade-war-room-http-code`, `cascade-agent-code` | War Room HTTP (`dependency_routes.handle_installation_approval/handle_ping_team`); agent (`mcp_wrappers.py`, `planning_turn.py`) | Existing HTTP control flow and agent authority remain; inspect changed entry points. If declaration schema/prompt/tool wiring or projection response changes materially, update owner design and relevant Code elements; otherwise document specific no-change reason. |
| Behaviour diagrams | Epic and War Room owning DESIGNs (and agent design if authoring responsibilities change) | Show baseline/proposed evidence capture, persistence and target/revision binding, normal delta/render, empty/no panel, missing/stale evidence, re-authoring, refresh/restart, and interaction with unchanged verification/installation gates. |

Feature planners include these updates and explicit verification of REQ-ROOT-DEPENDENCY-001 in Task acceptance criteria. The model's native custom Code elements use stable semantic IDs, real source paths/symbols, declaration kinds, and `cascade.parent` plus `cascade.codeComponent` ownership. Update `model.dsl`, `views.dsl`, `workspace.contract.json` together with the current owning DESIGNs, respecting revision-pinned architecture publication; do not rewrite accepted snapshots. Verify requirement/decision ownership once, parent/child links and source paths, source-contract validation, bounded local rendering if available, actual context → container → component → Code exploration, Level up, deep-link restore and pinned-source opens for representative changed symbols; check renamed/deleted symbols and component ownership, warm navigation reuse and unchanged render bounds. Trace normal and incomplete/stale/restart cases against implemented code. Record tests/results, measured rendering evidence or limitations, reviewed DESIGN paths, concrete no-change reasons, and unresolved gaps in feature/epic closeout, not in DESIGN. Durable changes describe current behavior without delivery history.

## Core dependencies

None beyond the established repository toolchain. Existing Python standard library (including metadata and JSON processing), the currently available resolver/lock/report evidence tooling and browser JavaScript/CSS suffice; existing pytest and Node harnesses support verification. No new software or installation request. Manifest revision 1 explicitly declares `none_required=true`, `dependencies=[]` in the observed local target/check executor; canonical status is ready. This declaration concerns the software needed to implement this epic, not the package evidence reviewed by the resulting product.

## Feature breakdown

- feat_059_001 — Show only newly required packages and their legal and security metadata. Single end-to-end slice, no predecessor. Feature team delivers REQ-ROOT-DEPENDENCY-001, owns evidence acquisition/persistence, delta/metadata projection, UI and authority-preservation tests, and the child-design and implementation-view updates described above. Reconcile the proposed root requirement against delivered behavior before closeout; the root requirement remains owned by the Epic root design.

### Acceptance verification at delivery

All acceptance evidence below traces to REQ-ROOT-DEPENDENCY-001, with REQ-EPIC-SOFTWARE-001 and REQ-WARROOM-DEPENDENCY-001 retained as local contracts. Demonstrate that neither seeing a review row, hiding an empty panel nor approving an Epic plan grants installation authority; exact canonical setup bindings remain inspectable before independently authorized mutation. Missing or unknown review metadata is not a new approval type or a substitute for canonical readiness.

- Full resolved baseline/proposed fixture: unchanged baseline direct + transitive omitted; newly required direct + shared transitive shown once; changed version included; removed package omitted; existing installed but newly required still shown; environment/marker/extra distinctions correct. Verify report acquisition in the actual authoring path and by restart/retry after installation. Exercise target/tracking split and stale revision or missing/invalid review evidence.
- Metadata cases: multiple licence declarations/expression vs unknown, known/no/unknown datasets and data licence/provenance; integrity shown only when evidenced; untrusted text safely displayed. Non-Python/legacy cases are honest and actionable.
- Browser coverage: no panel for explicit none or complete empty actionable-free delta, compact new rows with no unchanged packages, incomplete/declaration pending state, exact binding disclosure for approvals, correct refresh/empty rerender, existing blocked prerequisite actions, retry identity and stale approval. Extend existing `tests/war_room/dependency_review_ui_cases.mjs` and dependency HTTP action tests, not redundant UI snapshots.
- Run existing focused manifest authoring, dependency status, check/bootstrap, approval/retry, planning gate and relevant War Room tests, plus new integration cases using local fixtures (no external installs). Review architecture inventory and evidence as above.

## Open questions

No outstanding product choices block feature planning. Feature architect must settle the exact report/evidence representation and safe supported acquisition path (including targets without a resolved lock); escalate material inability to produce full Python closure through amendment, rather than ship direct-only filtering or report incomplete as empty. Dataset metadata may legitimately be unavailable; label that limitation and preserve provenance.

## Decision log

- 2026-11-27 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-02 · Epic Manager · **Core dependencies**
  Chose Use the existing repository toolchain; declare no new prerequisites..
  Rationale: Reviewed pyproject.toml, existing Epic manifest/check implementation and vanilla JS panel. Python 3.12.8, pip 25.3 and Node 20.20.2 are present; package metadata, resolved-report processing and the existing test harness need no added software. Manifest revision 1 is explicit none_required and canonical ready. No installation authority requested.
  Honors: Keep the dependency declaration separate from the dependency-review product feature..

- `dec_002` · 2026-12-02 · Epic Manager · **Macro-architecture**
  Chose Review a pinned, target-specific resolved project package delta, not all declared or installed dependencies..
  Rationale: Direct declarations and local installed state alone omit transitives or mix unrelated environments. Baseline/proposed resolution evidence, normalized identities and release-specific metadata enable exact package review across retry/reload; incomplete evidence must remain visible. Licence, dataset and security/provenance metadata do not imply compliance or security clearance.
  Honors: Human brief: display only new dependencies, their transitive dependencies and each package's licences, with datasets and legal/security overview..

- `dec_003` · 2026-12-02 · Epic Manager · **Cross-module constraints / Feature breakdown**
  Chose Deliver one end-to-end feature; additive read model with existing lifecycle and installation controls intact..
  Rationale: Separating presentation from authority prevents hidden baseline blockers and accidental approval widening. Keep exact binding and retry controls accessible; avoid a standalone resolver service, new dependency, broad SBOM or scanner. Planning review read root, Epic and War Room DESIGNs and existing model/views/contract; no current architecture changed by the planning-only diff. Baseline validate_c4_workspace succeeded (25 views); focused manifest-authoring, status and browser panel tests passed (14). Feature owns precise affected code-view and design updates, actual local render/navigation and recovery verification; no implementation, render or UI navigation result is claimed yet.
  Honors: Human's simplified overview, current REQ-EPIC-SOFTWARE-001 / REQ-WARROOM-DEPENDENCY-001 and design review contract..

- `dec_004` · 2026-12-02 · Epic Manager · **Diagram-impact inventory and design acceptance**
  Chose Track the operator-facing software dependency review and approval contract in the root design under REQ-ROOT-DEPENDENCY-001..
  Rationale: In reply to: cmt_001. The prior Epic plan specified the delta, metadata and approval boundaries but had no durable product-level requirement in the proposed root DESIGN. The committed root proposal (4324b1e0) states what is shown, when the package panel is absent, how incomplete evidence and outstanding actions are shown, and what requires exact independent installation authorization rather than plan approval. Reviewed root DESIGN and the Epic and War Room child contracts plus dependency_status.project_dependency_status, dependency_review_ui.js, existing C4 views and source contract. Root owns the shared operator requirement; child requirements retain local verification and retry ownership. No planned system/context or container change, and the existing component boundaries remain suitable; Feature feat_059_001 owns the affected implementation and native Code view updates, links, behavior diagrams, actual navigation/source inspection and verification. C4 source-contract validation passed against the existing architecture directory; git diff --check passed. The proposed root requirement is not a claim that the current code yet complies. No live UI, render, or new behavior verification was run at this planning-only revision; those checks remain explicit delivery gates.
  Honors: Human comment cmt_001; root design contract and existing REQ-EPIC-SOFTWARE-001 and REQ-WARROOM-DEPENDENCY-001. In reply to: cmt_001..

- `dec_005` · 2026-12-03 · Epic Architect · **Acceptance verification at delivery**
  Chose Withhold Epic acceptance despite integration of PR #316; preserve the approved requirement and route remaining evidence through a legal recovery or corrective-work path..
  Rationale: Feature Lead reported product gaps after Task 5 and Feature Architect reported incomplete live architecture verification. Epic integration is now at 61dc3eb1 (merge PR #316; source 33f1b515), while list_children and supervise_child still report feat_059_001 active. A merge is not product acceptance or verified delivery. Reviewed the integrated diff, root DESIGN requirement and linked Epic/War Room review descriptions, acquisition source and architecture diff: root ownership remains intact; acquisition normalization still labels datasets unknown and security not_assessed, and the reported ordinary non-Python/attributable metadata ingestion, real resolver markers/extras/constraints, canonical setup/retry/restart and specific Code exploration/pinned-source/warm reuse tests remain unproved. Feature reports 12 focused passes and validation of 418 elements, 529 relationships, 25 views; prior broad browser run did not prove navigation. Epic git diff --check passed. Do not treat this evidence as release acceptance. Prior repair generation 1 was refused stale_source_head; do not silently dispose it as a means to approve or reopen a merged review. Feature owner must reconcile the current reported merge and registered repair state using the canonical lifecycle, preserving local commits and prior observations, then identify a legally admitted recovery or separately reviewed corrective-work path. No change to approved scope, dependency declarations, or installation authority.
  Honors: REQ-ROOT-DEPENDENCY-001; REQ-EPIC-SOFTWARE-001; REQ-WARROOM-DEPENDENCY-001; existing exact-generation review/repair and architecture acceptance gates..

- `dec_006` · 2026-12-03 · Epic Architect · **Acceptance verification at delivery / lifecycle reconciliation**
  Chose Retain the obsolete never-authorized open-review repair as superseded_unexecuted; preserve both the original review lineage and the acceptance hold..
  Rationale: Feature handoff feat059001-review-binding-recovery-observation-9ad12011 reports clean owner HEAD 9ad1201127193c996602cb83338820f3700751b1 and backlog document while parent list_children still reports active. Read-only action and review observations confirmed generation 1 waiting stale_source_head; original generation 0 PR #316 closed/merged source 33f1b5150db9eee6e85d7f8ace54dbadca8f7d1e, pinned target 94ee650e58b32d6432573d351c19925e6d9d25ac, merge 61dc3eb1065c763d95a134c368a624e993358b46, review closeout blocker review_generation_changed. The direct-parent canonical dispose_unexecuted_feature_review_repair transaction returned ok, phase superseded_unexecuted, evidence digest 270856d3eacdf1b3e27384613ce17009f2804ec0db0a89557ea1898f5a663e65, admitted/executed/verified false, no wakeup; next prerequisite reconcile_original_review_acceptance. This retires only the stale request, not the Feature or its acceptance obligations. The supervisor/human must independently reconcile original review/owner lifecycle, exact review and validation/architecture evidence, preserving all owner commits. No manual lifecycle edits or approval overrides. If the closed review cannot legally reopen, use a separately reviewed corrective-work path only once its accepted-work dependency and new human approval gates are satisfied. Do not mark product or architecture acceptance, mint a duplicate child, or promote Epic until dec_005 requirements are demonstrated.
  Honors: dec_005; REQ-ROOT-DEPENDENCY-001; REQ-FEATURE-REPAIR-003; original exact-generation review and architecture gates; Feature dec_007/dec_008..
## Amendment log

_(none)_
