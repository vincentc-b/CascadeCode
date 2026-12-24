---
id: task_065_005_002
title: Independently verify integrated Boss closeout candidate and report Epic holds
tier: task
status: completed
parent: feat_065_005
children: []
depends_on:
- task_065_005_001
owners:
- swe
skills: []
parent_rev: 46c3593869c3c6798a45f2a25006042cdfece41a
created: '2026-12-24'
updated: '2026-12-24'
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
# Independently verify integrated Boss closeout candidate and report Epic holds

## Parent Feature

[feat_065_005](../../features/2_active/feat_065_005_correct_accepted_merge_closeout_fixture_and_independently_reverify_epic_065.md)

## Depends on

- task_065_005_001

## Acceptance criteria

After 001 integrates, independently verify the exact integrated commit and tree read-only. Inspect persisted proof and events for pending, single completion and empty replay. Separate the 15 shared failures from the candidate-only finding and report each remaining hold.

## Files likely touched

Read-only inspection of tests/boss/test_completion_reconcile.py and tests/boss/test_rollup.py. Commit only `docs/task_artifacts/task_065_005_002_verification.md` as the independent verification work record. Include all acceptance evidence and remaining holds there and relay the report revision on the board.

## Implementation notes

Distinct verifier from implementation. Verify commit 040300c05055a0a154ffe97011f703e537acac2e tree 788db7f6fe9443aad7361af9f5b1b683fd9f0923 read-only before writing the report. Compare any later checkout metadata separately. Compare baseline and integrated Feature tip using this implementation contract. Baseline afc3e23016c39ad764a11f0b291d0a9e82ff062f tree 524f11ea017f317b7d7c2022aafd2957e00884a4. Run /opt/conda/bin/python3.12 -m pytest -q tests/boss/test_completion_reconcile.py::test_reconcile_completes_only_after_accepted_merge_reaches_epic_target before edits and on delivery plus full module and related Boss closeout controls. Trace first divergence against Feature 004 audit. Persist current merged observation, matching generation/source/target and accepted identity, exact merge SHA policy and passing CI before reachability. Preserve real guards and assertions pending \\u2192 complete once \\u2192 replay empty. Verify missing/stale observation, stale generation, wrong target, missing identity, wrong SHA and missing/failed checks refuse in order. Record commands, outcomes, commit/tree, changed paths and git diff --check. Stop on production need or drift. Preserve audit, recovery identities and timeouts.  Inspect persisted evidence and once-only events independently. Pin implementation, integration and verifier HEAD/tree before and after, require clean checkout and rerun on drift. Reconcile diff with Boss/Watchdog designs and native Code anchors. Report provenance, live GitHub, UI, human, accepted CI, each F1\\u2013F5 and recovery authorization separately with evidence or hold. Preserve 001/002 identities and 004 audit. Return failures to owner.

## Skills

_(none)_

## Test plan

Run the focused command above and /opt/conda/bin/python3.12 -m pytest -q tests/boss/test_completion_reconcile.py tests/boss/test_rollup.py. Trace every refusal above in order. Record exact commands and results. Check git diff --check and git diff --name-only against the integration base. Review cascade/DESIGN.md and both subsystem designs against the final diff.

## Out of scope

All edits except the named verification report. Implementation and fixture changes are excluded. Exclude timeout changes, installs, reopening completed work and Epic acceptance. Stop for new architecture review if production, DESIGN or C4 changes are required.
