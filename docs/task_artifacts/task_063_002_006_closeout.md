# Task 063.002.006 — admitted team inquiry preservation

## Scope and implementation

Integration input: `134e376eb477a4dc0e00c11908098b5a2caf8260`. Parent
Feature plan: `9ee94f03901efa685efde6b64b5b4d12165c6116`. The final
deliverable revision and exact validation result are reported by the clean-tree
`swe_run_tests.final_validation` receipt.

The queue writer still consumes a classified batch atomically and ordinary
input still takes precedence. Its full byte cursor is not rolled back. Under
the existing lifecycle lock, after independent postcheck, the Watchdog adapter
can append an identical copy of a consumed inquiry only while the original
action is awaiting its owner, the exact material remains actionable, the
checkpoint has no live/in-flight/unanswered work, and the original incident
budget is active with no operations. An unread copy joins existing delivery.
Queue evidence remains bounded to 1 MiB; inconsistent copies and changed or
unavailable evidence fail closed. The original routing marker, investigation
ID, action ID, obligation evidence, admission time and budget are not replaced.
The filter also refuses staging a spent inquiry. The independent postcheck
validates the consumed original routing identity, identical copies, original
child handoff ranges and exact implementation receipt; delivery acceptance is
still separate. No new ledger, scheduler, role, authority or dependency.

## Verification and design reconciliation

Reviewed the pinned root and current package `cascade/DESIGN.md`, Watchdog,
Workspace, Epic, Feature and Task designs; shared planning-role and budget
symbols and existing architecture model/contract/view membership. Updated only
the two local owning designs and the affected existing native Code descriptions
and queue-fence relationship description. The requirement and decision
ownership is unchanged; current rules and the defer/recheck/resume flow are in
the owning designs, with no delivery attribution.

| Level / view keys | Owners and source | Disposition |
|---|---|---|
| `cascade-landscape`, `cascade-context` | Root | No change: local operator, provider, forge and repository participants remain identical. |
| `cascade-containers` | Root and package | No change: existing graph writer, SQLite checkpoint, append-only queue and action ledger are used; no service, store or isolation boundary added. |
| `cascade-supervisor-components`, `cascade-team-components` | Package, Watchdog, Workspace, teams | No change: Watchdog observes/adopts the original obligation, Workspace serializes queue delivery, existing Epic/Feature teams execute and Task owns the budget. |
| `cascade-watchdog-code` | Watchdog: `team_delivery.reconcile_owner_delivery`, `_observe`, `_readmit_consumed_inquiry`, `_inquiry_copies`, `team_delivery_turn`, `incident_postcheck.record_team_delivery_restoration` | Updated admission and postcheck node descriptions to explain same-claim readmission and exact copy evidence. The two internal helpers implement the existing admission boundary; no separate component or independently navigable subsystem. |
| `cascade-workspace-code` | Workspace: `kickoff._run_queue_delivery_locked`, `_commit_classified_queue_batch`, `_unanswered_staged_input`, `team_delivery.filter_team_delivery_events`, `reconciliation.validate_reconciliation_closeout` | Updated queue fence description and relationship; the existing writer and consumption contract remain unchanged. Browser journey now opens the affected filter node from its native Code view in addition to Watchdog admission. |
| `cascade-epic-code`, `cascade-feature-code`, `cascade-teams-code`, `cascade-task-code`, `cascade-agent-code` | Existing planning graph, checkpoint, `graph_turn._mandatory_repair_turn`, `run_planning_role_turn`, `action_recovery.capture_and_route_action_failure`, `incident_budget.bind_incident_budget` | No new collaborator: the existing router repairs interrupted enqueue, original budget and stable per-role operation identity fence physical provider launches. |
| Supplementary behavior | Watchdog and Workspace designs | Normal consumption, ordinary input restoration without a paid inquiry, defer/resume, changed evidence refusal and finite exhaustion shown explicitly. |

The existing `views.dsl` and `workspace.contract.json` already bind the same
semantic IDs, native views, source paths and declarations (no symbol or
relationship identity change). No accepted architecture snapshot is rewritten.
The source-contract tests exercise real source path/symbol/component
membership and changed/renamed/deleted declaration refusal. The real browser
journey checks context → container → component → Code, Level up, deep-link
restoration, pinned source, one render operation and reuse of bounded artifacts.

Production-queue tests exercise both Epic and Feature using real Git,
SQLite, queue delivery, planning graph, scoped provider adapter and scripted
transport/receipt evidence. They count physical calls, verify exact consumed
byte offsets and the same original action, budget and restoration receipt,
including ordinary input that itself restores the obligation, unchanged
still-owed input, graph lock wait, temporary dirty checkout wait, changed
head, checkpoint reopen, repeated polls and exhausted-budget deduplication.
The existing actual policy-v1 receipt journey separately exercises real
architecture receipt persistence and independent validation in both tiers.

Pre-commit focused validation on the implementation diff against
`134e376e`: `pytest -q tests/watchdog/test_team_delivery_check.py tests/watchdog/test_team_delivery_receipt_journey.py tests/workspace/test_c4_source.py`
— **33 passed in 33.67s**. Final supervised scoped validation includes Task C
queue/review health, the production regressions, the Task E real receipt and
operator closure journeys, War Room projection, C4 source contract and
the actual team-delivery browser navigation journey. See the final validation
receipt for the tested commit and results, not the pre-commit run alone.

## Remaining Feature acceptance gap

The independent Task E current-policy reconciliation writer path is a
documented expected failure (see [Task E evidence](task_063_002_005_acceptance.md)):
the writer dirties operator trunk even though the architecture receipt itself
is valid. This Task does not modify reconciliation writer destinations or
operator-trunk authority. Feature Lead / Workspace owner must resolve that
separate gap and rerun the current-policy closure journey before Feature
acceptance. No review, CI, architecture, operator preservation, or retirement
gate is waived.
