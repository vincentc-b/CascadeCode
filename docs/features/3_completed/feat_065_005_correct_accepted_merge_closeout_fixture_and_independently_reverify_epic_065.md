---
id: feat_065_005
title: Correct accepted-merge closeout fixture and independently reverify Epic 065
tier: feature
status: completed
parent: epic_065
children:
- task_065_005_001
- task_065_005_002
depends_on:
- feat_065_004
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 465a3dd6a6c9bfac662e97c0d8c17b4a75fc7de4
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

Epic candidate `afc3e23016c39ad764a11f0b291d0a9e82ff062f`, tree `524f11ea017f317b7d7c2022aafd2957e00884a4`, pins the fixture, designs, model and source. The Lead reproduced the empty completion list after advancing the target.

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

The fixture binds a current merged observation to the persisted review generation, route, accepted identity and exact merge/observed-target CI policy and results.

## API contracts

Use the existing review registry, exact result receipt, applicable approval gates and registered Epic target. Preserve real proof functions.

## Logic flow

```mermaid
flowchart TD
  Read[Read persisted review] --> Obs{Current merged observation?}
  Obs -->|No| Refresh[Request fresh observation]
  Obs -->|Yes| Proof{Exact identity and result proof?}
  Proof -->|No| Wait[Withhold completion]
  Proof -->|Yes| Target{Accepted merge on intended target?}
  Target -->|No| Wait
  Target -->|Yes| Complete[Record completion once]
  Complete -->|Replay| Read
```

## Task breakdown
1. task_065_005_001 owns setup in the named node. Preserve all three assertions and real proof gates.
2. task_065_005_002 depends on Task 001. Independently verify the integrated commit/tree, the full test module and related controls in `tests/boss/test_rollup.py`. Inspect emitted events on replay. Return failures to the implementation owner.

## Architecture review

The source contract at the pinned candidate validated with 639 elements, 900 relationships and 25 views. Model references are `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace.dsl,model.dsl,views.dsl,workspace.contract.json}`.

| Views | Owner and impact |
|---|---|
| cascade-landscape, cascade-context | The fixture represents the existing forge and operator roles. |
| cascade-containers | Test data uses the existing supervisor, review registry and Git checkout. |
| cascade-supervisor-components, cascade-team-components | Boss owns completion and Watchdog owns the required-check evidence contract. |
| cascade-boss-code, cascade-watchdog-code | Existing source bindings cover `cascade/review.py::_apply_review_observations`, actual accepted identity and `cascade/watchdog/incident_postcheck.py::_required_checks`. The fixture adds no implementation symbol. |

`cascade/completion_reconcile.py::reconcile_completion` rereads persisted review state. The first divergence in `_apply_review_observations` is the missing current observation. A closed row requests `refresh_merge_observation` before accepted-identity and result checks. Target inclusion then gates completion and replay emits no second event. The shared `cascade/DESIGN.md`, `cascade/boss/DESIGN.md` (REQ-BOSS-CLOSEOUT-001, DEC-BOSS-CLOSEOUT-001) and `cascade/watchdog/DESIGN.md` already describe these interfaces and restart gates. Task 002 must compare the final diff to the reviewed designs, model and source anchors.

## Risks & upward questions

Report the shared Boss failures, original-bound contention and native navigation evidence alongside the separately listed Epic holds. Escalate any need for production changes before editing.

## Decision log

None yet.

- `dec_001` · 2026-12-24 · Feature Architect · **Architecture review**
  Chose Limit the correction to setup in the failing Boss fixture and assign independent integrated verification to Task 002..
  Rationale: The fixture lacks the current merged observation before the identity, CI and target gates. Existing Boss and Watchdog designs and Code views describe the production path, persistence and replay.
  Honors: Epic dec_045/046, current architecture, negative controls and outstanding Epic acceptance gates..

## Closeout

Completed child work: `task_065_005_001` (Correct accepted-merge evidence in the Boss target-reachability fixture), `task_065_005_002` (Independently verify integrated Boss closeout candidate and report Epic holds).
