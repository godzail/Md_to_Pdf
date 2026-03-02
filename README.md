# md2pdf

> A modern Markdown to PDF converter with styling, table of contents generation, and accessibility support.

[![PyPI](https://img.shields.io/pypi/v/md2pdf?color=blue)](https://pypi.org/project/md2pdf/)
[![Python](https://img.shields.io/pypi/pyversions/md2pdf)](https://pypi.org/project/md2pdf/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

md2pdf converts Markdown files to beautifully styled PDF documents. It supports batch conversion, automatic table of contents generation, WCAG 2.2 accessible styling, and extensive customization options.

## Features

- **Single & Batch Conversion** — Convert individual files or entire directories
- **Table of Contents** — Automatic TOC generation with configurable depth
- **Two Built-in Themes**:
  - Default styling with professional typography and colors
  - WCAG 2.2 accessible stylesheet (high contrast, enhanced readability)
- **PDF Optimization** — Reduced file sizes without quality loss
- **Custom Styling** — Extend with your own CSS rules
- **Flexible Image Handling** — Resolves relative image paths automatically
- **Robust Error Handling** — Automatic retry on common PDF rendering issues

## Installation

```bash
pip install md2pdf
```

Or install from source:

```bash
pip install -e .
```

Requires Python 3.14+.

## Quick Start

### Command Line

Convert a single file:

```bash
md2pdf input.md output.pdf
```

Convert all Markdown files in a directory:

```bash
md2pdf docs/ output/
```

Show available options:

```bash
md2pdf --help
```

### Python API

```python
from pathlib import Path
from md_to_pdf import convert_md_file, convert_directory

# Convert a single file
convert_md_file(
    Path("input.md"),
    Path("output.pdf"),
    toc_level=2,
    optimize=True,
)

# Convert an entire directory
convert_directory(Path("docs"), recursive=True)
```

## CLI Options

| Option                  | Description                                    |
|-------------------------|------------------------------------------------|
| `-n`, `--non-recursive` | Do not recurse into subdirectories             |
| `--toc-level N`         | Heading level for TOC (default: 2, 0 disables) |
| `--no-optimize`         | Disable PDF optimization                       |
| `--css-file PATH`       | Append custom CSS rules                        |
| `--no-default-style`    | Do not include default CSS                     |
| `--accessible`          | Use WCAG 2.2 accessible stylesheet             |
| `--image-root PATH`     | Base directory for resolving image paths       |

### Configuration File

md2pdf can also read settings from `config.toml`:

```toml
version = "0.1"
md_folder_path = "docs"
pdf_folder_path = "build/pdf"

[conversion]
recursive = true
toc_level = 2
optimize = true
use_default_style = true
accessible = false
```

## CSS Themes

### Default Theme

Professional styling with colors, borders, and optimized typography for general-purpose documents.

### Accessible Theme

Conforms to WCAG 2.2 Success Criteria:

- **1.4.3/1.4.6**: #000000 on white (21:1 contrast ratio, exceeds AAA)
- **1.4.12**: Line-height >= 1.6, paragraph margin >= 2x font size
- **1.4.1**: Structure expressed via font-weight, borders, and size (not color alone)
- **2.4.6**: Clear heading hierarchy through size, weight, and borders

Use with `--accessible` flag or `accessible=True` in the API.

## Development

Clone the repository and set up the development environment:

```bash
uv sync
```

Run tests:

```bash
uv run pytest tests/
```

Lint and type check:

```bash
uv run ruff check .
uv run ty check .
```

## License

MIT License — see [LICENSE](LICENSE) for details.
