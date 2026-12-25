---
id: task_063_002_002
title: Preflight product trunk ownership and fence verified Epic closure
tier: task
status: completed
parent: feat_063_002
children: []
depends_on:
- task_063_002_001
owners:
- swe
skills: []
parent_rev: 442c6f9c4e0ab73b00fb4a9252b01144bdc3263d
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
# Preflight product trunk ownership and fence verified Epic closure

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

- task_063_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Implement bounded typed trunk inspection in Workspace using fresh configured target, local/remote heads and ancestry, tracked/staged/untracked paths, conflict/in-progress operations, exact ownership evidence from preceding writer task, and remote acceptance reference where available. Distinguish clean/equal/ancestor, system-only proven drift, operator/mixed/unknown, wrong branch, changed target and conflict; stable material generation and actionable owner/prerequisite; path caps/omitted count and no mutation on observation/refusal.
- Call preflight before Epic review publication (before doc staging/push), finalization and after accepted remote merge through review.ensure_epic_review and Boss epic_complete. Persist exact evidence as separate remote delivery vs local sync in existing Epic review/closure receipts. Keep all existing exact merged-source acceptance, current target CI, physical board, architecture and retirement proofs; no false terminal closure. For proven system-owned drift correct producing authority and use existing non-rewriting, reviewed owner integration to retain commit ancestry when necessary. A normal system-only flow closes with no operator shell intervention; explicit review/approval gates remain. No automatic reset, stash, rewrite, push of main or unrelated commits; unproved/mixed/legacy divergence must fail closed with one actionable operator reconciliation prerequisite.
- Revalidate head/status/remote/board and ownership before any permitted exact FF; concurrent operator changes or target movement preserve all work and return new prerequisite. Retain and recheck same receipt across restart; explicit safe operator reconciliation resumes normal gate. Keep manual/offline contract.
- Design: Workspace synchronization and Boss closeout DESIGN.md, affected Package/Tracking consumer links; source-linked cascade-workspace-code and cascade-boss-code, matching DSL/contract, normal accepted merge, mixed refusal and restart sequences; component relationship if needed. Verify both sides of closeout gate against actual source and REQ-ROOT-CHECK-002. No historical attribution in durable designs.

## Files likely touched
cascade/workspace/{branch_synchronization.py,closeout.py,DESIGN.md}, cascade/tracking.py, cascade/review.py, cascade/boss/{epic_complete.py,epic_close_review.py,DESIGN.md}, existing review receipt types, architecture/target-*/{model.dsl,views.dsl,workspace.contract.json}, tests/workspace, tests/boss, tests/test_tracking_fast_forward.py, tests/test_epic_review_state.py.

## Test plan
Isolated real Git with pinned accepted remote, physical board and CI evidence: clean ancestor/equal, system-only, operator-only, mixed/unknown, clean diverged, wrong branch, conflicts, staged/unstaged/untracked and race injection/restart; verify exact preservation of commits/bytes/index and no push/main rewrite. Existing closeout, publication safeguard and source-contract checks.

## Out of scope
General integration branch auto-repair or weakening verified closeout; paid dispatch and War Room presentation are later tasks. Escalate an unavoidable contract change rather than bypassing the gate.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
