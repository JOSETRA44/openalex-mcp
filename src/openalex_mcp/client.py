"""Async HTTP client for the OpenAlex API with pluggable caching and rate limiting."""

import asyncio
import hashlib
import logging
import time
from typing import Any
from urllib.parse import urlencode

import httpx

from . import __version__
from .cache import CacheBackend, MemoryCache
from .config import OpenAlexSettings
from .exceptions import (
    OpenAlexAPIError,
    OpenAlexAuthError,
    OpenAlexNetworkError,
    OpenAlexNotFoundError,
    OpenAlexRateLimitError,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://api.openalex.org"
USER_AGENT = f"openalex-mcp/{__version__} (https://github.com/JOSETRA44/openalex-mcp)"

# Query params that identify the caller. They must never reach the cache key
# (two users sharing a machine would otherwise get separate cache entries for
# identical questions) and must never be written into a cache file. The API key
# is no longer sent as a param at all (see _headers), but a caller may still
# pass one explicitly, so it stays on the list.
_AUTH_PARAMS = ("api_key", "mailto")

# Longest wait the client will sit through before retrying. OpenAlex answers an
# exhausted *daily* budget with a 429 whose Retry-After runs until midnight UTC
# (measured 2026-12-11: Retry-After: 66354, i.e. ~18 h). Sleeping on that hung
# the CLI and every MCP tool call for hours; past this cap we fail fast instead.
MAX_RETRY_WAIT_SECONDS = 60.0


def _format_wait(seconds: float) -> str:
    minutes = int(seconds // 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} h {minutes} min"
    if minutes:
        return f"{minutes} min"
    return f"{int(seconds)} s"


def _retry_after(resp: httpx.Response, attempt: int) -> float:
    """Seconds to wait before retrying a 429; exponential backoff if unstated."""
    try:
        return max(0.0, float(resp.headers["Retry-After"]))
    except (KeyError, ValueError):
        # Missing, or the HTTP-date form, which OpenAlex does not send.
        return float(2**attempt)


def _budget_exhausted(wait: float) -> OpenAlexRateLimitError:
    return OpenAlexRateLimitError(
        f"OpenAlex rate limit reached; it resets in about {_format_wait(wait)}. "
        "Without an API key requests share a small daily budget per IP address; "
        "a free key (https://openalex.org/settings/api) raises it.",
        status_code=429,
        retry_after=wait,
    )


class _RateLimitState:
    """Tracks the current API rate-limit window from response headers."""

    def __init__(self) -> None:
        self.limit: int | None = None
        self.remaining: int | None = None
        self.reset_at: float | None = None  # Unix timestamp

    def update(self, headers: httpx.Headers) -> None:
        # OpenAlex spells these X-RateLimit-* (no hyphen inside "RateLimit"),
        # and Reset is *seconds from now*, not a Unix timestamp: on 2026-12-11
        # at 05:34 UTC it read 66354, the time left until midnight UTC.
        try:
            if "X-RateLimit-Limit" in headers:
                self.limit = int(headers["X-RateLimit-Limit"])
            if "X-RateLimit-Remaining" in headers:
                self.remaining = int(headers["X-RateLimit-Remaining"])
            if "X-RateLimit-Reset" in headers:
                self.reset_at = time.time() + float(headers["X-RateLimit-Reset"])
        except (ValueError, KeyError):
            pass

    def as_meta(self) -> dict[str, Any]:
        """Rate-limit facts worth surfacing in the CLI's ``meta`` block."""
        return {
            k: v
            for k, v in {
                "rate_limit": self.limit,
                "rate_limit_remaining": self.remaining,
            }.items()
            if v is not None
        }

    async def wait_if_needed(self) -> None:
        """Sit out a short window; leave a long one for the API to refuse.

        Single-entity lookups are not charged against the same budget as
        searches, so a long reset is no reason to block the next call.
        """
        if self.remaining is not None and self.remaining <= 0 and self.reset_at:
            wait = max(0.0, self.reset_at - time.time()) + 0.5
            if wait <= MAX_RETRY_WAIT_SECONDS:
                logger.warning("Rate limit reached. Sleeping %.1fs until reset.", wait)
                await asyncio.sleep(wait)


class OpenAlexClient:
    """Async client for the OpenAlex REST API.

    ``cache`` defaults to an in-memory backend (right for the MCP server); the
    CLI hands in a DiskCache so results survive process exit. ``refresh``
    bypasses reads while still writing, which is what ``--refresh`` means.
    """

    def __init__(
        self,
        settings: OpenAlexSettings,
        cache: CacheBackend | None = None,
        refresh: bool = False,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._cache: CacheBackend = cache if cache is not None else MemoryCache()
        self._refresh = refresh
        self._transport = transport
        self._rl = _RateLimitState()
        self._http: httpx.AsyncClient | None = None
        # True when the most recent request() was served from cache. The CLI
        # reports this as `cached` in the JSON envelope.
        self.last_cached: bool = False
        self.any_cached: bool = False

    async def __aenter__(self) -> "OpenAlexClient":
        self._http = httpx.AsyncClient(
            base_url=BASE_URL,
            timeout=30.0,
            transport=self._transport,
            headers=self._headers(),
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._http:
            await self._http.aclose()
            self._http = None

    @property
    def rate_limit_meta(self) -> dict[str, Any]:
        return self._rl.as_meta()

    def _headers(self) -> dict[str, str]:
        """Default headers, including the API key when one is configured.

        The key goes in ``Authorization: Bearer`` rather than ``?api_key=``:
        httpx logs every request URL at INFO (the server's default log level),
        and MCP clients persist server stderr to log files, so a key in the
        query string ended up written to disk in clear text. OpenAlex accepts
        both forms; the header keeps the secret out of URLs, logs and proxies.
        """
        headers = {"User-Agent": USER_AGENT}
        if self._settings.api_key:
            headers["Authorization"] = f"Bearer {self._settings.api_key}"
        return headers

    def _auth_params(self) -> dict[str, str]:
        """Return the identifying query parameter, if any.

        ``mailto`` is a contact address, not a credential; it is only sent
        when there is no API key, as before.
        """
        if not self._settings.api_key and self._settings.email:
            return {"mailto": self._settings.email}
        return {}

    @staticmethod
    def _cache_key(path: str, params: dict, method: str = "GET") -> str:
        safe = {k: v for k, v in params.items() if k not in _AUTH_PARAMS}
        raw = f"{method} {BASE_URL}{path}?{urlencode(sorted(safe.items()))}"
        return hashlib.sha256(raw.encode()).hexdigest()

    async def request(self, path: str, params: dict | None = None) -> dict:
        """Execute a GET request against the OpenAlex API."""
        assert self._http is not None, "Client must be used as async context manager"

        params = {k: v for k, v in (params or {}).items() if v is not None}
        cache_key = self._cache_key(path, params)

        self.last_cached = False
        if not self._refresh:
            cached = self._cache.get(cache_key)
            if cached is not None:
                logger.debug("Cache hit: %s", path)
                self.last_cached = True
                self.any_cached = True
                return cached

        await self._rl.wait_if_needed()

        full_params = {**params, **self._auth_params()}

        for attempt in range(self._settings.max_retries + 1):
            try:
                resp = await self._http.get(path, params=full_params)
            except httpx.TimeoutException as exc:
                raise OpenAlexNetworkError("Request timed out after 30s") from exc
            except httpx.RequestError as exc:
                raise OpenAlexNetworkError(f"Network error: {exc}") from exc

            self._rl.update(resp.headers)

            if resp.status_code == 200:
                data = resp.json()
                # Only 2xx bodies are cached — never an auth failure or an error.
                self._cache.set(cache_key, data, self._settings.cache_ttl)
                return data

            if resp.status_code == 401:
                raise OpenAlexAuthError(
                    "OpenAlex authentication failed (401). Check your OPENALEX_API_KEY.",
                    status_code=401,
                )
            if resp.status_code == 403:
                raise OpenAlexAuthError(
                    "OpenAlex access forbidden (403). Verify your API key has access to this endpoint.",
                    status_code=403,
                )
            if resp.status_code == 404:
                raise OpenAlexNotFoundError(
                    f"Not found in OpenAlex: {path}",
                    status_code=404,
                )
            if resp.status_code == 429:
                wait = _retry_after(resp, attempt)
                if wait > MAX_RETRY_WAIT_SECONDS:
                    raise _budget_exhausted(wait)
                if attempt < self._settings.max_retries:
                    logger.warning("429 rate limit (attempt %d). Waiting %.1fs.", attempt + 1, wait)
                    await asyncio.sleep(wait)
                    continue
                raise OpenAlexRateLimitError(
                    "OpenAlex rate limit exceeded after all retries.",
                    status_code=429,
                    retry_after=wait,
                )

            # Try to surface OpenAlex error message
            try:
                detail = resp.json().get("error", resp.text[:200])
            except Exception:
                detail = resp.text[:200]
            raise OpenAlexAPIError(
                f"OpenAlex API error {resp.status_code}: {detail}",
                status_code=resp.status_code,
            )

        raise OpenAlexRateLimitError("OpenAlex rate limit exceeded after all retries.", status_code=429)
