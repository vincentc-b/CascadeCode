---
id: task_067_004_008
title: Repair isolated provider fixtures for priority API and browser lifecycle
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_007
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 95bccd308bf057bd329bc7cde3a9252a861c4bb3
created: '2026-12-22'
updated: '2026-12-22'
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
# Repair isolated provider fixtures for priority API and browser lifecycle

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_007

## Acceptance criteria

- Reproduce issue #360 and each exact #362 lifecycle setup failure on the admitted baseline, capture actual structured refusal reason/preflight evidence and root cause per node, with sensitive data excluded.
- Deterministic fixture-local provider configuration and discovery evidence precedes real approval and activation; reuse existing tests/support.py helpers as appropriate, preserve admission and receipts, no production provider launch or fake successful activation.
- All eleven priority API cases execute and pass, covering current projection, stale clients, invalid membership and malformed requests. All four named browser lifecycle nodes execute and pass; preserve live fixture HTTP/board/branch sync and Open Reviews/Epic Close Review behavior including refresh, navigation, busy state and restart.
- Shared helper callers and existing approval/preflight refusal and restart behavior remain valid. Report source revision, changed files, exact commands and outputs, actual browser evidence, fixture limitations and concrete design/C4 no-change rationale. If root cause requires production changes, return evidence and await owning scope disposition.

## Files likely touched

- `tests/war_room/test_backlog_priority_api.py`
- `tests/war_room/test_branch_sync_browser_flow.py`, `tests/war_room/test_branch_sync_api.py` (shared _active_stack and direct callers only)
- `tests/lifecycle/scenario.py`, `tests/lifecycle/conftest.py`, `tests/lifecycle/test_scenario_setup.py`, `tests/lifecycle/test_open_reviews_browser_flow.py`, `tests/lifecycle/test_epic_close_review_browser_flow.py` (fixture setup/callers only as needed)
- `tests/support.py` if existing helper requires narrowly scoped test-only adjustment; coordinate direct callers and preserve existing contracts
- `docs/feature_artifacts/feat_067_004/provider-fixture-repair/` (refusals, report, evidence)

## Implementation notes

Issue #360/#362, Epic dec_005 and Feature dec_011. Start with current completed 001–007 and accepted PR359. Use temporary repository and monkeypatch configuration, inventory and compatibility via configure_dispatch_provider/accepted_activation_selection as applicable; maintain real approve_feature, activate_epic, current preflight and lifecycle events. Existing quiet boot fixture remains isolated. Full refusal for shared lifecycle activation may differ from branch-sync preflight; inspect before assuming same root cause. Scope UI adapter verification to already-approved Operate Board branch sync, Open Reviews and Epic close review surfaces; preserve real browser tests and existing visual system, no product UI edits. Verify actual test flow and distinguish simulated provider from live provider execution. Trace approvals.py, watchdog/dispatch.py, current persisted accepted selection and receipt, relevant HTTP and dashboard views/designs. Document concrete no-change reasons for model/design from actual diff.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Before and after: `python -m pytest -q tests/war_room/test_backlog_priority_api.py` (11 cases).
- Exact four: `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow`, `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled`, `tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow`, `tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart`.
- Focused shared regression: `tests/war_room/test_branch_sync_api.py`, `tests/lifecycle/test_scenario_setup.py`, `tests/test_approval_selection_gate.py`, `tests/watchdog/test_accepted_selection_lifecycle.py`; additional direct callers only if changed helper warrants. Actual pytest pass/skip/failure counts, no skipped or xfailed required cases.

## Out of scope

- Production source, API/authority changes, live provider config/install, bypass of preflight/approval/activation, replacement browser stubs or weakened assertions.
- Historical reconstruction repair, snapshots, new visual work, repeating unrelated independent UI proof; preserve completed Tasks and responsive/K1 acceptance.
