"""
Sort processor for Collection Sorter.

Organizes loose files in a directory into subfolders by extracting root names
from filenames and matching them to existing folders or creating new ones.
Handles duplicate resolution and optional archive extraction.
"""

import logging
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from collection_sorter.files.duplicates import DuplicateHandler
from collection_sorter.result import ErrorType, OperationError, Result

logger = logging.getLogger("processors.sort")

# Regex patterns for root name extraction
DUPLICATE_INDEX_PATTERN = re.compile(r"\(\d+\)$")
# Issue number possibly followed by a set title ("#321 - Monochrome Maid"):
# everything from the issue number to the end is stripped for root naming
ISSUE_TITLE_PATTERN = re.compile(r"\s*#\d+(,\d+)*.*$")
# Non-anchored search used to locate the issue number anywhere in a name
ISSUE_SEARCH_PATTERN = re.compile(r"#\d+(,\d+)*")
HASH_SUFFIX_PATTERN = re.compile(r"\.[a-zA-Z0-9]{7,10}$")
ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".tar.gz"}


class SortProcessor:
    """Processor that sorts loose files into subfolders by name similarity.

    Algorithm:
    1. Scan source directory for existing subfolders and loose items
    2. Extract root names from each loose item
    3. Match root names to existing subfolders (exact then prefix match)
    4. Group files by their target folder
    5. Within each group, resolve duplicates (keep largest valid archive)
    6. Move surviving files into target folders
    7. Optionally extract all archives in target folders
    """

    def __init__(
        self,
        source_path: Path,
        dry_run: bool = False,
        interactive: bool = False,
        unarchive: bool = False,
        archives_only: bool = False,
        archive_extensions: Optional[List[str]] = None,
        duplicate_handler: Optional[DuplicateHandler] = None,
    ):
        """Initialize the sort processor.

        Args:
            source_path: Directory containing files to sort
            dry_run: If True, simulate without making changes
            interactive: If True, prompt for confirmations
            unarchive: If True, extract archives after sorting
            archives_only: If True, process only archive files and
                leave other loose files untouched
            archive_extensions: Recognized archive extensions
            duplicate_handler: Handler for duplicate files
        """
        self.source_path = Path(source_path)
        self.dry_run = dry_run
        self.interactive = interactive
        self.unarchive = unarchive
        self.archives_only = archives_only
        self.archive_extensions: Set[str] = set(
            archive_extensions or [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"]
        )
        self.duplicate_handler = duplicate_handler

    def execute(self) -> Result[Dict[str, Any], List[OperationError]]:
        """Execute the sort operation.

        Returns:
            Result with statistics or list of errors
        """
        try:
            if not self.source_path.is_dir():
                error = OperationError(
                    type=ErrorType.VALIDATION_ERROR,
                    message=f"Source path is not a directory: {self.source_path}",
                    path=str(self.source_path),
                )
                return Result.failure([error])

            return self._execute_implementation()
        except Exception as e:
            error = OperationError(
                type=ErrorType.OPERATION_FAILED,
                message=f"Sort operation failed: {str(e)}",
                path=str(self.source_path),
                source_exception=e,
            )
            return Result.failure([error])

    def _execute_implementation(self) -> Result[Dict[str, Any], List[OperationError]]:
        """Core sort implementation.

        Returns:
            Result with statistics or list of errors
        """
        errors: List[OperationError] = []
        stats = {
            "files_moved": 0,
            "files_deleted": 0,
            "folders_created": 0,
            "archives_extracted": 0,
        }

        # Step 1: Scan directory
        existing_folders, loose_items = self._scan_directory()

        logger.info(
            f"Found {len(existing_folders)} existing folders, "
            f"{len(loose_items)} loose items"
        )

        # Step 2: Extract root names and group items
        target_groups = self._group_by_target(loose_items, existing_folders)

        # Step 3: Process each group
        all_target_folders: List[Path] = []
        for target_key, items in target_groups.items():
            target_path = self._resolve_target_path(target_key, existing_folders)
            if not target_path.exists():
                if not self.dry_run:
                    target_path.mkdir(parents=True, exist_ok=True)
                stats["folders_created"] += 1
                logger.info(f"Creating new folder: {target_path}")

            all_target_folders.append(target_path)

            # Resolve duplicates
            to_keep, to_delete = self._resolve_duplicates(items)

            # Execute deletions and moves
            del_errors = self._delete_items(to_delete)
            errors.extend(del_errors)
            stats["files_deleted"] += len(to_delete) - len(del_errors)

            move_errors = self._move_items(to_keep, target_path)
            errors.extend(move_errors)
            stats["files_moved"] += len(to_keep) - len(move_errors)

        # Step 4: Unarchive if requested
        if self.unarchive:
            extracted, unarchive_errors = self._unarchive_folders(all_target_folders)
            stats["archives_extracted"] = extracted
            errors.extend(unarchive_errors)

        if errors and not stats["files_moved"]:
            return Result.failure(errors)

        stats["success"] = True
        stats["errors"] = errors
        return Result.success(stats)

    def _group_by_target(
        self, loose_items: List[Path], existing_folders: Dict[str, Path]
    ) -> Dict[str, List[Path]]:
        """Group loose items by their target folder key.

        Args:
            loose_items: Items to group
            existing_folders: Existing folder mapping

        Returns:
            Dict mapping target key to list of items
        """
        target_groups: Dict[str, List[Path]] = {}
        for item in loose_items:
            root_name = self._extract_root_name(item.name)
            if not root_name:
                logger.warning(f"Could not extract root name from: {item.name}")
                continue

            target_folder = self._match_to_folder(root_name, existing_folders)
            target_key = str(target_folder) if target_folder else root_name

            if target_key not in target_groups:
                target_groups[target_key] = []
            target_groups[target_key].append(item)
        return target_groups

    def _resolve_target_path(
        self, target_key: str, existing_folders: Dict[str, Path]
    ) -> Path:
        """Resolve the target folder path from a target key.

        Args:
            target_key: Folder key (either a path string or root name)
            existing_folders: Existing folder mapping

        Returns:
            Resolved Path for the target folder
        """
        target_path = Path(target_key)
        if not target_path.is_absolute():
            target_path = self.source_path / target_key
        return target_path

    def _delete_items(self, items: List[Path]) -> List[OperationError]:
        """Delete items from filesystem.

        Args:
            items: Items to delete

        Returns:
            List of errors encountered
        """
        errors: List[OperationError] = []
        for item in items:
            if self.dry_run:
                logger.info(f"[DRY RUN] Would delete duplicate: {item.name}")
                continue
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                logger.info(f"Deleted duplicate: {item.name}")
            except OSError as e:
                errors.append(
                    OperationError(
                        type=ErrorType.IO_ERROR,
                        message=f"Failed to delete {item}: {e}",
                        path=str(item),
                        source_exception=e,
                    )
                )
        return errors

    def _move_items(self, items: List[Path], target_path: Path) -> List[OperationError]:
        """Move items into the target folder.

        Args:
            items: Items to move
            target_path: Destination folder

        Returns:
            List of errors encountered
        """
        errors: List[OperationError] = []
        for item in items:
            if item == target_path:
                # Target folder path collides with the item itself
                # (loose file whose root name equals its own name)
                logger.warning(
                    f"Skipping {item.name}: it would be its own target folder"
                )
                continue
            dest = target_path / item.name
            if dest.exists() and dest != item:
                logger.warning(f"Target already exists, skipping: {dest}")
                continue
            if self.dry_run:
                logger.info(
                    f"[DRY RUN] Would move {item.name} -> " f"{target_path.name}/"
                )
                continue
            try:
                shutil.move(str(item), str(dest))
                logger.info(f"Moved {item.name} -> {target_path.name}/")
            except OSError as e:
                errors.append(
                    OperationError(
                        type=ErrorType.IO_ERROR,
                        message=f"Failed to move {item}: {e}",
                        path=str(item),
                        source_exception=e,
                    )
                )
        return errors

    def _scan_directory(
        self,
    ) -> Tuple[Dict[str, Path], List[Path]]:
        """Scan source directory and separate existing folders from loose items.

        Returns:
            Tuple of (existing_folders dict keyed by lowercase name, loose_items list)
        """
        existing_folders: Dict[str, Path] = {}
        loose_items: List[Path] = []

        for item in self.source_path.iterdir():
            # Skip macOS resource fork files
            if item.name.startswith("._"):
                continue
            # Skip hidden files/directories
            if item.name.startswith("."):
                continue

            if item.is_dir():
                existing_folders[item.name.lower()] = item
            elif self.archives_only and not self._is_archive(item):
                # Archives-only mode: leave non-archive files untouched
                logger.debug(f"Skipping non-archive file: {item.name}")
                continue
            else:
                loose_items.append(item)

        return existing_folders, loose_items

    def _extract_root_name(self, filename: str) -> str:
        """Extract root name from a filename by stripping suffixes.

        Strips in order: .part, archive extension, hash suffix,
        duplicate index (N), issue number #N with optional set title
        ("#321 - Monochrome Maid").

        Args:
            filename: The filename to process

        Returns:
            The extracted root name
        """
        name = filename

        # Step 1: Strip .part suffix
        if name.endswith(".part"):
            name = name[: -len(".part")]

        # Step 2: Strip archive extensions (handle compound like .tar.gz)
        for ext in sorted(self.archive_extensions, key=len, reverse=True):
            if name.endswith(ext):
                name = name[: -len(ext)]
                break
        # Also strip .tar.gz specifically
        if name.endswith(".tar.gz"):
            name = name[: -len(".tar.gz")]
        elif name.endswith(".tar.bz2"):
            name = name[: -len(".tar.bz2")]

        # Step 3: Strip random hash suffix (e.g., .ts0RuBna)
        name = HASH_SUFFIX_PATTERN.sub("", name)

        # Step 4: Strip duplicate indicator (1), (2), etc.
        name = DUPLICATE_INDEX_PATTERN.sub("", name)

        # Step 5: Strip issue number #N (optionally "#N,M") and any
        # set title that follows it, so titled sets of one author
        # group under the author's root name
        name = ISSUE_TITLE_PATTERN.sub("", name)

        # Step 6: Collapse "Author - Title" names to the author part,
        # taking the first " - " segment (e.g. "Purin - 2B nun" ->
        # "Purin", "Daria Flora - alias - alias" -> "Daria Flora")
        name = name.split(" - ")[0]

        # Step 7: Strip trailing spaces, underscores, dots, dashes
        name = name.rstrip(" ._-")

        return name

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Normalize a name for folder matching.

        Lowercases, unescapes HTML entities, strips a trailing archive
        extension, and collapses separator characters (spaces, dashes,
        underscores, dots) into single underscores so that naming
        variants like "Mik Allen - Miakanayuri" and
        "mik allen _ miakanayuri" compare equal.

        Args:
            name: The name to normalize

        Returns:
            The normalized name
        """
        normalized = name.lower().strip()
        normalized = normalized.replace("&amp;", "&")
        for ext in sorted(ARCHIVE_EXTENSIONS, key=len, reverse=True):
            if normalized.endswith(ext):
                normalized = normalized[: -len(ext)]
                break
        normalized = re.sub(r"[\s_\-.]+", "_", normalized)
        return normalized.strip("_")

    def _match_to_folder(
        self, root_name: str, existing_folders: Dict[str, Path]
    ) -> Optional[Path]:
        """Match a root name to an existing folder.

        Compares normalized names. Tries exact match first, then prefix
        match in both directions (folder prefix of root, or root prefix
        of folder) with an underscore separator boundary. Prefers the
        longest match.

        Args:
            root_name: The extracted root name
            existing_folders: Dict mapping lowercase folder names to paths

        Returns:
            Matching folder Path or None if no match
        """
        root_norm = self._normalize_name(root_name)

        # Exact match on normalized names
        for folder_name, folder_path in existing_folders.items():
            if self._normalize_name(folder_name) == root_norm:
                return folder_path

        # Prefix match in both directions - prefer longest match
        best_match: Optional[Path] = None
        best_match_len = 0

        for folder_name, folder_path in existing_folders.items():
            folder_norm = self._normalize_name(folder_name)
            match_len = 0

            if root_norm.startswith(folder_norm) and len(root_norm) > len(folder_norm):
                # Folder name is a prefix of the root name
                if root_norm[len(folder_norm)] == "_":
                    match_len = len(folder_norm)
            elif folder_norm.startswith(root_norm) and len(folder_norm) > len(
                root_norm
            ):
                # Root name is a prefix of the folder name
                # (e.g. root "toxic +" vs folder "toxic +_october")
                if folder_norm[len(root_norm)] == "_":
                    match_len = len(folder_norm)

            if match_len > best_match_len:
                best_match = folder_path
                best_match_len = match_len

        return best_match

    def _resolve_duplicates(
        self,
        items: List[Path],
    ) -> Tuple[List[Path], List[Path]]:
        """Resolve duplicates within a group of items.

        Groups items by issue number, then within each group keeps
        the largest valid archive and marks duplicates for deletion.

        Args:
            items: List of file paths to process

        Returns:
            Tuple of (items_to_keep, items_to_delete)
        """
        if len(items) <= 1:
            return items, []

        # Group by issue number
        issue_groups: Dict[str, List[Path]] = {}
        for item in items:
            issue = self._extract_issue_number(item.name)
            if issue not in issue_groups:
                issue_groups[issue] = []
            issue_groups[issue].append(item)

        to_keep: List[Path] = []
        to_delete: List[Path] = []

        for issue, group in issue_groups.items():
            if len(group) <= 1:
                to_keep.extend(group)
                continue

            # Separate archives from non-archives
            archives: List[Path] = []
            non_archives: List[Path] = []

            for item in group:
                if self._is_archive(item):
                    archives.append(item)
                else:
                    non_archives.append(item)

            # Non-archives are always kept
            to_keep.extend(non_archives)

            if not archives:
                continue

            # Among archives, find the best one to keep
            # Sort by: is_valid_complete (True first), then size (desc),
            # then name length (asc - prefer shorter names)
            def sort_key(item: Path) -> Tuple:
                is_valid = self._is_valid_complete_archive(item)
                size = item.stat().st_size if item.exists() else 0
                name_len = len(item.name)
                # We want: valid=True first, larger size first,
                # shorter name first
                return (not is_valid, -size, name_len)

            sorted_archives = sorted(archives, key=sort_key)
            to_keep.append(sorted_archives[0])
            to_delete.extend(sorted_archives[1:])

        return to_keep, to_delete

    def _extract_issue_number(self, filename: str) -> str:
        """Extract a duplicate-group key from filename.

        The key is the issue number plus the normalized set title that
        follows it (if any), so titled sets of the same issue
        ("#321 - Monochrome Maid" vs "#321 - Rosalina Lingerie") are
        not treated as duplicates of each other, while true duplicates
        ("#387" vs "#387(1)") still share a key.

        Args:
            filename: The filename to process

        Returns:
            Duplicate-group key string, or empty string if no issue
            number found
        """
        name = filename

        # Strip suffixes to get to the issue number
        if name.endswith(".part"):
            name = name[: -len(".part")]
        for ext in sorted(self.archive_extensions, key=len, reverse=True):
            if name.endswith(ext):
                name = name[: -len(ext)]
                break
        if name.endswith(".tar.gz"):
            name = name[: -len(".tar.gz")]
        elif name.endswith(".tar.bz2"):
            name = name[: -len(".tar.bz2")]
        name = HASH_SUFFIX_PATTERN.sub("", name)
        name = DUPLICATE_INDEX_PATTERN.sub("", name)

        # Now search for issue number anywhere in the name
        match = ISSUE_SEARCH_PATTERN.search(name)
        if match:
            issue = match.group(0)
            # Include the title after the issue number in the key
            title = self._normalize_name(name[match.end() :])
            if title:
                return f"{issue}|{title}"
            return issue
        return ""

    def _is_archive(self, path: Path) -> bool:
        """Check if a path is an archive file (including .part downloads).

        Args:
            path: Path to check

        Returns:
            True if the path has an archive extension or is a .part download
        """
        name = path.name.lower()
        for ext in self.archive_extensions:
            if name.endswith(ext):
                return True
        if name.endswith(".tar.gz") or name.endswith(".tar.bz2"):
            return True
        # .part files ending in archive extension are incomplete archives
        if name.endswith(".part"):
            stripped = name[: -len(".part")]
            for ext in self.archive_extensions:
                if stripped.endswith(ext):
                    return True
        return False

    def _is_valid_complete_archive(self, path: Path) -> bool:
        """Check if a path is a valid, complete archive (not partial or corrupt).

        Args:
            path: Path to check

        Returns:
            True if the archive appears valid and complete
        """
        name = path.name.lower()

        # .part files are incomplete downloads
        if name.endswith(".part"):
            return False

        # For zip files, verify integrity
        if name.endswith(".zip"):
            try:
                with zipfile.ZipFile(path, "r") as zf:
                    bad = zf.testzip()
                    return bad is None
            except (zipfile.BadZipFile, OSError):
                return False

        # For other archives, just check they exist and have content
        try:
            return path.exists() and path.stat().st_size > 0
        except OSError:
            return False

    def _unarchive_folders(
        self, folders: List[Path]
    ) -> Tuple[int, List[OperationError]]:
        """Extract all archives found in the given folders.

        Args:
            folders: List of folder paths to process

        Returns:
            Tuple of (count of extracted archives, list of errors)
        """
        extracted_count = 0
        errors: List[OperationError] = []

        for folder in folders:
            if not folder.is_dir():
                continue

            archives_in_folder = [
                f for f in folder.iterdir() if f.is_file() and self._is_archive(f)
            ]

            for archive in archives_in_folder:
                try:
                    if archive.suffix.lower() == ".zip":
                        if not self.dry_run:
                            with zipfile.ZipFile(archive, "r") as zf:
                                zf.extractall(folder)
                            archive.unlink()
                        extracted_count += 1
                        logger.info(f"Extracted: {archive.name}")
                    else:
                        logger.warning(
                            f"Skipping non-zip archive (install "
                            f"rarfile/py7zr for support): {archive.name}"
                        )
                except (zipfile.BadZipFile, OSError) as e:
                    errors.append(
                        OperationError(
                            type=ErrorType.IO_ERROR,
                            message=f"Failed to extract {archive}: {e}",
                            path=str(archive),
                            source_exception=e,
                        )
                    )

        return extracted_count, errors
