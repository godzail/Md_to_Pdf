# Markdown → PDF — User Guide

This document explains how to use the Markdown→PDF converter included in this
repository, both from the command line and as a Python library. The instructions
match the actual behavior of the code (see `src/md_to_pdf.py` and `_main.py`).

Audience: authors generating PDFs from Markdown, CI teams, and developers who
want to integrate conversion into Python workflows.

Prerequisites

- Python 3.13+ (virtual environment recommended)
- `uv` to run project commands

Quick overview

- Runner: `_main.py` — reads `config.toml`, resolves options, and converts a
  folder of Markdown files to PDF while preserving the folder structure.
- Library: `src/md_to_pdf.py` — exposes `convert_md_file` and
  `convert_directory`.
- Configuration: `config.toml` with sensible defaults; CLI arguments override
  TOML values.

## Fast install & run

Create and activate a virtual environment and install the package in
editable/development mode:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
uv install
uv run pip install -e .
```

Run the project runner (converts `settings.md_folder_path` →
`settings.pdf_folder_path`):

```powershell
uv run _main.py
```

Show available options:

```powershell
uv run _main.py --help
```

## Configuration

The main file is `config.toml`. Common keys read by `_main.py`:

- `md_folder_path` — source directory for Markdown files
- `pdf_folder_path` — destination directory for generated PDFs
- `[conversion]` — default conversion settings (`ConversionConfig`)

Minimal example `config.toml`:

```toml
version = "0.1"
md_folder_path = "docs"
pdf_folder_path = "build/pdf"

[conversion]
recursive = true
toc_level = 2
optimize = true
use_default_style = true
```

Name and flag mapping (important)

- TOML field: `use_default_style` (in `ConversionConfig`).
- API parameter: `use_default_css` (in `convert_md_file`).
- CLI flag: `--no-default-style` (negates the default style).

Note: `_main.py` maps `use_default_style` → `use_default_css` when building
runtime options. If you have issues with styles, check the TOML file, CLI
flags, and API calls.

## Common CLI options

- `-n`, `--non-recursive` — do not scan subfolders
- `--toc-level N` — depth of the table of contents (0 disables it)
- `--no-optimize` — disable PDF optimization
- `--css-file PATH` — append the contents of a CSS file to the default CSS
- `--no-default-style` — do not load the default CSS
- `--accessible` — use the accessible stylesheet (`src/styles/accessible.css`)
- `--image-root PATH` — base directory to resolve relative image paths

Example: convert `docs/` to `out/` without recursion and without the default
style:

```powershell
uv run _main.py docs out --non-recursive --no-default-style
```

## Programmatic API (examples)

```python
from pathlib import Path
from src.md_to_pdf import convert_md_file, convert_directory

convert_md_file(Path('docs/guide.md'), output_path=Path('build/guide.pdf'), toc_level=2)
convert_directory(Path('docs'), recursive=True)
```

Important parameters: `toc_level`, `optimize`, `user_css` (string),
`use_default_css`, `accessible`, `image_root`.

## CSS and styling

- Included styles: `src/styles/default.css` and
  `src/styles/accessible.css`.
- To extend the style: use `--css-file` (CLI) or `user_css` (API).
- To replace the included style: use `--no-default-style`.
- Note: the PDF renderer supports a subset of CSS; avoid complex selectors and
  browser-specific features.

## Anchors, links and TOC — behavior

- Internal links like `[text](#anchor)` are removed before rendering to avoid
  errors when the renderer cannot find the target.
- If the renderer reports "No destination with id", the converter retries with
  `toc_level=0` to allow the conversion to complete.

This choice favors reliability for batch conversions at the cost of some
internal links.

## Images

- Relative paths are resolved by default relative to the Markdown file's
  directory.
- For a global behavior for image paths, use `--image-root`.

## Errors and retries

- Recoverable error: "No destination with id" → automatic retry with TOC
  disabled.
- Other errors are logged; `_main.py` continues with the next files.

## Performance

- Rendering is single-threaded; for large batches consider parallelization or
  streaming.

## Troubleshooting quick tips

- Missing images: check relative paths or set `--image-root`.
- PDF without style: check `use_default_style` or provide a valid CSS.
- "No destination with id": convert the file individually with
  `toc_level=0`.

## Development and verification

- Tests: `uv run pytest tests/`
- Lint: `ruff check .` and `ruff check . --fix`
