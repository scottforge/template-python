"""Integration tests for the project-renaming script."""

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

RENAMER_PATH = Path("scripts/rename_project.py")
RENAMER = Path(__file__).parents[2] / RENAMER_PATH
TEMPLATE_WORDS = ("template", "python")
OLD_HYPHEN = "-".join(TEMPLATE_WORDS)
OLD_IMPORT = "_".join(TEMPLATE_WORDS)
OLD_SPACED = " ".join(TEMPLATE_WORDS)
OLD_TITLE = OLD_SPACED.title()
INVALID_ARGUMENT_EXIT = 2


def _git(root: Path, *arguments: str) -> bytes:
    """Run Git in the temporary repository.

    Returns:
        The command's standard output as bytes.
    """
    git = shutil.which("git")
    assert git is not None
    return subprocess.run([git, *arguments], cwd=root, check=True, capture_output=True).stdout


def _commit(root: Path) -> None:
    """Stage and commit all changes Git picks up with `git add -A`."""
    _ = _git(root, "add", "-A")
    _ = _git(
        root,
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-m",
        "fixture",
    )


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
            (
                f'[[package]]\nname = "{OLD_HYPHEN}"\nsource = {{ editable = "." }}\n\n'
                '[[package]]\nname = "pytest"\n'
            ),
            encoding="utf-8",
        ),
        RENAMER_PATH.as_posix(): f"# {OLD_HYPHEN}\n".encode(),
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
    _commit(root)
    _ = (root / "ignored.txt").write_text(OLD_HYPHEN, encoding="utf-8")
    return root


def _run_renamer(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run the project-renaming script against the temporary repository.

    Returns:
        The completed process with its exit status and captured text output.
    """
    return subprocess.run(
        [sys.executable, str(RENAMER), "--project-path", root.name, *arguments],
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
    rows = [line.split() for line in preview.stdout.splitlines()]
    changes = [row for row in rows if row and row[0] == "M"]
    assert changes == [
        ["M", "pyproject.toml", "1"],
        ["M", f"src/{OLD_IMPORT}/__init__.py", "1"],
        ["M", "tracked.txt", "4"],
        ["M", "uv.lock", "1"],
    ]
    assert f"R src/{OLD_IMPORT}/ → src/new_project/" in preview.stdout
    assert "4 files changed, 7 replacements, 1 directory moved" in preview.stdout
    assert "Dry run: no changes written." in preview.stdout
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()

    result = _run_renamer(checkout, new_name, "--write")

    assert result.returncode == 0, result.stderr
    assert "Rename applied." in result.stdout
    expected = f"{new_name} new_project new project New Project\r\n"
    assert (checkout / "tracked.txt").read_bytes() == expected.encode()
    assert (checkout / "binary.dat").read_bytes() == b"\xff" + OLD_HYPHEN.encode()
    assert (checkout / RENAMER_PATH).read_bytes() == f"# {OLD_HYPHEN}\n".encode()
    assert (checkout / "ignored.txt").read_text(encoding="utf-8") == OLD_HYPHEN
    assert not (checkout / "untracked.txt").exists()
    package = checkout / "src" / "new_project"
    assert (package / "__init__.py").read_text(encoding="utf-8") == 'NAME = "new_project"\n'
    assert not (checkout / "src" / OLD_IMPORT).exists()
    assert _git(checkout, "ls-files", "--stage") == index
    failed = _run_renamer(checkout, "another-project", "--write")
    assert failed.returncode == 1
    assert failed.stderr


def test_can_rename_again_after_committing(checkout: Path) -> None:
    manifest = checkout / "pyproject.toml"
    _ = manifest.write_text(
        (
            f'[project]\nname = "{OLD_HYPHEN}"\n\n'
            f'[project.scripts]\n{OLD_HYPHEN} = "{OLD_IMPORT}.main:main"\n'
        ),
        encoding="utf-8",
    )
    imports = checkout / "imports.py"
    _ = imports.write_text(f"import os, {OLD_IMPORT}\n", encoding="utf-8")
    workflow = checkout / "build.yml"
    workflow_text = "on:\n  push:\n    branches: [main]\nrun: $RUNNER_TEMP/wheel-venv/bin/{}\n"
    _ = workflow.write_text(workflow_text.format(OLD_HYPHEN), encoding="utf-8")
    entry_point = "def main():\n    return 0\n"
    _ = (checkout / "src" / OLD_IMPORT / "main.py").write_text(entry_point, encoding="utf-8")
    _ = (checkout / "unrelated.txt").write_text("application\n", encoding="utf-8")
    _commit(checkout)

    old_package = OLD_IMPORT
    for name in ("new-name", "main", "editable", "app", "final-name", "final-final-name"):
        result = _run_renamer(checkout, name, "--write", "--quiet")
        assert result.returncode == 0, result.stderr
        assert not result.stdout
        assert ("'app' is short or single-word" in result.stderr) == (
            name == "app" or old_package == "app"
        )
        package = name.replace("-", "_")
        project = tomllib.loads(manifest.read_text(encoding="utf-8"))["project"]
        assert project["name"] == name
        assert project["scripts"] == {name: f"{package}.main:main"}
        assert imports.read_text(encoding="utf-8") == f"import os, {package}\n"
        assert workflow.read_text(encoding="utf-8") == workflow_text.format(name)
        lock = tomllib.loads((checkout / "uv.lock").read_text(encoding="utf-8"))
        assert lock["package"][0] == {"name": name, "source": {"editable": "."}}
        assert (checkout / "src" / package / "main.py").read_text(encoding="utf-8") == entry_point
        assert not (checkout / "src" / old_package).exists()
        _commit(checkout)
        old_package = package

    assert (checkout / "unrelated.txt").read_text(encoding="utf-8") == "application\n"


def test_preview_warns_for_short_hyphenated_name(checkout: Path) -> None:
    result = _run_renamer(checkout, "a-b")

    assert result.returncode == 0, result.stderr
    assert "'a-b' is short or single-word" in result.stderr
    assert "--diff" in result.stderr
    assert "Dry run" in result.stdout


@pytest.mark.parametrize(
    "name", ["Upper", "bad_name", "bad name", "-invalid", "pytest", "python", "git"]
)
def test_invalid_name_fails_without_editing(checkout: Path, name: str) -> None:
    before = (checkout / "tracked.txt").read_bytes()

    result = _run_renamer(checkout, name, "--write")

    assert result.returncode == INVALID_ARGUMENT_EXIT
    assert result.stderr
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()


def test_existing_destination_fails_without_editing(checkout: Path) -> None:
    destination = checkout / "src" / "taken_project"
    destination.mkdir()
    before = (checkout / "tracked.txt").read_bytes()

    result = _run_renamer(checkout, "taken-project", "--write")

    assert result.returncode == 1
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()


@pytest.mark.parametrize("state", ["staged", "unstaged", "untracked"])
def test_write_refuses_dirty_checkout(checkout: Path, state: str) -> None:
    path = checkout / ("new.txt" if state == "untracked" else "tracked.txt")
    _ = path.write_text("dirty", encoding="utf-8")
    if state == "staged":
        _ = _git(checkout, "add", "tracked.txt")
    before = (checkout / "tracked.txt").read_bytes()

    result = _run_renamer(checkout, "new-project", "--write")

    assert result.returncode == 1
    assert "requires a clean Git checkout" in result.stderr
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()


def test_diff_is_read_only_and_uses_git_paths(checkout: Path) -> None:
    before = (checkout / "tracked.txt").read_bytes()
    extra = checkout / "no newline.txt"
    _ = extra.write_bytes(OLD_HYPHEN.encode("utf-8"))
    _ = _git(checkout, "add", extra.name)

    result = subprocess.run(
        [sys.executable, str(RENAMER), "--project-path", str(checkout), "new-project", "--diff"],
        cwd=checkout,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert b"--- a/tracked.txt\n+++ b/tracked.txt\n" in result.stdout
    assert b"-" + before + b"+new-project new_project new project New Project\r\n" in result.stdout
    assert b'--- "a/no\\040newline.txt"\n+++ "b/no\\040newline.txt"\n' in result.stdout
    assert b"+new-project\n\\ No newline at end of file\n" in result.stdout
    assert (checkout / "tracked.txt").read_bytes() == before
    assert (checkout / "src" / OLD_IMPORT).is_dir()


@pytest.mark.parametrize("flag", ["--assume-unchanged", "--skip-worktree"])
def test_write_refuses_hidden_tracked_edits(checkout: Path, flag: str) -> None:
    _ = _git(checkout, "update-index", flag, "tracked.txt")
    content = f"Local edit: {OLD_HYPHEN}".encode()
    path = checkout / "tracked.txt"
    _ = path.write_bytes(content)

    result = _run_renamer(checkout, "new-project", "--write")

    assert result.returncode == 1
    assert "cannot verify a clean checkout" in result.stderr
    assert path.read_bytes() == content


@pytest.mark.parametrize("option", ["--quiet", "--quite"])
@pytest.mark.parametrize("extra", [(), ("--diff",)])
def test_quiet_suppresses_stdout(checkout: Path, option: str, extra: tuple[str, ...]) -> None:
    result = _run_renamer(checkout, "new-project", option, *extra)

    assert result.returncode == 0, result.stderr
    assert not result.stdout


def test_quiet_suppresses_stdout_on_error(checkout: Path) -> None:
    (checkout / "src" / "taken_project").mkdir()
    result = _run_renamer(checkout, "taken-project", "--write", "--quiet")

    assert result.returncode == 1
    assert not result.stdout
    assert "destination already exists" in result.stderr


def test_parser_error_uses_exit_code_two(checkout: Path) -> None:
    result = _run_renamer(checkout, "new-project", "--unknown")

    assert result.returncode == INVALID_ARGUMENT_EXIT
