"""Logging configuration."""

import logging
import sys


def configure_logging(level: str) -> None:
    """Configure root logging with a consistent, grep-friendly format."""
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        stream=sys.stdout,
        force=True,
    )
    for noisy in ("yfinance", "peewee", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
