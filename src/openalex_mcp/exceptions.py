"""Error hierarchy for the OpenAlex MCP server."""


class OpenAlexError(Exception):
    """Base exception for all OpenAlex MCP errors."""


class OpenAlexConfigError(OpenAlexError):
    """Raised when required configuration (API key, etc.) is missing or invalid."""


class OpenAlexAPIError(OpenAlexError):
    """Raised when the OpenAlex API returns an error response."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class OpenAlexAuthError(OpenAlexAPIError):
    """Raised on 401 / 403 — invalid or missing API key."""


class OpenAlexNotFoundError(OpenAlexAPIError):
    """Raised on 404 — entity not found."""


class OpenAlexRateLimitError(OpenAlexAPIError):
    """Raised on 429 — rate limit exhausted, or a wait too long to sit through.

    ``retry_after`` is the number of seconds OpenAlex asked us to wait, when it
    said; callers can surface it instead of guessing.
    """

    def __init__(
        self,
        message: str,
        status_code: int | None = 429,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message, status_code=status_code)
        self.retry_after = retry_after


class OpenAlexNetworkError(OpenAlexAPIError):
    """Raised when the request never reached OpenAlex — DNS, TLS, timeout.

    Split out from OpenAlexAPIError so the CLI can map a connectivity failure
    (retryable, exit 6) apart from a genuine API rejection (exit 1).
    """
