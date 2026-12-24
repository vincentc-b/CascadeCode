# Independent Boss verification · Task 065/005/002

Focused fixture verified. Hold Epic acceptance. Return the pulled-Epic failure to Boss.

## Revision boundary

Commit and tree from git log -1 --format='%H %T' before report edits

- Audit baseline afc3e23016c39ad764a11f0b291d0a9e82ff062f 524f11ea017f317b7d7c2022aafd2957e00884a4
- Task 001 second parent e6ea7499e402ba6c6db3580ed908df5ebdb7d2ea 788db7f6fe9443aad7361af9f5b1b683fd9f0923
- Integration 040300c05055a0a154ffe97011f703e537acac2e 788db7f6fe9443aad7361af9f5b1b683fd9f0923
- Clean verifier before and after probes 155334b417bbc4fe4998fbe164f34907d6d2bc85 ea216459b7cd065d33e0f2d175c94ecb134d0895

Used git archive of each test pin into separate temporary directories, with disposable Git fixtures. The implementation and integration trees coincide. git diff --name-only afc3e230 HEAD returned

```
docs/features/2_active/feat_065_005_correct_accepted_merge_closeout_fixture_and_independently_reverify_epic_065.md
docs/tasks/2_active/task_065_005_002_independently_verify_integrated_boss_closeout_candidate_and_report_epic_holds.md
docs/tasks/3_completed/task_065_005_001_correct_accepted_merge_evidence_in_the_boss_target_reachability_fixture.md
tests/boss/test_completion_reconcile.py
```

040300c0..HEAD only moves Task 002 and updates Task 001 lifecycle metadata. git diff --check afc3e230 040300c0 and git diff --check 040300c0 HEAD clean. Delivery adds only this report. Resolve its immutable revision and tree with git log -1 --format='%H %T' -- docs/task_artifacts/task_065_005_002_verification.md and see Feature board receipt for postcommit pins.

## Independent runs

```
/opt/conda/bin/python3.12 -m pytest -q tests/boss/test_completion_reconcile.py::test_reconcile_completes_only_after_accepted_merge_reaches_epic_target
/opt/conda/bin/python3.12 -m pytest -q tests/boss/test_completion_reconcile.py tests/boss/test_rollup.py
```

First command failed at baseline line 174 ([] after branch advance, 1.66s), passed on integration (1 in 2.79s). Second on integration returned 27 passed, 1 failed in 12.22s. test_reconcile_pulled_epic_only_after_its_review_merges:258 returned [] instead of ['epic_001']. Keep this failure visible in delivery validation.

Feature 004 [paired audit](task_065_004_004/README.md#paired-closeout-results) recorded 25/16 candidate versus 23/17 on each earlier side. Only the accepted-merge node was candidate-only. The pulled Epic belongs to the fifteen shared failures. The other fourteen activation/provider, inventory and human confirmation failures remain with Boss outside this selection. Downstream Git assertions remain blocked.

The old closed registry patch first misses a current merged snapshot in review._apply_review_observations, requesting refresh_merge_observation even before exact proof. Moving a bare ref also misses the registered checkout. The fixture now uses _store_review_generation, _accept_current_review_generation and a merged forge response, then fast-forwards the registered Epic checkout. Only the forge read and enabled flag are stubbed.

I ran the node via runpy.run_path with temporary Path and pytest.MonkeyPatch, wrapping reconciliation to read review_record_for_feature and read_events('epic_001', 0, root=root) after every real call. Generation 1, pulls/2, feat/feat_001 to epic/epic_001 persisted throughout. Source revision, accepted identity merge and observed target, green post_merge_ci merge and observed target, available policy and result head pairs all bound 88d44209b0b725b6e870f9928bc923ebb84e2c0b. Required ci had success at generation 1 on this source. Features [], ['feat_001'], [] corresponded to cumulative FeatureCompleted counts 0, 1, 1 with identical timestamp on replay.

Refusal trace in gate order

1. Missing observation on closed row refreshes as above. Stale callback (current_generation changed to 2 on copied record) returned False from review_callback_is_current.
2. Independent deep copies before acceptance with bad source_revision, wrong target_branch or deleted merge_sha each returned None from _exact_accepted_observation. Identity must match route and accepted heads.
3. CI merge and observed target must equal identity before Watchdog _required_checks. Empty checks/statuses and failure in both maps each returned None. A separate check generation zero probe retained identity at this helper. This differs from stale review generation and leaves check freshness for owner review. No production edits.
4. Exact result receipt and applicable approval precede registered target ancestry. The original pending, completion and replay assertions all ran.

## Architecture and remaining holds

Compared cascade/DESIGN.md shared authority, boss/DESIGN.md REQ/DEC-BOSS-CLOSEOUT-001 and watchdog/DESIGN.md restart ownership with architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 model.dsl and reviewed views/contract. cascade-boss-code binds cascade/review.py _apply_review_observations and cascade-watchdog-code binds cascade/watchdog/incident_postcheck.py _required_checks. Existing supervisor and team boundaries cover persistence and replay. Fixture setup adds no source symbol or DESIGN/C4 delta. Native navigation remains held at architecture-ready 240s before context-to-Code traversal, pinned opening and warm reuse.

Preserve [004 evidence](task_065_004_004/README.md) and [002 history](task_065_002_003_independent_verification.md). Each item remains held.

- Contention. Both profiled admissions exceeded the original 10s bound (15.281/15.286s). Ordinary retries leave isolated acknowledgement unresolved.
- UI. Recheck now timed out at both widths. Native input and response completion need verification.
- Provenance. Original lease and authenticated history incomplete.
- Live GitHub. No authorized publication and fresh source run evidenced.
- Human. Separate merge decision absent.
- Accepted CI. Distinct live accepted-SHA run absent.
- F1. Original queued late delivery linkage unresolved.
- F2. Retained normalized scope and current approval mismatch.
- F3. Authenticate original, normalized and leased tips together and separately establish current authority.
- F4. Second authorized repair after settled history lacks end-to-end evidence.
- F5. Live route and independent human decision outstanding.
- Recovery authorization. Require original review/action, actor, credential capability, exact branch pair, current heads, source-only grant, expiry and cleanup owner. Preserve Feature 001/002 identities and budgets. No reopen, duplicate dispatch or timeout adjustment.
