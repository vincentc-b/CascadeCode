---
id: feat_065_005
title: Correct accepted-merge closeout fixture and independently reverify Epic 065
tier: feature
status: backlog
parent: epic_065
children: []
depends_on:
- feat_065_004
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-24'
updated: '2026-12-24'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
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
approved_at: '2026-12-24T21:07:09.432302+00:00'
---
# Correct accepted-merge closeout fixture and independently reverify Epic 065

## Parent Epic

epic_065

## Scope

## Outcome

Restore the Epic 065 closeout gate without weakening production reconciliation. Correct the stale Boss test fixture for `tests/boss/test_completion_reconcile.py::test_reconcile_completes_only_after_accepted_merge_reaches_epic_target`, then independently verify the exact integrated candidate and report remaining acceptance blockers.

## Required scope

- Reproduce the current failure on the pinned Epic candidate before editing.
- Update only owned test/support evidence needed to persist a current merged review observation, accepted merge identity, and exact accepted-merge SHA CI policy/results before the target-reachability assertion.
- Preserve the production fail-closed ordering: missing/current-observation refusal precedes accepted-merge and CI proof; stale generation, wrong target, missing identity, wrong SHA, missing/failed checks, and replay must remain refused.
- Keep implementation and independent verification in separate Tasks/owners. The verifier must run the exact focused node plus the bounded related completion-reconciliation/Boss closeout scope on the exact integrated candidate and confirm once-only completion across replay.
- Reconcile the final diff against Boss/Watchdog DESIGN.md and native Code views. Expected architecture impact is no diagram or design change because the correction is fixture-only; any production/source change requires a new architecture disposition before delivery.
- Preserve the completed Feature 004 audit, all Feature 001/002 recovery identities, and existing provenance, live GitHub, UI, human, accepted-CI, F1-F5 and recovery-authorization gates. Report each separately; do not infer Epic acceptance from the focused fix.

## Acceptance evidence

Return exact implementation and verifier commit/tree IDs, commands and outcomes, first causal divergence from the audited candidate, negative-control results, `git diff --check`, final changed-path inventory, and a clear remaining-gates disposition. Do not reopen completed Tasks or change admission timeouts.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
