"""Tests for --skip-missing: volumes with missing chapters are skipped, not fatal."""

from __future__ import annotations

from pathlib import Path

from packer.cli import main
from packer.exit_codes import MISSING_CHAPTER, SUCCESS


def _src_with_chapters(tmp_path: Path, make_cbz, chapters: list[int]) -> Path:
    src = tmp_path / "src"
    src.mkdir()
    for c in chapters:
        make_cbz(src, f"Chapter {c}.cbz")
    return src


def test_without_flag_missing_volume_aborts_batch(tmp_path: Path, make_cbz):
    # Chapters 1..2 were already packed (archives moved away): only 3..4 remain.
    src = _src_with_chapters(tmp_path, make_cbz, [3, 4])
    rc = main(["--path", str(src), "--serie", "Manga", "--batch", "v01:1..2-v02:3..4"])
    assert rc == MISSING_CHAPTER
    assert not (src / "Manga v02").exists()


def test_skip_missing_skips_already_packed_volume(tmp_path: Path, make_cbz, capsys):
    src = _src_with_chapters(tmp_path, make_cbz, [3, 4])
    rc = main(
        [
            "--path",
            str(src),
            "--serie",
            "Manga",
            "--batch",
            "v01:1..2-v02:3..4",
            "--skip-missing",
        ]
    )
    assert rc == SUCCESS
    assert not (src / "Manga v01").exists()
    assert (src / "Manga v02" / "Chapter 003").is_dir()
    assert (src / "Manga v02" / "Chapter 004").is_dir()
    err = capsys.readouterr().err
    assert "skipping volume 1" in err
    assert "missing chapter(s) 1..2" in err


def test_skip_missing_leaves_partial_volume_untouched(tmp_path: Path, make_cbz, capsys):
    # Volume 1 is only partially available: it must not be built half-way.
    src = _src_with_chapters(tmp_path, make_cbz, [1, 3, 4, 5])
    rc = main(
        [
            "--path",
            str(src),
            "--serie",
            "Manga",
            "--batch",
            "v01:1..3-v02:4..5",
            "--skip-missing",
        ]
    )
    assert rc == SUCCESS
    assert not (src / "Manga v01").exists()
    assert (src / "Chapter 1.cbz").exists()
    assert (src / "Chapter 3.cbz").exists()
    assert (src / "Manga v02" / "Chapter 005").is_dir()
    err = capsys.readouterr().err
    assert "missing chapter(s) 2" in err
    assert "1 volume(s) skipped" in err


def test_skip_missing_with_nothing_missing_is_a_noop(tmp_path: Path, make_cbz):
    src = _src_with_chapters(tmp_path, make_cbz, [1, 2])
    rc = main(
        [
            "--path",
            str(src),
            "--serie",
            "Manga",
            "--volume",
            "1",
            "--chapter-range",
            "1..2",
            "--skip-missing",
        ]
    )
    assert rc == SUCCESS
    assert (src / "Manga v01" / "Chapter 002").is_dir()
