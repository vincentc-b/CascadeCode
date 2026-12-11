---
id: task_063_002_007
title: Keep mutable reconciliation receipts off operator trunk and prove current-policy Epic closure
tier: task
status: completed
parent: feat_063_002
children: []
depends_on:
- task_063_002_006
owners:
- swe
skills: []
parent_rev: f3190562c2a4726146f33bf7df9e3c6b69f11cea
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
# Keep mutable reconciliation receipts off operator trunk and prove current-policy Epic closure

## Parent Feature

[feat_063_002](../../features/2_active/feat_063_002.md)

## Depends on

- task_063_002_006

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria
- Correct the actual default ReconciliationReceiptStore/record_reconciliation_receipt write route identified by Task 005 at a65d46dc. Store mutable authorized receipts in existing target runtime authority (consistent with architecture review registry ownership), never create, stage, delete, rewrite, ignore-rule-hide or commit tracked/working legacy evidence on operator trunk. Keep explicit-path injected stores and split-tracking semantics honest; inventory all live consumers (validator, architecture browsing/context, team postcheck) and distinguish historical_inventory's committed revision read from live state. No new ownership inference, scheduler, gate or parallel truth.
- Preserve exact validated receipt identity, append-only earlier/stale evidence, exact current revision and rollout policy, atomic write/lifecycle fence, idempotent restart and all review/acceptance/promotion gates. When runtime store is absent, accept a legacy baseline only from exact authoritative committed bytes with inspectable source path/revision/digest and initialization operation/destination; absent means empty, dirty/staged/deleted/untracked/ambiguous/malformed evidence must not be silently migrated or erased. Once initialized the runtime store is authoritative; committed historical readers remain pinned to original revisions. Test clean legacy, absent, ambiguous/dirty legacy preservation, replay/restart and live reader agreement, including colocated/split ownership where relevant. Don't claim migration/read evidence proves ownership of historical trunk drift.
- Remove the known expected-failure branch from tests/lifecycle/test_operator_trunk_closure_journey.py current-reconciliation-writer case by actually exercising the corrected writer with an exact valid policy-v1 receipt. Reopen the stores and prove receipt identity and gate, clean operator trunk through pending review and restart, exact accepted remote merge and landed CI, physical board, architecture, independently verified local synchronization, retirement and terminal emission exactly once with no operator shell work after normal publication. Keep policy-zero and historical mixed cases; preserve every commit/index/file during refusal and after explicit reconciliation independent closeout. No gate weakening or fixture bypass; remove xfail only when true current-policy case passes.
- Rerun focused reconciliation, historical inventory/replay, architecture context/browsing/gates, team receipt/postcheck and closeout journeys; rerun Task F's impacted recovery tests and architecture navigation on final source. Record commands, actual tested revisions and results, unresolved limitations. No installation or new dependency.
- Reconcile cascade/workspace/DESIGN.md and affected interface owning designs and integrated native cascade-workspace-code view/model/contract. Show actual receipt store/writer/current validator, persistence/restart/refusal, postcheck collaborator and pinned historical identity; maintain same context/container/component boundaries unless real change justifies otherwise. Verify real source/kind and native code view ownership, source-contract validation, supported local bounded render, actual context→container→component→Code/Level up/deep-link and pinned source for changed nodes with warm artifact reuse. Record diagram-impact inventory, concrete unchanged levels and actual evidence in work record. No delivery history in DESIGN.md. Root §9.4 remains Epic-owned.

## Files likely touched
cascade/workspace/reconciliation.py, architecture_context.py and architecture_browsing.py (if reader changes needed), existing lifecycle/architecture reader modules only if required, cascade/workspace/DESIGN.md and affected interfaces, architecture configured model/views/contract, tests/workspace/test_reconciliation_receipts.py and relevant architecture/historical suites, tests/lifecycle/test_operator_trunk_closure_journey.py and focused team delivery and browser verification.

## Out of scope
Task F recovery queue implementation, product-wide storage migration, modifications to historical accepted snapshots, root DESIGN.md, operator checkout mutation, approval/CI/retirement gate relaxation, dependencies or unrelated refactor.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
