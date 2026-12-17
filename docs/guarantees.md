# Guarantees

Each guarantee is a sentence a test can prove. `scripts/check_guarantees.py` fails CI when a
guarantee has no test, when a named test does not exist, or when a `Planned` or `Not tested` line
names a debt row that is not in [debt.md](debt.md).
Format: `- Test: path::test_name`, `- Planned: what (D<n>)` or `- Not tested: what (D<n>)`.

## G1. Uninstall removes only what install added

- Test: tests/test_install.py::test_install_and_uninstall_restore_state
- Test: tests/test_install.py::test_foreign_skill_folder_is_never_replaced
- Test: tests/test_install.py::test_preexisting_link_is_not_owned
- Test: tests/test_install.py::test_project_uninstall_keeps_user_scope_mcp
- Test: tests/test_config_files.py::test_backup_never_overwrites_a_different_backup
- Not tested: a copied skill folder edited by the user is removed on uninstall (D1)

## G2. Every command answers with one JSON envelope and a documented exit code

- Test: tests/test_envelope.py::test_ok_envelope_has_exactly_the_contract_keys
- Test: tests/test_envelope.py::test_errors_map_to_exit_codes
- Test: tests/test_envelope.py::test_cli_bad_input_exit_code
- Test: tests/test_engines.py::test_missing_engine_binary_is_exit_3
- Test: tests/test_engines.py::test_godot_logs_without_project_is_bad_input
- Test: tests/test_install.py::test_damaged_manifest_is_bad_input

## G3. A dry run writes and launches nothing

- Test: tests/test_project.py::test_init_dry_run_writes_nothing
- Test: tests/test_install.py::test_copy_mode_and_dry_run
- Test: tests/test_engines.py::test_dry_run_does_not_launch

## G4. Creating an engine project never overwrites existing files

- Test: tests/test_engines.py::test_project_create_uses_name_not_current_folder
- Test: tests/test_engines.py::test_godot_create_keeps_existing_files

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
