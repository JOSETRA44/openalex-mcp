"""Configuration via environment variables using pydantic-settings."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenAlexSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        populate_by_name=True,
    )

    api_key: str | None = Field(default=None, alias="OPENALEX_API_KEY")
    email: str | None = Field(default=None, alias="OPENALEX_EMAIL")
    cache_ttl: int = Field(default=300, alias="OPENALEX_CACHE_TTL", ge=0)
    max_retries: int = Field(default=3, alias="OPENALEX_MAX_RETRIES", ge=0, le=10)
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    def auth_warning(self) -> str | None:
        """Advise on the daily budget when no API key is configured.

        OpenAlex serves requests without a key, so refusing to start without
        one would invent a requirement the API does not have. But its current
        pricing gives keyless callers only a small daily budget shared by every
        caller on the same IP address, and a free key raises it; the old
        "polite pool" (an email in ``mailto``) is no longer what OpenAlex's
        documentation offers for that. Worth saying, not worth blocking on.
        """
        if not self.api_key:
            return (
                "No OPENALEX_API_KEY set: requests use OpenAlex's small keyless daily "
                "budget, shared by everyone on your IP address. A free key raises it: "
                "https://openalex.org/settings/api"
            )
        return None

    def validate_auth(self) -> None:
        """Kept for callers that predate :meth:`auth_warning`. Never raises now."""
        return None


@lru_cache(maxsize=1)
def get_settings() -> OpenAlexSettings:
    return OpenAlexSettings()
