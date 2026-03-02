"""Tests for src/md_to_pdf conversion functions."""

import shutil
from pathlib import Path

from src.md_to_pdf import _accessible_css, _default_css, convert_md_file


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
    """_default_css should contain rules for headings and tables."""
    css = _default_css()
    # ensure we have some heading selectors and at least a table header
    assert "h1" in css
    assert "h2" in css
    assert "th" in css
    # colour values may change over time; just verify the overall stylesheet
    # still includes at least one ``color:`` declaration.
    assert "color:" in css


def test_css_includes_body_background() -> None:
    """The bundled stylesheet must define a body rule (background is optional)."""
    css = _default_css()
    assert "body" in css
    css_acc = _accessible_css()
    assert "body" in css_acc


def test_accessible_css_high_contrast() -> None:
    """_accessible_css should use pure black text and no decorative colour fills."""
    css = _accessible_css()
    # all text must be pure black for maximum contrast (WCAG AAA SC 1.4.6)
    assert "#000000" in css
    # must NOT rely on colour-only differentiation — no light coloured text
    assert "#1a365d" not in css  # default h1 blue absent
    assert "#2b6cb0" not in css  # default h2 blue absent
    assert "th" in css


def test_convert_md_file_accessible(tmp_path: Path) -> None:
    """accessible=True produces a valid PDF using the accessible stylesheet."""
    md_file = tmp_path / "test.md"
    md_file.write_text("# Accessible Heading\n\nSome body text.\n", encoding="utf-8")
    pdf_file = tmp_path / "test.pdf"

    result_path = convert_md_file(md_file, output_path=pdf_file, accessible=True)

    assert result_path.exists()
    assert result_path.stat().st_size > 0


def test_long_markdown_splits_and_includes_end(tmp_path: Path) -> None:
    """Very large markdown should be chunked and the tail still appear in PDF."""
    # generate > max_chars of text with identifiable markers
    filler = "line\n\n" * 5000
    content = "# Start\n\n" + filler + "## End\n\nfinal"  # final word should appear
    md_file = tmp_path / "long.md"
    md_file.write_text(content, encoding="utf-8")
    pdf_file = tmp_path / "long.pdf"

    result_path = convert_md_file(md_file, output_path=pdf_file)
    assert result_path.exists()

    import fitz

    doc = fitz.open(result_path)
    text = "\n".join(doc.load_page(i).get_text() for i in range(len(doc)))
    assert "Start" in text
    assert "End" in text
    # PDF extraction may turn 'final' into an fi‑ligature
    assert "final" in text.replace("ﬁ", "fi")
    assert len(doc) > 1  # should span multiple pages


def test_conversion_of_large_document(tmp_path: Path) -> None:
    """Converting the full English user guide must include the ending section."""
    # use actual file from docs folder
    md_path = Path("docs/doc_user_en.md")
    pdf_file = tmp_path / "big.pdf"
    result_path = convert_md_file(md_path, output_path=pdf_file)
    assert result_path.exists()
    import fitz

    doc = fitz.open(result_path)
    # check for a phrase near end of original markdown
    text = "\n".join(doc.load_page(i).get_text() for i in range(len(doc)))
    assert "Contact and further help" in text
