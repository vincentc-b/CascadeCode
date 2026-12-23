# Stacked accepted-review closeout finding

## Evidence and disposition

Feature 001 reported Task 002 delivery `4722f9cd7` and the evidence in
`docs/task_artifacts/task_065_001_002/README.md`. That record reports these
failures on both baseline `bcfc7b451` and candidate, with baseline reproduction
in an isolated directory:

- `tests/test_stacked_review_recovery.py::test_reconciled_stacked_review_completes_and_releases_dependent_once`
- `tests/test_stacked_review_recovery.py::test_stacked_merge_carried_by_accepted_parent_squash_is_finalized`

The Epic Manager inspected the delivery record and test scenarios; this handoff
does not claim a fresh test run or a diagnosis of their root cause. A baseline
failure is unresolved evidence, not permission to waive acceptance.

Feature 004 is accountable within its existing accepted-child reconciliation,
independent postcheck and Epic closeout scope. Its planning team must carry both
named regressions into the accepted-child closeout implementation Task and
independent acceptance assignment when that Feature is admitted. Determine
whether the cause is production behavior or stale fixture evidence before
changing either; preserve fail-closed accepted identity, exact CI, intended-target
and independent acceptance gates. Do not substitute document completion or a
matching tree alone for the required provenance.

The first scenario requires completion and dependent release exactly once only
after delivery to the intended Epic is proven. The second requires the existing
accepted-parent squash proof to be reconciled without losing accepted child
identity or treating unproven ancestry as delivery. Re-run both against the
delivered candidate, with independent acceptance, repeat/restart coverage and
negative wrong-target, missing-proof and red/unknown-CI controls as applicable.
Record the final disposition and revision in Feature 004's audit. Unresolved
supported-path failures block its acceptance and Epic closeout.

Feature 001 retains open-review evidence, classification and actual-target
admission. Its Task 003 independently assesses that integrated contract and
must retain these known closeout findings in its evidence. This handoff neither
claims Feature 001 acceptance nor expands Task 003 into closeout implementation.
Epic 066 coordination is needed only if diagnosis exposes an owned shared
ancestry/external-Git boundary; route that concrete finding through the authorized
supervisor channel before assigning cross-Epic work. No direct cross-Epic
assignment or duplicate implementation is authorized here.

## Design impact review

Reviewed the existing Feature 004 scope, `cascade/boss/DESIGN.md` accepted-review
and closeout gates, and the two source scenarios. The existing architecture
proposal assigns Feature 004 the shared review, Boss, Watchdog and Feature
boundaries and native Code reconciliation. This evidence-routing artifact adds
no actor, container, component, persistent state, source symbol or behavior, so
landscape/context, containers, components, native Code and behavioral diagrams
need no change for this handoff. Feature 004 must reconcile those views and owning
designs with its eventual implementation, normal and failure/restart evidence.
Existing design and planning evidence remain preserved; no new architecture
publication or plan sign-off is asserted here.

Architect reconciliation traces the reported scenarios through
`cascade/review.py::_reconcile_stacked_acceptance`,
`cascade/review.py::reconcile_feature_review_completions`,
`cascade/completion_reconcile.py::reconcile_completion` and the existing Boss
completion/dependency gates. Feature 004 planning must name the symbols it
actually changes, keep `cascade-boss-code` as the owner of accepted-review
completion, and add or revise a focused native Code node only when the final
implementation makes a currently hidden helper a significant lifecycle entry
point. Its closeout Task must verify the accepted-child-to-Epic flow and the
accepted-parent-squash flow through normal completion, repeat/restart, and
fail-closed wrong-target or missing-proof paths. This is source-level routing
inside the already approved component boundary, not an implemented-design claim.

The approved Epic scope, four Feature identities and sequential dependencies
remain unchanged. This records an existing acceptance obligation; no plan
amendment, branch synchronization, implementation dispatch or live-ref change
is made.

## Task 003 downstream audit finding and parent link correction

Feature 001 reported independent candidate `72746ec6995e30728494db3315b9a18b8cc86557`
passing its targeted admission, direct-parent receipt, retarget/exact-source,
classification and Chromium checks. It reproduced the two closeout failures
above. These are reported results, not a new Epic test run.

The new finding is
`tests/test_late_repair_convergence.py::test_watchdog_owner_repair_delivers_and_independently_verifies_once[split-roots]`:
after `parent_lifecycle_mismatch` and incident-budget binding, the assertion at
line 1042 found `dispatch_audit_recovery(..., timeout_seconds=10)` false. The
broader run was interrupted; baseline attribution and root cause are unknown.
Feature 004 owns diagnosis and independent convergence acceptance through its
existing Watchdog/postcheck and integrated-audit boundary. Compare the exact test
on the pre-Feature baseline and delivered candidate under equivalent bounded
runtime conditions, retaining dispatch diagnostics and budget/claim/lifecycle
receipts. Distinguish timeout/environment, fixture and production causes; do not
raise the timeout or weaken lifecycle/authority gates merely to obtain green.
If diagnosis identifies an admission regression caused by Feature 001, return
the exact causal evidence and correction to that owner before its acceptance.
No Feature 001 correction is established by this report alone. An unresolved
supported convergence failure blocks downstream acceptance, not an invented
claim of successful convergence.

The candidate's `cascade/DESIGN.md:1105` links to the nonexistent
`feature/DESIGN.md#feature-repair-admission`. The actual owning heading is
`cascade/feature/DESIGN.md#Generation-bound-late-repair` (Markdown anchor
`#generation-bound-late-repair`). The incorrect link is absent from the current
Epic checkout, so a parent-side edit here would not fix the candidate. The Epic
Manager grants Feature 001 explicit correction scope for that single parent
DESIGN.md link through its ordinary fixer/independent-review workflow, before
final architecture publication/sign-off. This grants no other parent design or
product edits. Verify the link against the delivered candidate and retain the
fix revision in its closeout evidence.

Reviewed the reported test assertion, `cascade/watchdog/audit_recovery.py::dispatch_audit_recovery`,
the current Feature design heading and the candidate link. This handoff changes
no behavior, persistence or architecture boundary. Landscape/context, container,
component and native Code views remain unchanged for evidence routing; eventual
implementation must reconcile Watchdog lifecycle/dispatch views and owning
designs against actual changes. Existing scope, sequential dependencies,
approvals and prior architecture evidence are preserved. No tests were rerun,
implementation dispatched, or branch synchronization attempted in this turn.

### Architect routing and acceptance boundary

The failing journey enters the existing Watchdog recovery boundary after
`project_audit_observation` has classified the incident and the original incident
budget has been bound. Trace diagnosis through
`dispatch_audit_recovery` → `_bounded_admission` → `_incident_contract` /
`_bind_original_incident` → claim acceptance → `_execute_reservation`, then
through the existing owner adapter and independent incident postcheck. The native
`cascade-watchdog-code` view already owns `dispatch_audit_recovery`,
`_incident_contract`, `_bind_original_incident` and `_execute_reservation`, under
`cascade-supervisor-components`. If causal evidence reaches the Feature owner
adapter, reconcile that edge with `cascade-feature-code`; do not move the
Watchdog admission or budget contract into Feature scope.

Feature 004's diagnosis and independent acceptance must:

1. run the exact split-root case on the named pre-Feature baseline and delivered
   candidate with equivalent runtime bounds, retaining admission-process exit,
   timeout, reservation, claim, incident-generation and budget evidence;
2. distinguish an environmental timeout or fixture defect from a production
   refusal before changing code or tests, without extending the bound as the
   asserted fix;
3. on the successful path, prove one preserved original incident/budget, one
   accepted claim, one owner execution, queued-delivery completion and a fresh
   independent postcheck, with restart/replay introducing no duplicate claim,
   owner turn or budget reset; and
4. retain fail-closed controls for changed generation, stale owner evidence,
   interrupted admission and unavailable postcheck evidence.

Only causal evidence that Feature 001 changed this flow warrants an admission
correction there. Independently, Feature 001 must replace the candidate's single
broken parent-design link with
`feature/DESIGN.md#generation-bound-late-repair` and verify that the target
heading and checkout-relative link resolve. Before either Feature closes, review
the changed owning designs against actual source and reconcile the model, source
contract and native Code nodes only if the implementation changes their symbols
or relationships. Context and container views remain unchanged because this
finding introduces no actor, system, runtime, store, credential path or deployed
boundary.

### Feature acknowledgement of the link correction

Feature 001 reports reservation of `task_065_001_004`, sequenced after independent
Task 003, at contract revision `83f557f143d330e788c63d117a88c3908f6b5a00`
and decision `dec_003`. Its reported planning record is commit `868c196c6`,
`docs/feature_artifacts/feat_065_001/architecture-planning.md`. This is the
previously authorized single-link correction and its anchor-resolution,
focused source-contract and independent-review evidence; it adds no scope.
The Task document is outside the Epic Manager's content access (`read_doc`
returned `content_access_denied`), so these reservation details are attributed
to the Feature's message, not independently verified Task metadata.

The Feature must return the delivered correction revision and actual anchor and
review evidence before final architecture publication/sign-off. Reservation is
not delivery or acceptance. Both stacked-closeout failures and the split-root
Watchdog failure remain outstanding with Feature 004; baseline attribution of
the latter remains unknown and the broader run was interrupted. No new tests,
implementation, approval or synchronization action follows from this acknowledgement.

### Independent Task delivery acknowledgement

Feature 001 reports Task 003 delivered and completed at merge
`f8860244760eb0613c677cf7f50ccac78934488c`, with Lead review recorded at
`5c80e4545`. The reported production/design/model bytes match independent
candidate `72746ec6995e30728494db3315b9a18b8cc86557`; canonical completed
delivery is reported bound to `f0cb1115a` and base `12bf0393c`.
The Lead reviewed real-Git reservation/receipt preservation, lane/refusal,
retarget and restart evidence, Chromium navigation through four Code views,
nine pinned source opens, deep links, Level up and bounded render reuse.
The verifier reported an earlier 266-test supervised green run; the final
historical evidence did not expose the receipt count. These are attributed
Feature delivery and review results, not an Epic rerun or a newly established
receipt count.

Task 004 is now reported eligible for normal dispatch under the existing
single-link authorization. Its actual delivered correction revision,
anchor-resolution proof, focused source-contract result and independent review
remain prerequisites for final Feature architecture republication and sign-off.
Task 003 completion does not discharge those obligations or establish full
downstream convergence. Feature 004 retains both stacked-closeout failures and
the split-root audit-dispatch finding, whose baseline attribution remains
unknown and whose broader run was interrupted. Return causal admission evidence
to Feature 001 if diagnosis establishes a regression there.

This acknowledgement changes no scope, sequencing, approvals, design or C4
artifact. The previously reviewed design/view ownership and correction boundary
above remain applicable; no current architecture claim changes from receiving
delivery evidence. No implementation, branch update or test rerun is performed
by the Epic Manager for this acknowledgement.
