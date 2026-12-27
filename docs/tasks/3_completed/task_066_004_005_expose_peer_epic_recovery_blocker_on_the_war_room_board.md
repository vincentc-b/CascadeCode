---
id: task_066_004_005
title: Expose peer Epic recovery blocker on the War Room board
tier: task
status: completed
parent: feat_066_004
children: []
depends_on:
- task_066_004_004
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: d8a8ab14f479359ec85e49fa9cf34f6b8a972673
created: '2026-12-26'
updated: '2026-12-26'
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
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
---
# Expose peer Epic recovery blocker on the War Room board

## Parent Feature

[feat_066_004](../../features/2_active/feat_066_004.md)

## Depends on

- task_066_004_004

## Acceptance criteria

- On candidate `779603337c7209adca73f3e1b58e3c5d77f03c34`, reproduce the managed cleanly mergeable material change: `epic_002:integration_branch_update` persists `awaiting_owner_decision` / `product_divergence` with `epic_team epic_002` and an owner action, while `GET /api/board` currently returns a null peer `recovery_incident`. Pin the failing receipt and correction SHA.
- Trace the affected peer work ID from the committed transition and `affected_work_ids` through `cascade/recovery_progress/publisher.py` publication and drain, `cascade/war_room/recovery_progress.py` read/projection, `cascade/war_room/serialize.py` board serialization, `GET /api/board`, and the rendered War Room row. Identify whether the loss is in producer aliasing, immutable read/projection, or presentation before changing the narrowest owned boundary.
- While the owner decision is pending, the persisted action, board API, and peer row agree on the peer-specific safe reason, owning Epic team, and next integration prerequisite; the display survives refresh and restart and clears or advances after verified owner repair. Missing or stale publication remains explicit pending/unavailable evidence. The GET path remains a bounded immutable read and does not read writer ledgers or create repair authority.
- Preserve peer and active-child heads, draft and operator staged, unstaged and untracked bytes. Supported owner repair resumes once; repeat or overlapping retry creates no duplicate continuation, model call, review or monitored Git write.
- Preserve the War Room's Operate-mode layout and controls. Record visual context and rendered self-review for active, blocked and repaired peer states at desktop and narrow viewports, with keyboard/focus, hierarchy and readable status; disposition material findings for the independent verifier.
- Reconcile the changed layer's owning DESIGN.md, parent/package interfaces, native Code nodes, declaration kinds and pinned source links against implemented symbols. Trace normal receipt-to-row, missing/stale publication, failure and restart; validate the 27-view source contract and local render. Record diff-specific reasons for unchanged landscape, context, container and component views and deliver the reviewed correction SHA.

## Files likely touched

TBD.

## Implementation notes

Implement the scoped correction for Task 004's finding on pinned candidate 779603337c7209adca73f3e1b58e3c5d77f03c34. Reproduce the managed cleanly mergeable material product-base change in tests/lifecycle/test_operator_trunk_closure_journey.py. Trace epic_002:integration_branch_update from durable action through Watchdog publication of immutable recovery progress, cascade/war_room/recovery_progress.py read and board_recovery_projection, cascade/war_room/serialize.py board_view_from_index, and the existing War Room board row. Correct the narrowest owned boundary so GET /api/board for epic_002 exposes the peer-specific safe reason, owning Epic team and next integration prerequisite while awaiting_owner_decision, including after refresh/restart. Preserve recovery authority, exact peer/active-child heads and operator bytes; owner repair must resume once and repeated retry must be a no-op. Keep existing War Room Operate-mode conventions; verify realistic active, blocked and repaired states, desktop and narrow viewports, keyboard/focus and readable status. Apply the scoped UI adapter and record its context and rendered self-review evidence. Reconcile cascade/war_room/DESIGN.md and any affected cascade/workspace/DESIGN.md or cascade/watchdog/DESIGN.md with source-linked flow, persistence, failure/restart and exact native C4 Code nodes (cascade-war-room-http-code and cascade-dashboard-code if affected). Validate source contract, local render and source links; record diff-specific no-change reasons for context, containers and components. Deliver a reviewed corrected SHA for an independent verifier; do not self-approve the War Room acceptance.

## Skills

- skills/ui-design/SKILL.md

## Test plan

- Run the focused managed material-change regression from `tests/lifecycle/test_operator_trunk_closure_journey.py` on the pinned failing candidate and corrected SHA; record exact commands, counts, persisted action, API and rendered peer-row assertions, and owner-repair/retry results.
- Run focused recovery-progress publication/War Room API tests for the layer actually changed, including affected-work-ID aliases, missing/stale immutable pages, bounded read behavior, refresh and restart. Verify the GET route does not consult writer ledgers.
- Run the scoped rendered War Room browser journey at representative desktop and narrow widths; record active, blocked and repaired screenshots or inspectable browser evidence, keyboard/focus behavior, readability, visual-context checks and findings.
- Run `validate_c4_workspace`, the pinned local render check, source-link checks and `git diff --check`; record the normal and failure/restart trace plus any remaining navigation limitation.

## Out of scope

TBD.
