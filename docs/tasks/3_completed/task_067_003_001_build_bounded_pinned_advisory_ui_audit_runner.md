---
id: task_067_003_001
title: Build bounded pinned advisory UI audit runner
tier: task
status: completed
parent: feat_067_003
children: []
depends_on: []
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a360d2cec7cfa14711e9eb9b7ca0bf35712f7fe3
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
# Build bounded pinned advisory UI audit runner

## Parent Feature

feat_067_003.

## Depends on

None.

## Acceptance criteria

- Deliver the sole reusable Workspace runner with `run_ui_audit`, `main`, `select_sources` and `run_bounded_command` entry points; use real ProjectContext and explicit resolve/stage APIs, verified approved archive/engine paths and offline private context.
- Limit source analysis to declared HTML/CSS/JS/templates, report explicit exclusions, unsupported inputs and diagnostic coverage. Use per-file detect --json --no-config; distinguish valid findings (including observed exit 2), malformed output, missing pins/context, failed commands, exceeded bounds, interruption, changed source and incomplete attempts.
- Bound execution to 30s per process, 180s per attempt and 32 KiB per stream; document source count/size limits. Retain distinct atomic evidence with revision, hashes, argv, status and duration; retain earlier evidence when rerunning.
- Document reproducible command, limitations and pin update procedure using the delivered UI skill and approved local inputs.

## Files likely touched

cascade/workspace/ui_audit.py, focused Workspace tests and README/skill usage guidance only.

## Implementation notes

Use the Feature's explicit scope, dependency identity, context, evidence and failure contracts. Final C4/contract reconciliation belongs to the proof Task.

## Skills

- skills/ui-design/SKILL.md

## Test plan

Exercise success, valid findings, missing inputs, failed or bounded commands, cleanup, stale/partial evidence and fresh rerun using focused Workspace checks and actual approved tool invocations.

## Out of scope

Installation/download, automatic fixes, UI remediation, final model reconciliation and validation gate changes.
