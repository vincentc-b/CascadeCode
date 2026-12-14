---
id: task_052_004_003
title: Run end-to-end architecture navigation and recovery verification
tier: task
status: completed
parent: feat_052_004
children: []
depends_on:
- task_052_004_002
owners:
- swe
skills: []
parent_rev: b62af633eac2d270adde432e10add3e4fd945ff2
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Run end-to-end architecture navigation and recovery verification

## Parent Feature

[feat_052_004](../../features/2_active/feat_052_004_architecture_reconciliation_and_end_to_end_verification.md)

## Depends on

- task_052_004_002

## Acceptance criteria

- Against the exact artifact accepted by Task 002, exercise a representative UI/API path from `cascade-context` through `cascade-containers`, the owning component view, and its integrated Code view; verify Level up returns to the component and context views.
- Verify deep-link restoration and pinned-source opening for representative symbols `ensure_feature_graph`, `FeatureGraphState`, `run_swe_turn`, `initPairedC4Review`, `createPairedNavigation`, and `C4RenderScheduler`, including source revision/path/symbol identity.
- Trace one normal path (feature/task graph construction through checkpoint persistence and delivery) and one failure/isolation path (stale source or render/hash mismatch fails closed, then restart/resume uses the persisted checkpoint or explicit refresh prerequisite). Tie each step to current source and the owning DESIGN.md.
- Exercise renamed/deleted-symbol and changed-component-owner fixtures; stale links must be rejected and must not open unpinned source.
- Measure warm navigation/render reuse and bounds using the supported local renderer/API. Confirm new view visits do not start an unbounded process per view and that render, source-byte, response-size, and timeout bounds remain enforced. If the UI/renderer is unavailable, record the concrete routed gap and retain source-contract evidence; do not infer success.
- Closeout must list reviewed design paths, view keys, source symbols, commands/results, artifact revision and hashes, normal/failure-resume traces, and every unresolved gap. Publication remains false until exact lineage and all required safeguards pass.

## Files likely touched

- `docs/task_artifacts/task_052_004_003_*`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/final-validation-report.json`
- `architecture/reconciliation-receipts.json` only if the existing review/publication workflow explicitly requires it
- No DESIGN.md or product source edits unless Task 001/002 identify a concrete current-design correction within the authorized scope.

## Implementation notes

The landscape/system-context level is a no-change check unless the final diff changes external actors or system boundaries; record that concrete rationale. Root `DESIGN.md` must include its required Evidence section, and affected child designs must retain source links and Evidence/known-gap coverage. Treat a successful render as insufficient when Code connectivity, deep links, pinned source, or recovery evidence is absent.

## Skills

_(none)_

## Test plan

- `pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py`
- `pytest -q tests/architecture/test_final_reconstruction_validation.py`
- Run the supported architecture browser/API journey for context→container→component→Code, Level up, deep links, and source opening.
- Run focused warm-navigation/render-bound checks and capture measured timings/resource bounds.
- Record expected versus observed results, including any pre-existing planning-gate failures distinguished from Feature 4 checks.

## Out of scope

- Product implementation changes outside the exact architecture artifact/design reconciliation.
- Substituting a newer artifact or accepting a hash mismatch.
- Resolving unrelated historical evidence/reconciliation gaps owned by other work.
