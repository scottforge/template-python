"""Integration tests for the command-line application."""

import shutil
import subprocess
import sys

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
        (["--name", "Alex", "--log-level", "WARNING"], "Hello, Alex!"),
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
    assert result.stdout == f"{expected_greeting}\n"
    assert not result.stderr


# Shows how to test the real cli for return codes and error messages
@pytest.mark.parametrize("as_module", [False, True], ids=["installed", "module"])
@pytest.mark.parametrize("log_args", [[], ["--log-level", "ERROR"]], ids=["default", "error"])
def test_cli_rejects_names_longer_than_twenty_characters(
    cli_executable: str, as_module: bool, log_args: list[str]
) -> None:
    long_name = "a" * 21
    command = [sys.executable, "-m", "template_python.main"] if as_module else [cli_executable]
    result = subprocess.run(
        [*command, "--name", long_name, *log_args],
        capture_output=True,
        check=False,
        encoding="utf-8",
        text=True,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert "Name is too long" in result.stderr
