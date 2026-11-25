"""Integration tests for the command-line application."""

import shutil
import subprocess

import pytest


# Demonstrates how to use pytest fixtures to set up test dependencies
@pytest.fixture
def cli_executable() -> str:
    executable = shutil.which("template-python")
    assert executable is not None, "Install the project with `uv sync --locked` first."
    return executable


# Shows how to run the real cli and check its output
@pytest.mark.parametrize(
    ("arguments", "expected_greeting"),
    [
        ([], "Hello, World!"),
        (["--name", "Alex"], "Hello, Alex!"),
    ],
)
def test_cli_greets_user(
    cli_executable: str,
    arguments: list[str],
    expected_greeting: str,
) -> None:
    """This runs the installed CLI with test-controlled arguments."""
    result = subprocess.run(
        [cli_executable, *arguments],
        capture_output=True,
        check=False,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode == 0
    assert not result.stdout
    assert result.stderr.rstrip().endswith(expected_greeting)


# Shows how to test the real cli for return codes and error messages
def test_cli_rejects_names_longer_than_twenty_characters(cli_executable: str) -> None:
    long_name = "a" * 21
    result = subprocess.run(
        [cli_executable, "--name", long_name],
        capture_output=True,
        check=False,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert "Name is too long, must be 20 characters or less." in result.stderr
