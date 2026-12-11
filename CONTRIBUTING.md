# Contributing

Thanks for taking the time. This project is small and the bar is simple: it
should keep working for the people already using it.

## Getting set up

```bash
git clone https://github.com/JOSETRA44/openalex-mcp
cd openalex-mcp
uv sync --locked     # creates the venv with the exact versions in uv.lock
uv run pytest        # run the test suite (no network)
uv run ruff check .  # lint
uv run mypy          # type-check src/
```

`uv.lock` is committed. If you change dependencies in `pyproject.toml`, run `uv lock`
and commit both files; CI installs with `--locked` and fails if they disagree. Ruff
and mypy are pinned to exact versions in the `dev` group, so bump them on purpose,
in their own commit.

## The CLI contract

Scripts and AI agents depend on the `openalex` CLI behaving predictably. If you add
or change a command, it must keep:

- all five output formats working, including on an **empty** result set;
- the JSON envelope shape, with `count == len(rows)`;
- the documented exit codes — an empty result is exit 0, not an error;
- `describe --json` listing your new command, with `row_fields` and an example;
- data on stdout, notes and progress on stderr.

`tests/test_describe.py` and `tests/test_cli_render.py` check most of this
automatically.

## Tests and CI

- `uv run pytest`, `uv run ruff check .` and `uv run mypy` must pass before you open a
  PR. GitHub Actions runs them on every push and pull request (Python 3.11–3.13 and
  Windows), then builds the wheel, smoke-tests the installed package with
  `scripts/smoke_test_installed.py`, and validates `server.json` against the MCP
  registry schema.
- Every `openalex ...` example in `README.md` is parsed by the test suite, so keep
  them real.

Tests must be **hermetic**: no network calls, no reliance on the developer's real
cache directory or credentials. Mock the transport and point the cache at a
temporary directory.

Name a test so its failure reads as a sentence about the behaviour that broke,
and add a comment when the *reason* the test exists is not obvious.

## Pull requests

- One logical change per PR.
- Update `CHANGELOG.md` under `## [Unreleased]`.
- If you change a tool's description, remember the model reads it on every call:
  say what the tool returns, when to prefer it over a sibling, and what its
  parameters mean, with a real example value.
