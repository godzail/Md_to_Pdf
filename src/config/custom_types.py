"""Type definitions used across the project."""

from datetime import datetime
from typing import Literal

ProjectInfo = str | datetime | int | float | None
Y_N = Literal["Y", "N"]
