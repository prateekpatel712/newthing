"""Configuration for the gym_ops MCP server."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class GymOpsMcpSettings(BaseSettings):
    """Environment-backed settings for the MCP server."""

    gym_ops_bearer: str = "dev-gym-ops-token"
    business_timezone: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> GymOpsMcpSettings:
    """Return cached MCP server settings."""

    return GymOpsMcpSettings()

