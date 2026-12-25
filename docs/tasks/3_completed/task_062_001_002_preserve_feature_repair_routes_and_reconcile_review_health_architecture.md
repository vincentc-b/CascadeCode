---
id: task_062_001_002
title: Preserve Feature repair routes and reconcile review-health architecture
tier: task
status: completed
parent: feat_062_001
children: []
depends_on:
- task_062_001_001
owners:
- swe
skills: []
parent_rev: 2bd213dcea82e3730de844a48470f71792847ae9
created: '2026-12-08'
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
# Preserve Feature repair routes and reconcile review-health architecture

## Parent Feature

[feat_062_001](../../features/2_active/feat_062_001.md)

## Depends on

- task_062_001_001

## Acceptance criteria

- Inspect the merged Task 1 implementation and focused Feature repair tests. Verify Feature-to-owning-Epic and supported stacked review repair retain generation-bound URL, route, source/target heads and owner checks. Exercise actionable conflict, failed checks and feedback; repeated/concurrent polls and restart must join one durable repair generation. Add one focused regression only for a demonstrable uncovered behavior or fix a regression found during verification.
- Verify pending, missing, stale, unknown, approval-only, forge-unavailable and clean/unchanged observations do not launch a provider. Check changed route or heads requires fresh admission, GET/refresh is read-only, and publication and independent postcheck still enforce their existing gates. Record actual evidence and limits in Task closeout.
- Complete the current-behavior review-health section in `cascade/watchdog/DESIGN.md` with source-linked normal and refusal/restart traces. Name registry observation persistence, Epic resolution-action admission, Feature repair request, queue delivery, checkpoint replay, Task-owned incident budget, guarded publication, and independent postcheck. Explain which evidence survives restart and which failure gates prevent a provider turn. Reconcile the package summary in `cascade/DESIGN.md` only where its boundary statements differ from final source.
- Inventory `cascade-context` and `cascade-containers` against the final diff, recording concrete no-change reasons if boundaries remain. Reconcile `cascade-supervisor-components`, `cascade-team-components`, `cascade-watchdog-code` and affected Epic/Feature native Code views, source contract and real declaration kinds with final implementation symbols and ownership. Task 1 already added the Epic conflict Code node; retain accurate existing nodes and update only remaining gaps.
- Validate the source contract and supported local render; inspect Context → Container → Component → Code, Level up, deep-link restoration and pinned source for representative nodes. Record actual commands, measured warm artifact reuse/render bounds, source/design links, normal and failure/restart evidence and gaps in Task closeout. Do not rewrite accepted architecture snapshots outside the revision-pinned proposal workflow.

## Files likely touched

`cascade/watchdog/DESIGN.md`; `cascade/DESIGN.md`, `tests/test_review_health.py`, focused Feature repair tests, and the authoritative architecture model, views and source contract only if final-source reconciliation finds a specific gap.

## Implementation notes

Task 1 already delivered the normalized Epic route, source-linked Code node and Epic regression. Complete the missing cross-owner design trace in `cascade/watchdog/DESIGN.md`; use precise source links to the observer, resolution action, Feature request, queue/checkpoint, budget, publication and postcheck entry points. Keep DESIGN.md matter-of-fact and delivery history in this Task record. Inspect existing Feature and stacked tests first; add a high-signal test only if a route or restart invariant lacks coverage. Do not make a no-change Task closeout: commit the missing design trace and any justified code, test or C4 correction through this Task's owned checkout.

## Skills

_(none)_

## Test plan

Run focused review-health and Feature repair tests, then source-contract validation and supported C4 render/navigation checks. Record exact commands, results and limits.

## Out of scope

New review types, new schedulers, automatic forge merges, and accepted-review corrective work.
