---
id: task_063_001_001
title: Normalize project mandatory review policy and authoritative current-run observations
tier: task
status: completed
parent: feat_063_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 1b42ada65abec48f39e1fa74fd6c93ce0af921de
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
# Normalize project mandatory review policy and authoritative current-run observations

## Parent Feature

[feat_063_001](../../features/2_active/feat_063_001.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Introduce the reusable typed periodic-check observation/request boundary defined in the parent feature (check ID/scope, accountable owner, bounded evidence and identity, common outcome, freshness/cadence, independent predicate). Keep adapters deterministic; timestamps/diagnostic formatting excluded from stable material generation; no new scheduler or durable ledger.
- Add validated optional automation.mandatory_review_checks to existing configuration, default empty on foreign/legacy projects; configure this repository with exact "Recovery contract" name. Malformed values fail closed for this check, without starting a model. Preserve existing automation cadence, other supervisor lanes and approved project-config provenance. Combine known forge requirements and project requirements, retaining known-empty versus unknown forge policy and source/producer constraints.
- Extend existing merge_request_snapshot evidence and review classifier for both GitHub and GitLab. Current MR URL/refs, both heads, exact run ID/attempt and producer, head/candidate binding must be supported by authoritative bounded reads; stale old-head green or red, moved target with unproven pair, ambiguous duplicate name/producer, partial/truncated transport, malformed policy/results become explicit unavailable/prerequisite. Do not claim an MR merge-result run tests a pair merely by attaching the latest target to a source-only observation. Unknown policy cannot prove green. Confirmed current mandatory red takes precedence over approval, even on unprotected target, and over unrelated pending/missing obligations; optional failures are not mandatory. Preserve existing conflict/feedback and merged-result proof behavior, no new bypass.
- Persist normalized evidence through record_feature_review_evidence, with generation, policy provenance, check IDs, bounded timestamps and additive common outcome; native retarget is reclassified against reconciled identity only. Keep existing bounded projection compatibility and stale/malformed refusal.
- Extend existing transport/tests to prove empty forge policy + mandatory red vs approval; union policy; optional failure; missing/pending; stale source/target; ambiguous producer/identity, unknown and transport errors; both forge routes, native retarget and exact merged-result regression. Where a forge cannot prove identity, provide named prerequisite and test fail-closed. No live credentials, no setup.
- Update cascade/watchdog/DESIGN.md and applicable package design for current policy/observation boundary and failure flow with source-linked symbols and stable local IDs linked to REQ-ROOT-CHECK-001. Preserve root ownership and current-behavior wording. Final Task reconciles C4 model.

## Files likely touched
cascade/watchdog/config.py, cascade.toml, cascade/tracking.py, cascade/review.py, cascade/review_health.py (observation/classification only), small common contract module under existing supervisor/package boundary if necessary; focused tracking, review health, config and persisted evidence tests; owning designs.

## Test plan
Run focused tests for config, forge snapshots, health classifier, persisted observation/projection and stacked retarget; report exact commands/results and any unsupported evidence. Include existing accepted merge/check regressions. No whole-suite mandate.

## Out of scope
Owner admission, repair publication, postcheck and UI implementation belong to successor tasks. No change to trunk sync, accepted snapshots or repository installation.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
