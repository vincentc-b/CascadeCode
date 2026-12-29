---
id: task_061_005_003
title: Measure matched integrated deliveries and short-Task overhead
tier: task
status: completed
parent: feat_061_005
children: []
depends_on:
- task_061_005_001
- task_061_005_002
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
# Measure matched integrated deliveries and short-Task overhead

## Parent Feature

[feat_061_005](../../features/2_active/feat_061_005.md)

## Depends on

- task_061_005_001
- task_061_005_002

## Objective

Measure the final integrated candidate against the pinned pre-change baseline using the delivered raw capture and regression harness. Own the >=25% improvement and <=5% short-clean instrumentation overhead evidence, plus the supported real end-to-end run attempt. Do not change thresholds or use a fixture-only proxy.

## Observable outcomes

- Pin exact candidate and baseline revisions and matching scenario inputs, provider/model, runner/host, dependencies, validation command/configuration, renderer/cache and contention. Capture at least ten eligible matched **full-delivery** pairs across the declared cohorts. Keep unmatched, partial, failed, fixture-only and shared evidence with explicit exclusions. Recheck baseline replay against the pinned original revision; do not infer missing historical timing.
- Retain raw wall start/end times and stage intervals with measured/estimated/unknown and overlap labels; retries, merge attempts, test/render calls, agent turns, cache state and environment fingerprints. Derive eligible sample size, missing-data count, median, nearest-rank p95 and population variance by cohort and overall without double counting overlapping intervals. State the observed >=25% avoidable wait/repeated-work disposition.
- At one pinned candidate revision, run repeated matched short-clean full deliveries with CASCADE_TASK_JOURNEY_OBSERVATIONS enabled and disabled. Confirm identical delivery/authorization behavior and calculate median overhead against <=5%. Keep Feature 001's microbenchmark and Feature 003's one-pair samples separate.
- Attempt a supported real provider/forge end-to-end run only with existing sanctioned access and run authorization. Preserve exact real receipts, or state the unavailable prerequisite and leave real-run acceptance unverified. Do not publish or merge measurement work to product trunk.
- Put raw evidence, commands, exclusions, statistics and threshold decisions in a reviewable Task artifact. Reconcile any actual test harness Code view/source contract changes with Task 001/002 and root design; route production findings to original owners.

## Focused verification

Recompute statistics from raw records independently of summary output; inspect a clean and refused/restarted full delivery; check on/off equivalence, exact revisions and receipt identities. Run focused regression and C4 source-contract checks for changed test code. Record actual environment, limitations and results.

## Skills

- skills/design/SKILL.md
