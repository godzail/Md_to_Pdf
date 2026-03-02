"""Config module."""

import sys
import tomllib
from pathlib import Path

from cachetools.func import lru_cache
from loguru import logger
from pydantic import BaseModel, field_validator

_VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


class LoggingConfig(BaseModel):
    """Logging configuration.

    Parameters:
    - level: Minimum log level to emit (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    """

    level: str = "INFO"

    @field_validator("level")
    @classmethod
    def _validate_level(cls, v: str) -> str:
        upper = v.upper()
        if upper not in _VALID_LOG_LEVELS:
            msg = f"Invalid log level {v!r}. Choose from: {sorted(_VALID_LOG_LEVELS)}"
            raise ValueError(msg)
        return upper


class ConversionConfig(BaseModel):
    """Default conversion options applied to every file processed by the runner.

    All fields correspond to the matching CLI flags on ``_main.py`` and
    ``src/md_to_pdf.py``.  CLI flags always take precedence when provided.

    Parameters:
    - recursive: Recurse into subdirectories (default: True).
    - toc_level: Maximum heading level included in the TOC; 0 disables it (default: 2).
    - optimize: Enable PDF optimization (default: True).
    - css_file: Path to an extra CSS file appended to the built-in styles (default: None).
    - use_default_style: Inject the built-in colour/typography CSS (default: True).
    - accessible: Use the WCAG 2.2 accessible stylesheet instead of the default one (default: False).
    - image_root: Base directory for resolving relative image paths (default: None, each file's parent).
    """

    recursive: bool = True
    toc_level: int = 2
    optimize: bool = True
    css_file: str | None = None
    use_default_style: bool = True
    accessible: bool = False
    image_root: str | None = None


class Settings(BaseModel):
    """Settings for the application, loaded from TOML configuration.

    Parameters:
    - version: Application version.
    - md_folder_path: Source directory for markdown files.
    - pdf_folder_path: Destination directory for generated PDFs.
    - logging: LoggingConfig section for log level control.
    - conversion: ConversionConfig section for PDF conversion defaults.
    """

    version: str
    md_folder_path: str
    pdf_folder_path: str
    logging: LoggingConfig = LoggingConfig()
    conversion: ConversionConfig = ConversionConfig()

    @classmethod
    def from_toml(cls, config_path: str = "config.toml") -> "Settings":
        """Create Settings instance from TOML file.

        Parameters:
        - config_path: Path to the TOML configuration file.

        Returns:
        - Settings instance initialized with values from TOML file.

        Raises:
        - FileNotFoundError: If the config file doesn't exist.
        - tomllib.TOMLDecodeError: If the TOML file is invalid.
        """
        config = Path(config_path)
        if not config.is_file():
            msg = f"Configuration file not found: {config}"
            raise FileNotFoundError(msg)

        with config.open("rb") as f:
            config_data = tomllib.load(f)

        config_data["logging"] = LoggingConfig(**config_data.get("logging", {}))
        if "conversion" in config_data:
            config_data["conversion"] = ConversionConfig(**config_data["conversion"])

        return cls(**config_data)


def configure_logging(config: LoggingConfig) -> None:
    """Configure the application logger from the provided logging config.

    Removes any previously registered Loguru sinks and installs a single
    stdout sink using the level specified in *config*.  Call this once at
    application startup before any log messages are emitted.

    Parameters:
    - config: LoggingConfig instance carrying the desired minimum log level.
    """
    logger.remove()
    logger.add(
        sys.stdout,
        format="<cyan>{time:YYYY-MM-DD HH:mm:ss}</cyan> | <yellow>{level: <8}</yellow> | {message}",
        colorize=True,
        level=config.level,
    )


@lru_cache
def get_cached_settings(config_path: str = "config.toml") -> Settings:
    """Return a cached Settings instance from the provided TOML file.

    Parameters:
    - config_path: Path to the TOML configuration file.

    Returns:
    - Settings instance.
    """
    return Settings.from_toml(config_path)
