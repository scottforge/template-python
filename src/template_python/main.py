"""Main entry point for the application."""

import logging
import sys

from .cli.parser import parse_args
from .config.logging import configure_logging

logger = logging.getLogger(__name__)
configure_logging("INFO")


def greet(name: str) -> str:
    """Greets the user with a personalized message.

    Args:
        name: The name of the person to greet.

    Returns:
        A greeting message for the given name, formatted as "Hello, {name}!".

    Raises:
        ValueError: if `name` is longer than 20 characters.
    """
    max_length = 20
    if len(name) > max_length:
        message = f"Name is too long, must be {max_length} characters or less."
        raise ValueError(message)
    return f"Hello, {name}!"


def main(args: list[str] | None = None) -> int:
    """Start the main application.

    Args:
        args: Optional command-line arguments.

    Returns:
        Zero on success, one on failure, or two on usage errors.
    """
    try:
        parsed = parse_args(args)
        configure_logging(parsed.log_level)
    except ValueError:
        logger.exception("Usage error caught by main.")
        return 2

    try:
        logger.debug("Application starting...")
        logger.info(greet(parsed.name))

        # Application logic enters from here.

    except ValueError:
        logger.exception("Application error caught by main")
        return 1

    logger.debug("Application stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
