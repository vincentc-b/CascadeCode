---
id: feat_062_002
title: Resolve and verify MR conflicts in owned team checkouts
tier: feature
status: completed
parent: epic_062
children:
- task_062_002_001
- task_062_002_002
- task_062_002_003
depends_on:
- feat_062_001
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
approved_at: '2026-12-08T23:43:59.617721+00:00'
---
# Resolve and verify MR conflicts in owned team checkouts

## Parent Epic

epic_062

## Scope

Registered Epic and Feature teams resolve an original merge-request conflict in their own clean checkout. The workflow pins the original review URL, source and target refs and heads, checks current owner and lifecycle authority, permits semantic edits only within authorized paths, validates the exact candidate, and lease-publishes only the original source branch. A stale route, head, approval, cancellation state, checkout, path set, board, validator profile, budget or lease refuses the mutation and preserves recovery evidence. Fresh merge-SHA required checks, observed target inclusion and independent postcheck gate existing integration and retirement.

The shared review publication and incident-budget primitives remain the authority; this feature wires and verifies them across the owner journey. No new scheduler, forge client, approval store or deployment boundary is in scope.

## Data structures

- The resolution action carries accountable team and checkout, original review identity, source/target refs and observed full commit SHAs, authorized paths and a single active writer claim.
- The durable recovery action retains generation, owner decision, attempt and incident-budget receipts. An exact validation material fingerprint binds candidate commit/tree, review generation and route, profile, runtime/dependency identity and physical-board proof.
- Review evidence keeps prospective publication, actual accepted merge identity, newest generation-bearing required checks for the exact merge SHA, observed target, and independent verification separate. Unknown evidence cannot be promoted to success.

## API contracts

- `local_review_resolution_ready` confirms the checked-out source is clean and contains both observed heads; it does not publish.
- `publish_team_review_resolution` accepts an action ID and registered Epic/Feature owner. It returns durable state or a typed prerequisite; historical completed replay authenticates owner and kind before returning.
- `check_and_publish_review_rebase` consumes a successful exact resolution and matching validation receipt, refreshes authority and both remote heads, and pushes the tested source SHA with a lease on the original source ref only.
- Existing review, Watchdog and Boss consumers require actual accepted merge-SHA checks and independent postcheck before integration and retirement. A source-head check or push receipt does not satisfy that contract.

## Logic flow

```mermaid
flowchart TD
  A[Read original review and registered owner] --> B{Current authority and clean owned checkout?}
  B -->|No| W[Preserve action and report typed wait]
  B -->|Yes| C[Resolve semantic conflict within authorized paths]
  C --> D{Source contains both observed heads and board/history valid?}
  D -->|No| W
  D -->|Yes| E[Reserve finite exact-candidate validation]
  E --> F{Checks and material still current?}
  F -->|No| W
  F -->|Yes| G{Review route, heads, lease and owner still current?}
  G -->|No| W
  G -->|Yes| H[Lease-publish original source SHA]
  H --> I[Observe actual merge and exact merge-SHA checks]
  I --> J{Independent target and postcheck proof?}
  J -->|No| W
  J -->|Yes| K[Existing integration and retirement gates]
```

## Task breakdown

1. `task_062_002_001` — bind owned Epic/Feature checkouts to exact review conflict resolution and preserve semantic/dirty/stale work.
2. `task_062_002_002` — validate exact resolved candidates and lease-publish the original source; depends on `task_062_002_001`.
3. `task_062_002_003` — verify actual accepted merge and independent postcheck before integration or retirement; depends on `task_062_002_002`.

Each task owns focused normal, refusal and restart evidence for its boundary. Child teams reconcile their implementation diff with design documents and source-linked C4 Code views before delivery.

## Diagram-impact inventory

| Level / view | Owning design | Source symbols and change | Required verification |
|---|---|---|---|
| Landscape and context / `cascade-landscape`, `cascade-context` | `cascade/DESIGN.md` | No new person, external forge, provider or system boundary is planned; check actual diff for changed actors or routes. | Confirm existing context still traces the original review and owner. |
| Containers / `cascade-containers` | `cascade/DESIGN.md` | Existing service, repository, War Room and forge boundaries; no new runtime or data store is planned. | Confirm persistence and remote push remain represented without implying OS isolation. |
| Components / `cascade-supervisor-components`, `cascade-team-components` | `cascade/DESIGN.md` and leaf designs | Epic/Feature owners, Teams publication, Workspace ownership and Watchdog/Boss verification collaborate through existing components. | Trace normal and failed/restarted resolution across owners; update changed relationships. |
| Code / `cascade-epic-code`, `cascade-feature-code` | `cascade/epic/DESIGN.md`, `cascade/feature/DESIGN.md` | Owner admission, checkout and repair wiring; Task 1 and Task 3 update actual changed symbols. | Validate declarations and pinned source links; Explore to Code and Level up. |
| Code / `cascade-teams-code`, `cascade-workspace-code` | `cascade/DESIGN.md`, `cascade/workspace/DESIGN.md` | `publish_team_review_resolution`, `check_and_publish_review_rebase`, exact candidate/owner helpers; Task 2 updates actual changed symbols. | Validate source contract, local render, deep links and warm navigation. |
| Code / `cascade-watchdog-code` | `cascade/watchdog/DESIGN.md` | Independent exact-review and target postcheck; Task 3 updates changed symbols. | Trace normal, stale-check and restart paths through Code view. |
| Code / `cascade-board-code`, `cascade-task-code` | `cascade/board/DESIGN.md`, `cascade/task/DESIGN.md` | Task 2 checks the physical scan and incident reservation/settlement interfaces consumed by Teams. | Trace invalid board before spawn and charged interruption across restart. |
| Code / `cascade-boss-code`, `cascade-workspace-code` | `cascade/boss/DESIGN.md`, `cascade/workspace/DESIGN.md` | Task 3 checks `_current_open_review_postcheck_matches` and `prove_terminal_retirement` against independent Watchdog evidence. | Trace pending verification through both closeout and checkout retention. |
| Supplementary behavior | Each affected owning design | Source pin → owner resolution → exact validation → lease publication → actual merge → independent postcheck. | Keep Mermaid flow, state/restart and failure gates consistent with code and receipts. |

The Feature architect reviews the complete inventory and source-linked design proposal before plan sign-off. Task owners record concrete no-change reasons for levels their final diff does not affect. Architecture source and rendered navigation must remain revision pinned.

## Architect review

Reviewed the package design and the Epic, Feature, Board, Task, Watchdog, Boss and Workspace designs against the team publication entry points and the integrated views. The Feature planning diff from `80d4e319` contains lifecycle documents only. The existing model covers the registered owner, Teams publication, Task ledger, Board scan, independent Watchdog verification and Boss/Workspace retirement. The existing publication flow describes a clean resolved source, exact private candidate and lease. A dirty branch or missing ancestry returns an owner wait before publication. Interrupted publication requires fresh remote evidence.

The committed source contract validated across 25 views. Implementation, live UI navigation, local render and warm reuse evidence belong to the affected child deliveries. Reconcile renamed symbols and component ownership against each implemented diff, and record measured warm navigation and retained render bounds when views change.

## Risks & upward questions

A clean local merge can still be stale at the forge. The final network head and review-route recheck plus lease guard the push; actual merge-SHA checks and independent target proof guard completion. A dirty checkout or unavailable policy remains a typed owner wait, with no automatic reset. Split product/tracking roots must use the physical candidate board and canonical tracking owner. No Epic contract amendment is currently needed.

## Decision log

See the board decision log for the scoped use of existing publication and verification authorities.

- `dec_001` · 2026-12-09 · Feature Lead · **Implementation boundary**
  Chose Reuse the registered team checkout, existing exact-candidate validation, incident budget, original-review registry and lease-push pipeline; sequence owner resolution, publication and independent acceptance verification as three tasks..
  Rationale: These authorities already hold the required durable identities and gates. The split gives each task a testable normal, refusal and restart boundary without adding a scheduler, store or separate forge client.
  Honors: Epic scope and existing review publication safeguards.

- `dec_002` · 2026-12-09 · Feature Architect · **Architecture review**
  Chose Retain the existing C4 model for the planning revision and assign final source-linked reconciliation to the three implementation owners.
  Rationale: The planning diff changes work records. Existing components and Code views already identify ownership, exact-candidate validation, budget settlement, lease publication and independent retirement gates. Each implementation contract now requires evidence for its actual diff.
  Honors: REQ-REVIEW-PUBLISH-001, REQ-REVIEW-PUBLISH-003, REQ-REVIEW-EVIDENCE-003 and DEC-REVIEW-PUBLISH-001..

## Closeout

Completed child work: `task_062_002_001` (Bind owned Epic and Feature checkouts to exact review conflict resolution), `task_062_002_002` (Validate exact resolved candidate and lease-publish original source), `task_062_002_003` (Verify accepted conflict repair before integration and retirement).
