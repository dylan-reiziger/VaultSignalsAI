import logging
from logging.handlers import RotatingFileHandler

from config import LOCAL_DATA_DIRECTORY, LOG_BACKUP_COUNT, LOG_MAX_BYTES


def configure_logging() -> logging.Logger:
    log_directory = LOCAL_DATA_DIRECTORY / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("vaultsignals")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = RotatingFileHandler(
            log_directory / "vaultsignals.log",
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logger.addHandler(handler)
    return logger
