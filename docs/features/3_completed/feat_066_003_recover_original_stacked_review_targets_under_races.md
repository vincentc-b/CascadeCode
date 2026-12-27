---
id: feat_066_003
title: Recover original stacked review targets under races
tier: feature
status: completed
parent: epic_066
children:
- task_066_003_001
- task_066_003_002
- task_066_003_003
- task_066_003_004
depends_on:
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
approved_at: '2026-12-25T23:36:24.286785+00:00'
---
# Recover original stacked review targets under races

## Parent Epic

epic_066

## Scope

Scope: settle retained or deleted predecessor refs while local closure lags, and target movement between selection and publication. Verify current forge acceptance, exact original source and merge, local/remote ancestry, native PR retargeting and canonical completion; release once to the intended Epic. Open, wrong-target, unmerged, unavailable or contradictory evidence blocks safely. Never recreate predecessor refs or fabricate closure. Architecture: reconcile cascade-teams-code, cascade-boss-code, cascade-watchdog-code and cascade-workspace-code, source contract and owning designs. Include restart and stale-green mock journey Tasks.

## Data structures

Use the existing review registry as the durable identity source: original review URL, source branch and exact source SHA, original target, current generation, accepted merge SHA, observed target SHA, post-merge check identity, and any native retarget route. The stacked acceptance and integration receipt remain distinct from canonical Feature completion and the parent Epic's accepted source/merge. Recovery reads retained refs when present and immutable Git objects or recorded receipts when refs have been deleted. A missing object, conflicting receipt, or unavailable forge observation is a typed wait, never an inferred success. No new status store or predecessor ref is required.

## API contracts

- [`merge_request_snapshot`](../../cascade/tracking.py), [`reconcile_open_review_health`](../../cascade/review_health.py), and [`record_feature_review_evidence`](../../cascade/review.py) supply fresh forge state and generation-bound evidence. A target change is admitted only for the original PR identity and source, through native retargeting; selection-time data alone cannot authorize publication.
- [`review_target_branch`](../../cascade/stacked_dispatch.py), [`reconcile_stacked_native_retargeting`](../../cascade/stacked_dispatch.py), [`_merged_review_record`](../../cascade/review.py), and [`_reconcile_stacked_acceptance`](../../cascade/review.py) must prove the original merge and the current Epic route against local and remote ancestry. Preserve the original URL, source and merge pins. Support retained and deleted predecessor refs and a locally lagging completion document; require canonical completion before release.
- [`current_feature_obligation`](../../cascade/boss/rollup.py), [`_child_feature_satisfies_closeout`](../../cascade/boss/epic_complete.py), and [`feature_delivery_satisfies_integration`](../../cascade/review.py) consume the same proven generation and intended Epic target. A replay or concurrent sweep emits at most one completion event. Open, wrong-target, unmerged, unavailable, stale-green, and contradictory evidence remain blocked with inspectable prerequisites.
- Workspace [`get_integration_worktree`](../../cascade/workspace/integration_worktree.py) and Git object reads provide physical evidence; no caller recreates a predecessor ref or substitutes local board state for forge acceptance. Recheck heads, generation and canonical state under existing lifecycle/registry fences immediately before publication and completion.
- Closed-review reconciliation in [`_closed_review_has_incomplete_target`](../../cascade/review.py) must evaluate the canonical Feature lifecycle when an Epic checkout retains both active and completed paths. A legitimate lagging path must not crash the sweep; contradictory documents must remain blocked with a reason and next prerequisite. This repair preserves the original review registry identity and mandatory check policy.

## Logic flow

```mermaid
flowchart TD
    Select[Select original review and intended Epic] --> Observe[Refresh same forge PR and exact generation]
    Observe --> Route{Native route and source/merge pins valid?}
    Route -->|no or unavailable| Hold[Persist prerequisite; preserve original evidence]
    Route -->|yes| Ancestry{Original merge and Epic ancestry proven?}
    Ancestry -->|no| Hold
    Ancestry -->|yes| Checks{Current pair and merge CI green?}
    Checks -->|no| Hold
    Checks -->|yes| Fence[Recheck heads, generation, canonical completion]
    Fence -->|changed or incomplete| Hold
    Fence -->|current| Release[Idempotent release to intended Epic]
    Hold --> Observe
```

## Architecture and verification plan

The affected view keys are `cascade-teams-code`, `cascade-boss-code`, `cascade-watchdog-code`, and `cascade-workspace-code`; parent navigation is `cascade-supervisor-components`. Owners are [Cascade](../../cascade/DESIGN.md), [Boss](../../cascade/boss/DESIGN.md), [Watchdog](../../cascade/watchdog/DESIGN.md), and [Workspace](../../cascade/workspace/DESIGN.md). Task 1 owns Teams/Workspace source anchors and view/contract reconciliation for `review_target_branch`, `reconcile_stacked_native_retargeting`, `_merged_review_record`, `_reconcile_stacked_acceptance`, and any exact Git-object reader it changes. Task 2 owns Boss/Watchdog anchors and view/contract reconciliation for `current_feature_obligation`, `_child_feature_satisfies_closeout`, `reconcile_open_review_health`, and `record_feature_review_evidence`. Each changed Code node must have its real declaration kind, `cascade.parent`, `cascade.sourcePath`, and `cascade.sourceSymbol`, and a matching row in [workspace.contract.json](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json). Task 3 verifies context → container → component → Code, Level up, deep links and pinned source opening.

Landscape and `cascade-context` remain unchanged: the operator and forge responsibility boundary is the same. `cascade-containers` remains unchanged: the same supervisor and Git-backed repository own execution and persistence. `cascade-supervisor-components` retains its component boundaries; the four named Code views and owning designs must be reconciled to the final diff. Normal path: refreshed original PR → exact source/merge and target proof → guarded release. Failure/restart path: changed target or missing predecessor ref → durable wait → fresh observation and replay, without duplicate release. Validate the source contract, local render where available, source/design links, and both traces at the delivered revision. The current model already represents the four components and their Code navigation; new code symbols and changed relationships are implementation-owned updates, not assumed current facts in this plan.

## Diagram impact inventory and design review

The proposal is anchored at [the local C4 source](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl) and [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json). The model and design edits in this checkout are a proposed contract; Task delivery must reconcile them against implemented behavior before completion.

| Level or view | Owner and source anchors | Proposed change and verification |
|---|---|---|
| `cascade-landscape`, `cascade-context` | Root [Cascade design](../../cascade/DESIGN.md) | No change: the same operator, forge, Git repository and supervisor boundary remain. Inspect the rendered context and its link to containers. |
| `cascade-containers` | Root Cascade design | No change: recovery remains in the Service and existing Git-backed repository; no runtime or persistence boundary is added. Inspect Service and repository relationships. |
| `cascade-supervisor-components`, `cascade-team-components` | Cascade, [Boss](../../cascade/boss/DESIGN.md), [Watchdog](../../cascade/watchdog/DESIGN.md), [Workspace](../../cascade/workspace/DESIGN.md) | No component moves: Teams selects and reconciles the route, Watchdog observes, Boss releases, Workspace supplies Git evidence. Confirm component ownership and navigation. |
| `cascade-teams-code` | Cascade: `review_target_branch`, `reconcile_stacked_native_retargeting` in [stacked_dispatch.py](../../cascade/stacked_dispatch.py) | Add source-linked Function nodes for the current target and native retarget entry points; Task 1 updates any changed symbols and verifies original PR identity, deleted-ref wait, replay, Code navigation and source opening. |
| `cascade-workspace-code` | Workspace: `get_integration_worktree` in [integration_worktree.py](../../cascade/workspace/integration_worktree.py), exact Git-object reader selected by Task 1 | Existing registry node remains; Task 1 adds or updates the real object reader node if implementation introduces one. Verify local and fetched ancestry, missing-object refusal, source links and Code navigation. |
| `cascade-watchdog-code` | Watchdog: `reconcile_open_review_health` in [review_health.py](../../cascade/review_health.py), `record_feature_review_evidence` in [review.py](../../cascade/review.py) | Existing source-linked nodes cover observation and compare-and-set persistence. Task 2 reconciles any changed helpers and checks moved target, stale-green, restart and source navigation. |
| `cascade-boss-code` | Boss: `_merged_review_record`, `_reconcile_stacked_acceptance`, `feature_delivery_satisfies_integration` in [review.py](../../cascade/review.py); `current_feature_obligation` in [rollup.py](../../cascade/boss/rollup.py); `_child_feature_satisfies_closeout` in [epic_complete.py](../../cascade/boss/epic_complete.py) | Add the source-linked Function node for the merged route; Task 1 owns merged-route source behavior; Task 2 owns the final Boss Code view, including merged-route, obligation and closeout links. Verify current generation, canonical completion, event idempotency and source opening. |
| `cascade-boss-code` closed-review repair | Root Cascade design: `_closed_review_has_incomplete_target` and `reconcile_feature_review_completions` in [review.py](../../cascade/review.py) | Task 4 diagnoses duplicate lifecycle paths after finalization, preserves canonical completion and blocked contradictory state, and reconciles any changed node or call edge in the native Code view and source contract. Verify source opening, restart replay, and the colocated mandatory-check journey. |
| Supplementary flow | Cascade, Boss, Watchdog and Workspace designs | Proposed source-linked recovery, observation, Git-proof and release flows cover normal acceptance and changed-target, missing-object, restart waits. Task 3 traces both against final code and verifies context → container → component → Code, Level up and deep-link restoration. |

The reviewed design paths are `cascade/DESIGN.md`, `cascade/boss/DESIGN.md`, `cascade/watchdog/DESIGN.md` and `cascade/workspace/DESIGN.md`. The proposal adds stable local requirements and decisions, preserves the existing component owners, and names the registry, dispatch record and Git object store as persistence boundaries. Source-contract validation and changed source anchors were checked in this checkout; native render, browser navigation and final normal/failure traces remain Task 3 verification at the delivered revision. No speculative source declaration was added to the Code model. The proposed model keeps the pinned source-contract owners.

## Task breakdown
- task_066_003_004
- task_066_003_003
- task_066_003_002
- task_066_003_001

1. **task_066_003_001 — Original stacked review evidence and target reconciliation.** Implement guarded fresh PR/target and local/remote ancestry proof with retained or deleted predecessor refs and lagging local closure. Keep original pins and typed waits. Reconcile Teams and Workspace Code views, source contract and owning designs to actual symbols. Focused review and stacked dispatch tests.
2. **task_066_003_002 — Guarded Epic release and review observation.** Consume the proven original receipt in Boss/Watchdog, fence changed heads and generations, require canonical completion, and release once to the intended Epic across concurrent sweep and restart. Reconcile Boss and Watchdog Code views, source contract and owning designs. Focused Boss/Watchdog tests.
3. **task_066_003_003 — Independent mock forge journey and architecture verification.** Exercise open, wrong-target, unmerged, unavailable, contradictory, stale-green and native-retarget cases; retained/deleted refs, concurrent target movement, restart and duplicate suppression. Verify current source-contract validation, C4 navigation and normal/failure traces; report material gaps to the owning implementation Task for correction.
4. **task_066_003_004 — Repair closed-review reconciliation after duplicate lifecycle paths.** Diagnose the colocated Recovery contract failure at `_closed_review_has_incomplete_target`. Make the smallest production correction so legitimate active/completed path overlap after finalization cannot crash reconciliation, while contradictory state still blocks. Add focused duplicate-path and restart regression coverage, rerun the failing journey, and reconcile the root design, Boss Code view and source contract if implementation entry points change. Keep PR #387 and its policy intact; reserve independent repair verification after this Task delivers.

## Risks & upward questions

The forge can report acceptance while local refs or board closure lag. Keep that state pending until physical and canonical evidence agree. If remote objects or forge evidence cannot be read, preserve the original review receipt and return a retryable prerequisite. No scope change is requested.

## Decision log

- `dec_001` · 2026-12-26 · Feature Architect · **Decision log**
  Chose Propose source-linked stack target and merged-route Code nodes within existing Teams and Boss components; retain the current Watchdog and Workspace boundaries..
  Rationale: The recovery changes how original review evidence is reconciled under ref and target races, while the operator, forge, runtime, persistence owner and component responsibilities stay the same. The native Code views need exact entry points and failure/restart links for review.
  Honors: REQ-STACK-RECOVERY-001; REQ-BOSS-STACK-RECOVERY-001; REQ-WATCHDOG-STACK-OBSERVATION-001; REQ-WORKSPACE-STACK-002.

## Closeout

Completed child work: `task_066_003_001` (Prove original stacked review and reconcile target under ref races), `task_066_003_002` (Fence stacked review observation and release once to Epic), `task_066_003_003` (Verify stacked review recovery through mock forge and restart journey).

<!-- cascade-feature-repair: action_id=feature_repair:feat_066_003:b8697c61246b15aec60c8ffa generation=1 -->
