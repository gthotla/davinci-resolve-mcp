from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from src.utils.logger import setup_logger

load_dotenv()
logger = setup_logger()


@dataclass
class Settings:
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    resolve_script_path: Path = field(
        default_factory=lambda: Path(
            os.getenv(
                "RESOLVE_SCRIPT_PATH",
                "C:/ProgramData/Blackmagic Design/DaVinci Resolve/"
                "Support/Developer/Scripting/Modules",
            )
        )
    )
    mcp_transport: str = field(default="stdio")

    def __post_init__(self) -> None:
        logger.setLevel(getattr(logging, self.log_level.upper(), logging.INFO))


settings = Settings()
