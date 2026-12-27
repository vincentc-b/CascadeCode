# Recovery journey closeout evidence

This record contains delivery evidence for `task_061_002_003`; it is not an
architecture authority. Durable current behavior remains in the owning
`DESIGN.md` files.

## Scenario evidence

The real-Git lifecycle journey in
`tests/lifecycle/test_recovery_admission_to_delivery.py` proves three Task
deliveries through production Watchdog dispatch, Feature approval evidence,
Task action recovery, queued rollup, Boss merge, physical Board scans, and War
Room attempt projection.

The scenario retains operator/trunk and Feature-owner Task cards, primes a stale
`board_scan_snapshot`, and verifies both physical copies complete exactly once.
It distinguishes one owner architecture refresh generation, stale scope,
delegated planning edits, and authorized renewal. The third Task retains its
original Task and `task_id:queued_merge` action IDs through a moved target,
stale validation, two fresh-process retry sweeps, replacement validation, two
dirty-target sweeps, and a duplicate completed sweep. Its action spends one
merge attempt and emits one merge event. Staged and untracked parent bytes,
HEAD, validation evidence, and the attempt budget remain unchanged while the
target is dirty.

The focused run passed in 42.65 seconds. Invocation and wall-time observations
use feat_061_001's fixture/full-delivery distinction and invocation namespaces
in `recovery-journey-observation.json`. Avoided invocation counts are asserted;
saved wall time remains unknown because no matched counterfactual intentionally
reran work that the recovery fences skipped.

## Design and C4 reconciliation

Reviewed the final integrated diff against root `cascade/DESIGN.md`,
`cascade/watchdog/DESIGN.md`, `cascade/feature/DESIGN.md`,
`cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md`,
`cascade/board/DESIGN.md`, and `cascade/boss/DESIGN.md`.

- Landscape/context and containers are unchanged: no person, provider, forge,
  process, persistence service, or isolation boundary changed.
- Watchdog and Feature components are unchanged. Existing architecture-refresh,
  approval, delegated-planning, and owner-recovery contracts describe the
  exercised admission behavior.
- Task delivery prose now records the implemented pre-move parent identity,
  exact queued-receipt metadata, and stale request-snapshot avoidance in
  `_resume_queued_merge`. Board and Boss designs already own the physical trunk
  synchronization boundary.
- Workspace preflight, persistent action/queue stores, and restart ownership are
  unchanged. The scenario exercises their existing changed-head and clean-target
  interfaces.
- The existing `cascade-task-code` node for `_resume_queued_merge` was updated in
  `model.dsl`. Its semantic ID, Function declaration kind, component parent,
  source path, source symbol, relationships, view membership, and contract entry
  remain current, so `views.dsl` and `workspace.contract.json` require no change.

Source-contract and real-render validation passed 197 checks in 140.58 seconds
(148.44 seconds process wall time). The validated artifact contains 27 views,
all code nodes resolve to their declared source symbols and declaration kinds,
and the second identical render request reuses the same validated artifact.

The supported Chromium journey for the `repair-continuation` family passed in
215.86 seconds (224.39 seconds process wall time). It navigated context →
containers → supervisor components → `cascade-task-code`, selected
`_resume_queued_merge`, restored its deep link, opened the pinned declaration,
used Level up, and traversed the collaborating Feature and Boss code nodes. The
journey asserted one ready render operation with one attempt, demonstrating warm
artifact reuse during traversal. No renderer limitation remains.

## Verification commands

```text
python3 -m pytest -q tests/lifecycle/test_recovery_admission_to_delivery.py -vv
python3 -m pytest -q tests/workspace/test_c4_source.py tests/workspace/test_c4_render.py::test_real_pinned_renderer_publishes_one_validated_handoff_and_cache
python3 -m pytest -q tests/war_room/test_architecture_browsing_browser_journey.py::test_mandatory_review_code_navigation_uses_actual_model_and_sources[repair-continuation]
```

The supervised final validation receipt is recorded by the Task delivery gate
after the deliverable commit.
