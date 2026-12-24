# Local verification receipts

## Immutable inputs

- `HEAD` d2339462d3f344e442d36ded8ddec412fda9c2fd
- `HEAD^{tree}` e8c0fd23cdd0ad5f4c411400b631babd349e8ec4
- `HEAD:cascade` fcb99cb11fbc872da9e1875e1555370c133b8a24
- `HEAD:tests` 163eaf339e1861b3ed00f8270cf696a0aca2d05a
- `6258ab3f4` 6258ab3f471ad27a9efcefdb02dfd1c031a540c9
- `bcfc7b451` bcfc7b451ee515395c6178fcf374d506599155bb
- `4722f9cd7` 4722f9cd705adde50c5f32e54286378be1976d05
- `6a3f9bada` 6a3f9badab9663aa810004066ea5ae2d350f6f0d
- `7ce3174e8` 7ce3174e8a239f6c1cbcdba27cf7bf45d08d2c44
- `32129659a` 32129659af40358fce0a22842c014e6aa22c29c9
- `0c363b65e` 0c363b65ede146f4408d0daaa18493780803355e
- `32aef8ea9` 32aef8ea96a8e78395fb884b6f8ccce6a204e6e0
- `bbe7081cd` bbe7081cd52f2cba009b801923f839e2947cead8
- `c6b55d705` c6b55d7055f263e88d971430b864a52a9142906f
- `c6b55d705^{tree}` 3a921dcc5a2e6d9bc5a35c71e0f0ead2b8565972
- `5be0bc588` 5be0bc588063d4fd1428566781e1356ac768a3f2
- `54332f7fc` 54332f7fc096af3ea1c9112a88933dbbc1d90719
- `9253fe1db` 9253fe1db343b0e8114b8ab0033aea34eea302fe

## Paired failures

Pre uses 6258ab3f4. Historical uses bcfc7b451. Reproduce from each detached checkout with Python 3.12.8 and python -m pytest -q tests/test_stacked_review_recovery.py tests/boss/test_completion_reconcile.py tests/boss/test_merge_targets.py. Historical and candidate used default traceback. Pre used --tb=short. Same host, default provider availability and plugin discovery.

| pytest node | Historical | Pre | Candidate | Earliest failed expectation |
|---|---|---|---|---|
| `tests/test_stacked_review_recovery.py::test_reconciled_stacked_review_completes_and_releases_dependent_once` | fail | fail | pass | dependent completion missing |
| `tests/test_stacked_review_recovery.py::test_stacked_merge_carried_by_accepted_parent_squash_is_finalized` | fail | fail | pass | parent squash rejected |
| `tests/boss/test_completion_reconcile.py::test_reconcile_pulled_epic_only_after_its_review_merges` | fail | fail | fail | Epic completion absent |
| `tests/boss/test_merge_targets.py::test_merged_epic_review_reconciles_without_second_review_and_preserves_operator_checkout` | fail | fail | fail | existing_child_work |
| `tests/boss/test_merge_targets.py::test_merged_review_state_without_landed_tip_waits_without_touching_operator` | fail | fail | fail | existing_child_work |
| `tests/boss/test_merge_targets.py::test_task_merge_lands_on_feature_branch_not_trunk` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_try_complete_feature_merges_feat_into_epic` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_synthesized_closeout_from_trunk_commits_on_feature_worktree` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_rollup_uses_live_feature_when_trunk_has_stale_backlog_copy` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_confirm_epic_complete_promotes_before_moving_doc` | fail | fail | fail | human confirmation returned false |
| `tests/boss/test_merge_targets.py::test_activated_epic_closes_through_real_git_promotion` | fail | fail | fail | existing_child_work |
| `tests/boss/test_merge_targets.py::test_epic_review_preparation_is_idempotent_and_preserves_other_epics_docs` | fail | fail | fail | existing_child_work |
| `tests/boss/test_merge_targets.py::test_ready_epic_auto_closes_with_runtime_comment_sidecar` | fail | fail | fail | existing_child_work |
| `tests/boss/test_merge_targets.py::test_epic_promotion_does_not_resolve_unrelated_conflicts` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_merge_feature_branch_missing_source_branch_fails` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_try_complete_feature_does_not_complete_when_feat_branch_missing` | fail | fail | fail | provider_preflight_blocked |
| `tests/boss/test_merge_targets.py::test_confirm_epic_complete_updates_trunk_pointer` | fail | fail | fail | existing_child_work |

The candidate additionally passed the new contention inventory case. Both stacked fixtures changed. The Boss test files stayed byte-identical. Reasons describe the first observed gate only.

## UI SHA-256

- skills/ui-design/SKILL.md dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3
- PRODUCT.md a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76
- cascade/war_room/UI-DESIGN.md 88fc9cd742986333e736c3f751411d8b3a8e188c7f07a679ce119eec01daab50
- cascade/war_room/static/war_room.css c3195a7774a857139064ee825e7a88be90d7d2a1daf7777b88a5cf67c71ebde1
- cascade/war_room/static/open_reviews_pane.js fc8cfdc996dcf52b03e7941becbd018ecceaeda52681b4704551bc356891dc9a
- cascade/war_room/static/operator_decision_ui.js d538e36b94061ba7974c7d1b6fb4bc0b5465e4c7396b774eed8f184805c6f98f
- cascade/war_room/static/war_room.js 0355e831879881341f4f540ab53e088575a3907bbce868d37d4ca1c7a4bec444
- cascade/war_room/static/epic_close_review_ui.js 0f8d0768812eefb58ef9f2bc96c6a855d172062eae0875972953a3442adc7c05

## Scripted route call durations

- 106.98s `tests/test_review_health.py::test_normalized_epic_conflict_routes_once[False-False]`
- 73.49s `tests/feature/test_repair.py::test_open_review_repair_mint_mcp_refuses_unproven_verifier`
- 45.85s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[bounded-bounded_semantic-authorized_conflict_paths]`
- 18.33s `tests/test_review_health.py::test_normalized_epic_conflict_routes_once[True-False]`
- 17.79s `tests/feature/test_publication_upgrade.py::test_legacy_single_pin_refuses_without_discarding_normalized_work`
- 16.41s `tests/test_review_health.py::test_normalized_epic_conflict_routes_once[False-True]`
- 9.69s `tests/test_review_health.py::test_gitlab_feature_conflict_admits_one_original_review_generation[True-False]`
- 5.34s `tests/test_review_rebase.py::test_exact_receipt_runtime_drift_refuses_publication`
- 3.76s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[equivalent-mechanical-equivalent_trees]`
- 3.68s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[ambiguous-bounded_semantic-conflict_scope_or_proof_requires_owner]`
- 3.17s `tests/test_review_health.py::test_gitlab_feature_conflict_admits_one_original_review_generation[False-False]`
- 3.00s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[substantial-substantial_task-independent_acceptance_required]`
- 2.82s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[approval-material_approval-approved_scope_change_required]`
- 2.54s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[clean-mechanical-clean_merge]`
- 1.85s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[unrelated-None-stale_source_head]`
- 1.56s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[stale_parent-None-parent_authority_changed]`
- 1.39s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[dirty-None-repair_checkout_dirty_or_unreadable]`
- 1.32s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[wrong_review-None-stale_review_evidence]`
- 1.23s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[approval_lost-None-feature_approval_changed]`
- 1.16s `tests/test_review_health.py::test_gitlab_feature_conflict_admits_one_original_review_generation[True-True]`
- 0.88s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[wrong_target-None-stale_review_evidence]`
- 0.87s `tests/feature/test_repair.py::test_registered_repair_classification_reserves_one_lane[missing_target-None-review_checkout_missing]`

Median and maximum seconds across 22 displayed calls 3.085 and 106.980. Setup and teardown excluded.

## Independent continuation call durations

- 26.04s `tests/feature/test_repair.py::test_open_review_repair_mint_mcp_refuses_unproven_verifier`
- 18.81s `tests/test_late_repair_convergence.py::test_completed_stacked_recovery_reserves_mandatory_repair_once`
- 14.08s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[blocking_comment]`
- 13.90s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[approval_changed]`
- 12.81s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[live_owner]`
- 10.76s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[dependency_refusal]`
- 9.63s `tests/watchdog/test_dispatch.py::test_task_boot_uses_the_feature_revision_admitted_at_dispatch[False]`
- 9.23s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[dirty_checkout]`
- 9.00s `tests/test_late_repair_convergence.py::test_completed_feature_repair_publishes_current_heads_and_integrates_once[open-refresh-https://forge.example/pulls/original-0]`
- 8.45s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[source_moved]`
- 8.42s `tests/test_late_repair_convergence.py::test_prepared_repair_refusals_are_typed_and_preserve_durable_state[target_moved]`
- 8.25s `tests/watchdog/test_dispatch.py::test_task_boot_uses_the_feature_revision_admitted_at_dispatch[True]`
- 8.20s `tests/test_late_repair_convergence.py::test_completed_feature_repair_publishes_current_heads_and_integrates_once[merged-follow_up-https://forge.example/pulls/repair-1]`
- 0.38s `tests/feature/test_repair.py::test_replay_is_idempotent_and_changed_approval_is_refused`
- 0.21s `tests/feature/test_repair.py::test_exact_repair_approval_accounts_only_for_introduction_marker`

Median and maximum seconds across 15 displayed calls 9.230 and 26.040.

## Static source and context identities

- `cascade/boss/DESIGN.md` 2b823fd129518f1a158aaa0ba50fdfd037beadd7
- `cascade/DESIGN.md` 386166355e5480cb79199303057cb1cb67c01bf7
- `cascade/watchdog/DESIGN.md` 4f7a601ee1dfeb82067794d19413bf2767a34060
- `cascade/feature/DESIGN.md` d76c5775794659d9799489fc317dd6e9c30dd038
- `cascade/war_room/DESIGN.md` 13bdb806b3c73cc5edcc4175fea549c4765dbfd4
- `cascade/review_validation.py` 7fb4d13fe431e510d2144c893399aa5dc5993598
- `cascade/review.py` 1cd4fbfc7494006d73fce1dfd38a0103611fbbb9
- `cascade/feature/repair.py` 5efc0a215192cc94b04e104aa81eebbfb4058520
- `cascade/feature/publication.py` d12880de0e7778cdfc896f4e1d6e7859710d6454
- `cascade/tracking.py` f4d06556fb7bcc7664f79eff2a0347571556b431
- `cascade/watchdog/incident_postcheck.py` 046e9f05db746888009eb44324eb824e86dc7a57
- `cascade/watchdog/audit_recovery.py` ac349c22be15203e71c5da3dfb31886c066976a2
- `cascade/war_room/serialize.py` 6e06a144fd682540f0d75f30d7546a967f2a2649
- `tests/test_review_health.py` 272cb430dfdb4782fe648073290cc1e6618134bb
- `tests/test_late_repair_convergence.py` 82c01f238ce521339463ae0c3d7335b60fc05dd6
- `tests/test_tracking_find.py` 1799e63ee984fd2e0a4d4b03728e1146a62a3e23
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl` afa1c2a50cce30641b4d06eeb6494d3bb6424bc2
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl` e1571faef4116aaf94f898afed1e65c71a87d614
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json` 3e1409aa05187c59fd9e75834df3d56621c4abe8
- `architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.dsl` 2a86af083fd44ed2dc1749ef5d9a46b430b3cf72

## UI expected pins and attachment identities

Expected values copied from skills/ui-design/SKILL.md. Package clearance and native engine checks remain pending.

`impeccable-source.tar.gz`   `58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73`  
  `impeccable` executable   `0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8`

- board-1280.png 84f0c13ca3f022bb63dc531441e6cf075e32d0b79fb5d79c28014af8e90d9af1
- board-390.png 7182e8d3a1bcd753d964c65c72ba1a328320329df31c712ee2842cbdaeec8219
- room-1280.png 6d6388a702b1f1f2eec6d5c8d0d196eb8f19283e4f1e71ddaa704c6b5dbfcf6c
- room-390.png 1d2cead8d47d5330090f88904ec4a72a7f6ddc540790bc6f381a939e62371f80
- cascade/war_room/static/war_room.js 0355e831879881341f4f540ab53e088575a3907bbce868d37d4ca1c7a4bec444
- tests/war_room/test_ui_render.py 0dfba121cec375b1cf3e75fe37da9883b5b2ec3f78ba330d1a9bd4ee2730ada3
- tests/war_room/test_operator_request_journey.py 6ce6800c77b77a20351233f5942f3c6e8c3f2902e9d18f8192899b363d9142f5
- tests/test_review_rebase.py a699e7d93dc0e4b184e1f593936df73f22465283178e96d73927190879388851
- tests/test_review_publication_safeguards.py 3685be3185c07bc530883bb24715276261e6564188bc7d7c9934bad7a394f378
- tests/feature/test_publication_upgrade.py a245c4b7ed7afb6009ade3b60bdd2444db4eebfcf99dc95f2a147530cfb4005e
- cascade/war_room/static/open_reviews_pane.js fc8cfdc996dcf52b03e7941becbd018ecceaeda52681b4704551bc356891dc9a
- tests/war_room/test_architecture_browsing_browser_journey.py caf97642a4b4c63aa32698484ec18958d67169b9673c758cd52948ecde03fab3
