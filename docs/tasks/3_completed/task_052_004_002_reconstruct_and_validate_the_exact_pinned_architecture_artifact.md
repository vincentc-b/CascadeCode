---
id: task_052_004_002
title: Reconstruct and validate the exact pinned architecture artifact
tier: task
status: completed
parent: feat_052_004
children: []
depends_on:
- task_052_004_001
owners:
- swe
skills: []
parent_rev: 13de99e0ee966f65750085ce0d7bae010cb4f8fb
created: '2026-12-01'
updated: '2026-12-01'
provider: codex
flex_mode: false
models:
  swe: gpt-5.6-sol
---
# Reconstruct and validate the exact pinned architecture artifact

## Parent Feature

[feat_052_004](../../features/2_active/feat_052_004_architecture_reconciliation_and_end_to_end_verification.md)

## Depends on

- task_052_004_001

## Acceptance criteria

- Reconstruct only from the pinned Structurizr source closure at revision `50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a`, using `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md`, `workspace.dsl`, `model.dsl`, `views.dsl`, and `workspace.contract.json` as the declared inputs. Do not substitute newer exports or unreviewed references.
- Repair the exported-view drift: the contract inventory must remain exactly `cascade-approval-code`, `cascade-landscape`, `cascade-context`, `cascade-containers`, `cascade-supervisor-components`, `cascade-team-components`, `cascade-epic-code`, `cascade-feature-code`, `cascade-task-code`, `cascade-teams-code`, `cascade-war-room-components`, `cascade-diagram-review-code`, `cascade-comparison-render-code`, `cascade-cli-components`, `cascade-board-code`, `cascade-agent-code`, `cascade-watchdog-code`, `cascade-boss-code`, `cascade-collaboration-code`, `cascade-war-room-http-code`, `cascade-architecture-browser-code`, `cascade-dashboard-code`, `cascade-workspace-commands-code`, `cascade-diagnostics-code`, `cascade-workspace-code`; the four captured non-Code exports alone are insufficient.
- Validate every modeled Code element's `cascade.parent`, confined `cascade.sourcePath`, `cascade.sourceSymbol`, and native declaration kind against source. Representative symbols include `ensure_feature_graph`, `FeatureGraphState`, `run_swe_turn`, `initPairedC4Review`, `createPairedNavigation`, `C4RenderScheduler`, and `parse_model_preferences`.
- Recompute and record SHA-256 for the semantic workspace JSON and every exported SVG/regular output. A mismatch remains a blocker; do not rewrite an accepted snapshot silently.
- Validate semantic IDs for all contract elements/relationships and reject stale, renamed, deleted, disconnected, or wrong-owner Code links.
- Produce a machine-readable reconstruction report naming exact inputs, output inventory, hashes, commands, and unresolved limitations for Task 003.

## Files likely touched

- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{README.md,workspace.dsl,model.dsl,views.dsl,workspace.contract.json}`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/final-validation/{json,svg,manifest.json}`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/reconstruction-evidence.json`
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/final-validation-report.json`
- `docs/task_artifacts/task_052_004_002_*` (if the repository’s artifact convention requires a closeout)

## Implementation notes

The exact pinned source revision and contract are the publication boundary. The known failure is not evidence that a newer model is correct: compare the regenerated workspace's view keys and hashes to the pinned contract and source closure. Keep all outputs confined to the target architecture artifact; no product implementation or unrelated Task scope is authorized.

## Skills

_(none)_

## Test plan

- `pytest -q tests/workspace/test_c4_source.py`
- `pytest -q tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py`
- `pytest -q tests/architecture/test_final_reconstruction_validation.py`
- Run the repository's pinned source-contract validator and exact render/export commands from the pinned artifact README with network disabled where supported.
- Record both pass/fail output and the exact artifact/hash lineage; a failed hash or missing Code view keeps publication blocked.

## Out of scope

- Changing the product implementation or provider behavior.
- Replacing the pinned plan/design/model with a later revision.
- Promoting architecture reviews or claiming publication; those require independent review/acceptance evidence.
