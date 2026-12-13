---
id: task_064_003_002
title: Canonical cancellation feedback
tier: task
status: backlog
parent: feat_064_003
children: []
depends_on:
- task_064_003_001
owners:
- swe
skills: []
parent_rev: 5d6feaf597e1419a9d5bdb5a1dad21f9fcc32f3f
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

[feat_064_003](../../features/2_active/feat_064_003.md)

## Depends on

- task_064_003_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope

Implement Epic criterion 8 through cancel_work_item, record_parent_cancellation_feedback and choose_cancellation_disposition. Share the production service between both team tools and the operator CLI. Resolve the authoritative child and parent under the lifecycle lock at each write, including split target/tracking roots and interruptions between terminal cleanup and feedback. Match direct parent/tier, canonical plan and request generation where applicable, exact cancellation time/reason and cleanup evidence. Reconcile provably matching retained-copy evidence with commit/path provenance and original history. Ambiguous, retired, divergent or unprovable evidence leaves a typed hold. Reuse the existing checkpointed teardown and the shared operator decision UI.

## Acceptance criteria

- A restart after cleanup and before feedback completes the canonical parent entry once without repeating teardown or writing a stale copy. Replays preserve original evidence and conflicting records/answers refuse. A missing record fails closed during the cleanup/feedback interval. Preserve live and dirty checkout bytes and refs. Exercise normal CLI cancellation and both parent tiers with real split-root/retained-copy fixtures.
- Show owner, reason, request/generation, cleanup and disposition in team results and War Room. Read is passive. Submit continue_reduced_scope, replace_replan or cancel_parent under existing authority and exact displayed evidence using the shared decision workflow when necessary. The replacement/replan workflow may do the scoped work needed to produce replacement evidence while unrelated dispatch and parent closeout remain fenced. Parent cancellation resumes through the existing service and remains gated until independently proved.
- Own cancellation, feedback and disposition sections in Board DESIGN.md and cascade-board-code, the CLI entry and cascade-workspace-commands-code, and War Room DESIGN.md with cascade-war-room-http-code and cascade-dashboard-code. Link existing Workspace decision persistence without adding a parallel persistence or approval system. Plan the component interface changes at the canonical feedback and operator decision edges. Deliver exact checkout-relative source symbols and native Code metadata with the implemented declaration kinds. Validate the source contract and local render. In War Room verify Context → Container → Component → Explore/Code, Level up, deep-link restoration and representative pinned source. Check renamed/deleted symbols and incorrect component ownership, and report measured warm-cache navigation and render bounds. Update owning DESIGN.md and test references for normal and failure/restart behavior and record the exact revision, checks and any gap on the Task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
