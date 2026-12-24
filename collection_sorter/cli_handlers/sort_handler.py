"""
Sort command handler for Collection Sorter.

Handles the CLI 'sort' command which organizes loose files in a directory
into subfolders by matching filenames to existing folders or creating new ones.
"""

import logging
from typing import Any, Dict, List, Optional

import click

from collection_sorter.config.config_manager import config_manager
from collection_sorter.project_logging import console
from collection_sorter.result import ErrorType, OperationError, Result

from .base_handler import CommandHandler

logger = logging.getLogger("sort_handler")


class SortCommandHandler(CommandHandler):
    """Handler for the sort command.

    Organizes loose files in a directory into subfolders based on
    extracted root names, matching against existing folders or
    creating new ones. Handles duplicate resolution and optional
    archive extraction.
    """

    def __init__(
        self,
        sources: List[str],
        unarchive: bool = False,
        archives_only: bool = False,
        dry_run: bool = False,
        interactive: bool = False,
        duplicate_strategy: Optional[str] = None,
        duplicates_dir: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """Initialize the sort command handler.

        Args:
            sources: List containing the source directory path
            unarchive: Whether to extract archives after sorting
            archives_only: Whether to process only archive files
            dry_run: Whether to simulate operations
            interactive: Whether to prompt for confirmation
            duplicate_strategy: Strategy for handling duplicates
            duplicates_dir: Directory for duplicate files
            config: Optional configuration dictionary
        """
        super().__init__(
            sources=sources,
            destination=None,
            dry_run=dry_run,
            interactive=interactive,
            duplicate_strategy=duplicate_strategy,
            duplicates_dir=duplicates_dir,
            config=config or {},
        )
        self.unarchive = unarchive
        self.archives_only = archives_only

    def handle(self) -> Result[Dict[str, Any], List[OperationError]]:
        """Handle the sort command.

        Returns:
            Result with success status and statistics or list of errors
        """
        from collection_sorter.templates.processors.sort import SortProcessor

        try:
            if not self.sources:
                error = OperationError(
                    type=ErrorType.VALIDATION_ERROR,
                    message="Source directory is required",
                )
                return Result.failure([error])

            source_path = self.sources[0]

            processor = SortProcessor(
                source_path=source_path,
                dry_run=self.dry_run,
                interactive=self.interactive,
                unarchive=self.unarchive,
                archives_only=self.archives_only,
                duplicate_handler=self.duplicate_handler,
            )

            result = processor.execute()
            return result

        except Exception as e:
            error = OperationError(
                type=ErrorType.OPERATION_FAILED,
                message=f"Sort command failed: {str(e)}",
                source_exception=e,
            )
            return Result.failure([error])

    def handle_result(
        self, result: Result[Dict[str, Any], List[OperationError]]
    ) -> Dict[str, Any]:
        """Handle the result of the sort command with sort-specific output.

        Args:
            result: Result of the command

        Returns:
            Dictionary with success status and statistics
        """
        if result.is_success():
            stats = result.unwrap()
            files_moved = stats.get("files_moved", 0)
            files_deleted = stats.get("files_deleted", 0)
            folders_created = stats.get("folders_created", 0)
            archives_extracted = stats.get("archives_extracted", 0)

            dry_run_tag = " [DRY RUN]" if self.dry_run else ""
            console.print(
                f"[green]{dry_run_tag} Sorted {files_moved} files "
                f"into {folders_created} new folders[/green]"
            )
            if files_deleted:
                console.print(
                    f"[yellow]{dry_run_tag} Removed {files_deleted} "
                    f"duplicate files[/yellow]"
                )
            if archives_extracted:
                console.print(
                    f"[green]{dry_run_tag} Extracted {archives_extracted} "
                    f"archives[/green]"
                )

            return stats
        else:
            errors = result.error()
            console.print(f"[red]Sort failed with {len(errors)} errors:[/red]")
            for i, error in enumerate(errors):
                console.print(f"[red]{i+1}. {error}[/red]")

            return {"success": False, "errors": errors}

    @classmethod
    def from_click_context(cls, ctx: click.Context) -> "SortCommandHandler":
        """Create a handler from a Click context.

        Args:
            ctx: Click context with command parameters

        Returns:
            Configured handler instance
        """
        params = ctx.params

        source_dir = params.get("source_dir", "")
        sources = [source_dir] if source_dir else []
        dry_run = params.get("dry_run", False)
        interactive = params.get("interactive", False)
        unarchive = params.get("unarchive", False)
        archives_only = params.get("archives_only", False)
        duplicate_strategy = params.get("duplicate_strategy")
        duplicates_dir = params.get("duplicates_dir")

        config_manager.apply_click_context(ctx)
        sort_config = config_manager.get_command_config("sort")

        return cls(
            sources=sources,
            unarchive=unarchive or sort_config.get("unarchive", False),
            archives_only=archives_only or sort_config.get("archives_only", False),
            dry_run=dry_run,
            interactive=interactive,
            duplicate_strategy=duplicate_strategy,
            duplicates_dir=duplicates_dir,
            config=sort_config,
        )
