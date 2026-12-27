---
id: task_064_001_004
title: Verify recovered sign-off after human approval
tier: task
status: completed
parent: feat_064_001
children: []
depends_on:
- task_064_001_003
owners:
- swe
skills: []
parent_rev: e0ded9e51c9fc72a2a1149e0fb25308dd3585a97
created: '2026-12-12'
updated: '2026-12-13'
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
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
---
# Verify recovered sign-off after human approval

## Parent Feature

[feat_064_001](../../features/2_active/feat_064_001_resume_stalled_planning_and_collect_operator_decisions.md)

## Depends on

- task_064_001_003

## Acceptance criteria

With a real board and injected time, run one overdue Manager inquiry on the original allowance. After the Manager writes the receipt, approve explicitly as a human before the first Watchdog postcheck. After a restart, the independent postcheck verifies the consumed inquiry and both receipts for the original exact plan, architecture unit and dependency evidence. The original allowance still shows one paid operation. Repeat observation without a second turn or approval write. Preserve refusal for changed plans, changed architecture or dependency evidence and unavailable proof. Preserve the existing postcheck-before-approval journey.

## Files likely touched

`cascade/watchdog/incident_postcheck.py`, `cascade/watchdog/team_delivery.py`, the Epic planning evidence boundary as necessary, and `tests/watchdog/test_epic_planning_recovery.py`.

## Implementation notes

Feature review at Task 1 merge `701ef5fa` reproduced `original_planning_evidence_changed` by inserting explicit human approval between the Manager turn and the first postcheck. The approval write commits the Epic document, and the readiness projection correctly omits approved Epics. Prove the approval-only transition independently before verifying against the original evidence. An approval timestamp alone cannot prove restoration or substitute for either role receipt. Keep queue and provider admission unchanged.

Reconcile `cascade/watchdog/DESIGN.md` and the Epic evidence contract if touched. Review `cascade-watchdog-code` at `record_team_delivery_restoration` and `cascade-epic-code` at `current_valid_sign_offs`. Existing operator, service, store and component ownership cover the correction. If a significant source collaborator changes, reconcile the native Code view and source contract. Trace both orderings and the stale or unavailable branch. Validate source links and the source contract. Verify context to Code, Level up, deep-link restoration and pinned source when the model changes. Record the reviewed paths, exact checks and any remaining gaps.

## Skills

_(none)_

## Test plan

Extend `tests/watchdog/test_epic_planning_recovery.py` with approval-before-postcheck and rejection of stale or unproved material. Run the planning recovery, team delivery receipt and Epic readiness/sign-off suites.

## Out of scope

Operator-answer persistence and UI, checkout reconciliation, child retirement and changes to the human approval gate.
