---
id: task_061_003_006
title: Keep verified C4 ready reads within the War Room serving deadline
tier: task
status: completed
parent: feat_061_003
children: []
depends_on:
- task_061_003_005
owners:
- swe
skills: []
parent_rev: 797b5387035e908357fb557fcd7575fe3beea53c
created: '2026-12-28'
updated: '2026-12-28'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-5.6-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: c4aceee222cdce9c0d417529b4517a7dbfd79ad7
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:669b3be6d6126688b040296a581ec937da0330ebe7eae984dbafcf12463a7d24
---
# Keep verified C4 ready reads within the War Room serving deadline

## Parent Feature

[feat_061_003](../../features/2_active/feat_061_003.md)

## Depends on

- task_061_003_005

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal
Repair the Workspace C4 completed-artifact serving path so the War Room can read a verified ready artifact within its existing 10-second HTTP handler deadline on the representative full model. Task 003 remains the independent rendered-browser verifier after this repair is delivered.

## Evidence and scope
Task 003 at 799e1e0b measured a 12.880-second first ready-artifact GET after one completed render. The path is ArchitectureSnapshotStore.get → C4RenderScheduler.get → _verified_scheduled → C4ArtifactRenderer.verify_persisted; a concurrent poll returned 503 and #architecture-ready never mounted. The focused UI fixture and source checks passed, but they cannot establish the required browser flow. Own only Workspace C4 scheduler/renderer/snapshot serving changes and their focused tests. Preserve exact pinned closure/settings/image/adapter identity, corruption refusal, process and memory bounds, and restart behavior. No new service or UI redesign.

## Acceptance
- On a completed full-model render, a ready-artifact GET completes within the existing handler budget under the fixed local environment and representative pinned revision; report the measured first and repeated reads, bytes and sample count. A warm read avoids another Structurizr invocation.
- Repeated reads use bounded verified evidence without rescanning unchanged bytes on every request. A changed, missing or corrupt manifest, binding, SVG or semantic artifact is never returned ready, including after process restart and after an artifact changes between reads. Preserve pinned source/view links.
- Keep concurrent ready polls responsive and maintain the existing queue, resource and deadline bounds. Add a focused regression for the first ready read and tamper/restart behavior, using the real renderer where needed.
- Reconcile cascade/workspace/DESIGN.md, native cascade-workspace-code / cascade-comparison-render-code source contract and views with changed symbols, or record a concrete no-change reason in Task closeout. Trace normal and corrupt/restart flows against code and verify local source-contract rendering and C4 navigation links affected by the change.
- Hand off the exact committed repair revision and measurements to Task 003 for independent Chromium checks at 390, 768 and 1440 px. Do not claim Task 003's verification or Epic acceptance here.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
