---
id: task_065_006_002
title: Independently verify Boss closeout on the exact integrated Feature commit and tree
tier: task
status: completed
parent: feat_065_006
children: []
depends_on:
- task_065_006_001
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
# Independently verify Boss closeout on the exact integrated Feature commit and tree

## Parent Feature

[feat_065_006](../../features/2_active/feat_065_006.md)

## Depends on

- task_065_006_001

## Acceptance criteria

Independent verifier must identify the supervisor-integrated Feature HEAD and tree before and after testing in a clean matching checkout. Refuse drift or mismatched runtime. Exercise tests/boss/test_rollup.py and tests/watchdog/test_parent_lifecycle_postcheck.py. Compare loaded module path and selector behavior to pinned source. Distinguish the existing older waiting guard from older nonwaiting fallback. Cover latest waiting, active, blocked, refused and superseded phases. Test both row orders, persisted restart and repeated stale callbacks. Waiting 1 plus superseded_unexecuted 2 refuses 1 as repair_generation_superseded. Neither grants queue, execution, publication, delivery or verification. Require independent accepted_original_review_proven for original closure, preserve verified repair and normal no-action cases. Vary missing/stale approval, URL, route, source/target heads, generation/action, unreachable merge, absent or failed exact merge-SHA CI, missing completion event and stale/missing independent postcheck individually. Check refusal at the owning gate, safe event recovery and no duplicate effects. Preserve all Epic holds. Record commands, counts, commit/tree and gaps.

## Files likely touched

Read-only candidate. Persist Task evidence, allowing a report-only Markdown artifact if required for delivery.

## Implementation notes

Review actual diff against cascade/{boss,feature,watchdog}/DESIGN.md and model.dsl, views.dsl and source contract. Check cascade-boss-code ownership and both rollup.py source anchors, stale symbols, local render when supported, Explore from context through Code, Level up, deep-link reload and pinned source. Record limitations and route material gaps to Feature Lead.

## Test plan

Rerun focused suites independently and inspect durable replay and negative assertions. Report precise candidate identity, commands, results and disposition. Invalidate on candidate change.

## Out of scope

Product edits, snapshot updates, live recovery or publication.

## Skills

_(none)_
