---
id: task_061_005_002
title: Prove integrated recovery and acceptance through production-path lifecycle regressions
tier: task
status: completed
parent: feat_061_005
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 34974a799bc369b512c73d0651286c28f1a82fc3
created: '2026-12-28'
updated: '2026-12-28'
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 09f26c1fd096527894be05b88786750d27b1a6f3
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:e46ec081e39073befd2cd31c27ea2cba642731fdba2a62e40258252129543110
---
# Prove integrated recovery and acceptance through production-path lifecycle regressions

## Parent Feature

[feat_061_005](../../features/2_active/feat_061_005.md)

## Depends on

None.

## Objective

Extend tests/lifecycle/test_approval_to_rollup_scenario.py and .github/workflows/recovery-contract.yml with the required mock end-to-end recovery matrix. Keep the existing clean journey as the control. Use disposable real Git and production dispatch, validation, review, merge, rollup and War Room projections; script only agent decisions and forge responses.

## Observable outcomes

- Cover stale approval and architecture refusal, blocked dispatch and merge, missing/stale validation, a cross-Task regression first seen on integration, rejected review authority, failed independent review, same-head conflict repair replay, changed target, queued-work restart and concurrent retries.
- Each failure asserts persisted reason, owner, next action and War Room state. Repeat unchanged sweeps, simulate restart from persisted state and race duplicate retries; prove no extra merge, validation, render or agent work where the prerequisite is unchanged and no premature publication. Resolve only the authorized prerequisite and prove exactly one continuation with expected review identity and receipts. Missing authorization stays blocked.
- Ensure the Recovery contract CI selects the focused scenarios. Do not mask known Feature 004 wider-suite baseline failures or weaken the accepted review/validation boundaries.
- Inspect the actual integrated source and design owners. Update root DESIGN.md and cascade-delivery-code model, views and source contract only for real significant test entry points or changed relationships; preserve correct source paths, symbols, declaration kinds and component ownership. Route product-runtime findings to original Feature owners.

## Focused verification

Run clean and failure/restart paths locally plus the Recovery contract selection. Verify Git and persisted receipt identities, source-contract validation, supported local render when model changes, context-to-Code navigation, Level up and pinned source for representative new nodes. Record exact delivered revision, results and unresolved gaps.

## Skills

- skills/design/SKILL.md
