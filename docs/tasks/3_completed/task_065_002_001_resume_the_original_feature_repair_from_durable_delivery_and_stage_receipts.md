---
id: task_065_002_001
title: Resume the original Feature repair from durable delivery and stage receipts
tier: task
status: completed
parent: feat_065_002
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: e8b84be63eb2bdc802481c8c71be899fb60ac64b
created: '2026-12-23'
updated: '2026-12-23'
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
# Resume the original Feature repair from durable delivery and stage receipts

## Parent Feature

[feat_065_002](../../features/2_active/feat_065_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope and acceptance
Own the continuation boundary: cascade/task_rollup.py (_feature_repair_delivery_link, queued_delivery_evidence, delivery_evidence_is_current and queue/merge reconciliation), cascade/feature/repair.py (mark_feature_repair_delivery_pending, resume_feature_repair), cascade/boss/rollup.py (current_feature_obligation), and the actual cascade/review.py poll_feature_reviews, _scoped_repair_publication_pending and ensure_feature_review continuation gate. Inspect existing stage receipts in cascade/watchdog/incidents.py and reservations.py and supervisor sweep wiring; reuse the existing ledger, claims and receipt matcher. Keep history shaping/exact candidate validation changes for the dependent history Task.

- Recover the same original action from exact durable completed Task delivery (TaskMerged and validated deliverable/base/merge evidence) after queue consumption or absence. Preserve a completed child's lifecycle and original action, generation, stable child, claim and finite budget; reject mismatched or stale evidence with typed prerequisites. Reconcile interruptions after delivery and before receipt persistence, including concurrent sweeps.
- Advance Feature 001's bounded owner action directly from durable stage receipts as well as the Task-shaped path. Each completed stage admits the next eligible stage on the next safe supervisor sweep exactly once, without status-only model turns, redundant planning or Task merge, unrelated backlog wait or reset budgets. Red/backoff/refusal survive restart.
- Assess merged-main PR #370 same-generation behavior before changing anything. Reproduce PR #366 early generation binding while the child is running; after exact delivery on generation 2 the existing publisher resumes until exact candidate proof, including restart before push and replay after proof persistence without a second push. Preserve independent acceptance/human review and no new repair Task. History Task provides the exact validated candidate handoff; preserve current publisher guards.
- Reuse evidence only when every pinned input and relevant material fingerprint is proven unchanged/equivalent; changed source/target, acceptance bytes, policy, scope or runtime invalidates affected evidence. No approval inferred from refreshed observations.
- Add focused production-path regression tests using real Git and deterministic forge/provider evidence; no success stubs for admission, delivery, rollup, claim, or publication. Exercise positive, refusal, restart and concurrent paths. Record exact commands/results.

## Architecture acceptance
Reconcile cascade/task/DESIGN.md, cascade/feature/DESIGN.md, cascade/boss/DESIGN.md and any affected Watchdog receipt interface with the implemented source, persisted state, ownership, normal execution and interruption/restart. Existing cascade-landscape, cascade-context, cascade-containers and cascade-team-components retain current actors, supervisor/team/Git and action ledger boundaries; check final diff. Update native cascade-task-code, cascade-feature-code and cascade-boss-code (and cascade-watchdog-code if receipt/sweep ownership changes) with significant exact source links including the queue evidence/continuation, repair delivery binding, review poller and obligation gates. Use real declaration kinds and component ownership; sync model.dsl, views.dsl and workspace.contract.json. Verify context → container → component → Code, Level up, deep-link restoration, pinned source, stale removed/renamed anchors, warm artifact reuse and unchanged render limits; source-contract validation and supported render. Record measured evidence and any unavailable checks explicitly. Keep durable requirements single-owned and work history in Task closeout. No dependency installation, live forge-ref changes or unapproved architecture publication.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
