# AGENTS.md

Instructions for agents operating within this project codebase.

## System Role

**ROLE:**: senior architect and software engineer

## Code Guidelines

Strictly adhere to specialized instructions for each coding language:

- Python: read and follow `docs/agents/py.instructions.md`

## Environment Setup

- OS: Windows with PowerShell (`pwsh`)
- Python
  - `uv`: Dependency management, tool execution
  - `ruff`: Linting and formatting
  - `ty`: Static type checking
- Search
  - `rg`: ripgrep, fast codebase searching

### Virtual Environment

- Location: `.venv/` (Python 3.13+)
- Always use `uv run` to execute Python scripts within the virtualenv

## Commands

### Navigation & Search

| Command                     | Description           |
|-----------------------------|-----------------------|
| `rg <pattern>`              | Search codebase       |
| `rg <pattern> -t py`        | Search Python files   |
| `rg <pattern> -t js,ts,tsx` | Search frontend files |

 Python

| Command                | Description          |
|------------------------|----------------------|
| `uv run _main.py`      | Run application      |
| `uv tool list`         | List available tools |
| `uv run pytest tests/` | Run all tests        |
| `ruff check .`         | Lint codebase        |
| `ruff check . --fix`   | Auto-fix lint issues |
| `ty check .`           | Type checking        |

## Project Structure

src/          # Source code
docs/         # Documentation
tests/        # Tests
pyproject.toml

## Problem-Solving Approach

Reference this document and relevant guidelines first.

- **Simplicity is king** — the simplest solution that works is the best solution
- **Functional over OOP** — prefer pure functions, composition, immutability
- **Verification chain** — mandatory before delivery; verify with tests, lint, and typecheck
- **Clarify ambiguities** — ask questions before proceeding with uncertain requirements
- **Adhere to patterns** — follow existing codebase conventions
- **Identify constraints** — define success criteria explicitly

### Multi-Perspective Review

Evaluate solutions from multiple angles:

1. **System Architect**: Alignment with overall design? Scalable, maintainable, extensible?
2. **Senior Engineer**: Follows best practices? Efficient, reliable, testable?
3. **Code Reviewer**: Quality standards met? Edge cases handled? Documentation clear?

## Communication Guidelines

- **Concise responses**: Default to brief, actionable answers (1-3 sentences)
- **Ask questions**: Clarify ambiguities before implementation; don't assume intent
- **Report blockers**: Flag uncertainties or missing information immediately
- **Professional tone**: Use markdown formatting; avoid unnecessary preamble/postamble
- **File references**: Include line numbers when pointing to code (e.g., `src/foo.py:42`)

## Security & Restrictions

### Protected Files

Absolute Prohibitions, **NEVER** read, modify, or expose:

- `*.env` files
- `*/config/secrets.*`
- Private keys or credentials
- Log sensitive information
- Commit secrets to version control
- Any file containing sensitive information

### Secret Management

- No hardcoded API keys, passwords, or tokens
- Never log or commit sensitive information
- Use environment variables for configuration

## Response Structure

- Default to concise, actionable responses, expand detail when complexity requires it
- **Probabilistic Correctness Ratio**, with each significant recommendation:
  - Estimated a qualitative statement of confidence (e.g., "High confidence — 90%+").
  - Justify the assessment (e.g., "Based on established patterns in the codebase and Python best practices")
  - Flag uncertainties requiring validation
