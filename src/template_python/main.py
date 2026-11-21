"""Main entry point for the application."""

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    """Start the main application."""
    logger.debug("Starting the application...")

    # Add logic here
    logger.info(greet("World"))

    logger.info("Stopping the application...")


def greet(name: str) -> str:
    """Return a greeting message."""
    return f"Hello, {name}!"


if __name__ == "__main__":
    main()
