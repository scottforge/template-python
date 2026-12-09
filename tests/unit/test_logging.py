"""Test logging configuration."""

import pytest

from template_python.config.logging import configure_logging


def test_configure_logging_rejects_invalid_level() -> None:
    with pytest.raises(ValueError, match=r"^Invalid log level: INVALID$"):
        configure_logging("INVALID")
