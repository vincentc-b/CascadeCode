---
id: feat_064_003
title: Retire superseded children and verify parent feedback
tier: feature
status: completed
parent: epic_064
children:
- task_064_003_001
- task_064_003_002
- task_064_003_003
depends_on:
- feat_064_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 1f3da6307720788783390e8331d1fa5f19dc7edd
created: '2026-12-12'
updated: '2026-12-14'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-5.6-sol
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
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
approved_at: '2026-12-12T21:21:56.812516+00:00'
---
# Retire superseded children and verify parent feedback

## Parent Epic

epic_064. Own success criteria 7–9. Task execution requires current verified delivery of `feat_064_002` into the owning Epic. On the current canonical dependency check the predecessor is active and Task dispatch remains gated.

## Scope

Allow an Epic to retire a superseded direct Feature and a Feature to retire a superseded direct Task. Reuse the Board cancellation lifecycle, existing operator CLI and shared Review and respond workflow. Reproduce the approved backlog Feature with a retained backlog Epic copy and a canonical active owner. Include the Task analogue and split target/tracking repositories. Keep approvals, plans, dependencies, parent linkage and the cancelled child in history. Prove scoped release from exact closure evidence. Cancellation supplies no implementation or dependency-delivery credit.

## Data structures

- The admission identity binds parent and child IDs and tiers, canonical plan revision, reason, authority and accepted delivery or replacement evidence where applicable. Persist one exact admission under the existing lifecycle lock. Join an identical retry and refuse a competing or stale generation.
- Retain the existing cancellation reason, cancellation timestamp and teardown checkpoint on the child. Canonical feedback binds the admitted request where applicable, exact child cleanup identity, disposition, decision evidence and any accepted replacement. Recovered legacy entries retain source revision and path provenance. Ambiguous records block release.
- The team result and War Room expose canonical owner, reason, request, cleanup, disposition and any outstanding prerequisite. Viewing is passive. Existing approval remains independently authoritative.

## API contracts

Scoped Epic and Feature adapters delegate to the Board admission path. Admission requires an accepted decision or explicit operator instruction and proof of direct ownership, exact revision, and backlog or unstarted status. Refuse foreign, stale, completed or ambiguous requests. Preserve live or dirty work pending additional authority. Check both Watchdog dispatch routes under the same lifecycle lock so admitted supersession wins against later dispatch and already-started work is preserved.

Use `cancel_work_item`, `record_parent_cancellation_feedback` and `choose_cancellation_disposition` through their normal production paths. Resolve canonical parent and child at each write, including CLI and split roots. A repeated request resumes the durable checkpoint or repairs missing feedback. Use the existing authenticated generation-bound answer mechanism for `continue_reduced_scope`, `replace_replan` and `cancel_parent` when authority is needed. Admit the scoped replacement workflow while keeping general release gated on accepted replacement evidence. A pending parent cancellation keeps the gate closed.

Boss verifies the merged board and separately verifies the required physical review copies at the exact review revision. Cleanup, owner and disposition evidence must match. Missing, stale, duplicate, unresolved or mismatched evidence blocks release. Recheck before any closure or release against an advanced generation.

Feature rollup may discharge a cancelled Task obligation only through the same cleanup and matching-disposition proof used for cancelled Features. Keep that result distinct from completed delivery in dependency and implementation accounting. `continue_reduced_scope` can satisfy the retired obligation only with exact resolved evidence. `replace_replan` stays gated until the required replacement is independently accepted. `cancel_parent` stays gated while parent cancellation is pending.

## Logic flow

```mermaid
flowchart TD
    Read[Resolve exact parent, child, plan and authority] --> Admit{Eligible under lifecycle lock?}
    Admit -->|No| Hold[Preserve work and report prerequisite]
    Admit -->|Yes| Fence[Persist admission and fence dispatch]
    Fence --> Cleanup[Resume checkpointed cancellation]
    Cleanup -->|Interrupted| Cleanup
    Cleanup --> Feedback[Resolve live parent and persist matching feedback]
    Feedback -->|Interrupted| Feedback
    Feedback --> Choice[Apply authorized disposition or request operator decision]
    Choice --> Proof{Matching merged board and review-copy proof?}
    Proof -->|No| Hold
    Proof -->|Yes| Release[Release applicable gate]
```

## Task breakdown

| Task | Depends on | Acceptance boundary |
|---|---|---|
| `task_064_003_001` Direct-child admission and dispatch fence | Feature predecessor | Prove exact scoped admission, competing dispatch, restart and live/dirty preservation at both tiers. |
| `task_064_003_002` Canonical cancellation feedback | `task_064_003_001` | Prove canonical-owner feedback, provenance, CLI and split roots, interrupted teardown, and exact operator disposition. |
| `task_064_003_003` Review-copy and merged-board closeout | `task_064_003_002` | Reproduce the Epic 048 stale-parent journey in real Git, prove independent closeout evidence and refusal of incomplete or contradictory evidence, and rerun the five baseline `provider_preflight_blocked` cases with a configured provider fixture. |

## Architecture proposal

Review revision `7db429a9` in the Feature checkout. It contains the [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl), [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json) and source-linked [Board](../../../cascade/board/DESIGN.md#child-cancellation-and-parent-feedback) and [Boss](../../../cascade/boss/DESIGN.md#child-completion-evidence) designs. The team-to-Board admission and Watchdog fencing labels describe proposed behavior. Native Code additions describe extant entry points. Task owners reconcile the proposal against implemented declarations.

| Level and view | Owner and verification |
|---|---|
| `cascade-landscape` and `cascade-context` | Existing operator, Cascade and forge boundaries cover the journey. Supersession adds no external actor or system. |
| `cascade-containers` | Existing supervisor, War Room, operator CLI and repository artifacts cover execution and persistence. Reuse existing locks, document ownership and checkpoints inside those boundaries. |
| `cascade-supervisor-components` and `cascade-team-components` | Task 001 owns Epic/Feature tool admission into Board and Watchdog dispatch fencing. Task 003 situates independent Boss proof within existing rollup and review interfaces. |
| `cascade-war-room-components` and `cascade-cli-components` | Task 002 verifies the existing War Room decision and CLI command boundaries carry the canonical request and disposition. Update the component relation when the implemented handoff changes it. |
| `cascade-epic-code`, `cascade-feature-code`, `cascade-task-code`, admission portion of `cascade-board-code` and `cascade-watchdog-code` | Task 001 owns Epic/Feature registries, shared admission and both Watchdog dispatch entries in `cascade/watchdog/dispatch.py`. Trace admission before teardown and dispatch refusal after restart. Verify Task launch uses the same fence. |
| Feedback portion of `cascade-board-code`, `cascade-workspace-commands-code`, `cascade-war-room-http-code`, `cascade-dashboard-code` | Task 002 owns Board, CLI and War Room designs. Anchor to the Board cancellation/feedback functions, `cascade/cli.py` main, existing operator answer/read routes and dashboard consumer. Trace persisted cleanup, owner migration/refusal, decision replay and passive display. Workspace decision storage remains the existing interface. |
| `cascade-boss-code` and verification portion of `cascade-watchdog-code` | Task 003 owns Boss and Watchdog proof and restart behavior. Anchor to `_epic_close_blocker`, `_child_feature_satisfies_closeout` and `_all_child_tasks_completed`. Reconcile `cascade-teams-code` or `cascade-workspace-code` if the physical proof interface changes. Trace normal and blocked closeout against exact persisted evidence. |

The design review traced the existing cancellation checkpoint and disposition in Board and the separate merged-board and registered-checkout reads in Boss. The current Epic copy check can skip a missing copy, and the Task rollup requires completed status. The Tasks own those gaps, canonical feedback reconciliation and the new admission path. Root and package-level design requirements retain their current owners because the proposal reuses their runtime and persistence boundaries. The owner documents explain the local behavior.

Planning verification passed for all 25 views, five source anchors, both design links, the committed diff, and 60 C4 source tests. A focused Chromium rerun passed on unchanged proposal model and source bytes from `7db429a9`, committed in disposable fixture `b8c4c9356e3ee31e416bb81e00f85d704b71c180`. It traversed Context → Container → Component → Code for six Board, Boss, and Watchdog nodes, opened pinned source, returned to Components, and restored Watchdog and Boss deep links. One render attempt supplied all 25 views and supported warm traversal. Initial load took 69.45 s and traversal took 54.23 s in this run. Ancillary context requests logged broken pipes and a deadline expiry during navigation, while the browser assertions passed. This check covers the proposal’s existing source anchors. Implementation and failure/restart evidence remain assigned to the Tasks. The architecture registry carries the revision-pinned review for this committed plan and architecture revision `7db429a9` with accepted lineage. The planning gate for that exact published tuple must pass; Task execution remains independently gated on verified delivery of `feat_064_002` into the owning Epic. Task acceptance includes exact pinned source links, source-contract/local rendering checks, actual Context → Container → Component → Explore/Code navigation, Level up, deep-link restoration, stale symbol and ownership refusals, and warm-cache timing within the existing bounds. Record normal and failure/restart results with the implementation revision.

## Risks & upward questions

The local cancellation baseline ran 24 cases. Nineteen passed and the same five cases listed under Task 003 stopped at `provider_preflight_blocked`. Task 003 owns the configured-fixture rerun and assertion evidence.

A retained physical copy can mask missing canonical evidence. Verify exact ownership during mutation and independently during closeout. A gap between cleanup and feedback must remain fenced across restart. No Epic contract amendment is needed for this breakdown.

## Decision log

- `dec_001` · 2026-12-13 · Feature Lead · **Architecture proposal**
  Chose Reuse Board cancellation, canonical parent feedback and the existing operator decision workflow.
  Rationale: The existing child checkpoint and parent document supply restart evidence for both tiers. Serialize scoped admission with dispatch, then verify the merged board and exact review copies independently before release.
  Honors: Epic 064 criteria 7–9 and REQ-BOARD-CANCEL-001.

- `dec_002` · 2026-12-13 · Feature Lead · **Architecture proposal**
  Chose Expose the current dispatch and child-closeout entry points and assign new Code wiring to the implementation Tasks.
  Rationale: Planning revision 7db429a9 locates the current behavior and scopes the proposed component interfaces. The landscape and containers already describe the actors and storage. Board and Boss design links and closeout flow needed more detail. Exact new symbol bindings and browser evidence belong to the Task deliveries.
  Honors: Epic 064 diagram-impact and implementation-depth requirements.

- `dec_003` · 2026-12-13 · Feature Architect · **API contracts**
  Chose Use matching cleanup and resolved disposition to discharge only the retired child obligation at both tiers..
  Rationale: Feature rollup needs an explicit cancellation proof because its existing helper requires completed Tasks. The merged board and each required physical review copy remain independently checked. Replacement requires accepted delivery evidence, and pending parent cancellation keeps the gate closed.
  Honors: Epic 064 criteria 7–9 and the Direct-child retirement section of plan 98cc2c10..

## Closeout

Completed child work: `task_064_003_001` (Direct-child admission and dispatch fence), `task_064_003_002` (Canonical cancellation feedback), `task_064_003_003` (Review-copy and merged-board closeout).
