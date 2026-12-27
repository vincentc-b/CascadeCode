---
id: feat_066_004
title: Converge concurrent Epic bases after accepted merges
tier: feature
status: active
parent: epic_066
children:
- task_066_004_001
- task_066_004_002
- task_066_004_003
depends_on:
- feat_066_001
- feat_066_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: b5cb6fbc6de91e3d48b6f05dc6a823354833bb0a
created: '2026-12-25'
updated: '2026-12-26'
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
- Scope boundary: Use the shared mock forge journey with Epic 070's accepted review route. Keep War Room presentation unchanged unless scenario evidence requires a user-facing blocked-state change; any such change needs UI adapter assignment and an independent rendered verification Task before implementation.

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
| Supplementary behavior | Three owning designs above | Record normal, conflict and restart flows, retained state and exact evidence gates against implemented source. |

The existing [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl) and [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) are the C4 source. Tasks must reconcile their code views, declaration kinds and `cascade.sourcePath` / `cascade.sourceSymbol` with implemented symbols; validate the source contract and local render, then test context → container → component → Code, Level up, deep link and pinned source navigation. A model level may stay unchanged only with a diff-specific reason in closeout.

## Task breakdown
- task_066_004_003
- task_066_004_002
- task_066_004_001

1. Workspace base and preservation: use real Git scenarios for the two-Epic case, active child and operator byte layers; implement only required Workspace reconciliation changes. Own Workspace design and native Code view.
2. Watchdog and Boss acceptance: connect passive observation, single retry and exact accepted-review / later-target gates to the Workspace result; own Watchdog and Boss designs and native Code views.
3. Independent shared journey verification: run the Epic 070 mock path and inspect normal, conflict, owner repair, restart and later trunk advance against the delivered candidate; report findings for owner repair rather than editing implementation.

Sequence 1 → 2 → 3. The third Task verifies the delivered revision. No War Room implementation Task is planned because current scope does not require presentation changes.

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
## Closeout

Completed child work: `task_066_004_001` (Workspace base reconciliation), `task_066_004_002` (Watchdog and Boss acceptance), and `task_066_004_003` (independent mock journey). The integrated candidate is `779603337c7209adca73f3e1b58e3c5d77f03c34`.

The shared fixture at `tests/lifecycle/test_operator_trunk_closure_journey.py` exercises managed acceptance with a live peer Epic and Feature, a clean peer base update, a real `api.py` conflict, persisted owner recovery, one successful retry, an idempotent repeated retry, and preservation of the active child's untracked file. Task 003 reported its candidate and these cases to Epic 066 for the Epic 070 handoff.

Design review covered `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/boss/DESIGN.md`, and the model, views and source contract under `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`. The Workspace design and native Code view now link `_inspect_epic_advance` to the branch updater; Watchdog and Boss Code descriptions and owning designs match the changed observation and acceptance gates. The landscape, context, container and supervisor component views still describe the same actors, runtime/data boundaries and collaborators because the diff adds no new boundary. Source symbols and normal, refusal and restart paths were checked against the merged source. No further design edit is indicated by that static review.

Local checks at integrated candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`: `validate_c4_workspace` passed for 27 views; `git diff --check d06f17145..HEAD` passed; and `python3.12 -m pytest -q tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache` passed (1 test in 129.22 seconds). The render check verified the authored context, container, component and Code coverage, source declarations and kinds, pinned artifacts, and warm cache. Static source trace covered the clean lifecycle-only Epic base update, product or merge conflict refusal, saved owner action and retry, Watchdog passive wait across restart, and Boss accepted-review recheck after target movement. `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, and `cascade/boss/DESIGN.md` need no further edit: the package boundary, current local flows and evidence gates agree with the merged source, and all added Code symbols and links are represented. A broader focused regression invocation was stopped after 22 passing tests in 266.43 seconds; it is not a completed suite result. The architecture browser invocation was stopped during its first Playwright case after 179.01 seconds with no completed test, so interactive Explore, Level up, deep-link and pinned-source navigation are not verified by this turn.

Remaining independent evidence at candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`: simultaneous branch retries with one continuation; independent model-call, review and write counts; a peer-specific persisted and War Room blocker with reason, owner and next prerequisite; and a material interface change without a textual conflict. Task 003 reported these to Epic 066, which recorded the handoff in `dec_003` for Epic 070 coordination before delivery sign-off. These gaps and the incomplete browser check remain explicit; the child completion records alone do not resolve them.

## Scoped independent recheck request

Epic 066 requested a bounded independent recheck against `779603337c7209adca73f3e1b58e3c5d77f03c34` using `tests/lifecycle/test_operator_trunk_closure_journey.py`. The verifier must record exact commands, candidate, results and evidence for the four acceptance observations above, plus local C4 render and the interactive context → container → component → Code, Level up, deep-link restoration and pinned-source actions. Reconcile `cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, `cascade/boss/DESIGN.md` and the package/root design with the final diff, source links and normal plus failure/restart trace. Route any product finding to its implementation owner and recheck the corrected candidate independently. Keep any uncompleted check explicit with its blocker and owner.

A new independent verification Task was attempted after Task 003, but `mint_task` refused because the authoritative Feature status is `backlog`. Epic 066 owns the lifecycle correction or admitted repair route before Feature dispatch can resume. Delivery sign-off remains pending this evidence.
