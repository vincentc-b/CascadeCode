---
id: feat_062_001
title: Restore deterministic Epic and Feature MR conflict admission
tier: feature
status: completed
parent: epic_062
children:
- task_062_001_001
- task_062_001_002
depends_on: []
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
approved_at: '2026-12-08T23:43:59.207479+00:00'
---
# Restore deterministic Epic and Feature MR conflict admission

## Parent Epic

epic_062

## Scope

Reproduce the normalized Epic-to-configured-trunk conflict refusal before changing behavior. Admit a confirmed open Epic review conflict to its registered Epic owner through the existing resolution action and guarded publication path. Preserve Feature-to-owning-Epic review repair and supported stacked review generations. A persisted current observation with exact route and source/target heads is required before admission. Passive or unchanged polls and GET/refresh do not launch providers; an identical actionable observation rejoins one durable action.

Out of scope: new review types, new schedulers, automatic forge merges, and corrective work for accepted reviews. Existing human approval, validation, incident budget, publication and independent postcheck gates remain authoritative.

## Data structures

- The registered review and normalized forge snapshot supply URL, forge, source/target refs, exact heads, open state, mergeability, required-check policy/results and feedback. The review registry stores a bounded current observation before routing.
- The resolution action retains the Epic conflict's exact review/head identity, owning Epic team, admission/refusal state and recovery receipt across restart. Feature repair retains its own request identity and generation-bound ledger.
- Typed waits name missing or stale route, head, owner, checkout, forge, policy or persistence evidence. A wait is not execution authority.

## API contracts

- `reconcile_open_review_health(root, owner_id=None)` observes live registered reviews. Confirmed Epic conflict evidence goes to the existing `admit_resolution_action` and `capture_and_route_action_failure` path only after persisted identity and configured-trunk route checks. Identical material returns the same durable action; changed material must pass fresh admission.
- Feature actionable evidence remains with `_route_actionable_review_health` and `request_feature_review_repair`. Its source/target refs, exact heads, local owner pins and repair generation are checked before a provider turn. Supported stacked repair retains its existing route fence.
- Pending, missing, stale or unknown checks, approval-only waits, forge outages and unproven conflict remain typed non-provider waits. Accepted-review corrective scope is separate. Read-only GET/refresh remains read-only.
- Publication consumes the exact admitted review and checked source/target pair. Drift or refusal preserves owned work and requires a fresh observation; no observer writes another team's checkout.

## Logic flow

```mermaid
flowchart TD
  Poll[Watchdog observes registered review] --> Snapshot[Normalized forge snapshot]
  Snapshot --> Persist[Bound and persist current review evidence]
  Persist -->|unavailable| Wait[Typed wait; no provider]
  Persist --> Classify{Current actionable evidence?}
  Classify -->|pending, unknown or unchanged| Wait
  Classify -->|Epic conflict| EpicFence[Check configured trunk, owner and exact heads]
  EpicFence -->|stale or unowned| Wait
  EpicFence --> EpicAction[Join or admit durable resolution action]
  Classify -->|Feature conflict, failed check or feedback| FeatureFence[Check Feature route, heads and generation]
  FeatureFence -->|stale or unowned| Wait
  FeatureFence --> FeatureAction[Join or admit Feature repair generation]
  EpicAction --> Publish[Owner resolves and guarded publication rechecks]
  FeatureAction --> Publish
  Publish --> Postcheck[Independent review and target verification]
```

## Task breakdown

1. `task_062_001_001` — reproduce the normalized Epic conflict refusal in a real-repository test, then restore exact-route/head Epic admission and durable single-owner routing. Verify typed refusals, repeat polls, restart and concurrent admission.
2. `task_062_001_002` — depends on `task_062_001_001`; verify Feature and stacked generation-bound repair, failed checks, feedback, waits, clean drift and read-only surfaces. Reconcile architecture and design with the implemented code.

### Diagram impact inventory and verification ownership

| Level / view | Owning design and source | Required result / Task owner |
|---|---|---|
| Landscape and `cascade-context` | `cascade/DESIGN.md`; existing operator, forge, repository and supervisor boundary | Task 2 checks final diff and records a concrete no-change reason if no person or external system changes. |
| `cascade-containers` | `cascade/DESIGN.md`; existing service, War Room and repository interfaces | Task 2 checks runtime, persistence and communication boundaries; update only if final code changes them. |
| `cascade-supervisor-components`, `cascade-team-components` | `cascade/DESIGN.md`, `cascade/watchdog/DESIGN.md`; `cascade/review_health.py`, `cascade/resolution_actions.py`, `cascade/team_supervision.py` | Task 2 reconciles Watchdog observation to Epic resolution and Feature repair owner edges against Task 1 code. |
| `cascade-watchdog-code`, affected `cascade-epic-code` and `cascade-feature-code` | Owning designs and native C4 model/source contract; `reconcile_open_review_health`, `_route_actionable_review_health`, resolution admission and Feature repair symbols | Task 2 updates source-linked Code nodes and edges with real declaration kinds, then validates context-to-Code navigation, Level up, deep link and pinned source. |
| Supplementary normal/failure/restart flow | `cascade/watchdog/DESIGN.md` and package summary | Task 2 documents exact inputs, durable state, owner handoff, refusal and resume behavior without delivery history in DESIGN.md. |

Task 2 validates the source contract and local render, resolves model/design/source links, and records one normal and one stale/failure trace against code. Architecture publication uses the repository's revision-pinned workflow; a render alone is not completion evidence.

## Architecture review evidence

Reviewed `cascade/DESIGN.md`, `cascade/watchdog/DESIGN.md`, and the committed model and views against `cascade/review_health.py`. At `a9d41bfc321e16aea20ddb3d0c832167546e4ea9`, persistence failure returns before routing. A normalized `merge_conflict` passes to `_route_actionable_review_health`, where an Epic owner receives `feature_repair_owner_missing` before resolution admission. The existing Watchdog Code view describes the Feature repair path. The Feature planning diff contains only work records. Task 2 owns the outstanding Epic route diagram, final source-contract reconciliation, navigation and recovery verification. Architecture publication awaits those committed references. This review used source inspection only.

## Risks & upward questions

The normalized Epic conflict path currently reaches the Feature-only actionable route and returns `feature_repair_owner_missing`; the legacy mergeability fallback may mask this in older fixtures. Task 1 must retain a failing normalized regression before the fix. Concurrency and restart must reuse the same action identity without spending a second provider turn. No Epic contract change is presently required.

## Decision log

The current planning choice is to reuse the existing Epic resolution action and Feature repair ledger, with one observer classification boundary. Durable rationale is recorded separately through `record_decision`.

- `dec_001` · 2026-12-08 · Feature Architect · **Conflict admission owner and evidence**
  Chose Use the existing Epic resolution-action ledger for confirmed Epic-to-configured-trunk conflicts and the existing generation-bound Feature repair ledger for Feature and supported stacked reviews. Require persisted normalized exact route/head evidence before either admission..
  Rationale: The current normalized Epic conflict reaches a Feature-only route; reusing registered owners and durable action identities restores deterministic admission while keeping provider dispatch, publication, approval and independent verification under established gates.
  Honors: The feature scope to restore Epic conflict admission, preserve Feature repair, and avoid provider calls from passive or unchanged observations..

## Closeout

Completed child work: `task_062_001_001` (Reproduce and restore normalized Epic conflict admission), `task_062_001_002` (Preserve Feature repair routes and reconcile review-health architecture).
