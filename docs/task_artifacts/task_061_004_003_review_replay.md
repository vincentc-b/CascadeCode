# Integrated acceptance and original-review replay verification

Task `task_061_004_003`, parent `feat_061_004`, pinned plan
`86b2894d28e64068af801ab4fdeffbc3eded712b`. This record supplements the
[integrated review trace](task_061_004_002_integrated_review.md); the revised
assignment uses existing review, validation and repair mechanisms.

## Evidence and changes

| Scenario | Production-path evidence |
| --- | --- |
| Clean delivery and publication | `tests/feature/test_publication.py` checks completed Task validation, Task-shaped history, integrated conflict resolutions and exact leased publication. `tests/task/test_delivery_blocker_validation.py` exercises the actual Task commit, supervised validation and Boss merge boundary. |
| Cross-Task correction | `tests/test_review_publication_safeguards.py::test_exact_candidate_real_git_red_then_equal_size_same_second_green` first passes the producer's isolated test, fails the consumer assertion on the real merged candidate, commits the producer correction and passes on the new source/target pair. The consumer assertion remains intact. |
| Changed candidate cannot reuse validation | Task delivery tests retain red evidence and require revalidation after the Feature head moves. `tests/test_review_recovery_journey.py::test_checks_cannot_publish_a_different_head_or_policy` rejects source/policy changes during checks without pushing. Review-generation tests refuse changed source, target and original-review identity before publication. |
| PR #366 stacked repair replay | Extended `tests/test_late_repair_convergence.py::test_completed_stacked_recovery_reserves_mandatory_repair_once`. A real completed Task, registered Feature/predecessor worktrees and bare origin retain original PR #366. Scripted GitHub responses read actual published Git refs. Old successful CI is insufficient; pending CI and approval wait do not admit repair. A current failed mandatory check admits one scoped repair. Concurrent sweeps after module reload reuse its action and budget. Concurrent child reservations and an additional retry in a fresh interpreter return the same child. The new assertions verify persisted action, original review URL/number/route, review generation and original source/target pins; completed Task bytes, validation, merge events and remote heads remain preserved. |
| Interrupted and completed publication retry | Extended `tests/test_review_recovery_journey.py::test_mechanical_feature_repair_rejoins_exact_pushed_candidate`. Real Git exercises a denied write, interruption after push but before registry save, and recovery of the exact merge candidate. An additional completed retry forbids another push or replacement review and retains the full review record, published head and validator budget. |

Only two existing production-path tests are extended. No runtime code, routine
verifier, acceptance ledger, receipt schema or approval gate is added. Existing
explicit independent acceptance, CI and human approval remain prerequisites.
The PR #366 fixture reserves the required repair child; it does not claim to
execute that child or complete independent acceptance. Other existing repair
journeys cover those later boundaries separately.

## Architecture reconciliation and self-review

Reviewed the pinned root design at
`e179f39731b9426048655eae073a6b7a8e48493c` and pinned Feature design at
`02c632fbef76467ac42beacf2435552ac141015c`, plus current
[Feature](../../cascade/feature/DESIGN.md#task-receipts-and-publication-boundary),
[Task](../../cascade/task/DESIGN.md), [Boss](../../cascade/boss/DESIGN.md),
and the shared [delivery design](../../cascade/DESIGN.md). Existing owners
`REQ-FEATURE-DELIVERY-OWNERSHIP-001`, `REQ-FEATURE-REPAIR-002`,
`REQ-TASK-DELIVERY-002`, `REQ-BOSS-CHECKS-001` and `REQ-REVIEW-PUBLISH-001`
continue to describe the exercised boundaries. No design edit is required:
the diff adds assertions and process-restart verification of existing behavior.
Delivery details remain in this work record.

| Level / views | Reconciliation |
| --- | --- |
| Context and containers | Same operator, forge, supervisor, Git repositories and persistent stores. The extra interpreter is a test restart, not a new deployed service or isolation boundary. |
| Components / `cascade-team-components` | Same Feature, Task, shared review publisher and recovery collaborators; no new authority or interface. |
| Code / `cascade-feature-code`, `cascade-task-code`, `cascade-teams-code`, `cascade-boss-code` | Existing view keys are present in the authored DSL. Traced `mint_task`, `admit_open_review_repair`, `record_feature_review_evidence`, `ensure_feature_review`, `publish_team_review_resolution` and `validate_exact_merge_candidate` against source. Tests add no production symbols, library wiring or persistent state. No model/source-contract update is needed. |
| Behavior | Normal healthy observation, stale/pending/approval waits, failure admission and restart/duplicate replay follow the existing sequences. Published heads can refresh within the current generation; `original_open_source_head` and `original_open_target_head` retain original pins. |

No architecture artifacts, accepted snapshots or pinned publication pointers
are modified. Rendering, interactive C4 navigation and pinned-source UI opening
are not rerun for this tests-only change. The existing Feature mint/boot
pinned-symbol documentation gap remains outside this scope.

## Checks, failures and limitations

Focused editing checks use only the two extended scenarios. The initial run
passed completed publication replay but failed a newly added assertion that
incorrectly expected healthy observation never to refresh generation heads.
The existing contract deliberately refreshes those heads while retaining the
original pins. The assertion now compares the saved pre-restart generation and
checks the original pins separately. This was a test-authoring error, not an
observed production or baseline failure.

The completed publication scenario passed in the initial focused run (one
failure, one pass; 21.98 seconds). The corrected PR #366 scenario then passed
in isolation (one pass; 14.50 seconds). `git diff --check` and the work record's
local file-link checks pass.

The wider affected suite ran once through `swe_run_tests` on committed revision
`e284af1c86ef91326becfcc218fd870dca5845a5`: full publication, delivery-blocker,
review-generation, publication-safeguard and recovery-journey modules, plus the
PR #366 scenario. Result: **100 passed, 3 failed in 245.67 seconds**. Both extended
scenarios passed. The three failures also reproduce on the isolated archived
pre-implementation revision `86b2894d28e64068af801ab4fdeffbc3eded712b`
(3 failed in 13.48 seconds):

- `test_blocked_parent_does_not_change_validated_head_during_handoff[none]`
  and `[sibling]` in `tests/task/test_delivery_blocker_validation.py:114`:
  a TaskMerged event exists, but the board projection returns `active` rather
  than `completed`.
- `test_external_source_observation_is_append_only_and_generation_bound`
  in `tests/feature/test_review_generations.py:238`: retrying an identical
  external observation with the prior `expected_review` returns false rather
  than the expected true.

These baseline gaps were reported to the Feature team under durable request
`task_061_004_003-baseline-failures`. They remain unresolved; this change does
not weaken assertions or claim the affected suite is green. No additional
runtime repair is included in this verification scope.

After recording this result and amending the implementation commit, final
supervised validation uses explicit acceptance scenarios: clean publication,
red Task validation, moved-base revalidation, real-Git red/correction, changed
source/policy refusal, original open-review refresh and changed source/target/
identity refusal, plus both extended replay cases. The wider suite is not
repeated. The returned `final_validation` identifies the authoritative committed
source/base pair and actual result; this report does not manufacture that
evidence or supersede the baseline failure report.

No live forge or paid provider, autonomous Architect/Lead judgment, human
approval, actual original PR update or broad performance comparison is claimed.
The deterministic fixture models PR #366 using its original review identity;
Feature 005 retains performance verification ownership.
