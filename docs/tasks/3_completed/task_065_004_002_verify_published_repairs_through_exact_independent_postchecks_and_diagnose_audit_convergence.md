---
id: task_065_004_002
title: Verify published repairs through exact independent postchecks and diagnose audit convergence
tier: task
status: completed
parent: feat_065_004
children: []
depends_on:
- task_065_004_001
owners:
- swe
skills: []
parent_rev: 846984d1da8f3d756786b1f17377e598c3e7feac
created: '2026-12-24'
updated: '2026-12-24'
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
    epic_architect: gpt-5.6-sol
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
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
---
# Verify published repairs through exact independent postchecks and diagnose audit convergence

## Parent Feature

[feat_065_004](../../features/2_active/feat_065_004.md)

## Depends on

- task_065_004_001

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Scope
Own the independent postcheck and production evidence boundary. Preserve distinct publication, current-head restoration, independent repair verifier, accepted-merge CI, intended-target delivery and lifecycle receipts. Verify the active repair's actual independent acceptance assignment against exact integrated material, including successful/failed verifier and correction, reuse on unchanged evidence, and refusal/invalidation after relevant change. Keep completed status and project the actual remaining operation. Reuse existing guarded owners and publisher. Task 002 is the sole owner of the bounded project-mandatory check correction under Epic dec_029/030. Use Feature 003's completed authority/publication deliveries and its immutable negative finding on 7ce3174e8a239f6c1cbcdba27cf7bf45d08d2c44 as inputs.
## Acceptance
Diagnose tests/test_late_repair_convergence.py::test_watchdog_owner_repair_delivers_and_independently_verifies_once[split-roots] at 72746ec6995e30728494db3315b9a18b8cc86557 and the exact Task 003 prechange baseline under equivalent bounded conditions. Trace project_audit_observation → dispatch_audit_recovery → _bounded_admission → _incident_contract/_bind_original_incident → claim → _execute_reservation → owner adapter/postcheck. Preserve the original incident, budget, generation, one claim and execution, and restart/idempotence; keep changed-generation, stale-owner, interrupted-admission and unavailable-postcheck negatives. Never raise the timeout to mask the failure or infer the Feature 002 continuation cause applies. Compare colocated and split-root publication versus postcheck evidence and retain exact causal handoff (Feature 001 for an established admission cause). Green source checks cannot replace accepted-SHA checks. Correct the shared snapshot-to-restoration boundary so persisted current evidence proves an actual success/passed conclusion for the original project-mandatory name and producer, a distinct run, unchanged effective policy and the exact original review's published source/target pair. Require this with known-empty forge policy. Carry explicit pass evidence through the registry and compare it at the restoration write. Publication and candidate validation remain distinct receipts. Reproduce the original skipped case and exercise neutral, missing, pending, cancelled, stale, moved, malformed and legacy rows without explicit pass evidence, plus fresh passing, repeat, interruption and restart/reload controls. Preserve optional and forge-only semantics, original action/generation, exact source lease, authority, single writer and finite budgets. Check persisted Watchdog and War Room agreement.
## Architecture
Own affected cascade-watchdog-code, cascade-boss-code and cascade-feature-code entries and shared/Watchdog/Boss/Feature design detail. Trace cascade/tracking.py::merge_request_snapshot, _github_check_results and _check_state through registry persistence to cascade/watchdog/incident_postcheck.py::record_mandatory_check_restoration and the action ledger. Reconcile cascade/DESIGN.md and cascade/watchdog/DESIGN.md and the native snapshot, normalization and restoration nodes and relationships with the delivered functions and source contract. Trace normal, refusal and restart behavior, including registry and action-ledger writes, replay and compare-and-set gates. Reconcile War Room design and Code if its persisted interface changes, with a concrete final-diff reason otherwise. Also trace reconcile_open_review_repair, reconcile_epic_check_publication, mark_feature_repair_verified and feature_delivery_view. Expand Feature adapter Code only if causal evidence reaches it. Supply typed sanitized postcheck/operation projection to the War Room Task. Verify actual symbols and lifecycle transitions against the final diff, retaining the Feature architecture acceptance contract.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
