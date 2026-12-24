"""The MCP handshake must announce this package, not the `mcp` SDK."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from mcp.shared.memory import create_connected_server_and_client_session

from openalex_mcp import __version__
from openalex_mcp.server import create_app


async def test_handshake_announces_the_package_name_and_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Hermetic: the client is built but never used; ambient proxies must not matter.
    for var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy", "NO_PROXY", "no_proxy"):
        monkeypatch.delenv(var, raising=False)
    app = create_app()
    async with create_connected_server_and_client_session(app._mcp_server) as client:
        init = await client.initialize()

    pyproject = tomllib.loads(
        (Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    )
    assert init.serverInfo.version == pyproject["project"]["version"] == __version__
    assert init.serverInfo.name == "OpenAlex Research Assistant"
