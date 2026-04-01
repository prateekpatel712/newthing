"""FastAPI entry point for the orchestrator service."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from gym_common import UnauthorizedError, build_default_service
from gym_common.auth import require_bearer_token
from gym_schemas import InboundEvent, OrchestratorOutcome

from gym_orchestrator.config import OrchestratorSettings, get_settings
from gym_orchestrator.gateway import LocalGymOpsGateway
from gym_orchestrator.openai_adapter import OpenAIResponsesAdapter
from gym_orchestrator.service import DeterministicModelClient, ModelClient, OrchestratorService


def create_app(settings: OrchestratorSettings | None = None) -> FastAPI:
    """Create the orchestrator FastAPI app."""

    resolved_settings = settings or get_settings()
    gateway = LocalGymOpsGateway(build_default_service())
    model_client: ModelClient
    if resolved_settings.openai_api_key:
        model_client = OpenAIResponsesAdapter(resolved_settings)
    else:
        model_client = DeterministicModelClient()
    service = OrchestratorService(gateway=gateway, model_client=model_client)

    app = FastAPI(title="Gym Growth Orchestrator", version="0.1.0")

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_handler(_: Request, error: UnauthorizedError) -> JSONResponse:
        """Translate auth failures into JSON responses."""

        return JSONResponse(
            status_code=error.status_code,
            content={"error": error.error_code, "message": error.message},
        )

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        """Return a simple health response."""

        return {"status": "ok"}

    @app.post("/v1/events/inbound", response_model=OrchestratorOutcome)
    async def inbound_event(request: Request, event: InboundEvent) -> OrchestratorOutcome:
        """Process one inbound event."""

        require_bearer_token(
            request.headers.get("Authorization"),
            resolved_settings.orchestrator_ingest_bearer,
        )
        return service.process_event(event)

    return app


app = create_app()
