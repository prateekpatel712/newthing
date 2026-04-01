"""Configuration for the orchestrator service."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class OrchestratorSettings(BaseSettings):
    """Environment-backed orchestrator settings."""

    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"
    gym_ops_server_url: str = "http://localhost:8002/mcp"
    gym_ops_bearer: str = "dev-gym-ops-token"
    orchestrator_ingest_bearer: str = "dev-orchestrator-token"
    business_timezone: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> OrchestratorSettings:
    """Return cached orchestrator settings."""

    return OrchestratorSettings()

