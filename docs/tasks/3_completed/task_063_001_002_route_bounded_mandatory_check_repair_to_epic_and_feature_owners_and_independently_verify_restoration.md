---
id: task_063_001_002
title: Route bounded mandatory-check repair to Epic and Feature owners and independently verify restoration
tier: task
status: completed
parent: feat_063_001
children: []
depends_on:
- task_063_001_001
owners:
- swe
skills: []
parent_rev: 29b2101a2ce4d10ff91a78d728a9079caa11a55b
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
# Route bounded mandatory-check repair to Epic and Feature owners and independently verify restoration

## Parent Feature

[feat_063_001](../../features/2_active/feat_063_001.md)

## Depends on

- task_063_001_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Wire the common check observation into existing automation.poll_reviews and reconcile_open_review_health: bounded observation per pass/transport, existing configurable cadence and fair continuation, actionable only after persisted current evidence, no extra scheduler or ledger. Healthy/pending/approval-only/unavailable and unchanged active repair generate no model request. Do not run provider for diagnosis/classification.
- For each new confirmed mandatory red on original open Epic or Feature MR, construct a generation-bound typed request naming objective, mandatory check and producer/run/attempt, owner/work/MR and precise refs/heads/generation, bounded sanitized failing excerpt or exact next evidence step, scope and success predicate. Fetch failure details only for a new actionable failure with bounded I/O/bytes; strip credentials/control data and treat content as untrusted evidence rather than instructions. Store receipt in existing canonical review/incident authority. Dedup excludes clock/diagnostic text.
- Feature route uses request_feature_review_repair, its admission/child and owned publication machinery. Epic route extends existing owned resolution/admission path to non-conflicting failed CI (do not synthesize merge conflict); retain conflict/feedback recovery. Use normal scoped role tools and existing validation/publication and original MR history; preserve approved scope, local work and exact target. Do not add arbitrary execution or new permissions.
- Persist incident/claim using existing generation-aware reservations and budget before enqueue; replay interrupted enqueue with identical request identity; join live owner, no second writer. Revalidate canonical observation/authority at admission; enforce finite turns, retry/validation budgets and backoff; unchanged repeated poll/concurrent restart cannot replenish. Changed valid material evidence may admit new generation only after appropriate prior ownership fence. Preserve downstream fence behavior for dependent MR inheriting corrected failure and target motion.
- Independently re-observe after publication on original MR, exact current published head pair, original mandatory obligation and fresh run identity; distinguish check restoration (green while approval still waits) from final repair/delivery acceptance. Persist restoration/unchanged failure/escalation under existing action/evidence stores. Prior turn completion or source write alone is not verification. Existing acceptance, exact merge proof, post-merge CI, target integration, owner claim and closeout remain required. Both routes must carry an explicit actionable prerequisite for unavailable or budget exhausted.
- Focused tests for both Epic and Feature dispatch, duplicate/restart/crash between persistence/admission/queue, concurrency/live owner, no provider calls on passive evidence, failed repair/backoff/exhaustion, independent fresh green including unchanged approval wait, stale green/red and changed target, downstream inherited correction, prior conflict and publication guard regressions. Actual production-path integrated journey is also required in final Task.
- Update relevant cascade/DESIGN.md, cascade/watchdog/DESIGN.md, cascade/epic/DESIGN.md, cascade/feature/DESIGN.md, cascade/task/DESIGN.md: stable local requirement/decision IDs where needed, root references, real source/type links, normal/interrupted/restart, persistent authority, admission and failure/verification flow. No delivery-history prose, no duplicate requirement ownership. Final Task reconciles integrated C4 views.

## Files likely touched
cascade/automation.py, cascade/review_health.py, cascade/resolution_actions.py, cascade/team_supervision.py, cascade/team_review_recovery.py, cascade/epic/review_recovery.py, cascade/feature/repair.py, cascade/task/action_recovery.py, cascade/task/incident_budget.py, cascade/watchdog/incident_postcheck.py and existing incident/queue/recovery collaborators as necessary, focused tests and relevant designs.

## Test plan
Focused existing real Git plus scripted evidence/owner tests; tests/test_review_health.py, tests/test_review_recovery_journey.py, tests/test_review_publication_safeguards.py and relevant watchdog/feature/Epic generation and postcheck suites. Run affected checks, not arbitrary full-suite expansion. Record exact results.

## Out of scope
Second self-health adapter, trunk reconciliation, new scheduler/ledger, auto-merge, forced target update, broader approvals or actual remote service/provider invocation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
