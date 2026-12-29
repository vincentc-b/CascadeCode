---
id: task_061_004_004
title: Persist criterion-bound Task proof and gate canonical integration
tier: task
status: completed
parent: feat_061_004
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: b878978149586a183a977011f542277c42748d72
created: '2026-12-28'
updated: '2026-12-28'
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
    swe: gpt-6.2-sol
  reasoning:
    swe: medium
  flex_mode: false
  document_revision: 0aeaa5fb6927c1344a8f526c4d59d522334d2513
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2c1c883ce20e22ffc746c3f0fcc4218c64075d41a554fd13b58f715031a33a7b
---
# Simplify the validated Task handoff for Architect review

## Parent Feature

[feat_061_004](../../features/2_active/feat_061_004.md)

## Depends on

None.

The user changed direction on 2026-12-28. This assignment and the revised Feature plan supersede old titles, TaskChangesRequested feedback and AC-PROOF requests. Keep this same Task and branch. The previous candidate implements a heavier design that is no longer wanted.

## Acceptance criteria

- Remove this Task's per-criterion proof machinery, pytest selector plugin, conditional review gate, associated mandatory receipts and their new tests or design claims from the proposed diff. Preserve unrelated work and all pre-existing checks. Compare against the owning Feature branch.
- Give the Architect a concise handoff of the tested change, outcome and relevant limitations using existing validation and review. A single test can support several outcomes. A lightweight guidance change and focused regression for the ordinary handoff suffice. No new proof schema or review system.
- Preserve the existing green committed source/base requirement and stale or failed validation handling. The running supervisor already provides the review workflow. Do not reproduce it in this older product checkout.

## Verification

Run a focused existing delivery test plus relevant changed tests via supervised validation after committing. Reconcile touched design and C4 descriptions with the actual remaining diff. Report results and stop for Architect review. No full suite or repeated testing for plan formatting is needed.

## Skills

- skills/design/SKILL.md
