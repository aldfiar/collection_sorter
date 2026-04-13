# Collection Sorter Usage Guide

This guide provides detailed information on how to use Collection Sorter effectively.

## Command Reference

### Global Options

These options are available for all commands:

```
--config PATH                Path to config file
-v, --verbose                Enable verbose output
--log-file PATH              Path to log file
--log-level [DEBUG|INFO|WARNING|ERROR|CRITICAL]
                            Log level
-i, --interactive            Enable interactive mode with confirmation prompts
--dry-run                    Simulate operations without making changes
--duplicate-strategy [skip|rename_new|rename_existing|overwrite|move_to_duplicates|ask]
                            Strategy for handling duplicate files
--duplicates-dir PATH        Directory to move duplicate files to
--version                    Show version and exit
--help                       Show help message and exit
```

### Generate Configuration Command

```
collection-sorter generate-config [OPTIONS]
```

The generate-config command creates a configuration template with default values.

**Options:**
- `-f, --format [yaml|json|toml]`: Output format for the configuration template (default: yaml)
- `-o, --output PATH`: Output file for the configuration template (if not specified, prints to stdout)

**Example:**
```bash
collection-sorter generate-config -f yaml -o ~/.config/collection_sorter/config.yaml
```

This command will:
1. Generate a configuration template in YAML format
2. Save it to the specified file path

### Manga Sorting Command

```
collection-sorter manga [OPTIONS] SOURCES...
```

The manga command organizes manga collections into a standardized structure, detecting series names, chapters, and volumes.

**Options:**
- `-d, --destination PATH`: Output directory
- `-a, --archive`: Create archives of sorted collections
- `-m, --move`: Remove source files after processing

**Example:**
```bash
collection-sorter manga ~/Downloads/manga -d ~/Manga -a -i
```

This command will:
1. Process all manga in the `~/Downloads/manga` directory
2. Sort and organize them into the `~/Manga` directory
3. Create archives for each series
4. Use interactive mode to confirm actions

### Batch Renaming Command

```
collection-sorter rename [OPTIONS] SOURCES...
```

The rename command renames files based on predefined patterns, with support for various media types.

**Options:**
- `-d, --destination PATH`: Output directory
- `-a, --archive`: Create archives of renamed files
- `-m, --move`: Remove source files after processing

**Example:**
```bash
collection-sorter rename ~/Music/Unsorted -d ~/Music/Organized --dry-run
```

This command will:
1. Identify files in `~/Music/Unsorted`
2. Show what renames would be performed without making changes (dry run)
3. Preview the reorganization into `~/Music/Organized`

### Archive Creation Command

```
collection-sorter zip [OPTIONS] SOURCES...
```

The zip command creates archives from collections, with options for nested archiving.

**Options:**
- `-d, --destination PATH`: Output directory
- `-a, --archive`: Create nested archives
- `-m, --move`: Remove source files after processing

**Example:**
```bash
collection-sorter zip ~/Documents/Projects -d ~/Backups -a -m
```

This command will:
1. Create ZIP archives for all directories in `~/Documents/Projects`
2. Store the archives in `~/Backups`
3. Create nested archives (with `-a` flag)
4. Remove the original source files after successful archiving

### Video Renaming Command

```
collection-sorter video [OPTIONS] SOURCES...
```

The video command standardizes video filenames based on patterns, supporting various formats.

**Options:**
- `-d, --destination PATH`: Output directory
- `-a, --archive`: Create archives of processed files
- `-m, --move`: Remove source files after processing

**Example:**
```bash
collection-sorter video ~/Videos/Shows -v
```

This command will:
1. Process video files in `~/Videos/Shows`
2. Standardize their filenames according to recognized patterns
3. Show verbose output during processing

## Advanced Usage

### Configuration Files

Create a configuration file to store default settings. The configuration is organized in sections:

```yaml
# ~/.config/collection_sorter/config.yaml

# Core collection processing configuration
collection:
  destination: ~/Organized
  archive: true
  move: false
  dry_run: false
  duplicate_strategy: rename_new
  duplicates_dir: ~/Duplicates

# Logging configuration
logging:
  verbose: false
  log_file: ~/.collection_sorter.log
  log_level: INFO

# User interface configuration
ui:
  interactive: true
  progress_bars: true
  color_output: true

# Command-specific settings
manga:
  author_folders: false
  template: null

video:
  subtitle_extensions:
    - .srt
    - .sub
    - .ass
  video_extensions:
    - .mp4
    - .mkv
    - .avi
    - .mov

rename:
  patterns: {}
  recursive: true

zip:
  nested: false
  compression_level: 6
```

### Environment Variables

You can also set configuration through environment variables prefixed with `COLLECTION_SORTER_`:

```bash
export COLLECTION_SORTER_COLLECTION_DESTINATION=~/Organized
export COLLECTION_SORTER_COLLECTION_ARCHIVE=true
export COLLECTION_SORTER_COLLECTION_MOVE=false
export COLLECTION_SORTER_UI_INTERACTIVE=true
```

### Logging

Configure detailed logging to a file:

```bash
collection-sorter manga ~/Downloads/manga --log-file ~/logs/collection_sorter.log --log-level DEBUG
```

### Interactive Mode with Progress Bars

For the best user experience with rich output:

```bash
collection-sorter rename ~/Downloads/various -i -v
```

This will:
1. Show rich progress bars during processing
2. Ask for confirmation before making changes
3. Provide detailed output during operation

### Dry Run Mode

Preview changes without modifying files:

```bash
collection-sorter zip ~/Important/Documents --dry-run
```

This allows you to:
1. See exactly what would be archived
2. Verify the operations before committing to them
3. Ensure no unexpected changes will occur

### Handling Duplicates

Specify how to handle duplicate files:

```bash
collection-sorter rename ~/Downloads/Photos -d ~/Pictures --duplicate-strategy rename_new
```

Available strategies:
- `skip`: Skip duplicate files
- `rename_new`: Rename the new file (e.g., adds a number suffix)
- `rename_existing`: Rename the existing file
- `overwrite`: Replace the existing file
- `move_to_duplicates`: Move duplicates to a separate directory
- `ask`: Prompt for action when a duplicate is found

When using `move_to_duplicates`, specify the directory:

```bash
collection-sorter rename ~/Downloads/Photos -d ~/Pictures --duplicate-strategy move_to_duplicates --duplicates-dir ~/Duplicates
```