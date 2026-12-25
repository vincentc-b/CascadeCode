---
id: task_065_006_001
title: Select the latest durable generation in both Boss closeout paths
tier: task
status: completed
parent: feat_065_006
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: b9420311c2003faa77906724a35f841fda01b2c7
created: '2026-12-25'
updated: '2026-12-25'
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
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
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
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
---
# Select the latest durable generation in both Boss closeout paths

## Parent Feature

[feat_065_006](../../features/2_active/feat_065_006.md)

## Depends on

None.

## Acceptance criteria

Exercise tests/boss/test_rollup.py and tests/watchdog/test_parent_lifecycle_postcheck.py. Compare loaded module path and selector behavior to pinned source. Distinguish the existing older waiting guard from older nonwaiting fallback. Cover latest waiting, active, blocked, refused and superseded phases. Test both row orders, persisted restart and repeated stale callbacks. Waiting 1 plus superseded_unexecuted 2 refuses 1 as repair_generation_superseded. Neither grants queue, execution, publication, delivery or verification. Require independent accepted_original_review_proven for original closure, preserve verified repair and normal no-action cases. Vary missing/stale approval, URL, route, source/target heads, generation/action, unreachable merge, absent or failed exact merge-SHA CI, missing completion event and stale/missing independent postcheck individually. Check refusal at the owning gate, safe event recovery and no duplicate effects. Preserve all Epic holds. Record commands, counts, commit/tree and gaps.

## Files likely touched

cascade/boss/rollup.py, tests/boss/test_rollup.py and tests/watchdog/test_parent_lifecycle_postcheck.py

## Implementation notes

### Recovery after host restart

Resume from the existing deliverable 64491f111 on the registered Task branch. The provider inventory now matches the approved selection again. Verify the loaded runtime and the actual diff before doing any further work. Preserve the committed implementation and both test files, including tests/watchdog/test_parent_lifecycle_postcheck.py. Run the focused suites on the retained checkout and complete the normal final validation and merge handoff against the current Feature head. Do not repeat the expensive browser render concurrently with validation. The separate independent verifier must check the integrated candidate. No changes to the Epic, other branches, approval or recovery ledgers.

### Selector requirements

Reproduce baseline first. In _current_open_review_postcheck_matches and current_feature_obligation scope actions then take numeric max before phase classification. Preserve other routes, existing API and independent proof checks. Reconcile cascade/boss/DESIGN.md and cascade-boss-code against final diff. Any new significant symbol requires native Function metadata, exact source path/symbol, owner, contract validation and navigable pinned source.

## Test plan

Validate the C4 source contract and check Explore through Code, Level up, deep links and pinned source. Run the focused matrix above before and after. Report exact integrated handoff.

## Out of scope

Ledger mutation, production recovery and Epic publication.

## Skills

_(none)_
