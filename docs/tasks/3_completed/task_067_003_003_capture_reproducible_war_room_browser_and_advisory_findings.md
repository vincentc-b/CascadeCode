---
id: task_067_003_003
title: Capture reproducible War Room browser and advisory findings
tier: task
status: completed
parent: feat_067_003
children: []
depends_on:
- task_067_003_001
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
# Capture reproducible War Room browser and advisory findings

## Parent Feature

feat_067_003.

## Depends on

- task_067_003_001

## Acceptance criteria

- Run the delivered runner on actual tracked War Room HTML/CSS/JS and both server templates. Report vendor/generated/unsupported exclusions and coverage.
- Reuse actual route/template/static sources with representative synthetic data and actual asset loads for board, plan, dependency and recovery states. Exercise desktop 1440x900 and narrow 390x900 viewports, populated, loading/pending, empty/missing, error and retry/recovery examples, keyboard/focus, accessible names, overflow, request payload/status and page errors. Record exactly what was exercised and unavailable.
- Apply the approved archive's actual critique/rubric/audit/operate playbooks and resolved visual context, using qualitative review independent of detector where possible. Compare the pilot baseline and contextual intended conventions including side-tab warnings. Specify severity, source/locator, impact, disposition and scoped exception rationale for findings.
- Record reproducible commands, state/viewports, provenance, elapsed cost, screenshots or bounded DOM evidence and actual limitations.

## Files likely touched

Reusable fixture and evidence under docs/feature_artifacts/feat_067_003/ outside source-baseline/; focused tests/war_room fixture if needed.

## Implementation notes

Use the Feature's evidence contract and prior pilot real source/interception patterns. Use the assigned UI skill and approved existing tools.

## Skills

- skills/ui-design/SKILL.md

## Test plan

Run the reusable fixture with actual sources and synthetic inputs at the specified viewports. Check the current runner artifacts against source and verify browser requests, state, accessible names, focus, overflow, page errors and recorded coverage.

## Out of scope

Real API mutations or live data, product UI changes, source-baseline ownership, new dependencies and gate promotion.
