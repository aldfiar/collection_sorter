# Folder Sort Command — TODO

## Status: Complete

## Completed

- [x] Add `SortConfig` to `config/config_models.py`
- [x] Create `SortProcessor` in `templates/processors/sort.py`
  - [x] Root name extraction algorithm (`_extract_root_name`)
  - [x] Folder matching algorithm (`_match_to_folder`)
  - [x] Duplicate resolution algorithm (`_resolve_duplicates`)
  - [x] Archive extraction (`_unarchive_folders`)
  - [x] Full workflow (`_execute_implementation`)
- [x] Create `SortCommandHandler` in `cli_handlers/sort_handler.py`
- [x] Add `sort` CLI command in `cli.py`
- [x] Add `handle_sort_command` dispatch in `cli_patterns/__init__.py`
- [x] Update `__init__.py` exports (handlers, processors)
- [x] Write processor unit tests (43 tests)
- [x] Write handler tests (6 tests)
- [x] Write feature documentation

## Test Coverage

- 49 tests total (43 processor + 6 handler)
- Root name extraction: 14 test cases
- Folder matching: 8 test cases
- Duplicate resolution: 6 test cases
- Full workflow integration: 8 test cases
- Unarchive option: 3 test cases
- Invalid input: 3 test cases
- Complex realistic scenario: 1 test case
- Handler: 6 tests (basic, dry_run, unarchive, invalid, click_context)
