"""
Centralized Loguru logging configuration.
Import `logger` from this module anywhere in the app for consistent,
rotated, leveled logging to both stdout and file.
"""
import sys
from pathlib import Path

from loguru import logger

from app.config.settings import settings

_LOG_DIR = Path(settings.LOG_DIR)
_LOG_DIR.mkdir(parents=True, exist_ok=True)

logger.remove()

logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    colorize=True,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
)

logger.add(
    _LOG_DIR / "indcad_{time:YYYY-MM-DD}.log",
    level=settings.LOG_LEVEL,
    rotation="1 day",
    retention=f"{settings.LOG_RETENTION_DAYS} days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    backtrace=True,
    diagnose=False,
    enqueue=True,
)

logger.add(
    _LOG_DIR / "errors_{time:YYYY-MM-DD}.log",
    level="ERROR",
    rotation="1 day",
    retention=f"{settings.LOG_RETENTION_DAYS} days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    backtrace=True,
    diagnose=False,
    enqueue=True,
)

__all__ = ["logger"]
