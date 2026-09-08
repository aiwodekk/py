import logging
import sys
import time
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from app.core.config import get_settings

settings = get_settings()


def _utc8(secs):
    """日志时间统一显示为北京时间(UTC+8)。"""
    return time.gmtime(secs + 8 * 3600)


class SafeFormatter(logging.Formatter):
    """在 format() 时对缺失字段做兜底，避免第三方 logger(如 starlette)触发 KeyError。"""

    converter = staticmethod(_utc8)

    def format(self, record):
        record.request_id = getattr(record, "request_id", "-")
        record.user_id = getattr(record, "user_id", "-")
        return super().format(record)


class ContextFilter(logging.Filter):
    def filter(self, record):
        record.request_id = getattr(record, "request_id", "-")
        record.user_id = getattr(record, "user_id", "-")
        return True


def setup_logging() -> logging.Logger:
    log_dir = Path(settings.file_storage_path) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger("app")
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    root_logger.setLevel(log_level)
    root_logger.addFilter(ContextFilter())

    if root_logger.handlers:
        return root_logger

    fmt = SafeFormatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] [request:%(request_id)s] [user:%(user_id)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    max_bytes = settings.LOG_FILE_MAX_SIZE_MB * 1024 * 1024
    backup_count = settings.LOG_FILE_BACKUP_COUNT

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(log_level)
    console.setFormatter(fmt)
    root_logger.addHandler(console)

    file_handler = RotatingFileHandler(
        log_dir / "app.log", maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)
    root_logger.addHandler(file_handler)

    error_handler = RotatingFileHandler(
        log_dir / "error.log", maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(fmt)
    root_logger.addHandler(error_handler)

    access_handler = TimedRotatingFileHandler(
        log_dir / "access.log", when="midnight", interval=1, backupCount=30, encoding="utf-8"
    )
    access_handler.setLevel(logging.INFO)
    access_handler.setFormatter(fmt)
    root_logger.addHandler(access_handler)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"app.{name}")
