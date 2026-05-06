"""Logging configuration for LearnForge."""
from __future__ import annotations

import logging
import sys


def configure_logging(level: str = "WARNING") -> None:
    """Set up root logger. Call once at CLI startup."""
    numeric = getattr(logging, level.upper(), logging.WARNING)
    logging.basicConfig(
        level=numeric,
        format="%(asctime)s  %(name)-32s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )
    # Keep third-party loggers quiet unless explicitly debugging.
    if numeric > logging.DEBUG:
        for noisy in ("httpx", "httpcore", "openai", "anthropic"):
            logging.getLogger(noisy).setLevel(logging.WARNING)
