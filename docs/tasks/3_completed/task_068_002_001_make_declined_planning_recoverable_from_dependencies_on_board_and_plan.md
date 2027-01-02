---
id: task_068_002_001
title: Make declined planning recoverable from Dependencies on board and plan
tier: task
status: completed
parent: feat_068_002
children: []
depends_on: []
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: 35bce7566774fb5168318f7c21ea5fbc72343f2c
created: '2027-01-02'
updated: '2027-01-02'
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
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: b93d74668353cbdbe4b93ac9c72ded91beaa5964
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:25c76bd1fde381099d2120844bb90f4bbf1df58e8c2c2c6ba7e8baf0af6ab5bf
---
# Make declined planning recoverable from Dependencies on board and plan

## Parent Feature

[feat_068_002](../../features/2_active/feat_068_002.md)

## Depends on

None.

## Objective
Let the operator recover a verified installation whose planning request was refused during drain. Use Operate mode for local operators on the board and /plan shared Dependencies panel. Follow skills/ui-design/SKILL.md with PRODUCT.md, cascade/war_room/UI-DESIGN.md and actual panel tokens. Reuse existing controls, density and accessible status conventions. Check desktop and narrow phone, light and dark, keyboard focus, live feedback, pending/disabled, long or incomplete review data, verification errors and stale scope. Record pinned inputs, offline context, rendered observations and limitations in work evidence. Use controlled setup and provider outcomes only.

## Outcomes and verification
Start before explicit approval in both real pages. Exercise the production HTTP route, Epic controller and Workspace dispatcher with controlled installation and graph boundary. Drive drain after successful verification before queue admission. Observe ready + planning_status=retry_required, zero turns, saved approval and one setup. Distinguish this from queued (also planning_resumed=false) and submitted. Show what succeeded, what did not start and an accessible action to retry planning when admission returns. Preserve single-action normal success. Keep recovery reachable after refresh/reopen with no false success or stale retry after scope changes. Use ordinary controls and existing guarded replay. Demonstrate one ensuing planning turn, same approval and setup count, receipt and safe duplicate replay. Keep external credentials, agent restrictions and exact scope checks. Reuse direct/forwarded success evidence where unchanged. Extend tests/war_room/test_dependency_actions_api.py and existing browser coverage as appropriate. Capture before/after and self-review.

Reconcile the planning proposal with the final diff. Own renderInto in cascade/war_room/static/dependency_review_ui.js, any required projection/route and focused tests. Align War Room, Epic and Workspace designs and cascade-dashboard-code, cascade-war-room-http-code, cascade-epic-code and cascade-workspace-code with actual entry points. Bind significant new symbols to native Code and contract. Validate source and supported rendering, link controller through submit_dependency_planning to _run_kickoff and receipt, trace restart and refusal, and pin evidence to candidate. Preserve accepted snapshots.

## Skills

- skills/ui-design/SKILL.md
