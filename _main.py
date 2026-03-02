"""Main entry point for Markdown to PDF conversion."""

import argparse
import sys
from pathlib import Path
from platform import platform

from loguru import logger

from src.config.config import ConversionConfig, configure_logging, get_cached_settings
from src.md_to_pdf import _add_common_cli_args, convert_md_file

if platform == "win32":
    import ctypes

    ctypes.windll.kernel32.SetDllDirectoryW(None)


def _build_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser used by :func:`main`.

    Returns:
    - An :class:`argparse.ArgumentParser` configured with all supported
      options.
    """
    parser = argparse.ArgumentParser(
        description="Convert markdown files from an input folder to a PDF output folder.",
    )
    parser.add_argument(
        "md_folder",
        nargs="?",
        help="Source directory (overrides ``md_folder_path`` in config).",
    )
    parser.add_argument(
        "pdf_folder",
        nargs="?",
        help="Destination directory (overrides ``pdf_folder_path`` in config).",
    )
    parser.add_argument(
        "--config",
        default="config.toml",
        help="Path to TOML config file (default: %(default)s).",
    )
    _add_common_cli_args(parser)
    return parser


def _resolve_conversion_opts(
    args: argparse.Namespace,
    conv: ConversionConfig,
) -> tuple[bool, int, bool, bool, bool, str | None, Path | None]:
    """Combine command-line arguments with configuration defaults.

    Command line options always take precedence over values read from the
    TOML configuration file.  The returned tuple mirrors the parameters used
    by :func:`src.md_to_pdf.convert_md_file`.

    Parameters:
    - args: Parsed namespace returned by ``argparse``.
    - conv: ConversionConfig instance from the application settings.

    Returns:
    - A 7-element tuple ``(recursive, toc_level, optimize, use_default_css,
      accessible, user_css, image_root)`` suitable for passing directly to
      :func:`src.md_to_pdf.convert_md_file`.
    """
    recursive: bool = conv.recursive and not args.non_recursive
    toc_level: int = args.toc_level if args.toc_level is not None else conv.toc_level
    optimize: bool = conv.optimize and not args.no_optimize
    use_default_css: bool = conv.use_default_style and not args.no_default_style
    accessible: bool = args.accessible or conv.accessible

    css_file_path: str | None = args.css_file or conv.css_file
    user_css: str | None = Path(css_file_path).read_text(encoding="utf-8") if css_file_path else None

    image_root_str: str | None = args.image_root or conv.image_root
    image_root: Path | None = Path(image_root_str) if image_root_str else None

    return recursive, toc_level, optimize, use_default_css, accessible, user_css, image_root


def main() -> None:
    """Top-level entry point invoked when running ``python -m md_to_pdf``.

    This function parses command-line arguments, reads the configuration file
    (via :func:`src.config.config.get_cached_settings`), configures logging,
    and iterates over every markdown file in the input directory performing a
    conversion using :func:`src.md_to_pdf.convert_md_file`.

    CLI arguments always take precedence over configuration-file values, which
    in turn override the hard-coded defaults in
    :class:`src.config.config.ConversionConfig`.

    Returns:
    - ``None``.  Errors are reported via the application logger or written to
      ``stderr`` for fatal configuration problems.
    """
    args = _build_parser().parse_args()

    try:
        settings = get_cached_settings(args.config)
        configure_logging(settings.logging)
    except Exception as exc:
        sys.stderr.write(f"Failed to load configuration: {exc}\n")
        return

    md_dir = Path(args.md_folder or settings.md_folder_path).resolve()
    pdf_dir = Path(args.pdf_folder or settings.pdf_folder_path).resolve()

    try:
        recursive, toc_level, optimize, use_default_css, accessible, user_css, image_root = _resolve_conversion_opts(
            args,
            settings.conversion,
        )
    except OSError as exc:
        logger.error("Failed to read CSS file: {}", exc)
        return

    if not md_dir.is_dir():
        logger.error("Source directory not found: {}", md_dir)
        return

    pdf_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Starting conversion from {} to {}", md_dir, pdf_dir)

    pattern = "**/*.md" if recursive else "*.md"
    md_files = list(md_dir.glob(pattern))
    if not md_files:
        logger.warning("No markdown files found in {}", md_dir)
        return

    count = 0
    for md_file in md_files:
        rel_path = md_file.relative_to(md_dir)
        pdf_file = pdf_dir / rel_path.with_suffix(".pdf")

        # if file exists, remove first
        if pdf_file.exists():
            pdf_file.unlink()

        pdf_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            convert_md_file(
                md_file,
                output_path=pdf_file,
                toc_level=toc_level,
                optimize=optimize,
                user_css=user_css,
                use_default_css=use_default_css,
                accessible=accessible,
                image_root=image_root,
            )
            logger.info("Converted: {} -> {}", md_file.name, pdf_file.name)
            count += 1
        except Exception as exc:
            logger.error("Failed to convert {}: {}", md_file, exc)

    logger.success("Completed conversion of {} file(s)", count)


if __name__ == "__main__":
    main()
