---
id: task_064_001_001
title: Lifecycle observation and postcheck
tier: task
status: completed
parent: feat_064_001
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: 05aae6dd2b3caa904a3823c5d8f33af28d5ef4f3
created: '2026-12-12'
updated: '2026-12-12'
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
# Lifecycle observation and postcheck

## Parent Feature

[feat_064_001](../../features/2_active/feat_064_001_resume_stalled_planning_and_collect_operator_decisions.md)

## Depends on

None.

## Acceptance criteria

reproduce an active Epic with drained queue, current Architect receipt, missing Manager receipt and unapproved children using real board/Git and an injected clock. At the threshold two observers and a restarted writer converge on one bounded Manager request and no Architect launch for this request. Confirm the Manager's own current plan/architecture/dependency-bound receipt, independent postcheck, ready Approve plan action and no Feature dispatch until explicit human approval. Cover ordinary waits and local activity, live and unknown owner, clock rollback, changed revision, duplicate and concurrent checks, restart during delivery and unsuccessful nudge with actionable status and no repeated paid turns. Use focused Watchdog and Epic tests and the existing team delivery receipt journey. Align the observation projection with the War Room Task.

Own cascade/watchdog/DESIGN.md and cascade/epic/DESIGN.md and cascade-watchdog-code / cascade-epic-code. Anchors in watchdog/team_delivery.py are reconcile_team_delivery and reconcile_owner_delivery; in watchdog/incident_postcheck.py record_team_delivery_restoration; in Epic compute_epic_plan_readiness, current_valid_sign_offs and sign_off_epic_plan. Reconcile cascade-team-components/cascade-supervisor-components at the queue handoff. If Workspace or Agent role gating changes, update the relevant design and Code view at the exact changed entry point. Reconcile the assigned owning DESIGN.md, native C4 nodes, and source contract against real implemented declarations. Use exact source paths/symbols, declaration kinds and component ownership. Record a normal and a failure or restart trace. Validate source contract and supported local render. Exercise context → container → component → Code, Level up, deep-link restoration and pinned source; cover stale/renamed symbols and ownership, and record bounded warm-navigation measurements and cache reuse. Keep accepted snapshots untouched. Record exact revision, checks, and any unresolved gaps in Task closeout.

## Files likely touched

`cascade/watchdog/`, `cascade/epic/`, and the existing Workspace/Agent entry points where exact-role delivery requires changes. Update the editable architecture model, views and source contract for the assigned scope.

## Implementation notes

Deliver Epic criteria 1–2 and the real-board acceptance journey in criterion 4. Own Watchdog observation, admission and independent postcheck and the Epic readiness/role evidence integration. Extend the existing periodic team-delivery and owner recovery paths. Use a separately inspectable 15-minute default cadence and 30-minute inactivity threshold, bounded observation, injected time and durable progress. Classify internal planning, child handoff, rollup and closeout, and distinguish live work, unread input, unknown activity, and legitimate operator/dependency/provider/setup/approval/review/CI waits. Under the existing owner/queue/graph and incident-budget fences, admit one request for an unchanged exact obligation. The request names the registered checkout, role, canonical revision and architecture unit, evidence, original gate and objective. Keep paid execution role-specific and preserve the original finite allowance and backoff. Independently re-read the owed gate, current role receipt and evidence. Expose a persisted bounded observation with classification, last progress source/time/age, role or blocker, last action/result and next check for the War Room Task.

## Skills

_(none)_

## Test plan

Run focused Watchdog team-delivery and Epic sign-off tests and the real-board injected-clock acceptance scenario. When the observer reports `approval_pending`, reconcile `current_valid_sign_offs` against the current plan and published architecture before selecting a missing role. With both receipts current, record a human approval wait with no paid turn. Configure the real-board provider fixture with explicit child Feature role selections and deterministic inventory/capability evidence. Run `tests/epic/test_plan_readiness.py`, including `test_both_sign_offs_enable_approval_and_read_model`, `test_approved_epic_omits_readiness`, and `test_board_and_doc_read_models_match_commands`. Run the companion case `tests/epic/test_planning_signoffs.py::test_approved_epic_unchanged_and_hydration_skips_sidecar` with the same configured-provider fixture. Verify that reapproving the Epic leaves its document unchanged and that hydration skips the sign-off sidecar. Keep approval preflight and the approval gates enabled and record the outcomes.

## Out of scope

Shared operator decision persistence, War Room presentation, Git checkout reconciliation and child supersession.
