---
id: task_067_001_002
title: Publish explicit product visual context and minimal compatibility adapter
tier: task
status: completed
parent: feat_067_001
children: []
depends_on:
- task_067_001_001
owners:
- swe
skills: []
parent_rev: 349a31602e533fa48259cd6257566d1c7c66f63c
created: '2026-12-21'
updated: '2026-12-21'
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
# Publish explicit product visual context and minimal compatibility adapter

## Parent Feature

[feat_067_001](../../features/2_active/feat_067_001.md)

## Depends on

- task_067_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Consume the committed pilot evidence and choose smallest proven safe route. Publish root PRODUCT.md and cascade/war_room/UI-DESIGN.md, based on approved Epic product intent, observed interface and actual tokens. Operate mode, existing visual identity, audience/jobs, voice, accessibility, typography/colors/layout/components/states; note inferred facts. Use upstream compatible visual schema where verified; link owning cascade/war_room/DESIGN.md and root visual context requirement. No changes to architecture ownership mappings.
- Implement provider-neutral minimal explicit resolution/staging in cascade/workspace/visual_context.py using ProjectContext, proposed resolve_visual_context, stage_visual_context and validate_visual_destination (adapt exact names/signatures only with rationale). Read product-side paths, handle both layouts, reject missing, ambiguity, unsupported layout, architecture DESIGN.md target and symlink/traversal alias, and prevent incidental upstream sidecars from writing to architecture. Prefer private isolated copy-based upstream conventional filenames if native explicit route unavailable; never temporarily rename live architecture docs. Context/lookup actual engine input path and source marker must agree. Preserve source-relative token context when needed, document limits. Generation writes only private candidate then authorized explicit product/visual path. Cleanup/reopen on failure or restart; no new persistent runtime ledger, shell sandbox claim, or upstream patch. If evidence requires Epic contract change, fail with precise amendment prerequisite rather than implement unproved path.
- Document supported local usage, maintenance, pins, failure handling, read/write paths, guidance application and limitations for next Feature. Do not install/update dependencies or wire agent roles.
- Reconcile owning Workspace and War Room DESIGN.md against actual implementation (stable IDs, source links, normal/failure/restart flow); Agent/parent links only as affected. Update native cascade-workspace-code model, view and workspace.contract.json with actual symbols, types and relationships under workspace component. Respect pinned proposal, no fictional declaration or replacement of ancestor snapshots. Review higher levels and note per-view rationale for unchanged boundaries.
## Files likely touched
PRODUCT.md, cascade/war_room/UI-DESIGN.md, cascade/workspace/visual_context.py, cascade/workspace/DESIGN.md, cascade/war_room/DESIGN.md, architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}; concise usage in existing README or appropriate existing docs; focused tests/workspace/test_visual_context.py if needed.
## Test plan
Focused resolver/staging/destination tests with colocated/split temporary fixtures, actual pinned engine context/lookup demonstration, architecture hash comparison and model source-contract validation. Record exact evidence and relevant focused tests.
## Out of scope
General agent skill boot/runtime wiring, automated audit gates, broad War Room appearance changes, upstream fork, global hooks or dependency setup. Independent proof belongs to successor.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
