---
id: feat_062_003
title: Expose MR recovery and prove two-tier regression end to end
tier: feature
status: completed
parent: epic_062
children:
- task_062_003_001
- task_062_003_002
depends_on:
- feat_062_001
- feat_062_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: fbecf3aa16e6f45486fbb9004b2be8ffb7b7c373
created: '2026-12-08'
updated: '2026-12-09'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
approved_at: '2026-12-08T23:44:00.043028+00:00'
---
# Expose MR recovery and prove two-tier regression end to end

## Parent Epic

epic_062

## Scope

Expose the persisted original MR and accountable Feature/Epic across War Room board, room, and open-review reads. Show the source/target route and observed heads, typed conflict or passive wait, action generation, admission/execution/verification, and the next prerequisite. Keep operator-local post-merge trunk synchronization separate from forge merge and merge-SHA CI. GET and refresh remain read-only. Preserve CI/feedback repair and existing approval, publication, and closeout gates.

Prove both Feature-to-Epic and Epic-to-trunk recovery with isolated real Git repositories, scripted GitHub/GitLab transport, and actual owner admission and queue delivery. The suite covers semantic conflict, guarded same-original-branch publication, independent postcheck, restart and deduplication, and zero-provider passive polls. Include pending/unknown checks, stale heads or lease refusal, failed validation, unavailable/dirty checkout, and concurrent admission.

## Data structures

Use existing review-registry generations and Feature repair action receipts for Feature reviews, and the persisted Epic review snapshot, Epic resolution action, and Boss closeout receipts for Epic reviews. `list_open_reviews` currently filters `kind=epic_close`; the read contract must explicitly join those Epic receipts instead of assigning them a Feature context or Feature repair authority. Each bounded row carries review kind, original URL and source/target route, accountable Epic or Feature owner, exact observed heads, typed conflict/passive/unknown state, action ID and generation, admission/execution state, next prerequisite, and separate prospective validation, accepted merge, exact merge-SHA CI, operator-local trunk sync, physical-board proof, and independent verification dimensions where that tier owns them. Missing or stale identity stays unknown; a receipt for one tier cannot confer authority on the other.

## API contracts

Board and room serializers and `GET /api/open-reviews` consume matching tier-aware persisted rows, including Epic close reviews and Feature reviews. Epic rows read the Epic snapshot and its exact action/closeout receipts; Feature rows read the Feature review generation and repair receipt. Board, room and open-review views agree on the same original identity, owner, generation, verification state and prerequisite. GET and refresh perform no forge, Git, provider, queue, or lifecycle mutation. `POST /api/open-reviews/repair` remains the explicit authenticated Feature action with its current envelope and refusal semantics; an Epic row never offers that Feature authority. The UI identifies operator-local trunk sync failure without implying review conflict or another repair generation.

## Logic flow

```mermaid
flowchart TD
  A[Persisted Feature and Epic receipts] --> B[Tier-aware bounded projection]
  B --> C[Board and owning room]
  B --> D[Open-review GET]
  B --> E{Current exact evidence?}
  E -->|missing or stale| F[Typed prerequisite or unknown]
  E -->|current| G[Independent merge, CI, trunk sync and postcheck states]
  H[Authenticated repair POST] --> I[Existing owner admission and queue]
  I --> A
```

## Task breakdown

1. `task_062_003_001` — Expose accountable Feature and Epic MR recovery in the tier-aware persisted projection and War Room board/room/open-review reads. Include Epic close reviews omitted by the current Feature-only `list_open_reviews` path, without borrowing Feature repair authority. Add focused API and UI tests for parity, stale receipts, bounded results and read-only refresh. Reconcile War Room and shared designs and their source-linked C4 Code nodes.
2. `task_062_003_002` — Depends on `task_062_003_001`. Prove both recovery tiers through real Git and scripted forge transport, including normal, failure, restart, and concurrency paths. Reconcile implementation-level designs and C4 source contracts with the final diff.

### Diagram impact inventory

| Level / view key | Owning design and source | Required reconciliation and verification |
| --- | --- | --- |
| Landscape `cascade-landscape`; context `cascade-context` | `cascade/DESIGN.md`; review and operator boundaries | Verify no new person, external system, or authority boundary; document exact no-change reason if the diff remains within existing actors. |
| Containers `cascade-containers` | `cascade/DESIGN.md`; War Room, supervisor, repository | Verify no new runtime, transport, or persistence boundary; update if implementation changes one. |
| Components `cascade-war-room-components`, `cascade-supervisor-components`, `cascade-team-components` | `cascade/war_room/DESIGN.md`, `cascade/DESIGN.md`, Feature/Watchdog/Epic designs | Trace router, shared projection, review registry, repair action, owner admission, queue and independent postcheck; update affected relationships and source links. |
| Integrated Code `cascade-dashboard-code`, `cascade-war-room-http-code`, `cascade-feature-code`, `cascade-watchdog-code`, `cascade-epic-code`, `cascade-teams-code` | Owning leaf designs; `cascade/review.py`, `cascade/war_room/review_routes.py`, `cascade/feature/repair.py`, `cascade/review_health.py`, `cascade/watchdog/incident_postcheck.py`, `cascade/team_review_recovery.py` | Reconcile actual changed symbols, declarations, `cascade.codeComponent` ownership, `cascade.sourcePath` and `cascade.sourceSymbol`; validate contract, render, Explore-to-Code/Level-up, deep-link and representative pinned-source opening. Omit a Code edit only with a source-grounded reason. |
| Supplementary behavior | War Room, Feature, Watchdog and shared designs | Trace normal read/repair and failed validation or interrupted/restarted publication through persisted receipts and typed waits. |

### Architecture review and task acceptance

Reviewed `cascade/DESIGN.md`, `cascade/war_room/DESIGN.md`, and the Feature, Epic, Watchdog and Boss package designs against the committed model, views and route implementations. The dashboard Code view already links the read handler, shared projection, action reader and UI. The HTTP view owns the authenticated repair entry point. The owner and supervisor views cover admission, leased publication and independent postcheck. Include `cascade-boss-code` and `cascade/boss/DESIGN.md` for persisted Epic closeout and local trunk-sync evidence.

Task 001 acceptance requires consistent bounded GET, board and room results for current and stale Feature and Epic evidence, including original route, owner, heads, action generation and verification identity. Assert Epic close reviews are visible with Epic authority, local sync failure is distinct, and repeated GET/refresh makes zero forge, Git, provider, queue or lifecycle writes. Reconcile the actual projection and route symbols in the source-linked model and owning designs. Task 002 owns verification across both tiers, including failure and restart, and the final diagram inventory. Record actual UI navigation, pinned source and warm reuse evidence at implementation closeout.

This planning revision changes work contracts only. Context and container boundaries, component ownership, modeled entry points and persistence paths already describe the planned reads. The inspected paths include `handle_get_open_reviews` → `list_open_reviews` and the separate authenticated `handle_post_review_repair` → `request_feature_review_repair`. Implementation tests, rendering and browser verification remain assigned to the children.

## Risks & upward questions

The two-tier regression can become expensive if it duplicates lower-level tests. Keep one bounded real-Git journey per material boundary, with targeted failure branches. A successful prospective validation or forge merge does not prove the independent postcheck or operator-trunk sync. No upward contract change is currently required.

## Decision log

See recorded decisions for the shared read model and bounded regression coverage.

- `dec_001` · 2026-12-09 · Feature Architect · **Scope and interfaces**
  Chose Use one persisted, bounded review projection for board, room, and open-review GET; keep repair POST as the explicit authenticated action..
  Rationale: The current registry and Feature action ledger already hold the accountable identity and generation. A shared reader prevents diverging status claims and preserves read-only refresh.
  Honors: Feature scope: consistent MR recovery and passive reads..

- `dec_002` · 2026-12-09 · Feature Architect · **Verification scope**
  Chose Use two dependent tasks: projection/presentation first, then bounded real-Git two-tier regression and architecture reconciliation..
  Rationale: The second task can assert the final shared API while exercising owner admission, guarded publication and independent postcheck without duplicating unit coverage.
  Honors: Feature acceptance: both recovery tiers, failures, restart, deduplication and C4 verification..

- `dec_003` · 2026-12-09 · Feature Architect · **Architecture impact**
  Chose Retain the existing diagrams for the committed planning revision..
  Rationale: The bounded War Room read and authenticated repair entry points, existing supervisor and repository boundaries, and independent owner and postcheck roles already have integrated Code views. Child delivery must reconcile those views with the implemented diff.
  Honors: Accountable two-tier review recovery and revision-pinned design ownership..

- `dec_004` · 2026-12-09 · Feature Lead · **Epic and Feature read authority**
  Chose Project Epic close reviews from persisted Epic snapshots and Epic action/closeout receipts, while Feature reviews retain Feature generation and repair authority..
  Rationale: The current open-review reader filters Epic close rows and constructs Feature contexts. A tier-aware persisted read prevents an Epic row from appearing as a Feature repair action and keeps operator-local trunk sync distinct.
  Honors: Feature scope: accountable board, room and open-review parity with read-only refresh and independent verification..

## Closeout

Completed child work: `task_062_003_001` (Expose accountable MR recovery in War Room reads), `task_062_003_002` (Prove two-tier MR recovery and guarded publication with real Git).
