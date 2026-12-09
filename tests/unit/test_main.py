"""Test the main module."""

import pytest

from template_python.main import greet, main


@pytest.fixture
def called() -> dict[str, str]:
    return {}


# Demonstrates how to use pytest.mark.parametrize to test multiple cases
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Alice", "Hello, Alice!"),
        ("Bob", "Hello, Bob!"),
        ("", "Hello, !"),
        ("a" * 20, f"Hello, {'a' * 20}!"),
    ],
)
def test_greet(name: str, expected: str) -> None:
    assert greet(name) == expected


# Demonstrates how to test for exceptions using pytest.raises
def test_greet_rejects_names_longer_than_twenty_characters() -> None:
    long_name = "a" * 21
    with pytest.raises(
        ValueError,
        match=r"^Name is too long, must be 20 characters or less\.$",
    ):
        _ = greet(long_name)


# Demonstrates how to use monkeypatching to replace a function during testing
def test_main_calls_greet(monkeypatch: pytest.MonkeyPatch, called: dict[str, str]) -> None:
    """Test that main calls greet with the correct argument."""

    def mock_greet(name: str) -> str:
        called["name"] = name
        return f"Mocked greeting for {name}"

    monkeypatch.setattr("template_python.main.greet", mock_greet)

    assert main([]) == 0
    assert called["name"] == "World"


def test_main_returns_usage_error_and_logs_exception(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    usage_error_status = 2
    message = "invalid arguments"

    def raise_usage_error(_args: list[str] | None) -> None:
        raise ValueError(message)

    monkeypatch.setattr("template_python.main.parse_args", raise_usage_error)

    assert main([]) == usage_error_status
    assert "Usage error caught by main." in caplog.text
    assert "ValueError: invalid arguments" in caplog.text
