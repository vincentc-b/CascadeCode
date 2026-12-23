---
id: task_067_004_011
title: Repair lifecycle rollup and Watchdog refusal fixture contracts
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_010
owners:
- swe
skills: []
parent_rev: a0ba06edc500da456c2989c985000d30f0cc7688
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
---
# Repair lifecycle rollup and Watchdog refusal fixture contracts

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_010

## Acceptance criteria

- Reproduce both exact failures on admitted baseline and record typed refusal, event/checkpoint/branch state and source revision. Preserve closed-only review refusal.
- Full lifecycle node executes original assertions through both Feature review/rollups, dependent dispatch, exactly-once events, Epic completion and restart. Use current-generation accepted review proof and real local Git intended-target ancestry at established deterministic isolated forge/acceptance observation boundaries. Verify missing/stale/mismatched acceptance and absent target block integration; exercise actual canonical rollup and dependency gates.
- Feature stale approval after post-approval model mutation returns not_approved for both human and automatic dispatch with no effects. Separately exercise provider_preflight_blocked using current approved selection and changed deterministic inventory/capability evidence. Verify original Feature role/check/identity, automatic/manual parity, backlog and no side effects. Restore valid approval and inventory for positive dispatch, exercise actual Task branch rejection including automatic/manual parity and no event/transition.
- Retain deterministic test isolation, precise findings, original assertions and existing shared-helper behavior. Record actual test counts/commands, failure evidence, current receipt/ancestry and no-change architecture rationale. Route evidenced production defects to Feature Lead before any scope change.

## Files likely touched

- `tests/lifecycle/test_approval_to_rollup_scenario.py`
- `tests/lifecycle/scenario.py`, `tests/lifecycle/conftest.py`, `tests/lifecycle/test_scenario_setup.py` only if necessary to share isolated fixture contracts
- `tests/watchdog/test_provider_dispatch_preflight.py`
- `tests/support.py` only for narrowly necessary reused deterministic fixture support, with direct caller regressions
- `docs/feature_artifacts/feat_067_004/final-fixture-repair/`

## Implementation notes

Epic dec_012 and Feature dec_012. Task010 REPORT plus followup evidence distinguishes closed=true legacy_unverified from accepted current generation and model mutation not_approved from actual provider unavailability. Inspect existing tests/feature/test_review_generations.py and tests/test_feature_delivery_consumer_gates.py patterns; avoid forging gate outcomes or directly appending completion events to pass full scenario. Use actual review observation/reconciliation and local Git proof; explicit terminal closure allowed only for its existing setup-level scenario, not full rollup. Trace approvals.py approve_feature/_require_approval_selections, watchdog/dispatch.py dispatch_feature/dispatch_task, review.py feature_delivery_view/_accept_current_review_generation, completion_reconcile.py reconcile_completion_with_prompts and intended-target evidence; record normal/refusal/restart and owning DESIGN/C4 review. Existing production gate and prior artifacts remain authoritative. Task012 separately owns CSS.

## Skills

None.

## Test plan

- Before/after: `python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario tests/watchdog/test_provider_dispatch_preflight.py::test_feature_and_task_dispatch_reject_before_transition`.
- Run complete `tests/watchdog/test_provider_dispatch_preflight.py`, `tests/lifecycle/test_scenario_setup.py`, `tests/test_approval_selection_gate.py`, `tests/watchdog/test_accepted_selection_lifecycle.py`, relevant `tests/feature/test_review_generations.py` and `tests/test_feature_delivery_consumer_gates.py`, plus changed shared-helper direct callers including exact four browser lifecycle nodes from 008 where affected. Preserve all 27 original acceptance cases for independent integrated rerun. No required skips/xfails.

## Out of scope

Production source, design/model, live provider setup, weakened gates/assertions, fake activation/acceptance, terminal-closure substitution, historical artifacts, CSS and UI changes, unrelated fixtures.
