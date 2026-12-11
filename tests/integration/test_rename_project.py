"""Integration tests for the project-renaming script."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
TEMPLATE_WORDS = ("template", "python")
OLD_HYPHEN = "-".join(TEMPLATE_WORDS)
OLD_IMPORT = "_".join(TEMPLATE_WORDS)
OLD_SPACED = " ".join(TEMPLATE_WORDS)
OLD_TITLE = OLD_SPACED.title()


def _git(root: Path, *arguments: str) -> bytes:
    git = shutil.which("git")
    assert git is not None
    return subprocess.run([git, *arguments], cwd=root, check=True, capture_output=True).stdout


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Create an isolated repository with tracked and excluded file examples.

    Returns:
        The temporary checkout path.
    """
    root = tmp_path / "checkout"
    tracked_files = {
        ".gitignore": b"ignored.txt\n",
        "pyproject.toml": bytes(f'[project]\nname = "{OLD_HYPHEN}"\n', encoding="utf-8"),
        "uv.lock": bytes(
            f'[[package]]\nname = "{OLD_HYPHEN}"\n\n[[package]]\nname = "pytest"\n',
            encoding="utf-8",
        ),
        "scripts/rename_project.py": (ROOT / "scripts" / "rename_project.py").read_bytes(),
        "tracked.txt": bytes(
            f"{OLD_HYPHEN} {OLD_IMPORT} {OLD_SPACED} {OLD_TITLE}\r\n", encoding="utf-8"
        ),
        "binary.dat": b"\xff" + bytes(OLD_HYPHEN, encoding="utf-8"),
        f"src/{OLD_IMPORT}/__init__.py": bytes(f'NAME = "{OLD_IMPORT}"\n', encoding="utf-8"),
    }
    for relative_path, content in tracked_files.items():
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_bytes(content)

    _ = _git(root, "init", "-q")
    _ = _git(root, "add", ".")
    for relative_path in ("ignored.txt", "untracked.txt"):
        _ = (root / relative_path).write_text(OLD_HYPHEN, encoding="utf-8")
    return root


def _run_renamer(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / "scripts" / "rename_project.py"), *arguments],
        cwd=root.parent,
        capture_output=True,
        check=False,
        encoding="utf-8",
    )


def test_preview_and_write_only_change_tracked_text(checkout: Path) -> None:
    new_name = "new-project"
    index = _git(checkout, "ls-files", "--stage")
    before = (checkout / "tracked.txt").read_bytes()
    preview = _run_renamer(checkout, new_name)

    assert preview.returncode == 0, preview.stderr
    assert "Update tracked.txt" in preview.stderr
    assert f"Move {Path('src', OLD_IMPORT)} -> {Path('src', 'new_project')}" in preview.stderr
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()

    result = _run_renamer(checkout, new_name, "--write")

    assert result.returncode == 0, result.stderr
    expected = f"{new_name} new_project new project New Project\r\n"
    assert (checkout / "tracked.txt").read_bytes() == expected.encode()
    assert (checkout / "binary.dat").read_bytes() == b"\xff" + OLD_HYPHEN.encode()
    assert (checkout / "ignored.txt").read_text(encoding="utf-8") == OLD_HYPHEN
    assert (checkout / "untracked.txt").read_text(encoding="utf-8") == OLD_HYPHEN
    package = checkout / "src" / "new_project"
    assert (package / "__init__.py").read_text(encoding="utf-8") == 'NAME = "new_project"\n'
    assert not (checkout / "src" / OLD_IMPORT).exists()
    assert _git(checkout, "ls-files", "--stage") == index
    assert _run_renamer(checkout, "another-project", "--write").returncode != 0


@pytest.mark.parametrize(
    "name", ["Upper", "bad_name", "bad name", "-invalid", "pytest", "python", "git"]
)
def test_invalid_name_fails_without_editing(checkout: Path, name: str) -> None:
    before = (checkout / "tracked.txt").read_bytes()

    result = _run_renamer(checkout, name, "--write")

    assert result.returncode != 0
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()


def test_existing_destination_fails_without_editing(checkout: Path) -> None:
    destination = checkout / "src" / "taken_project"
    destination.mkdir()
    before = (checkout / "tracked.txt").read_bytes()

    result = _run_renamer(checkout, "taken-project", "--write")

    assert result.returncode != 0
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()
