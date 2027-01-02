# Scripted Feature delivery test

See the [requirements, design choices and sequence](../../DESIGN.md#scripted-feature-delivery) for the assertions and coverage limits.

The [Recovery contract](../../.github/workflows/recovery-contract.yml) runs
the two-Feature journey on Feature PRs and in the full Epic suite. The scripted
forge supplies no merge-commit CI for Features. It supplies exact product
merge checks after the Epic lands. [The scope test](../test_ci.py) exercises
the three CI paths in a temporary Git repository. See [local reproduction](../../README.md#run-the-recovery-contract-locally).

## Controller transitions

Run the [continuous delivery and recovery journeys](test_controller_journey.py)
from the repository root. The normal run includes two bounded seeds.
The environment variable selects a specific failing trace or a longer campaign.

```bash
python -m pytest -q tests/lifecycle/test_controller_journey.py
CASCADE_CONTROLLER_SEEDS=427 python -m pytest -xsv tests/lifecycle/test_controller_journey.py -k interruptions
CASCADE_CONTROLLER_SEEDS=1,2,3,4,5,6 python -m pytest -q tests/lifecycle/test_controller_journey.py -k interruptions
python -m pytest -q tests/test_review_health.py -k normalized_epic
```

The [driver](controller.py) uses disposable Git worktrees, a bare remote,
a host clone, a scripted forge and a controlled poll clock. Approval, Task
review, replacement, publication, queue pruning, HTTP Recheck and automatic
observation use production paths. A restart clears volatile scheduling state.
The Linux interruption case exits a separate publisher after the actual push
and before acknowledgement. A second fault prevents the completion event
append after merge confirmation. The test checks that reconciliation recovers
both operations exactly once while preserving operator edits.

Seeded tests permute observations before admission, repeat checks on the
same owner and vary where the target advances. Pytest captures the seed
and event trace on failure. The fixed sequence checks ancestry and eventual
completion under stable conditions. The focused review tests also exercise
the metered provider adapter and races inside validation and publication.
No live forge credentials or running War Room are needed.

## Automatic Epic closure

Run the [monitor and checkout journey](test_operator_trunk_closure_journey.py)
and [single-review recovery journey](test_single_review_epic_closure.py) with
`python -m pytest -q tests/lifecycle/test_operator_trunk_closure_journey.py tests/lifecycle/test_single_review_epic_closure.py tests/boss/test_completion_wiring.py`.

[Feature CI](../ci.py) includes these journeys, the wiring tests and Epic
review state tests when a PR changes automation, completion reconciliation,
Epic completion, review persistence or review health. Epic completion changes
also run [merge-target tests](../boss/test_merge_targets.py). The full Epic
suite discovers them normally.

The monitor reads a real bare Git remote with a scripted forge and clock.
The reviewer advances only the target. The controller must close the Epic
on detection, including when the forge lags Git by one tick. The HTTP board
must show the closed team while CI is pending and local edits prevent sync.
Restart must recover a missing event and leave an existing event unique.
An unmerged PR or mismatched URL or branch must leave the Epic open.
A merged PR must still close after source deletion. The
[receipt tests](../test_epic_review_state.py) also cover missing child records,
failed CI and interrupted checkout cleanup.

## Historical reconstruction fixture

A full clone supplies the accepted design files. Five historical references
and their source ancestry also need Git metadata from retired Task branches.
[The architecture fixture](../architecture/conftest.py) indexes a small
[pack](../architecture/fixtures/reconstruction.pack) in a temporary object
directory for these tests. It contains only commit and tree objects. No
refs or objects are installed in the checkout. The tests still read file
contents from the accepted history and check the exact revisions and hashes.
To inspect the fixture, copy it to a temporary directory, run
`git index-pack reconstruction.pack` there and inspect the results with
`git verify-pack -v reconstruction.idx`. To reproduce it from the original
archive with the retired branches' objects still available, run

```bash
{
  git rev-list 1e1a1c945 d932f487 ^c4aceee22
  git rev-parse 50b9c0f19 50b9c0f19: 50b9c0f19:architecture \
    50b9c0f19:architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 \
    a911fb1e1 a911fb1e1: c645e6fdf c645e6fdf: 714c8a515 714c8a515: cb146d357
} | git pack-objects --stdout > reconstruction.pack
```

## Interrupted coding sessions

The [Task restart test](../workspace/test_kickoff.py) interrupts the coding
role after the graph checkpoint. Recovery runs it once and preserves new
feedback in the same or a later queue batch. The [Codex transport test](../agent/test_claude_codex_cli.py)
checks that the board receives tool counts before the scripted process exits,
even when a single result exceeds the default stream buffer.

## Rejected Task and replacement

[The review scenarios](test_approval_to_rollup_scenario.py) exercise the
registered Feature tool, a scripted Lead, real Git worktrees, validation and
a fake forge. A failed replacement survives a restart without another
dispatch. A revised approach is delivered once. Even when the checkout has
no operator disposition for the superseded child, the Lead receives the
supervisor's delivery result and publication contains only the accepted
successor. The [browser regression](../war_room/test_ui_render.py) follows
the same handoff through board events.

## Planning failure before approval

The [Epic 066 regression](../watchdog/test_epic_planning_recovery.py) uses
the production graph, real Git, a publication hold, a scripted role transport
and the durable queue. It starts before the two-Feature scenario. Run it with

```sh
python -m pytest -q tests/watchdog/test_epic_planning_recovery.py::test_architect_hands_new_receipt_back_to_manager_without_idle_delay
```

Expect Manager, Architect, then only the Manager after a fresh signature.
Check restart recovery, an unchanged receipt, one queued inquiry, independent
verification and no human approval or child dispatch. The test controls
the publication hold directly. Rendering is tested separately.

The [first planning turn restart test](../workspace/test_feat_017_restart_convergence.py)
interrupts Feature planning after the queue is consumed and a tool result
is saved. The Lead and Architect must each run once on recovery, even when
the queue stays unchanged. A second startup must leave the team idle.

## Recovery contract isolation

The [owner repair scenario](../test_late_repair_convergence.py) keeps
colocated delivery in review mode during the interrupted Task handoff.
It checks that the Epic head stays unchanged until the simulated forge
integration. This prevents a local merge from delivering the same card
before the review. Split tracking keeps planning cards outside the product.
The recovery adapter has a 90-second test budget for busy runners.

The queue and dispatch fixtures supply model inventory and compatibility
evidence together. The [watchdog tests](../watchdog/test_watchdog.py)
block a scripted turn on an event and check that the tick returns while
the turn is still waiting. This separates scheduling from machine speed.

## Interrupted stacked publication

Run the following case separately or with the Recovery contract suite.

```sh
python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py::test_stacked_publication_retry_preserves_dispatch
```

Scripted agents deliver real Git commits and run the Task validation and
acceptance path. The mock forge temporarily loses visibility of the open
predecessor. Verify the working branch, one team notification, board error
and retry delay. Reproduce a pre-upgrade rewrite and accept another Task.
The dependent review must include both deliveries and updated closeout notes,
exclude the predecessor's private work and open once against its advertised
head. The original dispatch survives restart and the error clears on success.

The second case commits private predecessor plan and design notes before
dispatch. It verifies that an unavailable forge leaves the dependent checkout
intact, the retry publishes one Task commit directly on the advertised head,
and local closeout advances only the dependent plan. Approve a third Feature
while the dependent holds the active slot. Leave the inherited active
predecessor plan in place, clear automation memory and repeat the Watchdog
scan and approval reconciliation twice. Both predecessor heads must remain
unchanged and the third Feature must receive exactly one `FeatureReadyToPlan`.

## Prerequisites

- **Python 3.12+** (see `requires-python` in `pyproject.toml`)
- **Git** on `PATH` (scenario seeds a real repo and merges task branches)
- **Editable install with dev deps** from the repository root:

  ```bash
  pip install -e ".[dev]"
  ```

The browser case requires Python Playwright and its matching Chromium.
Use the Recovery contract workflow's installation steps in a provisioned CI job.
Run `python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py -k progressive`
for just the review journey. Pytest's temporary directory holds failure and
recovery screenshots. The preview fixture maps each Git proposal to a distinct snapshot pair and
checks selected requests against that mapping. Switch files and views on the
same page before releasing held replies. Reload separately for the new plan.
The performance probe uses the real scheduler and renderer. The server runs in-process on a free loopback port.

## Measure plan review

Run the opt-in [probe](benchmark_plan.py) from each isolated product checkout
with the same absolute fixture source. The optional diagram stage needs the
approved local renderer runtime and image. Use a fresh pytest process for
each tier, product and dataset to reset application and scheduler caches.
For a quick content and Markdown check, omit `PLAN_C4`.

```bash
export PLAN_SOURCE="$PWD"
export PLAN_C4=1
PLAN_TIER=epic PLAN_DESIGNS=4 python -m pytest -qs tests/lifecycle/benchmark_plan.py
PLAN_TIER=feature PLAN_DESIGNS=128 python -m pytest -qs tests/lifecycle/benchmark_plan.py
```

For an older checkout, copy only the probe into its disposable
`tests/lifecycle/` and retain the same `PLAN_SOURCE`. The probe copies the model,
source, tests and root design into a private Git repository and registers a
planning worktree. It opens a cold page and a second page against the same
server and checkout. Each navigation overlaps a board read. Capture stdout
for the product SHA, work ID, comparison commits, file count and stage records.
The probe posts “Verify proposed scope” before either visit. The comments
clock requires that text inside the anchored thread and its full visible box
inside the viewport. Region records rendered text even outside the viewport.
A separate control holds response consumption after transfer through two frames
and checks that neither thread clock fires before release.
Times are milliseconds. Counts accumulate within a trial. Resource entries
give route, HTTP status, encoded body bytes and decoded bytes. Cached responses
can have zero transfer. Missing entries mean no observed response in the stage.
Only the legacy product combines inventory and diagram selection in one request.
The opt-in command can take minutes while the full architecture renders.

## Run the scenario

From the repository root, on a clean machine or CI job (no prior Cascade state needed):

```bash
pytest tests/lifecycle/ -v
```

To run only the full approval-to-rollup path:

```bash
pytest tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario -v
```

Pytest uses disposable directories under `tmp_path`; fixtures tear down automation memory, hooks, and task runs after each test.

## Planning evidence through checkout and review

The first Feature commits a prose architecture proposal in its reserved
`_planning` directory before Task dispatch. This exercises physical checkout
validation, merge, closeout and the stacked target check with a filename
that shares the Feature ID. The separate dispatch regression introduces a
malformed card after scope renewal and verifies that correcting it releases
the original Task.

## What gets seeded

`seed_lifecycle_scenario()` (see `scenario.py`) builds a minimal board:

| Id | Role |
|----|------|
| `epic_090` | Parent epic |
| `feat_090` | Gate feature (no dependency) |
| `feat_091` | Follow feature (`depends_on: feat_090`) |
| `task_090` / `task_091` | Tasks under each feature |

## What must happen

1. Activation saves the deterministic team models. Both Features are approved.
   Only the first Task starts. The War Room HTTP board shows the waiting Feature.
2. The scripted SWE uses `swe_write`, `swe_commit` and `swe_run_tests` inside
   the real Task worktree. Its tiny file initially contains the wrong value.
   Pytest must report an assertion failure. The result handler must leave the
   merge queue empty.
3. The SWE fixes the file and runs the same check. The queue must identify
   the tested commit and Feature base. The Feature team accepts that proposal
   through `review_task`. A production `advance_work` pass consumes it.
   The replacement scenario rejects a failed attempt, verifies feedback in the
   Task graph, exhausts the configured allowance and redirects dependents.
4. The fake forge models an open review, a closed flag without proof, an old
   generation, mismatched evidence and an accepted merge. The second Feature
   must wait for the correct merge on the Epic branch and fresh verification.
5. The second Task makes its own change through the same gates. A local
   reviewer clone merges the Epic into a disposable bare remote. The operator
   checkout and remote main must match, contain both files and show the Epic,
   both Features and both Tasks completed on the HTTP board.
6. Clear automation memory and reconcile again. Each Task dispatch, Feature
   completion and Epic completion must still have exactly one event.

The fixture scripts the plan, approvals, agent choices and forge responses.
It drives automation passes directly. It does not launch a model, use real
GitHub credentials, rely on wall-clock polling or restart a supervisor process.
The delivery scenario reads the HTTP board. Its companion browser case uses the same disposable Git and loopback fixtures.

## Cleanup and troubleshooting

| Symptom | Likely cause | What to do |
|--------|----------------|------------|
| `git` / `commit` failures during merge steps | Git not installed or misconfigured | Ensure `git` works; scenario uses default local identity in temp repos only |
| Port bind errors for War Room | Rare loopback exhaustion | Re-run; fixture picks a free port per test |
| Stale automation between local runs | Prior dev session left global state | Tests call `teardown_lifecycle_scenario`; restart pytest process if you patched globals outside fixtures |
| Import errors for `cascade` | Package not installed | `pip install -e ".[dev]"` from repo root |

Fixtures always call `teardown_lifecycle_scenario()` after each test; no manual cleanup is required for CI or local pytest runs.

## Related code

- `scenario.py` — seed, helpers, War Room fixture
- `conftest.py` — `lifecycle_scenario`, `lifecycle_war_room` pytest fixtures
- `test_approval_to_rollup_scenario.py` — full system scenario (task_010)
- `test_scenario_setup.py` — disposable setup checks (task_009)

## Delivery performance and stack checks

Run `python -m tests.lifecycle.benchmark_delivery` for a paired Git history
scan on disposable branches with 1, 5, 10 and 20 commits. Each pair alternates
order over twenty trials after a warm-up. Output includes Git process counts,
median and nearest-rank p95 milliseconds. This isolates history discovery.
Measure full delivery and renderer latency separately.

The lifecycle suite also replays an unpublished dependent with an accepted
predecessor whose closed flag is stale. It refuses incomplete or mismatched
forge evidence and verifies that changing the dependent target leaves the
predecessor record intact. The [publication tests](../feature/test_publication.py)
exercise branch ancestry, missing remote targets and repeated publication.
