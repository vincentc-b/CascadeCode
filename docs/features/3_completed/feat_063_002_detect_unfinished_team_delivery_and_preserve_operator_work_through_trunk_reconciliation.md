---
id: feat_063_002
title: Detect unfinished team delivery and preserve operator work through trunk reconciliation
tier: feature
status: completed
parent: epic_063
children:
- task_063_002_001
- task_063_002_002
- task_063_002_003
- task_063_002_004
- task_063_002_005
- task_063_002_006
- task_063_002_007
depends_on:
- feat_063_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: c7c2157d7af426bcb1a0ec507295d0e7a1955ff8
created: '2026-12-10'
updated: '2026-12-11'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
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
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
approved_at: '2026-12-11T06:53:58.555421+00:00'
---
# Detect unfinished team delivery and preserve operator work through trunk reconciliation

## Parent Epic

epic_063 at the pinned parent revision `c7c2157d` (accepted `amd_002`); criteria 6–9, including the acceptance clarification for criteria 8–9. Honor [root periodic delivery contract](../../../DESIGN.md#periodic-delivery-checks) REQ-ROOT-CHECK-001, DEC-ROOT-CHECK-001, REQ-ROOT-CHECK-002. The first feature is integrated; use its CheckObservation/CheckRequest contract, existing incident admission, bounded owner dispatch and independent postcheck. No new scheduler, authority, dependencies or automatic review acceptance.

## Scope

In: active and closing Epic/Feature owner obligations; exact queue/handoff and final acceptance evidence; actionable owned checkout and delivery issues; early trunk preflight before Epic implementation review publication/finalization and after accepted remote merge; source-of-write correction for lifecycle and architecture evidence; passive War Room presentation and existing authenticated recheck path. Real-Git closure verification with actual corrected automated writers and a separate historical mixed/unknown failure shape. Out: generic agent monitoring, new recovery ledger, auto-merge/approval/CI bypass, unrestricted repair, operator branch rewriting or discarding work. No speculative Epic 058 dependency; reuse landed authoritative lifecycle interfaces if present, otherwise existing checkpoint/queue/action authority.

## Data structures

- Retain `periodic_checks.CheckObservation` and `CheckRequest` (stable check/work/owner/scope, outcome, material generation, bounded evidence reference, timestamps and predicate). Team obligation evidence binds owner/tier, registered worktree and head, canonical queue byte interval/event identities and cursor, exact outstanding handoff or acceptance proof generation, live/admission/wait state. Dates and display diagnostics are not dedup keys. Unknown or stale evidence is unavailable, never a reason to launch a provider.
- Bounded `OperatorTrunkInspection` in Workspace: target/remote/current branch, local and freshly observed remote SHA, ancestry/ahead-behind, changed tracked/staged/untracked and local-commit paths and conflict status, ownership (`none` for an admissible checkout, `unknown` for unproved changes), generation/fingerprint, accountable owner and prerequisite. Preserve full evidence in existing canonical receipt or referenced bounded record; cap display rows and report omitted counts. Provenance requires exact producing operation, owned destination and matching commit/tree or file digest; filenames, commit message, author or directory alone cannot prove ownership. Keep remote acceptance and local sync independent in existing EpicReviewSnapshot/OperatorTrunkSyncResult; success requires exact final head and board fingerprint, with all preexisting CI/acceptance/architecture checks.
- Persist mutable runtime review/evidence in existing durable workspace authority rather than operator working files; keep tracked, revision-pinned accepted architecture artifacts immutable until ordinary reviewed publication. Validate and preserve legacy evidence, migration/restart and split-tracking semantics. No new parallel truth.

## API contracts

- Workspace read-only inspection of configured trunk (fresh target and bounded Git observations, no branch/index/files mutation) returns typed proof or prerequisite. Reuse `synchronize_operator_trunk` and `VerifiedTrunkWorkspace.verify_history` for independent synchronization; only exact, fenced fast-forward or already-current success. Before publication/finalization, expose structured blockers before staging/push; after remote merge independently recheck. Correct automated lifecycle and architecture writers at their actual generating owners so normal activity leaves product trunk clean. If exact authoritative producing receipts exist, retain the existing scoped owner reconciliation and reviewed integration requirements; do not infer them retroactively or manufacture equivalence of diverged heads. Historical local-only commits or dirty bytes without such receipts are unknown/mixed, not proved operator-authored; preserve them and name the operator reconciliation prerequisite. Recheck the same trunk generation and physical board after retirement before terminal persistence. Offline/manual path keeps its existing gates.
- Team check adapter uses existing supervisor cadence and canonical incident/action receipts, queue delivery and finite budget; observe exact obligation, persist bounded observation, join live work or admit a generation-bound scoped request only if genuinely failed and legally repairable. Queue consumption alone is not final acceptance. Use existing delivery/resume when sufficient, not an extra model turn. Unchanged waits, external approvals, dependencies, provider/CI and stale views cost zero model turns. Postcheck rereads canonical obligation independently and retains unresolved evidence until proved.
- War Room extends common stored check projection and authenticated generation-bound recheck to active and closing owners; read paths remain passive and bounded, including malformed/expired observations. Remote review delivery and local synchronization are separately visible; operator prerequisite names exact heads, paths and preservation action. Never interpret evidence as commands.

## Logic flow

```mermaid
flowchart TD
  Tick[Existing supervisor cadence or authenticated recheck] --> Obs[Observe canonical owner obligations and trunk proof]
  Obs --> Persist[Persist typed bounded observation]
  Persist --> Gate{Fresh actionable owned failure?}
  Gate -->|No or legitimate wait| Passive[Passive projection; no role turn]
  Gate -->|Yes| Claim[Existing generation claim and finite budget]
  Claim -->|Live or already admitted| Join[Join existing owner or resume durable queue]
  Claim -->|New legal obligation| Ask[Scoped owner objective and evidence]
  Ask --> Post[Independent canonical postcheck]
  Join --> Post
  Post -->|Unproved| Wait[Retain prerequisite or bounded retry]
  Post -->|Proved| Verified[Record restoration; not delivery acceptance]
  Obs --> Sync{Trunk ownership and ancestry proved?}
  Sync -->|Mixed, unknown, wrong branch or conflict| Preserve[Preserve every commit and file; operator reconciliation]
  Sync -->|Actual system-only activity| Owner[Corrected writers use owning destinations]
  Owner --> Fence[Fresh board/head/status proof]
  Sync -->|Clean ancestor| Fence
  Fence -->|Proved| FF[Exact fast-forward or equal head]
  Fence -->|Changed| Preserve
  FF --> Close[Existing independent acceptance, CI, architecture, board and retirement gates]
```

## Task breakdown
- task_063_002_007
- task_063_002_006
- task_063_002_005
- task_063_002_004
- task_063_002_003
- task_063_002_002
- task_063_002_001

| Slice | Task | Purpose | Depends on |
|---|---|---|---|
| A | task_063_002_001 | Correct lifecycle and architecture evidence writers and exact provenance | — |
| B | task_063_002_002 | Preflight trunk ownership and fence verified Epic closure | task_063_002_001 |
| C | task_063_002_003 | Observe and independently verify unfinished delivery via common check admission | task_063_002_002 |
| D | task_063_002_004 | Expose stored team obligations and distinct trunk status in War Room | task_063_002_003 |
| E | task_063_002_005 | Prove corrected-writer automatic closure, historical mixed/unknown preservation and reconciliation, and integrated C4 navigation | task_063_002_004 |
| F | task_063_002_006 | Preserve an admitted team-delivery inquiry through competing input and transient waits; retest affected acceptance | task_063_002_005 |
| G | task_063_002_007 | Route current reconciliation receipt persistence to runtime authority and prove current-policy clean-trunk closure | task_063_002_006 |

### Diagram-impact inventory and ownership

Review of root and existing Workspace remote synchronization / queue eligibility, Board mutation-owner, Boss delivery, Watchdog owner handoff, Epic and Feature turn lifecycle and War Room check projection confirms environment and collaborators exist; designs are current baseline, not proof of new behavior. No planned new container or OS boundary. Tasks own focused durable design changes, semantic IDs and actual symbol bindings, including matching model.dsl, views.dsl and workspace.contract.json. No delivery IDs/history in DESIGN.md. Proposed changes reconciled against code before delivery, no accepted snapshot rewrite.

| Level / view keys | Owner / source anchor | Planning disposition and verification |
|---|---|---|
| Landscape, context, containers: cascade-landscape, cascade-context, cascade-containers | Root, existing operator/forge/local supervisor/teams/board | No new participant or runtime boundary anticipated; E verify actual storage routing and links against diff, update if changed. |
| Components: cascade-supervisor-components, cascade-team-components | Package, Watchdog, Boss, Workspace | Existing owner dispatch, recheck and closure boundary; C/B verify relations explain second adapter and synchronization, amend if needed. |
| Code: cascade-board-code, cascade-workspace-code | A/B: Board store, watchdog dispatch relocation, epic activation, ArchitectureReviewStore, branch_synchronization, VerifiedTrunkWorkspace, tracking.fast_forward_trunk | Source-linked writers, provenance, persistence and exact preflight/fence, normal/blocked/restart sequence. |
| Code: cascade-boss-code | B: epic_complete._epic_close_blocker/_merged_epic_review_landed, review.ensure_epic_review | Remote merge/physical board and local sync separate; failure/resume and final acceptance gates. |
| Code: cascade-watchdog-code, cascade-epic-code, cascade-feature-code, cascade-teams-code, cascade-task-code | C: automation.poll_reviews, periodic_checks, queue cursor and kickoff, team_supervision, incident_postcheck, incident_budget | Observe, admit and independently recheck exact owed handoff; existing budget/owner reuse; actual symbols and lifecycle flow. |
| Components/code: cascade-war-room-components, cascade-war-room-http-code, cascade-dashboard-code | D: review_routes, serialize and dashboard stores/projection | Shared passive view of stored evidence and explicit bounded authenticated recheck; source-linked changes and wait/repair states. |
| Supplementary behavior | A–D owning DESIGN.md; E integrated review | Normal plus mixed refusal/restart through Boss/Workspace and owner queue; pin source, stale/deleted/renamed symbols and bad component ownership tests; actual context→container→component→Code, Level up, deep-link restoration, pinned source, local renderer and warm artifact/bounds measurements. E records exact commands/results/gaps. |

## Risks & upward questions

Legacy system ownership cannot be inferred from a path or author. Never discard operator work to achieve closure. `amd_002` is accepted; no synthetic receipt or new legacy-provenance mechanism is required. Both closure proofs remain mandatory. Existing package review evidence remains incomplete despite canonical runtime readiness; no software install/upgrade.

### Task E acceptance clarification (binding parent contract)

- Positive isolated real-Git journey: run the actual corrected automated lifecycle and architecture writers while an Epic review is pending, prove exact operation/input, owning destinations and persistence across restart, and assert that operator trunk stays clean. Then independently prove remote acceptance, landed CI, physical board, architecture, exact local fast-forward/equal head, and retirement/finalization without operator shell intervention. A read/migration receipt is not a producing-operation receipt for trunk drift.
- Historical failure journey: reproduce actual local-only lifecycle/evidence changes, unpublished operator fix, dirty architecture registry, accepted remote merge and unfinished owner handoff. Absent exact producing receipts, show unknown/mixed ownership and its evidentiary limitation, exact heads/paths, and preserve every commit, index entry and file across refusal/restart. Require explicit safe operator reconciliation and independently prove normal closure afterwards. Keep real-Git remote movement, conflict, concurrent-edit and clean-divergence coverage, independent generation-bound handoff and finite budget, War Room status, and integrated Code navigation required in the existing Task E spec.
- Root DESIGN.md §9.4 activation and read-resolution correction remains assigned to Epic at integration; E verifies child writer boundaries and cites the Epic acknowledgement. Do not edit the root on this Feature's behalf.

### Integration evidence (Task B)

Merged `task_063_002_002` at `f3ced55b7b05defb850f29a6311fb16248cf4575`, including post-retirement finalization fence `3bfb69b8`. Reviewed `cascade/DESIGN.md`, `cascade/boss/DESIGN.md` and `cascade/workspace/DESIGN.md` against the committed diff and real `inspect_operator_trunk`, `synchronize_operator_trunk`, `ensure_epic_review`, `_merged_epic_review_landed` and `_epic_finalization_blocker` declarations. The model, view and contract diffs add matching nodes/relationships in `cascade-boss-code` and `cascade-workspace-code`. Current normal/refusal/resume diagrams separate preflight, remote acceptance, sync, retirement and terminal persistence. Landscape/context/container and component responsibilities remain unchanged: the existing Workspace owns Git inspection/sync, and Boss owns review/closure; no runtime, store or external participant was introduced. `git diff --check f3ced55b^1 f3ced55b` passed. Focused `/opt/conda/bin/python3.12 -m pytest -q tests/workspace/test_closeout_workspace.py tests/test_epic_review_state.py` passed (41 tests, 22.96s) on the integration checkout at `8ba89833` before this plan update. Integrated writer-to-closure, owner dispatch, UI rendering/navigation, pinned-source and final architecture publication proofs remain assigned to Task E and the Feature closeout; no claim of completed acceptance.

### Integration evidence (Task C)

Merged `task_063_002_003` at `e8a8dc0599edd7eaf5c3c50d8704b42d0856b43f`. Reviewed `cascade/DESIGN.md`, Watchdog, Workspace, Epic, Feature and Task designs against the implementation and native C4 source/contract. The common periodic adapter and independent postcheck have new source-linked nodes in `cascade-watchdog-code` and `cascade-workspace-code`; existing Epic, Feature, Teams, Agent and Task runtime, provider and budget nodes remain the collaborators (no new component, scheduler, persistence authority, container or external participant). The lifecycle flow documents the registered checkout, exact consumed child handoffs, generation-bound action, metered role and independent receipt proof. Cross-level links and the source-contract regression pass; integrated rendering/navigation and exact pinned-source behavior remain Task E, with Task F to reconcile and rerun impacted evidence. `git diff --check e8a8dc05^1 e8a8dc05` passed. At integration checkout `982a0955`, `/opt/conda/bin/python3.12 -m pytest -q tests/watchdog/test_team_delivery_check.py tests/test_review_health.py tests/workspace/test_feat_017_queue_batch_classify.py tests/workspace/test_feat_017_queue_cursor_race.py`: **50 passed in 70.19s**.

**Material gap, confirmed in both tiers:** Using the existing real-Git/checkpoint test fixture with scripted receipt gate, admitted a delivery inquiry, appended ordinary TeamMessage input, invoked `filter_team_delivery_events`, advanced the cursor to the full batch end (as `_run_queue_delivery_locked` does), and rechecked. Both Feature and Epic returned the same actionable material generation, zero new queue bytes and zero budget operations. The ordinary-input filter consumes the recovery event without staging it; the original investigation marker in `_enqueue_recovery_request_if_missing` deduplicates even a consumed event. A non-restoring ordinary batch can thus strand a still-owed inquiry indefinitely. This is a release-blocking liveness gap, not a new authority requirement; Task F owns the bounded repair and production queue/physical-provider regression. Task E retains all independent scenarios and reports this already assigned gap without attempting a product fix; Task F depends on E and must rerun affected integrated proof. Neither a green focused suite nor Task E alone establishes Feature acceptance. Review the existing Watchdog and Workspace flow and code views (including the existing Teams/Agent/Task budget links) against the fix; require an explicit defer/resume path and exact independent restoration, or escalation on finite exhaustion. No Epic amendment or root architecture change is required for this correction.

### Integration evidence (Task D)

Merged `task_063_002_004` at `5df1a1dc04a2ea7d47d531a5f1b6e3313a2d2a41`. Reviewed `cascade/war_room/DESIGN.md` and `cascade/watchdog/DESIGN.md` against the committed implementation and the parent package/root delivery contract. The existing War Room HTTP, dashboard and Watchdog components retain their responsibilities; no landscape, system-context, container, runtime or persistence boundary changes. The `cascade-war-room-components` descriptions/relationship and `cascade-war-room-http-code` / `cascade-dashboard-code` views, model and contract now represent `recheck_team_delivery`, `team_delivery_views`, `_team_check`, `trunk_inspection_projection` and `renderTeamCheckCard`. The sequence diagram explains passive bounded ledger reads, authenticated exact-token recheck through the existing lifecycle lock, normal independent postcheck and stale/invalid refusal. Watchdog owns cadence persistence; the UI separates remote acceptance from local synchronization and preserves the operator prerequisite without adding repair authority. Source-contract test checks the declared symbols, component binding and code-view membership. `git diff --check 5df1a1dc^1 5df1a1dc` passed.

At integration checkout `d119c81d`, `/opt/conda/bin/python3.12 -m pytest -q tests/war_room/test_team_delivery_ui.py tests/war_room/test_open_reviews_api.py tests/war_room/test_ui_render.py -k 'team_delivery_ui or open_reviews_api or periodic_review_recheck or team_obligation_and_operator_sync or epic_close_review_ui_browser_cases'`: **40 passed, 46 deselected in 56.58s**. Focused evidence includes passive GET guards, bounded stale/malformed/oversized receipts, exact concurrent authenticated recheck, mixed local evidence separated from remote acceptance, and real browser presentation. Full real-Git writer-to-closure, integrated model rendering, Code navigation/Level up, deep links, pinned source and warm render measurements remain Task E; Task F must repair the already assigned recovery-inquiry liveness gap and rerun affected acceptance. No new scope or amendment decision is needed. Epic retains the acknowledged root activation/read-resolution correction. Feature architecture publication and acceptance are not yet established.

### Integration evidence (Task E)

Merged `task_063_002_005` at `a65d46dc72c6c86c333eab1dc8d5ad3a7bef7477`. Reviewed the committed [acceptance report](../../task_artifacts/task_063_002_005_acceptance.md), actual lifecycle/owner journey tests, and Workspace receipt writer/validator and reader routes. `git diff --check a65d46dc^1 a65d46dc` passed. The test-only diff changes no production architecture; the report reconciles Root, Package, Board, Workspace, Boss, Watchdog, Epic, Feature, Task and War Room designs and all assigned view keys. Existing context/container boundaries and component relationships remain valid. Native Code source-contract verification includes rejected stale symbols and incorrect component ownership; actual pinned-model browser traversal passed (team-delivery: 146.60s, cold 80.10s, warm 62.42s), covering Context → Containers → Components → Code, Level up, deep-link reload and pinned source. One bounded render operation/attempt and zero additional warm attempts; timings are measured, not promised. The report records its isolated revisions and exact command paths; final changed Code views still require verification after the fixes. Real Git journeys establish grandfathered-policy closure and historical unknown/mixed refusal with preservation across repeated attempts and explicit reconciliation. Both tiers' normal metered owner dispatch and independent exact-receipt postcheck are exercised. At Feature checkout `d5d5a0b2`, `/opt/conda/bin/python3.12 -m pytest -q tests/lifecycle/test_operator_trunk_closure_journey.py tests/watchdog/test_team_delivery_receipt_journey.py tests/workspace/test_c4_source.py` independently returned **22 passed, 1 xfailed in 34.17s** (the known current-reconciliation-writer failure). Task F retains the competing-input gap.

**Additional release-blocking gap:** The current-policy journey reproduces a valid reconciliation receipt write through `cascade/workspace/reconciliation.py::record_reconciliation_receipt` → `ReconciliationReceiptStore`, which defaults to the tracked legacy `architecture/reconciliation-receipts.json` in the target checkout. The fixture's missing legacy file becomes untracked; the actual closeout path correctly preserves it, retains exact remote acceptance and refuses local sync. The test labels this precise failure as expected; neither policy-zero success nor an expected failure establishes current-policy acceptance. The tracked repository legacy file and historical inventory's pinned Git read are distinct from mutable runtime receipts. Under accepted amd_002 this is a writer-ownership correction within existing scope, not authorization to delete/commit/ignore unproved local work, bypass current architecture policy or infer provenance. Assign Task G after F (both affect the existing Workspace design and native Code view) to correct the receipt writer and all live readers, retain safe committed-baseline/restart and historical replay semantics, and turn the current-policy case into a passing positive real-Git journey without shell reconciliation. Retain the mixed refusal, all acceptance/CI/architecture/board/sync/retirement fences and the original team-delivery proof. The owning Workspace design, `cascade-workspace-code` (receipt store/writer/current validator and existing Watchdog postcheck relationship), source contract, actual pinned-source/Level up navigation and restart flow require explicit reconciliation. Root activation correction remains assigned to Epic. Architecture publication and Feature sign-off remain withheld until F and G deliver and impacted acceptance passes.

### Integration evidence (Task F)

Merged `task_063_002_006` at `527e80e5e2e5e6191535f47f1fc9f1014773520b`. Reviewed the [Task F closeout](../../task_artifacts/task_063_002_006_closeout.md), `cascade/watchdog/DESIGN.md`, `cascade/workspace/DESIGN.md`, their package/team and budget interfaces and the committed model/source diff. The corrective path retains the full cursor, original action/investigation and finite budget; after independently checking the original receipt and handoff ranges, a still-owed, unchanged, unspent inquiry is re-admitted using identical queue evidence. Unread, live or unanswered work joins existing delivery; a changed or unavailable generation refuses, ordinary restoration needs no paid inquiry, and a settled unproved investigation exhausts its original allowance. Restoration remains distinct from delivery acceptance. Both Epic and Feature production queue tests exercise ordinary input, temporary wait, checkpoint restart, exact byte evidence, deduplication, original budget and physical provider counts, followed by independent proof or exhaustion. At Feature checkout `94ed3e83e408168d94cd768d19e88e6d4118db9c`, `/opt/conda/bin/python3.12 -m pytest -q tests/watchdog/test_team_delivery_check.py tests/watchdog/test_team_delivery_receipt_journey.py tests/workspace/test_c4_source.py` independently passed **33 tests in 46.88s**. `git diff --check 527e80e5^1 527e80e5` passed.

Architecture impact: context/landscape participants, container/store boundaries and supervisor/team component ownership remain unchanged; Watchdog uses its existing action ledger, Workspace its serialized graph writer and SQLite cursor, and Epic/Feature roles their existing Task budget and Agent adapter. Existing native `cascade-watchdog-code` and `cascade-workspace-code` descriptions/queue-fence relationship now reflect `reconcile_owner_delivery`, `filter_team_delivery_events` and `record_team_delivery_restoration`; existing source paths, declarations, semantic IDs, view membership and contract remain valid. The owning designs cover normal, defer/recheck, restart and refusal flow without delivery chronology; the browser regression adds a pinned-source visit to the filter Code node. Source-contract verification passed in the independent run. Task F resolves the competing-input gap from Task C. The final browser traversal and current-policy receipt writer-to-clean-trunk closure remain required at the final integrated revision (Task G); Task E’s expected failure is not waived. Feature sign-off and architecture publication remain pending Task G delivery and verification. Root §9.4 remains Epic-owned as acknowledged.

## Decision log

- `dec_001` · 2026-12-11 · Feature Lead · **Data structures / API contracts**
  Chose Reuse the existing periodic CheckObservation/CheckRequest, owner admission, checkpoint queue, finite budgets and independent postcheck; separate obligation restoration from accepted delivery. Correct misplaced writes at source and retain exact trunk sync proof..
  Rationale: A second adapter exercises the common contract. System ownership needs exact operation/commit/file provenance, not path heuristics; preservation and existing review/CI gates take priority over automatic reconciliation of ambiguous legacy work.
  Honors: epic_063 criteria 6–9; REQ-ROOT-CHECK-001, DEC-ROOT-CHECK-001, REQ-ROOT-CHECK-002.

- `dec_002` · 2026-12-11 · Feature Lead · **Risks & upward questions**
  Chose Do not infer positive system ownership for existing local-only commits or dirty files from lifecycle paths, author, message, or architecture baseline migration evidence; retain the preflight refusal and independent closure gates. Request a narrow Epic acceptance clarification for the corrected-writer system-only journey and the unproved historical mixed-drift reproduction before Feature sign-off..
  Rationale: Task 001's committed writer routing (598bf3f8) removes automated product-trunk lifecycle writes and relocates mutable architecture state. Task 002's candidate a0de4918 records bounded exact heads/path/status and a safe sync fence, but its ownership enum is none/unknown; its source/migration evidence is not an exact producing receipt for pre-existing local commits or dirty bytes. Worktree and Boss/Workspace/Package designs agree on that limitation. An unproved local commit must never be incorporated into an Epic review to manufacture successful closure. The positive acceptance journey must exercise actual corrected writers, not fabricate provenance. The existing Epic acceptance wording includes positive legacy-drift classification, so it needs explicit parent disposition; no completion claim or relaxation of review, CI, board, architecture, retirement or local synchronization proof.
  Honors: epic_063 criteria 7–9; REQ-ROOT-CHECK-002; dec_001; preservation and existing approval boundaries.

- `dec_003` · 2026-12-11 · Feature Lead · **API contracts / Task E acceptance clarification**
  Chose Adopt accepted amd_002 at c7c2157d: positive system-only acceptance uses the actual corrected writers and clean operator trunk, and historical local commits/dirty bytes without exact producing-operation receipts are unknown/mixed and preserved pending explicit operator reconciliation. Keep the post-retirement independent trunk/board fence and all existing release gates..
  Rationale: The merged Task B implementation at f3ced55b has none/unknown inspection ownership and bounded evidence, exact sync, and a separate finalization guard; the approved clarification removes the unsupported obligation to fabricate or recognize synthetic system-owned legacy trunk drift. Focused closeout and review-state tests passed 41/41; integrated acceptance remains Task E.
  Honors: epic_063 criteria 8–9 including accepted amd_002; REQ-ROOT-CHECK-002, DEC-ROOT-CHECK-001; dec_001 and dec_002..

- `dec_004` · 2026-12-11 · Feature Lead · **Task breakdown / Integration evidence (Task C)**
  Chose Mint bounded fixer task_063_002_006 after independent acceptance task_063_002_005 to preserve an admitted still-owed team inquiry through competing ordinary input, passive waits and restart, with the original claim and finite budget. Task E retains its independent acceptance and reports the assigned gap; the Feature cannot sign off until F restores and reruns affected proof..
  Rationale: Both Epic and Feature reproduced the same actionable generation after an ordinary batch consumed the recovery inquiry, with no newly queued bytes and no metered provider operations. Full-batch cursor advancement and existing investigation dedup can strand the original obligation; 50 focused tests passed but do not cover that race. The correction belongs to a Task, not the planning checkout; no new scheduler, authority, dependency or broader Epic contract change.
  Honors: epic_063 criteria 6–9; DEC-ROOT-CHECK-001; REQ-ROOT-CHECK-001; dec_001; existing independent acceptance, operator preservation and finite-budget gates..

- `dec_005` · 2026-12-11 · Feature Lead · **Integration evidence (Task E) / Task breakdown**
  Chose Add task_063_002_007 after Task F to correct the live reconciliation receipt writer destination and prove the current-policy system-only closure journey. Do not accept the known expected failure as successful delivery..
  Rationale: Task E's independent real-Git reproduction and the committed reconciliation.py default establish a second mutable architecture writer in operator trunk. A valid current-policy receipt produces untracked architecture bytes in the fixture, and closeout correctly refuses local sync. Move authorized persistence at its source, preserve committed baseline/historical and uncertain local bytes, and retain all exact review, CI, reconciliation, board, sync and retirement gates. This is within the approved corrected-writer journey of amd_002; no authorization to relabel historical drift or relax policy. Serial delivery avoids conflicting writes to Workspace design and Code source.
  Honors: epic_063 criteria 6–9, accepted amd_002; REQ-ROOT-CHECK-002, DEC-ROOT-CHECK-001, dec_001 and dec_003; original receipt validation and operator preservation..

## Closeout

Completed child work: `task_063_002_001` (Correct lifecycle and architecture evidence writer ownership and preserve exact provenance), `task_063_002_002` (Preflight product trunk ownership and fence verified Epic closure), `task_063_002_003` (Observe and independently verify unfinished team delivery through common check admission), `task_063_002_004` (Expose stored team obligations and separate trunk synchronization status in War Room), `task_063_002_005` (Prove isolated system-only and mixed-owner closure journeys and integrated C4 navigation), `task_063_002_006` (Preserve admitted team-delivery inquiry across competing ordinary queue input), `task_063_002_007` (Keep mutable reconciliation receipts off operator trunk and prove current-policy Epic closure).
