"""Timestamped logging to console + rotating file (blueprint §15 rule 6)."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_CONFIGURED = False


def configure(logs_dir: Path, level: str = "INFO") -> None:
    global _CONFIGURED
    logger = logging.getLogger("studio")
    logger.setLevel(level.upper())
    logger.propagate = False
    # Reconfigure cleanly when the app factory runs again (tests, reloads).
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    fmt = logging.Formatter(
        "%(asctime)s %(levelname)-7s [%(name)s] %(message)s", "%Y-%m-%dT%H:%M:%S"
    )
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)

    logs_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        logs_dir / "backend.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)
    _CONFIGURED = True
