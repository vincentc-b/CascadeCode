---
id: task_066_003_001
title: Prove original stacked review and reconcile target under ref races
tier: task
status: completed
parent: feat_066_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: bf47c266a8a3429823090ebff8a5f03f705d5cce
created: '2026-12-26'
updated: '2026-12-26'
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
---
# Prove original stacked review and reconcile target under ref races

## Parent Feature

[feat_066_003](../../features/2_active/feat_066_003.md)

## Depends on

None.

## Acceptance criteria

- The original PR URL, source branch/SHA, target, accepted merge SHA and generation remain pinned through reconciliation; a fresh forge snapshot and exact Git object/ancestry proof support retained and deleted predecessor refs and lagging local closure.
- Native retargeting preserves the original PR identity and source. A target or head move between selection and publication yields a typed, inspectable wait until reobserved; open, wrong-target, unmerged, unavailable and contradictory evidence never releases.
- Teams and Workspace DESIGN.md, native Code views and source contract identify the final entry points with correct declaration kinds and resolvable source links; normal and failure/restart paths agree with code.

## Files likely touched

- cascade/stacked_dispatch.py; cascade/review.py; relevant exact Git-object reader in cascade/workspace/; cascade/DESIGN.md; cascade/workspace/DESIGN.md; architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl and workspace.contract.json; focused tests.

## Implementation notes

Implement fresh original PR identity, exact source and merge, native retarget and local/remote ancestry proof with retained or deleted predecessor refs and lagging local closure. Preserve original pins; typed waits for open, wrong-target, unmerged, unavailable or contradictory evidence. Reconcile cascade-teams-code and cascade-workspace-code, workspace.contract.json, cascade/DESIGN.md and cascade/workspace/DESIGN.md against actual source symbols; verify source links, context→Code navigation and normal/failure paths. Focused stacked dispatch/review tests.

## Skills

- skills/design/SKILL.md

## Test plan

- Run focused stacked dispatch/review tests with mock forge states and both ref-presence cases.
- Validate source contract and supported local render; inspect source links and context-to-Code navigation for changed Teams/Workspace nodes.

## Out of scope

- New review identity, status store or predecessor ref recreation.
