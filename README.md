# Template Python

Aims to provide a universal template for Python projects, using modern tooling and best practices.
Hand crafted for personal use and strict enforcement of code quality, especially for AI agents.
See [decisions](docs/decisions.md) for rationale behind the choices made in this template.

## Features

- Python 3.14 with a `src/` layout for importable packages.
- [UV](https://docs.astral.sh/uv) for unified environment, dependency, lockfile, and build management.
- [Pytest](https://docs.pytest.org/en/stable/) for unit and integration testing with coverage reporting.
- [Ruff](https://docs.astral.sh/ruff) for formatting and linting.
- [Ty](https://docs.astral.sh/ty) for fast type checking.
- [Prek](https://pypi.org/project/prek) for pre-commit and pre-push git hooks.

### Application starter

The template includes a runnable greeting CLI as a small example to adapt for a new project:

- Type hints and Google-style docstrings are used throughout the codebase.
- The main function parses command-line arguments, configures logging, performs error validation, and calls the greeting function.
- `--name` (or `-n`) sets the name to greet. It defaults to `World`, so the CLI works without arguments.
- The greeting function returns `Hello, <name>!` and rejects names longer than 20 characters, demonstrating an exception case.
- Standard-library logging reports the greeting at INFO level and keeps application diagnostics separate from the CLI result.
- Unit tests cover the greeting and verify that the entry point passes the parsed name through, showing how to test behavior.

> This is a minimal end-to-end example of argument parsing, application logic, logging, and testing.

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

## Development

### Testing

Tests are grouped by scope:
- `tests/unit/` is for testing individual functions and classes in isolation.
- `tests/integration/` is for testing the real application as a whole, including the CLI end-to-end.

Run the test suite with coverage reporting:
```bash
uv run pytest --cov=src --cov-report=term-missing
```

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
- The `pre-commit` hook runs Ruff formatting, Ruff linting, and type checks.
- The `pre-push` hook runs tests before pushing to the remote repository.

Validate and install all hooks with:
```bash
uv run prek validate-config prek.toml
uv run prek install
```

To run all hooks manually:
```bash
# Check all existing files
uv run prek run --all-files
```

### Continuous integration

Quality, Tests, and Build run on pull requests targeting `main`, pushes to `main`, and manual dispatch.

- **Quality:** Ruff, ty, prek, and actionlint checks.
- **Tests:** pytest coverage on Linux with Python 3.14 and 3.15, and on Windows and macOS with Python 3.14.
- **Build:** Build the source distribution and wheel, check them with Twine, install the wheel in an isolated environment, and smoke-test the CLI.
- **Security:** Audits locked dependencies on pull requests targeting `main`, weekly on Monday, and on manual dispatch. Runs dependency review on eligible pull requests.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
