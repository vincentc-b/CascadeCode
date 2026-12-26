---
id: task_066_002_003
title: Independently verify the four-Feature stacked delivery journey
tier: task
status: completed
parent: feat_066_002
children: []
depends_on:
- task_066_002_001
- task_066_002_002
owners:
- swe
skills: []
parent_rev: 4338fa9f959a71a0e71c6a314a761fa9eceaac66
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
# Independently verify the four-Feature stacked delivery journey

## Parent Feature

[feat_066_002](../../features/2_active/feat_066_002.md)

## Depends on

- task_066_002_001
- task_066_002_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

Independent end-to-end verification after both implementation Tasks deliver. Use the delivered candidate revision and real temporary Git repositories for four dependent Features from Task delivery through predecessor advance after dependent activation, publication interruption/restart and closeout. Assert one covering base with both histories; exact final tree; canonical documents; all dependencies, Task receipts and original review identities; one publication. Inject product conflict, missing authority, active writer and dirty work; verify refusal includes affected heads, owner and prerequisite and does not mutate the checkout, then verify an authorized retry. Review all five owning designs against final diff and trace normal/failure/restart. Validate model/source contract, supported local rendering and context-to-Code Explore, Level up, deep links, pinned source; report material findings for correction before recommendation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
