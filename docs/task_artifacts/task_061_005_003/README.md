# Integrated delivery measurement

**Both thresholds remain unverified.** The [manifest](../task_061_001_001/scenario-manifest.json)
requires Codex gpt-5.6-sol medium. The dispatch grants gpt-6.2-sol medium for
implementation and local checks. It supplies no live scenario authorization
or sanctioned disposable forge target. The real-run attempt stopped at this
gate before any provider request, push or review creation. The Feature team
needs both prerequisites to collect release evidence.

[Raw records](raw.json) pair the original f3c6a1414ee9e85e0496914566f67f51ba10e255
with ee0533064f68d1aa86f628968b6ddbfa6412f1eb (Task dispatch tree, only board
changes since integration 432a66aac). These are source pins. No target SHA,
validation receipt or review identity exists for the blocked deliveries.
The baseline rows recheck [Task 1 evidence](../task_061_005_001/baseline.json)
at the same gate. Each pair inherits requested inputs, validation command and
configuration, renderer, cache and contention by scenario ID from the manifest.
Actual delivery fingerprints and counters remain unknown. The manifest retains
each original shared, failed or fixture probe and its exclusion.

| Cohort | Missing pairs | Eligible pairs | Median ms | p95 ms | Population variance ms² |
|---|---:|---:|---:|---:|---:|
| short-clean | 1 | 0 | — | — | — |
| large-suite | 1 | 0 | — | — | — |
| cold-c4 | 1 | 0 | — | — | — |
| warm-c4 | 1 | 0 | — | — | — |
| stale-approval-refusal | 1 | 0 | — | — | — |
| architecture-refusal | 1 | 0 | — | — | — |
| blocked-merge | 1 | 0 | — | — | — |
| review-repair | 1 | 0 | — | — | — |
| queued-work-restart | 1 | 0 | — | — | — |
| concurrent-contention | 1 | 0 | — | — | — |
| Overall | 10 | 0 | — | — | — |

All 20 sides lack wall endpoints. With zero matched observations the median,
sorted rank ceil(0.95 n) and mean squared deviation are undefined. Use end
minus start once per delivery and count overlapping wait intervals once.
There is no baseline median for the 25% avoidable-work reduction or disabled
short-clean median for the 5% overhead limit. Both short-clean modes have
zero qualifying deliveries. Earlier microbenchmarks and single pairs are excluded.

## Reproduction and inspection

Run PYTHONPATH=. python docs/task_artifacts/task_061_005_003/replay.py
from the checkout root. This regenerates the artifact. Each sequential
control uses a fresh Git archive, fresh interpreter and disposable Git fixtures
on a shared runner with uncontrolled external load and host caches. The
dependency digest covers pip freeze. Control timestamps are Unix nanoseconds
for the entire pytest process including setup and teardown. Internal stages
overlap that envelope and have unknown individual durations. Scripted agents
and an in-memory forge bypass live latency. The control deliberately fails
validation before repair and delivers multiple Tasks.

The [candidate assertions](../../../tests/lifecycle/test_approval_to_rollup_scenario.py)
check that red validation cannot queue a merge, green evidence names the
committed head, stale review observations fail, accepted review generation 2
names the merge, and reconciliation after reset preserves one dispatch per
Task and one Epic completion. The [switch](../../../cascade/task/execution.py)
gates observations. Passing these assertions checks only the exercised paths.

The [restart snapshots](../task_061_005_001/baseline.json) retain normalized
cccbe4393d6d0002dd2bdf43c1c80d42f2a8d72f across refusal and memory reset.
The absent remote becomes feat/feat_091 after availability returns and stays
present on repeat. The scripted forge survives in process memory. Persisted
refusal ownership remains a Boss/review evidence gap for Feature assessment.

Reviewed [root delivery boundaries](../../../DESIGN.md#delivery-evidence-boundaries),
[Task observation ownership](../../../cascade/task/DESIGN.md) and the
[delivery model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl).
The artifact calls capture_delivery and existing pytest selectors externally.
It adds no test declaration or runtime edge. Landscape/context actors,
container storage, supervisor/team/delivery/dashboard components and
cascade-delivery-code bindings remain accurate for these calls. The existing
restart flow uses disposable ledgers. No new source contract, rendering,
navigation or pinned-source evidence is claimed here.

All five controls passed, including disabled/enabled then enabled/disabled.
Independent grouping by scenario ID verified matching pair IDs, inputs and
source pins against the manifest and Git, counted 20 missing records and
found no pair with two eligible sides. The initial archive invocation from
an untracked subdirectory failed before pytest. Exporting from the repository
root fixed that setup error.
