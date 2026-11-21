# Template Python

Aims to provide a universal template for Python projects.
Hand crafted for personal use, but feel free to use it for your own projects.

## Features

### Environment

These commands were used to initialize the template:
```bash
uv init --package --build-backend uv --python 3.14 --no-workspace
uv python pin 3.14
uv add --dev ruff ty pytest pytest-cov prek
```

### Editor Config

The [`.editorconfig`](https://editorconfig.org/) defaults to UTF-8, LF, four-space indentation, a final newline, and no trailing whitespace.
Git checks out text files with LF by default, with CRLF for Windows files.

### Git Attributes

The `.gitattributes` file is based on curated [GitHub gitattributes templates](https://github.com/gitattributes/gitattributes).

Rules include:
- [Common](https://github.com/gitattributes/gitattributes/blob/master/Common.gitattributes)
- [Dev Container](https://github.com/gitattributes/gitattributes/blob/master/Global/DevContainer.gitattributes)
- [Visual Studio Code](https://github.com/gitattributes/gitattributes/blob/master/Global/VisualStudioCode.gitattributes)
- [Python](https://github.com/gitattributes/gitattributes/blob/master/Python.gitattributes)

### Git Ignore

The `.gitignore` file is based on curated [GitHub gitignore templates](https://github.com/github/gitignore).

Generic files and operating systems:
- [Archives](https://github.com/github/gitignore/blob/main/Global/Archives.gitignore)
- [Backup](https://github.com/github/gitignore/blob/main/Global/Backup.gitignore)
- [Linux](https://github.com/github/gitignore/blob/main/Global/Linux.gitignore)
- [macOS](https://github.com/github/gitignore/blob/main/Global/macOS.gitignore)
- [Windows](https://github.com/github/gitignore/blob/main/Global/Windows.gitignore)

IDEs and editors:
- [Cursor](https://github.com/github/gitignore/blob/main/Global/Cursor.gitignore)
- [Eclipse](https://github.com/github/gitignore/blob/main/Global/Eclipse.gitignore)
- [Emacs](https://github.com/github/gitignore/blob/main/Global/Emacs.gitignore)
- [JetBrains (PyCharm)](https://github.com/github/gitignore/blob/main/Global/JetBrains.gitignore)
- [Kate](https://github.com/github/gitignore/blob/main/Global/Kate.gitignore)
- [KDevelop4](https://github.com/github/gitignore/blob/main/Global/KDevelop4.gitignore)
- [Sublime Text](https://github.com/github/gitignore/blob/main/Global/SublimeText.gitignore)
- [Vim](https://github.com/github/gitignore/blob/main/Global/Vim.gitignore)
- [Visual Studio Code](https://github.com/github/gitignore/blob/main/Global/VisualStudioCode.gitignore)
- [Zed](https://github.com/github/gitignore/blob/main/Global/Zed.gitignore)

AI development:
- [Agents](https://github.com/github/gitignore/blob/main/Global/Agents.gitignore)
- [Oh My OpenAgent](https://github.com/github/gitignore/blob/main/Global/OhMyOpenAgent.gitignore)

Development and build tools:
- [Python](https://github.com/github/gitignore/blob/main/Python.gitignore)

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

Automatically fix simple formatting, linting, and type issues with:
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

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
