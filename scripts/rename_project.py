# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///

"""Preview or apply a project rename in a fresh Git checkout."""

import argparse
import difflib
import keyword
import logging
import ntpath
import os
import re
import shutil
import subprocess  # only reads Git status and tracked paths
import sys
import tomllib
from dataclasses import dataclass
from io import StringIO, TextIOWrapper
from pathlib import Path

_TEMPLATE_WORDS = ("template", "python")
_ENV_COMMANDS = {"activate", "deactivate", "git", "pip", "pip3", "python", "python3", "uv"}

_logger = logging.getLogger(__name__)


class _InvalidNameError(ValueError):
    """The requested project name cannot be used."""


@dataclass(frozen=True)
class PlannedChange:
    """The exact text and replacement count for a tracked file."""

    before: str
    after: str
    replacements: int


def _git_output(root: Path, *args: str) -> bytes:
    """Read Git output in the checkout without refreshing its index.

    Returns:
        The command's standard output.

    Raises:
        FileNotFoundError: If Git is unavailable.
        OSError: If Git cannot run the command.
    """
    git = shutil.which("git")
    if git is None:
        message = "Git is required to rename the project"
        raise FileNotFoundError(message)
    try:
        result = subprocess.run(
            [git, "--no-optional-locks", "--git-dir=.git", *args],
            cwd=root,
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as error:
        detail = os.fsdecode(error.stderr).strip() or f"exit status {error.returncode}"
        message = f"Git {args[0]} failed: {detail}"
        raise OSError(message) from error
    return result.stdout


def _plan(root: Path, replacements: dict[str, str]) -> dict[str, PlannedChange]:
    """Plan replacements in eligible tracked UTF-8 files without writing them.

    Skip symlinks, paths through symlinked directories, and non-UTF-8 or NUL-containing files.

    Returns:
        Changes keyed by checkout-relative POSIX paths.
    """
    pattern = re.compile("|".join(re.escape(old) for old in replacements))
    changes: dict[str, PlannedChange] = {}
    tracked = _git_output(root, "ls-files", "-z", "--deduplicate")
    for entry in filter(None, tracked.split(b"\0")):
        path = root / os.fsdecode(entry)
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            continue
        content = path.read_bytes()
        if b"\0" in content:
            continue
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            continue
        updated, count = pattern.subn(lambda match: replacements[match[0]], text)
        if updated != text:
            changes[path.relative_to(root).as_posix()] = PlannedChange(text, updated, count)
    return changes


def _replacements(name: str) -> dict[str, str]:
    """Validate a project name and map the four template spellings to it.

    Returns:
        Replacement strings for the four template spellings.

    Raises:
        _InvalidNameError: If ``name`` is invalid, reserved, or unchanged.
    """
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
        message = "name must be lowercase kebab-case and start with a letter"
        raise _InvalidNameError(message)
    package = name.replace("-", "_")
    if (
        keyword.iskeyword(package)
        or package in sys.stdlib_module_names
        or ntpath.isreserved(name)
        or name in _ENV_COMMANDS
    ):
        message = f"{name!r} is reserved; choose another project name"
        raise _InvalidNameError(message)
    old_name = "-".join(_TEMPLATE_WORDS)
    if name == old_name:
        message = "new name is unchanged"
        raise _InvalidNameError(message)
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
        _InvalidNameError: If the name collides with a locked package.
    """
    with lockfile.open("rb") as file:
        packages: object = tomllib.load(file).get("package")
    if not isinstance(packages, list):
        message = "uv.lock is missing its package list"
        raise TypeError(message)
    if any(isinstance(package, dict) and package.get("name") == name for package in packages):
        message = f"{name!r} is already a package in uv.lock"
        raise _InvalidNameError(message)


def _styled(text: str, style: str = "1") -> str:
    """Style a report heading or status when stdout supports terminal styling.

    Returns:
        Styled text on a color-enabled terminal, or the original text elsewhere.
    """
    return (
        f"\x1b[{style}m{text}\x1b[0m"
        if sys.stdout.isatty() and "NO_COLOR" not in os.environ
        else text
    )


def _display_path(path: str) -> str:
    """Escape a path for a report row or Git patch header.

    Returns:
        An ASCII path, with Git-style octal quoting for unusual bytes.
    """
    escaped, count = re.subn(
        rb'[^!-~]|["\\]', lambda match: f"\\{match[0][0]:03o}".encode("ascii"), os.fsencode(path)
    )
    display = escaped.decode("ascii")
    return f'"{display}"' if count else display


def _diff(path: str, change: PlannedChange) -> str:
    """Build a unified patch using LF as the only line boundary.

    Returns:
        A patch with no final LF, so the logger can supply it.
    """
    with StringIO(change.before) as before, StringIO(change.after) as after:
        lines = difflib.unified_diff(
            before.readlines(),
            after.readlines(),
            _display_path(f"a/{path}"),
            _display_path(f"b/{path}"),
        )
        return "".join(
            line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n"
            for line in lines
        ).removesuffix("\n")


def _report(
    replacements: dict[str, str],
    changes: dict[str, PlannedChange],
    move: str,
    *,
    write: bool,
    diff: bool,
) -> None:
    """Log the rename summary and any requested patches."""
    old, new = next(iter(replacements.items()))
    paths = sorted(changes)
    display_paths = {path: _display_path(path) for path in paths}
    path_width = max(map(len, display_paths.values()))
    count_width = max(len(str(change.replacements)) for change in changes.values())
    total = sum(change.replacements for change in changes.values())
    lines = [_styled(f"Rename project: {old} → {new}"), "", _styled("Replacements")]
    lines.extend(f"  {old} → {new}" for old, new in replacements.items())
    lines.extend(("", _styled("Modified files")))
    modified = _styled("M", "33")
    lines.extend(
        (
            f"  {modified} {display_paths[path]:<{path_width}}"
            f"  {changes[path].replacements:>{count_width}}"
        )
        for path in paths
    )
    lines.extend(("", _styled("Moved directories"), f"  {_styled('R', '36')} {move}"))
    if diff:
        lines.append("")
        lines.extend(_diff(path, changes[path]) for path in paths)
    summary = f"{len(changes)} files changed, {total} replacements, 1 directory moved"
    lines.extend(("", "─" * (path_width + count_width + 6), "", _styled(summary), ""))
    if write:
        lines.append(_styled("Rename applied."))
    else:
        lines.extend((
            _styled("Dry run: no changes written.", "33"),
            "Pass --write to apply changes.",
        ))
    _logger.info("%s", "\n".join(lines))


def _require_clean_checkout(root: Path) -> None:
    """Reject local changes and index flags that can hide them from Git status.

    Raises:
        OSError: If the checkout is dirty or Git cannot verify cleanliness.
    """
    flags = _git_output(root, "ls-files", "-v", "-z").split(b"\0")
    if any(entry[:1] == b"S" or entry[:1].islower() for entry in flags):
        message = "cannot verify a clean checkout with assume-unchanged or skip-worktree files"
        raise OSError(message)
    if _git_output(
        root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"
    ):
        message = "--write requires a clean Git checkout (including unignored untracked files)"
        raise OSError(message)


def rename_project(root: Path, name: str, *, write: bool, diff: bool) -> None:
    """Check and preview a rename, then update files and move the package if requested.

    Raises:
        FileExistsError: If the destination already exists.
        FileNotFoundError: If the template package is missing.
        OSError: If required metadata is missing or the checkout is dirty before a write.
    """
    replacements = _replacements(name)
    source = root / "src" / "_".join(_TEMPLATE_WORDS)
    destination = source.with_name(replacements[source.name])
    if not source.is_dir() or source.is_symlink() or source.resolve() != source:
        message = f"template package missing: {source.relative_to(root)}"
        raise FileNotFoundError(message)

    try:
        _ = destination.lstat()
    except FileNotFoundError:
        pass  # An absent destination is required for the move.
    else:
        message = f"destination already exists: {destination.relative_to(root)}"
        raise FileExistsError(message)

    lockfile = root / "uv.lock"
    changes = _plan(root, replacements)
    if "pyproject.toml" not in changes or lockfile.name not in changes:
        message = "expected tracked template metadata in pyproject.toml and uv.lock"
        raise OSError(message)
    _check_dependency_name(lockfile, name)

    if write:
        _require_clean_checkout(root)
        # shortcut: writes are not transactional; use a fresh checkout so changes are recoverable.
        for path, change in changes.items():
            _ = (root / path).write_bytes(change.after.encode("utf-8"))
        _ = source.rename(destination)
    if _logger.isEnabledFor(logging.INFO):
        move = (
            f"{source.relative_to(root).as_posix()}/ → {destination.relative_to(root).as_posix()}/"
        )
        _report(replacements, changes, move, write=write, diff=diff)


@dataclass
class CliArguments:
    """Command-line arguments for the project rename script."""

    name: str = ""
    write: bool = False
    diff: bool = False
    quiet: bool = False


def main() -> None:
    """Preview a project rename or apply it with --write."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, color=False)
    _ = parser.add_argument("name", help="new project name in lowercase kebab-case")
    _ = parser.add_argument("--write", action="store_true", help="apply the rename")
    _ = parser.add_argument(
        "--diff", action="store_true", help="show a unified diff of text changes"
    )
    _ = parser.add_argument("--quiet", "--quite", action="store_true", help="suppress the report")
    args = parser.parse_args(namespace=CliArguments())

    logging.basicConfig(
        level=logging.WARNING if args.quiet else logging.INFO,
        format="%(message)s",
        stream=sys.stdout,
    )

    try:
        if not args.quiet and isinstance(sys.stdout, TextIOWrapper):
            # Keep Unicode report characters and existing patch line endings on Windows.
            sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        rename_project(
            Path(__file__).resolve().parents[1], args.name, write=args.write, diff=args.diff
        )
    except _InvalidNameError as error:
        parser.error(str(error))
    except (OSError, TypeError, UnicodeError, tomllib.TOMLDecodeError) as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")


if __name__ == "__main__":
    main()
