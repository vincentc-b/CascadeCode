# Backlog priority API fixture regression: owner handoff

## Disposition and evidence

The human's 21:03 UTC monitor report is independently reproduced on reviewed
`main` at `ded46146cd300968c52fbc1d40c1365403bc466f`. This is a baseline
fixture setup regression, separate from PR #359 and Feature 4's keyboard
repair/independent verification Tasks 006/007. It does not establish a priority
API defect or justify weakening real approval validation.

Command, run from the main checkout without changing source:

```text
python -m pytest -q tests/war_room/test_backlog_priority_api.py --tb=short -x
tests/war_room/test_backlog_priority_api.py:66: approve_board_feature
tests/support.py:398: approve_feature
cascade/approvals.py:136: _require_approval_selections
cascade/approvals.py:318: raise ApprovalSelectionError(preflights)
ApprovalSelectionError: Agent configuration is missing
1 error in 1.47s
```

The command exited 1. Collection separately succeeded: **11 tests collected in
0.48s**. The fail-fast reproduction did not execute the eleven API checks;
collection is not passing functional evidence. The main checkout had an
unrelated existing edit to the Epic 066 backlog brief, which was left untouched.
The Epic checkout's test and helper bytes match that main revision.

[`priority_api`](../../tests/war_room/test_backlog_priority_api.py) creates its
temporary repository using `make_repo(tmp_path, git=False)` and calls the real
approval helper without configuring a provider. The existing
[`configure_dispatch_provider`](../../tests/support.py) supplies a temporary
project default and deterministic provider inventory/compatibility evidence.
Its `accepted_activation_selection` collaborator supplies matching model,
reasoning and identity evidence. The helper is already used by legacy
cancellation fixtures; it does not replace `approve_feature` or
`_require_approval_selections` with a successful mock.

## Scoped runtime/test-owner repair contract

Route one fixture-only repair through the owning runtime/test team and normal
PR/review. Reuse an existing repair if one is already assigned; this handoff
creates no Task, repair generation or PR.

- Import `configure_dispatch_provider` into the affected test module, inject
  pytest's `monkeypatch` into `priority_api`, and configure the temporary root
  before the fixture's first real approval. Keep this configuration scoped to
  the fixture; no global autouse fixture or runtime/provider setup.
- Preserve production approval validation and priority API implementation,
  real approval calls, all test assertions, token handling, membership checks,
  dispatch/readiness invariants and atomic refusal behavior. Do not substitute
  direct approval metadata writes or unconditional acceptance.
- Run the complete module without `-x`:
  `python -m pytest -q tests/war_room/test_backlog_priority_api.py --tb=short`.
  Require all eleven parametrized cases to execute and pass. If configuring
  the fixture exposes a further failure, report it with its exact revision;
  do not label the module repaired from collection or a single passing case.
- Publish the small diff, complete test result and required CI through normal
  review. Record the accepted source and merge revisions. After acceptance,
  use the Feature owner's guarded sync, verify accepted bytes/ancestry, and
  rerun the module on the actual integrated candidate. Any guard refusal must
  name its code and supported next action. Do not directly cherry-pick into
  another team's checkout.

## Routing and independent delivery

The normal runtime-owner relay was attempted using Cascade `message_team` to
`boss`, request `epic_067:priority-api-fixture-owner:ded46146c`. It returned
**`not found: boss`**. No runtime/test owner or repair PR is confirmed by that
attempt. The operator/supervisor must relay this committed handoff to a
reachable runtime/test owner and return its ownership/PR reference. The
historical helper and approval changes are traceable to completed work; that
history does not establish a live repair owner. Existing review-repair owners
are not reassigned to this separate fixture issue.

Feature 4 receives this disposition through its reachable team graph. Original
Task 005 should deliver its broad independent evidence normally, preserving
the reproduced baseline failure and the eleven-test functional coverage gap.
Its delivery is not Feature acceptance. Tasks 006/007 retain their existing
keyboard repair and independent proof sequence; no duplicate dispatch or
correction is requested. The Feature verification owner must retain a required
follow-up check on the accepted, synced candidate rather than infer success
from this proposed repair. If sync follows Task 005, coordinate the affected
rerun through the Feature's normal scoped verification workflow.

PR #359 remains separate: use its existing acceptance/sync handoff and retain
actual production-script lazy-fetch, keyboard, reachable Refresh and expanded
geometry evidence. This fixture disposition does not discharge F3 response
ordering/same-revision reconciliation, Plan/Board, full inventory or native
Code/pinned-source/navigation proof. Prior review repairs and stale approval
reconciliation retain their existing owners. The human supplied current
dependency/bootstrap readiness; no installation or dependency change is needed.

## Design review and remaining acceptance gap

Reviewed root `DESIGN.md` approval/forge boundaries,
`cascade/agent/DESIGN.md` activation inventory and mapping, and
`cascade/war_room/DESIGN.md` focused board/read and authority boundaries,
alongside the actual fixture/helper/approval path and native view inventory.
No owning DESIGN or model change is needed for this work-record-only diff or
the proposed fixture evidence alignment. Landscape/context retain the same
people and systems; containers retain runtime, storage and communication;
components retain approval, Agent and War Room ownership. Native Code views
retain production symbols, relationships and source pins. Normal and failure
flows still use real approval admission before the HTTP tests; persistence,
restart and refusal authority are unchanged. No render, source-contract update
or navigation run is claimed for this documentation change; final Feature
architecture verification stays with its existing owners.

Validation performed: exact-main fail-fast reproduction, eleven-case collection,
read-only helper/approval/test/design/view inspection, canonical Epic read and
Feature supervisor inspection (active, no incidents), and work-record diff
check. Repair implementation, full eleven-test pass, required CI, review,
accepted sync and integrated candidate rerun remain **pending**. These gaps
must remain explicit in Feature closeout; a baseline classification alone is
not evidence that the priority API checks passed.

### Maintainer relay

[Issue #360](https://github.com/vincentc-b/CascadeCode/issues/360) routes the
existing handoff to repository maintainer vincentc-b for runtime/test-owner
triage. The issue requests the fixture-only PR and full eleven-case result.
Maintainer acknowledgment, repair PR, review and integrated rerun remain pending.
