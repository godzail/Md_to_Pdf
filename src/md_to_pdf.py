"""Script to convert markdown files to PDF using the markdown-pdf library."""

import argparse
import re
import sys
from pathlib import Path

from loguru import logger
from markdown_pdf import MarkdownPdf, Section


def _default_css() -> str:
    """Return CSS that styles the PDF with colours, typography, and table borders.

    The upstream ``markdown-pdf`` library passes the returned string directly to
    :class:`fitz.Story` via the ``user_css`` argument.  PyMuPDF's HTML renderer
    supports a limited CSS subset (element selectors, ``color``,
    ``background-color``, ``font-*``, ``margin``, ``padding``, ``border``,
    ``line-height``, ``text-align``).  No pseudo-selectors, gradients or CSS
    variables are used here to guarantee compatibility.

    See https://deepwiki.com/vb64/markdown-pdf/4.1-custom-css-styling for
    styling guidance.
    """
    return """
    body {
        font-family: Arial, Helvetica, sans-serif;
        font-size: 11pt;
        color: #2d3748;
        line-height: 1.5;
    }

    h1, h2, h3, h4, h5, h6 {
        font-weight: bold;
        page-break-after: avoid;
    }

    h1 {
        color: #1a365d;
        font-size: 20pt;
        margin-top: 24px;
        margin-bottom: 12px;
    }

    h2 {
        color: #2b6cb0;
        font-size: 15pt;
        border-bottom: 1px solid #bee3f8;
        padding-bottom: 4px;
        margin-top: 20px;
        margin-bottom: 10px;
    }

    h3 {
        color: #2c5282;
        font-size: 13pt;
        margin-top: 16px;
        margin-bottom: 8px;
    }

    h4 {
        color: #3182ce;
        font-size: 11pt;
        margin-top: 14px;
        margin-bottom: 6px;
    }

    p {
        margin: 8px 0;
    }

    strong {
        font-weight: bold;
        color: #1a202c;
    }

    em {
        font-style: italic;
    }

    code {
        font-family: "Courier New", Courier, monospace;
        font-size: 10pt;
        color: #c53030; /* Use color instead of background for inline code to avoid artifacts */
    }

    pre {
        font-family: "Courier New", Courier, monospace;
        font-size: 9pt;
        background-color: #f7fafc; /* Lighter background for code blocks to avoid ghosting */
        color: #2d3748;
        padding: 12px;
        border: 1px solid #e2e8f0;
        margin: 12px 0;
        break-inside: avoid;
    }

    blockquote {
        color: #4a5568;
        font-style: italic;
        margin: 12px 0;
        padding: 8px 16px;
        background-color: #ebf8ff;
        border-left: 4px solid #3182ce;
        break-inside: avoid;
    }

    table {
        width: 100%;
        border-collapse: collapse;
        margin: 16px 0;
        break-inside: avoid;
    }

    th {
        background-color: #edf2f7;
        color: #2d3748;
        border: 1px solid #e2e8f0;
        padding: 10px 12px;
        text-align: left;
        font-weight: bold;
    }

    td {
        border: 1px solid #e2e8f0;
        padding: 8px 12px;
    }

    ul, ol {
        margin: 8px 0;
        padding-left: 28px;
    }

    li {
        margin: 4px 0;
    }

    hr {
        border: 0;
        border-top: 1px solid #e2e8f0;
        margin: 20px 0;
    }

    img {
        max-width: 100%;
        display: block;
        margin: 12px 0;
    }
    """


def convert_md_file(  # noqa: PLR0913
    md_path: Path,
    output_path: Path | None = None,
    *,
    toc_level: int = 2,
    optimize: bool = True,
    user_css: str | None = None,
    use_default_css: bool = True,
    image_root: Path | None = None,
) -> Path:
    """Convert a single markdown file to PDF.

    ``md_path`` is the path to the source ``.md`` file.  If ``output_path`` is
    not provided the resulting PDF will be written next to the source with the
    same stem and a ``.pdf`` suffix.

    By default the conversion adds rich CSS for colours, typography and table
    borders.  A caller can override or extend the styling by supplying a custom
    ``user_css`` string.  The CLI exposes the ``--css-file``,
    ``--no-default-style``, and ``--image-root`` options for this purpose.

    ``image_root`` sets the base directory used to resolve relative image paths
    embedded in the markdown (e.g. ``![alt](img/photo.jpg)``).  When *None*
    (the default) the parent directory of ``md_path`` is used, which is the
    most natural choice and mirrors how browsers resolve relative URLs.

    Returns the path to the generated PDF.  Raises ``OSError``/``IOError`` on
    read/write failures.
    """
    md_path = md_path.expanduser().resolve()
    output_path = md_path.with_suffix(".pdf") if output_path is None else Path(output_path).expanduser().resolve()

    # merge default styles with any user-provided CSS
    css_parts: list[str] = []
    if use_default_css:
        css_parts.append(_default_css())
    if user_css:
        css_parts.append(user_css)
    css: str | None = "\n".join(css_parts) if css_parts else None

    # resolve image root: default to the markdown file's own directory so that
    # relative image paths like `![x](img/photo.jpg)` work out of the box.
    root = str((image_root or md_path.parent).expanduser().resolve())

    pdf = MarkdownPdf(toc_level=toc_level, optimize=optimize)
    text = md_path.read_text(encoding="utf-8")
    # remove internal links like [text](#anchor) because pdf renderer
    # occasionally fails when the target is missing or not generated.  the
    # resulting document still has TOC bookmarks, so these links aren't
    # typically needed.

    text = re.sub(r"\[([^\]]+)\]\(#([^\)]+)\)", r"\1", text)

    section = Section(text, root=root)
    pdf.add_section(section, user_css=css)

    try:
        pdf.save(str(output_path))
    except (RuntimeError, ValueError) as exc:
        msg = str(exc)
        if "No destination with id" in msg:
            # pymupdf failed adding an internal link — retry without TOC
            logger.warning(
                "PDF conversion for {} failed due to link error; retrying with toc_level=0",
                md_path,
            )
            pdf = MarkdownPdf(toc_level=0, optimize=optimize)
            pdf.add_section(section, user_css=css)
            pdf.save(str(output_path))
        else:
            raise

    return output_path


def convert_directory(  # noqa: PLR0913
    directory: Path,
    *,
    recursive: bool = True,
    toc_level: int = 2,
    optimize: bool = True,
    user_css: str | None = None,
    image_root: Path | None = None,
) -> list[Path]:
    """Convert all markdown files in ``directory`` to PDFs.

    ``recursive`` controls whether subdirectories are walked.  ``user_css`` is
    a string of CSS rules forwarded to :func:`convert_md_file`.  ``image_root``
    overrides the base directory for resolving relative image paths; when
    *None* each file's own parent directory is used (the recommended default).

    Returns a list of generated PDF paths.
    """
    directory = Path(directory).expanduser().resolve()
    if not directory.is_dir():
        raise NotADirectoryError(directory)

    pattern = "**/*.md" if recursive else "*.md"
    return [
        convert_md_file(md, toc_level=toc_level, optimize=optimize, user_css=user_css, image_root=image_root)
        for md in directory.glob(pattern)
        if md.is_file()
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Convert markdown files in a directory to PDF.",
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default="docs",
        help="Directory containing markdown files (defaults to 'docs').",
    )
    parser.add_argument(
        "-n",
        "--non-recursive",
        action="store_true",
        help="Do not recurse into subdirectories.",
    )
    parser.add_argument(
        "--toc-level",
        type=int,
        default=2,
        help="Heading level to include in the table of contents.",
    )
    parser.add_argument(
        "--no-optimize",
        action="store_true",
        help="Disable PDF optimization.",
    )
    parser.add_argument(
        "--css-file",
        help="Path to a CSS file whose contents will be applied to every PDF.",
    )
    parser.add_argument(
        "--no-default-style",
        action="store_true",
        help="Do not inject the default colour/typography CSS.",
    )
    parser.add_argument(
        "--image-root",
        help=(
            "Base directory for resolving relative image paths in markdown. "
            "Defaults to each file's own parent directory."
        ),
    )

    args = parser.parse_args()

    # build the user_css string based on command-line options
    css = ""
    if not args.no_default_style:
        css += _default_css()
    if args.css_file:
        css += Path(args.css_file).read_text(encoding="utf-8")
    if not css:
        css = None

    image_root = Path(args.image_root) if args.image_root else None

    try:
        pdf_output_files = convert_directory(
            Path(args.directory),
            recursive=not args.non_recursive,
            toc_level=args.toc_level,
            optimize=not args.no_optimize,
            user_css=css,
            image_root=image_root,
        )
    except Exception as exc:  # pragma: no cover - simple script
        sys.exit(f"error: {exc}")

    for p in pdf_output_files:
        sys.stdout.write(f"created {p}\n")
