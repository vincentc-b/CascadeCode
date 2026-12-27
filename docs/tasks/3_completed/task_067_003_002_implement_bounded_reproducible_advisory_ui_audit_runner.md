---
id: task_067_003_002
title: Implement bounded reproducible advisory UI audit runner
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
# Implement bounded reproducible advisory UI audit runner

## Parent Feature

feat_067_003.

## Depends on

None.

## Acceptance criteria

- Inventory actual Git-tracked War Room HTML/CSS/JS and server templates with revision/digests, explicit vendor/generated/out-of-scope exclusions and template/style/script relationships. Identify relevant UI components and browser-dependent behavior for reuse by browser and final verification Tasks.
- Using approved manifest inputs, verify pins and real visual context via the existing adapter. Use private staged copies and bounded native context, lookup and per-file detect calls on a representative sample including known plan side-tab baseline, CSS, JS and both templates. Record actual result/exit/diagnostic semantics and source coverage limitations, including an unsupported input and failed invocation. No alternate production audit runner or repeated full scan.
- Record reusable findings, explicit intended conventions, exact reproduction commands, actual timings, upstream guidance and bounded evidence provenance. Notify runner and browser owners of the evidence.
- Preserve architecture bytes and checkout boundaries. Use assigned UI skill and approved existing tools; no installation.

## Files likely touched

docs/feature_artifacts/feat_067_003/source-baseline/ only.

## Implementation notes

Concurrent Feature planning minted two runner Tasks. task_067_003_001 is the sole owner of runner, tests, README and skill implementation. This Task owns the source coverage and pinned detector baseline evidence slice of the runner contract, independently runnable before implementation arrives. Do not edit runner, tests, shared README/skill or product UI. The runner and proof Tasks independently exercise delivered functionality.

## Skills

- skills/ui-design/SKILL.md

## Test plan

Execute bounded native commands using real selected sources and actual approved binary/archive; report exact command outcomes and limits, read-only snapshot identity and a reproducible baseline. Check links and evidence against source.

## Out of scope

Runner implementation, UI changes, new dependencies, gate changes, later UI remediation, final model reconciliation.
