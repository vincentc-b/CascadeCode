---
id: task_059_001_003
title: Expose bounded package review through shared dependency projections
tier: task
status: completed
parent: feat_059_001
children: []
depends_on:
- task_059_001_002
owners:
- swe
skills: []
parent_rev: 2fa89f56c191a9a57c2b1aa37f2c4dbf2fa04848
created: '2026-12-03'
updated: '2026-12-03'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: low
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-sol
    epic_architect: gpt-6.2-sol
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: low
  flex_mode: false
  document_revision: e73bc04e38860a5ec888795e2f0e70b8f2906e55
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:910fecfb255a4719a9918f56d4d7e8ebfbc9edeff0b6a5afa70dd99c309cdd4d
  selection_fingerprint: sha256:a1220c23ad7cdb21572c0c6b3b4fde2249a5f55539d25c12629556caa81f5ac2
---
# Expose bounded package review through shared dependency projections

## Parent Feature

[feat_059_001](../../features/2_active/feat_059_001.md)

## Depends on

- task_059_001_002

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Depends on
task_059_001_002.

## Acceptance criteria
- Implement project_package_review per Feature contract and add package_review to every project_dependency_status path, including missing/invalid manifest and unavailable legacy evidence. Keep all existing canonical dependency rows, bindings, readiness/status and errors compatible.
- Complete empty delta and explicit no-dependency state differ from missing/stale/incomplete/unavailable evidence. Validate current manifest/target/context identity using bounded persisted facts; no Git/resolver/network/import execution or writes during status/board GET. Enforce projection bounds with total/omitted counts and visible incomplete overview, never silently truncate complete evidence.
- Package rows contain exact new release/artifact, previous version when known, direct/transitive attribution, sourced licences/datasets/security and integrity facts, preserving unknown/not_assessed/none. Projection cannot manufacture installation approvals from transitives or change existing setup scope.
- Ensure serialize.py board/Feature-room state and dependency_routes action success/error responses expose the same additive review projection. Missing/stale review must not hide existing failed checks, stale approvals, missing manifest diagnostics or baseline prerequisite actions. No resolver invocation during HTTP read or response serialization.
- Reconcile Epic and War Room DESIGN boundaries/source links for pure evidence projection, persisted state and incomplete/restart behavior. Inspect actual cascade-war-room-http-code entry points and record concrete changed/no-change results for final architecture task; record dashboard symbols and relationships without competing model edits.

## Files likely touched
cascade/epic/dependency_review.py, dependency_status.py; cascade/war_room/serialize.py, dependency_routes.py; tests/epic/test_dependency_status.py, tests/war_room/test_dependency_actions_api.py and relevant serialization/read tests; Epic/War Room DESIGNs.

## Implementation notes
Canonical readiness and actions remain authorities; package_review is additive informational data. Never allow review parsing exceptions to make whole board unavailable. Reuse the same projection path rather than divergent HTTP/board logic.

## Test plan
Persisted fixture integration across status and HTTP: normal/new rows, complete empty, explicit none, missing/invalid manifest, legacy absent review, stale revision, nonmatching target, unknown metadata and malformed/oversized evidence. Assert GET is read-only and cannot invoke resolution/network/subprocesses; verify split repository identity and unchanged exact approval payload validation, stale approval rejection, retry identity/continuation. Run focused dependency status, actions, planning gate and approval regressions.

## Out of scope
Browser rendering, new lifecycle gates, setup operations, shared architecture model edits.

## Parent Feature
feat_059_001 (epic_059), pinned by generated parent_rev. Read its Data structures, API contracts and diagram-impact inventory as the sealed interface contract.

## Skills
Default SWE role playbooks plus skills/design/SKILL.md for design reconciliation; no new software installation is authorized.

## Delivery documentation
Review changed DESIGNs against final code, source links, parent/child interfaces, stable requirement/decision ownership and current-behavior prose. No work IDs/history in DESIGNs. Record reviewed paths, actual checks and unresolved gaps in Task closeout. Shared model/views/contract edits belong to the final architecture task; report source symbols and impacts for that task. Do not rewrite accepted architecture snapshots.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
