# Guarantees

Each guarantee is a sentence a test can prove. `scripts/check_guarantees.py` fails CI when a
guarantee has no test, when a named test does not exist, or when a `Planned` or `Not tested` line
names a debt row that is not in [debt.md](debt.md).
Format: `- Test: path::test_name`, `- Planned: what (D<n>)` or `- Not tested: what (D<n>)`.

## G1. Uninstall removes only what install added

- Test: tests/test_install.py::test_install_and_uninstall_restore_state
- Test: tests/test_install.py::test_foreign_skill_folder_is_never_replaced
- Test: tests/test_install.py::test_preexisting_link_is_not_owned
- Test: tests/test_install_roles.py::test_foreign_role_agent_is_never_replaced
- Test: tests/test_install_roles.py::test_role_agent_replaced_by_the_user_survives_reinstall
- Test: tests/test_install_roles.py::test_broken_role_briefs_warn_and_keep_the_manifest
- Test: tests/test_install.py::test_project_uninstall_keeps_user_scope_mcp
- Test: tests/test_install.py::test_instructions_block_is_added_refreshed_and_removed
- Test: tests/test_install.py::test_no_instructions_flag_and_codex_override_warning
- Test: tests/test_install.py::test_opencode_gets_the_block_and_never_hides_the_persons_claude_rules
- Test: tests/test_config_files.py::test_backup_never_overwrites_a_different_backup
- Test: tests/test_install.py::test_edited_copy_survives_uninstall_and_reinstall
- Test: tests/test_install.py::test_copy_without_hash_is_compared_with_its_source
- Test: tests/test_install.py::test_copy_fallback_and_empty_folder_edit_are_kept
- Test: tests/test_install.py::test_owned_skill_replaced_by_a_file_is_not_reported_refreshed
- Test: tests/test_install.py::test_a_skill_removed_from_the_source_leaves_the_agents
- Test: tests/test_install.py::test_an_edited_copy_or_foreign_link_of_a_removed_skill_stays

## G2. Every command answers with one JSON envelope and a documented exit code

- Test: tests/test_envelope.py::test_ok_envelope_has_exactly_the_contract_keys
- Test: tests/test_envelope.py::test_errors_map_to_exit_codes
- Test: tests/test_envelope.py::test_cli_bad_input_exit_code
- Test: tests/test_engines.py::test_missing_engine_binary_is_exit_3
- Test: tests/test_forjia_engine.py::test_a_game_that_says_nothing_is_a_failure
- Test: tests/test_forjia_engine.py::test_no_graphics_driver_is_a_missing_tool
- Test: tests/test_engines.py::test_godot_logs_without_project_is_bad_input
- Test: tests/test_install.py::test_damaged_manifest_is_bad_input

## G3. A dry run writes, launches and opens nothing

- Test: tests/test_project.py::test_init_dry_run_writes_nothing
- Test: tests/test_install.py::test_copy_mode_and_dry_run
- Test: tests/test_install_roles.py::test_role_agents_dry_run_writes_nothing
- Test: tests/test_engines.py::test_dry_run_does_not_launch
- Test: tests/test_forjia_engine.py::test_dry_run_changes_and_compiles_nothing
- Test: tests/test_lean.py::test_shot_reduce_dry_run_writes_nothing
- Test: tests/test_lean.py::test_map_dry_run_writes_nothing
- Test: tests/test_lean.py::test_tokens_estimate_and_dry_run
- Test: tests/test_play.py::test_run_dry_run_hides_the_token_and_launches_nothing
- Test: tests/test_play.py::test_run_dry_run_opens_no_socket
- Test: tests/test_play.py::test_bridge_install_never_overwrites

## G4. Creating an engine project never overwrites existing files

- Test: tests/test_engines.py::test_project_create_uses_name_not_current_folder
- Test: tests/test_engines.py::test_godot_create_keeps_existing_files
- Test: tests/test_threejs.py::test_template_keeps_existing_files
- Test: tests/test_threejs.py::test_create_refuses_a_folder_with_package_json
- Test: tests/test_forjia_engine.py::test_create_keeps_existing_files
- Test: tests/test_forjia_engine.py::test_create_refuses_a_folder_with_a_manifest

## G5. The MCP server runs no code the user did not ship

- Test: tests/test_proc_and_mcp_safety.py::test_child_does_not_read_our_stdin
- Test: tests/test_proc_and_mcp_safety.py::test_mcp_blender_runs_only_trusted_scripts
- Test: tests/test_mcp.py::test_server_exposes_the_small_tool_set

## G6. Skill files can be read only inside their skill folder

- Test: tests/test_skills.py::test_list_and_read_are_confined

## G7. Every skill meets the authoring standard and is in the catalog

- Test: tests/test_skills.py::test_errors_and_warnings
- Test: tests/test_skills.py::test_valid_skill_passes
- Test: tests/test_skills.py::test_decision_points_need_a_table_that_names_decision_cards
- Test: tests/test_scripts.py::test_catalog_check_finds_missing_and_unknown

## G8. A one-shot plan runs every phase to release for every scope, without a stop

- Test: tests/skills/test_game_orchestrator.py::test_every_brief_plans_every_phase_with_real_skills
- Test: tests/skills/test_game_orchestrator.py::test_scope_grows_tasks_not_stops
- Test: tests/skills/test_game_orchestrator.py::test_a_whole_run_reaches_release_without_a_stop
- Test: tests/skills/test_game_orchestrator.py::test_review_rounds_end_in_failed_and_block_dependents
- Test: tests/skills/test_game_orchestrator.py::test_replacement_tasks_hold_back_the_dependents
- Test: tests/skills/test_game_orchestrator.py::test_human_task_is_handed_off_after_preparation
- Not tested: an end-to-end run with a model building a real game (D13)

## G9. Tasks that run in parallel never own the same files

- Test: tests/skills/test_game_orchestrator.py::test_batches_never_share_owned_paths
- Test: tests/skills/test_game_orchestrator.py::test_ownerless_task_runs_alone
- Test: tests/skills/test_plan_refusals.py::test_owned_paths_are_normalised_and_checked

## G10. A one-shot run asks nothing after the kickoff, and every skill says so

- Test: tests/skills/test_decision_cards_scripts.py::test_one_shot_run_asks_nothing_after_the_kickoff
- Test: tests/test_skills.py::test_decision_points_need_a_table_that_names_decision_cards
- Test: tests/test_agents.py::test_every_agent_has_valid_frontmatter_and_never_asks
- Test: tests/test_agents.py::test_agents_match_the_role_briefs

## G11. A fun gate passed by bots is never reported as passed by people

- Test: tests/skills/test_find_the_fun_bot_mode.py::test_bot_example_passes_and_warns_about_people
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_bot_pass_needs_the_reviewer
- Test: tests/skills/test_game_orchestrator.py::test_a_whole_run_reaches_release_without_a_stop
- Not tested: whether bot measures predict what people find fun (D14)

## G12. A one-shot run cannot start without the person's soul, and generic work is caught

- Test: tests/skills/test_plan_refusals.py::test_brief_without_a_soul_is_refused
- Test: tests/skills/test_plan_contents.py::test_every_plan_guards_the_soul
- Test: tests/skills/test_game_soul_check_soul.py::test_choice_on_the_obvious_list_fails
- Test: tests/skills/test_game_soul_check_soul.py::test_text_scan_finds_cliches_and_respects_the_bible
- Test: tests/skills/test_game_soul_check_soul.py::test_lookalike_fails_the_screenshot_test
- Not tested: whether the guardian's verdicts match what people find generic (D17)

## G13. A one-shot game's levels follow one progression, and the bot gate measures depth

- Test: tests/skills/test_plan_contents.py::test_designs_live_where_their_skills_write_them
- Test: tests/skills/test_level_design_check_progression.py::test_one_new_mechanic_per_level_taught_before_use
- Test: tests/skills/test_level_design_check_progression.py::test_core_mechanics_must_each_get_a_level
- Test: tests/skills/test_level_design_check_progression.py::test_difficulty_rises_in_waves
- Test: tests/skills/test_level_design_check_level.py::test_bot_log_finds_spikes_stuck_rooms_and_trivial_peaks
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_bot_pass_needs_the_depth_measures
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_summarizer_measures_depth_by_policy
- Not tested: whether bot measures predict what people find fun (D14)

## G14. A one-shot run keeps its workers busy on the critical path

- Test: tests/skills/test_game_orchestrator.py::test_reviews_free_their_slot_but_keep_their_paths
- Test: tests/skills/test_game_orchestrator.py::test_longest_chain_starts_first
- Test: tests/skills/test_game_orchestrator.py::test_check_reports_the_critical_path
- Test: tests/skills/test_game_orchestrator.py::test_systems_build_alongside_production
- Test: tests/test_agents.py::test_every_agent_runs_on_the_model_its_role_needs
- Test: tests/test_agents.py::test_missing_model_row_is_refused
- Not tested: the wall-clock time of a real run with a model (D13)

## G15. Every tool in the setup list runs without a window or a person

- Test: tests/test_env_setup.py::test_every_tool_runs_without_a_window_or_a_person
- Test: tests/test_setup_fetch.py::test_archive_entries_cannot_leave_their_folder
- Test: tests/skills/test_skill_free_assets.py::test_only_cc0_results_reach_the_ledger
- Test: tests/skills/test_skill_free_assets.py::test_freesound_without_key_says_so
- Test: tests/skills/test_skill_art_2d_pixel_sprite.py::test_frames_and_sheet_are_written
- Test: tests/skills/test_skill_music_production_midi.py::test_song_becomes_a_valid_midi_file
- Not tested: live downloads and asset APIs (D18); Blender painting and FluidSynth renders (D19)

## G16. A one-shot game has music in every state, sound for every event, and one style

- Test: tests/skills/test_plan_contents.py::test_every_plan_makes_music_and_sound_and_proves_them_in_game
- Test: tests/skills/test_plan_contents.py::test_essential_tasks_are_replaced_never_cut
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_complete_map_passes_and_holes_are_named
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_files_must_exist_be_audible_and_long_enough
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_silent_states_gaps_wrong_cues_and_unheard_sounds_fail
- Test: tests/skills/test_skill_music_production_midi.py::test_missing_fluidsynth_still_renders_music_that_loops
- Test: tests/skills/test_game_soul_check_soul.py::test_bible_needs_one_score_and_cohesion_rules
- Test: tests/skills/test_game_soul_check_soul.py::test_cohesion_review_finds_outliers_gaps_and_unjudged_levels
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_compressed_files_are_measured_too_and_named_when_nothing_can
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_the_takes_of_one_event_are_declared_checked_and_heard
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_every_state_the_completion_contract_names_is_in_the_map
- Test: tests/skills/test_skill_music_production_midi.py::test_a_fluidsynth_loop_wraps_its_tail_like_the_built_in_one
- Test: tests/skills/test_skill_music_production_midi.py::test_no_two_general_midi_programs_sound_the_same
- Not tested: whether the music is good or the cohesion verdicts match what people hear and see (D21)

## G17. Every 3D asset is game-ready and drawn from the bible

- Test: tests/test_asset_gates.py::test_lods_are_required_above_the_minimum
- Test: tests/test_asset_gates.py::test_small_meshes_collision_and_godot_need_no_lods
- Test: tests/test_asset_gates.py::test_default_triangle_budget_by_scope_and_override
- Test: tests/test_asset_gates.py::test_too_many_materials_and_degenerate_geometry
- Test: tests/test_asset_gates.py::test_texel_density_too_high_or_off_target
- Test: tests/test_asset_gates.py::test_web_glb_must_be_compressed
- Test: tests/test_asset_gates.py::test_export_web_command_keeps_names
- Test: tests/test_asset_gates.py::test_quantized_glb_reads_true_size_without_scale_warning
- Test: tests/test_asset_gates.py::test_shading_of_a_palette_colour_counts_but_another_hue_does_not
- Test: tests/test_asset_gates.py::test_palette_gate_on_images
- Not tested: `palette_atlas.py` and the new `mesh_report.py` fields in CI, which has no Blender; both were run by hand with the bpy 5.0.1 module (D22)

## G18. `forjia install` gives Claude Code, OpenCode, Codex and Gemini CLI the role subagents of a one-shot run, for the chosen token budget

- Test: tests/test_install_roles.py::test_opencode_gets_the_role_agents_as_subagents
- Test: tests/test_install_roles.py::test_claude_code_install_matches_the_plugin_agents
- Test: tests/test_install_roles.py::test_source_without_role_briefs_warns
- Test: tests/test_install_roles.py::test_fast_model_must_name_a_provider
- Test: tests/test_install_roles.py::test_strong_model_must_name_a_provider
- Test: tests/test_install_roles.py::test_codex_and_gemini_get_role_agents_for_the_chosen_budget
- Test: tests/test_install_roles.py::test_max_budget_effort_is_capped_for_codex
- Test: tests/test_install_roles.py::test_model_flag_needs_host_and_tier
- Test: tests/test_agents.py::test_bad_model_cell_is_refused
- Test: tests/skills/test_game_orchestrator.py::test_token_budget_sets_models_rounds_and_escalation
- Test: tests/skills/test_plan_refusals.py::test_brief_without_budget_runs_balanced_and_a_bad_budget_is_refused
- Test: tests/test_agents.py::test_every_agent_runs_on_the_model_its_role_needs
- Test: tests/test_agents.py::test_orchestrator_dispatches_to_subagents_in_every_host
- Not tested: a model in OpenCode, Codex or Gemini CLI starting the subagents in parallel during a real run; Antigravity, Cursor and Copilot get general subagents (D15); the model ids per tier go stale (D27)

## G19. A game is designed for each device it ships on, and every screen is proved at every resolution

- Test: tests/skills/test_plan_refusals.py::test_brief_without_a_device_design_is_refused
- Test: tests/skills/test_plan_contents.py::test_every_plan_designs_for_each_device_and_proves_every_screen
- Test: tests/skills/test_platform_profile_check_platform.py::test_mobile_rules_refuse_a_pc_design
- Test: tests/skills/test_platform_profile_check_platform.py::test_mobile_copy_of_pc_is_refused
- Test: tests/skills/test_platform_profile_check_platform.py::test_touch_bindings_and_mechanics_must_be_designed_for_touch
- Test: tests/skills/test_platform_profile_check_platform.py::test_ui_dumps_pass_and_cover_every_planned_screen_and_resolution
- Test: tests/skills/test_platform_profile_check_platform.py::test_pc_rules_and_missing_axes
- Test: tests/skills/test_platform_profile_check_platform.py::test_ui_dump_finds_small_close_unsafe_and_unreadable
- Test: tests/skills/test_platform_profile_check_platform.py::test_captures_need_every_screen_at_every_resolution_and_true_size
- Test: tests/test_project.py::test_device_profiles_are_checked
- Not tested: consoles and TVs, and a real phone in CI; UI painted inside a canvas, and Unity and Unreal, need a script of the game (D24)

## G20. A phased run asks only at its phase stops, and a trial grows into the full game without rework

- Test: tests/skills/test_plan_modes.py::test_one_shot_plans_have_no_phase_stops
- Test: tests/skills/test_plan_modes.py::test_phased_run_stops_after_key_phases_and_waits_for_the_answers
- Test: tests/skills/test_plan_modes.py::test_stop_without_questions_breaks_the_plan
- Test: tests/skills/test_plan_modes.py::test_trial_designs_the_whole_game_but_builds_a_few_levels
- Test: tests/skills/test_plan_modes.py::test_extend_grows_a_finished_trial_without_redoing_it
- Test: tests/skills/test_plan_refusals.py::test_mode_and_reach_are_checked
- Test: tests/skills/test_plan_modes.py::test_extend_needs_a_trial
- Test: tests/skills/test_plan_modes.py::test_extend_keeps_a_replaced_level_and_a_cut_task
- Test: tests/skills/test_decision_cards_scripts.py::test_one_shot_run_asks_nothing_after_the_kickoff
- Not tested: whether the levels a model builds after `extend` fit the trial's look and feel; the guardian and the soul review judge that in a real run (D13)

## G21. Every art task follows one style family, and a capture that drifts from it is caught

- Test: tests/skills/test_plan_refusals.py::test_brief_without_a_fitting_style_family_is_refused
- Test: tests/skills/test_plan_contents.py::test_every_art_task_follows_the_style_profile
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_every_profile_is_complete
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_smoothed_pixel_art_fails_the_grid
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_washed_out_cartoon_fails_saturation
- Test: tests/skills/test_skill_gamedev_start.py::test_realistic_style_leans_to_unreal_at_aa_on_strong_windows
- Test: tests/skills/test_skill_gamedev_start.py::test_realistic_style_never_overrides_weak_hardware
- Not tested: shapes, outlines, light bands and taste; the capture check measures colour, saturation, value spread and the pixel grid only (D25)

## G22. A token-saving summary never hides a failure, and its full detail is one flag away

- Test: tests/test_lean.py::test_log_digest_groups_repeats_and_keeps_context
- Test: tests/test_lean.py::test_tests_digest_reads_junit_nunit_and_unreal
- Test: tests/test_lean.py::test_tests_digest_zero_tests_and_dtd_are_refused
- Test: tests/test_lean.py::test_shot_reduce_skips_unchanged_and_flags_flat
- Test: tests/test_lean.py::test_cache_run_reuses_a_pass_and_never_caches_a_failure
- Test: tests/test_lean.py::test_map_indexes_symbols_refreshes_only_changes_and_finds
- Test: tests/test_lean.py::test_tokens_meter_compares_phases_with_the_budget
- Not tested: that the allowances per budget fit real runs, and that hosts report usage the same way; the allowances are starting points (D30)

## G23. A level counts as finishable only when the bot finished it from its start, through the controls, without cheats or engine errors

- Test: tests/test_play.py::test_route_problems
- Test: tests/test_play.py::test_scripted_route_wins_and_logs_the_bot_run_format
- Test: tests/test_play.py::test_rotated_controls_are_learned_by_calibration
- Test: tests/test_play.py::test_a_wall_makes_the_bot_stuck_with_the_failed_step
- Test: tests/test_play.py::test_explore_reports_unreachable_when_the_goal_needs_them
- Test: tests/test_play.py::test_cheats_never_pass
- Test: tests/test_play.py::test_death_loses_and_timeout_times_out
- Test: tests/test_play.py::test_a_wrong_token_is_refused
- Test: tests/test_play.py::test_check_needs_every_level_from_its_start
- Test: tests/test_play.py::test_check_refuses_cheats_and_engine_errors
- Test: tests/test_play.py::test_godot_bot_finishes_the_fixture_level
- Test: tests/test_play_web.py::test_web_bot_finishes_a_browser_level
- Not tested: in CI, the Unity and Unreal bridges against a real editor or player build (D31)

## G24. A visual review fails until every capture has a verdict on pose, proportions, lighting, style, world and effects, and every failure says where

- Test: tests/test_visual_review.py::test_visual_review_measures_against_concept_and_keeps_verdicts
- Test: tests/test_visual_review.py::test_an_empty_place_or_a_game_without_effects_cannot_pass_in_silence
- Test: tests/test_visual_review.py::test_the_author_of_the_art_never_scores_it
- Test: tests/skills/test_plan_fits_together.py::test_a_visual_review_waits_for_a_judge_who_is_not_the_author
- Not tested: whether the reviewer's eye is right; the measures are proxies and the verdict is an agent's (D32)

## G25. An unattended run resumes from its plan after any interruption, and computer use only replaces steps that have no command line

- Test: tests/test_lean.py::test_supervise_restarts_until_the_plan_is_complete
- Test: tests/test_lean.py::test_supervise_stops_when_sessions_make_no_progress
- Test: tests/test_lean.py::test_supervise_dry_run_lock_and_prompt_placeholder
- Test: tests/skills/test_game_orchestrator.py::test_report_sums_tokens_per_phase_and_status_lists_finished_phases
- Test: tests/test_engines.py::test_manual_steps_become_computer_use_when_game_yaml_allows_it
- Not tested: a real agent restarted by `forjia supervise`, and an agent following the computer-use rules on a real screen (D33)

## G26. A 3D game never ships an engine primitive as a character or a key object

- Test: tests/skills/test_plan_contents.py::test_3d_plans_refuse_engine_primitives_for_models
- Test: tests/skills/test_skill_model_sourcing.py::test_every_kind_is_a_game_ready_gltf
- Test: tests/skills/test_skill_model_sourcing.py::test_files_refuses_a_capsule_character_and_accepts_a_generated_one
- Test: tests/skills/test_skill_model_sourcing.py::test_placeholders_pass_the_prototype_and_fail_final
- Test: tests/skills/test_skill_model_sourcing.py::test_scenes_finds_engine_primitives_in_every_engine
- Test: tests/skills/test_skill_model_sourcing.py::test_scenes_reports_a_model_that_nothing_uses
- Not tested: a primitive deformed past the shape tolerance, compressed glTF and an engine import of the generated models (D34)

## G27. A game asked to look AAA is scored against the AAA target, and no score claims more than the capture shows

- Test: tests/test_visual_review.py::test_visual_target_scores_need_gaps_and_respect_measured_caps
- Test: tests/skills/test_plan_contents.py::test_aaa_target_is_scored_in_art_levels_and_final_review
- Test: tests/skills/test_plan_refusals.py::test_a_bad_visual_target_is_refused
- Not tested: whether a reviewer's 0 to 4 scores match a person's judgement on real captures (D32)

## G28. Every style family has a quality target, and its scores follow the person's references

- Test: tests/skills/test_art_style_profiles_style_profile.py::test_every_family_has_a_written_target_with_its_pillars
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_noir_fails_when_colour_leaks_past_the_accent
- Test: tests/test_visual_review.py::test_every_style_family_is_a_target_with_its_own_caps
- Test: tests/test_visual_review.py::test_the_persons_references_replace_the_default_caps
- Test: tests/skills/test_plan_contents.py::test_every_run_is_scored_against_its_style_target
- Test: tests/skills/test_skill_gamedev_start.py::test_new_style_families_reach_the_engine_choice
- Not tested: whether the default pillars and caps match what people judge as the best of each style, and the shader recipes for the new families compiled in an engine (D35)

## G29. The install prompt is the same text everywhere it is shown, and every command, agent id and field it names exists

- Test: tests/test_agent_install.py::test_readme_and_install_guide_show_the_same_prompt
- Test: tests/test_agent_install.py::test_prompt_names_every_agent_id_the_installer_knows
- Test: tests/test_agent_install.py::test_every_forjia_command_in_the_prompt_parses
- Test: tests/test_agent_install.py::test_doctor_has_the_fields_the_prompt_reads
- Not tested: an agent following the prompt end to end on a clean computer (D36)

## G30. Every file ForjIA writes is in English for agents, and only the chat and cards use the person's language

- Test: tests/test_language_rule.py::test_method_states_the_language_rule
- Test: tests/test_language_rule.py::test_one_shot_runs_and_workers_carry_the_rule
- Test: tests/test_language_rule.py::test_no_skill_tells_the_agent_to_write_files_in_the_users_language
- Not tested: an agent talking Spanish in the chat while writing English files in a real run (D37)

## G31. Every mechanic, menu screen, button and game flow has a bot case, and the release waits until each one passes

- Test: tests/skills/test_feature_qa_qa_cases.py::test_plan_has_a_case_for_every_mechanic_screen_item_and_flow
- Test: tests/skills/test_feature_qa_qa_cases.py::test_regenerating_keeps_routes_and_extras_and_check_finds_a_stale_plan
- Test: tests/skills/test_feature_qa_qa_cases.py::test_a_route_that_proves_nothing_is_refused
- Test: tests/skills/test_feature_qa_qa_cases.py::test_only_a_winning_run_of_the_current_route_counts
- Test: tests/test_play.py::test_a_menu_route_presses_every_button_and_catches_a_dead_one
- Test: tests/test_play.py::test_goal_at_end_never_wins_before_the_steps_ran
- Test: tests/skills/test_plan_contents.py::test_every_plan_tests_every_mechanic_and_menu_before_release
- Test: tests/skills/test_feature_qa_qa_cases.py::test_items_shown_in_some_states_get_their_case_in_that_state
- Test: tests/skills/test_feature_qa_qa_cases.py::test_the_flow_cases_name_nothing_a_game_may_not_have
- Test: tests/skills/test_menu_system_check_menu_flow.py::test_an_item_shown_only_in_some_states_never_leaves_the_screen_without_focus
- Test: tests/skills/test_menu_system_check_menu_flow.py::test_a_state_that_never_happens_owes_no_focus_and_shows_no_item
- Test: tests/skills/test_feature_qa_qa_cases.py::test_no_case_asks_for_a_state_that_never_happens
- Not tested: a bot playing the menu cases against a real Godot or browser build (D39)

## G32. No game is finished, reported or packaged without feature-qa coverage all green, music the bot heard on every screen that needs it, and CREDITS; a pass the agent wrote for itself never counts

- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_finished_project_passes
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_self_approved_game_is_blocked
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_coverage_must_be_written_by_feature_qa_with_every_case
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_failing_case_blocks_even_when_the_report_is_edited_green
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_cases_the_agent_made_up_do_not_count
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_new_mechanic_without_its_case_blocks
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_beeps_are_not_music
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_music_must_be_measured_by_the_bridge
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_every_music_cue_must_be_logged_and_the_map_must_have_music
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_credits_need_text_and_must_ship_in_the_build
- Test: tests/skills/test_game_orchestrator.py::test_final_review_is_done_only_when_the_delivery_gate_passes
- Test: tests/skills/test_skill_build_and_ship.py::test_no_build_ships_past_the_delivery_gate
- Test: tests/skills/test_skill_build_and_ship.py::test_a_build_outside_any_game_is_refused
- Test: tests/test_play_audio.py::test_the_bridges_audio_measure_reaches_the_result_and_the_log
- Test: tests/test_play_audio.py::test_the_web_probe_tells_music_from_beeps
- Test: tests/test_play_audio.py::test_the_measure_is_split_by_screen_and_game_state
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_music_only_during_play_is_blocked
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_every_menu_screen_that_needs_music_is_in_the_map
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_pause_may_be_silent_and_a_main_menu_may_share_the_title_music
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_state_the_bot_rushed_through_is_not_proven
- Not tested: the Godot and Unity bridges measuring a real engine's audio output, and Unreal measuring it at all (D40)

## G33. Any model, in Claude Code, Codex, Gemini CLI or Cursor, follows ForjIA's steps in order: game code waits for the kickoff and the design, a one-shot or phased run cannot end while a step fails, and evidence comes only from ForjIA's tools

- Test: tests/test_flow.py::test_first_failing_stage_is_current_and_later_ones_wait
- Test: tests/test_flow.py::test_kickoff_needs_game_yaml_and_a_checked_brief
- Test: tests/test_flow.py::test_a_one_shot_run_cannot_end_while_a_stage_fails
- Test: tests/test_flow.py::test_the_hold_ends_after_three_stops_with_no_progress
- Test: tests/test_flow.py::test_stopping_is_allowed_where_the_person_decides
- Test: tests/test_flow.py::test_the_kickoff_may_stop_to_ask_but_not_to_skip
- Test: tests/test_flow_guard.py::test_evidence_files_are_refused_to_every_agent
- Test: tests/test_flow_guard.py::test_game_code_waits_for_the_design
- Test: tests/test_flow_sessions.py::test_a_game_request_marks_the_folder
- Test: tests/test_flow_sessions.py::test_a_session_about_something_else_is_not_held_to_a_game_below
- Test: tests/test_flow_sessions.py::test_the_session_that_asked_for_the_game_is_still_held
- Test: tests/test_flow_sessions.py::test_a_session_is_held_to_the_game_it_writes_in_not_to_the_newest
- Test: tests/test_flow_guard.py::test_evidence_stays_protected_from_every_session
- Test: tests/test_flow_sessions.py::test_a_broken_event_fails_open
- Test: tests/test_flow.py::test_hooks_merge_with_the_persons_own_and_come_out_cleanly
- Test: tests/test_install.py::test_install_and_uninstall_restore_state
- Test: tests/skills/test_flow_real_checks.py::test_depth_and_delivery_pass_on_a_finished_game
- Not tested: a real Claude Code, Codex, Gemini CLI or Cursor session running the hooks, and OpenCode, Antigravity and Copilot, which get no hooks (D41)

## G34. A game that only looks impressive is not delivered: the core-loop card plans a progression, variations and choices, and the bot must meet each of them in play, with the loop repeated

- Test: tests/skills/test_fun_review_fun_review.py::test_card_without_depth_plan_fails
- Test: tests/skills/test_fun_review_fun_review.py::test_depth_passes_when_play_meets_the_card
- Test: tests/skills/test_fun_review_fun_review.py::test_empty_wow_demo_fails_depth
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_an_impressive_but_empty_game_is_blocked_for_depth
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_card_without_progression_is_blocked
- Test: tests/skills/test_flow_real_checks.py::test_a_wow_demo_fails_depth
- Not tested: whether the progression feels deeper to a person; the bot proves each planned step happens, not that it is good (D42)

## G35. A delivery is what the person asked for: a full game of any genre is refused until the bot plays it from the title through its climax to an ending, a demo until it closes on purpose, and a tech demo or prototype owes only what it promised to show

- Test: tests/skills/test_game_completion_check_completion.py::test_a_contract_with_a_hole_is_refused
- Test: tests/skills/test_game_completion_check_completion.py::test_a_game_the_bot_did_not_finish_is_refused
- Test: tests/skills/test_game_completion_check_completion.py::test_a_story_must_be_resolved
- Test: tests/skills/test_game_completion_check_completion.py::test_a_demo_and_a_trial_close_on_purpose
- Test: tests/skills/test_game_completion_check_completion.py::test_a_genre_with_no_list_names_its_own_pieces
- Test: tests/skills/test_flow_real_checks.py::test_a_game_that_never_ends_is_held_at_the_ending_stage
- Test: tests/skills/test_flow_real_checks.py::test_a_tech_demo_owes_only_what_it_shows
- Test: tests/skills/test_plan_refusals.py::test_the_brief_says_what_was_asked_for
- Test: tests/skills/test_plan_contents.py::test_a_small_request_gets_a_small_plan_that_finishes
- Test: tests/skills/test_plan_fits_together.py::test_the_routes_that_prove_the_whole_game_have_an_owner
- Not tested: whether the ending satisfies a player, and a real run with a model (D43)

## G36. A game gets its own stylised 3D models and 2D art with nothing installed: every recipe, terrain and effect is a valid, bounded file, the same spec gives the same file, and a broken spec is refused

- Test: tests/skills/test_skill_model_sourcing_kit.py::test_every_recipe_is_a_game_ready_gltf
- Test: tests/skills/test_skill_model_sourcing_kit.py::test_the_documented_example_builds_the_same_file_twice
- Test: tests/skills/test_skill_model_sourcing_kit.py::test_a_floating_part_is_refused_unless_it_is_meant
- Test: tests/skills/test_skill_model_sourcing_kit.py::test_a_broken_spec_is_bad_input_not_a_crash
- Test: tests/skills/test_skill_model_sourcing_kit.py::test_the_preview_draws_views_and_clips
- Test: tests/skills/test_skill_art_2d_generators.py::test_every_recipe_draws_clean_frames
- Test: tests/skills/test_skill_art_2d_generators.py::test_a_palette_is_the_only_source_of_colour
- Test: tests/skills/test_skill_art_2d_generators.py::test_a_blob_set_covers_every_neighbour_case
- Test: tests/skills/test_skill_art_2d_generators.py::test_every_effect_moves_and_stays_inside_its_canvas
- Not tested: whether the art looks good, and the import into Godot, Unity and Unreal (D45)

## G37. The person decides what the game includes: every such choice in the brief quotes the words that settle it, any size may have any part, and a part they rule out, music included, is left out

- Test: tests/skills/test_person_decides.py::test_a_choice_nobody_settled_is_refused
- Test: tests/skills/test_person_decides.py::test_a_jam_story_gets_a_short_intro_and_ending
- Test: tests/skills/test_person_decides.py::test_scope_never_adds_or_removes_a_part
- Test: tests/skills/test_person_decides.py::test_music_is_left_out_only_with_the_persons_words
- Test: tests/skills/test_person_decides.py::test_a_silent_game_passes_the_gate_only_when_asked
- Test: tests/skills/test_person_decides.py::test_an_installed_engine_wins_a_close_call
- Not tested: whether the quoted words really settle the choice, and a real kickoff with a model (D46)

## G38. The first delivery is a complete, playable game without open-ended QA: each case is played in one task, improvement passes and the finest cases wait for a polish round the person asks for, and that round is repeatable and asks for every case

- Test: tests/skills/test_plan_modes.py::test_the_first_delivery_is_playable_and_leaves_polish_for_later
- Test: tests/skills/test_plan_contents.py::test_every_plan_tests_every_mechanic_and_menu_before_release
- Test: tests/skills/test_plan_modes.py::test_a_polish_round_improves_a_delivered_game_and_repeats
- Test: tests/skills/test_plan_modes.py::test_extending_a_playable_trial_adds_no_passes
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_the_first_delivery_may_leave_rapid_input_for_the_polish_round
- Test: tests/skills/test_feature_qa_qa_cases.py::test_a_playable_delivery_leaves_only_the_finer_cases_for_later
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_the_first_delivery_still_needs_every_mechanic_screen_and_button
- Not tested: how long a real run with a model takes, and whether the model keeps to two fixes per case (D47)

## G39. The same spec becomes realistic 3D or 2D art of the game's own style: PBR materials with relief on valid files inside the triangle limit, and every 2D style on characters, terrain and effects, with the consoles' colour limits kept

- Test: tests/skills/test_skill_model_sourcing_realistic.py::test_a_realistic_model_has_pbr_materials
- Test: tests/skills/test_skill_model_sourcing_realistic.py::test_every_surface_tiles_and_has_relief
- Test: tests/skills/test_skill_model_sourcing_realistic.py::test_a_downloaded_texture_folder_is_used
- Test: tests/skills/test_skill_model_sourcing_realistic.py::test_a_bad_material_is_refused
- Test: tests/skills/test_skill_art_2d_styles.py::test_every_style_draws_a_character
- Test: tests/skills/test_skill_art_2d_styles.py::test_the_consoles_keep_their_colour_limits
- Test: tests/skills/test_skill_art_2d_styles.py::test_smooth_terrain_joins_without_seams
- Test: tests/skills/test_skill_art_2d_styles.py::test_every_style_family_has_a_2d_style
- Not tested: whether the result looks real or beautiful, and the import into Godot, Unity and Unreal (D48)

## G40. The look the person asked for is the same goal in every engine: no style is refused, discouraged or scored down for an engine, and each one has a named technique for it

- Test: tests/skills/test_skill_gamedev_start.py::test_a_style_never_takes_points_from_an_engine
- Test: tests/skills/test_skill_gamedev_start.py::test_a_named_engine_wins_with_a_realistic_look
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_no_engine_is_refused_or_discouraged_for_a_style
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_every_engine_has_a_technique_for_each_part_of_the_realistic_look
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_the_threejs_pipeline_the_realistic_profile_names_exists
- Test: tests/skills/test_art_style_profiles_style_profile.py::test_the_threejs_pipeline_starts_light_and_frees_its_memory
- Not tested: that each engine reaches the look; only the three.js frame was rendered, without a GPU (D49)

## G41. Game code written in a run stays in small files: every task that writes code gets the code rules, and none reaches review with a file over 500 lines, a function over 120 or an error dropped with no reason, three.js games included; and no game is delivered with one, built by the plan or not

- Test: tests/skills/test_code_gate.py::test_every_code_task_gets_the_rules_in_every_plan
- Test: tests/skills/test_code_gate.py::test_a_huge_file_keeps_the_task_out_of_review
- Test: tests/skills/test_code_gate.py::test_integration_checks_the_whole_game
- Test: tests/skills/test_code_gate.py::test_code_sent_back_needs_its_root_cause
- Test: tests/skills/test_code_gate.py::test_an_added_programmer_task_gets_the_rules
- Test: tests/skills/test_skill_game_code_quality.py::test_javascript_and_typescript_are_measured
- Test: tests/skills/test_skill_game_code_quality.py::test_shaders_strings_and_regexes_are_not_code
- Test: tests/skills/test_skill_game_code_quality.py::test_file_cap_and_baseline_ratchet
- Test: tests/skills/test_skill_game_code_quality.py::test_an_error_dropped_with_no_reason_fails
- Test: tests/skills/test_skill_game_code_quality.py::test_a_handled_or_explained_error_passes
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_code_nobody_can_change_is_not_delivered
- Test: tests/test_flow.py::test_a_played_game_still_owes_code_that_can_be_changed
- Not tested: whether the split a model makes is a good one, and whether the root cause or the reason it writes is the real one; the reviewer agent judges them (D50)

## G42. Places are dressed from a story without repeated copies, and one lens plan covers the whole game: every 3D plan checks both, and a play moment stays sharp

- Test: tests/skills/test_set_dressing_dress_place.py::test_the_sample_is_laid_out_and_passes_with_any_seed
- Test: tests/skills/test_set_dressing_dress_place.py::test_three_equal_crates_in_a_corner_are_refused
- Test: tests/skills/test_set_dressing_dress_place.py::test_each_layout_mistake_is_found
- Test: tests/skills/test_set_dressing_dress_place.py::test_a_place_without_a_story_is_refused
- Test: tests/skills/test_set_dressing_dress_place.py::test_a_wide_or_fast_path_sees_further
- Test: tests/skills/test_cinematography_lens_calc.py::test_the_plan_covers_the_moments_of_the_game
- Test: tests/skills/test_cinematography_lens_calc.py::test_blur_while_playing_is_refused
- Test: tests/skills/test_plan_contents.py::test_every_plan_dresses_its_places_and_films_the_whole_game
- Not tested: whether the place reads as lived in or the game looks like a film, and any engine but three.js (D51)

## G43. A game's sound fits its look and size, and never depends on a download: every style family has a sound world, every part ends in a generator that needs nothing installed, and AI models are used only with the person's yes and are listed for the store

- Test: tests/skills/test_skill_audio_sourcing.py::test_every_style_family_has_a_sound_world_that_needs_nothing
- Test: tests/skills/test_skill_audio_sourcing.py::test_a_pixel_game_never_gets_ai_models
- Test: tests/skills/test_skill_audio_sourcing.py::test_ai_models_wait_for_the_persons_yes_and_a_computer_that_fits
- Test: tests/skills/test_skill_audio_sourcing.py::test_a_model_makes_loops_and_leaves_a_record_for_the_store
- Test: tests/skills/test_skill_audio_sourcing.py::test_a_missing_model_is_exit_3_and_a_dry_run_writes_nothing
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_every_recipe_builds_a_clean_sound
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_the_finishes_differ_and_chip_has_few_levels
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_loops_meet_their_start
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_a_broken_spec_is_bad_input
- Test: tests/skills/test_skill_music_production_midi.py::test_every_built_in_instrument_is_in_tune
- Test: tests/skills/test_skill_music_production_midi.py::test_chip_music_is_mono_and_a_studio_loop_carries_its_tail
- Test: tests/skills/test_voice_babble.py::test_each_line_gets_a_wav_the_checker_accepts
- Test: tests/skills/test_skill_audio_sourcing.py::test_the_route_picks_tools_and_never_a_character_of_the_sound
- Not tested: whether it sounds good to a person, and the models with their real weights (D52)

## G44. A game that needs physics, vehicles, pathfinding, a large world or netcode gets those skills in its plan, with their checks, and a game that needs none stays light

- Test: tests/skills/test_game_tech.py::test_each_kind_of_game_gets_its_skills
- Test: tests/skills/test_game_tech.py::test_a_card_game_loads_no_physics
- Test: tests/skills/test_game_tech.py::test_every_technology_reaches_a_task_with_real_skills
- Test: tests/skills/test_game_tech.py::test_words_are_used_only_without_a_list
- Test: tests/skills/test_game_tech.py::test_a_technology_task_brings_its_check
- Test: tests/skills/test_game_tech.py::test_levels_wait_for_the_world_they_stand_on
- Not tested: whether the added skills make a better game, and whether the kickoff agent lists everything the game needs (D53)

## G45. People and creatures come from real anatomy: free packs are checked against a fixed hash before use, a person is always dressed, and the files are valid, rigged and animated

- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_changed_pack_is_refused
- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_pack_never_writes_outside_its_folder
- Test: tests/skills/test_skill_model_sourcing_people.py::test_no_network_is_a_clear_error
- Test: tests/skills/test_skill_model_sourcing_people.py::test_compressed_buffers_decode
- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_creature_is_resized_recoloured_and_animated
- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_realistic_creature_has_fur
- Test: tests/skills/test_skill_model_sourcing_people.py::test_bad_creature_input_is_refused
- Test: tests/skills/test_skill_model_sourcing_people.py::test_every_person_recipe_is_a_valid_dressed_character
- Test: tests/skills/test_skill_model_sourcing_people.py::test_bad_person_specs_are_refused
- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_clip_keeps_its_direction_on_another_skeleton
- Not tested: whether a face looks real, the real packs in CI, and the import into Godot, Unity and Unreal (D54)

## G46. A 2D game's style can be proved in one composed scene, pixel or vector, drawn in parallax layers with nothing but its own colours, before the set is made

- Test: tests/skills/test_skill_art_2d_scenes.py::test_every_pixel_scene_is_drawn_in_layers
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_pixel_scene_is_the_same_every_time
- Test: tests/skills/test_skill_art_2d_scenes.py::test_light_and_mist_add_no_colour
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_scene_over_the_colour_limit_is_not_written
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_bad_pixel_item_is_named
- Test: tests/skills/test_skill_art_2d_scenes.py::test_every_vector_scene_is_valid_svg_in_layers
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_bad_vector_item_is_refused
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_missing_browser_is_reported_and_keeps_the_svg
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_hand_picked_ramp_and_ink_are_used_as_written
- Test: tests/skills/test_skill_art_2d_scenes.py::test_a_long_stone_wall_does_not_repeat
- Not tested: whether a scene looks good, the PNG files a browser makes from the SVG, and the import of the layers in an engine (D55)

## G47. Low poly, toon, voxel, papercraft, watercolour, hand-painted and anime games have a kit without downloads, and how to wire it, to prove their style before the asset set is made

- Test: tests/skills/test_art_style_profiles_stylized_scenes.py::test_the_kit_parses
- Test: tests/skills/test_art_style_profiles_stylized_scenes.py::test_every_import_exists
- Test: tests/skills/test_art_style_profiles_stylized_scenes.py::test_the_skill_leads_to_the_kit
- Test: tests/skills/test_art_style_profiles_stylized_scenes.py::test_the_wiring_uses_only_what_the_kit_exports
- Not tested: the picture, its speed on a real graphics card, and any engine but three.js (D56)

## G48. A shot solved by `game-math` hits a target that moves at constant speed, with or without gravity, at any tick rate, and a shot that cannot reach says so

- Test: tests/skills/test_game_math_aim_solver.py::test_a_solved_shot_hits_at_every_tick_rate
- Test: tests/skills/test_game_math_aim_solver.py::test_out_of_reach_gives_the_speed_that_works
- Test: tests/skills/test_game_math_aim_solver.py::test_the_high_arc_takes_longer
- Test: tests/skills/test_game_math_aim_solver.py::test_ignoring_the_step_makes_the_shot_miss
- Test: tests/skills/test_game_math_aim_solver.py::test_godot_code_gives_the_same_shot
- Not tested: shots with drag, targets that turn, and Unity and Unreal (D57)

## G49. The plan, the skills, the flow and the command line fit together: every design file the flow asks for has a task that writes it before any code, every engine and store skill reaches the plans that need it, every file has an owner, and every quoted command exists

- Test: tests/skills/test_plan_fits_together.py::test_every_design_file_is_made_before_the_first_code
- Test: tests/skills/test_plan_fits_together.py::test_the_list_above_is_the_flow_design_stage
- Test: tests/skills/test_plan_fits_together.py::test_what_setup_and_design_write_is_never_refused_as_game_code
- Test: tests/skills/test_plan_fits_together.py::test_an_older_trial_grows_without_reopening_its_design
- Test: tests/skills/test_plan_fits_together.py::test_every_project_file_a_skill_names_has_an_owner
- Test: tests/skills/test_plan_fits_together.py::test_code_and_settings_live_where_each_engine_keeps_them
- Test: tests/skills/test_plan_fits_together.py::test_every_skill_reaches_a_plan_or_has_a_reason
- Test: tests/skills/test_plan_fits_together.py::test_no_placeholder_is_left_in_a_task
- Test: tests/skills/test_plan_fits_together.py::test_the_store_page_uses_the_stores_of_its_targets
- Test: tests/skills/test_plan_fits_together.py::test_every_forjia_command_in_the_docs_exists
- Test: tests/skills/test_plan_fits_together.py::test_every_script_a_skill_names_exists
- Test: tests/test_flow_sessions.py::test_a_folder_with_code_is_never_locked_by_a_prompt
- Test: tests/test_flow_sessions.py::test_a_game_request_marks_the_folder
- Not tested: whether the skills a task loads give a better game in a real run, and flags of skill scripts, which the tests do not read (D58)

## G50. No task makes its worker read more skill text than its budget, a skill's sources stay out of `SKILL.md`, and the tasks that make a plan are sent to its full workflow

- Test: tests/skills/test_reading_budget.py::test_no_task_loads_more_than_its_budget
- Test: tests/skills/test_reading_budget.py::test_the_tasks_that_own_a_plan_are_sent_to_its_full_workflow
- Test: tests/test_skills.py::test_sources_inside_a_forjia_skill_are_refused
- Not tested: whether a game built from the shorter skills is as good as before (D59)

## G51. ForjIA Engine is recommended for everything unless the person names another engine, the person chooses when it cannot reach a platform, and no skill of another engine is listed to the agent until that engine is asked for or is in `game.yaml`

- Test: tests/skills/test_skill_gamedev_start.py::test_forjia_engine_is_the_default_for_everything
- Test: tests/skills/test_skill_gamedev_start.py::test_what_the_default_lacks_is_said_and_it_stays
- Test: tests/skills/test_skill_gamedev_start.py::test_the_person_chooses_when_the_default_cannot_reach_a_platform
- Test: tests/skills/test_skill_gamedev_start.py::test_a_web_game_stays_in_the_default_and_its_limits_are_said
- Test: tests/skills/test_skill_gamedev_start.py::test_a_named_engine_wins_for_any_deliverable
- Test: tests/skills/test_skill_gamedev_start.py::test_the_engine_the_team_knows_is_the_first_alternative
- Test: tests/test_engine_groups.py::test_install_lists_other_engines_only_when_asked
- Test: tests/test_engine_groups.py::test_an_update_removes_unasked_engines_and_keeps_the_chosen
- Test: tests/test_engine_groups.py::test_skills_list_counts_other_engines_until_game_yaml_names_one
- Test: tests/test_engine_groups.py::test_a_hidden_skill_can_still_be_found_and_read
- Test: tests/test_engine_groups.py::test_the_plugin_lists_the_same_skills_as_install
- Not tested: an agent choosing the engine in a real session (D62), a real three.js prototype moved to another engine (D62), and the three.js stack on a real WebGPU adapter or a phone (D60)

## G52. A game shows effects while it is played: its sheet needs one for the player and one for the place, and an effect no bot run started fails the check

- Test: tests/skills/test_vfx_check_vfx_sheet.py::test_a_player_without_effects_and_a_still_place_are_refused
- Test: tests/skills/test_vfx_check_vfx_sheet.py::test_every_effect_must_start_in_a_bot_run
- Test: tests/skills/test_art_style_profiles_stylized_scenes.py::test_every_effect_recipe_has_a_shape_and_the_guide_names_it
- Not tested: whether an effect looks good or is seen on the screen, and the three.js kit in a real browser (D64)

## G53. A realistic game of any size starts its sounds from real recordings that are free to use, and one whose code makes tones or noise instead is refused

- Test: tests/skills/test_skill_audio_sourcing.py::test_a_realistic_game_starts_from_recordings_at_every_scope
- Test: tests/skills/test_skill_audio_sourcing.py::test_a_realistic_game_may_not_make_its_sounds_in_code
- Test: tests/skills/test_skill_audio_recordings.py::test_every_recording_is_there_free_and_signed
- Test: tests/skills/test_skill_audio_recordings.py::test_the_realistic_finish_plays_recordings_and_the_others_do_not
- Test: tests/skills/test_skill_audio_recordings.py::test_without_ffmpeg_the_kit_says_that_nothing_is_real
- Test: tests/skills/test_skill_audio_recordings.py::test_the_web_player_never_repeats_a_take_and_survives_a_missing_file
- Not tested: whether the sounds are good to hear (D65)

## G54. A person built for a near camera has its own painted skin, cloth and hair, shaded corners and a face that blinks, and no build falls back to the plain finish without being asked

- Test: tests/skills/test_skill_model_sourcing_people.py::test_a_close_person_is_painted_shaded_and_blinks
- Test: tests/skills/test_skill_model_sourcing_people.py::test_bad_close_specs_are_refused
- Test: tests/skills/test_skill_model_sourcing_people.py::test_without_its_libraries_the_close_finish_stops_and_says_how_to_run
- Not tested: how it looks and how fast it draws on a real graphics card; the first two tests need the model packs and are skipped in CI (D66)

## G55. A task of a run counts as reviewed or done only when the plan itself proved it: a true report, its commands passing and every judge's accept in this round

- Test: tests/skills/test_task_gate.py::test_a_task_reaches_review_only_with_a_true_report
- Test: tests/skills/test_task_gate.py::test_a_false_or_incomplete_report_is_refused
- Test: tests/skills/test_task_gate.py::test_the_plan_runs_the_accept_commands_itself
- Test: tests/skills/test_task_gate.py::test_an_old_report_never_passes_a_new_round
- Test: tests/skills/test_task_gate.py::test_a_command_with_missing_parts_is_left_to_the_worker
- Test: tests/skills/test_task_gate.py::test_every_command_the_plan_runs_exists
- Test: tests/skills/test_task_gate.py::test_done_needs_every_judge_of_this_round
- Test: tests/skills/test_task_gate.py::test_a_check_that_broke_after_review_blocks_done
- Test: tests/skills/test_task_gate.py::test_a_verdict_without_proof_or_with_a_contradiction_is_refused
- Test: tests/skills/test_task_gate.py::test_code_sent_back_takes_its_cause_from_the_report
- Test: tests/skills/test_task_gate.py::test_a_plan_from_before_the_gate_keeps_its_rules
- Not tested: whether a separate agent gave each verdict, and the `accept` lines no command proves (D67)

## G56. Every model gets the same task, checks and report; only how closed its steps are follows its tier, and a model nobody knows works as before

- Test: tests/skills/test_work_orders.py::test_the_guide_follows_the_tier_and_an_unknown_model_gets_the_standard_one
- Test: tests/skills/test_work_orders.py::test_every_guide_gives_the_same_task_checks_and_report
- Test: tests/skills/test_work_orders.py::test_a_brief_with_an_unknown_guidance_is_refused
- Test: tests/test_flow.py::test_an_agent_stuck_on_the_same_problems_gets_only_the_first
- Not tested: which guide gives each model the best game for its tokens (D67)

## G57. In a one-shot or phased run, the plan, the work order and the flow each name the subagent that does the work, in every host; a phase stop stays with the orchestrator

- Test: tests/skills/test_work_orders.py::test_every_step_of_a_task_names_the_subagent_that_does_it
- Test: tests/skills/test_work_orders.py::test_a_phase_stop_is_never_given_to_a_subagent
- Test: tests/test_flow.py::test_a_run_is_told_to_give_each_stage_to_subagents
- Not tested: how often a model obeys, in any host (D67)

## G58. A test round is one command: every failure of the round comes back at once, only what has not passed is replayed, and a browser game is not waited for in real time

- Test: tests/test_play_batch.py::test_every_failure_comes_back_at_once_grouped_by_its_cause
- Test: tests/test_play_batch.py::test_pending_replays_only_what_has_not_passed_and_keeps_the_history
- Test: tests/test_play_batch.py::test_a_name_with_a_number_is_not_the_history_of_another_route
- Test: tests/test_play_batch.py::test_seeds_play_a_random_route_many_times_and_losing_is_a_result
- Test: tests/test_play_batch.py::test_only_the_title_to_ending_route_measures_sound_by_default
- Test: tests/test_play_batch.py::test_a_minute_of_a_browser_game_is_played_in_seconds
- Test: tests/test_play_batch.py::test_a_game_that_waits_for_a_css_transition_is_played_again_in_real_time
- Test: tests/test_play_batch.py::test_a_game_route_says_which_clock_it_ran_on
- Test: tests/test_play_batch.py::test_a_stuck_run_in_real_time_says_how_late_its_ticks_were
- Not tested: how much shorter a whole run of a small model becomes (D68)

## G59. A game answers every known error its genre can have, the ones a bot can measure are measured, and it is not delivered with its plan undone or with an idea that repeats

- Test: tests/skills/test_design_lessons_lessons.py::test_every_known_error_of_the_game_needs_an_answer
- Test: tests/skills/test_design_lessons_lessons.py::test_answers_that_say_nothing_are_refused
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_known_error_with_no_answer_or_shown_in_play_blocks
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_nothing_is_delivered_with_the_plan_undone
- Test: tests/skills/test_task_gate.py::test_a_verdict_copied_from_another_task_is_refused
- Test: tests/skills/test_plan_contents.py::test_a_small_request_gets_a_small_plan_that_finishes
- Test: tests/skills/test_game_soul_check_soul.py::test_a_reference_every_model_gives_needs_a_reason
- Test: tests/skills/test_game_soul_check_soul.py::test_an_idea_of_another_game_of_the_person_is_refused
- Test: tests/skills/test_game_soul_check_soul.py::test_a_choice_of_another_game_is_refused_unless_it_is_on_purpose
- Test: tests/skills/test_game_soul_check_soul.py::test_what_the_person_asked_for_is_never_a_repeated_idea
- Test: tests/skills/test_game_soul_check_soul.py::test_a_second_part_may_take_from_the_first
- Test: tests/skills/test_game_soul_check_soul.py::test_a_track_is_measured_never_described_as_heard
- Not tested: whether an answer is true, and whether a model stops repeating itself (D69)

## G60. The browser bot plays recorded input without letting go between parts, fails a game whose player trembles while moving on a real screen or a control that answers late, and counts the sound of a slow page in real time

- Test: tests/test_play.py::test_a_sequence_never_lets_go_of_a_control_it_keeps
- Test: tests/test_play.py::test_a_sequence_is_a_list_of_known_controls_and_seconds
- Test: tests/test_play_web.py::test_the_web_bot_sees_a_player_that_trembles
- Test: tests/test_play.py::test_a_smooth_step_needs_the_frame_hook
- Test: tests/test_play.py::test_the_bot_counts_the_frames_a_control_takes_to_answer
- Test: tests/test_play.py::test_a_key_that_proves_no_control_measures_no_response
- Test: tests/test_play_web.py::test_the_web_bot_finds_a_game_that_answers_late
- Test: tests/test_threejs.py::test_a_gamepad_press_is_seen_in_the_frame_that_reads_it
- Test: tests/skills/test_plan_fits_together.py::test_every_plan_with_a_core_loop_measures_how_fast_it_answers
- Test: tests/test_play_audio.py::test_the_web_probe_tells_music_from_beeps
- Test: tests/test_play_audio.py::test_sound_measured_now_and_then_is_not_lost_between_ticks
- Test: tests/test_play_audio.py::test_music_that_starts_with_a_state_is_logged_after_it
- Not tested: a trembling camera or enemy, the other engines, and the delay of the driver, the screen and the speakers (D70)

## G61. The gates judge a game of skill by the runs that read the screen, let a first level use the basics of its genre, and let a pause keep the music of its level

- Test: tests/skills/test_find_the_fun_bot_mode.py::test_random_runs_do_not_make_a_game_of_skill_look_unreadable
- Test: tests/skills/test_level_design_check_progression.py::test_basics_may_be_used_from_the_first_level_without_a_lesson
- Test: tests/skills/test_level_design_check_progression.py::test_basics_are_few_and_not_taught_twice
- Test: tests/skills/test_level_design_check_progression.py::test_a_core_mechanic_may_be_a_basic
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_a_pause_that_keeps_the_music_of_any_level

## G62. The idea of a game is reasoned from habits of its genre, paired at random with questions that doubt them, and from what worked in real games; it makes the player decide something, is not one of the first anybody has, and is chosen by the person; no skill where ideas are born tells an invented game

- Test: tests/skills/test_game_soul_ideas.py::test_a_search_that_follows_the_steps_passes
- Test: tests/skills/test_game_soul_ideas.py::test_the_points_are_the_ones_the_program_drew
- Test: tests/skills/test_game_soul_ideas.py::test_a_bad_search_is_refused
- Test: tests/skills/test_game_soul_ideas.py::test_every_habit_is_doubted
- Test: tests/skills/test_game_soul_ideas.py::test_a_search_made_before_the_habits_keeps_its_idea
- Test: tests/skills/test_game_soul_ideas.py::test_the_card_recommends_nothing
- Test: tests/skills/test_game_soul_ideas.py::test_what_the_person_said_holds
- Test: tests/skills/test_game_soul_ideas.py::test_the_first_ideas_come_before_the_draw
- Test: tests/skills/test_game_soul_check_soul.py::test_an_obvious_idea_in_other_words_is_refused
- Test: tests/skills/test_design_lessons_market.py::test_every_game_has_its_figure_and_its_source
- Test: tests/skills/test_design_lessons_market.py::test_the_principles_name_no_game
- Test: tests/skills/test_design_lessons_market.py::test_store_figures_are_read_one_topic_at_a_time
- Test: tests/skills/test_design_lessons_market.py::test_a_store_figure_without_source_month_or_topic_is_refused
- Test: tests/skills/test_blank_templates.py::test_an_unfilled_template_never_passes
- Test: tests/skills/test_blank_templates.py::test_a_template_of_an_idea_skill_tells_no_game
- Test: tests/skills/test_blank_templates.py::test_the_invented_example_world_is_gone
- Not tested: whether the ideas are better, and whether the judge compares well (D71)

## G63. The player carries a question from step to step, and the bot proves each one opens and is answered

- Test: tests/skills/test_fun_review_fun_review.py::test_every_step_carries_a_question
- Test: tests/skills/test_fun_review_fun_review.py::test_a_question_must_open_and_close_in_play
- Not tested: whether a player really wonders (D71)

## G64. A command never destroys or hides the person's work: a build empties only an earlier build, a copied skill whose scripts ran is still updated, and a second unattended run keeps the first one's logs

- Test: tests/test_threejs_build.py::test_a_build_never_empties_a_folder_that_is_not_a_build
- Test: tests/test_threejs_build.py::test_a_build_replaces_an_earlier_build_or_an_empty_folder
- Test: tests/test_install.py::test_a_copy_whose_scripts_ran_is_still_refreshed
- Test: tests/test_install.py::test_uninstall_refuses_an_agent_it_does_not_know
- Test: tests/test_config_files.py::test_json_set_says_when_the_file_holds_something_else
- Test: tests/test_lean.py::test_a_second_supervise_keeps_the_logs_of_the_first
- Test: tests/test_lean.py::test_supervise_starts_the_program_that_was_found

## G65. Evidence speaks for today's game: only the newest run of a level counts, a check runs again when its own script changes, reading the evidence is always allowed and writing it by hand is refused

- Test: tests/test_play.py::test_only_the_newest_run_of_a_level_counts
- Test: tests/test_lean.py::test_cache_run_runs_again_when_its_script_or_its_record_changes
- Test: tests/test_flow_guard.py::test_reading_the_evidence_is_allowed
- Test: tests/test_flow_guard.py::test_writing_the_evidence_is_refused_however_it_is_written
- Not tested: a program that hides its write behind its own code, since the guard reads the command and not what it runs (D72)

## G66. The plan's order holds: a task starts only when what it needs is finished and nobody else works on its files, and no task is added already done

- Test: tests/skills/test_task_gate.py::test_a_task_cannot_start_before_what_it_needs
- Test: tests/skills/test_task_requests.py::test_two_running_tasks_never_share_a_path
- Test: tests/skills/test_task_gate.py::test_a_task_is_never_added_already_done
- Test: tests/skills/test_task_gate.py::test_a_report_of_the_wrong_shape_is_a_problem_not_a_crash
- Test: tests/skills/test_task_requests.py::test_a_new_folder_of_the_task_is_not_a_strangers_file

## G67. A skill script that cannot read its file says so and exits 2, never 1 with a traceback

- Test: tests/skills/test_malformed_input.py::test_every_script_that_reads_files_answers_bad_input
- Test: tests/skills/test_malformed_input.py::test_no_script_dies_on_a_file_it_cannot_read

## G68. No skill of ours tells the invented game: its templates are blank and never pass unfilled, and the documents say how many skills there are

- Test: tests/skills/test_blank_templates.py::test_no_skill_of_ours_tells_the_invented_game
- Test: tests/skills/test_blank_templates.py::test_an_unfilled_template_never_passes
- Test: tests/test_docs.py::test_the_number_of_skills_is_the_real_one
- Test: tests/test_docs.py::test_every_link_to_a_section_finds_it
- Test: tests/skills/test_blank_templates.py::test_the_after_of_a_lesson_is_a_shipped_game_with_its_source
- Test: tests/skills/test_blank_templates.py::test_a_base_of_the_art_skills_decides_no_design
- Not tested: whether the page behind each example is right (D71)

## G69. A three.js game that changes level frees what the last level kept on the graphics card

- Test: tests/test_threejs.py::test_a_scene_left_frees_the_graphics_card
- Not tested: in CI, the memory in a real browser, measured by hand on WebGL and WebGPU's fallback (D16)

## G70. A build is judged by the artifact it wrote now, never by an earlier one at the same path

- Test: tests/test_engines.py::test_a_godot_build_is_judged_by_its_own_artifact
- Not tested: in CI, Unity and Unreal against a real editor (D2)

## G71. A decision of taste has no recommended option in our skills, and a worker's decision needs its reason

- Test: tests/skills/test_taste_rows.py::test_a_row_of_taste_recommends_nothing
- Test: tests/skills/test_taste_rows.py::test_a_question_of_style_is_marked_as_taste
- Test: tests/skills/test_task_gate.py::test_a_false_or_incomplete_report_is_refused
- Not tested: whether the reason really comes from the game (D71)

## G72. A browser game is played on the screen of its device profile, and a phone game with a finger: taps and drags are real input at the place where the target is drawn, and a target that is not on the screen fails the run with its reason

- Test: tests/test_play_touch.py::test_a_browser_game_opens_on_the_screen_of_its_profile
- Test: tests/test_play_touch.py::test_a_profile_the_game_does_not_declare_is_refused
- Test: tests/test_play_touch.py::test_touch_route_problems
- Test: tests/test_play_touch.py::test_only_a_browser_game_takes_a_profile_or_a_touch
- Test: tests/test_play_touch.py::test_the_web_bot_plays_a_phone_game_with_its_finger
- Test: tests/test_play_touch.py::test_a_touch_control_is_the_mouse_on_a_pc
- Test: tests/test_play_touch.py::test_a_target_that_is_not_on_the_screen_fails_with_its_reason
- Test: tests/test_play_touch.py::test_a_scripted_touch_with_no_place_fails_at_its_step
- Test: tests/test_play_touch.py::test_random_and_single_play_a_game_that_is_only_touched
- Not tested: two fingers at once, the other engines and a real phone (D73)

## G73. Whoever makes a key choice never judges it: the check refuses a judge who is the author, and the plan closes `soul-bible` only after another agent compared each choice with obvious options it wrote itself

- Test: tests/skills/test_game_soul_check_soul.py::test_the_author_of_a_choice_never_judges_it
- Test: tests/skills/test_game_soul_check_soul.py::test_the_worker_passes_its_own_check_before_the_judge
- Test: tests/skills/test_task_gate.py::test_the_worker_of_the_bible_never_waits_for_its_judge
- Not tested: that the two names are two agents, and that the judge wrote its options before it read the choices (D67)

## G74. The flow and the task gate do not refuse or blame a running worker for what the plan gives it or another running worker

- Test: tests/test_flow_guard.py::test_the_setup_task_writes_its_project_files_during_the_design
- Test: tests/skills/test_task_requests.py::test_the_files_of_a_running_task_and_the_installed_skills_are_no_strangers

## G75. game.yaml accepts every style family that has a profile, and no other

- Test: tests/test_project.py::test_the_style_families_are_the_ones_with_a_profile

## G76. The folders a plan gives each task are read by the three.js runtime: a feature keeps its scenes, scripts and media in its own folder of src/, and the files that join the features have an owner that is not the setup task

- Test: tests/test_threejs.py::test_every_feature_folder_keeps_its_own_scenes_scripts_and_media
- Test: tests/test_threejs.py::test_a_script_of_a_feature_folder_is_attached_by_its_path
- Test: tests/skills/test_plan_fits_together.py::test_code_and_settings_live_where_each_engine_keeps_them
- Not tested: in CI, the Vite build and the browser that read those folders, run by hand (D16)

## G77. A portrait three.js scene keeps its width on every phone

- Test: tests/test_threejs.py::test_a_portrait_scene_keeps_its_width_on_any_phone

## G78. Git keeps the plan, the decisions and the reports of a game, and never what a command makes again; a binary file of any engine is never converted as text

- Test: tests/test_threejs.py::test_a_new_project_commits_its_plan_and_not_what_a_command_makes_again
- Test: tests/test_env_setup.py::test_a_binary_file_is_never_text_whatever_the_order_of_the_rules

## G79. `forjia setup plan` asks for nothing that is already there or that the game does not use, and a browser of another version of Playwright opens the game

- Test: tests/test_env_setup.py::test_the_plan_lists_nothing_already_done_or_not_needed
- Test: tests/test_env_setup.py::test_a_chromium_of_another_playwright_is_found
- Test: tests/test_threejs.py::test_another_chromium_is_used_when_playwright_misses_its_own

## G80. A capture that was not checked for being blank says so

- Test: tests/test_threejs.py::test_a_capture_nobody_could_check_says_so

## G81. The three.js skill teaches only asset names that the naming check accepts

- Test: tests/skills/test_skill_asset_conventions.py::test_the_default_engine_teaches_names_the_checker_accepts

## G82. A phone browser game is planned, sized and played on the page its browser leaves, on a phone 360 dp wide

- Test: tests/test_play_touch.py::test_a_browser_game_opens_on_the_screen_of_its_profile
- Test: tests/skills/test_platform_profile_check_platform.py::test_a_phone_browser_game_plans_the_page_between_the_bars
- Test: tests/skills/test_platform_profile_check_platform.py::test_sizes_are_judged_on_a_narrow_phone
- Test: tests/skills/test_platform_profile_check_platform.py::test_a_grid_of_adjacent_cells_is_one_control
- Test: tests/skills/test_platform_profile_check_platform.py::test_the_blank_plan_never_passes

## G83. A visual review can be committed: it holds no path of the computer, and its sheets stay out of Git

- Test: tests/test_visual_review.py::test_a_visual_review_is_committed_without_paths_of_the_computer
- Test: tests/test_threejs.py::test_a_new_project_commits_its_plan_and_not_what_a_command_makes_again

## G84. A design is judged on what can exist before code, and each design file holds what the next one reads

- Test: tests/skills/test_plan_fits_together.py::test_a_task_waits_for_the_plans_its_checks_read_and_names_only_its_own_engine
- Test: tests/skills/test_plan_fits_together.py::test_the_judges_of_a_design_ask_for_nothing_that_cannot_exist
- Test: tests/skills/test_mechanics_design_check_mechanics.py::test_every_change_of_the_platform_plan_has_its_values
- Test: tests/skills/test_design_pillars_check_pillars.py::test_every_pillar_has_its_own_id
- Test: tests/skills/test_design_pillars_check_pillars.py::test_the_core_loop_has_three_to_five_steps_of_its_own
- Test: tests/skills/test_game_soul_check_soul.py::test_a_game_with_a_story_decides_its_ending
- Not tested: that a guardian really writes its blind list before it opens the report; the order is only in its brief (D67)

## G85. A request of one task reaches the task that waits for it or is named as lost, and a fix round asks only for the fixes

- Test: tests/skills/test_task_gate.py::test_a_request_reaches_the_notes_of_every_task_it_names
- Test: tests/skills/test_work_orders.py::test_a_fix_round_loads_only_the_skills_its_fixes_need

## G86. A route may start on a title screen, and its log is read by the fun gate without false problems

- Test: tests/test_play.py::test_a_route_leaves_the_title_before_the_bot_learns_to_walk
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_the_events_of_other_tools_are_counted_and_not_called_problems

## G87. The plan, its phases and the skills it loads ask for the same things: a milestone closes after the task that proves it, a planning task can pass before any asset exists, and the brief's scope wins

- Test: tests/skills/test_plan_fits_together.py::test_a_milestone_closes_after_the_task_that_proves_it
- Test: tests/skills/test_plan_fits_together.py::test_an_asset_list_with_no_asset_yet_passes_its_planning_task
- Test: tests/skills/test_plan_fits_together.py::test_no_skill_of_the_production_plan_asks_for_less_than_the_brief
- Test: tests/skills/test_plan_fits_together.py::test_the_core_loop_owns_an_aim_file_only_when_something_aims
- Test: tests/skills/test_plan_fits_together.py::test_the_input_map_needs_proof_that_the_running_game_reads_it
- Test: tests/skills/test_skill_gamedev_method.py::test_no_debt_file_means_no_debt_recorded

## G88. A feel spec asks for a comfort option only when an event of the game needs it, and only `true` counts as having it

- Test: tests/skills/test_game_feel_check_feel.py::test_an_option_is_asked_for_only_when_an_event_needs_it
- Test: tests/skills/test_blank_templates.py::test_an_unfilled_template_never_passes

## G89. A three.js build keeps the game's code in one file, and a release build leaves out the bot's hooks or says that it still holds them

- Test: tests/test_threejs_build.py::test_the_code_of_the_game_is_built_into_one_file
- Test: tests/test_threejs_build.py::test_a_release_build_says_when_it_still_holds_the_bot
- Not tested: a real Vite build with this grouping, checked by hand only (D74)

## G90. A task changes a file outside its own only with a recorded reason, and a change to finished work reaches the task that joins the game

- Test: tests/skills/test_task_requests.py::test_a_granted_path_passes_the_report_and_its_reason_is_kept
- Test: tests/skills/test_task_requests.py::test_a_grant_is_refused_without_reason_or_over_running_work
- Test: tests/skills/test_task_requests.py::test_a_finished_task_is_never_granted_more
- Test: tests/skills/test_task_requests.py::test_a_request_about_finished_work_goes_to_the_task_that_joins_the_game
- Test: tests/skills/test_task_requests.py::test_the_integration_shows_every_finished_asset

## G91. What a worker cannot prove is left openly to the reviewer, who must prove it, and the guardian's first order carries no note of the worker

- Test: tests/skills/test_work_orders.py::test_a_line_left_to_the_reviewer_is_accepted_only_when_the_reviewer_proves_it
- Test: tests/skills/test_task_gate.py::test_a_line_is_left_open_only_with_a_reason_and_never_a_command
- Test: tests/skills/test_work_orders.py::test_the_first_order_of_the_guardian_carries_no_note_of_the_worker

## G92. Every line of the plan can pass when its task runs: a gate it names exists, a screen task proves its own screens, and small text is judged by the scope

- Test: tests/skills/test_work_orders.py::test_every_review_gate_the_plan_asks_for_exists
- Test: tests/skills/test_work_orders.py::test_a_screen_task_is_judged_on_its_own_screens_and_dialogue_before_the_wiring
- Test: tests/skills/test_platform_profile_check_platform.py::test_a_task_proves_the_screens_it_owns_while_others_are_not_built
- Test: tests/skills/test_ui_hud_design_check_hud.py::test_text_scaling_follows_the_scope

## G93. A score never passes to another play or to changed text, and the reading pace behind a dialogue play is stated

- Test: tests/skills/test_fun_review_fun_review.py::test_scores_and_reviewer_never_pass_to_another_play
- Test: tests/skills/test_narrative_review_narrative_review.py::test_scores_never_pass_to_changed_text
- Test: tests/skills/test_narrative_review_narrative_review.py::test_the_reading_pace_of_the_bot_is_stated
- Not tested: a pace the harness logs and does not keep (D75)

## G94. The fun gate waits for its reviewer without passing, and shows one action, one fixed opening or one planned loss that wins

- Test: tests/skills/test_find_the_fun_bot_mode.py::test_a_round_waits_for_its_reviewer_only_while_the_gate_is_open
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_one_action_that_wins_is_not_hidden_by_those_that_never_do
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_an_opening_learned_by_heart_or_a_planned_loss_must_not_pay
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_a_skill_gap_says_how_its_greedy_bot_chooses
- Test: tests/skills/test_level_design_check_progression.py::test_the_whole_core_is_never_assumed
- Not tested: a gate whose harness plays no rote or fail-first run, which only warns (D75)

## G95. One take of a built sound has one pitch, a tuned sound keeps the written one, and a sound file that no check would read is a problem

- Test: tests/skills/test_skill_audio_sfx_kit.py::test_two_strikes_of_one_take_ring_the_same_note
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_tuned_takes_keep_the_written_pitch
- Test: tests/skills/test_skill_audio_sfx_kit.py::test_a_strike_starts_at_its_time_inside_a_loop
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_a_sound_file_under_a_key_nothing_reads_is_a_problem
- Test: tests/test_external_tools.py::test_a_sound_too_short_for_a_loudness_is_brought_to_a_peak_in_every_format

## G96. A visual check judges the images it was given, at a size that can be read

- Test: tests/test_asset_gates.py::test_images_inside_the_runs_own_folder_are_judged_when_named
- Test: tests/test_asset_gates.py::test_half_length_figures_are_told_apart_by_their_heads
- Test: tests/test_visual_review.py::test_a_portrait_capture_keeps_its_height_and_a_sheet_is_never_a_capture

## G97. A small game gets a short plan that keeps every check, and only a blocker sends a task back

- Test: tests/skills/test_plan_join.py::test_joining_keeps_every_check_path_and_skill_of_the_full_plan
- Test: tests/skills/test_plan_join.py::test_a_small_game_gets_a_short_plan_with_something_playable_early
- Test: tests/skills/test_plan_join.py::test_a_larger_game_and_a_small_request_keep_their_own_tasks
- Test: tests/skills/test_plan_join.py::test_a_short_plan_is_extended_and_polished_in_its_own_form
- Test: tests/skills/test_plan_join.py::test_a_plan_made_before_the_joins_grows_without_them
- Test: tests/skills/test_plan_join.py::test_each_task_of_a_short_plan_has_one_judge_who_does_both_checks
- Test: tests/skills/test_plan_join.py::test_the_sole_judge_is_named_and_owes_the_lines_left_to_the_reviewer
- Test: tests/skills/test_plan_join.py::test_a_note_sends_nothing_back_and_is_kept_for_the_polish_round
- Test: tests/skills/test_plan_join.py::test_a_second_round_is_judged_only_on_the_blockers
- Test: tests/skills/test_plan_join.py::test_a_host_that_waits_for_the_batch_gets_tasks_of_one_length
- Test: tests/skills/test_plan_join.py::test_a_search_for_numbers_has_a_budget_the_order_states
- Not tested: how long a short plan takes with a real model, and whether a judge files a real blocker as a note (D76)

## G98. A web build holds the game and nothing else, and a build that cannot start says why

- Test: tests/test_threejs_build.py::test_a_build_holds_only_the_scripts_a_scene_names
- Test: tests/test_threejs.py::test_a_script_that_never_loads_is_named_in_the_log
- Test: tests/test_threejs_build.py::test_the_tests_of_the_runs_own_folder_are_not_the_games
- Test: tests/test_play_web.py::test_a_page_that_breaks_before_its_hooks_says_what_broke
- Not tested: the real Vite bundle (D74)

## G99. A work order says how to report a removed file, a line only a judge can score and a path not granted yet, and a new picture starts from the last round's scores

- Test: tests/skills/test_work_orders.py::test_the_order_says_how_to_report_what_is_not_plain_work
- Test: tests/test_visual_review.py::test_visual_review_measures_against_concept_and_keeps_verdicts

## G100. The craft checks do not fail or warn about what a game does right

- Test: tests/skills/test_composition_and_framing_focal_check.py::test_a_wide_flat_colour_pulls_less_than_a_figure_in_front_of_a_plain_wall
- Test: tests/skills/test_ai_behavior_design_check_ai_spec.py::test_characters_that_never_fight_need_no_attack_tokens
- Test: tests/skills/test_level_design_check_level.py::test_a_mechanic_may_be_developed_in_a_later_level
- Test: tests/skills/test_cutscene_script_check_script.py::test_a_hold_is_the_whole_length_of_its_action
- Test: tests/skills/test_cutscene_script_check_script.py::test_lines_may_stay_in_the_table_of_the_dialogue
- Test: tests/skills/test_settings_and_options_check_settings.py::test_a_menu_of_few_settings_has_one_reset_and_a_sound_toggle
- Test: tests/skills/test_skill_music_production.py::test_a_padded_file_is_judged_between_the_loop_points_of_the_engine
- Test: tests/skills/test_skill_music_production_midi.py::test_an_instrument_nobody_can_hear_is_named
- Test: tests/skills/test_vfx_check_vfx_sheet.py::test_a_place_the_style_bible_keeps_still_is_declared_not_faked
- Test: tests/skills/test_skill_audio_to_engine_audio_map.py::test_a_run_on_the_fast_clock_does_not_time_the_music
- Test: tests/skills/test_audio_mix_check_mix.py::test_a_game_shorter_than_the_capture_is_measured_whole
- Not tested: a strong repeated pattern still beats a face in the attention check (D77)

## G101. The sound of a browser game can be recorded and measured as the player hears it, and a route with no build says how to make one

- Test: tests/test_play_audio.py::test_a_recorded_web_run_leaves_the_sound_the_player_heard
- Test: tests/test_play_web.py::test_a_web_route_without_a_build_says_how_to_make_one
- Not tested: a capture of 30 minutes, and the sound inside Godot's video (D78)

## G102. The plan never loses finished work, and joining work starts while its parts are judged but is done only after them

- Test: tests/skills/test_task_gate.py::test_work_finished_before_anyone_said_it_started_is_never_lost
- Test: tests/skills/test_task_requests.py::test_a_task_starts_early_only_on_work_that_is_with_its_judges
- Test: tests/skills/test_task_requests.py::test_an_early_task_is_done_only_after_what_it_was_built_on
- Test: tests/skills/test_task_requests.py::test_nothing_starts_early_past_the_fun_gate_or_for_a_phase_stop
- Test: tests/skills/test_work_orders.py::test_paths_the_notes_name_are_asked_for_before_the_work_not_after_it

## G103. What characters say is understood and correct before anybody judges its style: a reader who saw only the text as the player meets it answers for every line, at every scope

- Test: tests/skills/test_cold_gate.py::test_a_conversation_reaches_no_judge_before_somebody_read_it_cold
- Test: tests/skills/test_cold_gate.py::test_the_writer_never_answers_for_the_reader
- Test: tests/skills/test_cold_gate.py::test_after_three_readers_the_scene_goes_back_to_its_plain_draft
- Test: tests/skills/test_cold_gate.py::test_a_plan_made_before_the_export_line_still_owes_the_cold_read
- Test: tests/skills/test_cold_gate.py::test_every_task_that_writes_lines_owes_the_cold_read_and_the_verdict
- Test: tests/skills/test_cold_gate.py::test_the_judge_reads_what_was_understood_before_the_story
- Test: tests/skills/test_cold_gate.py::test_the_only_judge_of_a_small_game_reads_it_after_its_blind_list
- Test: tests/skills/test_cold_gate.py::test_a_game_whose_scenes_say_nothing_needs_no_reader
- Test: tests/skills/test_cold_read.py::test_the_page_of_the_cold_read_holds_only_what_the_player_meets
- Test: tests/skills/test_cold_read.py::test_a_scene_nobody_set_and_a_line_nobody_explained_are_not_exported
- Test: tests/skills/test_cold_read.py::test_an_answer_counts_only_when_it_is_whole_and_from_somebody_else
- Test: tests/skills/test_cold_read.py::test_what_the_reader_did_not_follow_goes_back_by_the_id_of_the_line
- Test: tests/skills/test_cold_read.py::test_changed_words_need_a_new_reader_and_the_same_words_do_not
- Test: tests/skills/test_cold_read.py::test_verdict_refuses_without_a_complete_cold_read
- Test: tests/skills/test_cold_read.py::test_verdict_needs_a_judge_who_compared_the_meaning
- Test: tests/skills/test_cold_read.py::test_sense_and_language_pass_only_at_three_whatever_the_floor
- Test: tests/skills/test_cold_read.py::test_no_measure_reads_the_words_of_one_language
- Test: tests/skills/test_cold_read.py::test_lines_nobody_would_say_go_back_when_they_are_many_and_are_told_when_few
- Test: tests/skills/test_cold_read.py::test_a_reason_to_talk_like_a_book_is_left_to_the_judge
- Test: tests/skills/test_cold_read.py::test_a_reply_may_wait_for_a_choice_of_an_earlier_scene
- Test: tests/skills/test_cold_read.py::test_one_scene_is_read_with_the_names_hidden
- Test: tests/skills/test_cold_read.py::test_no_name_is_hidden_before_two_people_were_heard
- Test: tests/test_agents.py::test_the_cold_reader_is_told_nothing_of_the_run_and_can_open_little
- Not tested: whether a reader finds every fault that a person would, in every language (D79)

## G104. No writing skill puts style before sense, lets a small game skip being understood, forbids a plain line or quotes a line to imitate, and no weak model writes or judges what characters say

- Test: tests/skills/test_sense_before_style.py::test_a_line_is_understood_before_it_has_a_voice_and_corrected_after
- Test: tests/skills/test_sense_before_style.py::test_no_small_game_may_skip_being_understood
- Test: tests/skills/test_sense_before_style.py::test_no_writing_skill_quotes_a_line_to_imitate
- Test: tests/skills/test_sense_before_style.py::test_a_style_bible_always_leaves_room_for_a_plain_line
- Test: tests/skills/test_sense_before_style.py::test_the_blank_tables_never_reach_a_reader
- Test: tests/skills/test_sense_before_style.py::test_the_step_another_skill_names_is_the_proofreading
- Test: tests/skills/test_sense_before_style.py::test_the_tone_is_asked_open_and_barks_belong_to_any_game
- Test: tests/skills/test_sense_before_style.py::test_a_small_game_knows_which_rows_of_a_voice_sheet_it_owes
- Test: tests/skills/test_game_soul_check_soul.py::test_a_voice_sheet_may_name_the_words_nobody_says
- Test: tests/skills/test_dialogue_writing_check_lines.py::test_only_a_speaker_of_the_table_is_a_name_before_a_colon
- Test: tests/skills/test_worldbuilding_and_story_check_bible.py::test_a_story_nobody_could_tell_a_friend_is_refused
- Test: tests/skills/test_game_soul_check_soul.py::test_the_notes_of_a_line_table_may_say_anything_plainly
- Test: tests/skills/test_cold_gate.py::test_the_model_that_writes_or_judges_text_is_never_a_weak_one
- Test: tests/skills/test_cold_gate.py::test_the_plan_says_who_writes_and_reads_the_text_when_it_starts

## G105. A phone game is proven as a phone plays it: no case asks it for a focus, the bot presses the phone's own Back, and a case about a failure passes with the error it names and no other

- Test: tests/skills/test_feature_qa_qa_cases.py::test_a_screen_owes_its_focus_where_there_is_one_and_never_on_a_phone
- Test: tests/skills/test_feature_qa_qa_cases.py::test_a_case_about_a_failure_passes_with_its_own_error_and_says_so
- Test: tests/test_play_touch.py::test_the_phones_back_reaches_the_game_or_fails_the_step
- Test: tests/test_play_touch.py::test_only_a_phone_has_a_back
- Test: tests/test_play_touch.py::test_a_case_about_a_failure_passes_with_the_error_it_names_and_no_other
- Test: tests/test_play_touch.py::test_an_expected_error_never_hides_the_others

## G106. A rule that ForjIA adds to a design check never locks the code of a game that is already being built: it is a warning there, and an error for a new plan and at delivery

- Test: tests/skills/test_flow_real_checks.py::test_a_newer_design_rule_never_locks_the_code_of_a_game_being_built
- Test: tests/skills/test_flow_real_checks.py::test_code_in_src_says_a_game_is_being_built_and_the_template_does_not
- Test: tests/skills/test_flow_real_checks.py::test_a_new_plan_and_the_delivery_owe_every_design_rule
- Not tested: that a rule added tomorrow is put with the newer ones (D80)

## G107. A joined plan loses no order, path or evidence of its parts, no request or grant opens the repository or the run's evidence, and nothing is skipped or excused in silence

- Test: tests/skills/test_plan_join.py::test_the_parts_of_a_join_come_in_the_order_the_full_plan_needs
- Test: tests/skills/test_plan_join.py::test_a_check_that_several_parts_share_says_that_it_is_about_all_of_them
- Test: tests/skills/test_plan_join.py::test_a_part_that_may_change_every_scene_does_not_leave_the_task_without_paths
- Test: tests/skills/test_task_requests.py::test_a_grant_is_refused_without_reason_or_over_running_work
- Test: tests/skills/test_task_requests.py::test_a_request_never_opens_the_repository_or_the_evidence
- Test: tests/skills/test_cold_read.py::test_a_table_in_a_subfolder_is_read_and_one_with_another_header_is_named
- Test: tests/test_play_touch.py::test_an_expected_error_never_hides_the_others
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_one_lucky_win_is_too_few_runs_and_not_a_strategy
- Test: tests/test_threejs_build.py::test_a_broken_json_of_the_game_is_named_by_the_build

## G108. The path of a first release names every step of its store, never loses the person's place, and takes no step of the person as done without a proof

- Test: tests/skills/test_skill_publish_guide.py::test_every_store_gets_a_path_with_all_its_stages
- Test: tests/skills/test_skill_publish_guide.py::test_a_path_that_exists_is_never_written_over
- Test: tests/skills/test_skill_publish_guide.py::test_next_names_the_first_open_step_and_what_to_do_in_a_wait
- Test: tests/skills/test_skill_publish_guide.py::test_a_step_of_the_person_needs_its_proof_and_its_turn
- Test: tests/skills/test_skill_publish_guide.py::test_the_costs_and_waits_are_those_of_each_store_skill
- Test: tests/skills/test_skill_publish_guide.py::test_no_step_comes_before_what_it_needs
- Not tested: that a person who never published reaches the end with it (D81)

## G109. A privacy policy passes only when it says what the project does: no signal left unexplained, no fact missing from the text, no blank

- Test: tests/skills/test_skill_privacy_policy.py::test_the_scan_names_each_kind_of_signal
- Test: tests/skills/test_skill_privacy_policy.py::test_a_signal_without_an_explanation_fails
- Test: tests/skills/test_skill_privacy_policy.py::test_the_policy_says_every_fact_and_holds_no_blank
- Test: tests/skills/test_skill_privacy_policy.py::test_the_published_address_is_a_public_page
- Test: tests/skills/test_skill_privacy_policy.py::test_the_blank_facts_file_never_passes
- Test: tests/skills/test_skill_privacy_policy.py::test_a_draft_leaves_blank_only_what_the_person_must_say
- Not tested: data collected by compiled plugins or engine modules (D82)

## G110. `forjia watch` shows the run from the files that exist, changes none of them, and serves this game to this computer only

- Test: tests/test_watch.py::test_the_state_follows_the_plan
- Test: tests/test_watch.py::test_a_half_written_plan_keeps_the_last_good_one
- Test: tests/test_watch.py::test_a_plan_of_another_shape_never_breaks_the_page
- Test: tests/test_watch.py::test_failures_name_tasks_qa_cases_and_the_newest_bot_run
- Test: tests/test_watch.py::test_watching_writes_nothing
- Test: tests/test_watch.py::test_nothing_outside_the_pictures_and_the_build_is_served
- Test: tests/test_watch.py::test_a_link_to_a_file_outside_the_game_is_not_served
- Test: tests/test_watch.py::test_another_name_for_this_computer_is_refused
- Test: tests/test_watch.py::test_the_page_asks_for_nothing_from_outside
- Not tested: how the page draws the state in a browser (D84)

## G111. The menu cases and the captures come from the design files: every screen, button and cancel has a route that plays it as a player does, a button that does nothing fails, and what cannot be worked out is named

- Test: tests/test_play_menus.py::test_the_menu_cases_get_a_valid_route_each
- Test: tests/test_play_menus.py::test_the_routes_prove_something_by_the_rules_of_the_qa_check
- Test: tests/test_play_menus.py::test_a_route_somebody_edited_is_never_written_again
- Test: tests/test_play_menus.py::test_dry_run_writes_no_route_and_no_capture
- Test: tests/test_play_menus.py::test_a_case_that_lacks_information_says_what_to_add
- Test: tests/test_play_menus.py::test_a_wrong_menu_input_is_refused
- Test: tests/test_play_menus.py::test_an_entry_with_its_own_start_waits_before_it_presses
- Test: tests/test_play_menus.py::test_a_path_never_goes_through_a_button_that_undoes_something
- Test: tests/test_play_menus.py::test_the_written_routes_win_in_a_browser_game
- Test: tests/test_play_menus.py::test_a_button_that_does_nothing_fails_its_case
- Test: tests/test_play_menus.py::test_every_screen_is_captured_at_every_resolution
- Test: tests/test_play_menus.py::test_a_screen_that_does_not_open_leaves_no_old_picture
- Test: tests/test_play_menus.py::test_a_screen_nobody_can_reach_is_a_problem
- Test: tests/test_play_menus.py::test_a_phone_without_menu_controls_needs_a_browser
- Test: tests/test_play_menus.py::test_other_engines_open_a_window_of_the_asked_size
- Test: tests/test_play_menus.py::test_godot_menus_are_played_and_captured
- Test: tests/test_play_batch.py::test_the_first_drawing_godot_run_ends_before_the_others_start
- Test: tests/skills/test_feature_qa_qa_cases.py::test_a_steady_case_may_first_play_until_its_state_exists
- Not tested: the capture size in Unity and Unreal (D31), and Godot where it is not installed; mechanics and flows are still written by hand (D39)

## G112. A game with a needed step skipped is not delivered: the fun gate has to pass, a skipped fun gate, level or essential task blocks unless another task replaced it, and every other skipped task is named

- Test: tests/skills/test_release_checklist_delivery_gate.py::test_nothing_is_delivered_with_the_plan_undone
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_game_whose_fun_nobody_judged_is_blocked
- Test: tests/skills/test_plan_contents.py::test_essential_tasks_are_replaced_never_cut
- Not tested: whether the reason given for another skipped task is a good one; the gate only shows it (D86)

## G113. In Claude Code and Codex a verdict is the answer a review subagent gave: one nobody gave is refused, one changed later blocks the delivery, and in any other program each verdict is marked as unproven

- Test: tests/skills/test_judge_answers.py::test_a_verdict_nobody_gave_is_refused_where_the_program_shows_the_judges
- Test: tests/skills/test_judge_answers.py::test_the_judges_own_answer_is_recorded_whatever_text_is_given
- Test: tests/skills/test_judge_answers.py::test_where_no_program_shows_the_judges_the_verdict_says_it_is_unproven
- Test: tests/skills/test_judge_answers.py::test_a_judge_whose_answer_could_not_be_read_leaves_the_verdict_unproven
- Test: tests/skills/test_judge_answers.py::test_a_verdict_changed_after_the_judge_gave_it_blocks_the_delivery
- Test: tests/skills/test_judge_answers.py::test_the_fun_scores_are_the_ones_the_judge_gave
- Test: tests/test_flow_sessions.py::test_the_answer_of_a_judge_is_kept_as_it_gave_it
- Test: tests/test_flow_sessions.py::test_an_answer_handed_back_by_tool_is_kept_too
- Test: tests/test_flow_sessions.py::test_a_program_is_said_to_show_its_judges_only_when_it_does
- Test: tests/test_flow_sessions.py::test_the_agent_cannot_write_a_judges_answer
- Not tested: a real Claude Code or Codex session, whether the judge got an impartial order, and the programs with no such hook (D85)

## G114. `forjia engine measure` never calls a game smooth without having drawn it on a graphics card, and keeps the frame limit on

- Test: tests/test_threejs_measure.py::test_a_measure_reports_the_card_and_the_times_of_its_frames
- Test: tests/test_threejs_measure.py::test_a_game_under_its_target_fails
- Test: tests/test_threejs_measure.py::test_a_measure_without_graphics_card_times_says_so
- Test: tests/test_threejs_measure.py::test_a_measure_that_drew_nothing_is_never_a_pass
- Test: tests/test_threejs_measure.py::test_a_measure_has_limits
- Test: tests/test_threejs_measure.py::test_a_measure_dry_run_opens_nothing
- Test: tests/test_threejs_measure.py::test_another_engine_says_how_to_measure
- Test: tests/test_threejs_measure.py::test_the_browser_keeps_the_frame_limit_of_the_persons_screen
- Test: tests/test_threejs_measure.py::test_a_software_renderer_is_refused_before_the_game_opens
- Test: tests/test_threejs_measure.py::test_the_runtime_keeps_one_time_per_frame_only_when_asked
- Test: tests/test_threejs_measure.py::test_a_moment_of_a_slow_card_does_not_move_its_time
- Test: tests/test_threejs_measure.py::test_missing_times_of_the_card_are_said
- Not tested: in CI, a real graphics card; Windows and macOS (D87)

## G115. A paid service never runs without a cap the person gave, nor above what is left of it, and a call whose end nobody saw still counts

- Test: tests/test_services.py::test_nothing_is_bought_without_a_cap
- Test: tests/test_services.py::test_nothing_is_bought_above_what_is_left
- Test: tests/test_services.py::test_a_cap_needs_the_persons_words
- Test: tests/test_services.py::test_a_model_is_bought_recorded_and_counted
- Test: tests/test_services.py::test_a_refunded_call_costs_nothing_and_a_doubtful_one_counts
- Test: tests/test_services.py::test_a_request_without_a_price_is_not_run
- Test: tests/test_services_with_key.py::test_elevenlabs_needs_a_cap_and_a_key
- Test: tests/test_services_with_key.py::test_only_a_sure_refusal_is_free
- Test: tests/test_services_with_key.py::test_nothing_is_drawn_above_the_cap
- Test: tests/test_services_with_key.py::test_a_lost_answer_is_asked_again_with_the_same_key_so_it_is_paid_once
- Test: tests/test_services_with_key.py::test_a_failed_picture_is_free_and_a_lost_one_counts
- Not tested: a real account, and a cost above the estimate Tripo gave, which is reported after it happened (D92)
- Not tested: a real account of ElevenLabs or Retro Diffusion (D93)

## G116. A service key never reaches the game: the sign-in never shows it, the scan never prints it and a build with one inside is refused

- Test: tests/test_services.py::test_the_sign_in_gives_a_page_and_never_a_key
- Test: tests/test_services.py::test_a_key_in_the_game_is_found_and_never_printed
- Test: tests/test_services_with_key.py::test_the_page_takes_the_key_and_the_answer_never_shows_it
- Test: tests/test_services_with_key.py::test_the_page_answers_nobody_else
- Test: tests/test_services_with_key.py::test_a_key_is_kept_out_of_the_game_and_only_this_user_reads_it
- Test: tests/test_services_with_key.py::test_a_password_store_gets_the_key_by_standard_input
- Test: tests/test_services_with_key.py::test_a_redirect_never_carries_the_key_away
- Test: tests/test_services_with_key.py::test_a_stored_key_inside_the_game_is_found
- Test: tests/test_services.py::test_a_game_with_a_key_is_not_built
- Not tested: keys inside compressed packs (D94)
- Not tested: the real Keychain and Secret Service (D93)

## G117. The new rule of a game reaches the hands of the player: it creates a decision, each level plays another consequence of it, and a game that a bot plays the same with the rule taken out is not delivered

- Test: tests/skills/test_signature_rule_signature.py::test_a_rule_the_player_decides_with_passes
- Test: tests/skills/test_signature_rule_signature.py::test_a_rule_that_is_only_told_is_refused
- Test: tests/skills/test_signature_rule_signature.py::test_levels_develop_the_rule
- Test: tests/skills/test_signature_rule_signature.py::test_a_game_that_plays_the_same_without_its_rule_fails
- Test: tests/skills/test_signature_rule_signature.py::test_only_the_person_gives_up_the_rule
- Test: tests/skills/test_signature_rule_signature.py::test_the_plan_carries_the_rule
- Test: tests/skills/test_release_checklist_delivery_gate.py::test_a_rule_that_decorates_the_game_is_not_delivered
- Test: tests/test_flow_guard.py::test_a_searched_idea_needs_its_rule_before_code
- Test: tests/skills/test_signature_rule_signature.py::test_captures_must_show_the_rule_to_a_stranger
- Test: tests/skills/test_signature_rule_signature.py::test_the_judge_sees_the_captures_and_not_what_they_mean
- Test: tests/skills/test_signature_rule_signature.py::test_a_rule_the_look_does_not_serve_needs_no_captures
- Not tested: whether people find the game new or surprising (D95)

## G118. A generated picture becomes a clean sprite: no rim of its background on any ground, one pixel for each painted square, and a doubtful result says so

- Test: tests/skills/test_skill_art_2d_generated.py::test_a_cut_figure_has_no_rim_on_any_ground
- Test: tests/skills/test_skill_art_2d_generated.py::test_white_inside_the_figure_stays_on_a_white_background
- Test: tests/skills/test_skill_art_2d_generated.py::test_cut_out_warns_about_the_colour_and_the_edge
- Test: tests/skills/test_skill_art_2d_generated.py::test_cut_out_refuses_what_it_cannot_cut
- Test: tests/skills/test_skill_art_2d_generated.py::test_painted_squares_come_back_as_the_same_sprite
- Test: tests/skills/test_skill_art_2d_generated.py::test_two_dark_materials_of_another_hue_stay_two
- Test: tests/skills/test_skill_art_2d_generated.py::test_a_transparent_picture_and_the_colours_of_the_game
- Test: tests/skills/test_skill_art_2d_generated.py::test_a_smooth_picture_is_not_taken_for_pixel_art
- Not tested: pictures of many generators (D96)

## G119. A clip moves to the game's own character with each limb where the source has it, whatever the bones are called, and a loop or an export that breaks it is found

- Test: tests/skills/test_blender_rigging_anim.py::test_a_bone_name_gives_its_part_and_side
- Test: tests/skills/test_blender_rigging_anim.py::test_skeletons_with_other_names_and_spines_are_paired_by_body_part
- Test: tests/skills/test_blender_rigging_anim.py::test_an_animal_is_not_taken_for_a_person
- Test: tests/skills/test_blender_rigging_anim.py::test_a_clip_is_found_under_the_name_an_exporter_gives_it
- Test: tests/skills/test_blender_rigging_anim.py::test_real_blender_moves_a_walk_to_another_body_and_checks_it
- Test: tests/skills/test_blender_rigging_anim.py::test_a_bad_cut_is_refused
- Test: tests/skills/test_blender_rigging_anim.py::test_real_blender_cuts_a_loop_out_of_a_long_take
- Test: tests/skills/test_skill_free_assets.py::test_mesh2motion_offers_its_clips_and_never_its_models
- Not tested: hands and feet that touch something (D97)
- Not tested: a motion made by the real Kimodo (D98)

## G120. Reading less loses nothing: what a short reading leaves out is named and one flag away, a long answer says it has more pages, and no order passes through the orchestrator's context

- Test: tests/test_lean_reading.py::test_a_skill_loses_only_the_sections_it_names
- Test: tests/test_lean_reading.py::test_the_rows_of_a_smaller_game_stay
- Test: tests/test_lean_reading.py::test_pages_hold_the_whole_text
- Test: tests/test_lean_reading.py::test_several_files_are_read_in_one_call
- Test: tests/test_lean_reading.py::test_the_context_keeps_every_decision
- Test: tests/test_lean_reading.py::test_a_long_log_is_read_whole_in_pages
- Test: tests/test_lean_reading.py::test_a_program_gets_one_line_and_a_person_an_indented_answer
- Test: tests/skills/test_judge_answers.py::test_the_orchestrator_hands_out_a_command_and_never_the_text_of_an_order
- Test: tests/skills/test_work_orders.py::test_the_guardian_reads_the_notes_without_opening_the_plan
- Test: tests/skills/test_work_orders.py::test_the_rules_only_the_orchestrator_acts_on_stay_in_its_own_file
- Not tested: the tokens of a whole game before and after (D99)

## G121. Every player of the fun gate is played by ForjIA's own bot, which writes its log; the game only advises the next control

- Test: tests/test_play_policies.py::test_a_greedy_player_presses_what_the_game_advises
- Test: tests/test_play_policies.py::test_an_opening_and_a_planned_failure_come_before_the_greedy_play
- Test: tests/test_play_policies.py::test_advice_that_is_missing_or_unknown_is_an_error
- Test: tests/test_play_policies.py::test_a_planned_death_that_pays_is_played_to_the_end
- Test: tests/test_play_policies.py::test_a_planned_death_that_lands_later_is_still_the_plan
- Test: tests/test_play_policies.py::test_a_failure_nobody_planned_is_not_measured_as_one
- Test: tests/skills/test_find_the_fun_bot_mode.py::test_runs_that_broke_are_named_and_not_measured_as_losses
- Test: tests/test_play_policies.py::test_a_slip_is_never_the_advised_control
- Test: tests/test_play_batch.py::test_seeds_play_every_player_that_measures_fun
- Not tested: that the advice is good, or reads only what the screen shows (D75)

## G122. The scripts of every skill run with one command wherever ForjIA is installed, and no page asks for a Python the machine may not have

- Test: tests/test_skill_run.py::test_the_script_keeps_its_output_options_and_exit_code
- Test: tests/test_skill_run.py::test_the_longer_ways_to_name_it_work_too
- Test: tests/test_skill_run.py::test_an_unknown_script_is_bad_input
- Test: tests/test_skill_run.py::test_a_game_with_a_folder_called_skills_does_not_hide_forjia
- Test: tests/test_skill_run.py::test_no_page_of_forjia_calls_python_by_name
- Test: tests/test_skill_run.py::test_a_page_kept_as_its_author_wrote_it_is_read_with_the_command_that_works
- Test: tests/skills/test_task_gate.py::test_every_command_the_plan_runs_exists

## G123. In Claude Code the token report counts what each task spent by itself, once, and keeps nothing of the conversation

- Test: tests/test_tokens_transcripts.py::test_each_agent_counts_for_its_task_and_a_reply_counts_once
- Test: tests/test_tokens_transcripts.py::test_a_task_done_in_the_main_session_is_its_own
- Test: tests/test_tokens_transcripts.py::test_a_session_of_the_folder_above_counts_only_while_it_works_on_this_game
- Test: tests/test_tokens_transcripts.py::test_reading_again_adds_nothing_and_a_deleted_transcript_keeps_its_rows
- Test: tests/test_tokens_transcripts.py::test_a_row_added_by_hand_is_not_counted_twice
- Test: tests/test_tokens_transcripts.py::test_without_transcripts_the_report_is_the_log_as_before
- Not tested: transcripts of a real run (D30)

## G124. The captures of the screens come with a measure of their UI: what the player sees and can press, in the pixels of the capture, and never over a measure the game wrote

- Test: tests/test_play_ui_dumps.py::test_a_page_is_measured_in_the_pixels_of_the_capture
- Test: tests/test_play_ui_dumps.py::test_cells_that_touch_are_one_control
- Test: tests/test_play_ui_dumps.py::test_what_the_player_cannot_see_or_press_is_left_out
- Test: tests/test_play_ui_dumps.py::test_a_godot_screen_is_measured_the_same_way
- Test: tests/test_play_ui_dumps.py::test_the_captures_bring_the_dumps_the_platform_check_reads
- Test: tests/test_play_ui_dumps.py::test_the_density_is_the_plans_phone_or_the_one_a_browser_gives
- Test: tests/test_play_ui_dumps.py::test_a_screen_painted_by_the_game_keeps_the_dump_the_game_wrote
- Not tested: a safe area with a notch (D24)

## G125. A web game that does not use ForjIA's template is built like any other, and is told when it would only work at the root of a site

- Test: tests/test_threejs_build.py::test_a_web_game_that_does_not_use_the_template_is_built_too
- Test: tests/test_threejs_build.py::test_a_project_without_vite_is_told_so_and_not_to_install_it_again

## G126. A core mechanic that does everything a found patent claims does not pass the design, and no doubt about patents is left open in silence at release

- Test: tests/skills/test_skill_patent_check.py::test_a_claim_met_in_full_needs_another_way
- Test: tests/skills/test_skill_patent_check.py::test_the_claims_are_compared_not_the_abstract
- Test: tests/skills/test_skill_patent_check.py::test_every_core_mechanic_needs_a_row
- Test: tests/skills/test_skill_patent_check.py::test_doubts_are_a_warning_in_design_and_a_problem_at_release
- Test: tests/skills/test_skill_patent_check.py::test_an_old_status_is_read_again_before_release
- Test: tests/skills/test_skill_patent_check.py::test_the_plan_checks_patents_before_code_and_before_release
- Not tested: whether a search was good or a claim well read (D102)

## G127. An operation that ForjIA Engine refuses leaves the game as it was, a build never empties a folder of somebody, and one for browsers publishes only what the game reads

- Test: tests/test_forjia_engine_scenes.py::test_a_new_scene_has_the_format_of_the_scenes_of_the_game
- Test: tests/test_forjia_engine.py::test_what_the_engine_refuses_leaves_the_scene_as_it_was
- Test: tests/test_forjia_engine.py::test_an_asset_that_the_engine_refuses_is_not_kept
- Test: tests/test_forjia_engine.py::test_a_script_that_does_not_compile_is_taken_away
- Test: tests/test_forjia_engine.py::test_build_never_empties_a_folder_of_somebody
- Test: tests/test_forjia_engine_web.py::test_a_build_for_browsers_publishes_only_what_the_game_reads
- Test: tests/test_forjia_engine_web.py::test_a_build_for_browsers_never_empties_a_folder_of_somebody
- Not tested: the same with the real engine on every pull request (D105)

## G128. An asset with no licence that gives permission, a bought one with no proof, and a file nobody can say where it comes from do not pass the release check

- Test: tests/skills/test_skill_asset_production_plan.py::test_an_external_asset_with_no_real_permission_is_refused
- Test: tests/skills/test_skill_asset_production_plan.py::test_a_licence_that_is_not_open_needs_its_proof_once_the_file_is_in_the_project
- Test: tests/skills/test_skill_asset_production_plan.py::test_open_licences_need_no_proof
- Test: tests/skills/test_skill_asset_production_plan.py::test_a_file_that_no_row_covers_is_refused
- Not tested: whether an asset resembles a character, logo or song of someone else, or whether the row tells the truth (D110)

## G129. The bot plays a ForjIA Engine game with the player's controls, and a game that stops is an engine error

- Test: tests/test_forjia_engine.py::test_the_bot_starts_the_game_with_its_sounds_and_the_size_of_the_route
- Test: tests/test_forjia_engine.py::test_the_bot_does_not_start_a_game_that_does_not_compile
- Test: tests/test_forjia_engine.py::test_a_game_that_stopped_is_an_error_of_the_log
- Test: tests/test_forjia_engine.py::test_an_open_menu_of_the_engine_is_the_screen_that_the_bot_sees
- Test: tests/test_play.py::test_what_goes_away_when_the_player_touches_it_was_reached
- Test: tests/skills/test_plan_fits_together.py::test_a_plan_does_not_promise_what_forjia_engine_cannot_deliver
- Test: tests/test_forjia_engine.py::test_a_folder_too_long_for_windows_is_refused_before_anything_is_written
- Not tested: a whole game (D104)

## G130. A limit in what the person asks is told at the kickoff with a way forward, and what cannot be built is never accepted as asked

- Test: tests/skills/test_skill_viability_check.py::test_a_limit_comes_with_a_way_forward
- Test: tests/skills/test_skill_viability_check.py::test_the_person_answers_every_limit
- Test: tests/skills/test_skill_viability_check.py::test_they_may_keep_anything_but_the_impossible
- Test: tests/skills/test_skill_viability_check.py::test_what_always_carries_weight_needs_its_row
- Test: tests/skills/test_skill_viability_check.py::test_a_new_brief_says_that_its_asks_were_judged
- Test: tests/skills/test_skill_viability_check.py::test_the_report_says_what_was_told_and_what_was_true
- Test: tests/skills/test_skill_viability_check.py::test_every_way_in_judges_the_ask
- Not tested: whether a verdict is right, or how a model says it (D112)

## G131. Every way into ForjIA asks for brief and precise answers to the person, and none lets brevity hide what they must know

- Test: tests/test_answer_rule.py::test_every_way_in_asks_for_brief_answers
- Test: tests/test_answer_rule.py::test_brevity_never_hides_what_the_person_must_know
- Test: tests/test_answer_rule.py::test_the_words_given_for_the_person_are_brief
- Not tested: how long the answers of a model are in a real conversation (D113)

## G132. A rule that is already written can be looked for among the known rules of shipped games, and a search that fails or finds nothing never says that the rule is new

- Test: tests/skills/test_signature_rule_known_rules.py::test_a_known_rule_is_found_with_its_games
- Test: tests/skills/test_signature_rule_known_rules.py::test_nothing_found_does_not_say_the_rule_is_new
- Test: tests/skills/test_signature_rule_known_rules.py::test_without_the_catalogue_nothing_was_searched
- Test: tests/skills/test_signature_rule_known_rules.py::test_the_copy_on_disk_saves_the_download_and_serves_offline
- Test: tests/skills/test_signature_rule_known_rules.py::test_the_catalogue_comes_after_the_ideas
- Not tested: a rule told in words the catalogue does not use, and the real site (D114)

## G133. A decision that changes replaces the old one, every reader gets only what is in force, and no worker decides against an answer of the person

- Test: tests/test_decisions.py::test_a_later_choice_of_the_same_task_replaces_the_earlier_one
- Test: tests/test_decisions.py::test_two_tasks_answer_the_same_question_each_for_itself
- Test: tests/test_decisions.py::test_a_worker_cannot_decide_against_the_person
- Test: tests/test_decisions.py::test_the_context_gives_only_what_is_in_force
- Test: tests/test_decisions.py::test_both_readers_agree_on_what_is_in_force
- Test: tests/test_decisions.py::test_the_log_check_sees_a_contradiction
- Test: tests/test_decisions.py::test_a_judge_is_sent_to_what_the_person_decided
- Test: tests/test_decisions.py::test_the_hooks_ask_to_record_and_to_read_decisions
- Not tested: whether a model records what the person says in the chat, or sees a contradiction written as another question (D115)

## G134. A graphics card counts as real only when it is not a software renderer, a picture that came out wrong proves nothing, and without a real card the cause and the fix are said

- Test: tests/test_graphics.py::test_a_card_counts_only_when_it_is_real
- Test: tests/test_graphics.py::test_a_card_that_drew_is_told_from_one_that_is_only_listed
- Test: tests/test_graphics.py::test_a_wrong_picture_is_never_a_proof
- Test: tests/test_graphics.py::test_software_without_a_window_is_not_told_as_a_slow_game
- Test: tests/test_graphics.py::test_a_card_without_a_driver_says_what_to_install
- Test: tests/test_graphics.py::test_the_real_driver_of_this_computer_is_asked
- Test: tests/test_monitor.py::test_nvidia_smi_and_what_a_card_does_not_measure
- Test: tests/test_monitor.py::test_a_computer_that_gives_no_reading_says_so
- Not tested: real cards in CI (D116)

## G135. What the person denies is not done by the commands or the MCP tools, and an agent whose hooks run cannot allow it again

- Test: tests/test_access.py::test_everything_is_allowed_until_the_person_denies_it
- Test: tests/test_access.py::test_a_game_can_be_limited_alone
- Test: tests/test_access.py::test_no_operation_starts_a_game_that_may_not_run
- Test: tests/test_access.py::test_blender_and_the_network_obey_too
- Test: tests/test_access.py::test_a_broken_file_denies_and_never_allows
- Test: tests/test_access.py::test_an_agent_cannot_allow_again
- Test: tests/skills/test_skill_free_assets_files.py::test_a_site_the_person_denied_is_not_asked
- Not tested: an agent that writes the file with a program of its own (D117)

## G136. An asset comes only from a known site, is what its name says, stays inside the game and enters its list with licence, author and address

- Test: tests/skills/test_skill_free_assets_files.py::test_only_the_sites_of_the_sources_are_asked
- Test: tests/skills/test_skill_free_assets_files.py::test_a_redirect_to_another_site_is_refused
- Test: tests/skills/test_skill_free_assets_files.py::test_a_page_with_the_name_of_a_file_is_refused
- Test: tests/skills/test_skill_free_assets_files.py::test_a_file_that_is_not_the_listed_one_is_refused
- Test: tests/skills/test_skill_free_assets_files.py::test_an_archive_cannot_write_outside_its_folder
- Test: tests/skills/test_skill_free_assets_files.py::test_sketchfab_takes_only_licences_that_let_sell_and_change
- Test: tests/skills/test_skill_free_assets_files.py::test_sketchfab_needs_a_token_and_sends_it_to_nobody_else
- Test: tests/skills/test_skill_free_assets_files.py::test_one_source_takes_the_same_kinds_as_all
- Test: tests/test_assets_bank.py::test_a_download_stays_inside_the_game
- Test: tests/test_assets_bank.py::test_the_licences_say_who_to_name_and_what_cannot_be_sold
- Not tested: a download of Sketchfab with a real account (D118)

## G137. A profile comes only from measures on a real card, with room to spare, and says what holds the game back when a target does not fit

- Test: tests/test_engine_speed.py::test_a_profile_gives_the_largest_resolution_that_fits_with_room_to_spare
- Test: tests/test_engine_speed.py::test_a_profile_stops_at_the_first_resolution_that_is_too_much
- Test: tests/test_engine_speed.py::test_software_gives_no_profile
- Test: tests/test_engine_speed.py::test_too_few_pictures_for_the_slowest_one_per_cent_are_said
- Test: tests/test_engine_speed.py::test_which_part_the_other_waits_for
- Test: tests/test_engine_speed.py::test_forjia_engine_joins_the_picture_and_the_play
- Not tested: a whole game and other cards (D119)

## G138. A video of ForjIA Engine has every picture of the play and its sound, or there is no video

- Test: tests/test_engine_speed.py::test_a_video_has_every_picture_and_the_sound
- Test: tests/test_engine_speed.py::test_a_video_stops_at_the_first_picture_that_fails
- Test: tests/test_engine_speed.py::test_a_video_has_limits
- Not tested: the real engine and FFmpeg in CI (D119)

## G139. The same species and seed grow the same tree, as a GLB that any engine reads, and a wrong value is named

- Test: tests/skills/test_vegetation_foliage_grow_tree.py::test_the_same_seed_gives_the_same_tree_and_another_seed_another
- Test: tests/skills/test_vegetation_foliage_grow_tree.py::test_every_number_of_the_glb_is_in_range
- Test: tests/skills/test_vegetation_foliage_grow_tree.py::test_less_detail_is_the_same_tree_with_fewer_triangles
- Test: tests/skills/test_vegetation_foliage_grow_tree.py::test_neighbours_take_the_light_of_each_other
- Test: tests/skills/test_vegetation_foliage_grow_tree.py::test_a_wrong_species_is_refused_by_name
- Test: tests/skills/test_vegetation_foliage_leaf_sheet.py::test_each_leaf_gets_its_cell_and_no_light_rim
- Not tested: how the trees look in an engine (D121)

## G140. A land shaped by water and its plants come the same from the same seed, their files agree, and nothing grows on a cliff, in a stream or in the sea

- Test: tests/skills/test_terrain_systems_shape_land.py::test_the_same_seed_gives_the_same_land_and_another_seed_another
- Test: tests/skills/test_terrain_systems_shape_land.py::test_the_picture_and_the_maps_say_the_same_height
- Test: tests/skills/test_terrain_systems_shape_land.py::test_rain_cuts_valleys_that_carry_water_to_the_border
- Test: tests/skills/test_terrain_systems_shape_land.py::test_waves_eat_the_shore
- Test: tests/skills/test_terrain_systems_shape_land.py::test_the_tiles_meet_and_cover_the_land
- Test: tests/skills/test_vegetation_foliage_place_plants.py::test_the_same_seed_gives_the_same_plants_and_another_seed_others
- Test: tests/skills/test_vegetation_foliage_place_plants.py::test_no_plant_on_a_cliff_or_in_a_stream
- Test: tests/skills/test_vegetation_foliage_place_plants.py::test_a_plant_that_needs_light_does_not_live_under_the_trees
- Test: tests/skills/test_vegetation_foliage_place_plants.py::test_it_reads_what_shape_land_writes
- Not tested: how they look in an engine, and the same seed on another kind of processor (D122)

## G141. A bot round shows the options and the setups that win more or less, with how sure it is

- Test: tests/skills/test_find_the_fun_win_rates.py::test_an_option_picked_as_often_as_the_others_shows_that_it_wins
- Test: tests/skills/test_find_the_fun_win_rates.py::test_a_run_that_lasts_longer_does_not_make_its_options_look_good
- Test: tests/skills/test_find_the_fun_win_rates.py::test_a_useless_option_offered_among_few_to_strong_runs_is_not_called_strong
- Test: tests/skills/test_find_the_fun_win_rates.py::test_few_runs_give_no_rate
- Test: tests/skills/test_find_the_fun_win_rates.py::test_each_setup_is_measured_for_each_policy_apart
- Test: tests/skills/test_find_the_fun_win_rates.py::test_a_wrong_setup_is_named
- Not tested: that the greedy bot of a game picks its options at random, which its hooks decide (D123)

## G142. The behaviour of characters is checked in the running game: who is stuck, goes round, dithers, sees through walls or never appears is named

- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_a_stuck_character_is_named_in_any_unit
- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_circling_a_point_is_a_problem_and_a_patrol_is_not
- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_changing_its_mind_all_the_time_is_a_problem
- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_seeing_through_a_wall_needs_a_reason
- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_who_was_never_met_is_named
- Test: tests/skills/test_ai_behavior_design_check_ai_run.py::test_runs_that_say_nothing_do_not_pass
- Test: tests/test_play.py::test_the_log_says_what_each_character_does
- Test: tests/test_godot_navigation.py::test_a_walker_that_sees_through_the_wall_is_caught
- Not tested: other engines than Godot, and hooks that do not tell the truth (D124)

## G143. The checks of characters demand that they can be read and answered, never a list of states

- Test: tests/skills/test_ai_behavior_design_check_ai_spec.py::test_the_shape_of_a_character_is_free
- Test: tests/skills/test_ai_behavior_design_check_ai_spec.py::test_a_group_says_how_its_fight_is_read

## G144. A game with characters that do not fight gets a task for them, and their plan holds together before it is built

- Test: tests/skills/test_game_tech.py::test_each_kind_of_game_gets_its_skills
- Test: tests/skills/test_npc_daily_life_check_npcs.py::test_each_mistake_is_named
- Not tested: whether their life is worth watching (D125)

## G145. The Godot navigation pattern works in the real engine, and its check tells a level where everyone arrives from one where somebody cannot

- Test: tests/test_godot_navigation.py::test_the_walker_goes_round_the_wall_and_its_behaviour_passes
- Test: tests/test_godot_navigation.py::test_a_goal_nobody_can_reach_ends_as_blocked
- Test: tests/test_godot_navigation.py::test_the_check_tells_a_good_level_from_a_bad_one
- Test: tests/test_godot_navigation.py::test_the_check_reads_2d_too
- Not tested: zones side by side and rebakes in play (D126)

## G146. Another program opens a ForjIA Engine game for a person only when it can keep what they play, and its files have no mistakes

- Test: tests/test_forjia_engine_players.py::test_another_program_learns_how_to_open_the_game_for_a_person
- Test: tests/test_forjia_engine.py::test_the_real_engine_compiles_plays_and_tests_a_new_game

## G147. In a program that sends requests one at a time, a change asked for in the middle of a run ends when it is done, and a run that the person continues is held as always

- Test: tests/test_flow_requests.py::test_a_request_in_the_middle_of_a_run_may_end
- Test: tests/test_flow_requests.py::test_a_run_that_the_person_continues_is_held
- Test: tests/test_flow_requests.py::test_what_the_agents_program_sends_does_not_change_the_request
- Test: tests/test_flow_requests.py::test_a_game_that_is_being_started_is_held
- Test: tests/test_flow_requests.py::test_the_answer_to_a_phase_stop_goes_on_with_the_run
- Test: tests/test_flow_requests.py::test_without_the_variable_nothing_changes
- Test: tests/test_flow_requests.py::test_code_still_waits_for_the_design
- Test: tests/test_flow_requests.py::test_several_games_in_a_folder_do_not_mix_the_request
- Test: tests/test_flow_requests.py::test_without_a_plan_only_a_new_game_is_being_started
- Test: tests/test_flow_requests.py::test_a_summary_of_the_conversation_keeps_what_the_turn_was
- Test: tests/test_flow_requests.py::test_the_agent_cannot_write_what_the_person_said
- Not tested: a real agent started by ForjIA Editor, which does not set the variable yet (D128)

## G148. A program that shows a game gets ForjIA's own verdict of each level, the same that the played stage uses

- Test: tests/test_flow_levels.py::test_each_level_has_the_verdict_of_the_played_stage
- Test: tests/test_flow_levels.py::test_a_file_that_cannot_be_read_hides_only_the_levels
- Test: tests/test_flow_levels.py::test_a_run_that_goes_away_while_it_is_read_keeps_the_stages
- Test: tests/test_flow_levels.py::test_a_run_of_several_routes_is_found_in_its_batch
- Test: tests/test_flow_levels.py::test_a_game_without_levels_says_none

## G149. What ForjIA Editor reads in the folder of a game keeps its fields, its names and its meaning

- Test: tests/test_editor_contract.py::test_a_new_plan_has_what_the_editor_reads
- Test: tests/test_editor_contract.py::test_the_names_of_a_plan_are_the_ones_that_the_contract_lists
- Test: tests/test_editor_contract.py::test_the_result_of_a_play_has_what_the_editor_reads
- Test: tests/test_editor_contract.py::test_the_levels_have_what_the_editor_reads
- Test: tests/test_editor_contract.py::test_the_game_file_has_what_the_editor_reads
- Test: tests/test_editor_contract.py::test_the_stages_have_what_the_editor_reads
- Test: tests/test_editor_contract.py::test_the_verdict_of_each_level_has_what_the_editor_reads
- Not tested: ForjIA Editor itself reading these files; its own tests use a copy of a game (D129)

## G150. An animated sprite is checked pixel by pixel: stray pixels, parts that change and feet that slide are found, and the artist's times in Aseprite are kept

- Test: tests/skills/test_skill_art_2d_motion.py::test_a_loose_pixel_and_a_pinhole_are_found_where_they_are
- Test: tests/skills/test_skill_art_2d_motion.py::test_what_touches_by_a_corner_or_opens_to_the_outside_is_no_speck
- Test: tests/skills/test_skill_art_2d_motion.py::test_a_part_that_changes_is_found_and_one_that_travels_is_allowed
- Test: tests/skills/test_skill_art_2d_motion.py::test_one_repainted_pixel_is_counted_and_shown
- Test: tests/skills/test_skill_art_2d_motion.py::test_the_colour_under_clear_pixels_does_not_count
- Test: tests/skills/test_skill_art_2d_motion.py::test_a_planted_foot_passes_at_its_speed_and_slides_at_another
- Test: tests/skills/test_skill_art_2d_motion.py::test_uneven_steps_fit_no_speed_unless_the_times_are_uneven_too
- Test: tests/skills/test_skill_art_2d_motion.py::test_without_places_it_lists_what_touches_the_ground
- Test: tests/skills/test_skill_art_2d_motion.py::test_the_ready_strides_have_a_speed_at_which_no_foot_slides
- Test: tests/skills/test_skill_art_2d_motion.py::test_bad_questions_are_refused
- Test: tests/skills/test_skill_art_2d_motion.py::test_times_and_tags_of_an_aseprite_file_are_kept
- Test: tests/skills/test_skill_art_2d_motion.py::test_an_export_keeps_its_times_and_the_place_of_trimmed_frames
- Test: tests/skills/test_skill_art_2d_motion.py::test_a_damaged_or_wrong_file_is_refused_and_nothing_is_written
- Not tested: files saved by Aseprite itself and art drawn by people (D130)
