"""Test the main module."""

import pytest

from template_python.main import greet, main


@pytest.fixture
def called() -> dict[str, str]:
    return {}


def test_greet() -> None:
    assert greet("Alice") == "Hello, Alice!"
    assert greet("Bob") == "Hello, Bob!"
    assert greet("") == "Hello, !"


def test_main_calls_greet(monkeypatch: pytest.MonkeyPatch, called: dict[str, str]) -> None:
    """Test that main calls greet with the correct argument."""

    def mock_greet(name: str) -> str:
        called["name"] = name
        return f"Mocked greeting for {name}"

    monkeypatch.setattr("template_python.main.greet", mock_greet)

    assert main([]) == 0

    assert called["name"] == "World"
