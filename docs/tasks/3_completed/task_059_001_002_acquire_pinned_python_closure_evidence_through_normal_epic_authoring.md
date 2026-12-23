---
id: task_059_001_002
title: Acquire pinned Python closure evidence through normal Epic authoring
tier: task
status: completed
parent: feat_059_001
children: []
depends_on:
- task_059_001_001
owners:
- swe
skills: []
parent_rev: 608fd109e2add156a99404f093cbcefd7f0752b4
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
# Acquire pinned Python closure evidence through normal Epic authoring

## Parent Feature

[feat_059_001](../../features/2_active/feat_059_001.md)

## Depends on

- task_059_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Depends on
task_059_001_001.

## Acceptance criteria
- Implement acquire_dependency_review and the optional closed review_request contract from the Feature; invoke from normal write_dependency_manifest after durable declaration and before automatic verification/setup. Old callers/legacy manifests remain supported. Acquisition failure returns/persists incomplete diagnostics without pretending the canonical declaration failed or rolling it back.
- Automatically discover supported pinned baseline/project inputs using registered Epic base and target repository identity, then proposed project requirements plus canonical prerequisites. Support review_request report/constraint/extras/prerequisite mappings only after binding validation. No manual report prerequisite for ordinary supported static Python projects. Never use host installed packages as the baseline; installed-new requirements still appear new. Persist reusable complete normalized reports before any setup and reuse original baseline on restart/retry.
- Consume validated complete locks/reports first. For static pinned pyproject/requirements use existing trusted target Python/pip bounded dry-run reports with ignore-installed, wheel-only, disabled version/cache behavior. Honor extras/markers/constraints and transitive attribution. Avoid package imports, build hooks, sdist execution, arbitrary commands/paths and untrusted interpreter selection. Confine temporary files and cleanup; enforce 60-second/8-MiB limits and redact credentials. No installing/upgrading tooling. Unsupported/dynamic/cross-target-insufficient context yields explicit incomplete evidence.
- Resolve outside state lock; recheck manifest revision/fingerprint and target/context under lock before publishing. Stale/raced evidence never becomes current. Preserve prior baseline provenance on deliberate recapture; report current capture failure without rebaselining from changed installed state.
- Extend existing write_dependency_manifest tool schema/dispatch additively for review_request and equivalent provider paths; authoring_context explains automatic acquisition, evidence limitations and re-authoring. Existing canonical schema, verification, install approval, role allowlists and readiness gates remain intact.
- Reconcile cascade/epic/DESIGN.md and cascade/agent/DESIGN.md with actual authoring/acquisition entry points, persistence/restart flow and failure/isolation boundaries. Record native cascade-epic-code and cascade-agent-code symbols/relationships for final architecture task.

## Files likely touched
cascade/epic/dependency_review_acquisition.py (new), dependency_manifest_authoring.py, dependency_declaration.py, existing trusted executor helpers if needed; cascade/agent/mcp_wrappers.py and planning_turn.py only for normal authoring wiring; tests/epic/test_dependency_review_acquisition.py, test_dependency_manifest_authoring.py, tests/agent/test_dependency_declaration_phase.py; Epic/agent DESIGNs.

## Implementation notes
Use existing tooling only. An unavailable wheel/report is honest incomplete review, not permission for sdist execution or direct-only complete claims. Pinned source input reads must work with split target/tracking storage. No resolver/network/Git subprocess from GET; acquisition belongs to scoped planning authoring. Avoid holding dependency lock over resolution.

## Test plan
Exercise actual authoring path with controlled local reports/wheel fixtures and bounded resolver adapter: complete baseline/proposed closure, extras/markers/constraints, shared transitives, preinstalled-new, non-Python and unavailable reports, hostile URL/path, timeout/output bound, stale concurrent manifest, target mismatch, retry/reload after simulated setup retaining baseline. Verify CLI/provider schema dispatch and legacy no-request authoring. Run focused manifest authoring/check workflow, planning gate, declaration-phase and operation-authority regressions. No network or installation needed for tests.

## Out of scope
UI, additive status/HTTP projection, shared C4 files, new package manager/service/dependency, lifecycle or install authority changes.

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
