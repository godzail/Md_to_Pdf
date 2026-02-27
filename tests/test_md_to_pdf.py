"""Tests for src/md_to_pdf conversion functions."""

import shutil
from pathlib import Path

from src.md_to_pdf import _default_css, convert_md_file


def test_convert_md_file(tmp_path: Path) -> None:
    """Converted PDF is created at the given output path."""
    md_file = tmp_path / "test.md"
    md_file.write_text("# Hello World", encoding="utf-8")

    pdf_file = tmp_path / "test.pdf"
    result_path = convert_md_file(md_file, output_path=pdf_file)

    assert result_path.exists()
    assert result_path.suffix == ".pdf"
    assert result_path.stat().st_size > 0


def test_convert_md_file_default_output(tmp_path: Path) -> None:
    """PDF is written next to the source when output_path is omitted."""
    md_file = tmp_path / "test.md"
    md_file.write_text("# Hello World", encoding="utf-8")

    result_path = convert_md_file(md_file)

    expected_path = md_file.with_suffix(".pdf")
    assert result_path == expected_path
    assert result_path.exists()


def test_convert_md_file_image_root(tmp_path: Path) -> None:
    """Images are resolved from image_root when supplied."""
    img_dir = tmp_path / "assets"
    img_dir.mkdir()
    # copy a real image from data/img to the temp assets dir
    real_img = Path("data/img/1.jpg")
    if real_img.exists():
        shutil.copy(real_img, img_dir / "1.jpg")
        md_text = "# With Image\n\n![screenshot](1.jpg)\n"
    else:
        # fallback: just reference a non-existent image (PDF still renders)
        md_text = "# With Image\n\n![screenshot](missing.jpg)\n"

    md_file = tmp_path / "doc.md"
    md_file.write_text(md_text, encoding="utf-8")
    pdf_file = tmp_path / "doc.pdf"

    result_path = convert_md_file(md_file, output_path=pdf_file, image_root=img_dir)

    assert result_path.exists()
    assert result_path.stat().st_size > 0


def test_convert_md_file_default_image_root(tmp_path: Path) -> None:
    """image_root defaults to the md file's parent directory."""
    img_subdir = tmp_path / "img"
    img_subdir.mkdir()
    real_img = Path("data/img/2.jpg")
    if real_img.exists():
        shutil.copy(real_img, img_subdir / "2.jpg")
        md_text = "# Auto Root\n\n![photo](img/2.jpg)\n"
    else:
        md_text = "# Auto Root\n"

    md_file = tmp_path / "page.md"
    md_file.write_text(md_text, encoding="utf-8")

    result_path = convert_md_file(md_file)

    # pdf is sibling of md file; no image_root override needed
    assert result_path == md_file.with_suffix(".pdf")
    assert result_path.exists()


def test_default_css_contains_colors() -> None:
    """_default_css should include colour rules for headings and tables."""
    css = _default_css()
    # heading colours
    assert "#1a365d" in css  # h1 colour
    assert "#2b6cb0" in css  # h2 colour / table header bg
    # table header styling
    assert "th" in css
    # header text should not be the same as the background colour
    assert "#2d3748" in css  # dark heading / table text colour
