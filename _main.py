"""Main entry point for Markdown to PDF conversion."""

import sys
from pathlib import Path

from loguru import logger

from src.config.config import configure_logging, get_cached_settings
from src.md_to_pdf import convert_md_file


def main() -> None:
    """Load settings and convert markdown files from the configured directory."""
    try:
        settings = get_cached_settings("config.toml")
        configure_logging(settings.logging)
    except Exception as exc:
        sys.stderr.write(f"Failed to load configuration: {exc}\n")
        return

    md_dir = Path(settings.md_folder_path).resolve()
    pdf_dir = Path(settings.pdf_folder_path).resolve()

    if not md_dir.is_dir():
        logger.error("Source directory not found: {}", md_dir)
        return

    pdf_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Starting conversion from {} to {}", md_dir, pdf_dir)

    md_files = list(md_dir.glob("**/*.md"))
    if not md_files:
        logger.warning("No markdown files found in {}", md_dir)
        return

    count = 0
    for md_file in md_files:
        # Calculate output path relative to md_dir to preserve structure if needed,
        # but for simplicity we'll just put them in pdf_dir for now or replicate structure.
        # Let's replicate structure if it's nested.
        rel_path = md_file.relative_to(md_dir)
        pdf_file = pdf_dir / rel_path.with_suffix(".pdf")
        pdf_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            convert_md_file(md_file, output_path=pdf_file)
            logger.info("Converted: {} -> {}", md_file.name, pdf_file.name)
            count += 1
        except Exception as exc:
            logger.error("Failed to convert {}: {}", md_file, exc)

    logger.success("Completed conversion of {} file(s)", count)


if __name__ == "__main__":
    main()
