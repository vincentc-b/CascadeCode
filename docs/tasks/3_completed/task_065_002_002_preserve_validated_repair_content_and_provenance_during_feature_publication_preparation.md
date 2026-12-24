---
id: task_065_002_002
title: Preserve validated repair content and provenance during Feature publication preparation
tier: task
status: completed
parent: feat_065_002
children: []
depends_on:
- task_065_002_001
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
# Preserve validated repair content and provenance during Feature publication preparation

## Parent Feature

[feat_065_002](../../features/2_active/feat_065_002.md)

## Depends on

- task_065_002_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope and acceptance
Own history shaping and exact candidate validation in cascade/feature/publication.py (prepare_feature_publication, _build_publication_tail, validate_feature_publication, _is_ordinary_checkpoint), cascade/review_validation.py (materialize_exact_merge_candidate, prove_accepted_terminal_history and current evidence matcher); coordinate with the delivered-action continuation Task. Assess merged fixes before modifying product code.

- Reproduce PR #342 with real Git, production repair admission, Task rollup, preparation and validation: advance actual Epic target into a true semantic conflict, deliver the resolved Task before Feature recovery. Pin and preserve resolution bytes, repair-introduction authority, currently approved Feature scope, target ancestry or equivalent exact-pair merge proof, accepted terminal history, every completed Task record and unrelated target paths. Normalization cannot restore the Feature spec to backlog, discard proof, omit completed Tasks, or substitute an unvalidated tree. Check source/target pair, board/history and project validation of final candidate before readiness.
- Retain the committed mixed-checkpoint handoff at docs/epics/2_active/_planning/epic_065_mixed_checkpoint_handoff.md: remote 14318458212eb265f3a2997b27320a142115a2cc, base 8eadbeef38b260022a563020de995a6a879fc718, signed descendant 89533962c, historical Epic-only commit 68d985e79aa7, repeated ordinary Task trailers and 13 accepted receipts. Current _is_ordinary_checkpoint proves completed queue-merge provenance; reproduce equivalent real-Git mixed ordinary checkpoint and normal completion-to-managed-review, verify existing fix or close remaining gaps. Preserve exact tree, Task set, registered base, signed/accepted evidence, original history and exact remote lease. Negative cases: missing/ambiguous provenance, partial/published history, divergent or moved remote, stale lease; absence of registry entry or ancestry alone is insufficient. Replay after interrupted normalization converges; never fabricate recovery refs, rewrite accepted evidence or bypass guards.
- Consume continuation receipt for Task-shaped and bounded owner-action repair on same generation; produce exact candidate and durable continuation for guarded publication successor. Validate/reuse only exact or matcher-proven equivalent material (source/target, tree, acceptance bytes, policy, scope, runtime). Red validation, dirty checkout, movement, stale authority, finite budget/exhaustion or backoff retain work and yield typed prerequisites; no pushes in this slice beyond deterministic isolated forge transport.
- Test existing and new behavior in tests/feature/test_publication.py, tests/test_review_publication_safeguards.py and tests/test_late_repair_convergence.py. Reproduce mixed ordinary and repair histories with production preparation/validation and focused real-Git checks; script only transport and deterministic evidence. Verify interrupted normalization and receipt persistence, exact candidate and no extra child or operator Git work. Record exact commands/results and actual remaining gaps.

## Architecture acceptance
Reconcile cascade/feature/DESIGN.md (history preparation and recovery), cascade/DESIGN.md (shared delivery safety), and affected Boss/Task interfaces with source-linked normal, failure and restart flows, persistence and evidence reuse. Landscape/context and containers retain the same operator, forge, supervisor, repository and ledger; team components retain Feature publication, shared Teams validation and Boss coordination, and check relationships against actual diff. Update native cascade-feature-code and cascade-teams-code (and affected cascade-boss-code only if interface changes) using exact implementation anchors above and significant new symbols with correct declarations and component ownership. Sync model.dsl, views.dsl, workspace.contract.json; validate source contract, supported local rendering and actual navigation from context to Code, Level up, deep-link restoration and pinned source; check removed/renamed source anchors, warm reuse and render bounds. Record measured evidence and limitations. Keep requirements single-owned and delivery history in work record. No dependency installation or live GitHub mutation.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
