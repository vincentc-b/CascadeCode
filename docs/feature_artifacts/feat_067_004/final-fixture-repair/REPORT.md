# Lifecycle and Watchdog fixture contract repair

## Reproduction

Admitted clean revision `94d99799502776a69057413c63fb88d20f53b862`.

```sh
python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario tests/watchdog/test_provider_dispatch_preflight.py::test_feature_and_task_dispatch_reject_before_transition
```

Both exact nodes failed in 10.67s. The lifecycle assertion at line 83 expected
`["feat_090"]` and received `[]`. The completed source Feature was awaiting
acceptance. The disposable registry had `closed=true`, generation zero, no
accepted heads or merge and no terminal disposition. The actual delivery
projection returned `merge_verification_pending`, `legacy_unverified`,
`accepted_current_generation_missing` and integration permission false.
The seed branch graph had main `c503df6`, Epic `affbd1e`, Feature `86bcd79`,
Task `2b6b5bb`. The source had the completed gate Feature and Task; the Epic
target held the active Epic and backlog follow Feature/Task. Checkpoint files
were `epic_090.sqlite` and `feat_090.sqlite`. Events on Epic were
`EpicActivated` and `FeaturePlanningStarted`; on gate Feature,
`FeatureReadyToPlan` and `TaskMerged`; on gate Task, `TaskDispatched`;
on follow Feature/Task, none. War Room had one task-merge Toast.

The Watchdog assertion at line 288 expected `provider_preflight_blocked`
and received `not_approved`. The persisted dispatch attempt was refused,
approval state stale, provider state unknown, provider revision null.
Its receipt scope revision was
`0509e53d82d0e7e4f4f38c850580541bb6e9e3de355b23ed1d48151a7d4b470b`.
The fixture is non-Git, so there are no branch refs. Only the Epic checkpoint
`epic_001.sqlite` and Epic event `EpicActivated` existed; Feature and Task
queues were empty. The Feature remained in backlog. These findings agree
with [the independent verification](../acceptance-repair-verification/REPORT.md)
and its follow-up projection evidence.

## Repair and verification

The lifecycle test retains the legacy closed-only refusal for each Feature.
It publishes exact source and target heads in generation rows, rejects a
delayed older-generation callback and a mismatched current source, invokes
the real review observation and generation acceptance writers, and checks
that an accepted merge outside the intended target still refuses canonical
rollup and serial dependency release. A detached Git merge preserves the
concurrent follow-up plan; Git's recursive strategy disables false rename
matches between similar board templates. Fast-forward on the actual Epic
checkout proves both merge and source ancestry before canonical completion.
No completion events are appended by fixtures. The original shared scenario
helpers and setup-level explicit terminal disposition are retained.

The Watchdog test exercises both actors against stale receipt scope, then
renews approval for the offered selection and withdraws that selection from
deterministic inventory. Both actors receive model_not_offered with the
original role order, selection fingerprint and reason; provider diagnostics
may record attempts. Lifecycle queues, checkpoints and worktree/run state
are checked for side effects. After restoring available inventory, the
Feature dispatch succeeds and both Task refusal branches are exercised.

During iteration the formerly unreachable Epic close exposed an automated
offline promotion defect. With real forge readiness false,
`_finish_epic_completion_result` moved the Epic to completed before
`preflight_epic_trunk_promotion` refused `not_active` (disposable checkout
pytest-94, Epic commit `3281669`, main `3c19c43`). Routed to Feature Lead
with durable request `task011-offline-epic-promotion`, enqueued successfully.
The scenario uses the supported Epic review path with a disposable local bare
remote and separate reviewer checkout, following
`tests/lifecycle/test_operator_trunk_closure_journey.py`. The synthetic forge
observation binds actual Git merge and target SHAs and uses the existing
green CI observation helper. Production closeout and synchronization remain
in force. No production scope expansion.

## Architecture review

Reviewed root DESIGN.md, cascade/DESIGN.md (REQ-REVIEW-REPAIR-001,
REQ-REVIEW-DELIVERY-001, DEC-REVIEW-DELIVERY-001), cascade/feature/DESIGN.md
(REQ-FEATURE-APPROVAL-001, DEC-FEATURE-APPROVAL-001),
cascade/watchdog/DESIGN.md (REQ-WATCHDOG-MODEL-001,
REQ-WATCHDOG-DISPATCH-001), cascade/boss/DESIGN.md (REQ-BOSS-CLOSEOUT-001).
The production paths are approvals.py::approve_feature and
_require_approval_selections; feature/readiness_evidence.py::approval_evidence;
watchdog/dispatch.py::dispatch_feature and dispatch_task;
review.py::feature_delivery_view and _accept_current_review_generation;
boss/rollup.py::current_feature_obligation and try_complete_feature;
completion_reconcile.py::reconcile_completion_with_prompts;
task_rollup.py::record_upstream_review_observation and boss/epic_complete.py
Epic review finalization. The existing C4 source contract and selected native
Code anchors retain these responsibilities. Local source validation with
`validate_c4_workspace(Path("architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5"))`
succeeded.

- cascade-landscape / cascade-context: same Git, provider, forge and operator
  actors. The local remote and discovery evidence are disposable test inputs.
- cascade-containers: same supervisor and canonical Git/checkpoint/queue
  persistence. Detached Git merge, isolated provider configuration and local
  remote add no deployed boundary.
- cascade-supervisor-components / cascade-team-components: existing review,
  approval, dispatch, dependency and Boss closeout ownership remain accurate.
- cascade-approval-code / cascade-watchdog-code / cascade-feature-code /
  cascade-teams-code / cascade-boss-code: source declarations and relationships
  are unchanged. Current approval evidence is checked before dispatch provider
  preflight; review acceptance without independent target ancestry cannot
  satisfy `current_feature_obligation`.
- Supplementary behavior: existing approval and delivery diagrams describe
  the normal, refusal and restart sequences exercised here. No schema or
  lifecycle state change. Existing pinned architecture publication and prior
  navigation evidence apply; independent integrated UI/Code navigation remains
  with Task 013.

No design or C4 change is required for this test-only scope. No historical
artifact or acceptance case was altered.

## Commands and counts

- Baseline exact nodes: 2 failed (10.67s).
- `python -m pytest -q tests/watchdog/test_provider_dispatch_preflight.py`:
  7 passed (11.12s).
- `python -m pytest -q tests/lifecycle/test_scenario_setup.py tests/test_approval_selection_gate.py tests/watchdog/test_accepted_selection_lifecycle.py tests/feature/test_review_generations.py tests/test_feature_delivery_consumer_gates.py tests/war_room/test_branch_sync_browser_flow.py tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart`:
  64 passed (158.70s). The module selection includes the exact two branch-sync
  nodes, with the other two browser nodes explicitly named. An earlier command
  misspelled the busy-disabled node and collected no tests; corrected above.
- Repaired exact before/after command above: 2 passed (27.82s).
  [Accepted Git ancestry and registry/event evidence](accepted-ancestry.json)
  comes from that native run. Both generation-2 Feature merge commits are
  ancestors of the intended Epic branch and main. The Epic's verified closure
  receipt binds merge, observed target, synchronized local/remote heads and
  physical board evidence. Both Features completed once, both Tasks dispatched
  once, and EpicCompleted occurred once through restart; no ready-to-close
  prompt was emitted. Additional intermediate attempts exposed fixture rename
  heuristics, Epic publication's missing remote and runtime-file exclusion,
  and the Epic retirement's independent tracking forge lookup. All were
  corrected at isolated fixture boundaries. The previously reported offline
  production gap remains with the Feature Lead.

The clean committed-tree supervised test command covers the rollup file,
complete Watchdog preflight file, and all 64 regression/browser cases above.
The final supervised validation receipt is recorded by the Task runner.
