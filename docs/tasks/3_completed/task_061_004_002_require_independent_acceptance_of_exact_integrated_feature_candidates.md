---
id: task_061_004_002
title: Require independent acceptance of exact integrated Feature candidates
tier: task
status: completed
parent: feat_061_004
children: []
depends_on:
- task_061_004_004
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 292b19287f9c7fb41a5783ec174f7a8c8bdd07be
created: '2026-12-28'
updated: '2026-12-28'
provider: codex
flex_mode: false
models:
  swe: gpt-6.1-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6.1-sol
    swe: gpt-6.1-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7fb970aeeb1fe73ea9c0dc7e534abf7f2857b120
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:4588cb33e5c83430d511094b9e382e593e2ef30e06edaa2875bcda1abce77d7f
---
# Review the integrated Feature with existing evidence

## Parent Feature

[feat_061_004](../../features/2_active/feat_061_004.md)

## Depends on

- task_061_004_004

Help the Lead assess the combined diff and interactions using the current review and publication paths. Reuse the Architect's decisions and existing checks.

## Acceptance criteria

- Show how the Lead spots a cross-Task regression, returns a concrete finding and checks the correction before publication.
- Preserve existing validation and original review identity on changed material. Add no new reviewer service, receipt, identity or approval gate.

## Verification

Use a focused regression or documented trace through existing Feature publication and review behavior. Update affected Feature guidance and design references. The running supervisor already handles Lead review. Avoid reimplementing it in this older checkout.

## Skills

- skills/design/SKILL.md
