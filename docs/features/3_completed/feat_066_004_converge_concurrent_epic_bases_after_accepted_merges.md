---
id: feat_066_004
title: Converge concurrent Epic bases after accepted merges
tier: feature
status: completed
parent: epic_066
children:
- task_066_004_001
- task_066_004_002
- task_066_004_003
- task_066_004_004
- task_066_004_005
- task_066_004_006
depends_on:
- feat_066_001
- feat_066_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: b5cb6fbc6de91e3d48b6f05dc6a823354833bb0a
created: '2026-12-25'
updated: '2026-12-27'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
approved_at: '2026-12-25T23:36:25.722020+00:00'
---
# Converge concurrent Epic bases after accepted merges

## Parent Epic

epic_066

## Scope

Scope: coordinate the shared mock journey with Epic 070. Land one Epic through verified managed review while another has active descendant work; reconcile harmless base movement, material changes and a later trunk advance. Preserve accepted work, active writers, staged, unstaged and untracked operator bytes. Route genuine conflicts to the owning team and resume supported clean or owner-repaired paths exactly once. Architecture: reconcile cascade-workspace-code, cascade-watchdog-code and cascade-boss-code with exact symbols and owning designs. If War Room blocked-state presentation changes, assign the scoped UI adapter and independent rendered verification Task.

## Data structures

Retain the existing `BranchSyncInspection` and `BranchSyncUpdateResult` in [Workspace](../../../cascade/workspace/branch_synchronization.py) for source, target, refusal kind, affected IDs and owner action. Use the existing registered checkout and review records as authority; a changed base requires fresh head, physical board and owner evidence. Keep `OperatorTrunkInspection`, `OperatorTrunkSyncResult` and the Epic review snapshot as separate receipts for operator bytes, accepted merge, target and exact CI. No new durable receipt is planned unless the journey exposes an identity that existing records cannot preserve.

## API contracts

- Workspace: `inspect_branch_synchronization` and `_update_integration_branch` identify the Epic's configured trunk base. `reconcile_managed_stack` remains the selected Feature predecessor path. A clean, idle registered checkout may accept a freshly proven lifecycle advance; product or ambiguous conflict returns typed refusal with affected owner, preserved heads and retry prerequisite. Never repair a missing checkout as a side effect of conflict proof.
- Watchdog: `reconcile_team_delivery` / `_observe` classify a live graph writer, dirty checkout, changed unpublished base and pending accepted-review proof as passive waits. Reobserve the current generation before any eligible retry; repeated sweeps must not enqueue duplicate owner work.
- Boss: `_merged_epic_review_landed` and `_current_accepted_epic_review` bind the original managed review, exact accepted merge, green merge-SHA CI, fetched target, physical board and operator-trunk synchronization before verified closure. A later target advance requires fresh evidence, without replacing accepted work or operator bytes.
- War Room blocked-state contract: The board's published recovery-progress primary must expose the affected peer Epic's safe reason, owning team and next integration prerequisite when a material product base update awaits owner decision. Preserve the existing immutable-progress read boundary and recovery authority; the visible peer row must agree with the persisted action and clear or advance after verified owner repair.
- Scope boundary: Use the shared mock forge journey with Epic 070's accepted review route. The observed peer-row gap requires the conditional War Room correction and independent rendered verification under the approved Scope.

## Logic flow

```mermaid
flowchart TD
    A[Observe two Epic owners and active descendants] --> B{Registered checkout and writer state}
    B -->|Live or dirty| H[Preserve bytes and wait for owner]
    B -->|Clean idle| C{Fresh base and review identities}
    C -->|Harmless lifecycle movement| D[Prove exact candidate and reconcile once]
    C -->|Material or ambiguous change| E[Return owner and conflict evidence]
    D --> F[Accept one Epic through original managed review]
    F --> G{Exact merge CI board and operator trunk proof}
    G -->|Target advances or evidence changes| I[Reobserve current target and retry gate]
    I --> G
    G -->|Verified| J[Resume supported clean or owner-repaired path once]
    E -->|Owner repairs| C
```

## Architecture and verification

Diagram impact inventory:

| Level / view | Owner and source anchors | Plan and verification |
|---|---|---|
| `cascade-landscape`, `cascade-context` | [Root design](../../../cascade/DESIGN.md) | No new people, external systems or responsibility boundaries; inspect existing route from operator and forge to Cascade. |
| `cascade-containers` | [Root design](../../../cascade/DESIGN.md) | No new runtime or persistence boundary; verify shared local service and Git/forge relations remain accurate. |
| `cascade-supervisor-components` | [Root design](../../../cascade/DESIGN.md) | Existing Workspace, Watchdog and Boss collaborators remain owners. Check their interface edges after the journey. |
| `cascade-workspace-code` | [Workspace design](../../../cascade/workspace/DESIGN.md); `_update_integration_branch`, `reconcile_managed_stack`, `merge_exact_lifecycle_candidate`, `inspect_operator_trunk`, `synchronize_operator_trunk` | Workspace Task updates exact native symbols/edges if behavior changes, validates source links and normal/refusal navigation. |
| `cascade-watchdog-code` | [Watchdog design](../../../cascade/watchdog/DESIGN.md); `_observe`, `reconcile_team_delivery` | Coordination Task updates native nodes/edges for any new observation or retry path and verifies one live-writer passive wait and one eligible resume. |
| `cascade-boss-code` | [Boss design](../../../cascade/boss/DESIGN.md); `_merged_epic_review_landed`, `_current_accepted_epic_review` | Coordination Task updates native nodes/edges for accepted-merge or target recheck changes and verifies closeout on a later target advance. |
| `cascade-war-room-components`, `cascade-war-room-http-code`, `cascade-dashboard-code` | [War Room design](../../../cascade/war_room/DESIGN.md); `board_view_from_index`, `read_recovery_progress_many`, `board_recovery_projection`, dashboard recovery panel | Correction Task identifies the publication or projection gap, updates exact native Code links if symbols or ownership change, and verifies peer-specific reason, owner and prerequisite in API and rendered board after refresh/restart. Independent UI Task checks the corrected candidate. |
| Supplementary behavior | Workspace, Watchdog, Boss and War Room owning designs | Record normal, conflict and restart flows, retained state and exact evidence gates against implemented source. |

The existing [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl) and [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) are the C4 source. Tasks must reconcile their code views, declaration kinds and `cascade.sourcePath` / `cascade.sourceSymbol` with implemented symbols; validate the source contract and local render, then test context → container → component → Code, Level up, deep link and pinned source navigation. A model level may stay unchanged only with a diff-specific reason in closeout.

## Task breakdown
- task_066_004_006
- task_066_004_005
- task_066_004_004
- task_066_004_003
- task_066_004_002
- task_066_004_001

1. Workspace base and preservation: use real Git scenarios for the two-Epic case, active child and operator byte layers; implement only required Workspace reconciliation changes. Own Workspace design and native Code view.
2. Watchdog and Boss acceptance: connect passive observation, single retry and exact accepted-review / later-target gates to the Workspace result; own Watchdog and Boss designs and native Code views.
3. Independent shared journey verification: run the Epic 070 mock path and inspect normal, conflict, owner repair, restart and later trunk advance against the delivered candidate; report findings for owner repair rather than editing implementation.

Sequence 1 → 2 → 3. The third Task verifies the delivered revision. The independent recheck found a material War Room peer-row gap at candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`. After Task 004 records its evidence, `task_066_004_005` owns the recovery-progress publication/projection and existing War Room presentation; `task_066_004_006` independently verifies the delivered correction. Task 005 depends on Task 004, and Task 006 depends on Task 005. Both UI Tasks receive `skills/ui-design/SKILL.md` in persisted Task metadata. The correction must preserve established Operate-mode layout and controls, show the peer reason, owner and next prerequisite on its board row, and cover active, blocked, repaired and refreshed states at representative desktop and narrow viewports with keyboard/focus checks. The verifier records API and rendered evidence on the exact corrected SHA. Scope and acceptance of the concurrent Epic journey remain unchanged.

## Risks & upward questions

Epic 070 owns the shared mock fixture and its review route; coordinate its current candidate before binding journey evidence. A live writer or dirty registered checkout is a preservation gate, not an invitation to force a merge. Material product changes, missing authority, unknown forge evidence and an unproved operator checkout remain owner-scoped blockers. Dependency software is already verified; the package review projection is incomplete and is separate from the current planning gates.

## Decision log

None yet.

- `dec_001` · 2026-12-26 · Feature Architect · **Architecture and verification**
  Chose Keep the current C4 diagrams for the planning proposal; require each implementation Task to reconcile affected Code views against its final diff..
  Rationale: Reviewed cascade/DESIGN.md, cascade/workspace/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md, the committed Workspace design edit d06f17145, the C4 model/views and the current source. The added Workspace flow describes existing _update_integration_branch, _preserve_live_epic and registered-checkout state; the existing Workspace, Watchdog and Boss code views already identify the planned entry points. Landscape/context actors, containers and persistence, and supervisor component responsibilities do not change in this proposal. validate_c4_workspace passed on the local source contract. Source links and normal/conflict/retry paths were checked statically; local rendering and interactive navigation remain for implementation verification. No design gap identified before implementation.
  Honors: Approved Scope; Workspace branch preservation and exact review closeout contracts; diagram-impact inventory.

- `dec_002` · 2026-12-26 · Feature Architect · **Scoped independent recheck request**
  Chose Hold Feature sign-off and route a bounded independent recheck of candidate 779603337c7209adca73f3e1b58e3c5d77f03c34 through the Feature workflow once its lifecycle status permits dispatch..
  Rationale: Task 003 completed without observations for simultaneous branch retries, independent model-call/review/write counts, peer-specific persisted and War Room blocker details, material interface change without textual conflict, or completed interactive C4 navigation. mint_task refused the new verification Task because the Feature is backlog despite merged children.
  Honors: Approved Scope and existing acceptance criteria; Epic 066 dec_003 and dec_004; independent Task verification boundary..

- `dec_005` · 2026-12-26 · Feature Lead · **Scoped War Room correction**
  Chose Hold Feature sign-off on candidate 779603337c7209adca73f3e1b58e3c5d77f03c34; route the peer recovery-progress/War Room projection gap to a scoped implementation Task and require separate independent UI verification on the corrected revision..
  Rationale: Task 004 reported a managed, cleanly mergeable product-base change that durably yields epic_002:integration_branch_update awaiting_owner_decision with product_divergence and owner_action, while GET /api/board shows epic_002 recovery_incident null. The active board derives that field from published immutable recovery progress. The correction must trace the publication/projection boundary, preserve accepted branch heads and operator bytes, and expose the affected peer's reason, owner and next prerequisite before owner repair and a single continuation. The approved Scope expressly includes conditional War Room presentation work and independent rendered verification.
  Honors: Approved Scope and acceptance criteria; Task 004 independent finding; Epic 066 dec_005 and dec_009; War Room immutable recovery-progress contract..

- `dec_010` · 2026-12-26 · Feature Architect · **Architecture and verification**
  Chose Keep the current C4 views for the scoped peer War Room correction proposal; require Task 005 to reconcile the recovery publication and board Code nodes with its implemented boundary, and Task 006 to verify the corrected candidate independently..
  Rationale: Reviewed the current Feature plan and the diff since f648d0658, cascade/DESIGN.md, cascade/workspace/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/boss/DESIGN.md, cascade/recovery_progress/DESIGN.md and cascade/war_room/DESIGN.md, plus the pinned model, views and source anchors. The current change is planning records only. Landscape/context actors and forge responsibility, container runtime and Git/immutable-page persistence, and supervisor/War Room component ownership are unchanged. Native Workspace, Watchdog, Boss, War Room HTTP and Dashboard Code views already identify the relevant source boundaries; Task 005 must update exact nodes if its correction changes symbols or relationships. The existing War Room design states that blocked recovery entries carry owner and prerequisite and derive the board summary from published progress, so no planning DESIGN.md edit is needed. validate_c4_workspace passed 27 views and git diff --check passed. The prior pinned local render passed; interactive context-to-Code, Level up, deep-link and pinned-source navigation, rendered peer states, restart, and independent concurrent retry/call counts remain Task 004/006 evidence. Feature sign-off stays held.
  Honors: Approved Scope and acceptance criteria; existing immutable recovery-progress read boundary; Task 005 implementation ownership and Task 006 independent verification..

- `dec_011` · 2026-12-26 · Feature Architect · **Architecture and verification**
  Chose Accept the merged Task 005 producer and War Room design reconciliation without a C4 model edit; keep Feature sign-off pending Task 006's independent rendered and restart evidence..
  Rationale: Reviewed integrated correction d100f458b9621fb4c734e002f552528b482898ec against cascade/DESIGN.md, cascade/recovery_progress/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/war_room/DESIGN.md, publisher.py, the immutable War Room reader and serializer, war_room.js, and the pinned model/Code views. The diff changes the producer's safe classification, queued replay and original-receipt refresh; it adds current source-linked flow prose in the producer and War Room designs. Landscape/context actors, local supervisor/container and immutable-page storage boundaries, and supervisor/War Room component ownership remain unchanged. Existing cascade-watchdog-code nodes for publish_committed_transition and drain_recovery_progress and cascade-dashboard-code nodes for board_view_from_index/board_recovery_projection still link to real declarations and describe the affected entry boundaries; helper changes do not warrant a separate Code node. The normal receipt-to-peer-row, missing/stale publication, owner wait, numbered retry, and restart replay paths agree statically with source. validate_c4_workspace passed 27 views and git diff --check passed. No new local render or interactive navigation was run in this review; Task 006 owns exact corrected-candidate render, Explore, Level up, deep-link, pinned-source, and independent persisted/API/rendered peer-row checks after refresh and restart.
  Honors: Approved Feature Scope and acceptance criteria; recovery progress immutable read boundary; Task 005 implementation ownership and Task 006 independent verification..

- `dec_012` · 2026-12-26 · Feature Lead · **Closeout**
  Chose Hold Feature sign-off on Task 006's reported corrected-candidate verification while literal merged-source provenance and approved UI adapter inputs remain open..
  Rationale: Task 006 independently reports passing persisted peer action, GET /api/board and rendered epic_002 row at 390 and 1440 after HTTP restart and owner repair, with one continuation and zero duplicate model calls, reviews or monitored Git writes. Its managed-stack C4 browser fixture navigates through Watchdog but opens a synthetic source commit, so literal d100f458b9621fb4c734e002f552528b482898ec source opening is unverified. The assigned UI adapter's approved Impeccable 4.13.16 archive and 0.1.51 engine are unavailable in the declared dependency environment. The receipt is on active Task 006 and awaits supervised merge and architecture-owner provenance review; the Epic dependency owner must disposition the UI input gap.
  Honors: Approved Feature Scope and acceptance criteria; Task 006 independent receipt; existing architecture and UI verification gates..

- `dec_013` · 2026-12-26 · Feature Architect · **Architecture and verification**
  Chose Accept literal corrected-merge Watchdog Code navigation at d100f458b9621fb4c734e002f552528b482898ec without a new _upsert Code node; hold Feature sign-off for Task 006 merge and the Epic dependency owner's UI input disposition..
  Rationale: In an isolated detached clone at the exact merge SHA, the admitted War Room browser rendered the 27-view architecture, showed the SHA in provenance, navigated context to containers to supervisor components to Watchdog Code, restored the selected drain_recovery_progress node after reload, opened its pinned declaration and returned by Level up. The native Watchdog Code view names publish_committed_transition and drain_recovery_progress as the retry/replay entry points; cascade/recovery_progress/DESIGN.md directly links _upsert and describes original-wait refresh across generation rotation. A private helper node would repeat the entry path without clarifying a separate boundary. The Task 006 receipt reports persisted/API/rendered peer evidence, but its supervised merge and the approved Impeccable input disposition remain outstanding.
  Honors: Approved Feature Scope and acceptance criteria; Task 005 corrected merge; Task 006 independent receipt; source-linked C4 and design contract..

- `dec_014` · 2026-12-26 · Feature Architect · **Closeout**
  Chose Accept Task 006's supervised independent receipt and present the completed Feature for normal Epic 066 integration review..
  Rationale: All six Tasks are canonically completed. The integrated Task 006 receipt pins corrected product merge d100f458b9621fb4c734e002f552528b482898ec and supervised verification merge df9ceef63e42e3cb5d4bcda624c3c926e2a2c811. Persisted peer action, API, rendered War Room, HTTP restart, owner repair, simultaneous retry counts, preserved bytes, 27-view C4 validation, pinned render and browser navigation are documented in the Feature closeout. The Feature Architect separately verified literal corrected-merge source preview. Final delivery adds only verification evidence and a completed Task record, with no further product, design or C4 change. Epic 066 dec_013 accepts scoped Chromium evidence and the mobile density finding; native Impeccable audit remains unverified. A full supervisor process reboot was not exercised.
  Honors: Approved Feature Scope and acceptance criteria; Task 004 and Task 006 independent receipts; Feature Architect source-preview receipt; Epic 066 dec_013 UI disposition..
## Closeout

Completed child work: `task_066_004_001` (Workspace base reconciliation), `task_066_004_002` (Watchdog and Boss acceptance), `task_066_004_003` (independent mock journey), and `task_066_004_004` (bounded independent recheck). The integrated candidate is `779603337c7209adca73f3e1b58e3c5d77f03c34`.

The shared fixture at `tests/lifecycle/test_operator_trunk_closure_journey.py` exercises managed acceptance with a live peer Epic and Feature, a clean peer base update, a real `api.py` conflict, persisted owner recovery, one successful retry, an idempotent repeated retry, and preservation of the active child's untracked file. Task 003 reported its candidate and these cases to Epic 066 for the Epic 070 handoff.

Design review covered `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/boss/DESIGN.md`, and the model, views and source contract under `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`. The Workspace design and native Code view now link `_inspect_epic_advance` to the branch updater; Watchdog and Boss Code descriptions and owning designs match the changed observation and acceptance gates. The landscape, context, container and supervisor component views still describe the same actors, runtime/data boundaries and collaborators because the diff adds no new boundary. Source symbols and normal, refusal and restart paths were checked against the merged source. No further design edit is indicated by that static review.

Local checks at integrated candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`: `validate_c4_workspace` passed for 27 views; `git diff --check d06f17145..HEAD` passed; and `python3.12 -m pytest -q tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache` passed (1 test in 129.22 seconds). The render check verified the authored context, container, component and Code coverage, source declarations and kinds, pinned artifacts, and warm cache. Static source trace covered the clean lifecycle-only Epic base update, product or merge conflict refusal, saved owner action and retry, Watchdog passive wait across restart, and Boss accepted-review recheck after target movement. `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, and `cascade/boss/DESIGN.md` need no further edit: the package boundary, current local flows and evidence gates agree with the merged source, and all added Code symbols and links are represented. A broader focused regression invocation was stopped after 22 passing tests in 266.43 seconds; it is not a completed suite result. The architecture browser invocation was stopped during its first Playwright case after 179.01 seconds with no completed test, so interactive Explore, Level up, deep-link and pinned-source navigation are not verified by this turn.

Task 003 left independent evidence gaps at candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`; Task 004's bounded receipt closes the simultaneous retry counts and cleanly mergeable material-change owner path, as detailed below. The peer persisted action was observed, but its War Room reason, owner and prerequisite are absent from the API projection. Full interactive C4 navigation against the candidate also remains incomplete. Task 005 corrected the peer projection, and Task 006 independently verified the rendered row, refresh/restart and navigation actions on the corrected revision. Epic 066 retains the Epic 070 fixture handoff.

## Scoped independent recheck request

Epic 066 requested a bounded independent recheck against `779603337c7209adca73f3e1b58e3c5d77f03c34` using `tests/lifecycle/test_operator_trunk_closure_journey.py`. The verifier must record exact commands, candidate, results and evidence for the four acceptance observations above, plus local C4 render and the interactive context → container → component → Code, Level up, deep-link restoration and pinned-source actions. Reconcile `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/boss/DESIGN.md` and the package/root design with the final diff, source links and normal plus failure/restart trace. Route any product finding to its implementation owner and recheck the corrected candidate independently. Keep any uncompleted check explicit with its blocker and owner.

Task 004 is completed and merged at `be824b9c27cd86f4d41a7ea08720f80fbba3ba82` against pinned candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`. Its bounded verification receipt reports `python3.12 -m pytest -q -s tests/lifecycle/test_operator_trunk_closure_journey.py -k 'material or concurrent-epics'`: 2 passed, 5 deselected, 1 warning in 14.09 seconds. The overlapping retries yielded one continuation, zero adapter model calls, zero extra review creates and zero monitored Git writes. The cleanly mergeable material change preserved peer and active-child heads, child draft, and operator staged, unstaged and untracked bytes until the owning Epic integrated the product base once. The persisted `epic_002:integration_branch_update` action remained `awaiting_owner_decision` / `product_divergence` with `epic_team epic_002` and an integration prerequisite, while `GET /api/board` returned `recovery_incident: null` and pending `evidence_missing` for that peer. That candidate did not satisfy peer War Room acceptance. Task 005 subsequently corrected the projection, and Task 006 independently verified the API, rendered UI and HTTP restart on the corrected SHA.

Task 004 also validated the 27-view C4 source contract and reported one passing pinned render and warm-cache check. Its reduced browser fixture passed context through Code, deep-link restoration, pinned source and Level up on an isolated rerun (1 passed in 203.70 seconds); a combined run had one browser refresh failure, so that run is not a complete pass. The later Task 006 receipt and exact-merge source preview cover the full Watchdog navigation path. Its static review found the package, Workspace, Watchdog and Boss designs and native Code anchors consistent with the test-only Task 004 diff; no design/model edit was needed for that merge.

Task 005 is completed and merged at `d100f458b9621fb4c734e002f552528b482898ec` (delivered correction `31290baded2b3c3621e7788dfb9b595ea3f1f12d`). The diff changes the recovery-progress publisher and focused managed journey, with source-linked updates to `cascade/recovery_progress/DESIGN.md` and `cascade/war_room/DESIGN.md`. The publisher derives a bounded public product-divergence owner wait from the matching Epic action, reclassifies a queued entry on replay, and refreshes the original wait after a numbered retry. The immutable War Room reader and rendered component are unchanged. Task 006 completed independent verification of the merged correction across persisted action, API, rendered peer row, refresh/restart, preservation and duplicate counts, and C4 navigation. Its receipt is integrated.

Task 006's integrated independent receipt at `tests/lifecycle/peer_projection_verification.md` reports corrected candidate `d100f458b9621fb4c734e002f552528b482898ec` with persisted `epic_002:integration_branch_update` evidence matching `GET /api/board` and the rendered peer row at 1440×900 and 390×900 before and after HTTP restart, refresh and supported owner repair. Its instrumented managed journey passed twice (2 passed in 149.99 seconds; material case 1 passed in 65.56 seconds). Two overlapping retries gave one continuation, zero adapter calls, zero additional review creations and zero monitored Git merge/commit/add calls; peer/child heads, draft and staged, unstaged and untracked operator bytes were preserved. The receipt reports the 27-view C4 contract, pinned render/warm cache (1 passed in 204.14 seconds), and managed-stack browser navigation through Watchdog (1 passed in 294.72 seconds). These results are integrated through supervised Task 006 delivery and summarized in the final Feature review below.

The Feature architecture owner opened the literal corrected merge in an isolated detached clone at `d100f458b9621fb4c734e002f552528b482898ec`. The admitted War Room browser rendered its session-target snapshot with that exact SHA in provenance. Context → Cascade containers → supervisor components → Watchdog Code reached `drain_recovery_progress`; its selected deep link survived reload, Open pinned source displayed `def drain_recovery_progress` from the pinned merge, and Level up returned to supervisor components. The native Watchdog Code view already names the publish and replay entry points that call `_upsert`; the recovery-progress design links `_upsert` and traces its original-wait refresh after a numbered retry. A separate private-helper Code node would duplicate that entry-level path, so the model and owning designs need no further edit for this correction. Epic 066 decision `dec_013` accepts the scoped independent Chromium observations and the low-severity mobile density finding. The approved Impeccable 4.13.16 archive and 0.1.51 engine remain unavailable, so the native audit is unverified; no acquisition or setup is authorized. Task 006 reports a low severity mobile density issue in `static/war_room.js`: revision metadata precedes the prerequisite, which remains scrollable; it accepted this for the scoped review. A full supervisor restart was not exercised; the receipt covers HTTP server restart and reload. The earlier hold in decision `dec_012` was closed by the exact source-preview receipt, supervised Task 006 merge and Epic 066's UI disposition.

Exact corrected-merge pinned-source receipt: In an isolated clean detached clone of the target repository, the War Room session-target snapshot reported code and documentation revision `d100f458b9621fb4c734e002f552528b482898ec` and code repository `repository-f90660649784fd7ff9bd70f6`. From `cascade-context` the browser opened `cascade-containers`, `cascade-supervisor-components`, then `cascade-watchdog-code`; selection of `element.code.watchdog.progress-drain` survived a deep-link reload. Open pinned source requested `/api/architecture/resources/architecture-snapshot-6de73c13e567b0c362f1442d4834374a7b623a735a991729949c202395d65550/f44f5749bf962b6314e0c54e328f1d4909e7d21af89b0e4c8c1a8a73890bbc4f` and returned HTTP 200. The preview provenance named that repository, full revision, `cascade/recovery_progress/publisher.py` and `drain_recovery_progress`; its bytes matched `git show d100f458b9621fb4c734e002f552528b482898ec:cascade/recovery_progress/publisher.py` exactly (SHA-256 `95cd7c743e9a8e2b17216ae8fb9167d1a5f4635494491a280bd58d12d6b8ee61`) and contained the `def drain_recovery_progress` declaration. Level up returned to supervisor components. This closes the literal corrected-merge source-preview gap. Task 006 is completed and its independent receipt is integrated through supervised merge `df9ceef63e42e3cb5d4bcda624c3c926e2a2c811`. Epic decision `dec_013` accepts scoped Chromium evidence; the native Impeccable audit remains unverified.


## Final integrated Feature review

All six child Tasks are canonically completed. Task 006's supervised merge `df9ceef63e42e3cb5d4bcda624c3c926e2a2c811` contains `tests/lifecycle/peer_projection_verification.md`; the current Feature tree has the same delivered content and the completed Task record. The receipt independently pins Task 005's corrected product merge `d100f458b9621fb4c734e002f552528b482898ec`. Its material journey observed the persisted peer action, immutable `GET /api/board` primary and rendered `epic_002` row at 1440×900 and 390×900 after reload and HTTP restart. The blocked row states `product_divergence`, owner `epic_002` and the product-base integration prerequisite. Supported owner repair advanced to `verification_pending`; two overlapping retries produced one continuation, zero adapter calls, zero extra review creations and zero monitored Git merge/commit/add calls while peer and child heads, draft and operator staged, unstaged and untracked bytes were preserved. The instrumented journey passed 2 focused cases in 149.99 seconds and the material case in 65.56 seconds. The source contract validated 27 views; pinned render and warm cache passed in 204.14 seconds; the managed-stack browser navigation passed in 294.72 seconds. The Feature Architect separately verified the literal corrected merge in the admitted browser, including Context through Watchdog Code, restored deep link, HTTP 200 pinned source whose bytes match `git show`, and Level up; the exact provenance is recorded above.

Final diff review: compared the delivered Task 006 tree with its supervisor merge and current Feature tree. The Task 006 merge adds only the verification receipt; the current tree also records Task 006 as completed. No product, DESIGN.md or C4 source changed in this final delivery. Reviewed `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/boss/DESIGN.md`, `cascade/recovery_progress/DESIGN.md`, `cascade/war_room/DESIGN.md` and the existing landscape/context, containers, supervisor/War Room components, and native Workspace/Watchdog/Boss/Dashboard Code links against the accepted implementation. Existing actors, local runtime, Git and immutable-page stores, component responsibilities and source-linked entry points still describe the normal receipt-to-peer-row, missing publication, owner wait, retry and HTTP restart flows. The focused Task 006 diff requires no design or model change. `git diff --check 3093b67b..HEAD` passed and local `validate_c4_workspace` returned 27 views. The accepted limitations are the low-severity mobile density issue and unverified native Impeccable audit under Epic 066 `dec_013`; the test covered HTTP restart and reload, not a full supervisor process reboot. Feature delivery is ready for Epic 066's normal integration review.
