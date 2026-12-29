# Integrated Feature review and correction trace

## Scope and handoff

Task `task_061_004_002`, Feature `feat_061_004`. The revised assignment supersedes
requests for independent candidate receipts and additional approval gates.
This change supplies routine Lead guidance and links existing regression
coverage. No supervisor, runtime gate, identity, receipt schema or test is added.
The running supervisor owns Architect and Lead review; this older product
checkout must not reproduce those mechanisms.

The guidance is [Feature README](../../cascade/feature/README.md). Its ownership
boundary is [REQ-FEATURE-DELIVERY-OWNERSHIP-001](../../cascade/feature/DESIGN.md#delegated-task-delivery-ownership).
Publication safeguards remain owned by
[REQ-REVIEW-PUBLISH-001](../../cascade/DESIGN.md#review-publication-safeguards).

## Documented review trace

This is an inspectable fixture trace and a Lead feedback example, not a claim
that an autonomous Lead or live forge was exercised.

| Step | Existing evidence and expected disposition |
| --- | --- |
| Inspect combined result | `test_exact_candidate_real_git_red_then_equal_size_same_second_green` in [publication safeguards](../../tests/test_review_publication_safeguards.py) uses real source and target Git branches. Source `VALUE = 'bad1'` passes its length-only test. The target adds `test_task_boot_contract`, requiring `good`; the exact combined candidate fails with `product_assertion`. This models a producer/consumer interaction across Task boundaries. |
| Return concrete finding | Example to the producer Task owner through existing Feature feedback: "The combined candidate fails `test_task_boot_contract`: `product.VALUE` is `bad1`, expected `good`. The producer length check passes but misses the consumer contract. Keep the approved consumer assertion, correct the producer value and rerun this scenario on the new committed pair." The fixture's `owner_action` explicitly preserves the approved assertion. |
| Check correction | The same test commits `VALUE = 'good'` and validates against the same target. It checks `passed`, the corrected source SHA, target SHA and materialized commit/tree. Equal file size, retained timestamp and tracked bytecode do not hide changed material. Candidate mutation is separately refused as `candidate_worktree_changed`. The Lead then reviews the corrected combined diff using this evidence. |
| Preserve Task validation | [Delivery blocker tests](../../tests/task/test_delivery_blocker_validation.py), `test_red_validation_preserves_derived_blocker_and_parent_head` and `test_moved_feature_head_queues_same_task_for_green_revalidation`, retain the blocked parent on red and require green validation after Feature base movement. |
| Prepare publication | [Publication tests](../../tests/feature/test_publication.py) cover Task-shaped history, validated aggregate repair, integration conflict resolution and exact leased publication. History normalization is not behavioral review. |
| Refresh and replay | [Review generation tests](../../tests/feature/test_review_generations.py), `test_open_historical_review_is_refreshed_for_repair_generation`, forbid creation of a replacement open review, retain historical identity and refuse a second push on replay. Late delivery still needs exact completed Task evidence. Source-head, target-head and original-identity change tests refuse changed repair facts before publication. |

For the assigned repair journey, retain original PR **#366** and its registered
source/target route. The fixtures use synthetic review URLs; they do not verify
live PR #366. Task `task_061_004_003` owns combined-journey and original-review
repair replay verification. No external review was created or updated here.

## Architecture reconciliation and self-review

Reviewed [Feature design](../../cascade/feature/DESIGN.md),
[shared delivery design](../../cascade/DESIGN.md),
[Task design](../../cascade/task/DESIGN.md) and
[Boss design](../../cascade/boss/DESIGN.md) at the relevant handoff boundaries.
The pinned Feature design at `02c632fbef76467ac42beacf2435552ac141015c` and
root design at `e179f39731b9426048655eae073a6b7a8e48493c` were consulted.
The Feature design now links routine guidance and existing red/correction and
review-generation coverage. It keeps current behavior and rationale; delivery
attribution and this trace stay in this work record. No requirement is copied
to a second design owner. Parent, Task and Boss contracts require no change:
Task implementation ownership, exact delivery validation and publication
ownership remain the same.

| Level / views | Impact and verification |
| --- | --- |
| Context and containers | No actor, deployment, data boundary or external dependency changes; guidance uses existing Feature, Task and forge roles. No model edit needed. |
| Components / `cascade-team-components` | Same Feature team, Task and shared publication collaborators; no new reviewer or approval service. |
| Code / `cascade-feature-code`, `cascade-task-code`, `cascade-teams-code` | No source declarations or wiring change. Traced `recover_task` in `cascade/feature/recovery.py`, `prepare_feature_publication` and `validate_feature_publication` in `cascade/feature/publication.py`, `validate_exact_merge_candidate` in `cascade/review_validation.py`, and `ensure_feature_review` in `cascade/review.py`. Existing view keys remain present in the authoritative DSL; no new native Code view or source contract is needed. |
| Behavior | Existing Feature sequence still describes delivery/publication and restart; linked fixtures explain normal correction and changed-head/identity refusal. No state machine or persistence change. |

Documentation links and source symbols are checked locally. No model/contract
edit, render or UI navigation change is proposed, so interactive C4 navigation
and pinned-source opening are not reverified. The existing Feature design's
minting/boot pinned-symbol gap remains outside this change. No live supervisor
review or forge acceptance is claimed. The documented trace reuses regression
coverage rather than adding a duplicate mocked reviewer test.

## Validation handoff

The final supervised command covers Feature publication, the real-Git
red/correction scenario, Task red/stale validation, original-review refresh and
changed source/target/identity refusals. Commit first, then use `swe_run_tests`
on the clean committed tree. The supervisor's returned `final_validation` is
the authoritative result; this record does not manufacture that evidence.
