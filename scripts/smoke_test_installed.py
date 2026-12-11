"""Smoke-test an *installed* openalex-mcp, outside the source tree.

The unit tests import the package from ``src/`` with locked dependencies. This
script checks what a user actually gets from a fresh install of the built
wheel, with whatever versions the dependency ranges resolve to today: both
console scripts start, and the MCP server registers its tools and resource.
It makes no network requests.

Run it with the interpreter of the environment the wheel was installed into:

    python scripts/smoke_test_installed.py
"""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import sys

EXPECTED_TOOLS = {
    "openalex_search_works",
    "openalex_get_work",
    "openalex_search_authors",
    "openalex_get_author",
    "openalex_search_institutions",
    "openalex_get_institution",
    "openalex_search_sources",
    "openalex_get_source",
    "openalex_aggregate_works",
}
EXPECTED_RESOURCES = {"openalex://filter-reference"}


def check_console_scripts() -> None:
    for name in ("openalex", "openalex-mcp"):
        if shutil.which(name) is None:
            raise SystemExit(f"console script {name!r} is not on PATH")
    version = subprocess.run(["openalex", "--version"], capture_output=True, text=True, check=True)
    print(version.stdout.strip())
    describe = subprocess.run(["openalex", "describe", "--json"], capture_output=True, text=True, check=True)
    commands = json.loads(describe.stdout)["commands"]
    if not commands:
        raise SystemExit("`openalex describe --json` listed no commands")
    print(f"describe: {len(commands)} commands")


def check_mcp_server() -> None:
    import openalex_mcp
    from openalex_mcp.server import create_app

    if "site-packages" not in (openalex_mcp.__file__ or ""):
        raise SystemExit(f"imported from the source tree, not the install: {openalex_mcp.__file__}")
    app = create_app()
    tools = {tool.name for tool in asyncio.run(app.list_tools())}
    resources = {str(r.uri) for r in asyncio.run(app.list_resources())}
    if tools != EXPECTED_TOOLS:
        raise SystemExit(f"tool mismatch: missing {EXPECTED_TOOLS - tools}, unexpected {tools - EXPECTED_TOOLS}")
    if resources != EXPECTED_RESOURCES:
        raise SystemExit(f"resource mismatch: {resources}")
    print(f"mcp server: {len(tools)} tools, {len(resources)} resource")


if __name__ == "__main__":
    check_console_scripts()
    check_mcp_server()
    print("smoke test passed", file=sys.stderr)
