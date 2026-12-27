---
id: task_062_003_002
title: Prove two-tier MR recovery and guarded publication with real Git
tier: task
status: completed
parent: feat_062_003
children: []
depends_on:
- task_062_003_001
owners:
- swe
skills: []
parent_rev: 8337a8bb4c78579a0dac492c16bf1ab24c44ca5c
created: '2026-12-09'
updated: '2026-12-09'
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
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
---
# Prove two-tier MR recovery and guarded publication with real Git

## Parent Feature

[feat_062_003](../../features/2_active/feat_062_003.md)

## Depends on

- task_062_003_001

## Acceptance criteria

- Exercise one isolated real-Git Feature-to-owning-Epic and one Epic-to-configured-trunk journey with scripted GitHub/GitLab transport, real owner admission and queue delivery, semantic conflict resolution, guarded publication to the original source branch and fresh tier-specific independent postcheck. Prove restart and concurrent admission join the same action/generation; clean and unchanged passive polls spend zero provider turns.
- Cover pending/unknown policy or checks, stale observed heads and source lease refusal, failed candidate validation, dirty or unavailable owner checkout, and preservation of CI/feedback repair and normal approval/review gates. On refusal, assert unchanged remote heads, bounded spending and an actionable prerequisite. Separate prospective validation, accepted merge, exact merge-SHA CI, physical-board proof, operator-local trunk sync and independent verification in board/room/open-review reads.
- Reconcile the final integrated diff against the Feature diagram-impact inventory for `cascade-landscape`, `cascade-context`, `cascade-containers`, War Room and supervisor components, and native `cascade-dashboard-code`, `cascade-war-room-http-code`, `cascade-feature-code`, `cascade-epic-code`, `cascade-watchdog-code`, `cascade-teams-code`, `cascade-boss-code` and `cascade-workspace-code` wherever ownership or retirement collaborators change. For each level record the changed symbols/relationships or a source-grounded no-change reason, owning DESIGN.md, stable semantic IDs, declaration kind/owner, source contract and links.
- Validate the source contract and local rendering; verify Context → Container → Component → Code, Level up, restored deep links and representative pinned source, including stale/renamed/deleted symbols. Trace one normal and one failure/restart path; measure warm artifact reuse and render bounds. Record actual checks, design files reviewed and unresolved gaps in the Task closeout.

## Files likely touched

- `tests/test_review_recovery_journey.py` or a focused adjacent real-Git journey test for the Epic-to-trunk path.
- `tests/feature/test_review_generations.py` or a focused adjacent real-Git journey test for the Feature-to-Epic path.
- `tests/war_room/test_open_reviews_api.py` only if the integrated two-tier assertions expose a projection defect; route fixes belong to the original Task 001 recovery path.
- Affected owning `cascade/**/DESIGN.md` files and `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}` only where the delivered implementation changes a source-linked boundary or declaration.

## Implementation notes

Build high-signal isolated real-Git end-to-end regression coverage for Epic-to-trunk and Feature-to-Epic review recovery using scripted GitHub/GitLab transport and real owner admission/queue delivery. Cover semantic conflict, same-original-branch guarded publication, independent postcheck, restart/deduplication, zero-provider passive polls, pending/unknown checks, stale heads and lease refusal, failed validation, unavailable or dirty checkout, concurrent admission, CI/feedback repair and normal gates. Assert read-only War Room projection and distinct operator-local post-merge trunk-sync failure against Task 001's contract. Reconcile affected shared/Watchdog/Feature/Epic/Teams design and source-linked Structurizr Code views with actual implementation; validate source contract, local render/navigation and source opening where supported. Keep test fixture bounded and avoid redundant lower-level cases.

## Skills

_(none)_

## Test plan

1. Add committed real-Git regression tests for the two original-review routes using temporary repositories and scripted forge responses. Exercise actual owner admission, queue receipt, semantic resolution, guarded publication, fresh independent postcheck, and restart/deduplication. Reuse existing fixture helpers where they preserve the real Git and lifecycle boundaries.
2. Add focused refusal branches for unknown checks, stale heads or lease, failed validator, dirty or unavailable owner, and concurrent admission. Assert no remote movement or paid provider work on passive and refusal paths; keep CI/feedback and approval gates intact.
3. Run the new journey tests and the affected War Room/API and architecture contract checks. Record exact commands, results, changed design paths and no-change reasons, source-linked navigation, pinned source, warm reuse and render measurements in the Task closeout. A successful test without a committed deliverable is not Task completion.

## Out of scope

- A new forge client, repair authority or background scheduler.
- Product source changes outside defects found by the two-tier integration journey; route those through the owning recovery path.
