---
id: task_061_001_008
title: Measure matched short-clean Task instrumentation overhead
tier: task
status: completed
parent: feat_061_001
children: []
depends_on:
- task_061_001_007
owners:
- swe
skills: []
parent_rev: 61d89448ae1743085e500d9c9a015a96c92f2b59
created: '2026-12-27'
updated: '2026-12-27'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
---
# Measure matched short-clean Task instrumentation overhead

## Parent Feature

[feat_061_001](../../features/2_active/feat_061_001.md)

## Depends on

- task_061_001_007

## Acceptance criteria

- A supported on/off setting at one pinned candidate revision suppresses only instrumentation observation work; normal Task delivery, authorization and attempt fencing remain identical. Focused tests cover both paths and failure/restart behavior.
- Repeated matched short-clean full Task deliveries retain raw wall times, invocation counts, revision, provider/model, host, dependency, validation and forge fingerprints, and unmatched/failure labels. Report observed median overhead against the <=5% threshold; fixture_only evidence cannot satisfy it.
- Reconcile Task/Agent DESIGN.md and the affected native Code view, model source contract, declaration kinds and pinned source links for actual new entry points. Verify context to Code navigation and Level up. If sanctioned full deliveries are blocked, record the precise blocker and leave the threshold unverified.

## Files likely touched

`cascade/task/execution.py`, any actual instrumentation configuration entry point, focused tests, `cascade/task/DESIGN.md`, affected Agent design, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}`, and raw measurement evidence. Confirm actual model paths before editing.

## Implementation notes

Own the Feature's short-Task overhead evidence after Task 007 lands. Add the smallest supported instrumentation enabled/disabled configuration at one pinned candidate revision; the disabled mode must suppress observation work without skipping provider calls, forge steps, validation, review handoff or other delivery stages. In an isolated test workspace, run repeated representative short-clean full Task deliveries under both settings with the same inputs, provider/model, host, dependencies, validation command and forge configuration. Existing sanctioned provider/forge credentials and test resources may be used for these isolated measurement deliveries; do not publish or merge a measurement result to product trunk. Retain raw start/end wall times, invocation counts, revision and configuration fingerprints, failures and unmatched runs. Compute the median on/off overhead and compare it to the Feature's <=5% threshold; never infer that threshold from the ledger fixture. Keep the prior fixture labeled microbenchmark/fixture_only. Focused tests must show the disabled path preserves delivery behavior and attempt fencing. Reconcile affected Task/Agent design and native Code/source contract with actual configuration entry points; verify source links and normal/failure/restart semantics. If full provider/forge delivery cannot run with existing sanctioned access, report the precise blocker and leave the threshold unverified for Feature review. Task 005 independently checks this evidence at the integrated revision.

## Skills

_(none)_

## Test plan

Run focused on/off equivalence, attempt-fencing and restart checks; validate source contract and supported C4 rendering; run matched isolated short-clean full-delivery pairs and retain raw receipts. Independent Task 005 reviews the integrated result.

## Out of scope

War Room UI, ten-scenario final improvement comparison, production publication or merge of measurement deliveries.
