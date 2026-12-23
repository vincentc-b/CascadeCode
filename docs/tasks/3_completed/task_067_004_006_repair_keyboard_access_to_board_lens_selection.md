---
id: task_067_004_006
title: Repair keyboard access to Board lens selection
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_005
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 816003ba0482b82961a550317169d8340c839eaa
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
# Repair keyboard access to Board lens selection

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_005

## Acceptance criteria

- Close dec_008 / Task 005 K1 with a discoverable, named, keyboard-operable lens control for Epic and Feature rows in backlog, active and completed states. Selection state is exposed accessibly; keyboard and pointer select/deselect the same lens and reveal its expected children.
- Preserve visible focus when the selected control survives synchronous and asynchronous replacement, and choose a sensible focus destination if it disappears. Nested controls remain independently usable; pointer gestures, drag and reordering retain their existing behavior.
- Selection uses the existing focused Board GET, preserves the attached room and sends no lifecycle mutation. Failed or obsolete reads retain the last good projection and leave the interaction recoverable.
- At 1440×900 and 390×900 use real production scripts and representative synthetic data, record before/after evidence, geometry and interaction results. Run focused existing Board tests and an appropriate regression for the demonstrated keyboard gap.
- Record the assigned UI adapter and verified input identities, context, provider and applied playbooks. Reconcile affected War Room DESIGN/UI-DESIGN and Dashboard native Code/source anchors with actual implementation where necessary, with a concrete per-view disposition, normal/failure trace and verification. Independent acceptance is Task 007.

## Files likely touched

- `cascade/war_room/static/war_room.js` (buildRow, renderBoard, refreshBoard, loadBoardView)
- `cascade/war_room/static/board_focus.js` (lens selection helpers, only if needed)
- `cascade/war_room/static/war_room.css` (directly necessary control/focus styling)
- `tests/war_room/test_board_focus.py` and directly related Board lens/host regression fixtures or tests
- `tests/war_room/board_focus_epic_lens_cases.mjs`
- `tests/war_room/board_focus_feature_lens_cases.mjs`
- `docs/feature_artifacts/feat_067_004/keyboard-lens/` (repair evidence)
- `cascade/war_room/DESIGN.md`, `cascade/war_room/UI-DESIGN.md` (directly affected current design, if needed)
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl`, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl`, `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json` (directly affected Dashboard Code source/relationships only if needed)

## Implementation notes

Scoped fixer for dec_008 and Task 005's material P2 independent keyboard lens finding on e8bcdfaf. Task 001 is terminal completed. Read Task 005's delivered evidence under docs/feature_artifacts/feat_067_004/independent/ (keyboard_lens.py and evidence/keyboard-lens.json). Engineering operator in Operate mode: provide a discoverable keyboard-operable, visibly focused, semantically named/stateful equivalent to pointer lens selection/deselection for Epic and Feature rows, including backlog/active/completed, with focus continuity through synchronous and asynchronous rerenders when target remains present and sensible focus if removed. Preserve existing nested action isolation, pointer selection, drag/reordering, focused GET scope and attached room identity; no team attachment, lifecycle write, authority or API changes. Source entry points cascade/war_room/static/war_room.js buildRow/renderBoard/refreshBoard/loadBoardView and board_focus.js toggleFeatureSelection/toggleEpicSelection. Owned paths limited to these host/board-focus sources, directly necessary local war_room.css selectors, focused existing Board tests/regression and repair evidence; no unrelated refactor or Open Reviews assertion correction. Exercise actual Chromium at 1440x900 and 390x900 with representative synthetic data and actual production assets: Tab, Enter/Space or native equivalent, accessible selected state, toggle, pointer parity, focus through refresh, stale/failed read, separate nested actions and attached room, no mutation request and bounded responsive geometry. Capture targeted before/after and relevant focused existing tests, check existing drag/reordering. Use explicit UI adapter, approved pins and staged visual context, record loaded identities, actual provider, playbooks, limits. Reconcile directly affected owning cascade/war_room/DESIGN.md/ UI-DESIGN.md and native Dashboard Code view/source contract only if needed by actual source; existing REQ-WARROOM-REFRESH-002 and REQ-WARROOM-PRESENTATION-001 cover the requirement and existing loadBoardView/refreshBoard nodes describe read lifecycle. Context/container/component boundaries unchanged; record concrete view-by-view disposition, normal/failure flow, actual anchors, validation/render/navigation as applicable. No rewrite of accepted snapshots. Independent proof follows through separate Task.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Reproduce the independent keyboard case from Task 005; exercise Tab and Enter/Space or native equivalent, semantic state, selection/deselection, pointer parity, nested actions, rerender/removal, stale/failed focused GET, child projection, attached room and absence of mutation on both representative screen sizes using actual production UI.
- Run tests/war_room/test_board_focus.py, directly affected existing Board host and backlog drag/reordering checks, and focused keyboard regression. Check narrow/desktop overflow and visible focus in retained screenshots/observations.
- Check the owning design and Dashboard Code source links and normal/failure path against final code. If artifact changes are needed, validate source contract, render and verify native navigation, pinned source and warm reuse as applicable. Record exact revision, actual checks and gaps in repair evidence.

## Out of scope

- Changes to server/API contracts, authority, team attachment, lifecycle writes, unrelated widgets or visual redesign.
- Lazy Open Reviews test correction (original PR #359 owner), provider configuration, unrelated refactoring, duplicate repairs or accepted snapshot rewrites.
- Task 005 broad evidence and Task 007 independent acceptance remain separate existing deliveries.
