# War Room delivery follow-up

25 December 2026 · Base `b7e711f38` · [Epic 65 merge](https://github.com/vincentc-b/CascadeCode/pull/384)

## Incident and scope

The UI reached its 60 second deadline during a 207 second close. Board requests
took 212 and 223 seconds. The registry reported green while Recovery contract
was running. A late planning note left the checkout ahead of the accepted
branch. The first final verification failed with a combined evidence error.
Its exact trigger remains unknown. The original recovery ultimately verified
19 Tasks, six Features and one EpicCompleted event.

The changes address this close path and parts of the performance, Git recovery
and plan browsing work in Epics 61, 66 and 69. No planning status changes.
Human approvals, protected checks and refusal to discard operator edits remain
in effect. A blocked architecture change can be sent to its Feature team from
a draft. This still requires operator review.

## Decisions and boundaries

- [War Room](../../cascade/war_room/DESIGN.md) accepts one background close,
  reports elapsed time and rejoins repeated requests. A restart can lose a
  process-local receipt before durable close intent is recorded. Refresh the
  Epic review after a lost receipt. Visible tabs check local revisions every
  750 ms when healthy. Delays include the board read and any busy backoff.
- [Boss](../../cascade/boss/DESIGN.md) keeps forge policy reads on the operator
  project and verifies history in the pinned checkout. Final failures distinguish
  board, accepted review and child evidence. Missing completion events go
  through the original verification gate.
- [Workspace](../../cascade/workspace/DESIGN.md) preserves qualifying planning
  commits on the original branch. Unrelated divergence still blocks retirement.
- [Dispatch](../../cascade/watchdog/DESIGN.md) rechecks the blocked attempt
  under lock. [Execution](../../cascade/task/DESIGN.md) records validation
  intervals and reuses the board's execution snapshot.
- Architecture impact is confined to existing components. The dashboard Code
  view, model and contract identify the local revision and close paths. No
  new service or persistent job store is required.

## Local evidence

The Python 3.12 execution ledger contained 589 recovery actions and 19
successful Epic 65 records. Snapshot SHA-256 was
`d33ecd4febd3453826bf54095df2ff820b45f26a88b6200cb67a89a845d3d387`.
Decode once and time ten sequential `json.dumps` calls per option with
`perf_counter`, excluding disk and lock time.

| Encoding | Characters | Median ms | Maximum ms |
| --- | ---: | ---: | ---: |
| Sorted, two-space indentation | 9,153,349 | 851 | 1,105 |
| Compact separators, insertion order | 6,181,190 | 189 | 271 |

Applying the retirement predicate to board-linked Feature reviews with the
current checkout registry excluded 92 of 138 from routine polling. These
measurements do not establish overall Task speed or peak memory savings.

## Verification

- The recovery selection initially passed 227 of 229 tests. Both failures
  reproduced and passed on targeted reruns. One exposed project policy drift
  in a detached checkout. The other exhausted the standalone pytest candidate's
  20 second deadline loading host plugins. Only that test fixture disables
  automatic plugin discovery. Production validation remains unchanged.
- The HTTP read and UI render suites passed 75 tests. Chromium exercised
  running, validating, awaiting merge and blocked states without reloading.
  The pinned dashboard Code navigation journey passed with the native renderer.
  Targeted tests covered duplicate retries, close receipts, real Git retirement,
  scoped reconciliation, completion replay and exact merge checks.
- The full recovery selection was not repeated after corrections. No live
  launch through merge was performed on the changed branch. A full comparative
  delivery benchmark and automatic reconciliation of broader planning changes
  remain outstanding.
