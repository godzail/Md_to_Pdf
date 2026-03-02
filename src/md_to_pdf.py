"""Script to convert markdown files to PDF using the markdown-pdf library."""

import argparse
import re
import sys
from pathlib import Path

from loguru import logger
from markdown_pdf import MarkdownPdf, Section

_STYLES_DIR = Path(__file__).parent / "styles"


def _default_css() -> str:
    """Return the built-in colour/typography CSS loaded from ``src/styles/default.css``.

    The upstream ``markdown-pdf`` library passes the returned string directly to
    :class:`fitz.Story` via the ``user_css`` argument.  PyMuPDF's HTML renderer
    supports a limited CSS subset (element selectors, ``color``,
    ``background-color``, ``font-*``, ``margin``, ``padding``, ``border``,
    ``line-height``, ``text-align``).  No pseudo-selectors, gradients or CSS
    variables are used here to guarantee compatibility.

    See https://deepwiki.com/vb64/markdown-pdf/4.1-custom-css-styling for
    styling guidance.
    """
    return (_STYLES_DIR / "default.css").read_text(encoding="utf-8")


def _accessible_css() -> str:
    """Return the WCAG 2.2 accessible CSS loaded from ``src/styles/accessible.css``.

    Accessible stylesheet design principles:
    - SC 1.4.3/1.4.6: all text uses ``#000000`` on white (21:1, exceeds AAA).
    - SC 1.4.12: ``line-height >= 1.6``; paragraph margin ``>= 2x font size``.
    - SC 1.4.1: no information conveyed by colour alone — structure is expressed
      via ``font-weight``, ``border``, and ``font-size`` instead of colour fills.
    - SC 2.4.6: clear heading hierarchy through size, weight, and borders.
    """
    return (_STYLES_DIR / "accessible.css").read_text(encoding="utf-8")


def convert_md_file(  # noqa: PLR0913
    md_path: Path,
    output_path: Path | None = None,
    *,
    toc_level: int = 2,
    optimize: bool = True,
    user_css: str | None = None,
    use_default_css: bool = True,
    accessible: bool = False,
    image_root: Path | None = None,
) -> Path:
    """Convert a single markdown file to PDF.

    ``md_path`` is the path to the source ``.md`` file.  If ``output_path`` is
    not provided the resulting PDF will be written next to the source with the
    same stem and a ``.pdf`` suffix.

    By default the conversion adds rich CSS for colours, typography and table
    borders.  A caller can override or extend the styling by supplying a custom
    ``user_css`` string.  The CLI exposes the ``--css-file``,
    ``--no-default-style``, ``--accessible``, and ``--image-root`` options for
    this purpose.
    To avoid a longstanding PyMuPDF bug where very large single-story inputs
    could be silently truncated, the implementation automatically breaks the
    markdown text into about 10000-character chunks and feeds each chunk as a
    separate section.  This is transparent to consumers and requires no action
    unless you are experimenting with alternative rendering strategies.
    When ``accessible`` is ``True`` and ``use_default_css`` is ``True``, the
    WCAG 2.2 compliant stylesheet (``src/styles/accessible.css``) is used
    instead of the default one.  Any ``user_css`` is appended on top regardless.

    ``image_root`` sets the base directory used to resolve relative image paths
    embedded in the markdown (e.g. ``![alt](img/photo.jpg)``).  When *None*
    (the default) the parent directory of ``md_path`` is used, which is the
    most natural choice and mirrors how browsers resolve relative URLs.

    Returns the path to the generated PDF.  Raises ``OSError``/``IOError`` on
    read/write failures.
    """
    md_path = md_path.expanduser().resolve()
    output_path = md_path.with_suffix(".pdf") if output_path is None else Path(output_path).expanduser().resolve()

    # merge built-in and user-provided CSS
    css_parts: list[str] = []
    if use_default_css:
        css_parts.append(_accessible_css() if accessible else _default_css())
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

    # PyMuPDF/markdown_pdf sometimes stop paginating when a single
    # Section becomes very large (see issue #...).  splitting the markdown
    # into smaller chunks forces the library to create a fresh Story for
    # each piece which sidesteps the bug.  The global TOC is still built
    # correctly because _recorder appends into ``pdf.toc`` for every
    # section.
    def _split_markdown(src: str, max_chars: int = 10000) -> list[str]:
        r"""Break markdown text into chunks suitable for ``MarkdownPdf``.

        The upstream PDF generator occasionally stops paginating when a
        single section grows too large.  To avoid this we split the source
        text into smaller pieces and feed each one as a separate section.

        Splitting is attempted on paragraph boundaries (``\n\n``) but will
        fall back to a hard split if none are found within the requested
        window.  Code fences are taken into account: if the split point would
        lie inside an unclosed ````` block the boundary is moved past the
        matching closing fence so that each chunk contains balanced backticks.

        Parameters:
        - src: The full markdown source text to be chunked.
        - max_chars: Maximum number of characters allowed per chunk.

        Returns:
        - A list of markdown strings, each no longer than ``max_chars`` unless
          the input contains a single paragraph that exceeds the limit.
        """
        if len(src) <= max_chars:
            return [src]

        parts: list[str] = []
        i = 0
        length = len(src)
        while i < length:
            end = i + max_chars
            if end >= length:
                parts.append(src[i:])
                break
            # try to break at a nearby paragraph boundary
            split = src.rfind("\n\n", i, end)
            if split <= i:
                split = end
            # ensure we are not splitting in the middle of a code fence
            pre = src[:split].count("```")
            if pre % 2 != 0:
                # find the closing fence after ``split``
                close = src.find("```", split)
                split = length if close == -1 else close + 3
            parts.append(src[i:split])
            i = split
        return parts

    # prepare chunks once so we can reuse them during a retry
    chunks = _split_markdown(text)
    for chunk in chunks:
        pdf.add_section(Section(chunk, root=root), user_css=css)

    try:
        pdf.save(str(output_path))
    except (RuntimeError, ValueError) as exc:
        msg = str(exc)
        if "No destination with id" in msg:
            # pymupdf failed adding an internal link — retry the *entire*
            # document with TOC disabled.  previously we only re-added the
            # last chunk, which meant most of the content could be dropped.
            logger.warning(
                "PDF conversion for %s failed due to link error; retrying with toc_level=0",
                md_path,
            )
            pdf = MarkdownPdf(toc_level=0, optimize=optimize)
            for chunk in chunks:
                pdf.add_section(Section(chunk, root=root), user_css=css)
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
    accessible: bool = False,
    image_root: Path | None = None,
) -> list[Path]:
    """Convert all markdown files in ``directory`` to PDFs.

    ``recursive`` controls whether subdirectories are walked.  ``user_css`` is
    a string of CSS rules forwarded to :func:`convert_md_file`.  ``accessible``
    selects the WCAG 2.2 stylesheet instead of the default one.  ``image_root``
    overrides the base directory for resolving relative image paths; when
    *None* each file's own parent directory is used (the recommended default).

    Returns a list of generated PDF paths.
    """
    directory = Path(directory).expanduser().resolve()
    if not directory.is_dir():
        raise NotADirectoryError(directory)

    pattern = "**/*.md" if recursive else "*.md"
    return [
        convert_md_file(
            md,
            toc_level=toc_level,
            optimize=optimize,
            user_css=user_css,
            accessible=accessible,
            image_root=image_root,
        )
        for md in directory.glob(pattern)
        if md.is_file()
    ]


def _add_common_cli_args(parser: argparse.ArgumentParser) -> None:
    """Register options shared by both entry points.

    The various ``--*`` flags used by :func:`convert_md_file` appear in two
    different command-line scripts.  Rather than repeat the boilerplate we
    centralise the definitions here and call this helper from each module.

    Parameters:
    - parser: ``argparse.ArgumentParser`` to augment in-place.
    """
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
        help="Do not inject the bundled default CSS styles.",
    )
    parser.add_argument(
        "--accessible",
        action="store_true",
        help="Use the WCAG 2.2 accessible stylesheet instead of the default one.",
    )
    parser.add_argument(
        "--image-root",
        help=(
            "Base directory for resolving relative image paths in markdown. "
            "Defaults to each file's own parent directory."
        ),
    )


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
    _add_common_cli_args(parser)

    args = parser.parse_args()

    # build the user_css string based on command-line options
    user_css: str | None = None
    if args.css_file:
        user_css = Path(args.css_file).read_text(encoding="utf-8")

    image_root = Path(args.image_root) if args.image_root else None

    try:
        pdf_output_files = convert_directory(
            Path(args.directory),
            recursive=not args.non_recursive,
            toc_level=args.toc_level,
            optimize=not args.no_optimize,
            user_css=user_css,
            accessible=args.accessible,
            image_root=image_root,
        )
    except Exception as exc:  # pragma: no cover - simple script
        sys.exit(f"error: {exc}")

    for p in pdf_output_files:
        sys.stdout.write(f"created {p}\n")
