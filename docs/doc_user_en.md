# Markdown‑to‑PDF Converter — User Guide

A lightweight Python utility for transforming Markdown documents into styled PDF files. It is designed for batch processing of directories while preserving structure, with sensible defaults and easy overrides. You can use the library directly or run the packaged command‑line runner.

This guide walks through installation, configuration, usage, API, and troubleshooting, and includes a deeper analysis of implementation details and corner cases. Examples throughout assume you are using `uv` (the project’s preferred environment manager).

---

## 1. Overview

- **Goal:** Convert `.md` files to `.pdf` with consistent styling and optional table‑of‑contents.
- **Core modules:** `src/md_to_pdf.py` (conversion logic) and `_main.py` (runner).
- **Dependencies:** Python 3.13+, PyMuPDF (for HTML→PDF rendering), and `markdown_pdf` helper classes.

High‑level workflow: the runner reads settings, discovers markdown files, invokes `convert_md_file` for each path, and writes output PDFs mirroring the input tree.

---

## 2. Prerequisites & installation

1. Clone the repository and open a PowerShell prompt in the workspace.
2. Ensure you have Python 3.13+ installed. The project uses `uv` to manage the virtual environment.
   If `uv` is not installed, run `pip install uv`.
3. Create and populate the virtual environment:

   ```powershell
   python -m venv .venv             # create venv
   .\.venv\Scripts\Activate.ps1  # activate on Windows
   uv install                       # install dependencies from pyproject.toml
   uv run pip install -e .          # editable install of the package
   ```

4. From now on, prefix commands with `uv run` to ensure the proper interpreter and libs are used.

> _Tip:_ Running `uv run _main.py --help` after installation should print a usage message, confirming the environment is set up.

---

## 3. Configuration

`_main.py` loads a TOML configuration via `src.config.config.get_cached_settings`. The default file is `config.toml` in the workspace root. You may supply a custom path with `--config`.

### Required keys

```toml
md_folder_path = "docs"      # directory to scan for .md files
pdf_folder_path = "build/pdf" # where to write resulting PDFs
```

### Conversion table

```toml
[conversion]
recursive = true        # traverse subdirectories
toc_level = 2           # max heading level for TOC; 0 disables
optimize = true         # run the built‑in PDF optimizer
use_default_style = true # inject bundled CSS
# css_file = "my.css"  # append additional stylesheet
# image_root = "assets" # override image resolution root
```

### Logging

```toml
[logging]
level = "INFO"         # standard Python log level
```

_Override order:_ CLI args > environment variables (if any) > `config.toml` > defaults.

---

## 4. Quick start examples

Convert every markdown in the configured folder:

```powershell
uv run _main.py
```

Convert a specific source directory:

```powershell
uv run _main.py docs            # uses default pdf_folder_path
uv run _main.py docs out/pdf    # override both input and output
```

Exclude recursion and disable optimization:

```powershell
uv run _main.py docs out --non-recursive --no-optimize
```

Supply a custom config file:

```powershell
uv run _main.py --config path/to/other.toml
```

---

## 5. Command‑line reference

The runner simply wraps the library; most flags are forwarded.

| Option | Meaning |
|--------|---------|
| `-n`, `--non-recursive` | Only top‑level files
| `--toc-level N` | Table of contents depth (0 disables)
| `--no-optimize` | Skip PDF optimization
| `--css-file PATH` | Additional CSS to append
| `--no-default-style` | Do not inject built‑in CSS
| `--image-root PATH` | Base for resolving relative images
| `--config PATH` | TOML config to load
| `--help` | Show usage message |

Flags set on the CLI override configuration settings.

---

## 6. Library API

The conversion functions are exposed for programmatic use.

```python
from pathlib import Path
from src.md_to_pdf import (
    convert_md_file, convert_directory, MarkdownPdf
)

# single file
convert_md_file(
    Path('doc.md'),
    output_path=Path('build/doc.pdf'),
    toc_level=2,
    optimize=True,
    user_css=None,
    image_root=None,
)

# entire directory
convert_directory(
    Path('docs'),
    recursive=True,
    toc_level=2,
    optimize=True,
    user_css=None,
    image_root=None,
)
```

### Parameters

- `md_path` / `directory`: `Path` to source markdown.
- `output_path`: optional `Path` for a single file output.
- `toc_level` (`int`): maximum header level to include in the generated TOC.
- `optimize` (`bool`): whether to run the built‑in PDF optimizer.
- `user_css` (`str`|`None`): CSS text appended to default style; ignored if `use_default_style=False`.
- `image_root` (`Path`|`None`): base path for relative image URLs; defaults to the markdown’s parent directory unless overridden globally.

> _Note:_ `convert_directory` will call `convert_md_file` internally for each discovered `.md` file.

---

## 7. Styling and CSS

A minimal default stylesheet is embedded (`_default_css()` in `src/md_to_pdf.py`). It targets PyMuPDF’s limited subset of HTML/CSS and avoids complex selectors.

To customize:

- Append via `--css-file` or `user_css` param.
- Provide a full stylesheet and disable the default with `--no-default-style`.

**Warning:** unsupported CSS rules may be ignored silently or produce layout glitches. Avoid pseudo‑classes, custom fonts, and advanced media queries.

> _Tip:_ Keep your CSS under 500 lines for faster parsing by the renderer.

---

## 8. Anchors, links, and TOC

Internal links (`[text](#anchor)`) are sanitized before rendering because PyMuPDF will raise an error if the target ID is missing. The implementation currently strips all such links via regex and retries with `toc_level=0` if the renderer complains. This results in a TOC without clickable entries and removed internal anchors.

### Recommendations

- Ensure headings have consistent ids (e.g. `# My heading` → `#my-heading`).
- Avoid broken links; the conversion passes through and may silently drop them.
- Future improvements could map anchors to PDF bookmarks or warn when links are removed.

---

## 9. Images and resource paths

By default, relative image URLs (`![alt](images/foo.png)`) are resolved against the parent directory of the markdown file. When converting a directory tree, each file uses its own base. Override this using the global `--image-root` option.

Edge case: if you convert nested files with a single `image_root`, you must ensure all relative paths refer to that root (e.g., `../assets`).

---

## 10. Error handling & retries

The code traps `PyMuPDF` exceptions during the rendering step. If the message contains "No destination with id", the converter retries with `toc_level=0` since the failure often stems from TOC link issues. Other errors propagate and terminate the run unless captured by the caller.

There is no `--skip-on-error` flag; converting in batch will stop at the first unhandled exception. You can wrap `convert_directory` in your own try/except loop when using the API.

---

## 11. Performance considerations

Rendering is single threaded and occurs in‑process. Large documents or deep directory trees consume memory proportional to the HTML DOM. For most use cases this is acceptable, but:

- Converting hundreds of files sequentially may take several minutes.
- Very large markdown inputs (>50 MB) may trigger PyMuPDF’s internal limits.

Suggested future enhancements:

1. Add a worker pool with configurable concurrency.
2. Stream sections to disk instead of building the entire DOM in memory.
3. Provide `--fail-fast` and `--summary-report` options to accumulate per-file results.

---

## 12. Directory structure preservation

`_main.py` preserves the relative path of each markdown file when writing to the output directory. For example:

```
docs/foo/bar.md  → build/pdf/foo/bar.pdf
```

The output directory is created automatically. Existing PDFs are overwritten without warning.

---

## 13. Troubleshooting

- **"No destination with id"**: Retry the offending file with `toc_level=0` manually or fix broken internal links.
- **Missing images**: Check that paths are correct relative to either the markdown file or the global `image_root`.
- **PDF looks unstyled**: Ensure `use_default_style` is true or provide a CSS file. Run with `--css-file` to print the CSS being applied (add a debug print in code if needed).
- **Conversion crashes mid-run**: Run with `python -m src.md_to_pdf` on individual files to isolate the error.

---

## 14. Development

### Tests

```powershell
uv run pytest tests/           # run all tests
```

Tests cover core functions in `tests/test_md_to_pdf.py` and the CLI interface in `tests/test_main.py`.

### Linting & type checking

```powershell
ruff check .                  # lint
ruff check . --fix            # auto‑fix style issues
ty check .                    # mypy/typing
```

Follow the patterns in existing files when adding new code.

---

## 15. Contributing & extension points

- Add new features in `src/md_to_pdf.py` or the runner as appropriate.
- Update or add tests for every new behavior.
- Document configuration options or new CLI flags in this guide and the Italian translation.
- Use `backlog` scripts (see `backlog/config.yml`) for task management if you maintain the project.

---

## 16. Further reading & analysis

The earlier section of this document contains a ULTRATHINK analysis covering anchor handling, CSS limitations, image resolution, error retry logic, performance, and file structure. Refer back to it when planning major changes. If you request further enhancements, priorities are:

1. Anchor/bookmark preservation
2. Summary reporting and error accumulation
3. Configurable concurrency
4. CSS validation helper

---

## 17. CLI example commands

```powershell
# convert docs/ recursively with default settings
uv run _main.py

# one‑off file conversion
tree docs | select-string "\.md$" | % { uv run _main.py $_.Line $("out/" + (Split-Path $_.Line -Leaf).Replace('.md','.pdf')) }

# use custom stylesheet
uv run _main.py docs out --css-file custom.css
```

---

## 18. Getting help

If you need assistance or want the author to implement a suggested improvement, open an issue or pull request in the repository. Mention which of the prioritized items you'd like tackled (anchor preservation, summary reporting, concurrency, CSS checker).

_End of user guide._

## Usage

- Convert all markdown files in the configured folder (default `docs`) into PDFs preserving relative structure (as implemented by `_main.py`).
  You can optionally override the source and target directories on the command
  line – the first positional argument replaces `md_folder_path` and the second
  overrides `pdf_folder_path` in the configuration.

```powershell
uv run _main.py                # use paths from config.toml
uv run _main.py docs           # only override source folder
uv run _main.py docs out/pdf   # override both source and destination
```

- Use the library directly to convert a directory or file (script-style):

```python
from src.md_to_pdf import convert_md_file, convert_directory
convert_md_file(Path('doc.md'))
# or
convert_directory(Path('docs'), recursive=True)
```

- CLI offered by `src/md_to_pdf.py` (if run directly) supports options: `--non-recursive`, `--toc-level`, `--no-optimize`, `--css-file`, `--no-default-style`, and `--image-root`.

## Styling and CSS

- Default CSS is injected via `_default_css()` in `src/md_to_pdf.py`. Override or append by using the `--css-file` CLI option or calling `convert_md_file(..., user_css='...')`.
- Note: the CSS subset supported is limited by the HTML renderer used by PyMuPDF (typically a restricted subset). Avoid advanced selectors and pseudo-classes.

## Edge cases, weaknesses, and ULTRATHINK analysis

Deep reasoning chain:

1. Internal links and TOC interplay
   - Observation: `convert_md_file` strips internal anchor links of the form `[text](#anchor)` with a regex before rendering because the PDF renderer can fail if the target is missing.
   - Risk: Removing links silently reduces navigation fidelity of the generated PDF.
   - Recommendation: Instead of removing links wholesale, map anchors to explicit bookmarks (if supported) or detect missing anchors and only remove the failing subset. Alternatively emit a conversion warning listing removed links.

2. CSS and rendering reliability
   - Observation: `_default_css()` targets compatibility with PyMuPDF's HTML renderer and intentionally avoids advanced CSS.
   - Risk: Users may add unsupported CSS via `--css-file` causing rendering differences or failures.
   - Recommendation: Document the supported CSS subset prominently and provide a small CSS validator (or a helper) that warns if unsupported constructs are used.

3. Image path resolution and portability
   - Observation: `image_root` defaults to each markdown's parent directory which matches browser semantics.
   - Edge case: When mass-converting directory trees and supplying a single `--image-root`, relative paths in deeply nested files may break.
   - Recommendation: Offer a mapping mode that preserves file-local resolution by default (current behavior) and document `--image-root` as a global override for pack-file use cases.

4. Error handling & retries
   - Observation: The code retries conversion with `toc_level=0` when a PyMuPDF "No destination with id" error occurs (this addresses internal link failures).
   - Strength: This is pragmatic and avoids failing entire runs on a common renderer bug.
   - Recommendation: Expand error handling to capture and report other recoverable renderer exceptions (with a per-file failure summary) and provide a `--skip-on-error` or `--fail-fast` CLI flag.

5. Performance and resource usage
   - Observation: Converting large numbers of files or very long documents may consume significant memory, especially when PyMuPDF holds large DOMs.
   - Recommendation: Add configurable concurrency (worker pool) with a tunable batch size and a memory-usage safeguard. Provide an option to stream-serialize large sections rather than rendering whole-document in-memory where supported.

6. File structure preservation
   - Current behavior in `_main.py`: replicates source subdirectory structure inside the target `pdf_dir` which is the most useful default for large docs. Confirmed by code that calculates `rel_path = md_file.relative_to(md_dir)` before writing.

## Troubleshooting and common fixes

- "No destination with id" runtime errors: The code already retries with `toc_level=0`. If errors persist, try converting the problematic file directly with `convert_md_file(..., toc_level=0)` or remove problematic anchors.
- Missing images: Verify that relative image paths are resolved from each markdown file's parent directory unless you supplied `--image-root`.
- CSS rendering artifacts: Remove advanced selectors and test incrementally by supplying a minimal CSS via `--css-file`.

## Development and tests

- Tests are located in `tests/` — run them with `uv run pytest tests/`.
- Lint and formatting: `ruff check .` and `ruff check . --fix`.
- Type checking: `ty check .` (per `AGENTS.md`).

## Contributing and extension points

- To add features, follow the code-style and testing guidelines in `AGENTS.md`.
- Recommended PR checklist:
  - Add or update tests under `tests/`.
  - Run `ruff` and `ty` locally and fix issues.
  - Add configuration examples to `config.toml` and document changes in `docs/`.

## Suggested immediate improvements (prioritized)

1. Improve anchor handling to preserve navigation via bookmarks rather than stripping links.
2. Provide a `--summary-report` CLI option that emits a YAML/JSON file listing successes, failures, and warnings per-file.
3. Add a configurable concurrency mechanism to speed up large-batch conversions safely.
4. Document supported CSS features and add a preflight CSS checker.

## Contact and further help

If you need a walkthrough or want me to implement one of the suggested improvements, tell me which item to prioritize (anchor preservation, summary reporting, concurrency, or CSS checker) and I'll open a targeted PR.

-- end of document

## Commands and CLI options

This section lists the ways to run the converter and explains each available option with examples.

### Run the project runner (recommended)

```powershell
uv run _main.py [--help]
```

- Description: Runs the repository's main entrypoint which loads `config.toml` via `src.config.config.get_cached_settings`, sets up logging, and converts all markdown files from `settings.md_folder_path` into PDF files in `settings.pdf_folder_path` while preserving directory structure.
- Notes: Use `uv` to ensure the virtual environment and dependencies are used.

### Run the library script directly (`src/md_to_pdf.py`)

```powershell
python -m src.md_to_pdf [directory] [options]
```

- Positional `directory` (optional): Directory containing markdown files (defaults to `docs`).
- Options:
  - `-n`, `--non-recursive`: Do not recurse into subdirectories; only convert top-level `.md` files.
  - `--toc-level N`: Include headings up to level N in the generated table of contents (default 2). Use `0` to disable TOC.
  - `--no-optimize`: Disable any PDF optimization the converter performs.
  - `--css-file PATH`: Path to a CSS file whose contents will be appended to the default CSS and applied to the HTML renderer.
  - `--no-default-style`: Do not inject the bundled `_default_css()` styles; useful if you provide a complete stylesheet.
  - `--image-root PATH`: Base directory used to resolve relative image paths across all markdown files. If omitted, each markdown's parent directory is used.

Examples:

Convert the `docs/` directory recursively (default):

```powershell
python -m src.md_to_pdf
```

Convert only top-level markdown files and append a custom CSS:

```powershell
python -m src.md_to_pdf . --non-recursive --css-file my_styles.css
```

### Programmatic API (use from Python)

You can import and call functions directly in your Python code:

```python
from pathlib import Path
from src.md_to_pdf import convert_md_file, convert_directory

# Convert a single file with options
convert_md_file(Path('doc.md'), output_path=Path('out/doc.pdf'), toc_level=2, optimize=True)

# Convert a directory programmatically
convert_directory(Path('docs'), recursive=True, toc_level=2, optimize=True, user_css=None)
```

- Parameters explained (programmatic):
  - `md_path` / `directory`: Path to the source markdown file or directory.
  - `output_path`: Optional Path for the generated PDF file (single-file conversion).
  - `toc_level`: Integer: maximum heading level to include in TOC (0 to disable).
  - `optimize`: Bool: enable/disable PDF optimization.
  - `user_css`: Optional CSS string appended to default CSS (or replaces if default disabled).
  - `image_root`: Optional Path used to resolve relative image URLs; defaults to the markdown file's parent directory when not supplied.

### Recommended workflows and examples

- Batch convert using the project's runner (reads `config.toml`):

```powershell
uv run _main.py
```

- Convert a single file and specify output explicitly:

```powershell
python -c "from pathlib import Path; from src.md_to_pdf import convert_md_file; convert_md_file(Path('docs/guide.md'), output_path=Path('build/guide.pdf'))"
```

- Disable default CSS and use your stylesheet:

```powershell
python -m src.md_to_pdf docs --no-default-style --css-file custom.css
```
