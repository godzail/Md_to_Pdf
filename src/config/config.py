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


class Settings(BaseModel):
    """Settings for the application, loaded from TOML configuration.

    Parameters:
    - version: Application version.
    - prog: ProgConfig section for ISO sheet generation.
    - xls_rif: XlsRifConfig section for Excel cell references.
    - logging: LoggingConfig section for log level control.
    """

    version: str
    md_folder_path: str
    pdf_folder_path: str
    logging: LoggingConfig = LoggingConfig()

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

        config_data["logging"] = LoggingConfig(**config_data["logging"])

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
