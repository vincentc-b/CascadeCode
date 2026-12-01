# Task 052-004-003 architecture verification closeout

Publication remains **blocked**. The exact Task 002 artifact passes its 25-view
source, render, review, and reconstruction gates, and its fail-closed/cache/bound
fixtures pass. A fresh exact-worktree browser rerun reached context discovery,
but `GET /api/architecture/contexts` took 11.060 seconds, crossed the server's
10-second handler deadline, and returned 503; `#architecture-ready` then timed
out after 210 seconds with zero completed navigation paths. Consequently this
closeout does not infer that exact-artifact context-to-Code navigation, Level up,
deep-link restoration, or pinned-source opening passed.

Delivery validation is performed from the clean Task branch after integration
of the accepted Feature baseline `33188a8c`; the supervised scoped suite is the
final gate for this evidence commit.

## Exact artifact and lineage

The consumed Task 002 record is
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/reconstruction-evidence.json`.
It identifies artifact revision
`50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a`, artifact plan revision
`cb146d35765bc3fdb5a7cb7361bcaad191f431cf`, and ancestor
`c36b04d973a1935b6ea09a613c4eea3b893a497e`. This Task executes plan revision
`9eb4d5f3d66d0f0a7e11c5c843de3bf7ee30e9d8` without substituting a newer
architecture source.

| Input/output | SHA-256 |
|---|---|
| `workspace.dsl` | `5cdaa7d2e5447b2977cdba5bf754df3c9a5ac17a0831fa5d83eb2c26c5e10d5a` |
| `model.dsl` | `e6af8579faf2bc96b377cd1138a413d9d0da2c9b35e41397a98b10d8c469f8cf` |
| `views.dsl` | `07f78e79a4e44546bc97cbdd7f972686e01e4930d76855979cd27fe3f68aaae2` |
| `workspace.contract.json` | `5113e608441e2ef0318da874e030984daaeb83c4569e2ce91fd23d51f33998a5` |
| semantic `final-validation/json/workspace.json` | `6cb46f4c41d2b9945a2fbb6bf36a50d0b83d805354986e17ceb056cf43ab1b88` |
| `architecture/review-units.json` | `b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da` |

The contract, semantic JSON, and SVG output contain all 25 contracted view keys
and 50 SVG files (one diagram and one key per view). The Task 002 output inventory
contains those files plus the semantic JSON, for 51 outputs.

## Navigation and pinned-source observations

The intended representative route was `cascade-context` →
`cascade-containers` → `cascade-supervisor-components` → Feature or Task
component → its integrated Code view. The code-review pair used the War Room
container and diagram-review component; the scheduler used the supervisor
Workspace component. The exact semantic model resolves the requested source
identity as follows:

| View | Semantic ID | Pinned source identity |
|---|---|---|
| `cascade-feature-code` | `element.code.feature.graph` | `cascade/feature/graph.py` · `ensure_feature_graph` |
| `cascade-feature-code` | `element.code.feature.state` | `cascade/feature/state.py` · `FeatureGraphState` |
| `cascade-task-code` | `element.code.task.runtime` | `cascade/task/swe_turn.py` · `run_swe_turn` |
| `cascade-diagram-review-code` | `element.code.code-review-pair` | `cascade/war_room/static/plan_viewer.js` · `initPairedC4Review` |
| `cascade-diagram-review-code` | `element.code.code-review-navigation` | `cascade/war_room/static/plan_viewer.js` · `createPairedNavigation` |
| `cascade-workspace-code` | `element.code.code-review-scheduler` | `cascade/workspace/c4_scheduler.py` · `C4RenderScheduler` |

These are source-contract observations, not substitutes for the failed exact-
artifact UI journey. No representative deep link or pinned-source button was
reached, and no Level up transition was observed. The fresh harness receipt was
written to the ignored local `.cascade` directory and reports `paths: []` and
213.771 seconds total; no stale prior receipt was accepted.

## Normal and failure/resume traces

Normal trace: `ensure_feature_graph` compiles the Feature graph with the SQLite
checkpointer from `cascade/feature/checkpoint.py`; `FeatureGraphState` carries
messages, queue position, and role configuration across invocations. The Feature
design states that authored role replies receive durable IDs before checkpoint
persistence and that later events resume the same thread. Task execution reaches
`run_swe_turn`; the Task design and `cascade/task/graph.py` require a deliverable
commit followed by green supervised `swe_run_tests` evidence containing
`final_validation` before enqueueing delivery. Evidence owners are
`cascade/feature/DESIGN.md` (implementation map and checkpoint flow) and
`cascade/task/DESIGN.md` (implementation map, lifecycle, and delivery gate).

Failure/isolation trace: source closure mutation, deletion, or addition is
rejected before runtime; a changed `cascade.parent` is rejected as invalid owner
scope; and review owner mismatch is rejected before artifacts are exposed. The
renderer uses the verified snapshot after admission, checks cache provenance and
hit-target source identity, and fails closed on stale hashes. Restart/resume uses
the persisted Feature/Task SQLite checkpoint; render recovery uses the durable
`C4RenderScheduler` ledger and explicit retry/reconciliation rather than starting
a process per view. A mismatched or stale source requires an explicit refreshed
snapshot. Evidence owners are `cascade/workspace/DESIGN.md`,
`cascade/feature/DESIGN.md`, and `cascade/task/DESIGN.md`.

## Warm reuse and enforced bounds

The focused real-render/cache test passed in 134.79 seconds. It renders once,
then obtains the same validated handoff from cache; view visits read the shared
artifact and do not admit one renderer process per view. This is a local measured
test duration, not a latency promise. The renderer timeout remains 180 seconds.
The HTTP adapter retains 256 KiB metadata, 4 MiB SVG, 1 MiB resource, and 100-view
pagination ceilings. The bounded/tamper-safe resource fixture passed in 1.37
seconds, and the container contract fixture passed while enforcing immutable,
offline, read-only execution.

## Commands and results

- `pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py tests/workspace/test_c4_review.py tests/architecture/test_final_reconstruction_validation.py` — 41 passed.
- `timeout --kill-after=10s 6m pytest -q tests/war_room/test_architecture_browsing_browser_journey.py::test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot --tb=short`
  — 1 passed in 156.11 seconds. This proves the production browser mechanism
  with the test's deliberately reduced copied-model fixture; it is not
  substituted for navigation evidence against the exact 25-view artifact.
- Focused rename/source-owner/hash/cache/bounds/resource command recorded in the
  JSON receipt — 11 passed in 138.80 seconds.
- `PYTHONPATH=. python docs/task_artifacts/task_051_004_004_architecture_browser.py`
  — fresh exact-worktree rerun failed closed: context discovery took 11.060
  seconds, exceeded the 10-second handler deadline and returned 503;
  `#architecture-ready` timed out after 210 seconds. The receipt records zero
  completed paths and 213.771 seconds total.
- `sha256sum` over the four pinned inputs, semantic workspace, and review-unit
  registry — values match the table and JSON receipt.

## Design review and diagram impact

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/feature/DESIGN.md`,
`cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md`, and
`cascade/war_room/DESIGN.md` against the final evidence-only diff. No design
prose or model change is warranted: this Task changes no actor, external system,
runtime/data boundary, component responsibility, source symbol, library wiring,
persistence contract, or isolation boundary. Therefore `cascade-landscape`,
`cascade-context`, containers, components, and integrated Code remain unchanged;
the supplementary verification result is owned by this closeout. Existing source
links and Evidence sections remain current. No delivery chronology was added to
a `DESIGN.md`.

Unresolved gap: the exact-artifact UI/API journey must be rerun in an environment
where context discovery and snapshot generation complete within the handler and
readiness deadlines. Until it observes context → container → component → Code,
Level up, deep-link restoration, and pinned-source opening for the representative
symbols, publication remains false. The passing reduced-fixture browser test does
not discharge this exact-lineage requirement.

The accepted report also remains `acceptance_pending_with_material_mismatch`
with `clean_closeout=false`: 2,021 material historical replay rows and pending
external evidence owners are unresolved. These are pre-existing, non-Feature-4
publication blockers rather than passes from this verification. In addition,
the root `DESIGN.md` uses a `Verification Evidence` subsection but lacks the
literal `Evidence:` heading required by the owning design contract. Task 003
does not own that documentation repair; it is routed to the Feature/design
owner and must be revalidated after integration.
