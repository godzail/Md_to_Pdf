"""Main entry point for Markdown to PDF conversion."""

import argparse
import sys
from pathlib import Path

from loguru import logger

from src.config.config import ConversionConfig, configure_logging, get_cached_settings
from src.md_to_pdf import convert_md_file


def _build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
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
    parser.add_argument(
        "-n",
        "--non-recursive",
        action="store_true",
        default=False,
        help="Only convert top-level .md files; do not recurse into subdirectories.",
    )
    parser.add_argument(
        "--toc-level",
        type=int,
        default=None,
        metavar="N",
        help="Max heading level included in the TOC (0 to disable). Overrides config default.",
    )
    parser.add_argument(
        "--no-optimize",
        action="store_true",
        default=False,
        help="Disable PDF optimization.",
    )
    parser.add_argument(
        "--css-file",
        default=None,
        metavar="PATH",
        help="CSS file whose contents are appended to the default styles.",
    )
    parser.add_argument(
        "--no-default-style",
        action="store_true",
        default=False,
        help="Do not inject the bundled default CSS styles.",
    )
    parser.add_argument(
        "--image-root",
        default=None,
        metavar="PATH",
        help="Base directory for resolving relative image paths (default: each file's parent).",
    )
    return parser


def _resolve_conversion_opts(
    args: argparse.Namespace,
    conv: ConversionConfig,
) -> tuple[bool, int, bool, bool, str | None, Path | None]:
    """Merge CLI flags with config defaults; CLI always wins.

    Returns ``(recursive, toc_level, optimize, use_default_css, user_css, image_root)``.
    """
    recursive: bool = conv.recursive and not args.non_recursive
    toc_level: int = args.toc_level if args.toc_level is not None else conv.toc_level
    optimize: bool = conv.optimize and not args.no_optimize
    use_default_css: bool = conv.use_default_style and not args.no_default_style

    css_file_path: str | None = args.css_file or conv.css_file
    user_css: str | None = Path(css_file_path).read_text(encoding="utf-8") if css_file_path else None

    image_root_str: str | None = args.image_root or conv.image_root
    image_root: Path | None = Path(image_root_str) if image_root_str else None

    return recursive, toc_level, optimize, use_default_css, user_css, image_root


def main() -> None:
    """Load settings and convert markdown files.

    CLI arguments always take precedence over configuration-file values, which
    in turn override the hard-coded defaults in
    :class:`src.config.config.ConversionConfig`.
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
        recursive, toc_level, optimize, use_default_css, user_css, image_root = _resolve_conversion_opts(
            args, settings.conversion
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
        pdf_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            convert_md_file(
                md_file,
                output_path=pdf_file,
                toc_level=toc_level,
                optimize=optimize,
                user_css=user_css,
                use_default_css=use_default_css,
                image_root=image_root,
            )
            logger.info("Converted: {} -> {}", md_file.name, pdf_file.name)
            count += 1
        except Exception as exc:
            logger.error("Failed to convert {}: {}", md_file, exc)

    logger.success("Completed conversion of {} file(s)", count)


if __name__ == "__main__":
    main()
