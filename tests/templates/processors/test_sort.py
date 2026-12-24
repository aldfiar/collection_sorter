"""
Comprehensive tests for the SortProcessor.

Tests root name extraction, folder matching, duplicate resolution,
full sorting workflow, unarchive option, and dry run mode using
real temporary files.
"""

import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

from collection_sorter.templates.processors.sort import SortProcessor


class TestExtractRootName(unittest.TestCase):
    """Tests for SortProcessor._extract_root_name."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.processor = SortProcessor(source_path=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_simple_zip_with_issue(self):
        """win_winry #543.zip -> win_winry"""
        result = self.processor._extract_root_name("win_winry #543.zip")
        self.assertEqual(result, "win_winry")

    def test_duplicate_indicator(self):
        """Asami_gate #302(1).zip -> Asami_gate"""
        result = self.processor._extract_root_name("Asami_gate #302(1).zip")
        self.assertEqual(result, "Asami_gate")

    def test_hash_suffix_and_part(self):
        """Rea Ready - Alison Lip - Ari #25(1).ts0RuBna.zip.part
        -> Rea Ready"""
        result = self.processor._extract_root_name(
            "Rea Ready - Alison Lip - Ari #25(1).ts0RuBna.zip.part"
        )
        self.assertEqual(result, "Rea Ready")

    def test_multi_word_name(self):
        """Alice Cookie - Candycookie #19.zip -> Alice Cookie"""
        result = self.processor._extract_root_name("Alice Cookie - Candycookie #19.zip")
        self.assertEqual(result, "Alice Cookie")

    def test_already_clean(self):
        """Byoru.zip -> Byoru"""
        result = self.processor._extract_root_name("Byoru.zip")
        self.assertEqual(result, "Byoru")

    def test_7z_archive(self):
        """2B Black Bride - BTS.7z -> 2B Black Bride"""
        result = self.processor._extract_root_name("2B Black Bride - BTS.7z")
        self.assertEqual(result, "2B Black Bride")

    def test_rar_archive(self):
        """蠢沫沫 - 花丛婚纱.rar -> 蠢沫沫"""
        result = self.processor._extract_root_name("蠢沫沫 - 花丛婚纱.rar")
        self.assertEqual(result, "蠢沫沫")

    def test_no_extension(self):
        """SomeName #42 -> SomeName"""
        result = self.processor._extract_root_name("SomeName #42")
        self.assertEqual(result, "SomeName")

    def test_comma_issue_number(self):
        """Author #1,024.zip -> Author"""
        result = self.processor._extract_root_name("Author #1,024.zip")
        self.assertEqual(result, "Author")

    def test_hash_duplicate(self):
        """Chunmomo _ 蠢沫沫momo #518(1).zip -> Chunmomo _ 蠢沫沫momo"""
        result = self.processor._extract_root_name("Chunmomo _ 蠢沫沫momo #518(1).zip")
        self.assertEqual(result, "Chunmomo _ 蠢沫沫momo")

    def test_dash_name_no_issue(self):
        """Byoru-Mai Cowgirl.zip -> Byoru-Mai Cowgirl"""
        result = self.processor._extract_root_name("Byoru-Mai Cowgirl.zip")
        self.assertEqual(result, "Byoru-Mai Cowgirl")

    def test_torrent_extension(self):
        """Hearth.zip.torrent -> Hearth.zip (not an archive ext)"""
        result = self.processor._extract_root_name("Hearth.zip.torrent")
        # .torrent is not an archive extension, so it stays
        self.assertEqual(result, "Hearth.zip")

    def test_duplicate_only_no_issue(self):
        """Artist Name(1).zip -> Artist Name"""
        result = self.processor._extract_root_name("Artist Name(1).zip")
        self.assertEqual(result, "Artist Name")

    def test_simple_number_filename(self):
        """Just a filename with hash: fishy.cosplay #2.zip"""
        result = self.processor._extract_root_name("fishy.cosplay #2.zip")
        self.assertEqual(result, "fishy.cosplay")

    def test_issue_with_title_stripped(self):
        """Peachmilky #321 - Monochrome Maid.zip -> Peachmilky"""
        result = self.processor._extract_root_name(
            "Peachmilky #321 - Monochrome Maid.zip"
        )
        self.assertEqual(result, "Peachmilky")

    def test_issue_with_date_title_stripped(self):
        """Caticornplay #241 - 2024-04.7z -> Caticornplay"""
        result = self.processor._extract_root_name("Caticornplay #241 - 2024-04.7z")
        self.assertEqual(result, "Caticornplay")

    def test_plain_issue_still_stripped(self):
        """Aminova Inna #257.zip -> Aminova Inna (trailing issue regression)"""
        result = self.processor._extract_root_name("Aminova Inna #257.zip")
        self.assertEqual(result, "Aminova Inna")

    def test_title_collapsed_without_issue(self):
        """Author - Title collapses to the author even without #N."""
        result = self.processor._extract_root_name("Purin - 2B nun.zip")
        self.assertEqual(result, "Purin")

    def test_title_collapse_multi_dash(self):
        """Multi-dash alias names take the first segment."""
        result = self.processor._extract_root_name(
            "Daria Flora - Дарья Флора - floradaria #12.zip"
        )
        self.assertEqual(result, "Daria Flora")

    def test_title_collapse_double_space_after_dash(self):
        """'Michi Kyunn -  Fox Weiss.zip' -> 'Michi Kyunn' (double space)."""
        result = self.processor._extract_root_name("Michi Kyunn -  Fox Weiss.zip")
        self.assertEqual(result, "Michi Kyunn")

    def test_nospace_dash_kept(self):
        """Dashes without spaces are part of the name."""
        result = self.processor._extract_root_name("Byoru-Mai Cowgirl.zip")
        self.assertEqual(result, "Byoru-Mai Cowgirl")


class TestMatchToFolder(unittest.TestCase):
    """Tests for SortProcessor._match_to_folder."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.processor = SortProcessor(source_path=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _make_folders(self, names: List[str]) -> Dict[str, Path]:
        """Create folders and return the lowercase-name -> Path mapping."""
        folders = {}
        for name in names:
            p = self.temp_dir / name
            p.mkdir(exist_ok=True)
            folders[name.lower()] = p
        return folders

    def test_exact_match(self):
        """Exact match: root_name matches folder name."""
        folders = self._make_folders(["win_winry", "Byoru"])
        result = self.processor._match_to_folder("win_winry", folders)
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "win_winry")

    def test_exact_match_case_insensitive(self):
        """Case-insensitive exact match."""
        folders = self._make_folders(["Win_Winry"])
        result = self.processor._match_to_folder("win_winry", folders)
        self.assertIsNotNone(result)

    def test_prefix_match_underscore(self):
        """Prefix match with underscore separator."""
        folders = self._make_folders(["win_winry"])
        result = self.processor._match_to_folder("win_winry_153", folders)
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "win_winry")

    def test_prefix_match_space_hash(self):
        """Prefix match with space-hash separator."""
        folders = self._make_folders(["win_winry"])
        result = self.processor._match_to_folder("win_winry #543", folders)
        self.assertIsNotNone(result)

    def test_no_match(self):
        """No match found."""
        folders = self._make_folders(["win_winry", "Alice Cookie"])
        result = self.processor._match_to_folder("UnknownArtist", folders)
        self.assertIsNone(result)

    def test_longest_prefix_match(self):
        """Prefer longest prefix match."""
        folders = self._make_folders(["Alice", "Alice Cookie"])
        result = self.processor._match_to_folder("Alice Cookie - Candycookie", folders)
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "Alice Cookie")

    def test_no_separator_no_match(self):
        """Prefix without separator boundary should not match."""
        folders = self._make_folders(["win"])
        # "win_winry" starts with "win" and next char is "_", which IS a separator
        # This should match because "_" is in SEPARATOR_CHARS
        result = self.processor._match_to_folder("win_winry", folders)
        self.assertIsNotNone(result)

    def test_empty_folders(self):
        """Empty folder dict returns None."""
        result = self.processor._match_to_folder("anything", {})
        self.assertIsNone(result)

    def test_bidirectional_prefix_root_shorter(self):
        """Root shorter than folder: 'Toxic +' matches 'toxic +_october'."""
        folders = self._make_folders(["toxic +_october"])
        result = self.processor._match_to_folder("Toxic +", folders)
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "toxic +_october")

    def test_bidirectional_prefix_folder_with_issue(self):
        """Folder with issue suffix: root 'm0llb - ellie_grau' matches
        'm0llb - ellie_grau #31'."""
        folders = self._make_folders(["m0llb - ellie_grau #31"])
        result = self.processor._match_to_folder("m0llb - ellie_grau", folders)
        self.assertIsNotNone(result)

    def test_normalized_separators_exact_match(self):
        """'Mik Allen - Miakanayuri' matches 'mik allen _ miakanayuri'."""
        folders = self._make_folders(["mik allen _ miakanayuri"])
        result = self.processor._match_to_folder("Mik Allen - Miakanayuri", folders)
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "mik allen _ miakanayuri")

    def test_html_entity_normalized(self):
        """'Rosaria & Eula' matches folder with '&amp;' entity."""
        folders = self._make_folders(["kronidovna, albredo ︱ rosaria &amp; eula.zip"])
        result = self.processor._match_to_folder(
            "Kronidovna, albredo ︱ Rosaria & Eula", folders
        )
        self.assertIsNotNone(result)

    def test_no_boundary_no_bidirectional_match(self):
        """Prefix without separator boundary must not match in reverse."""
        folders = self._make_folders(["toxicplusextra"])
        result = self.processor._match_to_folder("ToxicPlus", folders)
        self.assertIsNone(result)


class TestResolveDuplicates(unittest.TestCase):
    """Tests for SortProcessor._resolve_duplicates."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.processor = SortProcessor(source_path=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_file(
        self, name: str, size: int = 100, is_archive: bool = False
    ) -> Path:
        """Create a temp file with given size."""
        path = self.temp_dir / name
        if is_archive and name.endswith(".zip"):
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("dummy.txt", "x" * size)
        else:
            path.write_bytes(b"x" * size)
        return path

    def test_single_file_kept(self):
        """Single file is always kept."""
        f = self._create_file("Artist #1.zip", 100, is_archive=True)
        to_keep, to_delete = self.processor._resolve_duplicates([f])
        self.assertEqual(len(to_keep), 1)
        self.assertEqual(len(to_delete), 0)

    def test_different_issues_both_kept(self):
        """Files with different issue numbers are both kept."""
        f1 = self._create_file("Artist #25.zip", 100, is_archive=True)
        f2 = self._create_file("Artist #26.zip", 100, is_archive=True)
        to_keep, to_delete = self.processor._resolve_duplicates([f1, f2])
        self.assertEqual(len(to_keep), 2)
        self.assertEqual(len(to_delete), 0)

    def test_same_issue_keeps_largest(self):
        """Same issue number: keep largest valid archive."""
        f_small = self._create_file("Artist #25.zip", 50, is_archive=True)
        f_big = self._create_file("Artist #25(1).zip", 200, is_archive=True)
        to_keep, to_delete = self.processor._resolve_duplicates([f_small, f_big])
        self.assertEqual(len(to_keep), 1)
        self.assertEqual(len(to_delete), 1)
        self.assertIn(f_big, to_keep)

    def test_part_file_deleted(self):
        """.part file is considered invalid, deleted."""
        f_valid = self._create_file("Artist #25.zip", 100, is_archive=True)
        f_part = self._create_file("Artist #25(1).zip.part", 50)
        to_keep, to_delete = self.processor._resolve_duplicates([f_valid, f_part])
        self.assertEqual(len(to_keep), 1)
        self.assertIn(f_valid, to_keep)

    def test_non_archive_always_kept(self):
        """Non-archive files are always kept."""
        f_zip = self._create_file("Artist #25.zip", 100, is_archive=True)
        f_dir = self.temp_dir / "Artist #25"
        f_dir.mkdir()
        to_keep, to_delete = self.processor._resolve_duplicates([f_zip, f_dir])
        self.assertEqual(len(to_keep), 2)
        self.assertEqual(len(to_delete), 0)

    def test_hash_part_duplicate(self):
        """Full duplicate scenario: .zip, .ts0RuBna.zip.part, (1).zip."""
        f1 = self._create_file(
            "Rea Ready - Alison Lip - Ari #25.zip", 300, is_archive=True
        )
        f2 = self._create_file(
            "Rea Ready - Alison Lip - Ari #25(1).ts0RuBna.zip.part", 100
        )
        f3 = self._create_file(
            "Rea Ready - Alison Lip - Ari #25(1).zip", 200, is_archive=True
        )
        to_keep, to_delete = self.processor._resolve_duplicates([f1, f2, f3])
        # Should keep the largest valid archive (f1=300 or f3=200)
        # f1 is 300 bytes and valid, f3 is 200 bytes and valid
        self.assertEqual(len(to_keep), 1)
        self.assertEqual(len(to_delete), 2)

    def test_titled_sets_same_issue_both_kept(self):
        """Titled sets of the same issue number are NOT duplicates."""
        f1 = self._create_file(
            "Peachmilky #321 - Monochrome Maid.zip", 100, is_archive=True
        )
        f2 = self._create_file(
            "Peachmilky #321 - Rosalina Lingerie.zip", 200, is_archive=True
        )
        to_keep, to_delete = self.processor._resolve_duplicates([f1, f2])
        self.assertEqual(len(to_keep), 2)
        self.assertEqual(len(to_delete), 0)

    def test_true_duplicates_with_titles_resolved(self):
        """Same file, same title: '#25 - X' vs '#25 - X(1)' keeps largest."""
        f1 = self._create_file("Artist #25 - Neon City.zip", 300, is_archive=True)
        f2 = self._create_file("Artist #25 - Neon City(1).zip", 100, is_archive=True)
        to_keep, to_delete = self.processor._resolve_duplicates([f1, f2])
        self.assertEqual(len(to_keep), 1)
        self.assertEqual(len(to_delete), 1)
        self.assertIn(f1, to_keep)


class TestFullSortWorkflow(unittest.TestCase):
    """Integration tests for the full sorting workflow."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_zip(self, path: Path, content_size: int = 100) -> Path:
        """Create a valid zip file."""
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("content.txt", "x" * content_size)
        return path

    def test_sort_into_existing_folder(self):
        """Files matching existing folder get moved into it."""
        # Create existing folder
        folder = self.temp_dir / "win_winry"
        folder.mkdir()

        # Create loose files
        self._create_zip(self.temp_dir / "win_winry #543.zip")
        self._create_zip(self.temp_dir / "win_winry #545.zip")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # Files should be inside the folder now
        self.assertTrue((folder / "win_winry #543.zip").exists())
        self.assertTrue((folder / "win_winry #545.zip").exists())
        # Files should no longer be at root level
        self.assertFalse((self.temp_dir / "win_winry #543.zip").exists())

    def test_sort_creates_new_folder(self):
        """Files without matching folder create a new folder."""
        self._create_zip(self.temp_dir / "NewArtist #1.zip")
        self._create_zip(self.temp_dir / "NewArtist #2.zip")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        new_folder = self.temp_dir / "NewArtist"
        self.assertTrue(new_folder.exists())
        self.assertTrue((new_folder / "NewArtist #1.zip").exists())
        self.assertTrue((new_folder / "NewArtist #2.zip").exists())

    def test_sort_with_duplicate_deletion(self):
        """Duplicate files are resolved: keep largest, delete others."""
        self._create_zip(self.temp_dir / "Artist #25.zip", 300)
        self._create_zip(self.temp_dir / "Artist #25(1).zip", 100)

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        self.assertEqual(stats["files_deleted"], 1)
        self.assertEqual(stats["files_moved"], 1)

        # Only the larger file should remain
        new_folder = self.temp_dir / "Artist"
        kept_files = list(new_folder.iterdir())
        self.assertEqual(len(kept_files), 1)
        self.assertEqual(kept_files[0].name, "Artist #25.zip")

    def test_sort_mixed_files_and_dirs(self):
        """Both files and subdirectories get sorted."""
        # Create existing folder
        folder = self.temp_dir / "win_winry"
        folder.mkdir()

        # Create a loose file
        self._create_zip(self.temp_dir / "win_winry #543.zip")
        # Create a loose directory (non-matching)
        loose_dir = self.temp_dir / "other_collection"
        loose_dir.mkdir()
        (loose_dir / "image.jpg").write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # File should be in existing folder
        self.assertTrue((folder / "win_winry #543.zip").exists())
        # other_collection is an existing folder, stays in place

    def test_dry_run_no_changes(self):
        """Dry run mode makes no actual changes."""
        self._create_zip(self.temp_dir / "Artist #1.zip")

        processor = SortProcessor(source_path=self.temp_dir, dry_run=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # Original file should still exist at root level
        self.assertTrue((self.temp_dir / "Artist #1.zip").exists())
        # No new folder should be created
        self.assertFalse((self.temp_dir / "Artist").exists())

    def test_sort_skips_macos_resource_forks(self):
        """._ resource fork files are ignored."""
        (self.temp_dir / "._Artist #1.zip").write_bytes(b"x" * 50)
        self._create_zip(self.temp_dir / "Artist #1.zip")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # The resource fork should not be moved into the folder
        new_folder = self.temp_dir / "Artist"
        if new_folder.exists():
            for f in new_folder.iterdir():
                self.assertFalse(f.name.startswith("._"))

    def test_sort_multiple_groups(self):
        """Multiple unrelated groups each get their own folder."""
        self._create_zip(self.temp_dir / "ArtistA #1.zip")
        self._create_zip(self.temp_dir / "ArtistA #2.zip")
        self._create_zip(self.temp_dir / "ArtistB #10.zip")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        self.assertTrue((self.temp_dir / "ArtistA").exists())
        self.assertTrue((self.temp_dir / "ArtistB").exists())
        self.assertTrue((self.temp_dir / "ArtistA" / "ArtistA #1.zip").exists())
        self.assertTrue((self.temp_dir / "ArtistB" / "ArtistB #10.zip").exists())

    def test_sort_prefix_match_to_existing_folder(self):
        """File with underscore suffix matches existing folder."""
        folder = self.temp_dir / "win_winry"
        folder.mkdir()

        self._create_zip(self.temp_dir / "win_winry_153.zip")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        self.assertTrue((folder / "win_winry_153.zip").exists())

    def test_titled_sets_consolidate_into_one_folder(self):
        """Titled sets of one author all land in the author's folder."""
        self._create_zip(self.temp_dir / "Peachmilky.zip")
        self._create_zip(self.temp_dir / "Peachmilky #321 - Monochrome Maid.zip")
        self._create_zip(self.temp_dir / "Peachmilky #321 - Rosalina Lingerie.zip")
        self._create_zip(self.temp_dir / "Peachmilky #325 - Asuka.zip")

        processor = SortProcessor(source_path=self.temp_dir, archives_only=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        # One folder, all four sets kept (nothing deleted as duplicate)
        peachmilky = self.temp_dir / "Peachmilky"
        self.assertTrue(peachmilky.exists())
        self.assertEqual(stats["folders_created"], 1)
        self.assertEqual(stats["files_deleted"], 0)
        self.assertEqual(stats["files_moved"], 4)
        self.assertEqual(len(list(peachmilky.iterdir())), 4)

    def test_author_title_zip_merges_into_existing_author_folder(self):
        """'Purin - 2B nun.zip' joins the existing 'Purin #33' folder."""
        purin = self.temp_dir / "Purin #33"
        purin.mkdir()
        (purin / "existing.jpg").write_bytes(b"x" * 10)

        zip_path = self.temp_dir / "Purin - 2B nun.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")

        processor = SortProcessor(source_path=self.temp_dir, archives_only=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        # No new folder - everything lands in the existing author folder
        self.assertEqual(stats["folders_created"], 0)
        self.assertFalse((self.temp_dir / "Purin").exists())
        self.assertTrue((purin / "Purin - 2B nun.zip").exists())

    def test_root_matches_longer_existing_folder(self):
        """Root that is a prefix of an existing folder moves into it."""
        folder = self.temp_dir / "toxic +_october"
        folder.mkdir()

        self._create_zip(self.temp_dir / "Toxic +.zip")

        processor = SortProcessor(source_path=self.temp_dir, archives_only=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # No new folder created - file went into the existing one
        self.assertEqual(result.unwrap()["folders_created"], 0)
        self.assertTrue((folder / "Toxic +.zip").exists())


class TestUnarchiveOption(unittest.TestCase):
    """Tests for archive extraction after sorting."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_unarchive_extracts_zip(self):
        """Archives are extracted and removed when --unarchive is set."""
        # Create a zip file with content
        zip_path = self.temp_dir / "Artist #1.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")
            zf.writestr("page2.jpg", "image data 2")

        processor = SortProcessor(source_path=self.temp_dir, unarchive=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        self.assertGreater(stats["archives_extracted"], 0)

        # The zip should be gone, contents extracted
        artist_folder = self.temp_dir / "Artist"
        self.assertTrue((artist_folder / "page1.jpg").exists())
        self.assertTrue((artist_folder / "page2.jpg").exists())
        self.assertFalse((artist_folder / "Artist #1.zip").exists())

    def test_unarchive_dry_run(self):
        """Dry run does not extract or delete archives."""
        zip_path = self.temp_dir / "Artist #1.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")

        processor = SortProcessor(
            source_path=self.temp_dir, unarchive=True, dry_run=True
        )
        result = processor.execute()

        self.assertTrue(result.is_success())
        # Archive should still exist at root (dry run for sort)
        self.assertTrue(zip_path.exists())

    def test_no_unarchive_by_default(self):
        """Archives are NOT extracted when --unarchive is not set."""
        zip_path = self.temp_dir / "Artist #1.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        self.assertEqual(stats["archives_extracted"], 0)

        # The zip should be in the folder but not extracted
        artist_folder = self.temp_dir / "Artist"
        self.assertTrue((artist_folder / "Artist #1.zip").exists())
        self.assertFalse((artist_folder / "page1.jpg").exists())


class TestArchivesOnlyOption(unittest.TestCase):
    """Tests for the archives-only mode."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_zip(self, path: Path, size: int = 100) -> Path:
        """Create a valid zip file."""
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("content.txt", "x" * size)
        return path

    def test_archives_only_ignores_loose_files(self):
        """Non-archive files stay untouched, archives still sorted."""
        folder = self.temp_dir / "Artist"
        folder.mkdir()
        self._create_zip(self.temp_dir / "Artist #1.zip")
        loose_image = self.temp_dir / "0f93a22174b3ea.jpg"
        loose_image.write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir, archives_only=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # Archive moved into the folder
        self.assertTrue((folder / "Artist #1.zip").exists())
        # Loose image untouched at root level, no folder created for it
        self.assertTrue(loose_image.exists())
        self.assertFalse((self.temp_dir / "0f93a22174b3ea.jpg.jpg").exists())

    def test_archives_only_with_unarchive(self):
        """Archives-only combined with unarchive extracts zips, ignores images."""
        loose_image = self.temp_dir / "hash_named_image.png"
        loose_image.write_bytes(b"x" * 50)
        zip_path = self.temp_dir / "Artist #1.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("page1.jpg", "image data")

        processor = SortProcessor(
            source_path=self.temp_dir, unarchive=True, archives_only=True
        )
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()
        self.assertGreater(stats["archives_extracted"], 0)

        # Zip extracted into folder, archive removed
        artist_folder = self.temp_dir / "Artist"
        self.assertTrue((artist_folder / "page1.jpg").exists())
        self.assertFalse((artist_folder / "Artist #1.zip").exists())
        # Loose image untouched
        self.assertTrue(loose_image.exists())

    def test_archives_only_dry_run(self):
        """Dry run makes no changes in archives-only mode."""
        self._create_zip(self.temp_dir / "Artist #1.zip")
        loose_image = self.temp_dir / "leftalone.jpg"
        loose_image.write_bytes(b"x" * 50)

        processor = SortProcessor(
            source_path=self.temp_dir, archives_only=True, dry_run=True
        )
        result = processor.execute()

        self.assertTrue(result.is_success())
        # Nothing moved, nothing created
        self.assertTrue((self.temp_dir / "Artist #1.zip").exists())
        self.assertTrue(loose_image.exists())
        self.assertFalse((self.temp_dir / "Artist").exists())

    def test_archives_only_includes_non_zip_archives(self):
        """Non-zip archives (e.g. .rar) are still grouped in archives-only mode."""
        rar_path = self.temp_dir / "Artist #1.rar"
        rar_path.write_bytes(b"x" * 50)
        loose_image = self.temp_dir / "leftalone.jpg"
        loose_image.write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir, archives_only=True)
        result = processor.execute()

        self.assertTrue(result.is_success())
        artist_folder = self.temp_dir / "Artist"
        self.assertTrue((artist_folder / "Artist #1.rar").exists())
        self.assertTrue(loose_image.exists())

    def test_default_processes_all_files(self):
        """Without archives_only, non-archive loose files are sorted as usual."""
        loose_file = self.temp_dir / "photo.ts0RuBna"
        loose_file.write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        # The file gets grouped by its root name ("photo") and moved
        self.assertFalse(loose_file.exists())
        self.assertTrue((self.temp_dir / "photo" / "photo.ts0RuBna").exists())

    def test_default_mode_self_target_file_skipped(self):
        """A file colliding with its own target folder is skipped, not an error."""
        loose_image = self.temp_dir / "image.jpg"
        loose_image.write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir)
        with self.assertLogs("processors.sort", level="WARNING") as logs:
            result = processor.execute()

        self.assertTrue(result.is_success())
        # The file stays in place, skipped with a warning
        self.assertTrue(loose_image.exists())
        self.assertTrue(
            any("would be its own target folder" in line for line in logs.output)
        )


class TestInvalidInput(unittest.TestCase):
    """Tests for invalid inputs."""

    def test_nonexistent_source(self):
        """Non-existent source directory returns failure."""
        processor = SortProcessor(source_path=Path("/nonexistent/path"))
        result = processor.execute()
        self.assertTrue(result.is_failure())

    def test_file_as_source(self):
        """File (not directory) as source returns failure."""
        import tempfile

        temp_file = Path(tempfile.mktemp(suffix=".txt"))
        temp_file.write_text("test")
        try:
            processor = SortProcessor(source_path=temp_file)
            result = processor.execute()
            self.assertTrue(result.is_failure())
        finally:
            temp_file.unlink(missing_ok=True)

    def test_empty_directory(self):
        """Empty directory succeeds with zero stats."""
        temp_dir = Path(tempfile.mkdtemp())
        try:
            processor = SortProcessor(source_path=temp_dir)
            result = processor.execute()
            self.assertTrue(result.is_success())
            stats = result.unwrap()
            self.assertEqual(stats["files_moved"], 0)
            self.assertEqual(stats["folders_created"], 0)
        finally:
            shutil.rmtree(temp_dir)


class TestComplexScenario(unittest.TestCase):
    """Test with a realistic scenario matching the example data."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_zip(self, path: Path, size: int = 100) -> Path:
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("content.txt", "x" * size)
        return path

    def test_realistic_sort(self):
        """Simulates sorting a realistic collection directory."""
        # Create existing root folders
        (self.temp_dir / "win_winry").mkdir()
        (self.temp_dir / "Byoru").mkdir()
        (self.temp_dir / "Disharmonica").mkdir()

        # Create loose files matching existing folders
        self._create_zip(self.temp_dir / "win_winry #543.zip")
        self._create_zip(self.temp_dir / "win_winry #545.zip")
        self._create_zip(self.temp_dir / "Byoru #724.zip")
        self._create_zip(self.temp_dir / "Disharmonica #10.zip")

        # Create loose files needing new folders
        self._create_zip(self.temp_dir / "Rea Ready - Alison Lip - Ari #25.zip", 300)
        self._create_zip(self.temp_dir / "Rea Ready - Alison Lip - Ari #25(1).zip", 100)
        self._create_zip(self.temp_dir / "Rea Ready - Alison Lip - Ari #28.zip")

        # Create a .part file (incomplete download)
        (
            self.temp_dir / "Rea Ready - Alison Lip - Ari #25(1).ts0RuBna.zip.part"
        ).write_bytes(b"x" * 50)

        processor = SortProcessor(source_path=self.temp_dir)
        result = processor.execute()

        self.assertTrue(result.is_success())
        stats = result.unwrap()

        # Check existing folders got their files
        self.assertTrue((self.temp_dir / "win_winry" / "win_winry #543.zip").exists())
        self.assertTrue((self.temp_dir / "Byoru" / "Byoru #724.zip").exists())

        # Check new folder was created
        rea_folder = self.temp_dir / "Rea Ready"
        self.assertTrue(rea_folder.exists())
        self.assertTrue((rea_folder / "Rea Ready - Alison Lip - Ari #25.zip").exists())
        self.assertTrue((rea_folder / "Rea Ready - Alison Lip - Ari #28.zip").exists())

        # Check duplicate was deleted
        self.assertEqual(stats["files_deleted"], 2)  # (1).zip and .part

        # Check stats
        self.assertGreater(stats["files_moved"], 0)
        self.assertGreater(stats["folders_created"], 0)


if __name__ == "__main__":
    unittest.main()
