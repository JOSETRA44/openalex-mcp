"""setup_mcp.py writes MCP client configs; they must launch something that exists."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def setup_mcp(monkeypatch: pytest.MonkeyPatch):
    spec = importlib.util.spec_from_file_location("setup_mcp", ROOT / "setup_mcp.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _which(found: dict[str, str]):
    return lambda name: found.get(name)


def test_without_an_install_uvx_runs_the_package_from_github(setup_mcp, monkeypatch):
    # `uvx openalex-mcp` alone resolves against PyPI, where this package does
    # not exist; the generated config could never start.
    monkeypatch.setattr(setup_mcp.shutil, "which", _which({"uvx": "/usr/bin/uvx"}))
    block = setup_mcp._server_block("KEY")
    assert block["command"] == "/usr/bin/uvx"
    assert block["args"] == ["--from", "git+https://github.com/JOSETRA44/openalex-mcp", "openalex-mcp"]


def test_an_installed_server_is_preferred(setup_mcp, monkeypatch):
    monkeypatch.setattr(
        setup_mcp.shutil,
        "which",
        _which({"uvx": "/usr/bin/uvx", "openalex-mcp": "/home/u/.local/bin/openalex-mcp"}),
    )
    block = setup_mcp._server_block("KEY")
    assert block["command"] == "/home/u/.local/bin/openalex-mcp"
    assert block["args"] == []


def test_the_key_is_written_only_when_given(setup_mcp, monkeypatch):
    monkeypatch.setattr(setup_mcp.shutil, "which", _which({}))
    assert setup_mcp._server_block("KEY")["env"] == {"OPENALEX_API_KEY": "KEY"}
    assert setup_mcp._server_block("")["env"] == {}
