---
id: task_052_004_001
title: Inventory and reconcile architecture contracts
tier: task
status: completed
parent: feat_052_004
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 80ddbf6b5a1b1ab8248db9660e59f799fe603ec0
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Inventory and reconcile architecture contracts

## Parent Feature

[feat_052_004](../../features/2_active/feat_052_004_architecture_reconciliation_and_end_to_end_verification.md)

## Depends on

None.

## Acceptance criteria

- Record the exact pinned lineage: Feature plan `cb146d35765bc3fdb5a7cb7361bcaad191f431cf`, Epic ancestor `c36b04d973a1935b6ea09a613c4eea3b893a497e`, and pinned source/artifact revision `50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a`.
- Inventory every affected design path and all 25 contract view keys from `workspace.contract.json`, assigning one owner, source symbols, required update, and verification result to each.
- Reconcile root and affected child `DESIGN.md` files with current behavior, source-linked symbols, Purpose/Evidence/Known gaps coverage, and no delivery chronology; record a concrete no-change rationale for landscape/system context unless the final diff changes the system boundary.
- Record the pinned source closure, five input hashes, expected semantic artifact hash, exported output inventory, normal/failure-resume flows, and bounded verification commands for downstream tasks.
- Do not modify product implementation, generated exports, report hashes, or another Task's scope.

## Files likely touched

- `docs/task_artifacts/task_052_004_001_architecture_inventory.md`
- Root and affected `cascade/**/DESIGN.md` files only when a current-design documentation correction is owned by this task.
- No product source, generated architecture export, or report artifact edits.

## Implementation notes

Establish the authoritative implementation/design baseline for Feature 4. The publication boundary is the exact pinned plan/design/model/artifact lineage. The contract inventory includes the 25 keys in `workspace.contract.json`, including integrated Code views. Source-contract checks must cover semantic IDs, `cascade.codeComponent`, `cascade.parent`, `cascade.sourcePath`, `cascade.sourceSymbol`, and native declaration kinds. Representative symbols include `ensure_feature_graph`, `FeatureGraphState`, `run_swe_turn`, `initPairedC4Review`, `createPairedNavigation`, `C4RenderScheduler`, and `parse_model_preferences`.

Known downstream gates must be reported, not repaired here: a four-view export versus the 25-view contract and any `architecture/review-units.json` byte-hash mismatch belong to Task 002. Task 003 consumes only an exact-lineage artifact accepted by Task 002.

## Skills

_(none)_

## Test plan

- `pytest -q tests/workspace/test_c4_source.py`
- `pytest -q tests/architecture/test_final_reconstruction_validation.py` as a diagnostic; distinguish Task 002 export/hash failures from Task 001-owned design/source checks.
- Verify all referenced paths, symbols, view keys, hashes, and lineage values in the committed inventory.
- Record clean-tree status and exact command results in the task artifact.

## Out of scope

- Reconstructing or rewriting `final-validation` exports, `reconstruction-evidence.json`, `final-validation-report.json`, or `architecture/review-units.json`.
- Changing product implementation/provider behavior.
- Substituting newer or unreviewed plan/design/model references.
- Claiming publication or completion while exact-lineage artifact, navigation, source, and recovery gates remain unresolved.
