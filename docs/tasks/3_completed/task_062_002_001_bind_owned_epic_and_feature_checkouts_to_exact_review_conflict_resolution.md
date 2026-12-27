---
id: task_062_002_001
title: Bind owned Epic and Feature checkouts to exact review conflict resolution
tier: task
status: completed
parent: feat_062_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 1756f196657efa3f7bae16f547babe0d58980803
created: '2026-12-09'
updated: '2026-12-09'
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
---
# Bind owned Epic and Feature checkouts to exact review conflict resolution

## Parent Feature

[feat_062_002](../../features/2_active/feat_062_002.md)

## Depends on

None.

## Acceptance criteria

- Prove both registered owner routes can produce a clean resolution containing both observed commits. Reject stale heads, a dirty or wrong checkout, cancellation and unauthorized paths before any write. On restart preserve unresolved edits and recheck the original authority.
- Reconcile the owning designs, behavior diagram and affected native Code views named in the Feature inventory with the implemented diff. Record source-contract validation, render, Explore, Level up, deep-link restoration, pinned source and warm reuse evidence for changed views. Record a specific reason for each unaffected level.

## Files likely touched

- `cascade/epic/review_recovery.py`
- `cascade/feature/review_recovery.py`
- `cascade/team_review_recovery.py`
- `cascade/review_rebase.py`
- `tests/test_resolution_actions.py`
- `tests/test_review_rebase.py`
- `cascade/epic/DESIGN.md`
- `cascade/feature/DESIGN.md`
- `cascade/DESIGN.md`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json`

## Implementation notes

Implement the owner-side conflict-resolution path for registered Epic and Feature teams. Fetch and pin the original review URL, source/target route and heads; verify canonical owner, active/cancelled state, approval, single writer, clean checkout and authorized conflict paths before mutation. Preserve unrelated or dirty paths and semantic conflicts for owner decision. A resolved source must contain both observed heads and retain accepted terminal history. Cover normal, stale/dirty, cancellation, wrong-owner and restart scenarios with focused integration tests. Reconcile cascade/epic/DESIGN.md, cascade/feature/DESIGN.md and cascade/DESIGN.md as affected; update cascade-epic-code and cascade-feature-code source-linked nodes and their source contract, with normal/failure/restart flow and Explore/Level up/source-link verification.

## Skills

_(none)_

## Test plan

Exercise both owner routes in temporary Git repositories, including a semantic conflict and interrupted resolution.

## Out of scope

Changes to dependency installation, forge credentials or unrelated review routes.
