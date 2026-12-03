---
id: task_059_001_001
title: Persist bounded dependency review evidence and compute resolved package deltas
tier: task
status: completed
parent: feat_059_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 9f7d4b005ed62e7129737b4cf5b93354f226e9b8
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
# Persist bounded dependency review evidence and compute resolved package deltas

## Parent Feature

[feat_059_001](../../features/2_active/feat_059_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Depends on
None.

## Acceptance criteria
- Implement the Feature's schema-1 ReviewSnapshot/ResolutionEvidence/ResolvedPackage and metadata state contracts in a dedicated Epic review module, separate from canonical manifest/readiness/approval stores. Implement read_dependency_review, write_dependency_review and pure delta calculation; project_package_review integration is assigned later.
- Confine sidecars/artifacts to registered repositories and owning Epic planning storage, support split target/tracking, use existing lock/commit conventions with optimistic revisions and atomic persistence. Missing/invalid/oversized data is explicit; never truncate a closure and call it complete. Enforce the Feature's size/count/text bounds and credential redaction.
- Preserve baseline across manifest verification/retry/reload and proposed evidence updates. Deliberate base/target/selection recapture requires explicit context change with preserved baseline provenance. Validate manifest fingerprint/revision, target, input revision/digest and artifact identities before accepting current evidence. Reads are mutation-free.
- Deterministic delta compares like target/selection: added direct/transitive packages, version or artifact replacements, shared transitive deduplication and introduction attribution; omit removed/unchanged packages. Ambiguous artifact/closure/marker evidence remains incomplete. Missing metadata stays unknown/not_assessed; explicit evidenced none remains distinct. Licences preserve all attributable expressions/labels; datasets and security facts carry provenance, no verdicts.
- Update cascade/epic/DESIGN.md with owning stable local requirements/decisions, real implementation symbols, persistence/concurrency, restart/recapture and failure flow; link root REQ-ROOT-DEPENDENCY-001 rather than duplicate it. Keep existing verification authority prose accurate. Record integrated cascade-epic-code changes needed by final task.

## Files likely touched
cascade/epic/dependency_review.py (new), tests/epic/test_dependency_review.py (new), cascade/epic/DESIGN.md; narrowly factored Epic evidence modules only if necessary.

## Implementation notes
Use Python standard library and existing repository helpers. Preserve legacy manifest schema. Evidence is informational and may be incomplete without granting or denying new lifecycle authority. Match the Feature's exact API/data contract; raise a spec gap instead of inventing approvals.

## Test plan
High-signal fixture tests: unchanged/direct/transitive closure, shared edges, replacement version/artifact, removed packages, preinstalled-new independent of installed state, multiple licences, known/none/unknown datasets, malicious/oversized text. Owned persistence/reload/concurrent stale write; base/target/context mismatch, corrupt/missing artifacts, path escape/symlink and split-repository provenance. Run existing manifest/evidence tests affected by helper reuse. No external network or installs.

## Out of scope
Resolver subprocess acquisition, MCP authoring wiring, status/HTTP/UI changes, shared C4 model edits, changes to installation/check authority.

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
