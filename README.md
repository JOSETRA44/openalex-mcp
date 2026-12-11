# OpenAlex MCP server and CLI: search academic papers, authors and citations

<!-- mcp-name: io.github.JOSETRA44/openalex-mcp -->

[![CI](https://github.com/JOSETRA44/openalex-mcp/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/JOSETRA44/openalex-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![MCP server](https://img.shields.io/badge/MCP-server-blue.svg)](https://modelcontextprotocol.io)

**openalex-mcp** lets an AI assistant, or you in a terminal, search
[OpenAlex](https://openalex.org), the free and open index of scholarly research.
Find papers, look up authors and their citation counts, check journals, and count
publications by year, country or topic. It is built for literature reviews,
bibliometrics, and anyone doing research with AI agents.

It comes as two programs in one Python package:

- **`openalex-mcp`** is a [Model Context Protocol](https://modelcontextprotocol.io)
  (MCP) server. Claude Desktop, Claude Code, Cursor, VS Code (GitHub Copilot), Windsurf,
  Zed, Continue and other MCP clients use it to give their AI model nine OpenAlex search tools.
- **`openalex`** is a command-line tool that calls the same functions. It prints
  tables, JSON, JSON Lines, CSV or Markdown, so you can use it in scripts and data pipelines.

OpenAlex data is CC0-licensed (public domain). You don't need a subscription or
institutional access. An API key is optional; see [API key and limits](#api-key-and-limits).

Created and maintained by **José Gabriel Huanaco Muñoz**
([@JOSETRA44](https://github.com/JOSETRA44)).

> **En español:** servidor MCP y herramienta de línea de comandos para buscar
> artículos científicos, autores, citas y revistas en OpenAlex desde asistentes de IA
> (Claude, Cursor, VS Code) o desde la terminal. Útil para revisiones de literatura y
> bibliometría. Autor: José Gabriel Huanaco Muñoz.

---

## What you can ask it

| Ask your assistant | Tool that answers it |
|---|---|
| "Find recent papers on graph neural networks, most cited first" | `openalex_search_works` |
| "What's Geoffrey Hinton's h-index and how many papers has he published?" | `openalex_search_authors` → `openalex_get_author` |
| "Which institutions publish the most on CRISPR?" | `openalex_aggregate_works` |
| "Give me everything about this DOI" | `openalex_get_work` |
| "Is this journal open access?" | `openalex_search_sources` → `openalex_get_source` |
| "How has output on transformers grown per year since 2017?" | `openalex_aggregate_works` |

---

## Install

You need **Python 3.11 or newer** and [uv](https://docs.astral.sh/uv/getting-started/installation/)
(or `pipx`).

> **Not on PyPI yet.** `pip install openalex-mcp` and `uvx openalex-mcp` will not find
> this package. Install it from GitHub as shown below.

Install both commands (`openalex` and `openalex-mcp`) on your `PATH`:

```bash
uv tool install git+https://github.com/JOSETRA44/openalex-mcp
# or
pipx install git+https://github.com/JOSETRA44/openalex-mcp

openalex --version          # check it worked
```

Upgrade later with `uv tool upgrade openalex-mcp` (or `pipx upgrade openalex-mcp`).

If you'd rather not install anything, `uvx` can run the server straight from GitHub.
The client configs below do exactly that:

```bash
uvx --from git+https://github.com/JOSETRA44/openalex-mcp openalex-mcp
```

That command starts an MCP server, which waits silently for a client on stdin. That's
normal: press Ctrl+C to stop it.

---

## Connect it to your AI client

Every client below launches the same command. If you installed with `uv tool install`,
you can replace `uvx` + `args` with `"command": "openalex-mcp"` and no args. Use the full
path from `which openalex-mcp` (or `where openalex-mcp` on Windows) if the client can't
find it. The `env` block is optional; leave it out if you don't have an API key.

### Claude Desktop, Cursor, Windsurf (`mcpServers` format)

```json
{
  "mcpServers": {
    "openalex": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/JOSETRA44/openalex-mcp", "openalex-mcp"],
      "env": {
        "OPENALEX_API_KEY": "YOUR_API_KEY_HERE"
      }
    }
  }
}
```

| Client | Config file |
|---|---|
| Claude Desktop | macOS `~/Library/Application Support/Claude/claude_desktop_config.json` · Windows `%APPDATA%\Claude\claude_desktop_config.json` |
| Claude Code | `.mcp.json` in your project root (check with `/mcp`) |
| Cursor | `.cursor/mcp.json` in the project, or the global `mcp.json` |
| Windsurf | macOS/Linux `~/.codeium/windsurf/mcp_config.json` · Windows `%APPDATA%\Codeium\windsurf\mcp_config.json` |

Restart the client after editing its config.

### VS Code (GitHub Copilot)

`.vscode/mcp.json` in your workspace:

```json
{
  "servers": {
    "openalex": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/JOSETRA44/openalex-mcp", "openalex-mcp"],
      "env": { "OPENALEX_API_KEY": "YOUR_API_KEY_HERE" }
    }
  }
}
```

### Zed

`~/.config/zed/settings.json`:

```json
{
  "context_servers": {
    "openalex": {
      "command": {
        "path": "uvx",
        "args": ["--from", "git+https://github.com/JOSETRA44/openalex-mcp", "openalex-mcp"],
        "env": { "OPENALEX_API_KEY": "YOUR_API_KEY_HERE" }
      }
    }
  }
}
```

### Continue

`.continue/config.yaml`:

```yaml
mcpServers:
  - name: openalex
    command: uvx
    args: ["--from", "git+https://github.com/JOSETRA44/openalex-mcp", "openalex-mcp"]
    env:
      OPENALEX_API_KEY: "YOUR_API_KEY_HERE"
```

### Automatic setup

From a clone of this repository, `setup_mcp.py` detects Claude Desktop, Cursor, Windsurf
and VS Code, backs up their config files and adds the `openalex` entry:

```bash
python setup_mcp.py                      # interactive; the API key is optional
python setup_mcp.py --list               # only show detected clients
python setup_mcp.py --key YOUR_KEY --yes --dry-run   # preview without writing
python setup_mcp.py --key YOUR_KEY --yes --with-skill  # also install the agent skill (needs npx)
```

---

## API key and limits

OpenAlex answers requests without a key. But keyless requests share a small daily
budget per IP address, and a **free** key from
[openalex.org/settings/api](https://openalex.org/settings/api) gives you a much larger
one. Current numbers are on OpenAlex's
[authentication and pricing page](https://developers.openalex.org/guides/authentication).

When you have no key, the server and CLI print a one-line warning to stderr and keep
working. When OpenAlex rate-limits a request, short waits are retried automatically.
If the daily budget is used up, the request fails at once with a message that says
when the budget resets, rather than waiting for hours. The CLI exits with code 5 in
that case.

The key is sent in an `Authorization` header, never in the URL, so it doesn't end up
in logs. See [SECURITY.md](SECURITY.md).

### Environment variables

| Variable | Default | What it does |
|---|---|---|
| `OPENALEX_API_KEY` | none | Your free OpenAlex API key. Optional but recommended. |
| `OPENALEX_EMAIL` | none | Contact address sent to OpenAlex as `mailto` when no key is set. |
| `OPENALEX_CACHE_TTL` | `300` | How long responses are cached, in seconds (`0` turns the cache off). |
| `OPENALEX_MAX_RETRIES` | `3` | Retries after a short rate-limit wait (0–10). |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR`. |

They can also go in a `.env` file in the directory you run from (see `.env.example`).

---

## MCP tools

| Tool | What it does |
|---|---|
| `openalex_search_works` | Search papers, books, datasets and preprints by keyword and filters |
| `openalex_get_work` | Full record for one work, by OpenAlex ID, DOI, PubMed ID, PMCID or MAG ID |
| `openalex_search_authors` | Find researchers by name, institution, ORCID or metrics |
| `openalex_get_author` | Author profile: h-index, i10-index, citations per year, topics |
| `openalex_search_institutions` | Find universities and research organisations, optionally by country |
| `openalex_get_institution` | Institution details: country, type, h-index, top topics |
| `openalex_search_sources` | Find journals, conferences and repositories |
| `openalex_get_source` | Journal details by OpenAlex ID or ISSN: publisher, open-access status, h-index |
| `openalex_aggregate_works` | Count works grouped by year, type, language, country, institution, topic or journal |

The server also exposes one resource, `openalex://filter-reference`, which holds the
OpenAlex filter syntax with examples.

To inspect it interactively:

```bash
npx @modelcontextprotocol/inspector uvx --from git+https://github.com/JOSETRA44/openalex-mcp openalex-mcp
```

---

## Command-line tool (`openalex`)

```bash
openalex search-works "federated learning privacy" --filters "publication_year:>2021,type:article" -s cited_by_count:desc
openalex get-work 10.1038/s41586-021-03819-2
openalex search-authors "Geoffrey Hinton" -n 5
openalex search-institutions "San Agustin" -c PE
openalex search-sources "bioinformatics" --oa -t journal
openalex get-source 0028-0836                      # by ISSN
openalex aggregate-works publication_year --query "machine learning" --filters type:article
openalex filter-guide                              # the full filter syntax
openalex config --test                             # show settings, make one live request
```

| Command | What it does |
|---|---|
| `search-works [query]` | Search works. `--filters`, `-s/--sort`, `-n/--per-page`, `-p/--page`, `--all --max N` |
| `get-work <id>` | One work by OpenAlex ID, DOI, `pmid:`, `pmcid:` or `mag:` |
| `search-authors [query]` | Search researchers. `--filters`, `-s`, `-n`, `--all` |
| `get-author <id>` | One author by OpenAlex ID or ORCID |
| `search-institutions [query]` | `-c/--country`, `-t/--type`, `-n`, `--all` |
| `get-institution <id>` | One institution by OpenAlex ID or ROR URL |
| `search-sources [query]` | `--filters`, `-t/--type`, `--oa`/`--no-oa`, `-n`, `--all` |
| `get-source <id>` | One source by OpenAlex ID or ISSN |
| `aggregate-works <field>` | Group counts; `--filters`, `--query` |
| `filter-guide` | Print the filter syntax reference |
| `describe [command]` | Machine-readable manifest of every command, for agents |
| `cache {stats,clear,path}` | Inspect or clear the on-disk cache |
| `config [--test]` | Show resolved settings; `--test` makes one live request |
| `completion {bash,zsh,powershell}` | Print a shell completion script |

Options that work on every command:

- `-f, --format {table,json,jsonl,csv,md}`: output format (default `table`)
- `-o, --output FILE`: write to a file instead of stdout
- `-q, --quiet`: no progress notes on stderr
- `--refresh` refetches and rewrites the cache; `--no-cache` skips it
- `--api-key`, `--email`: override the environment for one call
- `--no-color`: plain output (`NO_COLOR` is honoured too)

### Output for scripts and agents

Data goes to stdout; notes and progress go to stderr, so `openalex ... -f json | jq`
always gets valid JSON. `-f json` returns one envelope:

```json
{
  "ok": true,
  "command": "search-works",
  "source": "openalex",
  "fetched_at": "2026-08-21T14:03:11Z",
  "cached": false,
  "count": 10,
  "meta": {},
  "data": {},
  "rows": []
}
```

`count` always equals the number of `rows`. An empty result is a success (exit 0).
A failure returns `"ok": false` with `error.code`, `error.message` and `error.hint`.

| Exit code | Meaning |
|---|---|
| 0 | ok |
| 1 | API error |
| 2 | usage error |
| 3 | not found |
| 4 | authentication |
| 5 | rate limit / daily budget used up |
| 6 | network |

`openalex describe --json` lists every command, argument, output field and example.
It is generated from the argument parser, so it always matches the real commands.

### Harvesting large result sets

`--all` pages through results with OpenAlex cursor pagination, up to `--max` rows
(default 1000). With `-f jsonl` or `-f csv` the rows are streamed as they arrive:

```bash
openalex search-works "graph neural networks" --all --max 500 -f jsonl > gnn.jsonl
openalex search-works --filters "publication_year:2024,type:article" --all --max 2000 -f csv -o works.csv
```

### Cache

The CLI caches successful responses on disk for `OPENALEX_CACHE_TTL` seconds (5 minutes
by default), so repeating a query is instant. The MCP server keeps the same cache in
memory. API keys are never part of a cache entry.

```bash
openalex cache stats
openalex cache clear
```

---

## Agent skill

[`skills/openalex-researcher/`](skills/openalex-researcher/SKILL.md) is an
[Agent Skill](https://www.anthropic.com/news/skills). It teaches skill-aware agents
which OpenAlex tool to use, filter patterns and output shapes. It works with the MCP
tools when the server is connected, and falls back to the `openalex` CLI otherwise.

```bash
npx skills add JOSETRA44/openalex-mcp --skill openalex-researcher
```

---

## Troubleshooting

**`openalex: command not found` after installing.** `uv tool install` puts commands in
`~/.local/bin`. Add it to your `PATH` (`uv tool update-shell` does this), or use the
`uvx --from ...` form.

**The client shows no tools.** Check the command in its config by running it in a
terminal. It should start and wait silently; an error there is the real problem.
GUI apps such as Claude Desktop may not see your shell's `PATH`; use the full path to
`uvx` or `openalex-mcp`.

**"rate limit reached; it resets in about …"** The daily budget for your IP address is
used up. Wait until the time shown, or set a free `OPENALEX_API_KEY`.

**401 / 403.** The API key is wrong or revoked. Make a new one at
[openalex.org/settings/api](https://openalex.org/settings/api).

**404 on a work, author or journal.** The identifier wasn't found. Search for the entity
first and use the `openalex_id` it returns.

**Results look stale.** Use `--refresh`, or `openalex cache clear`.

---

## Development

```bash
git clone https://github.com/JOSETRA44/openalex-mcp
cd openalex-mcp
uv sync --locked          # exact versions from uv.lock, including dev tools
uv run pytest             # test suite, no network needed
uv run ruff check .       # lint
uv run mypy               # type-check
```

CI runs the same checks on every push and pull request, on Python 3.11 to 3.13 and on
Windows. It also builds the package, smoke-tests the installed wheel, and validates
`server.json` against the MCP registry schema. See [CONTRIBUTING.md](CONTRIBUTING.md).

```
openalex-mcp/
├── src/openalex_mcp/
│   ├── server.py        # MCP server (FastMCP, stdio)
│   ├── cli/             # `openalex` CLI: parser, rendering, exit codes, harvesting
│   ├── tools/           # search/get/aggregate functions shared by server and CLI
│   ├── client.py        # async HTTP client: auth header, cache, rate-limit handling
│   ├── cache.py         # in-memory and on-disk cache backends
│   ├── formatters.py    # raw OpenAlex JSON → compact dicts
│   ├── config.py        # environment variables (pydantic-settings)
│   └── resources/       # openalex://filter-reference
├── skills/openalex-researcher/   # agent skill
├── scripts/smoke_test_installed.py
├── tests/
├── setup_mcp.py         # configures MCP clients automatically
└── server.json          # metadata for the official MCP registry
```

## Documentation

| Document | Contents |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | What changed in each release |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development setup, CLI conventions, tests |
| [SECURITY.md](SECURITY.md) | What is sent where; how to report a vulnerability |

## Author and licence

Created and maintained by **José Gabriel Huanaco Muñoz**,
[@JOSETRA44](https://github.com/JOSETRA44) on GitHub. Issues and pull requests are
welcome at [github.com/JOSETRA44/openalex-mcp](https://github.com/JOSETRA44/openalex-mcp/issues).

MIT licence. See [LICENSE](LICENSE). OpenAlex data is provided by
[OurResearch](https://openalex.org) under CC0.
