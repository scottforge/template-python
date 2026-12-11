"""Application logging configuration."""

import logging
import sys

logger = logging.getLogger(__name__)

TRACE = 5
LOGGING_LEVELS = {
    "TRACE": TRACE,
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}
# Looks like: yyyy-mm-dd hh:mm:ss,sss LEVEL    [filename:lineno] message
LOGGING_FORMAT_DEBUG = "%(asctime)s %(levelname)-8s [%(filename)s:%(lineno)d] %(message)s"
LOGGING_FORMAT = "%(levelname)-8s [%(filename)s:%(lineno)d] %(message)s"

logging.addLevelName(TRACE, "TRACE")


def configure_logging(level: str) -> None:
    """Configure default logging for the application.

    The basic configuration is set to log to stderr with a simple format.

    Args:
        level: The named logging level.

    Raises:
        ValueError: If `level` is not a recognized logging level.
    """
    numeric_level: int | None = LOGGING_LEVELS.get(level.upper())

    if numeric_level is None:
        msg = f"Invalid log level: {level}"
        raise ValueError(msg)

    logging.basicConfig(
        level=numeric_level,
        format=LOGGING_FORMAT_DEBUG if numeric_level <= logging.DEBUG else LOGGING_FORMAT,
        stream=sys.stderr,
        force=True,
    )

    logger.debug("Logging configured with level: %s", level)
