---
id: task_063_002_001
title: Correct lifecycle and architecture evidence writer ownership and preserve exact provenance
tier: task
status: completed
parent: feat_063_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: ac338bc8d1c337538bef702e49b3e916eaab5df6
created: '2026-12-11'
updated: '2026-12-11'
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
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
---
# Correct lifecycle and architecture evidence writer ownership and preserve exact provenance

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Trace actual writers that can dirty or advance product trunk during automated activation, dispatch, completion, board lifecycle and architecture review: epic/activation.py pointer commits vs snapshot activation, watchdog/dispatch.py relocation deletion commits, board/store.py and mutation-owner resolver, boss/epic_complete.py pointer completion, ArchitectureReviewStore default path/read/write and epic/impact_decisions.py direct reader. Record concrete writer, destination, operation and authority. Correct actual automated paths to persist live lifecycle in owned integration/tracking checkouts and mutable runtime architecture review state in existing durable workspace authority; maintain read projections and accepted revision-pinned architecture publication, migration/replay and split tracking behavior. Preserve offline/manual workflow where applicable.
- No automatic product-trunk commits/files from normal system-only automated lifecycle operations. System classification must require exact operation and destination plus matched commit/tree or file digest evidence; no heuristics based on path, author or message. Reuse canonical registry/receipts; do not introduce parallel lifecycle truth. Existing mixed, dirty or legacy state without proof is retained exactly, never overwritten or silently auto-migrated. Reconcile proven runtime data in the designated owner without erasing accepted/pinned review evidence.
- Real Git tests reproduce misplaced lifecycle commits and dirty review evidence, demonstrate corrected normal flow, restart/idempotency and preservation of pre-existing mixed edits, including split tracking and unchanged review gate authority.
- Design: Board and Workspace owning DESIGN.md and impacted Epic/Supervisor interface if needed; source-linked cascade-board-code and cascade-workspace-code, matching DSL and source contract. Document authoritative destinations, provenance, normal and restart/failure flow with stable requirement IDs linking REQ-ROOT-CHECK-002. Record landscape/container no-change reason if boundaries unchanged. No delivery-history narration.

## Files likely touched
cascade/board/{store.py,DESIGN.md}, cascade/workspace/{integration_worktree.py,architecture_review.py,DESIGN.md}, cascade/epic/{activation.py,impact_decisions.py}, cascade/watchdog/dispatch.py, cascade/boss/epic_complete.py as writer trace warrants; architecture/target-*/{model.dsl,views.dsl,workspace.contract.json}; tests/board, tests/workspace, tests/epic, tests/watchdog. Restrict implementation to evidenced writers and necessary consumers.

## Test plan
Focused real-Git writer/ownership and architecture acceptance/registry migration regressions; board uniqueness and approved pinned lineage; actual model source-contract validation. Record exact commands and limits.

## Out of scope
New scheduler, trunk synchronization/publish gates (next task), team liveness adapter and UI. No operator reset/stash/rewrite, force push, accepting new approval or replacing pinned snapshots.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
