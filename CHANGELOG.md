# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- **API key leaked into logs.** The key was sent as `?api_key=` in the URL, and httpx
  logs every request URL at INFO, the server's default level. MCP clients save server
  stderr to log files, so the key ended up there in clear text. It is now sent as an
  `Authorization: Bearer` header, as `SECURITY.md` already promised.
- **Hours-long hang when the daily budget runs out.** OpenAlex answers with a 429
  whose `Retry-After` runs until midnight UTC (about 18 h when measured), and the
  client slept on it up to three times. Waits over 60 s now fail at once with a
  `rate_limit` error (CLI exit 5) that says when the budget resets.
- Rate-limit headers were read as `X-Rate-Limit-*`, but OpenAlex sends
  `X-RateLimit-*`, so they were never parsed. `X-RateLimit-Reset` is now read as
  seconds from now, which is what OpenAlex sends, not as a Unix timestamp.
- `search-works` without a query sent `sort=relevance_score:desc` (the default), a
  sort that only exists alongside a search. It now falls back to `cited_by_count:desc`.
- `get-source` did not recognise ISSNs whose check digit is `X` (e.g. `0002-953X`).
- `get-work` now accepts `doi:`, `dx.doi.org`, `pmcid:` and `mag:` identifiers, and
  lowercase `w` IDs. The tool description already advertised MAG IDs.
- `setup_mcp.py` wrote `uvx openalex-mcp` into client configs, but the package is not
  on PyPI, so that command could never start. It now prefers an installed
  `openalex-mcp`, falls back to `uvx --from git+https://github.com/JOSETRA44/openalex-mcp`,
  and no longer insists on an API key.
- The User-Agent now reports the real package version instead of a hard-coded one.

### Changed

- The "no key" warning, error hints and docs now follow OpenAlex's current pricing:
  a free API key raises the daily budget. The old "polite pool" email is still sent
  as `mailto`, but it is no longer described as raising limits.
- `server.json` description shortened to fit the registry's 100-character limit
  (it had 116), and the environment variable descriptions corrected.
- README rewritten: install from GitHub (the package is not on PyPI), configs that
  work today, accurate CLI examples, credited author, and no figures the repository
  can't back up.

### Added

- GitHub Actions CI: ruff, mypy and pytest on Python 3.11–3.13 and Windows, a package
  build with an installed-wheel smoke test, and `server.json` validated against the
  official MCP registry schema.
- `uv.lock` is now committed and installs use `--locked`; ruff and mypy are pinned.
- Tests for request construction, rate limiting, the auth header, the setup script,
  registry metadata and every CLI example in the README.

## [0.2.0] - 2026-08-22

### Added

- Conformance with [`ARSENAL-SPEC.md`](../ARSENAL-SPEC.md), the CLI contract shared
  by every research server in this workspace:
  - Five output formats: `table`, `json`, `jsonl`, `csv`, `md`.
  - A stable JSON envelope (`ok`, `command`, `source`, `fetched_at`, `cached`,
    `count`, `meta`, `data`, `rows`) and a matching error envelope carrying an
    actionable `hint`.
  - Seven documented exit codes, so a script can branch on *why* a call failed.
  - A disk cache shared across invocations, with `--refresh`, `--no-cache` and a
    `cache stats|clear|path` subcommand.
  - `describe --json`: a machine-readable manifest derived from the parser
    itself, so it cannot drift from the real commands.
  - UTF-8 output forced on Windows consoles, which default to a code page that
    cannot encode accented text.
- Cursor pagination for harvests of any size (`--all --max N`).
- `server.json` for the official MCP registry, plus `LICENSE`, `SECURITY.md` and
  `CONTRIBUTING.md`.

### Changed

- Data goes to stdout and notes to stderr, so piping to `jq` always yields
  parseable output.

[Unreleased]: https://github.com/JOSETRA44/openalex-mcp/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/JOSETRA44/openalex-mcp/releases/tag/v0.2.0
