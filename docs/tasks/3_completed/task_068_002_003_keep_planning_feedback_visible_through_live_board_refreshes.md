---
id: task_068_002_003
title: Keep planning feedback visible through live board refreshes
tier: task
status: completed
parent: feat_068_002
children: []
depends_on:
- task_068_002_001
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a53e25802b547083da93bb9eb5df897ae4883a09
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
# Keep planning feedback visible through live board refreshes

## Parent Feature

[feat_068_002](../../features/2_active/feat_068_002.md)

## Depends on

- task_068_002_001

Independent Chromium verification of a40295414 found the board replaces Dependencies with Checking during the approval POST. Even after HTTP 200 ready=true, planning_status=queued, planning_resumed=false, Planning queued remained absent for five seconds on repeated runs. The plan page showed both outcomes with a duplicate refusal.

Keep the current action's accessible result visible through live board refreshes for the same Epic and scope. Show queued distinctly from a confirmed refusal with an actionable Retry planning. Avoid duplicate refusal feedback on plan. Preserve lost-response recovery, stale reply and changed selection protection, one approval, one setup and one planning handoff after recovery.

Drive ordinary approval with real board refresh events during and after the request, controlling response order. Cover queued and refused outcomes, compare plan and record focused regression and rendered evidence using Operate mode and existing panel conventions. Reconcile cascade/war_room/DESIGN.md and cascade-dashboard-code with the actual panel/board entry points if affected. Send corrected SHA for independent recheck by task_068_002_002.

## Skills

- skills/ui-design/SKILL.md
