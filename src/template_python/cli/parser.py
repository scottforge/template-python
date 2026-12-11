"""Command-line interface for the greeting application."""

import argparse
import logging
from dataclasses import dataclass

from template_python.config.logging import LOGGING_LEVELS

logger = logging.getLogger(__name__)


@dataclass
class CliArguments(argparse.Namespace):
    """Default values for command-line arguments."""

    name: str = "World"
    log_level: str = "INFO"


def parse_args(args: list[str] | None = None) -> CliArguments:
    """Parse command-line arguments.

    SystemExit is raised for invalid arguments (2) or when help is requested (0).

    Args:
        args: List of command-line arguments to parse. If None, defaults to sys.argv.

    Returns:
        The parsed name and logging level.
    """
    # By default, exit_on_error=True so invalid arguments cause SystemExit(2).
    parser = argparse.ArgumentParser(description="A simple greeting application.")
    parsed = CliArguments()

    _ = parser.add_argument(
        "--name",
        "-n",
        default=parsed.name,
        help="Name to greet.",
    )

    _ = parser.add_argument(
        "--log-level",
        "-l",
        default=parsed.log_level,
        type=str.upper,
        choices=LOGGING_LEVELS,
        help="Logging verbosity.",
    )

    # Return the parsed arguments with type safety
    # If args is None, argparse will use sys.argv by default
    _ = parser.parse_args(args, namespace=parsed)
    logger.debug("Arguments parsed: %s", parsed)
    return parsed
