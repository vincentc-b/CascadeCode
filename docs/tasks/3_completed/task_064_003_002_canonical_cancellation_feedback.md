---
id: task_064_003_002
title: Canonical cancellation feedback
tier: task
status: completed
parent: feat_064_003
children: []
depends_on:
- task_064_003_001
owners:
- swe
skills: []
parent_rev: 7f5da0341df0ee93fd79328cec5b1abe8ff6c7db
created: '2026-12-13'
updated: '2026-12-13'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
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
---
# Canonical cancellation feedback

## Parent Feature

[feat_064_003](/plan/feat_064_003)

## Depends on

- task_064_003_001
- Verified intended-target delivery of feat_064_002 into epic_064 remains an execution prerequisite enforced by normal dispatch.

## Scope

Implement Epic criterion 8 through `cancel_work_item`, `record_parent_cancellation_feedback` and `choose_cancellation_disposition`. Share the production service between both team tools and the operator CLI. Resolve the authoritative child and parent under the lifecycle lock at each write, including split target/tracking roots and interruptions between terminal cleanup and feedback.

Match direct parent and tier, canonical plan and request generation where applicable, exact cancellation time and reason, and cleanup evidence. Reconcile provably matching retained-copy evidence with commit and path provenance while preserving original history. Ambiguous, retired, divergent or unprovable evidence leaves a typed hold. Reuse the existing checkpointed teardown and shared operator decision workflow.

## Acceptance criteria

- A restart after cleanup and before feedback completes the canonical parent entry exactly once without repeating teardown or writing a stale copy. Replays preserve original evidence; conflicting records or answers refuse. Missing feedback fails closed during the cleanup-to-feedback interval.
- Every feedback or disposition write re-resolves the registered surviving parent. Real fixtures cover Feature-to-Task and Epic-to-Feature parity, retained copies, split target/tracking roots, and owner movement or refusal.
- Live and dirty checkout bytes and refs are preserved. Cleanup resumes only the admitted cancellation identity and does not infer permission from a retained or higher-ranked read copy.
- Team tools and the normal CLI path use `cancel_work_item`, `record_parent_cancellation_feedback` and `choose_cancellation_disposition`; they do not add parallel lifecycle stores or alternate cancellation implementations.
- Team results and War Room show canonical owner, reason, request or generation, cleanup checkpoint, disposition and outstanding prerequisite. Reads remain passive.
- `continue_reduced_scope`, `replace_replan` and `cancel_parent` use the authenticated generation-bound shared decision flow against the exact displayed evidence. One decision identity accepts one matching answer and refuses a conflicting replay.
- Replacement or replan work may produce the scoped replacement evidence, but unrelated dispatch and parent closeout remain fenced until that evidence is independently accepted. Parent cancellation resumes through the existing service and remains gated until independently proved.
- Board, Workspace Commands, War Room HTTP and Dashboard native Code views contain exact checkout-relative source paths, source symbols and declaration kinds for significant implemented entry points. Owning DESIGN documents describe normal, interrupted/restart and refusal flows without delivery history.
- Source-contract validation, supported local rendering, Context → Container → Component → Explore/Code navigation, Level up, deep-link restoration and representative pinned-source opening pass. Renamed or deleted symbols and incorrect component ownership fail closed. The Task records measured warm navigation and render evidence rather than a universal latency claim.

## Files likely touched

- `cascade/cancellation.py`
- `cascade/cancellation_feedback.py`
- `cascade/cli.py`
- Existing War Room decision/read routes and dashboard presentation modules selected by the implementation
- `cascade/board/DESIGN.md`
- `cascade/war_room/DESIGN.md`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}`
- Focused cancellation, CLI, split-root, War Room and C4 source/navigation tests

This list is a planning boundary, not permission to edit unrelated modules. Link existing Workspace decision persistence if needed without creating a second persistence or approval system.

## Implementation notes

Reconcile Task 001's admitted supersession identity with the existing cancellation checkpoint. Canonical feedback must name the direct parent, child cleanup identity, original reason and time, request or plan generation where applicable, disposition evidence and accepted replacement evidence. Retained-copy reconciliation must retain source revision and physical path provenance.

The Board design owns cancellation, feedback and disposition. Workspace Commands owns the CLI entry. War Room owns authenticated decisions and passive presentation. Update component relationships only where the implemented handoff changes them; do not model implementation modules as separately deployed containers.

## Skills

_(none)_

## Test plan

- Extend focused cancellation cleanup and feedback tests for cleanup-complete/feedback-missing restart, exactly-once retry, stale owner refusal, divergent retained copies and provenance-preserving reconciliation.
- Exercise both parent tiers through production adapters and the CLI.
- Use real split-root and retained-copy Git fixtures; verify writes land only in the registered surviving owner.
- Exercise one accepted answer and conflicting replay for each disposition, plus unresolved replacement and pending parent cancellation gates.
- Run the bounded focused Python tests covering changed production paths, then the C4 source-contract suite and supported render/navigation journey.
- Record exact commands, counts, implementation revision, navigation path, representative source nodes, warm-cache observation and any limitation in this Task record.

## Out of scope

- Merged-board and physical review-copy closeout policy, which belongs to task_064_003_003.
- A new approval, decision, cancellation or persistence subsystem.
- Granting implementation or dependency-delivery credit from cancellation.
- General cleanup of unrelated Task records or architecture inventory.
