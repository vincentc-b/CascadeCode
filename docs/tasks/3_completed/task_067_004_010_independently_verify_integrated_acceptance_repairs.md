---
id: task_067_004_010
title: Independently verify integrated acceptance repairs
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_008
- task_067_004_009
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
# Independently verify integrated acceptance repairs

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_008
- task_067_004_009

## Acceptance criteria

- Independently establish exact integrated revisions/ancestry of Tasks 008 and 009, verify changed source/test/evidence bytes, preserve completed 001–007, dec_009, dec_010 and accepted PR359 ancestry. Confirm no unrelated product/UI/architecture/immutable historical evidence changes.
- Run all eleven priority API cases, the four exact browser lifecycle cases, all seven final reconstruction and all five reconstructed design cases with zero skips or xfails. Execute focused shared-helper regressions, corruption/missing revision/incorrect owner negative cases, and real approval/activation refusal/receipt/restart proof. Review before refusal evidence per lifecycle node and actual deterministic fixture setup; inspect no fake admission, weakened assertion or provider installation.
- Inspect actual production browser flows and interactions for branch sync, Open Reviews and Epic close review; capture relevant lifecycle success/busy/refusal/refresh/navigation/restart evidence and existing Operate UI skill/context identities. Preserve accepted K1 and responsive disclosures by comparing actual product bytes and rerunning focused evidence on exact integrated candidate (six responsive tests, affected actual lazy-fetch, keyboard and expanded geometry; K1 focused keyboard smoke/check). Record inherited and new evidence and limitations separately.
- Independently validate historical declared Git provenance, missing/corrupt negative checks, current valid owner/fragment/base views and native source/contract pins; verify current owning designs and full-level inventory against actual changes. Trace normal/failure/restart and retained native navigation evidence; exercise current source-contract verification and representative existing native navigation/pinned source and refusal proof where applicable. No accepted publication or snapshot rewrite.
- Report exact commands, counts, revision and concrete dispositions for each issue and material finding. Route findings to owners; do not mark any unresolved material check accepted. Report to Feature Lead for normal closure after supervised merge.

## Files likely touched

- `docs/feature_artifacts/feat_067_004/acceptance-repair-verification/` (independent report, reproducible probe/evidence)
- Read-only: Tasks 008/009 evidence, original fixture/API/browser and reconstruction test sources, prior Task 005/007 and responsive acceptance reports, root/Cascade/Feature/Watchdog/Workspace/War Room DESIGN and UI-DESIGN, C4 model/contract/views and historical blobs.

## Implementation notes

Independent Task for Feature dec_011 / Epic dec_005. Review exact delivered diff and the existing issue handoffs; observe real approval and lifecycle from isolated deterministic fixtures with actual browser and HTTP, no live provider launch. Use assigned UI adapter for scoped independent Board/branch-sync/Open Reviews/close review browser verification with approved visual context, actual pinned versions, declared desktop/narrow viewports and existing Operate UI brief. Record actual skill loading, source/fixture/context identity and browser observations; preserve single-context/synthetic provider limitations. Verify historical pinned artifacts and current owner distinct, all current model gates and negative checks. Retain prior F3, broad navigation, K1 and responsive evidence. Reproduce new material gaps and send to owner, not implementation changes.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- `tests/war_room/test_backlog_priority_api.py` (11), `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow`, `tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled`, `tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow`, `tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart`.
- `tests/architecture/test_final_reconstruction_validation.py` (7) and `tests/architecture/test_reconstructed_design.py` (5), added focused negatives, current source contract and affected native navigation.
- `tests/war_room/test_branch_sync_api.py`, `tests/lifecycle/test_scenario_setup.py`, `tests/test_approval_selection_gate.py`, `tests/watchdog/test_accepted_selection_lifecycle.py` plus direct helper regression scope from actual diff.
- Six responsive tests and production disclosure probe from accepted responsive report, scoped Task007 keyboard evidence at 1440×900 and 390×900. Confirm unchanged product/design/source closure and recorded ancestry; report fresh evidence and limitations.

## Out of scope

- Implementation or test repair edits, product changes, provider installs/configuration on real environment, snapshots, model changes or issue closure before normal supervised delivery.
- Full repository suite or repeating unrelated original acceptance matrix. Escalate material findings.
