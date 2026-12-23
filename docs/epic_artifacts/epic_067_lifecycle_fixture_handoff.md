# Four lifecycle setup errors: runtime/test-owner handoff

## Evidence and disposition

Feature 4 message
`feat_067_004:feat_067_004:authority-lifecycle-four-case-owner-handoff:eddba5a3`
supplies the exact remaining lifecycle coverage gap from original independent
Task 005. Read-only inspection of its committed
`docs/feature_artifacts/feat_067_004/independent/evidence/authority.log` at
`eddba5a3e7ee090b5aad0cda051ce9a7d399ea15` confirms **82 passed, 4 setup errors
in 88.49s** on admitted candidate
`e8bcdfafbe5caf65aea29a2ada98067b7e03f6b7`. These are delivered results, not an
Epic test rerun. The four affected nodes are:

```text
tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_lifecycle_browser_flow
tests/war_room/test_branch_sync_browser_flow.py::test_branch_sync_browser_flow_busy_disabled
tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow
tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart
```

The branch-sync fixture creates a disposable repository, then `_active_stack`
calls real `activate_epic` at `tests/war_room/test_branch_sync_api.py:85`.
The log explicitly reports `provider_preflight_blocked`. The two lifecycle
flows stop in `seed_lifecycle_scenario` at `tests/lifecycle/scenario.py:121`,
also on the real activation assertion. Their trace prints only an assertion
failure; it does not expose an identical detailed preflight reason. Inspect
the actual refusal before assuming that all four share one cause or remedy.

The three test modules, branch-sync API helper, lifecycle scenario and conftest
are byte-identical between qualified baseline `99fb7d8c` and `eddba5a3e`.
That bounds change attribution; it does not establish a working lifecycle or
discharge configured-provider acceptance. Synthetic UI proof and passing
advisory scans do not execute the blocked lifecycle assertions.

## Scoped owner request and acceptance

Route to a reachable runtime/test owner through the existing repair workflow.
Check for an already assigned repair before opening work. This handoff creates
no Task, PR, provider configuration or installation.

- Investigate temporary-repository configuration, fresh normalized inventory,
  model/capability evidence, and accepted activation selection. Evaluate the
  existing `tests.support.configure_dispatch_provider` helper at the fixture
  boundary; do not prescribe it as a proven complete fix. Any shared scenario
  change must account for other callers and receive focused validation.
- Prefer a narrowly scoped fixture correction with deterministic test-only
  provider evidence. Preserve real approval, activation/admission and lifecycle
  transactions, exact selection identities, refusal checks, branch-sync busy
  behavior, review controls and restart assertions. Do not bypass preflight,
  mutate production validation, or replace behavioral assertions with skips.
- Publish through normal scoped PR/review, including exact head and complete
  results for all four nodes above. Run all four without fail-fast; require
  actual browser/lifecycle execution. Investigate any subsequently exposed
  failure rather than equating successful setup with behavioral success.
- After review and acceptance, let the Feature owner perform guarded sync.
  Record accepted merge revision, resulting candidate and ancestry/bytes.
  Rerun all four exact nodes on that integrated candidate, plus focused tests
  justified by any shared-fixture change. Keep skips and capability limits
  explicit. No manual edit or cherry-pick into another team's checkout.
- If an owner proposes a remaining limitation instead of repair, obtain an
  accountable per-case disposition and its impact on Epic acceptance. A
  baseline label or owner request is not acceptance or a passing result.

## Routing and coordination

Cascade `message_team` to `boss`, request
`epic_067:four-lifecycle-setup-owner:e8bcdfaf`, returned **`not found: boss`**.
No reachable runtime/test owner, acknowledgment or repair PR is established by
that attempt. Operator/supervisor relay of this committed handoff is required;
return the owner and existing/new scoped repair reference. The reachable
Feature team receives this disposition separately.

Original Task 005 is delivered; preserve its evidence. The latest Feature
message reports Task 006 running on attempt 1 with its revised contract
consumed, and independent Task 007 awaiting normal admission after 006.
Preserve that sequence and actual design/native Code reconciliation. Do not
duplicate their keyboard repair or dispatch. Canonical Epic supervisor
inspection reports Feature 4 active without incidents; this does not prove
the individual execution record or close any test gap.

This handoff is separate from the eleven priority API setup cases in
[issue #360's handoff](epic_067_priority_api_fixture_handoff.md), the three
[historical reconstruction mismatches](epic_067_reconstruction_test_handoff.md),
and [PR #359's responsive-test handoff](epic_067_lazy_board_test_handoff.md).
Their existing owners, review/sync prerequisites and candidate reruns remain.
No forge-status refresh or acceptance is claimed here. Feature and Epic
acceptance remain open pending the required evidence and owner dispositions.

## Design review and validation

Reviewed `cascade/agent/DESIGN.md` activation inventory/mapping and
`cascade/war_room/DESIGN.md` capability-aware activation confirmation against
the fixture/helper and refusal traces. Existing requirements retain explicit
selection and fail-closed admission. This work-record-only change adds no
actors (landscape/context), runtime/storage/communication boundaries
(containers), component responsibilities, implementation symbols or native
Code relationships (`cascade-agent-code`, `cascade-war-room-http-code`).
It changes no persistence, retry, restart or failure behavior. Therefore no
owning DESIGN/model change or new render is warranted; final repair impact
review belongs to its owner, and keyboard implementation reconciliation to
Tasks 006/007. Existing gaps are not declared repaired.

Validation: canonical Epic/Feature reads, Epic child inspection, immutable
delivered log and fixture/source/design/view inspection, baseline byte
comparison and work-record diff check. No product tests repeated, live
lifecycle action, provider setup or dependency change performed.

## Maintainer relay

[Issue #362](https://github.com/vincentc-b/CascadeCode/issues/362) routes the
four named cases to repository maintainer `vincentc-b`. The issue requests the
two missing activation refusal reasons, scoped review, and per-case results
on the repair and integrated candidate. Maintainer acknowledgment, disposition
and candidate reruns remain pending.
