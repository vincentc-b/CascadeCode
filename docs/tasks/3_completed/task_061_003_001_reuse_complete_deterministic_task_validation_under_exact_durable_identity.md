---
id: task_061_003_001
title: Reuse complete deterministic Task validation under exact durable identity
tier: task
status: cancelled
parent: feat_061_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: c4c95697c16503fec840cb76b7f931ad829719fb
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
cancellation_reason: 'Feature requested replacement by task_061_003_004. The installed-package regression passes, but the selected-test import closure still misses aliased dynamic imports and can reuse stale green evidence. At 05f5f3a, a test containing `from importlib import import_module as load; load("testonly_dep")` makes `_selected_import_roots(..., ["pytest", "test_alias.py"])` return only `[''importlib'']`. `_call_name` checks `import_module`/`importlib.import_module` but not `load`, so the test-only distribution''s bytes are absent from the identity. Changing testonly_dep after a passing run can then hit the prior receipt, contrary to the Task/Feature fail-closed acceptance. Conservatively refuse reusable identity for aliased or otherwise unprovable dynamic imports (or prove and hash their targets), and add a focused regression that changes such a dependency across a repeat/restart and confirms a physical run or refusal. Focused suite: `PYTHONDONTWRITEBYTECODE=1 /opt/conda/bin/python3.12 -m pytest -q -p no:cacheprovider tests/task/test_validation_reuse.py` passed 11 tests in 90.95s; this case is untested.'
cancelled_at: '2026-12-27T21:27:40.142729+00:00'
cancellation_request_id: task-review:task_061_003_004
cancellation_step: complete
---
# Reuse complete deterministic Task validation under exact durable identity

## Parent Feature

[feat_061_003](../../features/2_active/feat_061_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal
Implement exact, durable reuse of complete passing deterministic Task validation through the existing supervised runner and Task execution/action ledger. Keep the existing merge-final-validation pair and review-validation coverage separate.

## Owned source and design
`cascade/task/git_tools.py`, `cascade/task/execution.py`, `cascade/task/wiring.py` and a focused Task-local helper only if necessary; focused tests under `tests/task/`. Own `cascade/task/DESIGN.md` and the native `cascade-task-code` source contract/view changes for new or changed symbols. Touch `cascade/review_validation.py` only if focused compatibility tests prove a necessary narrow fix; coordinate any cross-owner design change in the Task closeout.

## Acceptance
- Versioned JSON-safe identity includes Task id, clean committed source SHA/tree, required Feature base SHA, full argv and selected test scope, effective validation config/policy, interpreter executable digest, dependency/import and environment identity. Store full identity beside fingerprint and complete result; unknown identity fails closed to fresh execution or refusal.
- Revalidate all inputs and current head pair on each hit. A policy-marked mandatory-fresh command always runs. Preserve ordinary `swe_run_tests` result shape and `final_validation` pair only for a matching clean deliverable.
- Join simultaneous exact eligible calls under the existing lifecycle lock/lease; changed material gets a distinct operation. Atomically settle passing results, bound retention and recover an orphan within existing retry/attempt policy. Failed, partial, timed-out and interrupted work never becomes a reusable pass.
- Focused tests independently change each identity input, test A–B–A, dirty/absent deliverable, mandatory freshness, deterministic red, interruption, concurrent joining, changed request and restart. Verify no extra test invocation on a valid warm hit and no green receipt on refusal. Preserve review matcher and required CI boundaries.
- Reconcile `cascade/task/DESIGN.md` with source-linked types/functions and normal hit/miss, refusal and restart flow. Add native Code elements with `cascade.codeComponent`, `cascade.parent`, `cascade.sourcePath`, `cascade.sourceSymbol` and correct declaration-kind metadata; synchronize `workspace.contract.json`. Validate source contract, supported render, context → container → component → Code, Level up, deep-link restoration and pinned source opening, or report a concrete tool limitation.
- Report exact checks, runtime identity, measured cold/warm invocation count/time and design/C4 disposition. No general cache framework or dependency installation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
