"""Logging configuration for the trading bot.

Sets up structured logging to both console and rotating file handler.
"""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

_LOG_FILE = Path(__file__).resolve().parent / "bot.log"


def setup_logging(level: int = logging.INFO, *, log_file: Optional[Path] = None) -> None:
    """Configure root logging once for console and file outputs."""
    if logging.getLogger().handlers:
        return  # Already configured

    log_path = log_file or _LOG_FILE
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(console_handler)
    root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger; ensure logging is configured first."""
    return logging.getLogger(name)
