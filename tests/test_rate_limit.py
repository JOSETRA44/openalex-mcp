"""How the client behaves when OpenAlex says "slow down".

The header values below are the ones the live API returned on 2026-12-11 at
05:34 UTC, after the shared no-key daily budget ran out: a 429 whose
Retry-After (and X-RateLimit-Reset) counts the seconds until midnight UTC.
Sleeping on that hung every CLI command and MCP tool call for ~18 hours.
"""

from __future__ import annotations

import httpx
import pytest

from openalex_mcp import client as client_mod
from openalex_mcp.cli.errors import classify
from openalex_mcp.client import MAX_RETRY_WAIT_SECONDS, OpenAlexClient
from openalex_mcp.exceptions import OpenAlexRateLimitError

BUDGET_EXHAUSTED_HEADERS = {
    "Retry-After": "66354",
    "X-RateLimit-Limit": "1000",
    "X-RateLimit-Remaining": "0",
    "X-RateLimit-Reset": "66354",
}
OK_BODY = {"meta": {"count": 0}, "results": []}


class ScriptedTransport(httpx.AsyncBaseTransport):
    """Replays a fixed list of (status, headers) responses, then repeats the last."""

    def __init__(self, script: list[tuple[int, dict[str, str]]]) -> None:
        self._script = script
        self.calls = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        status, headers = self._script[min(self.calls, len(self._script) - 1)]
        self.calls += 1
        body = OK_BODY if status == 200 else {"error": "Rate limit exceeded"}
        return httpx.Response(status, headers=headers, json=body)


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record every asyncio.sleep the client asks for, without sleeping."""
    recorded: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        recorded.append(seconds)

    monkeypatch.setattr(client_mod.asyncio, "sleep", fake_sleep)
    return recorded


def _client(make_settings, transport: httpx.AsyncBaseTransport, retries: int = 3) -> OpenAlexClient:
    return OpenAlexClient(make_settings(max_retries=retries), transport=transport)


async def test_an_exhausted_daily_budget_fails_fast_instead_of_sleeping(make_settings, sleeps):
    transport = ScriptedTransport([(429, BUDGET_EXHAUSTED_HEADERS)])
    async with _client(make_settings, transport) as client:
        with pytest.raises(OpenAlexRateLimitError) as raised:
            await client.request("/works", {"search": "x"})
    assert sleeps == []
    assert transport.calls == 1
    assert raised.value.retry_after == 66354
    assert raised.value.status_code == 429
    assert "18 h 25 min" in str(raised.value)


async def test_a_short_retry_after_is_waited_out_and_retried(make_settings, sleeps):
    transport = ScriptedTransport([(429, {"Retry-After": "2"}), (200, {})])
    async with _client(make_settings, transport) as client:
        body = await client.request("/works", {"search": "x"})
    assert body == OK_BODY
    assert sleeps == [2.0]
    assert transport.calls == 2


async def test_without_retry_after_the_client_backs_off_exponentially(make_settings, sleeps):
    transport = ScriptedTransport([(429, {}), (429, {}), (200, {})])
    async with _client(make_settings, transport) as client:
        await client.request("/works", {"search": "x"})
    assert sleeps == [1.0, 2.0]


async def test_retries_are_bounded_by_max_retries(make_settings, sleeps):
    transport = ScriptedTransport([(429, {"Retry-After": "1"})])
    async with _client(make_settings, transport, retries=2) as client:
        with pytest.raises(OpenAlexRateLimitError):
            await client.request("/works", {"search": "x"})
    assert transport.calls == 3
    assert len(sleeps) == 2


async def test_rate_limit_headers_are_read_with_openalex_spelling(make_settings, sleeps):
    # The client used to look for X-Rate-Limit-*, which OpenAlex never sends,
    # so the CLI's meta block silently never reported a budget.
    headers = {"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "997"}
    transport = ScriptedTransport([(200, headers)])
    async with _client(make_settings, transport) as client:
        await client.request("/works", {"search": "x"})
        assert client.rate_limit_meta == {"rate_limit": 1000, "rate_limit_remaining": 997}


async def test_a_long_reset_window_does_not_block_the_next_request(make_settings, sleeps):
    # A 200 that leaves Remaining at 0 with a reset hours away: the next call
    # (perhaps a free single-entity lookup) must go out, not sleep till midnight.
    transport = ScriptedTransport([(200, BUDGET_EXHAUSTED_HEADERS | {"Retry-After": ""}), (200, {})])
    async with _client(make_settings, transport) as client:
        await client.request("/works", {"search": "x"})
        await client.request("/works/W1")
    assert sleeps == []
    assert transport.calls == 2


async def test_a_short_reset_window_is_waited_out_before_the_next_request(make_settings, sleeps):
    headers = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "3"}
    transport = ScriptedTransport([(200, headers), (200, {})])
    async with _client(make_settings, transport) as client:
        await client.request("/works", {"search": "x"})
        await client.request("/works", {"search": "y"})
    assert len(sleeps) == 1
    assert 0 < sleeps[0] <= MAX_RETRY_WAIT_SECONDS


def test_the_cli_maps_an_exhausted_budget_to_the_rate_limit_exit_code():
    code, status, hint = classify(OpenAlexRateLimitError("x", retry_after=66354))
    assert (code, status) == ("rate_limit", 5)
    assert "OPENALEX_API_KEY" in hint
