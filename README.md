# Template Python

Aims to provide a universal template for Python projects, using modern tooling and best practices.
Hand crafted for personal use and strict enforcement of code quality, especially for AI agents.
See [decisions](docs/decisions.md) for rationale behind the choices made in this template.

## Usage

Install the required Python version and project dependencies, then run the project:
```bash
uv python install 3.14
uv sync
uv run template-python
```

## Development

### Testing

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
