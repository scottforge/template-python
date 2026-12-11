# Template Python

Aims to provide a universal template for Python projects, using modern tooling and best practices.
Hand crafted for personal use and strict enforcement of code quality, especially for AI agents.

## Features

- Python 3.14 with a `src/` layout for importable packages.
- [UV](https://docs.astral.sh/uv) for unified environment, dependency, lockfile, and build management.
- [Pytest](https://docs.pytest.org/en/stable/) for unit and integration testing with coverage reporting.
- [Ruff](https://docs.astral.sh/ruff) for formatting and linting.
- [Ty](https://docs.astral.sh/ty) for fast type checking.
- [Prek](https://pypi.org/project/prek) for pre-commit and pre-push git hooks.
- [Twine](https://twine.readthedocs.io/en/stable/) for validating built distributions.
- [GitHub Actions](https://docs.github.com/en/actions) for continuous integration and security auditing.
- Script to rename the project and package, including imports, tests, docs, and CI.

See [tool decisions](docs/tool-decisions.md) for rationale behind the modern tooling and best practices.

### Application starter

The project includes a runnable greeting CLI as a small example to adapt for a new project.

**Entrypoint:**
- The `template-python` command enters `main()` in `src/template_python/main.py`.
- `main.py` parses options, configures logging, calls the greeting logic, and maps failures to exit codes.
- `greet()` returns `Hello, <name>!` and rejects names longer than 20 characters, which is a testable validation.
- The CLI exits with 0 on success, 1 when the greeting fails validation, and 2 for command-line usage errors.

**Structure:**
- Type hints and Google-style docstrings are used, properly formatted and linted with Ruff and Ty.
- `cli/parser.py` defines the command-line interface with `argparse` and default values.
- `config/logging.py` configures standard-library logging with a custom output format and extra `TRACE` log level.

**Testing:**
- Included tests demonstrate the use of fixtures, parametrization, monkeypatching, and exception assertions.
- Unit tests exercise greeting inputs, the length boundary, exceptions, and `main()` in isolation.
- Integration tests run the real CLI and check its arguments, exit status, and output streams.

### Name your project

From a fresh Git checkout, choose a lowercase project name using hyphens between words.
By default, the script previews changes without modifying any files.

```bash
# Preview changes
uv run scripts/rename_project.py real-project-name
# Preview the proposed edits line by line
uv run scripts/rename_project.py real-project-name --diff
# Apply changes
uv run scripts/rename_project.py real-project-name --write
```

The script updates tracked text files, including package metadata, imports, tests, documentation, CI workflows, and the lockfile.
It also renames the package directory under `src/` and leaves changes unstaged for review.

See the [rename script guide](docs/spec/rename-project.md) for flags, output, and exit codes.

## Usage

Install the required Python version and dependencies, then run the project:
```bash
uv python install 3.14
uv sync
uv run template-python
```

### Command-line arguments

`template-python` accepts the following options:

| Option | Description | Default |
| ------ | ----------- | ------- |
| `-n`, `--name NAME` | Name to greet. Names can be up to 20 characters. | `World` |
| `-l`, `--log-level LEVEL` | Accepted levels: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. | `INFO` |
| `-h`, `--help` | Show the available options and exit. | |

For example, greet Alex and set the log level to DEBUG:
```bash
uv run template-python --name Alex --log-level DEBUG
```

### VS Code tasks

The project includes several VS Code tasks for common development workflows:
- **Sync** - Installs dependencies from the lockfile without changing it.
- **Run CLI** - Runs the `template-python` CLI without arguments.
- **Test** - Runs the test suite with coverage reporting.
- **Build distributions** - Builds the source distribution and wheel.
- **Check distributions** - Builds the distributions, then checks them with Twine.
- **Prek: Install hooks** - Installs the `pre-commit` and `pre-push` hooks.
- **Prek: Run pre-commit (lint)** - Runs the `pre-commit` hook on all files: Ruff formatting, lint, and type fixes.
- **Prek: Run pre-push (lint + tests)** - Runs the `pre-push` hook on all files, which includes the test suite.
- **Prek: Uninstall hooks** - Uninstalls the `pre-commit` and `pre-push` hooks.

## Development

Use `uv add <package>` to add a src dependency, or `uv add --dev <package>` to add a development dependency.

### Testing

Tests are grouped by scope:
- `tests/unit/` is for testing individual functions and classes in isolation.
- `tests/integration/` is for testing the real application as a whole, including the CLI end-to-end.

Run the test suite with coverage reporting:
```bash
uv run pytest --cov --cov-report=term-missing
```

> Minimum coverage is set to **80%** in `pyproject.toml` and includes both `src/` and `scripts/` directories.

### Linting

Check for formatting, linting, and type issues with:
```bash
uv run ruff format --check
uv run ruff check
uv run ty check
```

Apply available automatic fixes:
```bash
uv run ruff format
uv run ruff check --fix
uv run ty check --fix
```

> Some issues may require manual fixes.

### Prek hooks

Several hooks are configured in `prek.toml`:
- The `pre-commit` hook applies available Ruff formatting, lint, and type fixes.
- The `pre-push` hook also runs tests before pushing to the remote repository.

Validate and install all hooks with:
```bash
uv run prek validate-config prek.toml
uv run prek install
```

Run both local hook stages with:
```bash
# Run pre-commit checks on all tracked files
uv run --locked prek run --all-files --stage pre-commit
# Run all pre-push hooks, including tests
uv run --locked prek run --all-files --stage pre-push
```

Keep the hooks up to date with:
```bash
uv run prek update
```

### Build and check distributions

Remove `dist/` before building if it contains stale distributions.
Build and check the source distribution and wheel locally with:
```bash
uv build --no-sources
uv run --locked twine check --strict "dist/*"
```

### Continuous integration

Quality, Tests, and Build run on pull requests targeting `main`, pushes to `main`, and manual dispatch.

- **Quality:** Ruff, ty, prek, and actionlint checks (not tests).
- **Tests:** pytest coverage on Linux with Python 3.14 and 3.15, and on Windows and macOS with Python 3.14.
- **Build:** Build the source distribution and wheel, check them with Twine, install the wheel in an isolated environment, and smoke-test the CLI.
- **Security:** Audits locked dependencies on pull requests targeting `main`, weekly on Monday, and on manual dispatch. Runs dependency review on eligible pull requests.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
