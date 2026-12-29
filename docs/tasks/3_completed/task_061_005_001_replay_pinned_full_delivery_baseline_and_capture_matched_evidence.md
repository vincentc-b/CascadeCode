---
id: task_061_005_001
title: Replay pinned full-delivery baseline and capture matched evidence
tier: task
status: completed
parent: feat_061_005
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 34974a799bc369b512c73d0651286c28f1a82fc3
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 09f26c1fd096527894be05b88786750d27b1a6f3
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:e46ec081e39073befd2cd31c27ea2cba642731fdba2a62e40258252129543110
---
# Replay pinned full-delivery baseline and capture matched evidence

## Parent Feature

[feat_061_005](../../features/2_active/feat_061_005.md)

## Depends on

None.

## Objective

Recreate the pinned pre-change **full-delivery** baseline and a reusable raw comparison capture path for the ten declared scenarios in docs/task_artifacts/task_061_001_001/scenario-manifest.json. Use revision f3c6a1414ee9e85e0496914566f67f51ba10e255 as the historical input. Preserve the prior fixture-only evidence and its exclusion labels. Work only in this Task's delegated test/evidence/design scope; do not alter product runtime or product trunk.

## Observable outcomes

- For each declared scenario, record whether a supported full-delivery baseline can be replayed with disposable real Git, production delivery boundaries and pinned provider/model, host, dependency, validation, renderer/cache and contention inputs. Retain raw wall endpoints, stage quality/overlap, invocation counts, revisions and failures. Do not convert a fixture or shared probe into a full-delivery pair.
- Establish a small evidence schema and capture helper under tests/lifecycle or a Task artifact for later candidate comparison. Require explicit comparison eligibility, missing data and exclusion reasons; derive no threshold claim from this Task alone.
- Demonstrate at least one clean and one refused/restarted baseline path with actual persisted execution/review evidence. If old revision or sanctioned provider/forge access blocks a cohort, report the exact point and preserve the evidence without substituting a fixture.
- Reconcile the root delivery design and cascade-delivery-code model, views and workspace.contract.json against any significant new test helper. Add correct declaration kind, cascade.parent, sourcePath and sourceSymbol. Existing production source owners remain unchanged.

## Focused verification

Run the smallest relevant replay and schema checks; inspect raw records against the manifest. Validate C4 source contract and local render if the model changes. Trace normal and refusal/restart behavior, local links and representative pinned source navigation. Record actual commands, revisions, results and limitations in the Task closeout.

## Skills

- skills/design/SKILL.md
