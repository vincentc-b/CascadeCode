---
id: feat_061_003
title: Reuse deterministic validation and C4 artifacts under exact evidence identities
tier: feature
status: completed
parent: epic_061
children:
- task_061_003_001
- task_061_003_002
- task_061_003_003
- task_061_003_004
- task_061_003_005
- task_061_003_006
- task_061_003_007
- task_061_003_008
depends_on:
- feat_061_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 6b8a05e348f5d35a44c3d9cb3be9a76ac22fb650
created: '2026-12-27'
updated: '2026-12-29'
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
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
approved_at: '2026-12-27T03:48:21.033369+00:00'
---
# Reuse deterministic validation and C4 artifacts under exact evidence identities

## Parent Epic

epic_061 — success criterion 3. The dependency on feat_061_001 is complete.

## Scope

Reuse complete, passing deterministic Task checks only when the same committed source tree and required Feature base, argv and test scope, repository validation configuration, interpreter, dependency and environment identity, and policy are proved current. Keep the existing Task execution ledger, supervised test runner, review validator receipt matcher and Workspace C4 scheduler/cache as owners. No general cache framework, new runtime service, dependency installation, acceptance substitution or required CI waiver.

Existing review publication already uses `ExactValidationMaterial` and `match_review_validation_receipt` for complete settled green receipts. Preserve that contract; add focused invalidation and replay checks where it interacts with reuse. A cache hit is check evidence for its exact coverage class, not independent Feature/Epic acceptance.

## Acceptance

1. A committed clean Task with an exact eligible validation identity reuses a durable passing result after a repeated call and after process restart. The identity includes Task/source commit and tree, required Feature base, exact argv and test scope, effective `cascade.toml` policy/configuration, interpreter executable and import/dependency/environment evidence. Unknown or unprovable identity runs fresh or refuses; it never yields a reusable green receipt.
2. Change each identity input independently, including an A–B–A cycle, and prove invalidation as appropriate. Policy-marked mandatory-fresh checks execute every time. A dirty tree, missing deliverable, failed, partial, interrupted, timed-out or stale run cannot authorize reuse. A concurrent exact request joins one live eligible operation; a changed request starts a distinct operation. Recover orphaned operations within existing limits and make durable writes atomic.
3. The original Task final-validation pair and clean-head merge gate remain authoritative. Existing review-validator exact material and deterministic-red fence still work; required CI and independent acceptance are separate.
4. C4 browsing, semantic comparison and publication requesting identical closure/settings join one render or verified artifact across callers and restart. Change source closure/provenance, renderer image or binding-adapter identity, artifact schema, render settings, or pinned revision and prove the appropriate miss or refusal. Reject missing, malformed or corrupt manifests, bindings, SVGs or semantic output, and preserve pinned source/view links. Keep current queue, memory, CPU, process and deadline bounds.
5. Report cold and warm validator/render invocation counts, wall time and resource observations with fixed environment/revisions/settings. State sample sizes and any unavailable measurement. Show a warm path avoids an invocation without weakening a fresh gate.

## Data structures

Use a versioned canonical validation identity and fingerprint, stored with the existing Task execution/action evidence under the lifecycle lock. A receipt records the full JSON-safe identity, operation status, result coverage and tested head pair; a fingerprint alone is insufficient. Bound receipt count/size and clean abandoned temporary data. Existing C4 operation IDs, source snapshots, manifest hashes and review references remain the C4 authority.

## API contracts

- `cascade/task/git_tools.py::swe_run_tests` remains the supervised entry point. Any reuse decision must be made after current Task/Feature head, cleanliness, command and policy checks; a reused result must return an exact final-validation pair only when the same pair is still current.
- `cascade/review_validation.py::{inspect_exact_validation_material,match_review_validation_receipt}` continues to compare complete immutable review material and settled observations. Task cache evidence cannot satisfy this separate coverage class.
- `cascade/workspace/c4_scheduler.py::C4RenderScheduler` admits by exact render identity, joins duplicate callers and persists terminal results. `cascade/workspace/c4_render.py::C4ArtifactRenderer` verifies full manifest/provenance/artifact bytes on a hit; a corrupt hit is a typed failure or bounded new render, never a green artifact. Public C4 consumers keep pinned references.

## Logic flow

```mermaid
flowchart TD
  A[Request supervised check or C4 render] --> B[Recompute current identity and policy]
  B -->|mandatory fresh or unknown| F[Run bounded operation]
  B -->|exact settled green and verified bytes| H[Return scoped evidence]
  B -->|same live identity| J[Join operation]
  B -->|miss or changed input| F
  J --> K[Read terminal receipt]
  F --> L[Atomically settle complete result]
  K --> V{Complete and current?}
  L --> V
  V -->|yes| H
  V -->|no| R[Refuse reuse or require fresh check]
  R --> B
```

Crash before terminal settlement leaves no reusable pass. Restart rereads the durable receipt and current inputs; bounded recovery can rearm an orphan but cannot infer success. C4 source snapshot and output manifest remain pinned to the admitted closure.

## Architecture and verification plan

### Diagram impact inventory

Architecture owner: `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}`. Task design owner: `cascade/task/DESIGN.md`; C4 design owner: `cascade/workspace/DESIGN.md`; shared review-validation owner: `cascade/DESIGN.md`.

| Level / view keys | Proposed scope and owner | Verification |
|---|---|---|
| `cascade-landscape`, `cascade-context` | No actor, forge, provider or trust-boundary change. Existing operator/local renderer relationship remains. | Trace source and validation authority through current views. |
| `cascade-containers` | No process or persistent-store boundary change. Task ledger and Workspace C4 ledger/cache remain repository-local. | Trace write, restart read and refusal from source. |
| `cascade-team-components`, `cascade-supervisor-components` | Task supervised validation and Teams review validation keep separate coverage and policy authority. No new component is proposed. | Check Task merge gate and review matcher collaboration. |
| `cascade-workspace-code`, `cascade-comparison-render-code` | C4 scheduler/render identity and consumer links remain in existing components; Task 2 and the bounded ready-read repair Task 006 own any changed source links/relationships. | Validate closure, renderer, manifest, navigation, artifact pins and completed-artifact serving bounds. |
| `cascade-task-code`, `cascade-teams-code` | Task 1 owns new exact validation receipt/admission/settlement symbols under `cascade-task-code`; `swe_run_tests`, `_validation_target`, `validation_activity` and `begin_validation_turn` are current anchors. Review matcher and material inspection in `cascade-teams-code` stay distinct. | Source-contract validation and context → container → component → Code; Level up, deep-link restoration, pinned source. |
| Supplementary behavior | Task 1 owns normal hit/miss, duplicate request, failure and restart sequence in `cascade/task/DESIGN.md`. Task 2 owns C4 join, corrupt hit and restart sequence in `cascade/workspace/DESIGN.md`. | Compare each diagram against code and one normal and one failure trace. |

### Design proposal and ownership

The current `cascade/task/DESIGN.md` describes supervised validation timing and final committed-head proof; it does not claim a reusable Task result. The current `cascade/workspace/DESIGN.md` describes C4 renderer, source closure, manifest, durable scheduling and bounded recovery. The current `cascade/DESIGN.md` describes exact review-validation material and receipt matching. No planning-stage DESIGN.md or C4 edit is warranted because implementation symbols do not yet exist and the current owner boundaries are accurate. This is a proposed no-change disposition for the exact planning revision, not an acceptance or publication receipt. Each implementation Task must update its owning design, semantic model/source contract and native Code view when actual symbols or relationships change, or record a concrete no-change result grounded in its final diff. New code nodes must declare their real source path/symbol and declaration kind. Do not imply that a C4 container provides OS isolation.

### Verification and closeout

Task 1 verifies exact invalidations, simultaneous requests, mandatory fresh behavior, red/partial/interrupted state, and restart with focused Task and review tests. Task 2 verifies C4 source closure, renderer/schema/settings, corruption, simultaneous browsing/comparison/publication, pinned navigation and bounds using focused Workspace tests and local rendering. Task 3 measures both paths on committed revisions and checks integration behavior after Tasks 1 and 2. Each Task reports exact test commands, revision, cold/warm counts and limitations. At Feature closeout, inspect all integrated changes read-only against the Epic criterion; reconcile `cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/DESIGN.md`, root `DESIGN.md`, the four C4 levels, native Code views and semantic contract. Run source-contract validation and supported local rendering; test context-to-Code navigation, Level up, deep links and source opening in the local UI. Report any material gap rather than infer completion from a render alone.

## C4 exploration experience acceptance

The affected surface is the existing War Room C4 exploration and comparison view. The operator's job is to open the reviewed architecture and its pinned source, compare a proposal, and understand pending or invalid render evidence. Keep the current Operate mode, layout, controls and visual conventions in `PRODUCT.md` and `cascade/war_room/UI-DESIGN.md`; this Feature proposes no UI component or token edit. Verify ready, pending, empty, failed, corrupt-artifact and stale-pin states with representative real view content. A ready path must support context → container → component → native Code, Level up, restored deep link and pinned source opening. Pending or invalid evidence must state its status and must not expose a stale ready artifact. Check keyboard/focus and 390, 768 and 1440 px viewports on the delivered candidate. The independent navigation verification Task carries `skills/ui-design/SKILL.md` in persisted metadata; record actual rendered evidence and limitations.

## Task breakdown
- task_061_003_008
- task_061_003_007
- task_061_003_006
- task_061_003_005
- task_061_003_004
- task_061_003_003
- task_061_003_002
- task_061_003_001

1. Implement exact durable Task validation reuse at `swe_run_tests` using the existing ledger/lifecycle lock; include current-input checking, mandatory-fresh policy, concurrent join, atomic settlement, restart, bounded cleanup and focused invalidation tests. Own Task design and `cascade-task-code` source/contract reconciliation.
2. Tighten and verify C4 render cache/scheduler identity and artifact reuse across browsing, semantic comparison and publication. Cover adapter provenance, corrupt artifacts, pinned links, simultaneous calls and restart under existing bounds. Own Workspace design and `cascade-workspace-code` / `cascade-comparison-render-code` reconciliation.
3. Verify the combined delivered candidate with focused integration scenarios and a reproducible cold/warm measurement report; reconcile cross-owner interface/design evidence. Depends on Tasks 1 and 2.
4. Repair the Workspace C4 completed-artifact read path found during real-browser verification. Task 006 owns a bounded, integrity-preserving ready read and focused tamper/restart/performance checks. Replacement verification Task 007 completes independent rendered-browser verification on the integrated repair revision; this does not change the Feature acceptance contract. This is engineering verification; independent Feature acceptance remains with the later Epic boundary.
5. Correct the integrated C4 schema reference and validation runtime trailing whitespace in Task 008. This is a bounded documentation and formatting cleanup requested by the Epic after integration review; it does not change behavior or acceptance.

## Risks & upward questions

The C4 renderer cache key currently covers closure, image, schema and settings while scheduler identity also includes adapter bytes. Task 2 must verify that the renderer cannot serve stale bindings when adapter bytes change. Validation environment identity must be reproducible without an unbounded package scan or new dependency; if the effective environment cannot be proved, fail closed to a fresh run. No Epic contract change is requested.

## Decision log

None yet.

- `dec_001` · 2026-12-27 · Feature Lead · **Validation reuse boundary**
  Chose Reuse only complete passing Task check evidence under a full current identity; preserve separate review-validation, mandatory-fresh, CI and independent acceptance gates..
  Rationale: A fingerprint-only or cross-coverage hit could turn stale or partial evidence into delivery authority. The existing ledger and review matcher already provide the durable owners.
  Honors: Epic success criterion 3; REQ-WORKSPACE-C4-001 through 004 and the existing Task final-validation contract..

- `dec_002` · 2026-12-28 · Feature Lead · **Decision log**
  Chose Assign Task 006 to repair bounded verified C4 ready reads, then complete independent Task 003 browser verification on the integrated repair revision..
  Rationale: The real Chromium check found a completed render whose first verified ready read took 12.880 seconds, past the War Room 10-second handler deadline. The existing Feature acceptance requires usable rendered C4 navigation and corrupt-artifact refusal, so this is a repair within the approved scope rather than a new product requirement.
  Honors: Feature acceptance 4 and 5; C4 exploration experience acceptance; Workspace C4 scheduler and renderer ownership..

- `dec_003` · 2026-12-28 · Feature Lead · **Decision log**
  Chose Delegate Epic dec_010's schema-reference and trailing-whitespace corrections to Task 008, then review the exact merged Feature revision before publication..
  Rationale: The two findings are confined to integrated implementation documentation and a Task-owned source file. Delegated correction preserves Task ownership and the current Feature acceptance contract.
  Honors: Epic dec_010; Feature acceptance 4 and 5; Task ownership and clean integration review..
## Integrated Feature closeout

Reviewed Feature integration commit `6dba5ce1a` after Tasks 004, 005, 006 and 007 merged; the final Task 008 cleanup merged at `909547f69b765eb487cd02e4d8aad95484fe81a7` and was reviewed on clean Feature HEAD `169a508406619fa823e925d7d5d1907fd4276cd7`. Cancelled Tasks 001, 002 and 003 were superseded by those accepted replacements. The replacement verifier's tested Feature base `813701e33` includes the accepted Task 006 delivery `c56b1d692`; its delivered commit `0f5e0636d` is merged at `7fc68bb92`. The integrated worktree was clean during this review.

Acceptance 1–3: `swe_run_tests` recomputes a complete eligible identity before ledger admission, uses the versioned full identity and exact Task/Feature head pair on a reusable pass, and physically runs or refuses unknown and mandatory-fresh material. The runtime observer makes unproved imported, executed, readable and descendant-process inputs ineligible. Ledger admission and settlement are atomic, bounded and restart-safe. Task validation evidence remains separate from review validation, CI and independent acceptance. Focused review rerun: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /opt/conda/bin/python3.12 -m pytest -q tests/task/test_validation_reuse.py` — 16 passed in 129.33 s.

Acceptance 4: the C4 scheduler keys current admissions by source closure, provenance, image, adapter, schema and settings, joins identical work, and returns only verified pinned terminal artifacts. The completed-artifact serving repair uses bounded file-identity evidence after a full verification; missing or changed evidence falls back to full byte and semantic verification, and invalid output becomes non-ready. Source-contract validation returned `C4WorkspaceContract`. `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_scheduler.py` — 211 passed in 75.31 s. Task 007's real Chromium run on the accepted repair exercised context → containers → components → native Task and Workspace Code, Level up, deep-link restoration, pinned source opening, keyboard focus, and ready/pending/empty/failed/corrupt/stale states at 390, 768 and 1440 px. Its report and reproducible commands are in [Task 007 verification](../../../tests/task/task_061_003_007_verification.md).

Acceptance 5: Task 007 reports one physical validator invocation for a 2.987095 s cold check and a 0.445186 s warm check; the C4 fake-renderer pair used one invocation, 0.026872 s cold and 0.001338 s after restart. A real full-model render used one submission; first ready read took 0.018755 s, five repeated reads 0.017932–0.018375 s, and unchanged restart read 0.023940 s for 8,411,163 artifact bytes. These are local one-pair samples; CPU and RSS were not collected. The Epic's ten-pair, threshold and independent release acceptance remain separate.

Design and C4 review: reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/war_room/DESIGN.md`, the integrated source diff, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}`, and the real-browser evidence. Task and Workspace designs describe identity, persistence, normal reuse, interruption/corruption refusal and restart. The updated native `cascade-task-code`, `cascade-workspace-code` and `cascade-comparison-render-code` views point to implemented declarations with synchronized semantic IDs and source contract. Landscape/context, containers and component views need no change because the diff adds no actor, external trust, runtime/data boundary or component owner. The real UI path reached Code and its pinned declarations; source-contract validation passed. No further diagram edit is warranted for Task 007's test-only diff.

Epic dec_010's two bounded corrections are complete in Task 008: the architecture README now names artifact schema version 5, consistent with its later section and the current renderer contract, and the trailing blank line in `cascade/task/validation_runtime.py` is removed. The exact merged product diff contains only those two edits; `git diff --check 02cafcc097425da8e4d97daeef674dd4c7034235...169a508406619fa823e925d7d5d1907fd4276cd7` passed. No product behavior or C4 model symbol changed, so the prior focused tests, source-contract validation, real render, and Chromium navigation remain applicable without another full rerun. The approved Impeccable archive and engine were unavailable at the Epic-local dependency path, so native context/lookup were not run; Task 007 recorded direct-source and real Chromium fallback evidence without claiming those native checks.

## Closeout

Completed child work: `task_061_003_004` (Reuse complete deterministic Task validation under exact durable identity), `task_061_003_005` (Verify exact C4 render reuse and corrupt artifact rejection), `task_061_003_006` (Keep verified C4 ready reads within the War Room serving deadline), `task_061_003_007` (Verify integrated validation and C4 reuse with cold warm evidence), `task_061_003_008` (Correct integrated schema reference and validation runtime whitespace). Reconciled child cancellations: `task_061_003_001` (Reuse complete deterministic Task validation under exact durable identity), `task_061_003_002` (Verify exact C4 render reuse and corrupt artifact rejection), `task_061_003_003` (Verify integrated validation and C4 reuse with cold warm evidence).
