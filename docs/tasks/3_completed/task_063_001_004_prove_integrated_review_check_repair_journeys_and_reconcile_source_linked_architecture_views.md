---
id: task_063_001_004
title: Prove integrated review-check repair journeys and reconcile source-linked architecture views
tier: task
status: completed
parent: feat_063_001
children: []
depends_on:
- task_063_001_003
owners:
- swe
skills: []
parent_rev: 4cf2abe0a0d27d18b63d19598c1ba792c0208c2a
created: '2026-12-11'
updated: '2026-12-11'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
---
# Prove integrated review-check repair journeys and reconcile source-linked architecture views

## Parent Feature

[feat_063_001](../../features/2_active/feat_063_001.md)

## Depends on

- task_063_001_003

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Using isolated real Git repositories, deterministic scripted forge/check transport and bounded scripted provider responses, drive production automation.poll_reviews → snapshot → persisted classifier → durable admission/queue → accountable owner turn through existing guarded repair/publication → original MR new fresh green → independent deterministic recheck. Prove for both Epic and Feature: unprotected target (authoritative empty forge-required set), explicit project Recovery contract red, approval pending, exact evidence + objective delivered once, owner repairs/publishes original branch, a new current green run restores check while merge/acceptance gates remain intact. Count actual provider invocations and persistence/queue identities; no mocked-away dispatch/postcheck proof or live forge credentials.
- Cover full parent criterion 6 matrix across existing tests and new integrated scenarios: native stacked retarget and changed upstream target, dependent MR inheriting previously corrected failure, stale old-head green/red, optional red, mandatory missing/pending, unknown forge policy, duplicate/concurrent ticks and restart after persistence/before admission/after admission/before delivery, failed repair/backoff/budget exhaustion, zero calls on healthy/unchanged passive. Check exact pair/run proof and safe diagnostics; no token spend on monitoring. Verify open and merged review acceptance and existing conflict/guard/publication regression paths; report which tests cover each criterion and actual results. Second representative adapter is explicitly owned by dependent Feature 002; keep common interface reusable and document integration point. No second adapter implementation here.
- Reconcile actual implementation diff against the design skill's architecture inventory in parent. Update integrated Structurizr model.dsl, views.dsl and workspace.contract.json together with actual semantic IDs, supported native custom Code views and correct declaration kinds. Review cascade-supervisor-components, cascade-watchdog-code, cascade-team-components, cascade-epic-code, cascade-feature-code, cascade-teams-code, cascade-task-code, cascade-war-room-components, cascade-war-room-http-code, cascade-dashboard-code; add/update source symbols and relationships for observation/policy, admission/delivery, budget/resume/postcheck and passive UI/action. Check landscape/context/container and board/workspace/Boss views; concrete unchanged reason or reconcile actual changed boundary. Every code node belongs to its real component, resolves checkout-relative sourcePath/sourceSymbol and declaration metadata; same meaning/IDs in contract. Follow existing mapping and revision-pinned review flow; do not overwrite accepted snapshots.
- Review owning root, cascade package, watchdog, Epic, Feature, Task and War Room DESIGNS against implementation and parent requirements. Preserve single requirement ownership, current-rule prose, normal/failure/restart and persistent state flows, links to model/rendered view and verification paths. Fix actual violations in owned design scope; route any cross-owner material gap. Review board/workspace/Boss interfaces to ensure no weakened delivery proof or new persistence/deployment destination. Do not invent components for minor helpers.
- Run source-contract validation and pinned local rendering with existing authorized image/browser. Prove via actual UI context→container→component→Code exploration, Level up, deep-link restoration and representative pinned source opens across affected owners; stale renamed/deleted source and changed component ownership fail closed. Check warm navigation artifact reuse, no new per-view startup and existing render bounds; record measured results, limitations. A successful static render alone is insufficient.
- Reconcile Task 002's additional Agent/Task execution boundary: prove expired persisted failure evidence cannot launch a delayed owner or reserved SWE turn, even if its material digest is unchanged. Resume only after fresh authoritative observation of the same material, using the existing action/claim/budget; no new authority or allowance. Test actual metered provider admission (not only construction of IncidentProviderTurn), including replay and exhaustion, using scripted provider transport. Fix narrowly scoped gaps demonstrated by these tests.
- Add `cascade/agent/DESIGN.md` and `cascade-agent-code` to the impact reconciliation. Trace `_mandatory_repair_turn`, `_mandatory_child_turn`, provider metering, `MandatoryReviewRequest`, `_route_epic_mandatory`, `reconcile_epic_check_publication` and `record_mandatory_check_restoration` through their real component ownership, source links, persistence and normal/interrupted flows. Apply the existing integrated navigation and pinned-source checks to the additional Agent view. No new component or runtime boundary is implied.
- Record actual revision/checks/scenarios, view keys, source symbols, design paths, ownership and unresolved gaps in Task closeout/work record (not in DESIGN.md), including one normal and one interrupted/restart repair traced against code, no historical delivery attribution in design.

## Files likely touched
tests/test_review_recovery_journey.py, tests/test_review_health.py, tests/watchdog/, tests/epic/, tests/feature/, tests/war_room/, tests/architecture/ and harness as appropriate; architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{model.dsl,views.dsl,workspace.contract.json}; relevant owning DESIGN.md and architecture links. Keep prior task implementation changes limited to concrete acceptance gaps discovered by tests within feature scope.

## Test plan
Run targeted integrated journeys/regression matrix, affected publication safeguards, C4 source contract/render/navigation browser tests using existing dependencies, report all commands and pass/fail/limits. No new dependencies or global coverage target.

## Out of scope
Team self-health/trunk sync/second adapter, lifecycle redesign, live provider/forge calls, accepting architecture without revision-pinned review, bypassing merge approval or expanding repair privilege.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
