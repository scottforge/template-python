"""Command-line interface for the greeting application."""

import argparse
from dataclasses import dataclass


@dataclass
class CliArguments(argparse.Namespace):
    """Default values for command-line arguments."""

    name: str = "World"


def parse_args(args: list[str] | None = None) -> CliArguments:
    """Parse command-line arguments.

    Returns:
        The parsed name and logging level.
    """
    parser = argparse.ArgumentParser(description="A simple greeting application.")
    parsed = CliArguments()

    _ = parser.add_argument(
        "--name",
        "-n",
        default=parsed.name,
        help="Name to greet.",
    )

    # Return the parsed arguments with type safety
    _ = parser.parse_args(args, namespace=parsed)
    return parsed
