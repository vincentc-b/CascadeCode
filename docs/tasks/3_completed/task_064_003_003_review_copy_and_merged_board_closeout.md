---
id: task_064_003_003
title: Review-copy and merged-board closeout
tier: task
status: completed
parent: feat_064_003
children: []
depends_on:
- task_064_003_002
owners:
- swe
skills: []
parent_rev: 58bf4848d3e0c4ecd3acafc5645cebed4e1c3c31
created: '2026-12-13'
updated: '2026-12-13'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
---
# Review-copy and merged-board closeout

## Parent Feature

[feat_064_003](/plan/feat_064_003)

## Depends on

- task_064_003_002

## Scope

Implement Epic criterion 9. Independently prove exact cleanup-complete cancellation and matching resolved canonical disposition for both the merged board projection and the required physical child copies in the pinned Epic review. Extend _child_feature_satisfies_closeout, _incomplete_child_feature_ids and _all_child_tasks_completed through one consistent contract while preserving delivered child success and verified review requirements.

## Acceptance criteria

- Reproduce the approved backlog Feature, retained backlog Epic copy and live canonical Epic journey through scoped admission, no duplicate dispatch, interrupted cleanup/feedback, restart, and reduced-scope closeout on real board/Git paths. Include Feature-to-Task parity. Accept the retired child as reconciled history without counting it as completed implementation or satisfying its consumers as delivered.
- Prove both representations independently. Missing, unresolved, duplicate, mismatched or stale feedback, wrong owner/path, incomplete cleanup, unverified replacement (including an open or unaccepted review), and pending parent cancellation block the affected release. Confirm matching accepted replacement permits its authorized continuation, and exercise a concurrent dispatch or closeout so a changed generation cannot inherit an earlier success. Existing accepted review pins and history remain intact.
- Own Boss and Watchdog design sections, relevant package/Workspace proof interface documentation, and native cascade-boss-code and cascade-watchdog-code. If the physical-history call boundary changes, reconcile the related cascade-teams-code/cascade-workspace-code nodes and component relationships. Map the actual Feature rollup, Epic review-copy reader and Watchdog recheck to exact source. Deliver exact checkout-relative source symbols and native Code metadata with the implemented declaration kinds. Validate the source contract and local render. In War Room verify Context → Container → Component → Explore/Code, Level up, deep-link restoration and representative pinned source. Check renamed/deleted symbols and incorrect component ownership, and report measured warm-cache navigation and render bounds. Update owning DESIGN.md and test references for normal and failure/restart behavior and record the exact revision, checks and any gap on the Task.

## Files likely touched

`cascade/boss/epic_complete.py`, `cascade/boss/rollup.py`, affected Watchdog and physical-proof interfaces, focused cancellation and closeout tests, and the owning designs and C4 artifacts.

## Implementation notes

Keep implementation and dependency delivery credit independent of disposition. Use a configured provider fixture so the five regression cases reach the lifecycle assertions identified by the Epic review.

## Skills

_(none)_

## Test plan

Run the real Git Epic 048 regression and its Feature-to-Task analogue. Run the baseline cancellation, cleanup and feedback suite with a configured provider fixture. The Feature baseline reproduced the five `provider_preflight_blocked` cases from Epic plan `98cc2c10`:

- `tests/test_cancellation_cleanup.py::test_service_removes_only_owned_task_artifacts`
- `tests/test_cancellation_cleanup.py::test_dirty_owned_work_is_refused_until_discard_is_confirmed`
- `tests/test_cancellation_cleanup.py::test_partial_branch_failure_is_actionable_and_retry_is_idempotent`
- `tests/test_cancellation_feedback.py::test_continuing_disposition_is_durable_and_scopes_release[continue_reduced_scope]`
- `tests/test_cancellation_feedback.py::test_continuing_disposition_is_durable_and_scopes_release[replace_replan]`

The two disposition cases retain the baseline scenarios under their current test name. Reuse the Task 002 replacement-delivery fixture as applicable and exercise the closeout caller with the hold before accepted replacement evidence and release after it. Record the passing assertions for all five cases and run the focused Boss closeout and publication safeguards against the exact candidate.

## Out of scope

Changes to dependency-delivery credit, acceptance requirements for completed children, and archived review evidence.
