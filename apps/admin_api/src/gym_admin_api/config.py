"""Configuration for the admin API."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AdminApiSettings(BaseSettings):
    """Environment-backed admin API settings."""

    admin_api_bearer: str = "dev-admin-token"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> AdminApiSettings:
    """Return cached admin API settings."""

    return AdminApiSettings()

