# Project rename script
**Version 1.1.0** · CLI reference

---

## AI READING INSTRUCTION

Read `[SPEC]` and `[BUG]` blocks for authoritative guidance.
Read `[NOTE]` blocks for examples and context.
Treat `[?]` blocks as unverified.

---

## 1. Usage

**[SPEC]**
```bash
uv run scripts/rename_project.py real-project-name [--project-path PATH] [--write] [--diff] [--quiet]
```

- The target must be a Git checkout of the template or an already renamed project.
- Relative paths passed to `--project-path` are resolved from the current working directory.
- The name must start with a letter and use lowercase ASCII letters, digits, and single hyphens between words.
- Reserved names, the current project name, and names already in `uv.lock` are rejected.
- A current or requested name shorter than five characters or without a hyphen triggers a warning.
  Review the diff for unrelated matches before applying.

| Flag | Behavior |
| --- | --- |
| `--write` | Apply the rename. Without it, the script previews the rename without writing. |
| `--project-path PATH` | Select the target checkout. Defaults to the checkout containing the script. |
| `--diff` | Include a unified diff of the proposed text changes. Directory moves appear separately. |
| `--quiet`, `--quite` | Suppress normal output, including `--diff`. Warnings and errors still go to stderr. |

## 2. Files and Git

**[SPEC]**
- The script reads the current `[project].name` from `pyproject.toml` and replaces its kebab-case, snake-case, lowercase spaced, and title-case spellings.
- For a single-word current name, the script matches common import, CLI, and configuration references used by the template.
  Check custom references in the diff.
- It updates tracked UTF-8 text in the selected checkout and skips `scripts/rename_project.py`, the running script, symlinks, paths through symlinked directories, and files with NUL bytes.
- It moves the import package under `src/` and refuses to overwrite an existing destination.
- Preview works with local changes. `--write` requires a clean checkout with no staged, unstaged, or unignored untracked changes.
- `--write` also refuses Git index flags that can hide edits: `assume-unchanged` and `skip-worktree`.
- The script leaves changes unstaged. A filesystem failure during `--write` can leave partial changes.

**[NOTE]**
Check `git status --short` and `git diff` after applying.
The moved package appears as deleted and untracked until you stage the rename.
Commit the changes before applying another rename.

## 3. Output and exit codes

**[SPEC]**
- The report goes to stdout. It lists replacements, alphabetically sorted `M` rows with per-file counts, and an `R` row for the package move.
- A dry run reports that no changes were written. A successful write reports that the rename was applied.
- Terminal styling is used only when stdout is a terminal and `NO_COLOR` is unset.
- `--diff` includes only content changes in its hunks and uses the file paths from before the move.

| Exit code | Meaning |
| --- | --- |
| `0` | Preview or write succeeded. |
| `1` | An operational check or write failed, such as a dirty checkout, a conflicting destination, or a Git or filesystem error. |
| `2` | The arguments or project name are invalid. |

## 4. Changelog

**[NOTE]**
- `1.1.0`: Added `--project-path` to target a different checkout while running the original script.
- `1.0.0`: Documented the rename report, diff and quiet flags, and clean-checkout requirement.
