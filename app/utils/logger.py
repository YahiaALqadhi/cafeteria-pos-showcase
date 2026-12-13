import logging
from logging.handlers import RotatingFileHandler

from app.config.settings import (
    APP_NAME,
    LOGS_DIR,
)


LOG_FILE_NAME = "cafeteria_system.log"

LOG_FORMAT = (
    "%(asctime)s | "
    "%(levelname)s | "
    "%(name)s | "
    "%(message)s"
)

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

MAX_LOG_FILE_SIZE = 5 * 1024 * 1024

BACKUP_LOG_FILE_COUNT = 5


def configure_logging() -> None:
    """
    Configure application logging.

    Logs are written to:
        logs/cafeteria_system.log

    Log rotation prevents the file from growing indefinitely.
    """

    root_logger = logging.getLogger()

    if root_logger.handlers:
        return

    LOGS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    root_logger.setLevel(
        logging.INFO
    )

    formatter = logging.Formatter(
        fmt=LOG_FORMAT,
        datefmt=DATE_FORMAT,
    )

    log_file_path = (
        LOGS_DIR
        / LOG_FILE_NAME
    )

    file_handler = RotatingFileHandler(
        filename=log_file_path,
        maxBytes=MAX_LOG_FILE_SIZE,
        backupCount=BACKUP_LOG_FILE_COUNT,
        encoding="utf-8",
    )

    file_handler.setLevel(
        logging.INFO
    )

    file_handler.setFormatter(
        formatter
    )

    root_logger.addHandler(
        file_handler
    )


def get_logger(
    name: str,
) -> logging.Logger:
    """
    Return a named application logger.

    Logging is configured automatically when needed.
    """

    configure_logging()

    return logging.getLogger(
        name
    )