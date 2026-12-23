---
id: task_067_004_013
title: Independently verify final integrated acceptance repairs
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_011
- task_067_004_012
owners:
- swe
skills:
- skills/ui-design/SKILL.md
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
# Independently verify final integrated acceptance repairs

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_011
- task_067_004_012

## Acceptance criteria

- Identify exact admitted integrated candidate, both merge ancestors and final source/design/skill hashes; verify scoped diff and preserve original 001–010, dec_009/010 and historical immutable evidence. No repair edits.
- Execute exact lifecycle rollup and Watchdog refusal tests and confirm original assertions, both rollups, dependency release, Epic closeout, exactly-once/restart and current-generation accepted intended-target proof. Independently check closed-only/missing/stale/mismatched/absent-target negatives and stale model not_approved versus real provider_preflight_blocked (manual/automatic Feature and Task branches; side effect absence).
- All 27 original cases pass with no skip/xfail: 11 priority API, four exact browser lifecycle, seven final reconstruction, five reconstructed design. Execute focused fixture, authority, shared UI/HTTP and negative regressions affected by actual changed files; retain historical evidence and explicit source-label discrepancy/unresolved entries.
- Independently verify original P2/P3 blocked-close text overlap resolved with actual Chromium 1440×900, 720×900, 390×900, exact evidence/copy, context and adjacent bounds, no clipping or overflow, pending/blocked/empty/overlap states, keyboard/focus/hit-test and operational behavior. Retain six production lazy disclosure cases, six responsive tests and K1 evidence, repeat affected checks on this candidate. Record resolved-context pinned UI inputs and critique/audit/rendered evidence; distinguish simulated service from actual browser actions and retain limitations.
- Reconcile final diff against full design/C4 inventory, validate native source closure, representative current context-to-Code navigation, Level up, deep link, pinned source, normal/failure/restart trace and measured warm reuse/render limits (retain prior proof and test relevant current navigation). Report actual results including failures, no material gaps hidden; route dispositions to Feature Lead.

## Files likely touched

- `docs/feature_artifacts/feat_067_004/final-acceptance-verification/` only (report, commands, fixtures/probes/evidence; no product or test changes).

## Implementation notes

Independent verifier owns acceptance, separate from fixture/CSS writers. Consume 008–010 reports, Task005 broad matrix, Task007 K1 and PR359 responsive replay, current candidate and both repair reports. Use explicit UI adapter paths and existing verified tools; no provider install / live forge, no model or immutable snapshot rewrite. Preserve original limitations (single-context review, synthetic provider/forge, browser engine scope, incomplete physical touch/screen reader and broader configured-provider execution). Verify actual local CSS consumer and exact current design. Record actual test runs and refusal reasons; route any material failure for owner disposition.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Exact two nodes from 011 plus focused shared/negative suite in 011/012 reports on integrated candidate.
- `tests/war_room/test_backlog_priority_api.py`; `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow`; `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled`; `tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow`; `tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart`; `tests/architecture/test_final_reconstruction_validation.py`; `tests/architecture/test_reconstructed_design.py`.
- Six responsive tests, actual responsive disclosure replay, K1 focused smoke and relevant prior native/failure probes. Actual blocked-close/browser geometry replays and relevant shared CSS consumers. Source contract and actual navigation/pinned links, compare artifact hashes. Record exact revision, commands/time and evidence.

## Out of scope

Implementation or test patches, approval/authority changes, provider/setup changes, external actions, historical artifact rewriting, completion/issue closure. Report to Feature Lead for acceptance and ordinary managed MR.
