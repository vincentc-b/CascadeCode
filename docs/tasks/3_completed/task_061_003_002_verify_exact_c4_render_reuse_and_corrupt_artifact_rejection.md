---
id: task_061_003_002
title: Verify exact C4 render reuse and corrupt artifact rejection
tier: task
status: cancelled
parent: feat_061_003
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: bc3ba84ee6216fd47ac403b3809a4db3c5644626
created: '2026-12-27'
updated: '2026-12-27'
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
cancellation_reason: Feature requested replacement by task_061_003_005. At 45151508 the missing/corrupt artifact read paths are fixed and the focused scheduler/renderer/snapshot tests pass when run in a Git checkout (26 tests total; renderer file 8 passed in 143.39s). One material upgrade regression remains. C4ArtifactRenderer.verify_persisted calls _load_artifact with the historical pinned identity_inputs, but _load_artifact constructs the returned C4RenderArtifact without image_digest, so the dataclass default supplies the current STRUCTURIZR_IMAGE_DIGEST. After a Structurizr image upgrade, a valid completed schema-3/4/5 artifact can pass manifest verification and then report the new image digest. c4_review._scheduled_artifact and architecture_review._verify_render_binding compare render.image_digest with the original pinned binding and reject publication/comparison. Return the verified pinned image digest from the manifest/identity in the rehydrated artifact, and add a regression that reads a valid completed render after changing the runtime image constant, then checks the returned digest and pinned review binding remain usable. Keep new admissions on the new image identity. The initial archive test failures were solely from the archive lacking .git; rerun in an isolated Git clone passed.
cancelled_at: '2026-12-27T21:56:36.636887+00:00'
cancellation_request_id: task-review:task_061_003_005
cancellation_step: complete
---
# Verify exact C4 render reuse and corrupt artifact rejection

## Parent Feature

[feat_061_003](../../features/2_active/feat_061_003.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Goal
Verify and tighten the existing C4 scheduler and renderer artifact reuse across browsing, semantic comparison and architecture publication under exact source and renderer identity.

## Owned source and design
`cascade/workspace/c4_scheduler.py`, `cascade/workspace/c4_render.py` and directly affected C4 consumer adapters; focused tests under `tests/workspace/`. Own `cascade/workspace/DESIGN.md` and `cascade-workspace-code` / `cascade-comparison-render-code` model, view and source-contract reconciliation. No new renderer service or parallel cache.

## Acceptance
- Prove concurrent identical requests from browsing, comparison and publication join one operation or verified artifact. A different closure, source provenance/pin, Structurizr image, binding adapter bytes, artifact schema or settings cannot receive stale output. Investigate the current difference between scheduler identity (includes adapter bytes) and renderer cache key; fix only the proven stale-output path.
- Persist and verify full manifest/provenance, semantic/static output, hit targets, sanitized SVG and pinned source/view links on every cache hit. Missing, changed, extra, malformed or symlinked output must yield a typed failure or bounded re-render without returning a ready artifact.
- Exercise pending/running/ready/failed/cancelled, two simultaneous callers, restart/orphan recovery and corrupt cache. Keep existing max active/pending, deadline, CPU, memory, PID and temporary artifact bounds. Measure real cold/warm invocation count, wall time and resource observations on the pinned local renderer.
- Reconcile source-linked implementation structure and normal join/hit, corruption/refusal and restart flow in `cascade/workspace/DESIGN.md`. Add or correct native Code elements only for actual significant symbols; set `cascade.codeComponent`, parent, source path/symbol and verified declaration kind; synchronize semantic contract. Validate source contract, supported local rendering and pinned references; record concrete no-change reasons for unchanged C4 levels.
- Run focused Workspace tests and report exact revision, commands, cold/warm counts, resource evidence and limits. Do not infer human review or acceptance from an artifact hit.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
