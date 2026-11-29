"""Central logging for the framework.

All framework loggers are children of the ``qa`` logger, so one call to
:func:`configure_logging` controls the run log file. pytest captures the same
records per test; allure-pytest-bdd attaches them to each scenario as "log".
"""

from __future__ import annotations

import logging
from pathlib import Path

ROOT_LOGGER_NAME = "qa"
LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%H:%M:%S"


def configure_logging(level: str = "INFO", log_file: Path | None = None) -> logging.Logger:
    """Configure the root framework logger once per process."""
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(level)
    if logger.handlers:  # already configured in this process
        return logger

    formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    logger.propagate = True  # lets pytest capture the records (log_cli / Allure "log" attachment)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child of the framework logger, e.g. ``qa.LoginPage``."""
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")
