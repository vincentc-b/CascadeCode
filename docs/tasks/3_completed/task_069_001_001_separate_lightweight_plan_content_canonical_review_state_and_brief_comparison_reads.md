---
id: task_069_001_001
title: Separate lightweight plan content, canonical review state and brief comparison reads
tier: task
status: completed
parent: feat_069_001
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: a3053ae757eb4e8adfa780f9449fab940e39487f
created: '2026-12-30'
updated: '2026-12-30'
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
---
# Separate lightweight plan content, canonical review state and brief comparison reads

## Parent Feature

[feat_069_001](../../features/2_active/feat_069_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Objective
Implement the backend resource contract in feat_069_001 so the initial plan response performs no expensive review/comparison work. Read the entire owning Feature plan and the architecture proposal at b5e974c8d.

## Owned scope
Own server.py document/GET dispatch, serialize.py content-only serialization, plan_comparison.py brief-only comparison, necessary route helpers and focused backend tests. Preserve existing unqualified /api/doc behavior for compatibility. Implement planned GET /api/doc/<id>?view=content, /api/plan/<id>/review-state?document_sha=<sha> and /api/plan/<id>/brief-comparison?document_sha=<sha>. Document any necessary route-shape adjustment in Task evidence for the dependent browser Task.

Content allowlists essential identity/navigation/lifecycle metadata and returns Markdown/SHA without full work_meta_to_dict enrichment, readiness, delivery aggregation, design blobs/diffs or renderer work. Review-state reuses canonical Epic/Feature/backlog evaluators and existing dependency/operator/action evidence and paired review semantics. Observe document SHA before/after projection and refuse mismatches as typed stale; approval mutations keep their exact live evidence checks. Brief comparison resolves the authorized committed work-document pair only, excludes frontmatter and preserves existing unavailable states and bounded Git/text limits. No design inventory traversal.

## Observable outcomes
Delayed or failing plan_comparison, review envelope, readiness and renderer work cannot affect the content-only route. Epic, Feature and Task identities and ownership/not-found behavior stay correct. Review-state cannot label a superseded document current. Brief response carries committed base/proposal identity distinct from document SHA, reads at most the selected plan sides and never includes design payloads. GET does not mutate canonical state. Existing full route consumers remain compatible.

## Architecture ownership
Reconcile cascade/war_room/DESIGN.md and affected model.dsl, views.dsl, workspace.contract.json under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5. Add real new route/serializer/brief declarations to native cascade-dashboard-code, cascade-war-room-http-code and cascade-diagram-review-code with correct declaration kind, parent, sourcePath and sourceSymbol. Retain stable semantic IDs and remove obsolete edges. No changes to Workspace render algorithms or sibling inventory scope.

## Focused verification
Extend existing API/readiness/plan comparison tests rather than duplicate helper unit tests. Use expensive-call tripwires and counts for content reads; race document mutation during review-state; cover malformed identity, missing work, unavailable/uncommitted proposal and original-brief compatibility. Verify existing gzip/deadline behavior. Run source-contract validation and supported render checks for changed model; source links must resolve. Record normal read and failure/restart traces, commands/results, changed design reconciliation and limitations in Task closeout. Coordinate rendered navigation with the dependent independent verifier. Do not claim browser evidence from source-only checks.

## Skills

- skills/design/SKILL.md

## Test plan

TBD.

## Out of scope

TBD.
