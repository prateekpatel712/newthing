"""Shared pytest fixtures for the Gym Growth System."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from gym_admin_api.config import AdminApiSettings
from gym_admin_api.main import create_app as create_admin_app
from gym_common import GymOpsService, build_default_service
from gym_ops_mcp.config import GymOpsMcpSettings
from gym_ops_mcp.mcp_server import GymOpsToolHandler
from gym_ops_mcp.mcp_server import create_app as create_mcp_app
from gym_orchestrator.config import OrchestratorSettings
from gym_orchestrator.main import create_app as create_orchestrator_app


@pytest.fixture()
def now() -> datetime:
    """Return a fixed aware timestamp for deterministic tests."""

    return datetime(2026, 4, 1, 9, 0, tzinfo=UTC)


@pytest.fixture()
def service(now: datetime) -> GymOpsService:
    """Return a fresh seeded service for each test."""

    return build_default_service(now)


@pytest.fixture()
def tool_handler(service: GymOpsService) -> GymOpsToolHandler:
    """Return the MCP tool handler backed by the seeded service."""

    return GymOpsToolHandler(service)


@pytest.fixture()
def mcp_app(service: GymOpsService) -> TestClient:
    """Return a test client for the MCP FastAPI app."""

    settings = GymOpsMcpSettings(gym_ops_bearer="secret-token")
    return TestClient(create_mcp_app(service=service, settings=settings))


@pytest.fixture()
def admin_app() -> TestClient:
    """Return a test client for the admin API."""

    settings = AdminApiSettings(admin_api_bearer="admin-secret")
    return TestClient(create_admin_app(settings=settings))


@pytest.fixture()
def orchestrator_app() -> TestClient:
    """Return a test client for the orchestrator app."""

    settings = OrchestratorSettings(
        openai_api_key=None,
        openai_model="gpt-5-mini",
        gym_ops_server_url="http://localhost:8002/mcp",
        gym_ops_bearer="secret-token",
        orchestrator_ingest_bearer="ingest-secret",
        business_timezone="Asia/Kolkata",
    )
    return TestClient(create_orchestrator_app(settings=settings))

