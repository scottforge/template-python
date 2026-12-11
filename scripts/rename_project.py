# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///

"""Preview or apply a project rename in a fresh Git checkout."""

import argparse
import keyword
import logging
import ntpath
import os
import re
import shutil
import subprocess  # only lists Git-tracked files
import sys
import tomllib
from pathlib import Path

_TEMPLATE_WORDS = ("template", "python")
_ENV_COMMANDS = {"activate", "deactivate", "git", "pip", "pip3", "python", "python3", "uv"}

_logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(message)s")


def _tracked_paths(root: Path) -> list[Path]:
    """Return Git-tracked paths in ``root``.

    Returns:
        Paths listed by Git, rooted at ``root``.

    Raises:
        FileNotFoundError: If Git is unavailable.
    """
    git = shutil.which("git")
    if git is None:
        message = "Git is required to list tracked files"
        raise FileNotFoundError(message)
    result = subprocess.run(  # fixed arguments
        [git, "--git-dir=.git", "ls-files", "-z", "--deduplicate"],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
    )
    return [root / os.fsdecode(path) for path in result.stdout.split(b"\0") if path]


def _plan(root: Path, replacements: dict[str, str]) -> dict[Path, bytes]:
    """Plan replacements in eligible tracked UTF-8 files without writing them.

    Skip symlinks, paths through symlinked directories, and non-UTF-8 or NUL-containing files.

    Returns:
        Changed paths and their replacement contents.
    """
    pattern = re.compile("|".join(re.escape(old) for old in replacements))
    changes: dict[Path, bytes] = {}
    for path in _tracked_paths(root):
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            continue
        content = path.read_bytes()
        if b"\0" in content:
            continue
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            continue
        updated = pattern.sub(lambda match: replacements[match[0]], text)
        if updated != text:
            changes[path] = updated.encode("utf-8")
    return changes


def _replacements(name: str) -> dict[str, str]:
    """Validate a project name and map the four template spellings to it.

    Returns:
        Replacement strings for the four template spellings.

    Raises:
        ValueError: If ``name`` is invalid, reserved, or unchanged.
    """
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
        message = "name must be lowercase kebab-case and start with a letter"
        raise ValueError(message)
    package = name.replace("-", "_")
    if (
        keyword.iskeyword(package)
        or package in sys.stdlib_module_names
        or ntpath.isreserved(name)
        or name in _ENV_COMMANDS
    ):
        message = f"{name!r} is reserved; choose another project name"
        raise ValueError(message)
    old_name = "-".join(_TEMPLATE_WORDS)
    if name == old_name:
        message = "new name is unchanged"
        raise ValueError(message)
    return {
        old_name: name,
        "_".join(_TEMPLATE_WORDS): package,
        " ".join(_TEMPLATE_WORDS): name.replace("-", " "),
        " ".join(_TEMPLATE_WORDS).title(): name.replace("-", " ").title(),
    }


def _check_dependency_name(lockfile: Path, name: str) -> None:
    """Reject a project name already present as a package in the lockfile.

    Raises:
        TypeError: If the lockfile's ``package`` entry is missing or is not a list.
        ValueError: If the name collides with a locked package.
    """
    with lockfile.open("rb") as file:
        packages: object = tomllib.load(file).get("package")
    if not isinstance(packages, list):
        message = "uv.lock is missing its package list"
        raise TypeError(message)
    if any(isinstance(package, dict) and package.get("name") == name for package in packages):
        message = f"{name!r} is already a package in uv.lock"
        raise ValueError(message)


def _rename(root: Path, name: str, *, write: bool) -> None:
    """Check and preview a rename, then update files and move the package if requested.

    Raises:
        FileExistsError: If the destination already exists.
        ValueError: If validation or preflight fails.
    """
    replacements = _replacements(name)
    source = root / "src" / "_".join(_TEMPLATE_WORDS)
    destination = source.with_name(replacements[source.name])
    if not source.is_dir() or source.is_symlink() or source.resolve() != source:
        message = f"template package missing: {source.relative_to(root)}"
        raise ValueError(message)
    try:
        _ = destination.lstat()
    except FileNotFoundError:
        pass  # An absent destination is required for the move.
    else:
        message = f"destination already exists: {destination.relative_to(root)}"
        raise FileExistsError(message)

    lockfile = root / "uv.lock"
    changes = _plan(root, replacements)
    if root / "pyproject.toml" not in changes or lockfile not in changes:
        message = "expected tracked template metadata in pyproject.toml and uv.lock"
        raise ValueError(message)
    _check_dependency_name(lockfile, name)

    lines = [f"Replace {old!r} with {new!r}" for old, new in replacements.items()]
    lines.extend(f"Update {path.relative_to(root)}" for path in changes)
    lines.append(f"Move {source.relative_to(root)} -> {destination.relative_to(root)}")
    if not write:
        lines.append("Preview only. Pass --write to apply.")
    _logger.info("%s", "\n".join(lines))
    if write:
        # shortcut: writes are not transactional; use a fresh checkout so changes are recoverable.
        for path, content in changes.items():
            _ = path.write_bytes(content)
        _ = source.rename(destination)


def main() -> None:
    """Preview a project rename or apply it with --write."""
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument("name", help="new project name in lowercase kebab-case")
    _ = parser.add_argument("--write", action="store_true", help="apply the rename")
    args = parser.parse_args()
    try:
        _rename(Path(__file__).resolve().parents[1], args.name, write=args.write)
    except (OSError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
