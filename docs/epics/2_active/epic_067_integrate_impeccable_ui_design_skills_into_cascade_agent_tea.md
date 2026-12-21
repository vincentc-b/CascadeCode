---
id: epic_067
title: Integrate Impeccable UI design skills into Cascade agent teams
tier: epic
status: active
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
updated: '2026-12-21'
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

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Reuse Cascade's role skill resolution, Task skill frontmatter, provider-neutral execution, dependency admission, review and reconciliation paths. Keep Impeccable's visual context and Cascade's architecture requirements complementary, with explicit ownership and context resolution. Keep core integration provider-neutral and applicable only to relevant UI tasks; avoid global installations, mandatory account subscriptions, unpinned downloads per Task, and unnecessary new agent roles or dispatch mechanisms. Use existing scoped approvals for durable design changes. Treat interactive discovery, browser previews and optional native hooks according to the actual supported execution environment; they must not bypass ownership or lifecycle gates. Use representative local browser/test fixtures for UI analysis. Favor the established Operate design mode, shared design patterns and a coherent operational experience; broad visual redesigns need an explicit plan decision. Preserve existing functional and accessibility requirements, API/action semantics, and review flows. Keep the late UI improvement Feature explicitly sequenced after the core integration and before Epic closeout. Use the smallest practical integration, with focused and reproducible evidence. This brief authorizes planning review.

## Core dependencies

Dependency declaration is complete at canonical manifest revision **1** (`none_required=false`). Validation is blocked; no installation is authorized by this brief or declaration.

| Prerequisite | Exact pin | Existing-installation verification |
|---|---|---|
| Impeccable skill/source | 4.13.16, upstream commit `cd6468b3fa292d0c1625ebf275e0221d14858b77` | Missing; current human setup authority required |
| Impeccable native engine | 0.1.51, Linux x86_64; matches the pinned source's `ENGINE_VERSION` | Missing; current human setup authority required |
| pytest | 9.0.3 | Passed |
| Playwright Python | 1.64.0 | Passed |
| Chromium | 156.0.8078.4, Playwright revision 1248 | Binary digest and real headless launch passed |
| Node | 20.20.2 | Executable digest and version passed |

The intended execution target is the CascadeCode pilot in this Epic's integration checkout on Linux x86_64 host `ip-172-31-37-14`, using `/opt/conda/bin/python3.12`. This target is an explicit pilot choice, not a downstream platform claim. The manifest records complete target and observed executor identities, sources, SHA-256 digests, destinations, exact operations and cleanup. No separate feasibility proofs are declared: the resolver and rendered pilot are release acceptance work, not package metadata evidence.

Package-review acquisition is **incomplete**: `acquisition_incomplete` / `unsupported prerequisite source`. The existing acquisition path accepts PyPI prerequisites only; it cannot produce complete review evidence for the required source archive and native executable. Existing-installation readiness for the four tools does not resolve this review gap. Native/source review support or an explicitly supported review disposition is required; do not remove those dependencies, relabel them as PyPI packages, or bypass admission.

See [dependency assessment](../../epic_artifacts/epic_067_dependency_assessment.md) for exact source references, checks, limitations and recovery handoff. Setup approval belongs in the existing Dependencies UI for the exact manifest entries and environment. The current gate is `awaiting_human_gate`; planning approval and sign-off remain pending.

## Feature breakdown
- feat_067_004
- feat_067_003
- feat_067_002
- feat_067_001

The Epic Team will create and sequence feature plans here.

## Open questions

- **Dependency gate:** obtain current human authority for the two exact Impeccable setup entries, then rerun canonical checks. Independently resolve the unsupported native/source package-review acquisition path without weakening its evidence contract.
- **Compatibility risk:** the pinned upstream skill's setup/document/refinement guidance treats `DESIGN.md` as a visual document. A rendered pilot must prove explicit visual context resolution and architecture protection for colocated and separately tracked documentation before selecting the compatibility implementation.
- General planning, Feature minting and architecture proposal publication are pending this dependency/bootstrap handoff; no plan is signed off.

## Decision log

- 2026-12-21 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-21 · Epic Manager · **Core dependencies**
  Chose Declare Impeccable skill 4.13.16 from upstream commit cd6468b3fa292d0c1625ebf275e0221d14858b77 and its matching Linux x86_64 engine 0.1.51 for the local CascadeCode pilot. Retain existing pytest 9.0.3, Playwright 1.64.0, Chromium 156.0.8078.4 (revision 1248), and Node 20.20.2 as verification prerequisites..
  Rationale: The pinned upstream ENGINE_VERSION and engine-checksums.txt agree on 0.1.51. The latest engine release is independently versioned and was not substituted. Manifest revision 1 specifies exact sources, digests, environment, setup/check operations and cleanup. Automatic existing-installation checks passed for all four local verification tools; the upstream source archive and engine are absent and their setup requires current human authority. Package-review acquisition reports acquisition_incomplete / unsupported prerequisite source because its acquisition implementation only accepts PyPI prerequisites. Preserve that gap and request supported native/source review rather than omit real prerequisites or assert none_required. No installation has been performed. The local host is selected for this repository pilot only, without claiming downstream platform support.
  Honors: Success criteria 1–3 and 5; provider-neutral scope, dependency/bootstrap authority and reproducible verification..
## Amendment log

_(none)_
