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

_NAME_PATTERN = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
_SHORT_NAME_LENGTH = 5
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


def _single_word_pattern(path: Path, old: str) -> re.Pattern[str]:
    """Build a search pattern for a single-word project name.

    Returns:
        A compiled pattern matching the reference formats supported for the file type.
    """
    # shortcut: distinguish the template's reference formats, not arbitrary source syntax.
    module = rf"(?P<module>(?<=src/){old}|(?<![./:]){old}(?=\.[a-zA-Z_]))"
    quoted = rf"(?<=[\"']){old}(?=[\"'])"
    match path.name, path.suffix:
        case "uv.lock", _:
            spellings = rf'(?<=name = "){old}(?=")'
        case _, ".toml":
            command = rf"{old}(?=[ \t]*=[ \t]*[\"']{old}[.:])"
            spellings = rf"{module}|{command}|{quoted}|{old.title()}"
        case _, ".py":
            imports = rf"(?P<imports>^[ \t]*(?:from[ \t]+{old}\b|import[ \t]+[^\r\n;#]+))"
            command = rf"(?<=which\(\"){old}(?=\")|(?<=which\('){old}(?=')"
            spellings = rf"{imports}|{module}|{command}"
        case _, ".yml" | ".yaml":
            spellings = rf"(?<=/bin/){old}"
        case _:
            spellings = rf"{module}|(?<![.:]){old}(?![ \t]*[:=]|\.[a-zA-Z_])|{old.title()}"
    return re.compile(rf"(?m)(?<![\w-])(?:{spellings})(?![\w-])")


def _replace_names(path: Path, text: str, replacements: dict[str, str]) -> tuple[str, int]:
    """Replace project-name spellings in file text.

    Returns:
        The updated text and the number of replacements made.
    """
    old, new = next(iter(replacements.items()))
    if "-" in old:
        spellings = "|".join(re.escape(spelling) for spelling in replacements)
        pattern = re.compile(rf"(?<![\w-])(?:{spellings})(?![\w-])")
        return pattern.subn(lambda match: replacements[match[0]], text)

    package = new.replace("-", "_")
    pattern = _single_word_pattern(path, old)
    count = 0

    def replace(match: re.Match[str]) -> str:
        """Count replacements within a regex match.

        Returns:
            The rewritten import statement, package name, or project name spelling.
        """
        nonlocal count
        if match.lastgroup == "imports":
            statement, renamed = re.subn(
                rf"(\bfrom[ \t]+|\bimport[ \t]+|,[ \t]*){old}\b", rf"\g<1>{package}", match[0]
            )
            count += renamed
            return statement
        count += 1
        return package if match.lastgroup == "module" else replacements[match[0]]

    updated = pattern.sub(replace, text)
    return updated, count


def _plan(root: Path, replacements: dict[str, str]) -> dict[str, PlannedChange]:
    """Plan replacements in eligible tracked UTF-8 files without writing them.

    Skip symlinks, paths through symlinked directories, and non-UTF-8 or NUL-containing files.

    Returns:
        Changes keyed by checkout-relative POSIX paths.
    """
    changes: dict[str, PlannedChange] = {}
    scripts = (Path(__file__).resolve(), root / "scripts" / "rename_project.py")
    tracked = _git_output(root, "ls-files", "-z", "--deduplicate")
    for entry in filter(None, tracked.split(b"\0")):
        path = root / os.fsdecode(entry)
        if path in scripts or not path.is_file() or path.is_symlink() or path.resolve() != path:
            continue
        content = path.read_bytes()
        if b"\0" in content:
            continue
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            continue
        updated, count = _replace_names(path, text, replacements)
        if updated != text:
            changes[path.relative_to(root).as_posix()] = PlannedChange(text, updated, count)
    return changes


def _project_name(manifest: dict[str, object]) -> str:
    """Validate the project name in a parsed TOML manifest.

    Returns:
        The lowercase kebab-case project name.

    Raises:
        TypeError: If the project name is missing or is not a valid string.
    """
    project = manifest.get("project")
    name: object = project.get("name") if isinstance(project, dict) else None
    if not isinstance(name, str) or not _NAME_PATTERN.fullmatch(name):
        message = "pyproject.toml must have a lowercase kebab-case [project].name"
        raise TypeError(message)
    return name


def _replacements(old_name: str, name: str) -> dict[str, str]:
    """Validate a project name and map the current project spellings to it.

    Returns:
        Replacement strings for the four template spellings.

    Raises:
        _InvalidNameError: If ``name`` is invalid, reserved, or unchanged.
    """
    if not _NAME_PATTERN.fullmatch(name):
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
    if name == old_name:
        message = "new name is unchanged"
        raise _InvalidNameError(message)
    old_spaced = old_name.replace("-", " ")
    spaced = name.replace("-", " ")
    replacements = {old_name: name}
    if "-" in old_name:
        replacements[old_name.replace("-", "_")] = package
        replacements[old_spaced] = spaced
    replacements[old_spaced.title()] = spaced.title()
    return replacements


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


def _validate_metadata(changes: dict[str, PlannedChange], name: str) -> None:
    """Ensure planned changes update the project name in both metadata files.

    Raises:
        OSError: If either file has no planned change or does not contain the new name.
    """
    manifest, lockfile = changes.get("pyproject.toml"), changes.get("uv.lock")
    if manifest is None or lockfile is None:
        message = "expected tracked project metadata in pyproject.toml and uv.lock"
        raise OSError(message)
    if _project_name(tomllib.loads(manifest.after)) != name:
        message = "planned changes did not update [project].name"
        raise OSError(message)
    packages: object = tomllib.loads(lockfile.after).get("package")
    if not isinstance(packages, list) or not any(
        isinstance(package, dict) and package.get("name") == name for package in packages
    ):
        message = "planned changes did not update the project in uv.lock"
        raise OSError(message)


def _warn_about_name(name: str) -> None:
    """Warn when a project name may match unrelated text."""
    if len(name) < _SHORT_NAME_LENGTH or "-" not in name:
        _logger.warning(
            "Warning: %r is short or single-word and may match unrelated text. "
            "Review the preview with --diff before applying.",
            name,
        )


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
        FileNotFoundError: If the current package is missing.
    """
    manifest = root / "pyproject.toml"
    with manifest.open("rb") as file:
        old_name = _project_name(tomllib.load(file))
    replacements = _replacements(old_name, name)
    source = root / "src" / old_name.replace("-", "_")
    destination = source.with_name(name.replace("-", "_"))
    if not source.is_dir() or source.is_symlink() or source.resolve() != source:
        message = f"current package missing: {source.relative_to(root)}"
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
    _check_dependency_name(lockfile, name)
    _validate_metadata(changes, name)
    _warn_about_name(old_name)
    _warn_about_name(name)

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
    project_path: Path | None = None
    write: bool = False
    diff: bool = False
    quiet: bool = False


def main() -> None:
    """Preview a project rename or apply it with --write."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, color=False)
    _ = parser.add_argument("name", help="new project name in lowercase kebab-case")
    _ = parser.add_argument(
        "--project-path",
        type=Path,
        metavar="PATH",
        help="target checkout (default: script checkout)",
    )
    _ = parser.add_argument("--write", action="store_true", help="apply the rename")
    _ = parser.add_argument(
        "--diff", action="store_true", help="show a unified diff of text changes"
    )
    _ = parser.add_argument("--quiet", "--quite", action="store_true", help="suppress the report")
    args = parser.parse_args(namespace=CliArguments())

    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if not args.quiet:
        handler = logging.StreamHandler(sys.stdout)
        _ = handler.addFilter(lambda record: record.levelno == logging.INFO)
        _logger.addHandler(handler)
        _logger.setLevel(logging.INFO)

    try:
        if not args.quiet and isinstance(sys.stdout, TextIOWrapper):
            # Keep Unicode report characters and existing patch line endings on Windows.
            sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        root = (
            Path(__file__).resolve().parents[1]
            if args.project_path is None
            else args.project_path.resolve()
        )
        rename_project(root, args.name, write=args.write, diff=args.diff)
    except _InvalidNameError as error:
        parser.error(str(error))
    except (OSError, TypeError, UnicodeError, tomllib.TOMLDecodeError) as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")


if __name__ == "__main__":
    main()
