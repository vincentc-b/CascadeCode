---
id: task_065_002_003
title: Independently verify delivered repair continuation and exact publication history
tier: task
status: completed
parent: feat_065_002
children: []
depends_on:
- task_065_002_001
- task_065_002_002
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 84528062abdc86decb0ca0c958435f4f99ae13e9
created: '2026-12-23'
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
# Independently verify delivered repair continuation and exact publication history

## Parent Feature

[feat_065_002](../../features/2_active/feat_065_002.md)

## Depends on

- task_065_002_001
- task_065_002_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope and acceptance
Independent verification against the exact integrated candidate delivered by both implementation Tasks. Record reviewed revision, commands, outputs and a disposition for every material finding. Use focused existing tests plus high-signal real-Git production-path journeys as needed; no product-code fixes in this Task. If a finding prevents acceptance, route to Feature for a scoped correction and reverify the corrected revision. Use deterministic transport only; do not mutate live refs or install dependencies.

- Independently reproduce PR #342: actual advancing Epic target, true semantic conflict, validated delivered Task (queue entry absent), recovery, history preparation, exact source/target validation and candidate handoff. Check resolved bytes, current active approved source plan/introduction authority, exact pair proof or ancestry, every completed Task and terminal record, unrelated target bytes. Check original identity/generation/claim/validator budget/child preserved and no duplicate Task or operator Git work.
- Reproduce PR #366 early generation binding and PR #370 regression, including child still running, same-generation delivery, restart before push, proof persistence/replay without extra push. Verify bounded Feature 001 owner-action continuation and Task-shaped path, durable stage receipts, one eligible next stage per safe supervisor sweep under concurrency, completed child retains completed boundary while independent acceptance is pending. Inspect exact existing matcher, positive unchanged/equivalent material reuse and source/target/acceptance/policy/scope/runtime invalidation. Check red, dirty, moved or stale inputs fail closed preserving work and typed prerequisites; finite budget/backoff/refusals survive restart.
- Independently exercise mixed ordinary checkpoint equivalent to the committed handoff (repeated ordinary Task trailers, Epic-only history, all accepted signed evidence retained), production prepare_feature_publication/_build_publication_tail/validate_feature_publication; verify ordinary completion to managed review, exact tree, base, Task set, remote lease, and restart. Missing provenance, genuine partial publication, divergence and moved remote must refuse. Trace final exact candidate through board, history and project checks into guarded publisher handoff. Local delivery alone cannot establish verification or forge acceptance.
- Run focused tests/feature/test_publication.py, tests/test_review_publication_safeguards.py, tests/test_late_repair_convergence.py and directly impacted continuation tests; actual integration coverage matters more than duplicating existing tests. Provide independently reproducible evidence and explicitly note unavailable external acceptance.

## Architecture verification
Review final cascade/feature/DESIGN.md, cascade/task/DESIGN.md, cascade/boss/DESIGN.md, cascade/DESIGN.md and affected Watchdog design, parent links and model contract against delivered diff. Verify full C4 stack (cascade-landscape/context/containers/team-components, cascade-feature-code, cascade-task-code, cascade-boss-code, cascade-teams-code and any changed watchdog view) with validated exact source symbols, declaration kinds and ownership, one normal and one refusal/restart trace, persistence and single-owned requirements. Validate model/contract and render; exercise actual context → container → component → Code, Level up, deep-link restoration, pinned source opening, stale renamed/deleted anchors, warm reuse and unchanged render bounds; report measured evidence and any unavailable UI checks as gaps. Confirm no design chronology, duplicate requirement or speculative implementation. Independent verification is a gate, not an authorization to publish live refs.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
