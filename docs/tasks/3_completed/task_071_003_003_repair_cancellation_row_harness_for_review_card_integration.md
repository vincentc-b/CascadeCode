---
id: task_071_003_003
title: Repair cancellation-row harness for review card integration
tier: task
status: completed
parent: feat_071_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 43ecef41fd0212ca6f462db147a261a419787860
created: '2027-01-01'
updated: '2027-01-01'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: a6f9883f139d1c5906050710a08651d6da332d79
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7420458aecc01e5efa48f3eef71334e96db3e7ce5d80c3953fb68ef6459f3d3d
---
# Repair cancellation-row harness for review card integration

## Parent Feature

[feat_071_003](../../features/2_active/feat_071_003.md)

## Depends on

None.

## Objective
Restore the original Recovery contract check on PR #414 without weakening policy or changing approved card behavior. Repair generation 1, action feature_repair:feat_071_003:6557803ff15f83bb92bade4c.

## Evidence and scope
GitHub Actions app 15368 check 164470706867 maps to workflow run 53110712456. Its Feature suite reports 585 passed and one failure: tests/war_room/test_ui_render.py::test_backlog_cancellation_row_behavior. Locally reproduced at 7e85dee9f with `python -m pytest -q tests/war_room/test_ui_render.py::test_backlog_cancellation_row_behavior`: ReferenceError appendReviewActions is not defined in extracted buildRow, called from tests/war_room/brief_cancel_ui_cases.mjs:75. The VM harness supplies other collaborators but omits the newly called helper. Investigate and make the smallest test-harness correction that retains the cancellation assertions. Product implementation and UI redesign are outside this repair unless evidence proves a product defect; report such a finding before widening scope.

## Acceptance and verification
The cancellation journey still verifies pending cancellation text and linked review, absence of Cancel during pending approval, and restoration of enabled Cancel after removal. The failing test passes without skipping or weakening assertions. Run the full tests/war_room/test_ui_render.py module, related tests/war_room/test_review_cards.py, and tests/test_review_publication_safeguards.py. Record exact candidate SHA, commands and results in a scoped Task closeout. Keep PR #414, its target epic/epic_071 and mandatory Recovery contract policy unchanged; no dependency installation. Do not claim remote restoration from local checks.

## Architecture
Review cascade/war_room/DESIGN.md and existing cascade-dashboard-code ownership against the final diff. A harness-only collaborator correction leaves landscape, context, containers, components, Code source anchors and behavioral diagrams unchanged because no runtime or significant test journey entry point changes. Record that concrete no-change rationale in closeout, or report any actual broader impact. Do not alter accepted snapshots.

## Skills

_(none)_
