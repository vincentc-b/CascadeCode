---
id: task_067_004_001
title: Refine work navigation, board, chat and plan experience
tier: task
status: completed
parent: feat_067_004
children: []
depends_on: []
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: e7c08dd0b20fde604afcd50b8373bb3748d9e14e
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
# Refine work navigation, board, chat and plan experience

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Use skills/ui-design/SKILL.md (explicit Task metadata). Operate mode for engineering operators/maintainers; read archived shape, operate, critique/rubric, audit, craft-floor and selected refinement references at approved 4.13.16/engine 0.1.51 pins; verify digests, private explicit Workspace context, actual provider and critique limitations. Source baseline and browser/independent evidence at 99fb7d8c, reports under docs/feature_artifacts/feat_067_003/. Capture actual production assets with representative synthetic data before/after at 1440x900 and 390x900, plan dark/light where relevant; inspect keyboard/focus, status, long evidence and overflow, relevant loading/empty/error/pending/refusal/success, disabled/permission and retry. Add targeted browser evidence/functional checks; record matrix rows by file, scenario, finding, severity, improvement or justified no-change, measured evidence and limitations in your own docs/feature_artifacts/feat_067_004 subdirectory. Distinguish detector, source and rendered observations; no production writes or provider setup. Preserve established identity, payload/authority semantics, review, retry dedup and lifecycle. No CSS or inline style ownership outside the shared-visual Task; record concrete selector/style requests for that Task. Do not edit other group files. Reconcile final source symbols/relationships and report exact view/contract changes needed to the sole model writer (shared visuals); do not alter published snapshots.
Exclusive product files: cascade/war_room/static/{war_room.js,plan_viewer.js,board_focus.js,panel_resizing.js,backlog_priority_ui.js}, static/index.html, templates/{war_room.html,plan_viewer.html}. Own host glue for recovery, operator panel mounting and paired C4 comparison; coordinate with modular owners. Cover board backlog/active/merged/attention/filter/focus/reordering, shell/panels/resizing, agent live/historical chat/composition, plan markdown/comments/approval and document/C4 comparison including exact context, selection and saved viewport. Include initial load and errors (F6/F7), focus continuity in provider host glue (F5), settings/brief/dialog shell, toast/notification feedback. D1/D2 review scoped side accents and outdated state with shared owner. Demonstrate substantive improvements with usable loading/error recovery, readable hierarchy and keyboard continuity. Preserve canonical actions and exact routes; no changed authorization, concurrent action or retry rules. Use focused existing tests responsive_layout, board_focus, chat, plan_viewer, plan_inline_threads, paired_c4_review_ui, brief/provider browser flows as affected. C4 acceptance: Dashboard Code loadBoardView, reportBoardLoadFailure, bootstrapPlanViewer, changeProviderRecovery, updateProviderRecoveryDialogState; Diagram review Code initPairedC4Review, createPairedNavigation and viewer. Give actual declaration kinds/path/symbol, callers, failure/reload flow and needed additions; verify unchanged HTTP semantics. Shared visuals will reconcile model/design after integration. Plan architecture proposal f66de619.

## Skills

- skills/ui-design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
