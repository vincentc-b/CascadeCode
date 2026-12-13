---
id: task_064_002_001
title: Private preservation and rehearsal
tier: task
status: completed
parent: feat_064_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 4b6777e75e669ca4f9eac85ef8fa028df3c330a5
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
# Private preservation and rehearsal

## Parent Feature

[feat_064_002](../../features/2_active/feat_064_002_preserve_and_reconcile_operator_checkout_work.md)

## Depends on

None.

## Acceptance criteria

- Use real Git to reproduce six local and six upstream commits with no net local committed change, a modified registry and two untracked amendments. Pin owner, objective, target heads, merge base, stage entries and working generation, and Git operation markers. Prove all six original local commits remain reachable from the private recovery ref. Reconstruct the original index and worktree in isolation, including distinct staged and unstaged bytes for the same path, tracked deletions, modes and untracked bytes. Leave branch, index and working bytes intact on unsuccessful or interrupted capture. Reopen the same completed capture across restart.
- Rehearse against the exact target and classify already delivered, cancelling, substantive compatible, unrelated and conflicting intent. Explicitly refuse or hold on ambiguity, unsupported operation/state, target movement, incomplete capture or unproved restore. Bounded display paths cannot stand in for recoverable evidence. Preserve a private recovery ref and disclose where saved originals can be recovered. No operator checkout application or publication in this Task.
- Own cascade/workspace/DESIGN.md and cascade-workspace-code for actual capture, reconstruction and rehearsal symbols and their relation to inspect_operator_trunk. Add focused real-Git capture and rehearsal scenarios and a restart or failure trace. For delivery, update only scoped owning DESIGN.md sections and native Structurizr Code nodes for actual source declarations. Keep model, views and source contract synchronized, link pinned implementation, confirm context → container → component → Explore Code, Level up, deep-link restoration and representative pinned source. Verify stale symbol and changed owner handling, check warm navigation reuses the bounded artifact, and record timings, a normal and failure/restart trace, exact revision and limitations in the Task closeout. Keep delivery history in the work record.

## Files likely touched

Workspace Git recovery, its owning design and native Code view, and focused real-Git tests.

## Implementation notes

Deliver the Workspace capture and privately rehearsed result required by Epic criterion 5. Own capture, reconstruction and intent classification in the Workspace Git recovery boundary. Start at inspect_operator_trunk and reuse existing private worktree and fresh target primitives. Return an exact capture and rehearsal contract to the application Task. Use private, local-only storage and recovery refs with a safe operator-facing reference.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
