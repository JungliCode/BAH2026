"""
src/utils/logger.py
===================
Structured logging setup using structlog + Python logging.
Every stage, module, and API request gets a correlated, JSON-friendly log.

Usage:
    from src.utils.logger import get_logger
    log = get_logger(__name__)
    log.info("tiles_created", count=1024, stage="preprocess")
"""

from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any

import structlog

from src.config.constants import (
    LOG_BACKUP_COUNT,
    LOG_DATE_FORMAT,
    LOG_FORMAT,
    MAX_LOG_FILE_SIZE_MB,
)
from src.config.settings import settings


def _configure_stdlib_logging() -> None:
    """Configure root Python logger with rotating file + stream handlers."""
    log_dir: Path = settings.logs_dir
    log_dir.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))

    # Remove any handlers added by imported libraries
    root_logger.handlers.clear()

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # ── Console handler ──────────────────────────────────────────────────────
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    root_logger.addHandler(stream_handler)

    # ── Rotating file handler ────────────────────────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_dir / "road_resilience.log",
        maxBytes=MAX_LOG_FILE_SIZE_MB * 1024 * 1024,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # ── Per-stage log file ───────────────────────────────────────────────────
    # Each pipeline stage writes to its own log for easy debugging
    for stage in ["ingest", "preprocess", "train", "predict", "postprocess", "graph", "analyse"]:
        stage_handler = logging.handlers.RotatingFileHandler(
            filename=log_dir / f"stage_{stage}.log",
            maxBytes=MAX_LOG_FILE_SIZE_MB * 1024 * 1024,
            backupCount=2,
            encoding="utf-8",
        )
        stage_handler.setFormatter(formatter)
        logging.getLogger(f"src.pipeline.{stage}").addHandler(stage_handler)


def _configure_structlog() -> None:
    """Configure structlog for structured, context-rich log records."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt=LOG_DATE_FORMAT),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # JSON in production, colourful dev output in development
            structlog.processors.JSONRenderer()
            if settings.is_production
            else structlog.dev.ConsoleRenderer(colors=True),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


# ── Public API ────────────────────────────────────────────────────────────────
_initialized = False


def setup_logging() -> None:
    """
    One-time logging setup — call at application startup.
    Idempotent: safe to call multiple times.
    """
    global _initialized
    if _initialized:
        return
    _configure_stdlib_logging()
    _configure_structlog()
    _initialized = True


def get_logger(name: str, **initial_ctx: Any) -> structlog.stdlib.BoundLogger:
    """
    Return a structlog-bound logger for the given module name.
    Optional keyword args are bound to every subsequent log call.

    Example:
        log = get_logger(__name__, stage="preprocess", city="bengaluru")
        log.info("started")  # logs: stage=preprocess city=bengaluru event=started
    """
    setup_logging()
    logger = structlog.get_logger(name)
    if initial_ctx:
        logger = logger.bind(**initial_ctx)
    return logger  # type: ignore[return-value]
