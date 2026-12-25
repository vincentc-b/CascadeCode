# Delivery verification for Epics 061 and 066

25 December 2026. Local engineering evidence. Both Epics remain open for the
unverified requirements below. This report grants no approval or merge authority.

## What changed

| Boundary | Decision and regression |
|---|---|
| Planning evidence | [Workspace design](../../cascade/workspace/DESIGN.md#restored-feature-plans) limits reuse to a clean, byte-identical restoration in the owner lineage. [Publication tests](../../tests/workspace/test_architecture_publication.py) reproduce a blocked then restored Feature and reject wrong revisions and material changes. |
| Dispatch | [Watchdog design](../../cascade/watchdog/DESIGN.md#dependent-feature-retries) and [stack tests](../../tests/test_stacked_dispatch_integration.py) cover divergent and missing refs, unchanged refusals and one automatic release after restoration. |
| History | [Feature design](../../cascade/feature/DESIGN.md#stacked-publication-history) and [publication tests](../../tests/feature/test_publication.py) check the final tree, both predecessor heads, the single Task trailer, a missing advertised target, registry target SHA and repeat publication. |
| Review selection | [Review design](../../cascade/DESIGN.md#unpublished-stacked-review-selection) and [lifecycle tests](../../tests/lifecycle/test_approval_to_rollup_scenario.py) check acceptance while the closed flag lags and reject incomplete or contradictory observations. |
| Synchronization | [Branch tests](../../tests/workspace/test_branch_synchronization.py) cover an owner completed despite stale active copies, operator edits, preserving the live plan byte for byte and synchronizing after a second Epic lands. The latter uses a local trunk commit. It does not exercise two simultaneous managed PRs. |
| Timing | [Task design](../../cascade/task/DESIGN.md#task-validation-timing), [execution tests](../../tests/task/test_execution.py) and [Git tests](../../tests/task/test_git_tools.py) cover session fencing, setup versus subprocess timing, retries and bounded Git invocation count. |
| User interface | [War Room design](../../cascade/war_room/DESIGN.md#attempt-timing-on-the-task-board) and [Chromium tests](../../tests/war_room/test_ui_render.py) cover keyboard expansion, selection, live refresh, untimed exclusions, median, p95 and a 390px viewport. |

The first restored-plan regression failed with `architecture_proposal_stale`.
The stack regression rebuilt history from the original activation base and
lost reachable predecessor commits. Both failures reproduced before the fixes.

Branch tests previously stopped at provider admission. Their fixtures now
select deterministic offered models and supply provider compatibility, while
the production checks still run. The temporary Git repository uses the same
chat transcript exclusion as the project. Exercising those paths exposed the
clean merge that could replace a live plan with its trunk pointer.

## Measurement

Baseline `d05aa3ae2`, Python 3.12.8, Git 2.34.1, two CPUs, 3.7 GiB RAM,
shared Linux host with an active War Room. Providers and forge responses are
scripted. The Git repositories, subprocesses and local HTTP server are real.
No paid provider usage or live forge latency was measured.

Run `python -m tests.lifecycle.benchmark_delivery` in the development environment.
This alternates the baseline and revised history walks on the same local Git
objects. Each method runs once to verify counts, then twenty timed trials.
The benchmark asserts identical selected commits each time. Times are milliseconds.

| Commits | Git calls before / after | Median before / after | p95 before / after |
|---|---|---|---|
| 1 | 2 / 1 | 11.03 / 4.18 | 16.88 / 8.54 |
| 5 | 6 / 1 | 35.70 / 6.83 | 52.22 / 11.03 |
| 10 | 11 / 1 | 66.84 / 7.73 | 91.26 / 12.07 |
| 20 | 21 / 1 | 157.53 / 11.65 | 183.35 / 15.96 |

The 20-commit scan saved 20 process launches and about 146 ms at the
median. This result applies only to deliverable discovery. It does not
establish a 25% end-to-end improvement or the instrumentation overhead limit.

For the broader comparison, collect pytest JUnit times with the command below
and compare only the 49 cases common to both revisions.

```sh
python -m pytest -q --junitxml=/tmp/delivery.xml \
  tests/test_stacked_dispatch_integration.py tests/feature/test_publication.py \
  tests/task/test_execution.py \
  tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario \
  tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache
```

| Shared test cases | Baseline | First comparison | Separate render run |
|---|---:|---:|---:|
| Total case time, seconds | 246.425 | 322.519 | 287.554 |
| Median case time, seconds | 1.413 | 1.135 | 2.391 |
| p95 case time, seconds | 8.043 | 10.961 | 13.274 |
| Two-Feature lifecycle, seconds | 30.581 | 35.902 | 35.229 |
| Cold render, cache and corruption test, seconds | 109.558 | 165.616 | 104.960 |

The comparison used JUnit case times including fixture setup and teardown.
The first comparison overlapped another render job. The second separated
renderer jobs, while branch checks and supervisor activity still shared the
host. These are single runs across heterogeneous cases. Both later runs
were slower overall. They cannot isolate instrumentation overhead, partition
provider versus tool time, or establish the required clean-delivery threshold.
The renderer test verifies native output, warm reuse and rejection of
corrupted metadata and content. Its case time includes validation of every
Code binding and is not the duration of a single render.

## Architecture and operator review

The system context, container and component ownership are unchanged. The
[model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
[views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and semantic contract extend Code navigation in Watchdog, Workspace, Task and
Dashboard. The `delivery-performance` [browser journey](../../tests/war_room/test_architecture_browsing_browser_journey.py)
traverses the authored model and opens pinned source for selection,
retargeting, history scanning, timing and the cohort summary. The design
sequence diagrams cover review routing and timing. No historical acceptance
receipts have been rewritten.

The UI adapter was applied in degraded mode. The original Epic 067 worktree
and its pinned Impeccable archive, references and engine were unavailable.
Workspace staging resolved PRODUCT.md, cascade/war_room/UI-DESIGN.md, the
War Room script and style tokens. Chromium checked the operational interface.
No independent design review or upstream detector result is claimed.

## Required before closure

- **061** still needs exact criterion-level evidence, independent integrated
  Feature acceptance across ordinary and repair publication, a policy-safe
  validation reuse contract, full tool versus provider timing, and measurements
  for representative restart, repair and concurrent workloads. The local Git
  microbenchmark cannot establish these requirements.
- **066** still needs verified convergence for rewritten lineages, automatic
  reconciliation of diverged lifecycle-only stacks, the full four-Feature
  publication journey, and two active Epics converging through actual review
  and conflict repair. A conflicting branch still requires owner action.
- Neither Epic has an independent acceptance report or hosted check for this
  revision. Keep the existing review and human approval gates.

## Verification record

The final focused run passed 30 checks covering design reconstruction,
branch synchronization, stacked publication, stale review selection and
Chromium timing. The separate browser journey passed with the authored
model. The final renderer run validated Code symbol coverage and warm
cache behavior. Other passing selections included 13 architecture publication
checks and 43 Task execution, Git tool and stack dispatch checks. Selections
overlap. These results do not represent a full repository suite.

The concurrent writer regression inserts a commit plus unstaged and
untracked work immediately after Git aborts a conflict. The update returns
`target_changed` and preserves the other writer's head and files.

## Background reconciliation

A read-only comparison on the local board found 145 indexed Feature reviews.
The original sweep selected 60 for observation. The [scheduling
filter](../../cascade/boss/DESIGN.md) excluded 44 additional closed direct
deliveries with retained checkouts, leaving 16. This measures selected
records only. Network traffic and startup time were not measured.
[Regression coverage](../../tests/boss/test_completion_reconcile.py) includes
an explicit recheck, live repair, unreadable ledger, unfinished Task and
staged and unstaged operator edits.
The combined lifecycle and completion run passed all 14 tests. The expanded
retained-checkout regression and the native C4 renderer test also passed.
