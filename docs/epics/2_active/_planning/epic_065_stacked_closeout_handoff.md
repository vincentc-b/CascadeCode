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
