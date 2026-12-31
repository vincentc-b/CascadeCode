# Matched local plan visits

[Probe](../../../tests/lifecycle/benchmark_plan.py) and PLAN_SOURCE at
c9c13bb13ab785c79679dafbc40fc53e8cd79a76, SHA256 693392860de9b65cd46e7b2db5834bdbbe9cfc16e2ba2afe38c54b75df39f70f
for the probe. See [run instructions](../../../tests/lifecycle/README.md#L94)
and [prior measurement limitations](../task_069_004_001/README.md).
Use two disposable local clones checked out at the full SHAs heading the logs.
Copy just the probe over each checkout's tests/lifecycle/benchmark_plan.py.
From the Task root export PLAN_SOURCE="$PWD" and PLAN_C4=1. In each clone run
`python -m pytest -qs tests/lifecycle/benchmark_plan.py` with PLAN_TIER=epic
PLAN_DESIGNS=4 then PLAN_TIER=feature PLAN_DESIGNS=128, candidate first within
each tier. Repeat the sequence once. Each invocation creates a fresh server,
repo, proposal worktree and application cache, then visits twice in separate
Chromium pages. Host disk cache and installed Docker image persist. Same local
host, gzip negotiation, seeded thread, concurrent /api/board read per visit
and production polling. No simultaneous benchmark builders. Git commit times
vary. Each log header gives product, work, design count, base, tip and file count.

## Raw evidence and timing definitions

Each log contains the independent navigation clocks in ms. Plan is the first
animation frame with laid-out proposed text. Region requires the visible-style
seeded body text, comments also requires viewport containment. The baseline
thread was outside the viewport at observation. Its time to viewport visibility
is unknown. The transfer control holds application consumption after receipt.
Cold and warm stage clocks include board completion on initial load. Subsequent
times start at tab or file interaction, with a separate candidate wait from
inventory observation to first SVG or empty side. Response triples after the
endpoint are status, encoded body bytes and decoded bytes. Background replies
can cross stage boundaries. Board traffic runs outside the page counters.
Git, design blob, diff, submit, scheduler admission call and Docker counts
accumulate within each visit. Diff includes the baseline document comparison.
See the ledger for deduplication. Admission calls can repeat on polls.

Each operation starts at Docker image inspection followed by four Docker runs.
Raw start_ms is relative to instrumentation setup. Sum execution_ms within
each group for subprocess elapsed time. The gap between one group's end and
the next start includes application work and polling. Exact queue residence
and isolated client poll overhead are unknown. HTTP done lines show individual
preview service times. The 180 s limit applies per operation. Candidate
C4RenderSettings and C4RenderScheduler defaults apply (1 active, 32 pending,
1536m, 2 CPUs, 256 PIDs, 512m tmpfs). The renderer uses the installed
structurizr/structurizr:2026.09.19-playwright image.

## Operator results

All eight candidate visits met 2 s. The slowest initial checkpoint including
board completion was 1.487 s, leaving 8.513 s against 10 s. The baseline
missed the thread target even by rendered-region time. No baseline viewport
time can be credited. Values below are rounded milliseconds. Each triple
gives plan / rendered thread / in-viewport thread. The final column sums
Docker calls per cold operation, in order, including inspection. Each warm
visit started zero Docker processes.

| Product and fixture | Cold | Warm | Execution ms by operation |
|---|---|---|---|
| [e6f01a728-epic-0](e6f01a728-epic-0.txt) | 657 / 747 / 748 | 544 / 657 / 657 | 89972, 90491 |
| [e6f01a728-epic-1](e6f01a728-epic-1.txt) | 338 / 413 / 413 | 303 / 363 / 363 | 83877, 82992 |
| [e6f01a728-feature-0](e6f01a728-feature-0.txt) | 458 / 530 / 530 | 310 / 378 / 383 | 88314, 81722 |
| [e6f01a728-feature-1](e6f01a728-feature-1.txt) | 366 / 441 / 441 | 245 / 317 / 317 | 85824, 84426 |
| [f85d9dfa-epic-0](f85d9dfa-epic-0.txt) | 2232 / 4397 / - | 1326 / 2413 / - | 97226, 82494, 84130 |
| [f85d9dfa-epic-1](f85d9dfa-epic-1.txt) | 1030 / 2052 / - | 1400 / 2305 / - | 83987, 85251, 83691 |
| [f85d9dfa-feature-0](f85d9dfa-feature-0.txt) | 2990 / 4254 / - | 3551 / 4664 / - | 81719, 86644, 83201 |
| [f85d9dfa-feature-1](f85d9dfa-feature-1.txt) | 3060 / 4413 / - | 3382 / 4527 / - | 80378, 85323, 79540 |

Candidate initial and inventory samples recorded zero design reads, diffs and
render starts. Selection added two reads and one diff cold and zero warm.
Baseline eagerly read 8 or 256 blobs. Candidate cold inventory plus selected
C4 took 184–218 seconds including waits, with two operations versus three
baseline. No operation exceeded 180 seconds. Long cold waits remain a review
cost for Feature 003. The earlier four-build stress miss remains open for
Feature 001. These trials cover ordinary local activity only. Distinct-view
navigation, forwarded access and independent reproduction belong to Task 002.

The Operate review used the retained Chromium fixture and existing product
and visual inputs at the source pin. The registered local search found no
approved Impeccable pair, so native context and lookup remain unavailable.
Evidence-only changes preserve the scripted delivery sequence in root
DESIGN.md and the delivery Code view because the probe, runtime, symbols,
ledger ownership and isolation are unchanged. See the prior artifact for
browser and architecture review details.
