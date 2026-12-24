"""
Tests for the SortCommandHandler.

Tests the CLI handler integration with the sort processor.
"""

import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import click

from collection_sorter.cli_handlers.sort_handler import SortCommandHandler


class TestSortCommandHandler(unittest.TestCase):
    """Tests for SortCommandHandler."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_zip(self, path: Path, size: int = 100) -> Path:
        """Create a valid zip file."""
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("content.txt", "x" * size)
        return path

    def test_handler_basic_sort(self):
        """Handler correctly sorts files into subfolders."""
        folder = self.temp_dir / "Artist"
        folder.mkdir()
        self._create_zip(self.temp_dir / "Artist #1.zip")

        handler = SortCommandHandler(
            sources=[str(self.temp_dir)],
            dry_run=False,
        )
        result = handler.handle()

        self.assertTrue(result.is_success())
        self.assertTrue((folder / "Artist #1.zip").exists())

    def test_handler_no_sources(self):
        """Handler returns failure when no sources provided."""
        handler = SortCommandHandler(sources=[])
        result = handler.handle()
        self.assertTrue(result.is_failure())

    def test_handler_dry_run(self):
        """Handler respects dry_run option."""
        self._create_zip(self.temp_dir / "Artist #1.zip")

        handler = SortCommandHandler(
            sources=[str(self.temp_dir)],
            dry_run=True,
        )
        result = handler.handle()

        self.assertTrue(result.is_success())
        # Original file should still exist
        self.assertTrue((self.temp_dir / "Artist #1.zip").exists())

    def test_handler_unarchive_option(self):
        """Handler passes unarchive option to processor."""
        zip_path = self.temp_dir / "Artist #1.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")

        handler = SortCommandHandler(
            sources=[str(self.temp_dir)],
            unarchive=True,
        )
        result = handler.handle()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        self.assertGreater(stats["archives_extracted"], 0)

    def test_handler_archives_only_option(self):
        """Handler passes archives_only option to processor."""
        folder = self.temp_dir / "Artist"
        folder.mkdir()
        self._create_zip(self.temp_dir / "Artist #1.zip")
        loose_image = self.temp_dir / "leftalone.jpg"
        loose_image.write_bytes(b"x" * 50)

        handler = SortCommandHandler(
            sources=[str(self.temp_dir)],
            archives_only=True,
        )
        result = handler.handle()

        self.assertTrue(result.is_success())
        # Archive sorted into the folder
        self.assertTrue((folder / "Artist #1.zip").exists())
        # Loose image untouched
        self.assertTrue(loose_image.exists())

    def test_handler_invalid_source(self):
        """Handler returns failure for non-existent source."""
        handler = SortCommandHandler(
            sources=["/nonexistent/path"],
        )
        result = handler.handle()
        self.assertTrue(result.is_failure())

    def test_from_click_context(self):
        """Handler correctly extracts parameters from Click context."""
        ctx = MagicMock(spec=click.Context)
        ctx.params = {
            "source_dir": str(self.temp_dir),
            "dry_run": True,
            "interactive": False,
            "unarchive": False,
            "duplicate_strategy": None,
            "duplicates_dir": None,
            "config": None,
            "verbose": False,
            "log_file": None,
            "log_level": None,
        }

        with patch(
            "collection_sorter.cli_handlers.sort_handler.config_manager"
        ) as mock_config:
            mock_config.get_command_config.return_value = {}
            handler = SortCommandHandler.from_click_context(ctx)

        self.assertEqual(handler.sources, [str(self.temp_dir)])
        self.assertTrue(handler.dry_run)

    def test_from_click_context_archives_only(self):
        """Handler reads archives_only flag from Click context."""
        ctx = MagicMock(spec=click.Context)
        ctx.params = {
            "source_dir": str(self.temp_dir),
            "dry_run": False,
            "interactive": False,
            "unarchive": False,
            "archives_only": True,
            "duplicate_strategy": None,
            "duplicates_dir": None,
            "config": None,
            "verbose": False,
            "log_file": None,
            "log_level": None,
        }

        with patch(
            "collection_sorter.cli_handlers.sort_handler.config_manager"
        ) as mock_config:
            mock_config.get_command_config.return_value = {}
            handler = SortCommandHandler.from_click_context(ctx)

        self.assertTrue(handler.archives_only)


if __name__ == "__main__":
    unittest.main()
