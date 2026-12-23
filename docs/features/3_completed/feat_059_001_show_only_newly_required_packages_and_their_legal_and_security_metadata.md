---
id: feat_059_001
title: Show only newly required packages and their legal and security metadata
tier: feature
status: completed
parent: epic_059
children:
- task_059_001_001
- task_059_001_002
- task_059_001_003
- task_059_001_004
- task_059_001_005
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 94ee650e58b32d6432573d351c19925e6d9d25ac
created: '2026-12-02'
updated: '2026-12-03'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.1-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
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
approved_at: '2026-12-03T04:25:49.498927+00:00'
---
# Show only newly required packages and their legal and security metadata

## Parent Epic

epic_059

## Scope

## Intent
Replace the verbose default dependency review with a concise, evidence-backed review of the new direct and transitive software package delta for the epic, including exact version, package licence(s), associated dataset metadata, and security/provenance information. Keep the existing declaration, verification, and independently authorized installation mechanisms intact.

## Acceptance criteria
- Compare complete target-specific resolved baseline and proposed package sets captured before authorized installs; include added packages and newly selected versions/artifacts, deduplicate shared transitives, exclude unchanged baseline packages, and retain the original baseline for the epic across verification/retry/reload. Resolve Python transitive dependencies, respecting selected extras, markers, platform and constraints; use pinned resolver/lock/report evidence rather than comparing direct requirements or blindly using the server's installed packages.
- No dependency list/panel on an explicitly dependency-free or reliably empty delta when no action is pending. Missing, stale, incomplete or unavailable evidence is visibly distinguished from an empty delta. Existing unresolved prerequisites remain actionable as compact diagnostics, not misrepresented as newly added packages.
- Each new package displays name and exact resolved version, direct/transitive relationship, provenance/source and available integrity, all applicable declared licence expressions or labels with provenance, and associated datasets (including their licensing/provenance where available). Explicitly distinguish unknown/not assessed from evidence-backed none. Never infer legal compliance or security clearance from missing metadata.
- Read-only data acquisition uses existing toolchain and validated, bounded, revision-/environment-bound artifacts; no unapproved installs, imports/execution of reviewed packages, arbitrary file reads, external calls during board GET, new runtime dependencies or changes to lifecycle/installation authorities. Keep exact binding details, verification/retry, approval choices, stale approval and failure diagnostics accessible when needed without showing the full detail by default.
- Preserve legacy manifest/readiness compatibility and no widening of install scope: transitive informational rows do not become install approvals; approval UI exposes exact applicable canonical bindings and submits unchanged revision-bound payloads, not inferred commands. Demonstrate stale evidence, nonmatching target, missing metadata, shared transitives, version changes, already installed new requirements, restart/retry, and missing/invalid manifest cases.
- Own updates to cascade/epic/DESIGN.md (review evidence/delta), cascade/war_room/DESIGN.md (projection and UI), and affected model.dsl, views.dsl, workspace.contract.json declarations for integrated cascade-epic-code and cascade-dashboard-code views; check cascade-war-room-http-code and component/view relationships, root and parent summaries. Plan Task acceptance for source-contract validation, available bounded render, context/container/component → Code → Level up/deep-link and pinned-source navigation, warm reuse, and normal and incomplete/stale evidence scenarios. Record impact/no-change reasons and actual verification/gaps in closeout. No accepted snapshot rewrites.

## Dependencies
None; use existing Python, resolver/lock tooling and vanilla Web UI.

## Scope cuts
No package manager rewrite, general SBOM, CVE feed, remote licence adjudication, automated dataset discovery/download, or mandatory new dependency-specific approval type. Non-Python software uses explicit declaration/review evidence, with unsupported closure clearly marked; no invented dependency graph.

## Data structures

This is the proposed implementation contract; current architecture remains in the owning DESIGNs. Review evidence is informational and must not alter canonical dependency readiness or installation bindings.

- Add a schema-1 companion owned by `cascade/epic/dependency_review.py`, persisted under the owning planning repository at `docs/epics/2_active/_dependency_reviews/{epic_id}.json`. Use existing ownership resolution, dependency-state lock, optimistic revision checking, atomic replacement and Git commit conventions. Reads never create or repair files. No new dependency.
- `ReviewSnapshot` contains `schema_version: int`, `revision: int`, `epic_id: str`, `manifest_revision: int`, `manifest_fingerprint: str`, `target_environment: EnvironmentIdentity`, `baseline: ResolutionEvidence | null`, `proposed: ResolutionEvidence | null`, `state: str`, `diagnostics: list[Diagnostic]`. Fingerprints use canonical serialized content and SHA-256, not timestamps.
- `ResolutionEvidence` contains `repository_key: str`, `input_revision: str`, `input_digest: str`, `target_fingerprint: str`, `selection: {extras: list[str], constraints: list[ArtifactRef]}`, `resolver: {name: str, version: str, arguments: list[str]}`, `artifacts: list[ArtifactRef]`, `complete: bool`, `packages: list[ResolvedPackage]`. A complete closure accounts for all selected project requirements plus separately declared prerequisites; a partial report cannot establish an empty delta.
- `ArtifactRef = {repository_key: str, revision: str, path: str, sha256: str, kind: str}`. Only registered repositories and confined regular non-symlink artifact paths are allowed; digest and pinned revision must validate. Inline normalized report data retains the same source digest/provenance. Persist normalized evidence, not references to temporary files.
- `ResolvedPackage = {ecosystem: str, name: str, version: str, artifact_identity: str, source: str, hashes: list[str], direct: bool, introduced_by: list[str], requires: list[str], licences: list[MetadataFact], datasets: MetadataCollection, security: MetadataCollection}`. Normalize Python names by PEP 503; compare within matching target/selection by ecosystem/name + version + selected artifact identity. Artifact identity uses validated source/hash facts; ambiguity makes review incomplete. Sort rows deterministically and union attribution for shared transitives.
- `MetadataFact = {value: str, provenance: str}`; `MetadataCollection = {state: "known" | "none" | "unknown" | "not_assessed", items: list[object], provenance: list[str]}`. Dataset items carry name/reference, licence facts and source facts; security items carry attributable notes only. Licence expressions and legacy labels remain separate attributable facts, with explicit unknown when absent. A resolver download digest is distinct from evidence of verification. No inferred legal/security verdict or dataset discovery.
- Bound persisted/report input to 8 MiB, package count to 4096, individual text to 4096 characters and diagnostics to 32. Reject oversized evidence explicitly rather than silently marking a truncated closure complete. Keep projected response bounded to 1 MiB and 200 package summaries with total/omitted counts and an incomplete-overview diagnostic; retain evidence for full inspection. Exceeding bounds must not hide canonical actions.

## API contracts

Existing manifest schema, `InstallationBinding`, readiness and action payloads remain compatible.

1. `read_dependency_review(epic_id: str, *, root: Path) -> ReviewSnapshot | None` and `write_dependency_review(epic_id: str, snapshot: object, expected_revision: int, *, root: Path) -> ReviewSnapshot` in `dependency_review.py`: validated owned persistence, explicit missing/stale/invalid errors; no execution. Baseline identity is immutable for the same Epic base, target and selected context. Deliberate context/base changes invalidate current evidence and require an explicit reviewed recapture; preserve prior baseline provenance instead of overwriting it silently.
2. `acquire_dependency_review(epic_id: str, *, root: Path, review_request: object | None = None) -> dict` in `dependency_review_acquisition.py`: trusted target resolution, baseline/proposed acquisition and companion publication. Resolve outside the dependency lock, then compare manifest revision/fingerprint and target/context again under lock; raced results are stale, never current. Return typed diagnostics without undoing an already durable canonical declaration.
3. Extend authoring `write_dependency_manifest(manifest, expected_revision, *, epic_id, root, review_request=None)` additively. Existing callers need no new argument. Invoke acquisition after canonical persistence and before automatic verification/setup can alter the environment; on acquisition failure retain the declaration and incomplete diagnostic. Expose the result as `package_review` in the authoring response and describe acquisition/re-authoring in `authoring_context`. Extend the existing MCP schema/dispatch for the optional request, with equivalent provider paths. No new role or broader tool authority.
4. Optional `review_request` is a closed object with `proposed_revision: str`, `extras: list[str]`, `constraints: list[ArtifactRef]`, `reports: {baseline: ArtifactRef | null, proposed: ArtifactRef | null}`, and `prerequisites: list[{dependency_id: str, requirement: str}]`. Only authorized registered target revisions are accepted. Explicit mappings must match current canonical dependency version/source bindings; they cannot change setup authority. Without a request discover supported pinned target inputs and manifest package prerequisites normally; unknown mappings/selection or dynamic requirements yield incomplete evidence. The baseline comes from registered Epic base provenance, never caller-selected installed state. Non-Python explicit evidence is supported without inventing its closure.
5. Prefer validated complete resolved locks/reports. For supported Python inputs extract static requirements from pinned pyproject/requirements artifacts without executing a build backend, then use the existing trusted target Python/pip with bounded dry-run report, ignore-installed, wheel-only and disabled cache/version checks. Respect extras, constraints, target markers and all transitive edges. Do not run reviewed package code, sdist metadata/build hooks, arbitrary manifest commands or arbitrary interpreter paths. Constrain subprocess time to 60 seconds for acquisition, output to 8 MiB, and temp writes to owned scratch with cleanup; redact credential-bearing URLs. Cross-target resolution is allowed only with validated complete target marker/ABI context; otherwise report unsupported. Do not install/upgrade pip or add a resolver. Use existing requirement parsing facilities only where actually available; do not rely on an undeclared incidental package.
6. `project_package_review(epic_id: str, *, root: Path, manifest) -> dict` in `dependency_review.py` returns `{state, manifest_revision, target_fingerprint, evidence_identity, packages, total_packages, omitted_count, diagnostics}`. States: `not_required`, `complete`, `incomplete`, `stale`, `unavailable`. Each delta row includes normalized name, exact version, previous version if replaced, direct/transitive relationship, introduced_by, source/hash facts and metadata states. Missing legacy evidence is incomplete; missing/invalid manifest unavailable. Only `complete` with zero rows or explicit `not_required` establishes no package review.
7. `project_dependency_status` adds `package_review` on every result path while retaining existing keys verbatim. Both `serialize.py` and dependency action responses use it. Projection and board GET perform bounded persisted reads only: no Git subprocess, resolver, network, package imports or writes. Persist the necessary pinned input identity at authoring; stale checks use current canonical facts rather than spawning Git on GET.
8. `renderInto/appendPanel` consume package summaries by default. Suppress/remove the package panel for not_required or complete-empty only when no canonical diagnostic/action remains. An independent compact action surface preserves missing declaration, stale approval, failed verification and baseline setup prerequisites. Existing exact binding details must be inspectable before selection/approval; only canonical dependency rows build unchanged revision-bound approval requests. Review rows cannot select installations. Keep raw technical details collapsed, retry transport identity and action-response rerender behavior intact. Untrusted metadata uses text nodes, with no executable links or HTML.

## Logic flow

```mermaid
flowchart TD
  A[Owned manifest authoring] --> B[Persist canonical declaration]
  B --> C[Load registered base and target context]
  C --> D[Reuse pinned complete evidence or bounded wheel-only resolution]
  D --> E{Matching complete evidence?}
  E -->|No| F[Persist incomplete or stale diagnostic]
  E -->|Yes| G[Preserve baseline and persist proposed closure]
  F --> H[Existing verification and separate installation gates]
  G --> H
  G --> I[Pure deterministic package delta]
  F --> J[Read-only incomplete projection]
  I --> K{Rows or canonical action?}
  K -->|Neither| L[No panel]
  K -->|Rows| M[Compact metadata summaries]
  K -->|Action| N[Compact diagnostic and exact binding disclosure]
  J --> N
  H --> O[Retry or restart reads same baseline]
  O --> I
```

Normal trace: baseline A@1 plus shared T@1, proposed A@1/B@2/T@1/U@3 produces B and U only. A changed A@2 produces A with prior version. A preinstalled B remains new to the project. Failure/resume trace: stale manifest/target or unavailable resolver persists incomplete evidence; verification/installation continues through existing authority; reload cannot treat the incomplete review as empty or recapture baseline from the modified environment. Re-authoring the same manifest/context retries acquisition without moving baseline; deliberate context changes retain old provenance and require explicit recapture.

## Task breakdown

| Task | Purpose | depends_on |
|---|---|---|
| task_059_001_001 | Persist bounded review evidence and compute resolved package deltas. | [] |
| task_059_001_002 | Acquire pinned closure evidence through normal Epic authoring. | [task_059_001_001] |
| task_059_001_003 | Expose the additive bounded status/HTTP/board projection. | [task_059_001_002] |
| task_059_001_004 | Render concise package metadata and preserve exact canonical actions. | [task_059_001_003] |
| task_059_001_005 | Reconcile integrated architecture and end-to-end acceptance evidence. | [task_059_001_004] |

Each team owns its product source/tests and local DESIGN reconciliation. The final team owns shared model/views/contract edits to avoid competing writers. Teams report any implementation deviation through the Feature recovery path rather than silently weakening the contract.

### Diagram-impact inventory

| Level / keys | Owner and source seams | Required work / verification |
|---|---|---|
| Context: cascade-landscape, cascade-context | Final task; root DESIGN | No new actor/system/service: existing planning/tooling acquires evidence. Check actual diff and REQ-ROOT-DEPENDENCY-001; update only an inaccurate boundary summary. |
| Containers: cascade-containers | Final task; cascade/DESIGN.md | Existing supervisor, War Room and repository persistence suffice. Explain companion storage in existing repository boundary; no resolver deployment. Check model relationship descriptions and parent links. |
| Components: cascade-team-components, cascade-supervisor-components, cascade-war-room-components | Final task; Epic, agent, dashboard and HTTP components | Trace authoring → acquisition → companion → projection → UI and unchanged authority; reconcile relationships and component ownership against source. |
| Code: cascade-epic-code | Evidence/acquisition tasks update cascade/epic/DESIGN.md; final task updates model | Add actual read/write/acquire/project symbols, authoring entry point and persistence links; preserve resume/runner/executor. Validate source kind, path, stable IDs and component ownership. |
| Code: cascade-agent-code | Acquisition task updates cascade/agent/DESIGN.md; final task updates model | Changed MCP schema/dispatch and authoring context are material; show real entry points and confined authoring boundaries. No broadened role sandbox. |
| Code: cascade-dashboard-code | Projection/UI tasks update cascade/war_room/DESIGN.md; final task updates model | Model project_dependency_status, serialization, renderInto/appendPanel and delta/action separation; avoid duplicate ownership of shared implementation nodes. |
| Code: cascade-war-room-http-code | Projection task inspects dependency_routes; final task verifies | Responses change additively; retain approval/retry symbols and relationships, update descriptions if needed. Current canonical binding validation stays authoritative. |
| Behaviour | Epic/agent/War Room DESIGN owners in preceding tasks; final task checks | Source-linked acquisition/persistence, normal delta, incomplete/stale/re-authoring, empty suppression, response refresh, restart and independent setup authority. |

Final architecture acceptance updates model.dsl, views.dsl and workspace.contract.json together at architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/. Native Code elements require real declaration kinds and cascade.parent/sourcePath/sourceSymbol; each Code view declares cascade.codeComponent. Verify context → container → component → Code, Level up, deep-link restoration and representative pinned-source opening, renamed/deleted symbols and ownership. Check warm artifact reuse without per-view process startup and existing render bounds. Run source-contract validation and supported bounded rendering, report actual measured results and gaps; never rewrite accepted snapshots or imply a successful render proves navigation.

### Planning design review and delivery evidence

Reviewed root DESIGN.md, cascade/DESIGN.md navigation/boundary contract, cascade/epic/DESIGN.md software verification/bootstrap, cascade/war_room/DESIGN.md dependency retry, cascade/agent/DESIGN.md runtime/navigation and existing model/views/source contract. Child designs currently describe verification/retry, not the proposed review acquisition/delta; task-owned updates above are required before delivery. No speculative current-behavior prose is added to DESIGN at planning time. Baseline validate_c4_workspace succeeded on the owned checkout. No new product tests, live navigation or render were run during planning; these remain delivery gates. Each task closeout records changed designs reviewed, source/design link checks, semantic-history review and unresolved gaps. Final closeout reconciles this inventory against the final diff, verifies single requirement/decision ownership and traces one normal plus one incomplete/stale/restart scenario against real code. Designs retain current behavior only; work IDs and verification chronology stay in work records.

## Risks & upward questions

No current amendment is required. Missing wheel-only closure, unknown target marker context, dynamic project metadata and unsupported non-Python tooling remain explicit incomplete-review limitations; they must not result in direct-only filtering labelled complete. If normal supported Python acquisition cannot satisfy the contract safely, return the specific material limitation to the Feature Team for upward amendment. Metadata can legitimately remain unknown. Evidence acquisition is read-only with respect to installed software; no installation has been authorized.

## Decision log

- `dec_001` · 2026-12-03 · Feature Lead · **Data structures / API contracts**
  Chose Use an additive revision-bound companion with an immutable project baseline, safe planning-time acquisition, and a pure package-review projection..
  Rationale: Resolved target project requirements establish the delta; installed server packages and direct-only lists do not. Keep existing manifests/actions compatible, unknown evidence visible and installation authority independent. Existing C4 source contract validates. Five sequential implementation tasks own evidence, acquisition, projection, UI and final integrated architecture verification; no product implementation or live render/navigation result is claimed at planning time.
  Honors: epic_059 Macro-architecture, Cross-module constraints and REQ-ROOT-DEPENDENCY-001; preserve REQ-EPIC-SOFTWARE-001 and REQ-WARROOM-DEPENDENCY-001..

- `dec_002` · 2026-12-03 · Feature Lead · **Epic handoff / planning review**
  Chose Retain the existing five-task dependency sequence and acceptance gates; no additional tasks, scope change or Epic amendment is required by the two Epic planning handoffs..
  Rationale: Checked the current Feature spec and all five owned Task contracts against approved parent revision 94ee650e58b32d6432573d351c19925e6d9d25ac. Ordinary authoring must establish pinned target-specific baseline/proposed full Python closure and persist review evidence before setup; missing/stale/unsupported evidence stays explicit, unchanged packages alone are omitted, and canonical readiness plus exact independent setup/retry bindings remain authoritative. Existing tooling/local fixtures only. If supported ordinary Python authoring cannot satisfy full closure, return the concrete gap for Epic amendment rather than ship direct-only completeness. The inventory assigns Epic/agent/War Room child DESIGN reconciliation and integrated Code/source-contract/navigation/recovery verification to the child tasks. Reviewed existing Epic software/bootstrap, War Room retry, agent authoring and package navigation references; no DESIGN edits or new architecture publication are made this turn. Implementation, source-contract reconciliation, bounded rendering and live navigation remain delivery gates, not claimed results. Task 1 is active; Tasks 2–5 remain dependency-ordered backlog. Feature integration checkout is clean; no product code or child implementation was changed.
  Honors: epic_059 approved parent revision 94ee650e58b32d6432573d351c19925e6d9d25ac; REQ-ROOT-DEPENDENCY-001; Epic planning and architecture handoffs..

- `dec_003` · 2026-12-03 · Feature Lead · **Task delivery review**
  Chose Retain the five-task sequence after Task 1 merge c83c9a53d3fad1508f1ea6e7c06452afb5dea824; Task 2 owns the next acquisition gate. No scope or API change is locked this turn..
  Rationale: Canonical child rollup confirms Task 1 completed, Task 2 active and Tasks 3–5 backlog. Read-only review covered the merged evidence module declarations, focused tests and cascade/epic/DESIGN.md addition against the feature contract and root requirement. The design describes the implemented storage/delta boundary, links real source and normal/restart/failure flow, and contains no delivery attribution. Focused validation: python -m pytest -q tests/epic/test_dependency_review.py — 6 passed. Feature checkout was clean. This validates the bounded evidence slice only; normal authoring acquisition, shared projection, UI and integrated C4 source/navigation/render verification remain assigned delivery gates. Existing diagram-impact inventory remains applicable; native Code model reconciliation remains Task 5 ownership. No architecture publication or full feature acceptance is claimed.
  Honors: epic_059 at 94ee650e58b32d6432573d351c19925e6d9d25ac; REQ-ROOT-DEPENDENCY-001; feature evidence-first sequence and independent setup authority..

- `dec_004` · 2026-12-03 · Feature Lead · **Task delivery review**
  Chose Reviewed merged task_059_001_002 at f3c5b7ca701526400c8ed091ce688307a2e85fb5; retain the existing scope and dependency sequence. Task 3 owns the active shared projection slice; Tasks 4 and 5 retain UI and final acceptance ownership..
  Rationale: Read-only review confirms manifest authoring calls acquisition after durable declaration and before verification, with pinned base/proposed inputs, wheel-only resolution, baseline retention and guarded evidence publication. Reviewed cascade/epic/DESIGN.md and cascade/agent/DESIGN.md against the merged diff: source-linked current behavior is consistent, with no delivery-history attribution added. Ran python -m pytest -q tests/epic/test_dependency_review_acquisition.py tests/epic/test_dependency_planning_gates.py tests/epic/test_dependency_review.py tests/epic/test_dependency_manifest_authoring.py: 22 passed in 16.15s. Acquisition integration test replaces the resolver, so this run does not prove live resolver execution. Full marker/extras/constraints and target/failure/restart acceptance, end-to-end integration, integrated C4/source-contract reconciliation, rendering/navigation and warm reuse remain required under Task 5; no architecture publication or feature completion is claimed. Feature integration checkout was clean after checks.
  Honors: Approved epic_059 revision 94ee650e58b32d6432573d351c19925e6d9d25ac, REQ-ROOT-DEPENDENCY-001, and the Feature diagram-impact inventory; canonical readiness and independent exact installation authority remain acceptance gates..

- `dec_005` · 2026-12-03 · Feature Lead · **Task 3 integration review**
  Chose Retain the existing five-task scope and sequence after reviewing merged Task 3 at ba08b5865f61b8863cd015cf766392205c17c665. Task 4 owns compact presentation and preserved canonical actions; Task 5 owns final acceptance and integrated architecture reconciliation..
  Rationale: Read-only review confirmed the additive bounded persisted package_review projection is attached to canonical status and shared by existing serialization/action paths, with incomplete/stale/unavailable evidence distinct from complete-empty. Focused verification: python -m pytest -q tests/epic/test_dependency_status.py tests/epic/test_dependency_review.py tests/war_room/test_dependency_actions_api.py — 15 passed. Reviewed cascade/epic/DESIGN.md and cascade/war_room/DESIGN.md against the merged diff: source-linked projection responsibilities, persisted evidence/reload, response limits and independent setup authority agree; no delivery-history prose found in changed passages. No design edits needed in this planning turn. Integrated C4 Code/source-contract updates, actual navigation/render/warm-reuse evidence, live resolver verification and end-to-end UI acceptance remain outstanding under Task 5; this slice does not establish feature completion. Feature integration checkout was clean.
  Honors: epic_059 at 94ee650e58b32d6432573d351c19925e6d9d25ac; REQ-ROOT-DEPENDENCY-001; Feature API contracts and diagram-impact inventory; no installation or lifecycle authority widening..

- `dec_006` · 2026-12-03 · Feature Lead · **Task 4 merged review and remaining acceptance gates**
  Chose Retain the existing five-task scope and sequence after reviewing Task 4 merge 5591ee34fc6ab791208e17473350bd1b405d5506. Task 5 is active and owns final integrated architecture and acceptance evidence; Feature completion and architecture publication remain pending..
  Rationale: Read-only review of dependency_review_ui.js, dependency_review.css, browser scenarios and cascade/war_room/DESIGN.md confirms delta metadata is informational, empty panels are suppressed only without canonical action, incomplete/stale evidence remains visible, canonical binding disclosures and approval selection remain separate, and response acknowledgements survive panel suppression. Reviewed the owning War Room design against the changed renderer and parent projection/Epic interface: source-linked flow and failure/retry behavior agree, with no delivery-history prose introduced in this slice. Ran python -m pytest -q tests/war_room/test_dependency_review_ui.py tests/war_room/test_dependency_actions_api.py: 3 passed. Existing Task 5 acceptance retains real authoring-to-browser integration, resolved-closure/restart evidence, model/views/source-contract reconciliation, actual navigation/pinned-source checks and bounded cold/warm render verification. These are outstanding acceptance gates, not established by the focused UI/action tests. Integration checkout was clean; no product files changed.
  Honors: epic_059 at approved parent revision 94ee650e58b32d6432573d351c19925e6d9d25ac; REQ-ROOT-DEPENDENCY-001; existing Feature acceptance criteria and diagram-impact inventory. No scope amendment or install authority change..

## Closeout

Completed child work: `task_059_001_001` (Persist bounded dependency review evidence and compute resolved package deltas), `task_059_001_002` (Acquire pinned Python closure evidence through normal Epic authoring), `task_059_001_003` (Expose bounded package review through shared dependency projections), `task_059_001_004` (Render concise package metadata and preserve exact dependency actions), `task_059_001_005` (Reconcile integrated dependency review architecture and delivery evidence).
