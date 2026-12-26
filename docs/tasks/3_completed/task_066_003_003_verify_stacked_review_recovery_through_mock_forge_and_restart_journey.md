---
id: task_066_003_003
title: Verify stacked review recovery through mock forge and restart journey
tier: task
status: completed
parent: feat_066_003
children: []
depends_on:
- task_066_003_002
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
# Verify stacked review recovery through mock forge and restart journey

## Parent Feature

[feat_066_003](../../features/2_active/feat_066_003.md)

## Depends on

- task_066_003_002

## Acceptance criteria

- At the delivered implementation revisions, a mock forge journey proves retained/deleted predecessor refs, lagging closure, native retargeting, movement between selection and publication, exact original source/merge, current CI, restart and duplicate suppression.
- Open, wrong-target, unmerged, unavailable, contradictory and stale-green observations block with inspectable prerequisites.
- Validate source contract and supported local render; trace normal and failure/restart against source; verify context → container → component → Code, Level up, deep-link restoration and representative pinned source opening across Teams, Boss, Watchdog and Workspace. Record gaps and route material implementation corrections to the owning Task.

## Files likely touched

- tests/test_stacked_review_recovery.py and related high-signal journey tests; architecture and DESIGN.md files only if verification reveals an owned documentation correction.

## Implementation notes

Independent verification against delivered Task 001 and 002 revision. Add high-signal mock forge journey for retained/deleted predecessor refs, locally lagging closure, target movement between selection/publication, native PR retarget, exact original source/merge, current CI, canonical completion, restart and duplicate release. Assert safe blocking for open, wrong-target, unmerged, unavailable, contradictory and stale-green observations. Validate source contract and supported local C4 render, trace normal and failure/resume against code, and verify context→container→component→Code navigation, Level up, deep links and representative pinned source opening for Teams/Boss/Watchdog/Workspace. Route material implementation gaps to owning Task; do not silently fix another Task's scope.

## Skills

- skills/design/SKILL.md

## Test plan

- Run the high-signal mock forge journey at the delivered revision, plus source-contract validation and supported local C4 render.
- Record actual navigation, source-link and trace checks with limitations in the Task closeout.

## Out of scope

- Implementing another Task's product-source corrections or treating a successful render alone as architecture verification.
