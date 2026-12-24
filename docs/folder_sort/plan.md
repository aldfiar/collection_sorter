# Folder Sort Command — Implementation Plan

## Feature

A `collection-sorter sort <source_dir>` command that organizes loose files in a directory by grouping them into subfolders based on name similarity.

## Problem

Large download directories contain hundreds of files with naming patterns like `Author Name #123.zip` alongside existing collection folders. Manual organization is tedious and error-prone, especially with duplicate downloads (e.g., `file #25.zip`, `file #25(1).ts0RuBna.zip.part`, `file #25(1).zip`).

## Solution

Automate sorting with these rules:

1. **Root name extraction**: Parse filenames to extract collection name by stripping `#N` issue numbers, `(N)` duplicate indicators, hash suffixes, `.part` suffixes, and archive extensions.
2. **Folder matching**: Match extracted root names to existing subfolders (exact then prefix match with separator boundary).
3. **Duplicate resolution**: Within each group, keep the largest valid archive and delete incomplete/duplicate downloads.
4. **Unarchive**: Optionally extract all archives after sorting.

## Architecture

Follows existing project patterns:
- **CLI** (`cli.py`): Click command with `--unarchive` flag
- **Dispatch** (`cli_patterns/__init__.py`): `handle_sort_command()`
- **Handler** (`cli_handlers/sort_handler.py`): `SortCommandHandler` extends `CommandHandler`
- **Processor** (`templates/processors/sort.py`): `SortProcessor` with core algorithms
- **Config** (`config_models.py`): `SortConfig` Pydantic model

## Usage

```bash
# Sort files into subfolders
collection-sorter sort ~/Downloads/collection

# Sort and extract archives
collection-sorter sort ~/Downloads/collection --unarchive

# Dry run (preview changes)
collection-sorter sort ~/Downloads/collection --dry-run

# With verbose output
collection-sorter sort ~/Downloads/collection -v
```

## Files Created

| File | Purpose |
|------|---------|
| `collection_sorter/templates/processors/sort.py` | Core processor with all algorithms |
| `collection_sorter/cli_handlers/sort_handler.py` | CLI command handler |
| `tests/templates/processors/test_sort.py` | 43 unit/integration tests |
| `tests/cli_handlers/test_sort_handler.py` | 6 handler tests |
| `docs/folder_sort/plan.md` | This file |
| `docs/folder_sort/todo.md` | Implementation checklist |

## Files Modified

| File | Change |
|------|--------|
| `collection_sorter/config/config_models.py` | Added `SortConfig` model |
| `collection_sorter/cli.py` | Added `sort` Click command |
| `collection_sorter/cli_patterns/__init__.py` | Added `handle_sort_command()` |
| `collection_sorter/cli_handlers/__init__.py` | Added `SortCommandHandler` export |
| `collection_sorter/templates/processors/__init__.py` | Added `SortProcessor` export |
