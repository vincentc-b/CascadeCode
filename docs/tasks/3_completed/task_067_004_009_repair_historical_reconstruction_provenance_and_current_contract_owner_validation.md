---
id: task_067_004_009
title: Repair historical reconstruction provenance and current contract owner validation
tier: task
status: completed
parent: feat_067_004
children: []
depends_on:
- task_067_004_007
owners:
- swe
skills: []
parent_rev: 95bccd308bf057bd329bc7cde3a9252a861c4bb3
created: '2026-12-22'
updated: '2026-12-22'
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
# Repair historical reconstruction provenance and current contract owner validation

## Parent Feature

[feat_067_004](../../features/2_active/feat_067_004.md)

## Depends on

- task_067_004_007

## Acceptance criteria

- For issue #361, reproduce the three historical comparisons and current base-view owner assertion; establish exact declared historical Git commit/path/blob provenance for each manifest input, exported contract/view/semantic ID comparison, report artifact and registry review-unit references. Verify actual revision existence and SHA256; demonstrate where bytes were originally captured and report any irreconcilable provenance with specific failure.
- Historical manifest, exports, reports, ledger, review units and digests retain their original bytes. Historical IDs/views/owner compare to historical contract, historical review entries to pinned registry; current model validates required base views, legal present owner and fragment owner agreement, semantic/source integrity and current ownership linkage without introducing a new hardcoded delivery owner.
- Preserve all existing meaningful assertions, negative checks for invalid owners/fragments, corruption and missing revision, and source linkage. Add focused negative regression proof if existing tests fail to catch a corrupted/missing pinned blob or incorrect owner. Unexplained provenance must fail clearly; no blessing current bytes.
- All seven final reconstruction and all five reconstructed design cases pass on candidate with no skips/xfails. Record exact revision/commands, provenance table, negative checks, test results and review of current root/Workspace/War Room designs and native views. Route actual implementation or historical artifact deficiency to owner without changing these artifacts.

## Files likely touched

- `tests/architecture/test_final_reconstruction_validation.py`, `tests/architecture/test_reconstructed_design.py`
- Nearby test-only architecture helper or regression test if needed for reused pinned-blob provenance.
- `docs/feature_artifacts/feat_067_004/reconstruction-repair/` (provenance and evidence)

## Implementation notes

Issue #361, Epic dec_005, Feature dec_011. Read original final-validation/manifest.json, final-validation-report.json, reconstruction-evidence.json, historical accepted export and artifact revisions and their Git history. Resolve actual declared artifact revision/path with verified Git blobs, not an unrelated revision search that merely matches the digest; if historical recorded revisions differ from generation inputs, establish source evidence and document exact rationale. Distinguish historical epic_064 from current valid ownership, retain current validate_c4_workspace and semantic ID uniqueness, required base views, owner/fragment and source anchor validation. Inspect current Workspace C4 contract and historical reconciliation source (validate_c4_workspace, build_acceptance_summary), War Room pinned architecture preview links; production behavior and native views should need no changes. Retain exact historical exports/reports and source contract; no publication mutation.

## Skills

_(none)_

## Test plan

- `python -m pytest -q tests/architecture/test_final_reconstruction_validation.py tests/architecture/test_reconstructed_design.py` (seven plus five original cases), before/after with actual failures and count.
- Exercise corruption, missing/replaced revision or blob, mismatched owner/fragment and required views/source integrity through existing focused validation tests or minimal test-only regression. Run current source-contract validation on candidate and compare historical source/manifest/report bytes unchanged.

## Out of scope

- Provider fixture work, production architecture/source changes, accepted snapshots, historical artifact regeneration, modified manifests/hashes/exports/reports/review units, weakened acceptance gates, skips or new hardcoded current owner.
- No implementation of unrelated architecture model or UI work. Route irreconcilable evidence to Feature Lead.
