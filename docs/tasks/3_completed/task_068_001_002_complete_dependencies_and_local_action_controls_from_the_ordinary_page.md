---
id: task_068_001_002
title: Complete Dependencies and local action controls from the ordinary page
tier: task
status: completed
parent: feat_068_001
children: []
depends_on:
- task_068_001_001
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a0d479f445d8638e497a1f0428e04a07f3b48dd4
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
# Complete Dependencies and local action controls from the ordinary page

## Parent Feature

[feat_068_001](../../features/2_active/feat_068_001.md)

## Depends on

- task_068_001_001

## Objective
In Operate mode let operators inspect and explicitly approve selected installations from the normal page. Apply skills/ui-design/SKILL.md with PRODUCT.md and UI-DESIGN.md. Reuse War Room controls and shared tokens.

## Outcomes and verification
Remove session setup, token handling, special URLs and auth-based visibility across Dependencies, feasibility/bootstrap review, verification retry, operator answers, repair/recheck, manual audit and Feature attention. Preserve existing policy and confirmation. From fresh and legacy browser state show exact version/source, integrity, target, revision, operation and cleanup before keyboard or pointer selection. Submit only selected current bindings in one approval click. Prevent accidental resubmission. Show pending, saved, failed verification and remaining blockers distinctly. Recover focus and refresh stale scope for deliberate reselection. Reconcile lost responses from durable state and retain retry deduplication. Opening a page grants nothing.

Exercise real controls at desktop and narrow widths with keyboard, visible focus and readable status. Cover partial success, stale response, failure and final readiness with focused browser regressions. Reconcile operator instructions, War Room DESIGN.md and cascade-dashboard-code for dependency_review_ui.js renderInto and changed controls, including source contract and links. Check persisted candidate evidence and report material findings.

## Skills

- skills/ui-design/SKILL.md
