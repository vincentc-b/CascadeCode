---
id: task_067_004_014
title: Reconcile managed PR 366 conflicts with the pinned Epic target
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_013
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 1abf2871b39aea1e39697b4cdee8f8069884f6e2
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
# Reconcile managed PR 366 conflicts with the pinned Epic target

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_013

## Acceptance criteria

1. Resolve the exact pinned three-way conflict on existing PR #366 using the authorized repair generation. Preserve both sides' operational behavior and all 13 accepted delivery receipts, 57 evidence hashes and the existing managed review identity. Report the actual candidate/target merge and tree; a clean Task diff alone is insufficient.
2. Keyboard and pointer lens behavior, focus restoration, nested control isolation, scope invalidation, Board loading/empty/error/Retry and flight refresh pass on the prospective merged bytes. Retain Context wrapping and responsive behavior at 1440, 720 and 390 pixels; lens selection remains read-only and keeps the attached room.
3. Retain Epic-owned artifact contents using an explicit pinned owner disposition; verify retained evidence and source/target blob identities. Report any refusal before changing an unowned path.
4. Pass the focused affected regression, publication safeguards and C4 source validation on the exact candidate with no weakened checks. Record measured browser evidence, actual UI skill/context receipts and limitations, and source/target/candidate identities.
5. Confirm existing design, UI-DESIGN and native C4 links accurately describe behavior; preserve both runtime Code nodes. If declarations or significant relationships change, reconcile their source contract and actual native navigation. Independent verification is a distinct follow-up after the Task delivery; required managed CI must be green on the published repair head.

## Files likely touched

- `cascade/war_room/static/war_room.js`
- `docs/epic_artifacts/epic_067_planning_inventory.md` and `docs/epic_artifacts/epic_067_runtime_skill_recovery.md` conditional on Epic owner disposition for the pinned blobs.
- Focused affected War Room regression files only if necessary for an uncovered conflict regression.
- `docs/feature_artifacts/feat_067_004/pr366-conflict-repair/REPORT.md` for the new verification record.
- Directly affected design/model/source contract only where the actual resolution changes significant declarations or relationships.

## Implementation notes

Authorized open-review repair generation 2 action feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521; original PR #366 source 7131f611403f8ef3b1e139aa18f82932308102dc, target epic/epic_067 afb244a19a4a019bcc6f3f353d58898571ba2a1c. Keep original managed review, all 13 accepted deliveries and 57 evidence hashes. Resolve only pinned semantic conflicts and any inseparable compatibility corrections evidenced by exact prospective merge. Work in Task checkout under normal supervisor delivery; no manual push/ref/history changes, issue closure or forge bypass. Read accepted Task 013 report and exact three-way source/target/base. In cascade/war_room/static/war_room.js preserve one keyboard-operable lens button/select handler per Epic/Feature row (Tab, Enter, Space, pointer, ARIA, focus restoration on scoped render, nested control isolation), old-scope deferred projection invalidation, Epic flight refresh, loading success/empty/deadline/Retry and focus, obsolete or failed refresh behavior; do not revive duplicate click-only listeners. The Operate dashboard audience is operators switching lenses while preserving the attached room and viewing current evidence. Keep existing visual system and responsive behavior 1440/720/390, Context wrapping, no mutation on lens selection. The Epic Manager owns docs/epic_artifacts/epic_067_planning_inventory.md and epic_067_runtime_skill_recovery.md semantics; obtain owner's exact pinned artifact disposition before copying or merging those paths, retain both complete records. If Task guard forbids these paths or required prospective merge cannot be made conflict-free via supported Task-shaped publication, report exact blocker immediately; preserve original receipts and checkout. Evaluate an actual prospective merge of the Task-shaped candidate against pinned target using disposable local Git, including clean shared model/design/templates/tests, and report all differences. Validate focused tests/war_room/test_board_lens_keyboard.py, test_board_focus.py, test_board_recovery_cost.py, test_responsive_layout.py and affected nearby tests for loading/retry, tests/test_review_publication_safeguards.py, tests/feature/test_publication.py and C4 source contract. Use scoped browser verification of keyboard/loading/retry/responsive and Context states. Review cascade/war_room/DESIGN.md and root/design/C4 context, containers, components, native cascade-dashboard-code view (buildRow, refreshBoard, loadBoardView, reportBoardLoadFailure), source links and behavioral read/failure/retry; maintain existing actors, boundaries, interfaces and persistence. Reconcile model only if real symbol/relationship changes; preserve code_feature_checkpoint_proof and code_feature_validate_skills. Verify native navigation if changed, final exact file hashes and old evidence. Record normal/failure behavior and exact focused checks with no skips, and explicit limits in a new owned verification report. Separate independent verification must follow candidate delivery, including focused affected regression and publication safeguards, with exact-head Recovery contract proof via ordinary managed review. Escalate any moved observed heads or genuine refusal to Feature Lead; no unilateral scope expansion.

## Skills

- skills/ui-design/SKILL.md

## Test plan

Review the three-way diff first. Check syntax, `git diff --check`, prospective merge result, evidence hashes and C4 source contract. Run existing focused Board lens/focus/recovery cost, responsive and loading/retry tests, `tests/test_review_publication_safeguards.py`, `tests/feature/test_publication.py` and `tests/workspace/test_c4_source.py`. Use the real production browser fixture for keyboard/pointer, scope and failure/retry continuity and Context measurements. Retain command results and failure evidence; report any additional impacted test paths. Independent verifier repeats affected-path proof after integrated delivery.

## Out of scope

New features, visual redesign, runtime activation or upgrade, offline promotion repair, modifying accepted historical evidence, manual forge/ref/history changes, duplicate PRs, unrelated test changes and issue closure.
