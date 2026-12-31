# Scripted Feature delivery test

See the [requirements, design choices and sequence](../../DESIGN.md#scripted-feature-delivery) for the assertions and coverage limits.

The [Recovery contract](../../.github/workflows/recovery-contract.yml) runs
the two-Feature journey on pull requests and pushes to main and Epic branches.
It also runs the War Room activation and interrupted local delivery tests.
The latter interrupts the handoff between a completed Feature and the Epic
branch and checks that reconciliation announces completion exactly once.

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

Two scripted SWEs deliver tiny changes through real Task validation and Git
publication. The dependent plan gains a standalone diagram inventory after
approval. Verify that the original approval still admits one dispatch, even
for this older heading format. The predecessor completes locally and its inherited backlog card
moves to the dependent checkout. The simulated forge loses visibility of the
open predecessor review during dependent publication. The active-path scan
must retain the normalized Feature without a second dispatch. An unrelated
local edit or a new acceptance section must still prevent a push. Local
closeout notes added after the dependent branched stay with the predecessor.
Check that one dependent review opens against the unchanged remote head
without publishing the notes. Only review
creation and observation are simulated at the forge boundary.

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
   the tested commit and Feature base. A production `advance_work` pass must
   consume it and the execution must succeed.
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
