---
id: task_065_003_002
title: Publish exact leased owner repairs and reconcile interrupted publication
tier: task
status: completed
parent: feat_065_003
children: []
depends_on:
- task_065_003_001
owners:
- swe
skills: []
parent_rev: 1bc2b220cd58a6b9f3311d7571147e25c59b3ca1
created: '2026-12-24'
updated: '2026-12-24'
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
# Publish exact leased owner repairs and reconcile interrupted publication

## Parent Feature

[feat_065_003](../../features/2_active/feat_065_003.md)

## Depends on

- task_065_003_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Acceptance: consume canonical retained Epic/Feature repair action for mechanical zero-turn, scoped one-session semantic and substantial Task lanes. Use actual scoped service publication when supervisor holds credentials; distinguish missing capability, credential, permission/ruleset or transport. No credential text in prompt/log/War Room. Preserve original PR URL/discussion/approval subject to forge policy; do not write target, replace PR or evade protections. Recheck exact owner, action/review generation, scope, checkout cleanliness, remote source and actual target, exact material acceptance obligations and validation candidate immediately before source-lease push; missing/red independent acceptance, changed relevant inputs, failed validation, competing writer, source/target movement, missing/unreadable checkout and denied writes prevent mutation. Changed acceptance routes through existing scoped independent review. Fresh forge evidence reconciles successful prior push after crash without a duplicate mutation; interrupted validation or publication rejoins same action and claim/budget. Cover mandatory Recovery policy including unprotected branch, red tests, workflow/config, skipped/cancelled/pending/stale/missing runs, transport failures and passive/unknown/external/human-approval states, no routine healthy polling model turns. Use actual validation and publisher with deterministic forge/provider transport; real Git concurrent Epic conflict after another active Epic merges to configured trunk, clean advance control, retained completed children, original review and no operator shell. Coordinate Epic 070 shared evidence without making this Feature depend on that journey. 
Primary files cascade/team_review_recovery.py::resolve_owned_review_conflict, local_review_resolution_ready, publish_team_review_resolution; cascade/epic/review_recovery.py and cascade/feature/review_recovery.py::publish_review_resolution; cascade/review_health.py::retry_review_health and cascade/review_validation.py::validate_exact_merge_candidate; relevant lease/policy helpers. Focused tests/test_review_recovery_journey.py and tests/test_review_rebase.py plus targeted production-path checks for interruption at durable stages. Live disposable GitHub operations only under current exact authority; independent verifier owns final live evidence, report unavailable prereqs.
Architecture: cascade-teams-code and cascade-epic-code/cascade-feature-code wrappers, cascade/DESIGN.md shared ownership and tier designs; verify existing component collaborators and container/context boundaries (same runtime, forge, checkout and ledger); update missing relationships and exact normal/refusal/resume flow in owning designs. Reconcile model.dsl/views.dsl/workspace.contract.json, native real sourcePath/sourceSymbol/kind/component; validate model/source/design links and local render, context→container→component→Code, Level up, deep links, representative pinned source opening, stale symbol/ownership controls, warm artifact reuse/render bounds. Report actual evidence and gaps in Task record. No predecessor history/provenance migration or Watchdog convergence changes, no unrelated approvals or guard changes.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
