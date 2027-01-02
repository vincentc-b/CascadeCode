systemLandscape "cascade-landscape" {
    include *
    autoLayout lr
}

systemContext cascade "cascade-context" {
    include *
    autoLayout lr
}

container cascade "cascade-containers" {
    include *
    autoLayout lr
}

component supervisor "cascade-supervisor-components" {
    include *
    autoLayout lr
}

// Focused implementation boundary; lifecycle and code diagrams are in the
// owning cascade/{epic,feature,task}/DESIGN.md documents.
component supervisor "cascade-team-components" {
    include board_component approval_component team_component epic_team feature_team task_team agent_component watchdog_component boss_component workspace_component repository
    autoLayout lr
}

custom "cascade-epic-code" {
    title "Epic team — Code"
    properties {
        "cascade.codeComponent" "element.component.epic-team"
    }
    include code_epic_owned_resolution code_epic_boot code_epic_graph code_epic_state code_epic_checkpoint code_epic_wiring code_epic_registry code_epic_mint_feature code_epic_guard code_epic_runtime code_epic_provider
    include code_epic_feature_body
    include code_epic_mint_plan
    include code_epic_architect_receipt
    include code_epic_return_snapshot code_epic_recover code_epic_supervise code_epic_message_team code_epic_require_feature_recipient code_epic_resolution_admit code_epic_review_repair_request code_epic_unexecuted_disposition code_epic_mismatch_route code_epic_prepare_checkout
    include code_epic_role_receives_input
    include code_epic_installation_approvals code_epic_dependency_resume
    include code_epic_setup_policy
    include code_epic_dependency_runner
    include code_epic_dependency_environment
    include code_epic_dependency_executor
    include code_epic_review_context code_epic_review_author code_epic_review_acquire code_epic_review_read code_epic_review_write code_epic_review_recapture code_epic_review_delta code_epic_review_projection code_epic_review_status code_epic_review_snapshot
    include code_epic_activate_owner
    include code_epic_readiness
    include code_epic_signoff code_epic_current_signoffs code_epic_canonical_plan_revision
    include code_epic_supersede_feature
    autoLayout lr
}

custom "cascade-feature-code" {
    title "Feature team — Code"
    properties {
        "cascade.codeComponent" "element.component.feature-team"
    }
    include code_feature_publication_authority
    include code_feature_mechanical_repair code_feature_start_bounded_resolution
    include code_feature_turn_events code_feature_first_role
    include code_feature_revise_task
    include code_feature_repair_scope code_feature_verifier_candidate code_feature_after_lead code_feature_open_scope code_feature_bounded_session
    include code_feature_receipt_write code_feature_receipt_read code_feature_revision code_feature_readiness code_feature_approval_eligibility
    include code_feature_scope_body code_feature_request_review code_feature_correction_pending code_feature_replacement_context code_feature_review_task code_feature_phase
    include code_feature_owned_resolution code_feature_boot code_feature_graph code_feature_state code_feature_checkpoint code_feature_wiring code_feature_registry code_feature_guard code_feature_runtime code_feature_provider
    include code_feature_mint code_feature_guarded_mint code_feature_recover code_feature_retry code_feature_mismatch_result code_feature_repair code_feature_open_review_repair code_feature_inspect_open_review_repair code_feature_retire_obsolete code_feature_unexecuted_disposition code_feature_latest_open_review_repair code_feature_reserve code_feature_repair_verify code_feature_delivery_pending
    include code_feature_dirty_target_status code_feature_task_projection
    include code_feature_mandatory_gates code_feature_refresh_repair_target code_feature_resume_repair code_feature_repair_classification code_feature_admit_resume code_feature_prepare_open_review
    include code_feature_supersede_task
    include code_feature_validate_feature_publication
    include code_feature_record_dispatch_attempt
    include code_feature_publication_retirements code_feature_completed_task_ids code_feature_checkpoint_proof code_feature_publication_tail code_feature_delivered_history code_feature_inherited_notes code_feature_adopt
    include code_feature_stack_evidence
    include code_feature_original_tip
    include code_feature_validate_skills
    include code_feature_reconcile_delivery code_feature_late_original_delivery
    include code_feature_bounded_delivery
    include code_feature_publication_receipt
    autoLayout lr
}

custom "cascade-task-code" {
    title "Task team — Code"
    properties {
        "cascade.codeComponent" "element.component.task-team"
    }
    include code_task_boot_skills code_task_playbooks code_task_retire_checkout
    include code_task_swe_role
    include code_task_assignment
    include code_task_boot code_task_graph code_task_state code_task_checkpoint code_task_wiring code_task_registry code_task_guard code_task_runtime code_task_provider
    include code_task_capture_recovery code_task_actions code_task_delivery_queue code_task_mismatch code_task_upstream_review_fence code_task_upstream_dependency code_task_leases code_task_execution_view code_task_journey_observation_setting code_task_stage_observation code_task_dispatch_observation code_task_tool_observations code_task_render_receipt code_task_reconcile_render code_task_reconcile_render_completion code_task_deliverable_history code_task_validation code_task_validation_identity code_task_validation_runtime code_task_validation_admission code_task_validation_settlement code_task_revalidation
    include code_task_generation code_task_observed_publication
    include code_task_budget_bind code_task_budget_read code_task_budget_extend code_task_budget_exhaust code_task_budget_reserve code_task_budget_settle
    include code_task_ack code_task_claim code_task_finalize code_task_action_checkpoint code_task_transition_receipt code_task_execution_start code_task_transition_notify code_task_executor_live_identity
    include code_task_dirty_target_wait
    include code_task_clean_target_rearm
    include code_task_mandatory_child
    include code_task_decision
    include code_task_resolution
    include code_task_operator_request code_task_current_operator_request
    include code_task_operator_answer
    include code_task_operator_read
    include code_task_load_playbooks
    include code_task_restore_runs code_task_refresh_playbooks
    include code_task_prompt_playbooks
    include code_task_repair_link
    include code_task_completed_repair_delivery code_task_resume_queued_merge
    include code_task_stack_evidence
    autoLayout lr
}

custom "cascade-teams-code" {
    title "Tier teams — Code"
    properties {
        "cascade.codeComponent" "element.component.teams"
    }
    include code_teams_dispatch code_teams_first_ready code_teams_combine_stack code_teams_review_target code_teams_unpublished_target code_teams_native_retarget
    include code_teams_retry_health code_teams_branch_retry code_teams_stacked_gap
    include code_teams_leased_source
    include code_teams_publication_reconcile
    include code_teams_resolution_ready
    include code_teams_epic code_teams_feature code_teams_task code_teams_skills code_teams_runtime code_teams_swe
    include code_teams_board_scan code_teams_history_proof code_teams_history_refusal code_teams_publication code_teams_publish_candidate code_teams_budget_reserve code_teams_validation_operation code_teams_validation_profile code_teams_validation_material code_teams_material_inspect code_teams_receipt_match code_teams_proof_bind code_teams_review_identity code_teams_validate_publish code_teams_validator
    include code_teams_owned_resolution code_teams_merge_preview code_teams_merge_material code_teams_owner_authority code_teams_registered_review_id
    include code_teams_review_checkouts code_teams_coordination_descendant code_teams_clean_review_pins
    include code_teams_candidate_materialize code_teams_candidate code_teams_candidate_refusal code_teams_candidate_validate code_teams_candidate_evidence code_teams_required_source_paths
    include code_teams_epic_check_receipt
    autoLayout lr
}

component war_room "cascade-war-room-components" {
    title "War Room — components"
    include *
    autoLayout lr
}

custom "cascade-diagram-review-code" {
    title "Diagram comparison — Code"
    properties {
        "cascade.codeComponent" "element.component.diagram-review"
    }
    include code_review_plan_sides code_review_brief code_review_pair code_review_c4_selection code_review_navigation code_review_svg code_review_preview code_review_documents code_review_document_body code_review_document_changes code_review_design
    include code_review_git_pair
    include code_review_selected_text code_review_lines code_review_cache code_review_selection code_review_authority code_review_inventory
    autoLayout lr
}

custom "cascade-comparison-render-code" {
    title "Combined comparison rendering — Code"
    properties {
        "cascade.codeComponent" "element.component.workspace"
    }
    include code_review_union code_review_batch code_review_repair code_review_layout code_review_scheduler code_review_renderer
    include code_workspace_store code_preview_fingerprint code_selected_svg
    include code_comparison_semantic_inventory
    autoLayout lr
}

component cli "cascade-cli-components" {
    include *
    autoLayout lr
}

custom "cascade-board-code" {
    title "Board — Code"
    properties {
        "cascade.codeComponent" "element.component.board"
    }
    include code_board_list code_board_index code_board_parse code_board_preferences code_board_render code_board_move code_board_validate code_board_physical_scan code_board_physical_identity
    include code_board_evidence
    include code_board_write code_board_cancel code_board_feedback code_board_disposition
    include code_board_read
    include code_board_dispatch_gate
    include code_board_supersession
    include code_board_supersession_read
    include code_board_supersession_outcome
    include code_board_canonical_lifecycle
    include code_board_cancellation_fence
    include code_board_review_replacement code_board_cancellation_closeout
    include code_board_retain_publication_cancellations
    autoLayout lr
}

custom "cascade-agent-code" {
    title "Agent runtime — Code"
    properties {
        "cascade.codeComponent" "element.component.agent"
    }
    include code_agent_planning code_agent_preflight code_agent_runner code_agent_turn code_agent_recovery code_agent_recovery_store
    include code_agent_result code_agent_receipt code_agent_provider_admit code_agent_provider_settle code_agent_provider_stage code_agent_scoped code_agent_dispatch code_agent_codex code_agent_process code_agent_report code_agent_cancel code_agent_register code_agent_events
    include code_agent_review_catalog code_agent_review_custom code_agent_owner_directive
    include code_agent_backlog_selection code_agent_apply_selection
    include code_agent_selection_change
    include code_agent_selection_recovery
    include code_agent_affected_tasks
    include code_agent_mandatory_owner
    autoLayout lr
}

custom "cascade-watchdog-code" {
    title "Watchdog — Code"
    properties {
        "cascade.codeComponent" "element.component.watchdog"
    }
    include code_watchdog_tick code_watchdog_dispatch code_watchdog_accepted_selection code_watchdog_dependencies_met code_watchdog_dependency_delivery_gate code_watchdog_stack_base code_watchdog_feature_relocations code_watchdog_feature_dispatch_gate code_watchdog_activate_epic code_watchdog_health code_watchdog_audit_lane code_watchdog_publish code_watchdog_progress_drain code_watchdog_progress_publish code_watchdog_milestone_record code_watchdog_milestone_upsert
    include code_watchdog_authority code_watchdog_revert code_watchdog_prune code_watchdog_repair_authority code_watchdog_recover code_watchdog_contract code_watchdog_budget_bind code_watchdog_incident_record code_watchdog_stage_receipt code_watchdog_transition_receipt code_watchdog_transition_notify code_watchdog_executor code_watchdog_capability code_watchdog_reservation code_watchdog_budget_reserve code_watchdog_budget_settle code_watchdog_claim code_watchdog_result code_watchdog_postcheck code_watchdog_repair_postcheck code_watchdog_original_acceptance code_watchdog_required_checks code_watchdog_verify code_watchdog_incident_projection
    include code_watchdog_local_features
    include code_watchdog_wake_selected_review code_watchdog_poll_reviews code_watchdog_due_reviews code_watchdog_review_interval code_watchdog_review_health code_watchdog_conflict_notice code_watchdog_actionable_review code_watchdog_epic_conflict code_watchdog_accepted_review code_watchdog_merged_outcome code_watchdog_review_token code_watchdog_review_snapshot code_watchdog_forge_pages code_watchdog_post_merge_ci code_watchdog_review_evidence_health code_watchdog_review_evidence_record code_watchdog_external_merge_observation code_watchdog_open_source_observation
    include code_watchdog_request_review_merge
    include code_watchdog_persist_merge_attempt
    include code_watchdog_conditional_merge_adapter
    include code_watchdog_submit_guarded_merge
    include code_watchdog_github_check_results code_watchdog_gitlab_evidence code_watchdog_check_state
    include code_watchdog_mandatory_request
    include code_watchdog_mandatory_type
    include code_watchdog_mandatory_route code_watchdog_epic_repair_current code_watchdog_idle_reminder
    include code_watchdog_epic_check_publication
    include code_watchdog_check_restoration
    include code_watchdog_fresh_failure
    include code_watchdog_effective_policy
    include code_watchdog_relocate
    include code_watchdog_team_delivery
    include code_watchdog_team_observe code_watchdog_epic_planning_observation code_watchdog_lifecycle_progress
    include code_watchdog_team_admit
    include code_watchdog_team_postcheck code_watchdog_approved_epic_planning
    include code_watchdog_team_turn code_watchdog_team_delivery_role
    include code_watchdog_feature_retirement_dispatch
    include code_watchdog_supersession_refusal
    include code_watchdog_effective_skills code_watchdog_planning_skill_root
    include code_watchdog_skill_paths code_watchdog_dispatch_task code_watchdog_task_planning_wait code_watchdog_repair_task_authority
    include code_watchdog_wait_event
    autoLayout lr
}

custom "cascade-boss-code" {
    title "Boss — Code"
    properties {
        "cascade.codeComponent" "element.component.boss"
    }
    include code_boss_trunk_preflight code_boss_publish_epic code_boss_merged_epic code_boss_epic_refresh code_boss_epic_snapshot_write code_boss_queue code_boss_order code_boss_dispatch_children code_boss_retry code_boss_merge code_boss_epic_promote code_boss_feature code_boss_epic
    include code_boss_evidence code_boss_retire code_boss_review code_boss_review_route code_boss_exact_result code_boss_accepted_identity code_boss_open_review_identity code_boss_apply_observations code_boss_closed_target code_boss_reconcile code_boss_lock code_boss_obligation code_boss_repair_postcheck_gate code_boss_delivery_view code_boss_delivery_execution_predicate code_boss_publication_pending
    include code_boss_completion_delta code_boss_candidate_view code_boss_feature_handoff
    include code_boss_stacked_target
    include code_boss_observe_review_state code_boss_review_generation code_boss_review_pending code_boss_accept_generation code_boss_scoped_candidate code_boss_child_repair_gate
    include code_boss_lifecycle_source_equivalence code_boss_registered_stack_advance
    include code_boss_finalize_merged_review code_boss_stack_completion_matches
    include code_boss_epic_child_gate
    include code_boss_cancelled_feature_proof
    include code_boss_feature_child_gate
    include code_boss_review_replacement_proof
    include code_boss_epic_review_children code_boss_epic_tracking_pin
    include code_boss_poll_feature_reviews code_boss_task_publication_recorded code_boss_publication_checkpoint_matches
    include code_boss_finish_epic code_boss_finish_retirement code_boss_emit_epic code_boss_close_result code_boss_closed_cleanup
    include code_boss_task_handoff
    include code_boss_completion_sweep code_boss_stacked_acceptance code_boss_emit_completion code_boss_release code_boss_merged_route
    autoLayout lr
}

custom "cascade-collaboration-code" {
    title "Comments and amendments — Code"
    properties {
        "cascade.codeComponent" "element.component.collaboration"
    }
    include code_collaboration_preserve code_collaboration_comment code_collaboration_route code_collaboration_gate code_collaboration_propose code_collaboration_sidecar code_collaboration_resolve
    autoLayout lr
}

custom "cascade-war-room-http-code" {
    title "War Room HTTP and local operator actions — Code"
    properties {
        "cascade.codeComponent" "element.component.war-room-http"
    }
    include code_preview_dispatch code_http_plan_resource code_http_approve_feature code_http_serve code_http_handler code_http_brief_template code_http_brief_load code_http_brief_validate code_http_activation_inventory code_http_operator code_http_bootstrap code_http_audit code_http_attention code_http_review_get code_http_review_repair code_http_health code_http_health_projection code_http_attempt_evidence code_http_design code_http_review_resume
    include code_http_dependency_ping
    include code_http_json_response
    include code_http_dependency_approval code_http_post_dispatch
    include code_http_handle_post_review_merge
    include code_http_review_recheck
    include code_http_team_recheck
    include code_http_operator_request code_http_operator_answer
    autoLayout lr
}

custom "cascade-architecture-browser-code" {
    title "Architecture browser — Code"
    properties {
        "cascade.codeComponent" "element.component.architecture-browser"
    }
    include code_preview_projection code_browse_controller code_browse_snapshot code_browse_projection code_browse_resource
    include code_browse_snapshot_load code_browse_target_detail code_browse_document_open
    autoLayout lr
}

custom "cascade-dashboard-code" {
    title "Dashboard and audit reads — Code"
    properties {
        "cascade.codeComponent" "element.component.dashboard"
    }
    include code_dashboard_feature_approve code_dashboard_feature_readiness code_dashboard_feature_readiness_ui code_dashboard_feature_action_state code_dashboard_router code_dashboard_render code_dashboard_supervisor_banner code_dashboard_health_poll code_dashboard_audit code_dashboard_reader code_dashboard_open_reviews code_dashboard_board_columns code_dashboard_review_projection code_dashboard_epic_recovery code_dashboard_delivery_projection code_dashboard_epic_delivery_projection code_dashboard_review_ui code_dashboard_epic_delivery_ui code_dashboard_progress_ui code_dashboard_chat_compose code_dashboard_transcript_ui
    include code_dashboard_lifecycle_ui code_dashboard_attempt_timing code_dashboard_attempt_evidence_load code_dashboard_attempt_evidence_render code_dashboard_cohort code_dashboard_board_refresh code_dashboard_plan_approval code_dashboard_feature_plan_approval code_dashboard_post code_dashboard_review_activity code_dashboard_task_status code_dashboard_card code_dashboard_review_controls
    include code_dashboard_changes code_dashboard_stream code_dashboard_notify code_dashboard_revision code_dashboard_close_worker
    include code_dashboard_bootstrap code_dashboard_scope_query code_dashboard_board_poll code_dashboard_board_gate code_dashboard_board_response code_dashboard_epic_snapshots
    include code_dashboard_payload code_dashboard_attempt_projection code_dashboard_cohort_projection code_dashboard_attempt_detail
    include code_dashboard_lock_budget
    include code_dashboard_recovery code_dashboard_incidents code_dashboard_progress_contract code_dashboard_chat_get code_dashboard_transcript_get code_dashboard_chat_page code_dashboard_chat_read code_dashboard_chat_detail code_dashboard_chat_publish code_dashboard_chat_append code_dashboard_chat_fence code_dashboard_chat_source_fence code_dashboard_chat_index code_dashboard_chat_existing_index code_dashboard_chat_rewrite code_dashboard_chat_move code_dashboard_chat_resume_move code_dashboard_recovery_milestone code_dashboard_transcript code_dashboard_backfill
    include code_dashboard_dependency_retry
    include code_dashboard_review_serialization code_dashboard_review_panel code_dashboard_review_packages code_dashboard_review_actions code_dashboard_review_visibility
    include code_dashboard_periodic_check
    include code_dashboard_periodic_ui
    include code_dashboard_team_checks
    include code_dashboard_team_projection code_dashboard_operator_verification
    include code_dashboard_trunk_inspection
    include code_dashboard_review_obligation code_dashboard_review_detail
    include code_dashboard_team_check_ui
    include code_dashboard_work_delivery code_dashboard_operator_request_summaries code_dashboard_operator_card code_dashboard_operator_detail code_dashboard_operator_form
    include code_dashboard_checkout_decision
    include code_dashboard_cancellation
    include code_dashboard_cancellation_ui
    include code_dashboard_plan_state code_dashboard_content code_dashboard_board_load_success code_dashboard_board_refresh_host code_dashboard_plan_dependency_mount code_dashboard_dependency_settle code_dashboard_dependency_reconcile code_dashboard_dependency_read code_dashboard_dependency_retire code_dashboard_plan_readiness_update code_dashboard_document_read code_dashboard_document_serialize
    include code_dashboard_envelope
    include code_dashboard_active_scope
    include code_dashboard_board_load_failure code_dashboard_plan_bootstrap code_dashboard_provider_dialog code_dashboard_provider_state code_dashboard_dependency_feedback
    include code_dashboard_plan_resources
    include code_dashboard_plan_read
    include code_dashboard_plan_brief
    include code_dashboard_plan_tabs code_dashboard_design
    include code_dashboard_plan_comments
    autoLayout lr
}

custom "cascade-workspace-commands-code" {
    title "Workspace commands — Code"
    properties {
        "cascade.codeComponent" "element.component.workspace-commands"
    }
    include code_cli_main code_cli_up code_cli_worker
    include code_cli_launcher code_cli_drain code_cli_status code_cli_protocol_offer code_cli_protocol_build code_cli_protocol_compatibility code_cli_descriptor_parser code_cli_readiness_parser
    include code_cli_runtime_authority code_cli_loaded_runtime code_cli_validate_runtime code_cli_host_verify_runtime code_cli_current_runtime
    include code_cli_prepared_candidate code_cli_prepare_candidate code_cli_recheck_candidate code_cli_package_receipt code_cli_transition_writer code_cli_transition_request code_cli_transition_resume code_cli_transition_recovery code_cli_transition_projection code_cli_transition_control code_cli_launcher_activation code_cli_worker_activation code_cli_full_pair_activation code_cli_full_pair_adoption code_cli_full_pair_completion code_cli_successor_status code_cli_refresh_process_observation code_cli_retained_observer code_cli_observe_pair code_cli_observe_worker_activation
    include code_cli_admission_request code_cli_admission_ack code_cli_admission_parser code_cli_admission_gate
    include code_cli_cancellation
    autoLayout lr
}

component delivery_tests "cascade-delivery-components" {
    include *
    autoLayout lr
}

custom "cascade-delivery-code" {
    title "Scripted Feature delivery — Code"
    properties {
        "cascade.codeComponent" "element.component.delivery-scenario"
    }
    include code_delivery_recheck code_delivery_feature_recovery code_delivery_capture code_delivery_browser code_delivery_test code_delivery_fixture code_delivery_http code_delivery_swe code_delivery_review code_delivery_forge
    autoLayout lr
}

custom "cascade-diagnostics-code" {
    title "Repository diagnostics — Code"
    properties {
        "cascade.codeComponent" "element.component.diagnostics"
    }
    include code_probe_command code_probe_workspace code_probe_lifecycle
    autoLayout lr
}

custom "cascade-workspace-code" {
    title "Workspace — Code"
    properties {
        "cascade.codeComponent" "element.component.workspace"
    }
    include code_workspace_stack
    include code_workspace_same_delivery_commit
    include code_workspace_trunk_inspection code_workspace_inspect_trunk code_workspace_verified_trunk code_workspace_closeout_history code_workspace_operator_sync code_workspace_operator_sync_result code_workspace_fast_forward code_workspace_ownership code_workspace_store code_preview_fingerprint code_selected_svg code_workspace_closure code_workspace_publish code_review_union code_review_layout code_review_scheduler code_review_renderer code_workspace_pinned_trunk
    include code_workspace_stack_objects code_workspace_epic_advance code_workspace_resolve code_workspace_doc_owner code_workspace_mutation_owner code_workspace_history_repair code_workspace_board code_workspace_select code_workspace_registry code_workspace_create code_workspace_checkout_history code_workspace_remote_base code_workspace_resume_epic code_workspace_persist code_workspace_descendant_proof code_workspace_retire code_workspace_epic_branches code_workspace_cleanup_registry code_workspace_owner_lifecycle code_workspace_branch_update code_workspace_live_epic code_workspace_swe_session code_workspace_preflight code_workspace_lifecycle_merge
    include code_workspace_authoring_owner
    include code_workspace_checkout_refusal
    include code_workspace_handoffs
    include code_workspace_dependency_planning code_workspace_invoke code_workspace_owner_live code_workspace_queue_kickoff code_workspace_kickoff_live code_workspace_live_begin code_workspace_live_refresh
    include code_workspace_delivery code_workspace_resume code_workspace_schedule code_workspace_delivery_locked code_workspace_retained_feature
    include code_workspace_inflight_turn
    include code_workspace_queue_ahead code_workspace_retained_features
    include code_workspace_mandatory_queue_refresh
    include code_workspace_operator_owner
    include code_workspace_review_store code_workspace_current_blob code_workspace_planning_architecture code_workspace_epic_approval_transition
    include code_workspace_review_lookup
    include code_workspace_team_filter
    include code_workspace_reconciliation_receipt
    include code_workspace_receipt_store code_workspace_record_receipt code_workspace_historical_receipts code_workspace_receipt_context code_workspace_receipt_browse
    include code_workspace_design_path code_workspace_fetch_target
    include code_workspace_plan_tools code_workspace_project_tools
    include code_workspace_ui_audit_main code_workspace_ui_audit_run code_workspace_ui_audit_select code_workspace_ui_audit_bounded
    include code_workspace_visual_context code_workspace_visual_stage code_workspace_visual_resolve code_workspace_visual_destination code_workspace_visual_stage_fn code_workspace_visual_error
    include code_workspace_checkout_capture code_workspace_checkout_reconstruct code_workspace_checkout_reopen code_workspace_checkout_rehearse
    include code_workspace_operator_publish
    include code_workspace_operator_submit code_workspace_operator_reconcile
    include code_workspace_operator_replay
    include code_workspace_operator_turn
    include code_workspace_checkout_reconcile
    include code_workspace_checkout_apply
    include code_workspace_checkout_decision code_workspace_checkout_answer_fence code_workspace_checkout_answer_replay code_workspace_checkout_gate_receipt
    include code_workspace_physical_closeout_board
    autoLayout lr
}

custom "cascade-approval-code" {
    title "Approval authority — Code"
    properties {
        "cascade.codeComponent" "element.component.approval"
    }
    include code_approval_epic_delivery
    include code_approval_feature code_approval_epic code_approval_dependencies code_approval_eligibility code_approval_policy code_approval_strict code_approval_review code_approval_save code_approval_reconcile code_approval_result code_approval_state
    autoLayout lr
}
